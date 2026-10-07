"""GUI real generada, contrato de persona y transporte; no emula despacho físico."""
from __future__ import annotations

from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from generation_cache import generate
from character_details import CATEGORIES, FIELDS, destination
from collection_model import DESCRIPTION_ICONS
from gui_diagnostics import DiagnosticDecoder
from gui_source import parse
from keyboard_trace import KeyEdges
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator
from window_navigation import PARENTS
from window_state import WindowStack, WindowTransition

SESSION = '014ad664-12af-4bb2-8c17-b26ff30980a2'


def integer(value: object) -> int:
    return int(str(value).removeprefix('(int32)'))


class CharacterDetailsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.output = Path(cls.folder.name)
        cls.manifest = generate(GAME, cls.output, SESSION, False)
        cls.source = (cls.output / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        cls.tree = parse(cls.source)

    def setUp(self) -> None:
        self.engine = GuiEvaluator()
        self.character = SimpleNamespace(GetName='Harald Hardrada', GetAge=51,
            GetBookmark='bm_1066_hastings', GetLandedTitleTemplate=SimpleNamespace(Self='k_norway'),
            ShouldDisplay=True, StartAsExistingRuler=True, GetSubheading='Rey', GetDifficulty='Difícil',
            GetCultureName='Noruega', GetReligionName='Rito romano',
            GetGovernmentType=SimpleNamespace(GetName='Feudal', GetNameWithIcon='@government_type_feudal! Feudal'),
            HasDynastyTemplate=True, GetDynastyTemplate=SimpleNamespace(GetName='Yngling', GetMotto='Lema vivo'),
            HasDynastyHouse=False, GetDynastyHouseTemplate=SimpleNamespace(GetName=''),
            HasTitle=True, GetTitleName='Noruega', GetTitleTierName='Reino',
            GetDescription='Historia.\n\nSegundo párrafo | conservado.', GetRelatedCharacters=[])
        self.engine.environment.update(BookmarkCharacter=self.character,
            GameSetup=SimpleNamespace(HasSelectedCharacter=True, GetSelectedCharacter=self.character,
                                     ShouldShowTutorialPrompt=False, HasGameStarted=False),
            GetDataModelSize=len, Min_int32=lambda a, b: min(integer(a), integer(b)),
            Max_int32=lambda a, b: max(integer(a), integer(b)),
            GetBookmark=lambda key: key, GetLandedTitleTemplate=lambda key: key,
            ObjectsEqual=lambda left, right: left == right,
            Add_int32=lambda left, right: integer(left) + integer(right),
            EqualTo_int32=lambda left, right: integer(left) == integer(right),
            Select_int32=lambda condition, yes, no: integer(yes if condition else no),
            IntToString=lambda value: str(value), IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            HasGameStartedForTheFirstTime=False, NOP='',
            PdxGuiWidget=SimpleNamespace(AccessParent=SimpleNamespace(TriggerAnimation=lambda name: '')))
        self.engine.values.update(aac_bookmarks_active='yes', aac_window='character',
            aac_character_open='yes', aac_character_session=SESSION, aac_character_focus='name',
            aac_generation='ggg', aac_revision='r', aac_bookmarks_focus='characters', aac_bm_transport_pulse='yes')
        self.decoder = Decoder(SESSION, {}, controls=self.manifest['semantic_controls'], windows=PARENTS)

    def block(self, name: str):
        return next(block for block in self.tree.descendants() if block.get('name') == name)

    def enabled(self, name: str) -> bool:
        expression = self.block(name).get('enabled')
        return bool(eval(expression[1:-1], {'__builtins__': {}}, self.engine.environment))

    def publish(self, field: str):
        self.engine.values['aac_character_focus'] = field
        self.engine.values['aac_bm_pending'] = ''
        prefix = 'aac_control_character_' + field + '_publisher'
        for widget in self.tree.descendants():
            if widget.get('name') not in (prefix, prefix + '_missing'):
                continue
            if field != 'status' and not self.engine.environment['GameSetup'].HasSelectedCharacter:
                continue  # El contexto seleccionado está oculto, igual que en la GUI original.
            if eval(widget.get('visible')[1:-1], {'__builtins__': {}}, self.engine.environment):
                self.engine.run(next(block for block in widget.children if block.kind == 'state'))
        result = self.decoder.feed(('Running console command: ' + self.engine.values['aac_bm_pending']).encode())
        self.assertFalse(self.decoder.errors, self.decoder.errors)
        return result

    def test_selected_context_name_age_and_changed_identity_use_real_decoder(self) -> None:
        self.assertEqual(self.manifest['character_details']['shortcut'], 'Alt+V')
        self.assertEqual(self.block('aac_character_selected_context').get('datacontext'), '[GameSetup.GetSelectedCharacter]')
        # El foco de la lista puede apuntar a otra persona; no se usa como selección.
        self.engine.values['aac_col_focus_identity'] = 'bm_1066_hastings:k_england'
        name = self.publish('name')[0]
        age = self.publish('age')[0]
        self.assertEqual(name.value, 'Harald Hardrada')
        self.assertEqual(age.value, '51 años')
        self.assertEqual(age.identity, 'aac_character/bm_1066_hastings:k_norway/age')
        self.character.GetLandedTitleTemplate.Self = 'k_england'
        self.character.GetName = 'Otro seleccionado'
        self.character.GetAge = 44
        changed = self.publish('age')[0]
        self.assertNotEqual(changed.identity, age.identity)
        self.assertEqual(changed.value, '44 años')
        self.assertGreater(changed.revision, age.revision)

    def test_fields_optional_values_icons_and_paragraphs(self) -> None:
        results = {field.key: self.publish(field.key)[0] for field in FIELDS}
        self.assertEqual(results['culture'].value, 'Noruega')
        self.assertEqual(results['religion'].value, 'Rito romano')
        self.assertEqual(results['government'].value, 'Feudal')
        self.assertIn('Sin casa', results['house'].value)
        self.assertIn('\n\nSegundo párrafo | conservado.', results['description'].value)
        self.character.HasTitle = False
        self.character.HasDynastyTemplate = False
        self.character.StartAsExistingRuler = False
        self.character.GetSubheading = ''
        del self.character.GetDynastyTemplate
        del self.character.GetDynastyHouseTemplate
        del self.character.GetAge
        del self.character.GetTitleName
        del self.character.GetTitleTierName
        self.assertIn('Sin título', self.publish('title')[0].value)
        self.assertIn('Sin dinastía', self.publish('dynasty')[0].value)
        self.assertIn('opción de creación', self.publish('age')[0].value)
        self.assertIn('Sin texto', self.publish('subheading')[0].value)
        self.assertIn('Sin casa', self.publish('house')[0].value)

    def test_short_labels_and_category_only_on_page_navigation(self) -> None:
        name = self.publish('name')[0]
        self.assertEqual(name.name, 'Nombre')
        self.assertEqual(name.description, '')
        self.assertEqual(self.publish('age')[0].name, 'Edad')
        self.engine.run(self.block('aac_character_next_key'), 'onclick')
        self.assertEqual(self.publish('culture')[0].name, 'Cultura, rito y gobierno. Cultura')
        self.engine.run(self.block('aac_character_down_key'), 'onclick')
        self.assertEqual(self.publish('religion')[0].name, 'Rito')

    def test_missing_and_unknown_selection_never_reuse_last_person(self) -> None:
        self.publish('name')
        self.engine.environment['GameSetup'].HasSelectedCharacter = False
        self.assertEqual(self.publish('age'), [])
        self.assertIn('No hay un personaje seleccionado', self.publish('status')[0].value)
        self.engine.environment['GameSetup'].HasSelectedCharacter = True
        self.character.GetLandedTitleTemplate.Self = 'foreign'
        self.assertEqual(self.publish('name'), [])
        self.assertIn('identidad', self.publish('unknown')[0].value)

    def test_unresolved_text_is_rejected_not_silently_removed(self) -> None:
        self.character.GetName = '[Unresolved.GetName]'
        state = next(block for block in self.block('aac_control_character_name_publisher').children if block.kind == 'state')
        self.engine.run(state)
        self.assertEqual(self.decoder.feed(('Running console command: ' + self.engine.values['aac_bm_pending']).encode()), [])
        self.assertIn('sin resolver', self.decoder.errors[0])

    def test_background_receivers_disabled_and_fixed_detail_shortcuts(self) -> None:
        for name in ('aac_collection_key_up', 'aac_collection_key_down', 'aac_collection_key_left',
                     'aac_bookmarks_key_down', 'back_button', 'aac_bookmarks_block_escape'):
            self.assertFalse(self.enabled(name), name)
        for key, shortcut in (('up', '_up'), ('next', 'zoom_in'), ('close', 'close_window')):
            self.assertEqual(self.block('aac_character_' + key + '_key').get('shortcut'), shortcut)
            self.assertTrue(self.enabled('aac_character_' + key + '_key'))
        self.engine.values['aac_visible_rules'] = 'yes'
        self.assertFalse(self.enabled('aac_character_up_key'))
        self.assertFalse(self.enabled('aac_character_close_key'))

    def test_callback_revalidates_session_modal_and_modifiers(self) -> None:
        button = self.block('aac_character_down_key')
        for changes, environment in (({'aac_character_session': 'old'}, {}),
                ({'aac_visible_rules': 'yes'}, {}), ({'aac_window_pending': 'pending'}, {}),
                ({}, {'IsAltDown': True}), ({}, {'IsCtrlDown': True}), ({}, {'IsShiftDown': True})):
            previous_values = self.engine.values.copy()
            previous_env = self.engine.environment.copy()
            self.engine.values.update(changes)
            self.engine.environment.update(environment)
            self.engine.run(button, 'onclick')
            self.assertEqual(self.engine.values['aac_character_focus'], 'name')
            self.engine.values = previous_values
            self.engine.environment = previous_env
        self.engine.run(button, 'onclick')
        self.assertEqual(self.engine.values['aac_character_focus'], 'age')

    def test_category_navigation_and_repeat_without_selection_action(self) -> None:
        for field in FIELDS:
            self.assertEqual(destination(field.key, 'repeat'), field.key)
            for direction in ('up', 'down'):
                target = next(item for item in FIELDS if item.key == destination(field.key, direction))
                self.assertEqual(field.category, target.category)
        key = 'name'
        visited = []
        for _ in CATEGORIES:
            visited.append(next(field.category for field in FIELDS if field.key == key))
            key = destination(key, 'next')
        self.assertEqual(tuple(visited), CATEGORIES)
        self.publish('age')
        self.assertEqual(self.publish('age'), [])
        self.engine.environment['IsAltDown'] = True
        self.engine.run(self.block('aac_character_repeat_key'), 'onclick')
        self.assertEqual(self.publish('age')[0].value, '51 años')

    def test_deferred_close_retains_parent_focus_and_window_stack(self) -> None:
        self.engine.values['aac_bookmarks_focus'] = 'back'
        self.engine.run(self.block('aac_character_close_key'), 'onclick')
        self.assertEqual(self.engine.values['aac_character_open'], 'yes')
        self.assertFalse(self.enabled('back_button'))
        self.engine.run(self.block('aac_character_close_deferred'))
        self.assertEqual(self.engine.values['aac_character_open'], '')
        self.assertEqual(self.engine.values['aac_bookmarks_focus'], 'back')
        stack = WindowStack(SESSION, PARENTS)
        stack.apply(WindowTransition(SESSION, 2, 1, ('bookmarks',)))
        stack.remember('selected-row')
        stack.apply(WindowTransition(SESSION, 3, 1, ('bookmarks', 'character')))
        stack.remember('age')
        stack.apply(WindowTransition(SESSION, 4, 1, ('bookmarks',)))
        self.assertEqual(stack.focus[('bookmarks',)], 'selected-row')
        self.assertFalse(stack.accepts(SESSION, 'character', 3, 99))

    def test_diagnostics_and_trace_are_independent_of_character_getters(self) -> None:
        self.engine.values.update(aac_window='bookmarks', aac_character_open='')
        self.engine.environment['IsAltDown'] = True
        self.engine.environment.pop('BookmarkCharacter')
        # El diagnóstico se emite antes de evaluar los getters del receptor.
        # La apertura nueva sí exige conocer y seleccionar la fila enfocada.
        button = self.block('aac_character_open_key')
        for prop in button.properties:
            if prop.key == 'onclick' and "GetVariableSystem.Set('aac_diag_" in prop.value:
                eval(prop.value[1:-1], {'__builtins__': {}}, self.engine.environment)
        wire = self.engine.values['aac_diag_out_character_open']
        records = DiagnosticDecoder(SESSION, ['character_open']).feed(('Running console command: ' + wire).encode())
        self.assertEqual(records[0]['callback_count'], 1)
        self.assertEqual(self.engine.values['aac_character_open'], '')
        keys = KeyEdges(character_details=True)
        self.assertIsNone(keys.observe(0x56, 0x100, True))
        self.assertEqual(keys.observe(0x56, 0x104, True, alt=True)['key'], 'alt_v')
        self.assertTrue(keys.observe(0x56, 0x104, True, alt=True)['repeat'])
        self.assertEqual(keys.observe(0x56, 0x105, True)['phase'], 'up')
        self.assertIsNone(keys.observe(0x56, 0x104, False, alt=True))
        self.assertIsNone(keys.observe(0x44, 0x104, True, alt=True))

    def test_government_icons_cover_installed_localizations(self) -> None:
        icons = set()
        for path in (GAME / 'game/localization/spanish').rglob('*government*.yml'):
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                if '_government_with_icon:' in line:
                    icons.update(re.findall(r'@(government_type_\w+)!', line))
        self.assertGreater(len(icons), 15)
        self.assertFalse(icons - DESCRIPTION_ICONS.keys())

    def related_state(self, widget: str) -> None:
        self.engine.run(next(block for block in self.block(widget).children if block.kind == 'state'))

    def test_related_atomic_read_empty_reopen_and_selection_change(self) -> None:
        children = [SimpleNamespace(GetName='Harald', GetRelation='(hijo)', GetAge=26, GetTooltip='Edad: 26'),
                    SimpleNamespace(GetName='Knud', GetRelation='(hermano)', GetAge=24, GetTooltip='Edad: 24')]
        self.character.GetRelatedCharacters = children
        self.related_state('aac_related_reset')
        self.assertIn('Cargando', self.publish('related')[0].value)
        for index, child in enumerate(children):
            self.engine.environment['BookmarkCharacter'] = child
            self.engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
            self.engine.run(self.block('aac_related_row'))
            self.engine.environment['BookmarkCharacter'] = self.character
            if index == 0:
                self.engine.values['aac_semantic_signature'] = ''
                self.assertIn('Cargando', self.publish('related')[0].value)
        self.related_state('aac_related_complete')
        item = self.publish('related')[0]
        self.assertEqual(item.value, 'Harald, 26 años')
        self.assertEqual(item.name, 'hijo')
        self.engine.environment['IsShiftDown'] = True
        self.engine.run(self.block('aac_character_tooltip_key'), 'onclick')
        self.assertIn('Edad: 26', self.publish('related')[0].value)
        self.engine.environment['IsShiftDown'] = False
        self.engine.run(self.block('aac_character_down_key'), 'onclick')
        second = self.publish('related')[0]
        self.assertEqual(second.value, 'Knud, 24 años')
        self.assertEqual(second.name, 'hermano')
        self.engine.environment['IsShiftDown'] = True
        self.engine.run(self.block('aac_character_tooltip_key'), 'onclick')
        self.assertIn('Edad: 24', self.publish('related')[0].value)
        self.engine.environment['IsShiftDown'] = False
        self.engine.run(self.block('aac_character_down_key'), 'onclick')
        second = self.publish('related')[0]
        self.assertEqual(second.value, 'Knud, 24 años')
        self.assertEqual(second.name, 'hermano')
        self.engine.run(self.block('aac_character_up_key'), 'onclick')
        self.assertEqual(self.publish('related')[0].value, 'Harald, 26 años')
        self.engine.run(self.block('aac_character_up_key'), 'onclick')
        self.assertEqual(self.publish('related')[0].value, 'Harald, 26 años')
        self.assertTrue(item.identity.endswith('k_norway/related'))
        self.character.GetLandedTitleTemplate.Self = 'k_denmark'
        self.assertIn('Cargando', self.publish('related')[0].value)
        # Un callback viejo no puede escribir datos bajo el nuevo propietario.
        previous = self.engine.values['aac_related_names']
        self.engine.environment['BookmarkCharacter'] = children[0]
        self.engine.environment['PdxGuiWidget'].GetIndexInDataModel = 0
        self.engine.run(self.block('aac_related_row'))
        self.assertEqual(self.engine.values['aac_related_names'], previous)
        self.engine.environment['BookmarkCharacter'] = self.character
        self.character.GetRelatedCharacters = []
        self.related_state('aac_related_reset')
        self.related_state('aac_related_complete')
        self.assertIn('No hay personajes relacionados', self.publish('related')[0].value)

    def test_related_timeout_and_modal_prevent_partial_publication(self) -> None:
        self.character.GetRelatedCharacters = [object()]
        self.related_state('aac_related_reset')
        self.related_state('aac_related_timeout')
        self.assertIn('No se pudo completar', self.publish('related')[0].value)
        self.related_state('aac_related_reset')
        self.engine.values['aac_visible_rules'] = 'yes'
        self.related_state('aac_related_complete')
        self.assertEqual(self.engine.values['aac_related_state'], 'loading')

    def test_tooltip_shortcut_is_contextual_and_navigation_has_no_tooltip_row(self) -> None:
        self.assertNotIn('related_details', [field.key for field in FIELDS])
        self.assertEqual(self.block('aac_character_open_key').get('shortcut'), '_alt_v')
        self.assertEqual(self.block('aac_character_repeat_key').get('shortcut'), '_alt_v')
        self.assertEqual(self.block('aac_character_tooltip_key').get('shortcut'), '_shift_v')
        self.engine.environment['IsShiftDown'] = True
        self.assertTrue(self.enabled('aac_character_tooltip_key'))
        self.engine.values['aac_character_focus'] = 'related'
        self.assertTrue(self.enabled('aac_character_tooltip_key'))
        for modifier in ('IsCtrlDown', 'IsAltDown'):
            self.engine.environment[modifier] = True
            self.assertFalse(self.enabled('aac_character_tooltip_key'))
            self.engine.environment[modifier] = False
        self.engine.values['aac_visible_rules'] = 'yes'
        self.assertFalse(self.enabled('aac_character_tooltip_key'))
        edges = KeyEdges(character_details=True)
        self.assertIsNone(edges.observe(0x49, 0x104, True, alt=True))
        self.assertEqual(edges.observe(0x56, 0x100, True, shift=True)['key'], 'shift_v')
        self.assertEqual(edges.observe(0x56, 0x101, True)['key'], 'shift_v')
        self.assertIsNone(edges.observe(0x56, 0x100, True))

    def test_shift_v_in_open_featured_card_reads_its_tooltip_and_resumes_fields(self) -> None:
        self.character.GetTooltip = 'Información nativa de Harald, destacado'
        self.engine.environment['IsShiftDown'] = True
        self.engine.run(self.block('aac_character_tooltip_key'), 'onclick')
        items = self.publish('tooltip')
        self.assertEqual(items[0].value, self.character.GetTooltip)
        self.assertEqual(items[0].identity, 'aac_character/bm_1066_hastings:k_norway/tooltip')
        self.assertEqual(self.publish('name'), [])  # No interrumpe el tooltip.
        self.engine.environment['IsShiftDown'] = False
        self.engine.run(self.block('aac_character_down_key'), 'onclick')
        self.assertEqual(self.publish('age')[0].value, '51 años')

    def test_lobby_suppresses_featured_card_keys_and_publications(self) -> None:
        self.engine.values['aac_lobby_active'] = 'yes'
        for modifier, key in (('IsAltDown', 'repeat'), ('IsShiftDown', 'tooltip')):
            self.engine.environment[modifier] = True
            self.assertFalse(self.enabled('aac_character_' + key + '_key'))
            self.engine.run(self.block('aac_character_' + key + '_key'), 'onclick')
            self.engine.environment[modifier] = False
        self.assertEqual(self.publish('name'), [])
        self.assertNotEqual(self.engine.values.get('aac_character_tooltip'), 'yes')

    def test_related_getters_and_portrait_read_only_match_installed_gui(self) -> None:
        original = (GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        localization = (GAME / 'game/localization/spanish/bookmark/bookmark_l_spanish.yml').read_text(encoding='utf-8-sig')
        self.assertIn('datamodel = "[BookmarkCharacter.GetRelatedCharacters]"', original)
        self.assertIn('tooltip = "[BookmarkCharacter.GetTooltip]"', original)
        self.assertIn('[BookmarkCharacter.GetRelation]', localization)
        self.assertIn('blockoverride "portrait_button_template_onclick" {}', original)

    def test_featured_tooltip_selects_focused_row_before_publishing(self) -> None:
        game = self.engine.environment['GameSetup']
        game.HasSelectedCharacter = False
        game.GetSelectedCharacter = None
        game.GetSelectedBookmarkCharacters = [self.character]
        game.IsBookmarkSelected = lambda key: key == 'bm_1066_hastings'
        self.character.GetTooltip = '\x15T; Harald\x15!\nAños: 51'
        self.character.Self = 'harald'
        game.IsCharacterSelected = lambda person: game.GetSelectedCharacter is self.character
        def select(person):
            self.assertEqual(person, 'harald')
            game.GetSelectedCharacter = self.character
            game.HasSelectedCharacter = True
        game.SetSelectedCharacter = select
        self.engine.environment['PdxGuiTriggerAllAnimations'] = lambda name: None
        self.engine.environment['PdxGuiWidget'].AccessParent.TriggerAnimation = lambda name: self.engine.run(self.block(name), 'on_start')
        self.engine.environment['IsShiftDown'] = True
        self.engine.values.update(aac_window='bookmarks', aac_character_open='',
            aac_col_section='characters', aac_col_generation='ggg', aac_col_context='bm_1066_hastings',
            aac_col_count='1', aac_col_activation_ready='yes',
            aac_col_focus_identity='bm_1066_hastings:k_norway')
        button = self.block('aac_bookmark_tooltip_key')
        self.assertTrue(self.enabled('aac_bookmark_tooltip_key'))
        for _ in range(2):
            self.engine.run(button, 'onclick')
            self.assertIs(game.GetSelectedCharacter, self.character)
            # El reescaneo completo se prueba en test_focused_character_selection.
            self.engine.values.update(aac_col_generation='ggg', aac_col_activation_ready='yes')
            self.engine.run(self.block('aac_inspect_complete'))
            items = self.decoder.feed(('Running console command: ' + self.engine.values['aac_bm_pending']).encode())
            self.assertFalse(self.decoder.errors)
            self.assertEqual(items[0].value, 'Harald\nAños: 51')
            self.assertEqual(items[0].identity, 'aac_character_tooltip/bm_1066_hastings:k_norway')
            self.assertIs(game.GetSelectedCharacter, self.character)
        for variable, value in (('aac_col_focus_identity', 'bm_1066_hastings:k_denmark'),
                                ('aac_col_activation_ready', ''), ('aac_visible_rules', 'yes'),
                                ('aac_character_session', 'old'), ('aac_col_generation', 'old')):
            old = self.engine.values.get(variable, '')
            self.engine.values[variable] = value
            self.assertFalse(self.enabled('aac_bookmark_tooltip_key'))
            self.engine.values['aac_bm_pending'] = ''
            self.engine.run(button, 'onclick')
            self.assertEqual(self.engine.values['aac_bm_pending'], '')
            self.engine.values[variable] = old


if __name__ == '__main__':
    unittest.main()
