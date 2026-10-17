"""0.4: menú de vecinos del señorío (Ctrl+Mayús+G en F1, AACNB1): árbol por gobernantes."""
from pathlib import Path
from types import SimpleNamespace
import json
import re
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import campaign_sheets
from generation_cache import generate
from gui_source import parse
from keyboard_trace import KeyEdges
import neighbors_sheet as nb
from province_model import bearing, neighbor_text
import province_navigation as provinces
from test_gui_diagnostics import GuiEvaluator

SESSION = 'neighbors-test'
P = nb.P
CENTERS = {'c_middlesex': [100, 100], 'c_gowrie': [95, 20], 'c_lothian': [100, 40], 'c_teviot': [105, 50],
           'c_annandale': [50, 60], 'c_ile_de_france': [170, 170], 'c_rouen': [110, 180], 'c_glamorgan': [40, 110]}


def person(title, ruler, capital, passage='tierra'):
    return f'{title}~{ruler}~{capital}~{passage}'


class World:
    """Harold (la ficha) con Escocia (Lothian ▸ Teviotdale, Strathclyde; Gowrie propio), Francia
    (Normandía ▸ Évreux y Bayeux, por mar) y Morgannwg (suelto, con un condado propio)."""

    def __init__(self):
        self.titles = {}
        self.clicked = []
        harold = self.char(1, 'harold', {})
        self.me = harold
        evreux = self.char(6, 'c_evreux', {})
        bayeux = self.char(7, 'c_bayeux', {})
        teviot = self.char(5, 'c_teviot', {})
        lothian = self.char(3, 'd_lothian', {'nv': '1', 'nc': '0', 'v1': person('Condado de Teviotdale', 'Conde Uhtred', 'c_teviot'),
                                             'kv1': 'c_teviot'})
        strathclyde = self.char(4, 'd_strathclyde', {'nv': '0', 'nc': '0'})
        scotland = self.char(2, 'k_scotland', {
            'nv': '2', 'nc': '1', 'v1': person('Ducado de Lothian', 'Duque Gospatric', 'c_lothian'), 'kv1': 'd_lothian',
            'v2': person('Ducado de Strathclyde', 'Duque Malcolm', 'c_annandale'), 'kv2': 'd_strathclyde',
            'c1': person('Condado de Gowrie', 'Rey Malcolm III', 'c_gowrie')})
        normandy = self.char(8, 'd_normandy', {'nv': '2', 'nc': '0',
                                              'v1': person('Condado de Évreux', 'Conde Richard', 'c_rouen', 'mar'), 'kv1': 'c_evreux',
                                              'v2': person('Condado de Bayeux', 'Conde Odo', 'c_rouen', 'mar'), 'kv2': 'c_bayeux'})
        france = self.char(9, 'k_france', {'nv': '1', 'nc': '0',
                                          'v1': person('Ducado de Normandía', 'Duque Guillermo', 'c_rouen', 'mar'),
                                          'kv1': 'd_normandy'})
        morgannwg = self.char(10, 'c_glamorgan', {'nv': '0', 'nc': '1', 'c1': person('Lordship de Morgannwg', 'Lord Cadwgan', 'c_glamorgan')})
        roots = {1: (scotland, person('Reino de Escocia', 'Rey Malcolm III', 'c_gowrie')),
                 2: (france, person('Reino de Francia', 'Rey Felipe I', 'c_ile_de_france', 'mar')),
                 3: (morgannwg, person('Lordship de Morgannwg', 'Lord Cadwgan', 'c_glamorgan'))}
        harold.Custom = lambda key: self.root_custom(roots, key)
        harold.GetCapitalLocation = SimpleNamespace(GetCounty=SimpleNamespace(GetTitle=SimpleNamespace(GetKey='c_middlesex')))
        self.titles['c_middlesex'] = SimpleNamespace(GetHolder=harold)
        self.evreux, self.bayeux, self.teviot, self.scotland = evreux, bayeux, teviot, scotland

    def char(self, ident, key, custom):
        character = SimpleNamespace(GetID=ident, GetRelationToStringExtended=lambda other: f'relación {ident}')

        def custom2(name, other):
            assert other is self.me, 'El segundo alcance debe ser el personaje de la ficha.'
            short = name.removeprefix('AAC_NB_')
            return custom.get(short, '0' if short in ('nv', 'nc') else '-')
        character.Custom2 = custom2
        self.titles[key] = SimpleNamespace(GetHolder=character)
        return character

    @staticmethod
    def root_custom(roots, key):
        match = re.fullmatch(r'AAC_NB_R(K?)(\d+)', key)
        assert match, key
        found = roots.get(int(match.group(2)))
        if found is None:
            return '-'
        character, text = found
        return next(k for k, v in WORLD_KEYS.items() if v is character) if match.group(1) else text

    def title(self, key):
        assert key not in ('', '-'), f'GetTitleByKey recibió {key!r}'
        return self.titles[key]


WORLD_KEYS: dict = {}


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        WORLD_KEYS.clear()
        WORLD_KEYS.update({k: v.GetHolder for k, v in self.world.titles.items()})
        self.e = GuiEvaluator()
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, UIntToString=str, GetPlayer=self.world.me,
            CharacterWindow=SimpleNamespace(GetCharacter=self.world.me), GetTitleByKey=self.world.title,
            DefaultOnCharacterClick=self.world.clicked.append, DefaultOnCharacterRightClick=self.world.clicked.append)
        self.blocks = {}
        for block in parse(nb.window_widgets(SESSION)).descendants():
            if block.get('name'):
                self.blocks.setdefault(block.get('name'), block)
        self.e.values['aac_campaign_focus'] = 'character'

    def enabled(self, name):
        return eval(self.blocks[name].get('enabled')[1:-1], {'__builtins__': {}}, self.e.environment)

    def visible(self, name):
        return eval(self.blocks[name].get('visible')[1:-1], {'__builtins__': {}}, self.e.environment)

    def step(self, name):
        block = next(b for b in self.blocks[name].children if b.get('name') == f'{name}_step')
        self.e.run(block)

    def settle(self):
        """Resuelve marcas y el productor de texto, como harían los pulsos siguientes."""
        for _ in range(4):
            for name in ('aac_nb_tree_first', 'aac_nb_loose_first', 'aac_nb_tree_last', 'aac_nb_loose_last',
                         'aac_nb_nav_refresh1', 'aac_nb_nav_refresh2', 'aac_nb_nav_refresh3'):
                if self.visible(name):
                    context = self.blocks[name].get('datacontext')
                    if context:
                        self.e.environment['Character'] = eval(context[1:-1], {'__builtins__': {}}, self.e.environment)
                    self.step(name)
        return nb_speech(self.e.values[nb.TEXT])

    def press(self, *names, ctrl=False, shift=False):
        self.e.environment.update(IsCtrlDown=ctrl, IsShiftDown=shift)
        live = [n for n in names if self.enabled(n)]
        self.assertEqual(len(live), 1, (names, live))
        block = self.blocks[live[0]]
        if live[0] == f'{P}nav_expand_root':
            parent = self.blocks[f'{P}nav_root_context'].get('datacontext')
            self.e.environment['Character'] = eval(parent[1:-1], {'__builtins__': {}}, self.e.environment)
        self.e.run(block, 'onclick')
        self.e.environment.update(IsCtrlDown=False, IsShiftDown=False)
        return self.settle()

    def open(self):
        self.e.values['aac_campaign_focus'] = 'character'
        self.e.environment.update(IsCtrlDown=True, IsShiftDown=True)
        self.assertTrue(self.enabled(f'{P}open_key'))
        self.e.run(self.blocks[f'{P}open_key'], 'onclick')
        self.e.environment.update(IsCtrlDown=False, IsShiftDown=False)
        self.assertTrue(self.visible(f'{P}beat'))
        # El motor toma el foco y lleva el cursor a la primera entrada de la primera categoría.
        self.e.values.update({'aac_campaign_focus': 'neighbors', nb.SHEET.v('cat'): 'with_vassals',
                              nb.SHEET.v('cursor'): 'tree/first'})
        return self.settle()

    RIGHT = (f'{P}nav_expand_root', f'{P}nav_expand_node', f'{P}nav_right')
    LEFT = (f'{P}nav_collapse_root', f'{P}nav_collapse_node', f'{P}nav_parent', f'{P}nav_left')

    def test_opening_classifies_roots_and_starts_on_the_first_with_vassals(self):
        self.assertEqual(self.open(), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, plegado.')
        self.assertEqual(self.e.values[f'{P}cls_1'], 'tree')
        self.assertEqual(self.e.values[f'{P}cls_3'], 'loose')
        self.assertEqual(self.e.values[f'{P}r1st_loose'], '3')
        self.assertEqual(self.e.values[f'{P}cls_0'], '')

    def test_down_and_up_walk_the_visible_tree(self):
        self.open()
        self.assertEqual(self.press(f'{P}nav_down'), 'Rey Felipe I, sureste, por mar, 1 vasallo, plegado.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Rey Felipe I, sureste, por mar, 1 vasallo, plegado.')  # borde
        self.assertEqual(self.press(f'{P}nav_up'), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, plegado.')
        self.assertEqual(self.press(*self.RIGHT), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, desplegado.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Duque Gospatric, norte, 1 vasallo, plegado.')
        self.assertEqual(self.press(*self.RIGHT), 'Duque Gospatric, norte, 1 vasallo, desplegado.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Conde Uhtred, norte.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Duque Malcolm, noroeste.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Condado de Gowrie, norte.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Rey Felipe I, sureste, por mar, 1 vasallo, plegado.')
        # Hacia arriba entra en lo desplegado por el final.
        self.assertEqual(self.press(f'{P}nav_up'), 'Condado de Gowrie, norte.')
        self.assertEqual(self.press(f'{P}nav_up'), 'Duque Malcolm, noroeste.')
        self.assertEqual(self.press(f'{P}nav_up'), 'Conde Uhtred, norte.')
        self.assertEqual(self.press(f'{P}nav_up'), 'Duque Gospatric, norte, 1 vasallo, desplegado.')
        self.assertEqual(self.press(f'{P}nav_up'), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, desplegado.')

    def test_up_from_the_next_root_enters_the_deepest_last_node(self):
        self.open()
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')
        self.press(f'{P}nav_down')
        self.assertEqual(self.press(*self.RIGHT), 'Duque Malcolm, noroeste.')      # sin hijos: no despliega
        self.press(f'{P}nav_down')
        self.press(f'{P}nav_down')                                                       # Francia
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')                                                       # Normandía
        self.press(*self.RIGHT)
        self.assertEqual(self.press(f'{P}nav_down'), 'Conde Richard, sur, por mar.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Conde Odo, sur, por mar.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Conde Odo, sur, por mar.')       # fin de la categoría

    def test_left_goes_to_the_parent_and_collapses(self):
        self.open()
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')
        self.assertEqual(self.press(*self.LEFT), 'Duque Gospatric, norte, 1 vasallo, desplegado.')
        self.assertEqual(self.press(*self.LEFT), 'Duque Gospatric, norte, 1 vasallo, plegado.')
        self.assertEqual(self.press(*self.LEFT), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, desplegado.')
        self.assertEqual(self.press(*self.LEFT), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, plegado.')
        self.assertEqual(self.press(f'{P}nav_down'), 'Rey Felipe I, sureste, por mar, 1 vasallo, plegado.')

    def test_reopening_starts_folded(self):
        self.open()
        self.press(*self.RIGHT)
        self.assertEqual(self.open(), 'Rey Malcolm III, norte, 2 vasallos y 1 condado propio, plegado.')

    def test_intro_opens_the_ruler_of_any_node_and_closes_the_menu(self):
        self.open()
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')
        self.press(*self.RIGHT)
        self.press(f'{P}nav_down')                                                       # Conde Uhtred (nivel 3)
        self.e.run(self.blocks[f'{P}nav_open_character'], 'onclick')
        self.assertEqual(self.world.clicked, [5])
        self.assertEqual(self.e.values[nb.ON], '')
        self.open()
        self.press(*self.RIGHT)
        for _ in range(3):
            self.press(f'{P}nav_down')                                               # Condado de Gowrie (Lothian plegado)
        self.e.environment.update(IsShiftDown=True)
        self.assertTrue(self.enabled(f'{P}nav_menu'))
        self.e.run(self.blocks[f'{P}nav_menu'], 'onclick')
        self.assertEqual(self.world.clicked[-1], 2)                                  # su gobernante, Malcolm

    def test_late_beat_after_escape_and_another_character_do_not_reopen(self):
        # Run f8564bb1: un latido tardío tras Escape reabría el menú; abrir otra ficha lo anunciaba.
        self.open()
        self.e.values[nb.ON] = ''
        self.step(f'{P}beat')
        self.assertEqual(self.e.values[nb.SHEET.v('open')], '')
        self.e.values[nb.ON] = 'yes'
        self.e.environment['CharacterWindow'] = SimpleNamespace(GetCharacter=self.world.scotland)
        self.assertFalse(self.visible(f'{P}beat'))
        self.step(f'{P}beat')
        self.assertEqual(self.e.values[nb.SHEET.v('open')], '')
        self.assertEqual(nb.SHEET.identity, f"GetVariableSystem.Get('{nb.EPOCH}')")

    def test_after_intro_the_sheet_stops_living_before_focus_is_released(self):
        # Run 5e5a6b8d: tras Intro la hoja, aún con el foco, se anunciaba de nuevo con la ficha nueva.
        self.open()
        self.e.run(self.blocks[f'{P}nav_open_character'], 'onclick')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'neighbors')       # el HUD aún no lo soltó
        self.assertFalse(eval(nb.SHEET.live, {'__builtins__': {}}, self.e.environment))
        self.e.values[nb.ON] = 'yes'
        self.e.environment['CharacterWindow'] = SimpleNamespace(GetCharacter=self.world.scotland)
        self.assertFalse(eval(nb.SHEET.live, {'__builtins__': {}}, self.e.environment))

    def test_loose_rulers_are_leaves_in_their_own_category(self):
        self.open()
        self.e.values.update({nb.SHEET.v('cat'): 'without_vassals', nb.SHEET.v('cursor'): 'loose/first'})
        self.assertEqual(self.settle(), 'Lord Cadwgan, oeste.')
        self.assertEqual(self.press(*self.RIGHT), 'Lord Cadwgan, oeste.')
        self.assertEqual(self.press(f'{P}nav_up'), 'Lord Cadwgan, oeste.')

    def test_escape_and_ctrl_shift_g_close_and_f1_keeps_its_keys_otherwise(self):
        sheet_keys = {b.get('name'): b for b in parse(nb.SHEET.window_widgets(SESSION)).descendants() if b.get('name')}
        self.assertEqual(sheet_keys[f'{P}close'].get('shortcut'), 'close_window')
        self.assertEqual(sheet_keys[f'{P}toggle'].get('shortcut'), '_ctrl_shift_g')
        source = (GAME / 'game/gui/window_character.gui').read_text(encoding='utf-8-sig')
        from gui_source import apply_edits
        adapted = apply_edits(source, nb.native_edits(source))
        self.assertEqual(adapted.count(nb.CEDE), 1)
        self.assertEqual(adapted.count(nb.CEDE_BACK), 1)
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.environment.update(IsCtrlDown=True, IsShiftDown=True)
        self.assertFalse(self.enabled(f'{P}open_key'))


def nb_speech(text):
    return neighbor_text(text, CENTERS)


class ScriptTests(unittest.TestCase):
    def test_entries_are_read_only_and_relative_to_the_sheet_character(self):
        custom = nb.customizable_localization()
        self.assertNotIn('position =', custom)
        self.assertNotRegex(custom, r'min = (\d+) max = \1 ')
        for effect in ('set_variable', 'add_to_list', 'add_gold', 'create_', 'remove_', 'change_'):
            self.assertNotIn(effect, custom)
        vassal = custom.split('AAC_NB_v3 = {')[1].split('\n}')[0]
        self.assertIn('ordered_vassal = { limit = { NOT = { this = scope:second }', vassal)
        self.assertIn('min = 2 max = 3 check_range_bounds = no save_scope_as = aac_nb', vassal)
        # Run f8564bb1: la frontera es un condado vecino del señorío de la ficha (también para vasallos).
        self.assertNotIn('character_is_realm_neighbor', custom)
        self.assertNotIn('character_is_land_realm_neighbor', custom)
        root = custom.split('AAC_NB_RK3 = {')[1].split('\n}')[0]
        self.assertIn('top_liege ?= { ordered_neighboring_and_across_water_top_liege_realm_owner = { limit = { '
                      'save_temporary_scope_as = aac_nb_x root = { any_character_to_title_neighboring_and_across_water_county', root)
        self.assertIn('OR = { scope:second = { is_vassal_or_below_of = scope:aac_nb_x } scope:second = '
                      '{ any_character_to_title_neighboring_and_across_water_county', vassal)
        self.assertIn('any_character_to_title_neighboring_county', custom.split('AAC_NB_R2 = {')[1].split('\n}')[0])
        count = custom.split('AAC_NB_nc = {')[1].split('\n}')[0]
        self.assertIn('count >= 13 holder = root', count)
        self.assertIn('localization_key = aac_nb_n0', count)

    def test_localization_keys_avoid_game_and_province_hashes(self):
        taken = provinces.game_localization_hashes(GAME)
        hashes = [provinces.murmur3(k) for k in nb.TEXTS]
        self.assertEqual(len(hashes), len(set(hashes)))
        self.assertFalse(set(hashes) & taken)

    def test_registered_above_f1_and_cedes_to_native_windows(self):
        spec = campaign_sheets.spec('neighbors')
        self.assertEqual((spec.layer, spec.protocol, spec.yields), ('dialog', 'AACNB1', True))
        self.assertIn("GetVariableSystem.HasValue('aac_nb_open', 'yes')", campaign_sheets.opened(campaign_sheets.spec('character')))


class SpeechTests(unittest.TestCase):
    def test_node_texts_with_direction_counts_and_state(self):
        text = 'AACNB~c_middlesex~1~p~ple~12+~0~Reino de Escocia~Rey Malcolm III~c_gowrie~tierra'
        self.assertEqual(neighbor_text(text, CENTERS), 'Rey Malcolm III, norte, más de 12 vasallos, plegado.')
        text = 'AACNB~c_middlesex~1~p~des~3~0~Reino de Inglaterra~tú~c_middlesex~senor'
        self.assertEqual(neighbor_text(text, CENTERS), 'tú, su señor, 3 vasallos, desplegado.')
        text = 'AACNB~c_middlesex~2~c~hoja~-~-~Condado de Gowrie~Rey Malcolm III~c_gowrie~mar'
        self.assertEqual(neighbor_text(text, CENTERS), 'Condado de Gowrie, norte, por mar.')
        self.assertEqual(neighbor_text('AACNB~c_middlesex~1~p~hoja~0~0~-', CENTERS), 'Sin datos de este vecino.')
        self.assertEqual(bearing(CENTERS, 'c_middlesex', 'c_glamorgan'), 'oeste')

    def test_keyboard_trace_records_ctrl_shift_g(self):
        edges = KeyEdges(province=True, geography=True)
        self.assertEqual(edges.observe(0x47, 0x100, True, ctrl=True, shift=True)['key'], 'ctrl_shift_g')


class GenerationTests(unittest.TestCase):
    def test_generated_mod_has_menu_in_f1_shared_files_and_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            session = str(uuid.uuid4())
            generate(GAME, output, session, False)
            character = (output / 'gui/window_character.gui').read_text(encoding='utf-8-sig')
            self.assertIn(f'{P}open_key', character)
            self.assertIn(f'help help AACNB1|{session}|', character)
            self.assertEqual(character.count(nb.CEDE), 1)
            self.assertEqual(character.count(nb.CEDE_BACK), 1)
            custom = (output / provinces.CUSTOM_FILE).read_text(encoding='utf-8-sig')
            self.assertIn('AAC_PROVINCE_TARGET_1 = {', custom)
            self.assertIn('AAC_NB_kv12 = {', custom)
            loc = (output / 'localization/spanish/aac_province_l_spanish.yml').read_text(encoding='utf-8-sig')
            self.assertIn(' aac_nb_key:0 "[aac_nb.GetPrimaryTitle.GetKey]"', loc)
            manifest = json.loads((output / 'aac-manifest.json').read_text(encoding='utf-8-sig'))
            self.assertIn('neighbors_sheet', manifest['sheets'])
            self.assertIn('c_middlesex', manifest['neighbors_map']['centers'])
            self.assertEqual(manifest['version'], '0.5.10.1-experimental')


if __name__ == '__main__':
    unittest.main()
