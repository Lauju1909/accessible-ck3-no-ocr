"""Menú principal (0.6.22): secciones con Re Pág y Av Pág, Mayús+V y los elementos que no eran sus once opciones."""
from __future__ import annotations

from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
import main_menu
from build_mod import GAME, annotation as menu_annotation, controls
from generation_cache import generate
from gui_source import apply_edits, parse
from protocol import Decoder, Focus, HEADINGS, PREFIX, END, announcement
from test_gui_diagnostics import GuiEvaluator

SESSION = 'menu-test'
CONTEXT_FILE = GAME/'game/gui/frontend_main.gui'


def i32(value) -> int:
    return int(value[7:]) if isinstance(value, str) and value.startswith('(int32)') else int(value)


class Menu(GuiEvaluator):
    """Evaluador con lo justo del juego: el menú principal y una lista con su índice."""
    def __init__(self, *, week=True, subscribed=True, hold=False, achievements=0, dlcs=0) -> None:
        super().__init__()
        self.index = 0
        self.sizes = {'ach': achievements, 'dlc': dlcs}
        self.environment.update(
            FrontEndMainView=SimpleNamespace(ShouldShowChallengeCharacter=week, ShouldHoldForCharacters=hold,
                                             IsSteamSubscriptionActive=subscribed,
                                             AccessChallengeAchievements='ach',
                                             GetDlcCollection=SimpleNamespace(GetDlcs='dlc')),
            IntToString=str, Add_int32=lambda a, b: i32(a) + i32(b), Subtract_int32=lambda a, b: i32(a) - i32(b),
            EqualTo_int32=lambda a, b: i32(a) == i32(b), LessThan_int32=lambda a, b: i32(a) < i32(b),
            GreaterThan_int32=lambda a, b: i32(a) > i32(b), GetDataModelSize=lambda model: self.sizes[model],
            IsShiftDown=True, IsCtrlDown=False, IsAltDown=False)
        self.environment['PdxGuiWidget'] = SimpleNamespace()
        tree = parse('widget = {' + main_menu.navigation(False) + '}')
        self.states = {b.get('name'): b for b in tree.children[0].children if b.kind == 'state'}
        self.buttons = {b.get('name'): b for b in tree.children[0].children if b.kind == 'button'}
        self.values.update(aac_active='yes', aac_focus='continue', aac_revision='r', aac_generation='g',
                           aac_ach_i='0', aac_dlc_i='0')
        # Los widgets de cada fila escriben el recuento al crearse; sin filas la variable no existe.
        for name, size in (('aac_ach_n', achievements), ('aac_dlc_n', dlcs)):
            if size:
                self.values[name] = str(size)

    @property
    def focus(self) -> str:
        return self.values['aac_focus']

    def press(self, name: str) -> str:
        self.run(self.states[name])
        return self.focus

    def down(self) -> str:
        return self.press('aac_move_down')

    def up(self) -> str:
        return self.press('aac_move_up')

    def page(self, direction: str) -> str:
        return self.press(f'aac_page_{direction}')

    def row(self, index: int, name: str, handlers: str) -> None:
        """Ejecuta el estado `name` del widget de la fila `index` si su condición se cumple."""
        self.index = index
        self.environment['PdxGuiWidget'].GetIndexInDataModel = index
        block = next(b for b in parse('widget = {' + handlers + '}').children[0].children[0].children
                     if b.kind == 'state' and b.get('name') == name)
        trigger = block.get('trigger_when')
        if trigger is None or eval(trigger[1:-1], {'__builtins__': {}}, self.environment):
            self.run(block)


class NavigationTests(unittest.TestCase):
    def test_sections_in_screen_order(self) -> None:
        self.assertEqual(main_menu.GROUPS, ('menu', 'week', 'socials', 'dlc', 'version'))
        self.assertEqual(main_menu.KEYS['menu'][-2:], ('settings', 'subscription'))
        self.assertEqual(main_menu.KEYS['week'], ('week_name', 'week_date', 'week_coa', 'week_culture', 'week_rite',
                         'week_government', 'week_realm', 'week_difficulty', 'week_ach', 'week_description',
                         'week_start', 'week_rules'))
        self.assertEqual(main_menu.KEYS['socials'], ('social_youtube', 'social_discord'))

    def test_arrows_walk_the_whole_menu_and_stop_at_the_edges(self) -> None:
        menu = Menu()
        walked = [menu.focus] + [menu.down() for _ in range(len(main_menu.KEYS['menu']))]
        self.assertEqual(walked[:-1], list(main_menu.KEYS['menu']))
        self.assertEqual(walked[-1], 'subscription')
        self.assertEqual([menu.up() for _ in range(3)], ['settings', 'account', 'credits'])
        menu.values['aac_focus'] = 'continue'
        self.assertEqual(menu.up(), 'continue')

    def test_subscription_only_while_active(self) -> None:
        # CK3 1.21 solo muestra el botón con la suscripción activa (IsSteamSubscriptionActive).
        menu = Menu(subscribed=False)
        menu.values['aac_focus'] = 'settings'
        self.assertEqual(menu.down(), 'settings')

    def test_page_keys_alternate_sections_and_skip_missing_ones(self) -> None:
        menu = Menu(dlcs=3)
        self.assertEqual([menu.page('down') for _ in range(5)], ['week_name', 'social_youtube', 'dlc', 'version', 'version'])
        self.assertEqual([menu.page('up') for _ in range(5)], ['dlc', 'social_youtube', 'week_name', 'continue', 'continue'])
        no_week = Menu(week=False, dlcs=3)
        self.assertEqual(no_week.page('down'), 'social_youtube')
        no_dlc = Menu(dlcs=0)
        no_dlc.values['aac_focus'] = 'social_discord'
        self.assertEqual(no_dlc.page('down'), 'version')

    def test_page_from_the_middle_of_a_section_goes_to_the_first_item_of_the_next(self) -> None:
        menu = Menu()
        menu.values['aac_focus'] = 'load'
        self.assertEqual(menu.page('down'), 'week_name')
        menu.values['aac_focus'] = 'week_realm'
        self.assertEqual(menu.page('up'), 'continue')
        self.assertEqual(menu.page('down'), 'week_name')

    def test_held_screen_hides_every_new_section(self) -> None:
        menu = Menu(hold=True, dlcs=3)
        self.assertEqual(menu.page('down'), 'version')

    def test_week_panel_order_and_achievements_are_skipped_without_them(self) -> None:
        menu = Menu(achievements=0)
        menu.values['aac_focus'] = 'week_difficulty'
        self.assertEqual(menu.down(), 'week_description')
        menu = Menu(achievements=2)
        menu.values.update(aac_focus='week_difficulty')
        self.assertEqual(menu.down(), 'week_ach')
        self.assertEqual(menu.values['aac_ach_i'], '0')
        self.assertEqual(menu.values['aac_nav'], '')
        menu.values['aac_focus'] = 'week_description'
        self.assertEqual(menu.up(), 'week_ach')
        self.assertEqual(menu.values['aac_ach_i'], 'last')

    def test_moving_inside_a_list_does_not_bump_the_revision_from_the_root(self) -> None:
        # La fila enfocada la bumpea al mover su cursor: si lo hiciera también la raíz, el elemento anterior se
        # repetiría con la revisión nueva antes de que la fila actúe.
        menu = Menu(dlcs=3)
        menu.values.update(aac_focus='dlc', aac_tip='yes')
        revision = menu.values['aac_revision']
        menu.down()
        self.assertEqual(menu.values['aac_revision'], revision)
        self.assertEqual(menu.values['aac_tip'], 'yes')
        self.assertEqual((menu.focus, menu.values['aac_nav']), ('dlc', 'down'))

    def test_every_move_clears_the_tooltip_and_bumps_the_revision(self) -> None:
        menu = Menu()
        menu.values['aac_tip'] = 'yes'
        revision = menu.values['aac_revision']
        menu.down()
        self.assertEqual(menu.values['aac_tip'], '')
        self.assertNotEqual(menu.values['aac_revision'], revision)
        menu.press('aac_tooltip')
        self.assertEqual(menu.values['aac_tip'], 'yes')
        self.assertEqual(menu.focus, 'new')
        self.assertEqual(len(menu.values['aac_revision']), len(revision) + 2)

    def test_shift_v_page_keys_and_arrows_are_bound_to_the_right_shortcuts(self) -> None:
        menu = Menu()
        self.assertEqual({name: b.get('shortcut') for name, b in menu.buttons.items() if name.startswith('aac_key')},
                         {'aac_key_up': '_up', 'aac_key_down': '_down', 'aac_key_page_up': 'zoom_out',
                          'aac_key_page_down': 'zoom_in', 'aac_key_tooltip': '_shift_v'})
        # Mayús+V solo con Mayús: la V sin modificador no es un atajo del menú.
        gate = menu.buttons['aac_key_tooltip'].get('enabled')
        for shift, expected in ((True, True), (False, False)):
            menu.environment['IsShiftDown'] = shift
            menu.values['aac_focus'] = 'continue'
            self.assertEqual(bool(eval(gate[1:-1], {'__builtins__': {}}, menu.environment)), expected)
        shortcuts = (GAME/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        for name, key in (('zoom_out', 'PAGE_UP'), ('zoom_in', 'PAGE_DOWN'), ('_shift_v', 'shift+v')):
            self.assertRegex(shortcuts, rf'{name}\s*=\s*"{re.escape(key)}"')

    def test_intro_stays_blocked_outside_continue_and_new_game(self) -> None:
        menu = Menu()
        gate = menu.buttons['aac_block_confirm'].get('enabled')
        for focus, blocked in (('continue', False), ('new', False), ('week_start', True), ('dlc', True),
                               ('subscription', True), ('settings', True)):
            menu.values['aac_focus'] = focus
            self.assertEqual(bool(eval(gate[1:-1], {'__builtins__': {}}, menu.environment)), blocked, focus)


class ListTests(unittest.TestCase):
    def handlers(self, key: str) -> str:
        item = next(item for item in main_menu.NEW_ITEMS if item.key == key)
        return main_menu.list_handlers(item, main_menu.MODELS[item.listed])

    def test_dlc_cursor_moves_inside_the_list_and_stops_at_both_ends(self) -> None:
        menu = Menu(dlcs=3)
        menu.values.update(aac_focus='dlc', aac_dlc_i='0', aac_tip='yes')
        handlers = self.handlers('dlc')
        walked = []
        for _ in range(4):
            menu.values['aac_nav'] = 'down'
            for index in range(3):
                menu.row(index, 'aac_dlc_move_down', handlers)
            walked.append(menu.values['aac_dlc_i'])
        self.assertEqual(walked, ['1', '2', '2', '2'])
        self.assertEqual(menu.values['aac_revision'], 'r' * 5)  # una vez por cada pulsación, también en el extremo
        for expected in ('1', '0', '0'):
            menu.values['aac_nav'] = 'up'
            for index in range(3):
                menu.row(index, 'aac_dlc_move_up', handlers)
            self.assertEqual(menu.values['aac_dlc_i'], expected)
        self.assertEqual(menu.focus, 'dlc')
        self.assertEqual(menu.values['aac_nav'], '')

    def test_achievements_exit_the_list_by_both_ends(self) -> None:
        menu = Menu(achievements=2)
        handlers = self.handlers('week_ach')
        menu.values.update(aac_focus='week_ach', aac_ach_i='1', aac_nav='down')
        for index in range(2):
            menu.row(index, 'aac_ach_move_down', handlers)
        self.assertEqual(menu.focus, 'week_description')
        menu.values.update(aac_focus='week_ach', aac_ach_i='0', aac_nav='up')
        for index in range(2):
            menu.row(index, 'aac_ach_move_up', handlers)
        self.assertEqual(menu.focus, 'week_difficulty')

    def test_arriving_from_below_lands_on_the_last_row(self) -> None:
        menu = Menu(achievements=3)
        menu.values.update(aac_focus='week_ach', aac_ach_i='last')
        handlers = self.handlers('week_ach')
        for index in range(3):
            menu.row(index, 'aac_ach_resolve', handlers)
        self.assertEqual(menu.values['aac_ach_i'], '2')

    def test_count_is_written_by_the_row_widgets(self) -> None:
        menu = Menu(dlcs=7)
        menu.row(0, 'aac_dlc_count', self.handlers('dlc'))
        self.assertEqual(menu.values['aac_dlc_n'], '7')


class MessageTests(unittest.TestCase):
    """El mensaje AAC1 de los elementos nuevos, evaluado con textos del juego simulados y decodificado."""
    TEXTS = {'youtube_tooltip': '\x15T ¡Suscríbete a nuestro canal de YouTube!\x15!\nObtén más información.\n\n'
                                '\x15P \x15I Haz clic para abrir la página web\x15!\x15!',
             'BOOKMARK_CHARACTER_CULTURE': 'Cultura: \x15high francesa\x15!', 'subscription_active': 'Suscripción activa'}

    def evaluate(self, item: main_menu.Item, available: str = "'(bool)yes'", **values) -> bytes:
        text = main_menu.annotation(SESSION, item.key, item.identity, item.section, available, item.label,
                                    item.description, item.tooltip, listed=item.listed)
        block = next(b for b in parse('widget = {' + text + '}').descendants() if b.get('name') == f'aac_publish_{item.identity}')
        state = next(b for b in block.children if b.kind == 'state')
        engine = Menu()
        engine.environment.update(
            Localize=lambda key: self.TEXTS[key],
            BookmarkCharacter=SimpleNamespace(GetCultureName='francesa'))
        engine.values.update({'aac_focus': item.key, 'aac_generation': 'g', 'aac_revision': 'rr', **values})
        engine.run(state)
        wire = engine.values['aac_pending'].split('|AAC_END|')[0].removeprefix('help help AAC1|')
        return PREFIX + wire.encode() + END

    def decoder(self) -> Decoder:
        controls = {item.identity: (item.key, item.section) for item in main_menu.NEW_ITEMS}
        controls[main_menu.SUBSCRIPTION.identity] = (main_menu.SUBSCRIPTION.key, main_menu.SUBSCRIPTION.section)
        return Decoder(SESSION, controls)

    def item(self, key: str) -> main_menu.Item:
        return next(item for item in (main_menu.SUBSCRIPTION, *main_menu.NEW_ITEMS) if item.key == key)

    def test_plain_move_reads_only_the_label(self) -> None:
        decoder = self.decoder()
        [entry] = decoder.feed(self.evaluate(self.item('social_youtube')))
        self.assertEqual((entry.name, entry.speech, entry.section, entry.tooltip), ('YouTube', 'YouTube', 'socials', False))
        self.assertFalse(decoder.errors)

    def test_shift_v_reads_the_tooltip_cleaned_in_one_flow(self) -> None:
        decoder = self.decoder()
        [entry] = decoder.feed(self.evaluate(self.item('social_youtube'), aac_tip='yes'))
        self.assertTrue(entry.tooltip)
        self.assertEqual(entry.speech, '¡Suscríbete a nuestro canal de YouTube! Obtén más información. '
                                       'Haz clic para abrir la página web')
        self.assertFalse(decoder.errors)

    def test_item_without_a_tooltip_says_so(self) -> None:
        [entry] = self.decoder().feed(self.evaluate(self.item('subscription'), aac_tip='yes'))
        self.assertEqual(entry.speech, 'Sin información adicional.')

    def test_shift_v_on_a_disabled_option_keeps_it_disabled(self) -> None:
        # LoadWatch anuncia «Continuando partida» con Intro si el último elemento está habilitado.
        decoder = self.decoder()
        [entry] = decoder.feed(self.evaluate(self.item('social_youtube'), "'(bool)no'", aac_tip='yes'))
        self.assertTrue(entry.tooltip)
        self.assertFalse(entry.enabled)
        [entry] = decoder.feed(self.evaluate(self.item('social_youtube'), "'(bool)yes'", aac_tip='yes'))
        self.assertTrue(entry.enabled)

    def test_a_pipe_inside_a_tooltip_does_not_drop_the_message(self) -> None:
        wire = PREFIX + f'{SESSION}|main|g|rr|dlc|aac_main_dlc|dlc|tooltip|Nombre|Primera parte | segunda parte|'.encode() + END
        [entry] = Decoder(SESSION, {'aac_main_dlc': ('dlc', 'dlc')}).feed(wire)
        self.assertEqual(entry.speech, 'Primera parte | segunda parte|')

    def test_version_has_no_heading_because_its_text_already_says_it(self) -> None:
        self.assertNotIn('version', HEADINGS)

    def test_texts_are_built_from_data_functions_not_from_context_dependent_keys(self) -> None:
        # Primera prueba: Localize('CHALLENGE_CHARACTER_INFO') daba «Data error in loc string» y salía «,».
        [entry] = self.decoder().feed(self.evaluate(self.item('week_culture')))
        self.assertEqual(entry.name, 'Cultura: francesa')
        for item in (*main_menu.NEW_ITEMS, main_menu.SUBSCRIPTION):
            for expression in (item.label, item.tooltip):
                for key in re.findall(r"Localize\('(\w+)'\)", expression):
                    self.assertNotIn(key, ('CHALLENGE_CHARACTER_INFO', 'BOOKMARK_CHARACTER_CULTURE', 'BOOKMARK_CHARACTER_RELIGION',
                                           'BOOKMARK_CHARACTER_GOVERNMENT', 'BOOKMARK_CHARACTER_REALM',
                                           'BOOKMARK_CHARACTER_DIFFICULTY', 'DLC_BUTTON_TOOLTIP', 'CHALLENGE_ACHIEVEMENT_TOOLTIP'))
        self.assertNotIn('FRONTEND_CONTINUE_TT', main_menu.continue_tooltip())

    def test_chained_styles_do_not_leave_words_in_the_name(self) -> None:
        wire = PREFIX + (f'{SESSION}|main|g|rr|week_name|aac_main_week_name|week|enabled|'
                         '\x15high;bold Conde Renaud\x15!, \x15medium 47\x15!|').encode() + END
        [entry] = Decoder(SESSION, {'aac_main_week_name': ('week_name', 'week')}).feed(wire)
        self.assertEqual(entry.name, 'Conde Renaud, 47')

    def test_heading_when_the_section_changes_but_not_for_the_first_item_or_a_tooltip(self) -> None:
        decoder = self.decoder()
        [entry] = decoder.feed(self.evaluate(self.item('week_culture')))
        self.assertEqual(announcement(entry, 'utilities'), 'Personaje de la semana. Cultura: francesa')
        self.assertEqual(announcement(entry, 'week'), 'Cultura: francesa')
        self.assertEqual(announcement(entry, None), 'Cultura: francesa')
        [tip] = decoder.feed(self.evaluate(self.item('week_culture'), aac_tip='yes'))
        self.assertEqual(announcement(tip, 'utilities'), tip.speech)

    def test_original_menu_sections_are_announced_when_they_change(self) -> None:
        decoder = Decoder(SESSION, {'host_button_online': ('host', 'multi')})
        wire = PREFIX + f'{SESSION}|main|g|rr|host|host_button_online|multi|enabled|Organizar partida|'.encode() + END
        [entry] = decoder.feed(wire)
        self.assertEqual(announcement(entry, 'single'), 'Multijugador. Organizar partida')
        self.assertEqual(announcement(entry, 'multi'), 'Organizar partida')

    def test_disabled_option_keeps_its_automatic_reason(self) -> None:
        decoder = Decoder(SESSION, {'host_button_online': ('host', 'multi')})
        wire = PREFIX + (f'{SESSION}|main|g|rr|host|host_button_online|multi|disabled|Organizar partida|'
                         'Servicio no disponible.').encode() + END
        [entry] = decoder.feed(wire)
        self.assertEqual(entry.speech, 'Organizar partida. No disponible. Servicio no disponible.')

    def test_multi_line_labels_become_one_flow(self) -> None:
        wire = PREFIX + f'{SESSION}|main|g|rr|version|aac_main_version|version|enabled|Versión del juego: Crozier (1.20.1.2)\nSuma de verificación MJ: a858 (modificado)|'.encode() + END
        decoder = Decoder(SESSION, {'aac_main_version': ('version', 'version')})
        [entry] = decoder.feed(wire)
        self.assertEqual(entry.name, 'Versión del juego: Crozier (1.20.1.2). Suma de verificación MJ: a858 (modificado)')

    def test_headings_match_between_generator_and_companion(self) -> None:
        self.assertEqual(set(main_menu.HEADINGS), set(HEADINGS))

    def test_a_tooltip_request_is_a_new_message_for_the_focus_filter(self) -> None:
        decoder = self.decoder()
        first = decoder.feed(self.evaluate(self.item('social_youtube'), aac_revision='rr'))[0]
        second = decoder.feed(self.evaluate(self.item('social_youtube'), aac_revision='rrr', aac_tip='yes'))[0]
        focus = Focus()
        self.assertTrue(focus.accept(first))
        self.assertTrue(focus.accept(second))


class SourceTests(unittest.TestCase):
    def test_every_anchor_exists_exactly_once_in_the_installed_game(self) -> None:
        source = CONTEXT_FILE.read_text(encoding='utf-8-sig')
        tree = parse(source)
        hosts = main_menu.anchors(tree)
        wanted = {item.key for item in (main_menu.SUBSCRIPTION, *main_menu.NEW_ITEMS)}
        self.assertEqual(set(hosts), wanted)
        self.assertEqual(hosts['week_ach'].kind, 'container')
        self.assertEqual(hosts['dlc'].kind, 'dlc_button')
        apply_edits(source, main_menu.edits(tree, SESSION))

    def test_labels_and_tooltips_use_the_game_keys(self) -> None:
        text = ''.join(path.read_text(encoding='utf-8-sig') for path in (GAME/'game/localization/spanish').rglob('*.yml'))
        for item in main_menu.NEW_ITEMS:
            for expression in (item.label, item.tooltip):
                names = re.findall(r"Localize\('(\w+)'\)", expression)
                for pair in re.findall(r"SelectLocalization\([^']*'(\w+)', '(\w+)'\)", expression):
                    names.extend(pair)
                for name in names:
                    self.assertRegex(text, rf'(?m)^ {re.escape(name)}:', f'{item.key}: {name}')

    def test_cutf8string_texts_are_converted_before_concatenating(self) -> None:
        # Concatenate descarta en silencio una CUTF8String: «Continuar» dejó de leerse en la segunda prueba (0.6.22).
        expressions = [main_menu.continue_tooltip(), *(e for i in main_menu.NEW_ITEMS for e in (i.label, i.tooltip))]
        for expression in expressions:
            for name in re.findall(r'(SaveGameItem\.Get(?:Name|PlayerName|TitleName)|GUIAchievement\.Get(?:Name|Description))', expression):
                self.assertIn(f'GetString_CUTF8String({name})', expression)
                self.assertEqual(expression.count(name), expression.count(f'GetString_CUTF8String({name})'))

    def test_original_tooltips_come_from_the_native_buttons(self) -> None:
        source = CONTEXT_FILE.read_text(encoding='utf-8-sig')
        text = menu_annotation(next(c for c in controls(source, parse(source)) if c.identity == 'continue_button'), SESSION)
        for marker in ('SaveGameItem.GetPlayerName', 'SaveGameItem.GetDate.GetString', 'LOAD_IRONMAN_TOOLTIP', 'SaveGameItem.GetMissingDLCInfo',
                       'GetAchievementBlockingGameRulesInfo', 'ACHIEVEMENTS_DISABLED_SAVEGAME'):
            self.assertIn(marker, text)

    def test_generation_adds_the_new_controls_and_keeps_every_native_action(self) -> None:
        import tempfile
        import uuid
        original = parse(CONTEXT_FILE.read_text(encoding='utf-8-sig'))
        before = [p.value for b in original.descendants() for p in b.properties if p.key == 'onclick']
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            manifest = generate(GAME, output, str(uuid.uuid4()), False)
            result = parse((output/'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
        after = [p.value for b in result.descendants() for p in b.properties if p.key == 'onclick']
        for action in before:
            self.assertIn(action, after)
        identities = {c['identity']: (c['logical_id'], c['section']) for c in manifest['controls']}
        for item in (main_menu.SUBSCRIPTION, *main_menu.NEW_ITEMS):
            self.assertEqual(identities[item.identity], (item.key, item.section))
        self.assertEqual(len(manifest['controls']), 15 + 1 + len(main_menu.NEW_ITEMS))
        bound = {b.get('name'): b.get('shortcut') for b in result.descendants() if b.get('shortcut') in ('zoom_in', 'zoom_out', '_shift_v')}
        self.assertEqual(bound, {'aac_key_page_up': 'zoom_out', 'aac_key_page_down': 'zoom_in', 'aac_key_tooltip': '_shift_v'})


if __name__ == '__main__':
    unittest.main()
