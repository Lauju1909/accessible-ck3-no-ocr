"""0.8.1: Cargar y Configuración desde el menú principal (Intro en el menú, hoja de la vista de cargar y emisor propio)."""
from pathlib import Path
import re
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import front_load_sheet as fl  # noqa: E402
import front_sheet  # noqa: E402
from generation_cache import generate  # noqa: E402
from gui_source import parse  # noqa: E402
import main_menu  # noqa: E402
from new_game import confirm_receiver  # noqa: E402
import pause_load_sheet as pl  # noqa: E402
import settings_sheet as ss  # noqa: E402
from sheet_harness import SheetHarness  # noqa: E402
from test_gui_diagnostics import GuiEvaluator  # noqa: E402
from test_pause_save_load import LOC, Live, save_item  # noqa: E402

SESSION = 'front-test'


def evaluate(engine: GuiEvaluator, expression: str):
    return eval(expression, {'__builtins__': {}}, engine.environment)


class FrontLoadSheetTests(unittest.TestCase):
    """La hoja de cargar del menú de pausa, viva con la marca de la vista del menú principal y sin partida empezada."""

    def setUp(self):
        self.calls = []
        self.items = [save_item('antigua'), save_item('rota', IsValid=False, HasMissingDLCs=True)]
        self.view = Live(GetSaveGames=self.items, ShouldShowInvalidSavegames=False, HasSelectedSavegame=False,
                         GetSelectedSavegame=self.items[0],
                         live={'OnLoadSavedGameButton': lambda: self.calls.append('load'),
                               'OnShowInvalidSavegames': lambda: self.calls.append('invalid')})
        decoder = {'sheets': {fl.SHEET.window: campaign_sheets.manifest_entry(fl.SPEC, pl.contract())}}
        self.h = SheetHarness(self, fl.SHEET, SESSION, {'FrontEndLoadView.GetSaveGames': 'SaveGameItem'},
                              {'FrontEndLoadView.GetSelectedSavegame': 'SaveGameItem'}, decoder=decoder,
                              environment=dict(HasGameStartedForTheFirstTime=False, FrontEndLoadView=self.view,
                                               Localize=lambda key: LOC.get(key, key), GetString_CUTF8String=lambda text: text,
                                               PdxGuiTriggerAllAnimations=lambda name: None))
        self.h.e.values[fl.OPEN] = 'yes'

    def open(self):
        self.h.claim()
        return self.h.speak()

    def test_it_opens_outside_the_game_and_walks_like_the_pause_menu_window(self):
        self.assertEqual(self.open(), 'Cargar partida. antigua, Ragnar. 1 de 2.')
        self.assertEqual([self.h.speak('_down') for _ in range(5)], [
            'rota, Ragnar, no válida, faltan DLC.', 'Mostrar partidas no válidas: no.', 'Volver, tecla Escape.',
            'Borrar todas las partidas, solo con el ratón.', 'Cargar, tecla Control Intro, no disponible.'])

    def test_enter_chooses_and_ctrl_enter_loads_only_a_loadable_choice(self):
        self.open()
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual((self.calls, self.h.e.values['aac_fl_said']), ([], 'Elige primero una partida'))
        self.h.press('confirm')
        self.assertEqual(self.items[0].selected, ['antigua'])
        self.view.HasSelectedSavegame = True
        self.h.e.values[fl.READY] = 'yes'
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual((self.calls, self.h.e.values['aac_fl_said']), (['load'], 'Cargando partida'))
        self.assertEqual(self.h.announce(), 'Cargando partida.')

    def test_it_is_silent_without_the_mark_of_its_view(self):
        self.open()
        self.h.e.values[fl.OPEN] = ''
        self.assertEqual([b.get('name') for b, _ in self.h.live() if b.kind == 'button'], [])
        self.assertFalse(self.h.evaluate(parse(fl.SHEET.hud_widgets(SESSION)).children[0].get('visible')))

    def test_adapted_view_marks_its_opening_cedes_enter_and_leaves_the_return_mark(self):
        source = (GAME / fl.SOURCE).read_text(encoding='utf-8-sig')
        adapted = fl.adapt(source, SESSION)
        tree = parse(adapted)
        root = next(b for b in tree.children if b.get('name') == fl.ROOT)
        states = {b.get('name'): adapted[b.opening:b.closing] for b in root.children if b.kind == 'state'}
        self.assertIn("on_start = \"[GetVariableSystem.Set('aac_fl_open', '')]\"", states['_show'])
        self.assertIn("on_finish = \"[GetVariableSystem.Set('aac_fl_open', 'yes')]\"", states['_show'])
        self.assertIn("on_start = \"[GetVariableSystem.Set('aac_fl_open', '')]\"", states['_hide'])
        self.assertIn('trigger_on_create = yes', states['aac_fl_create'])
        self.assertIn("Set('aac_fl_char', '')", states['aac_fl_create'])
        load = next(b for b in tree.descendants() if b.get('name') == 'load_button')
        self.assertEqual(load.get('enabled'), f'[And(Not( SaveGameItem.HasMissingDLCs ), Not({fl.LIVE}))]')
        back = next(b for b in tree.descendants() if fl.ON_BACK in [p.value for p in b.properties if p.key == 'onclick'])
        self.assertEqual([p.value for p in back.properties if p.key == 'onclick'],
                         ["[GetVariableSystem.Set('aac_return_sub', 'load')]", fl.ON_BACK])
        # Un único emisor en la vista y ningún widget de la hoja depende de la partida.
        self.assertEqual(adapted.count('ExecuteConsoleCommand'), 1)
        added = adapted.replace(source, '')
        for block in tree.descendants():
            if (block.get('name') or '').startswith('aac_'):
                self.assertNotIn('HasGameStartedForTheFirstTime', adapted[block.opening:block.closing], block.get('name'))
        self.assertTrue(added)


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        tree = parse(front_sheet.transport('aac_t_', "GetVariableSystem.HasValue('aac_t_open', 'yes')", 'aac_t_box'))
        self.root = tree.children[0]
        self.states = {b.get('name'): b for b in self.root.children if b.kind == 'state'}
        self.emitter = next(b for b in self.root.children if b.kind == 'widget')

    def ready(self):
        return evaluate(self.e, self.emitter.get('visible')[1:-1])

    def test_it_sends_the_outbox_once_and_waits_four_ticks_before_the_next_command(self):
        self.e.values.update(aac_t_box='help help AACPL1|uno|AAC_END|', aac_t_cool='')
        self.assertTrue(self.ready())
        self.e.run(next(b for b in self.emitter.children if b.kind == 'state'))
        self.assertEqual(len(self.e.commands), 1)
        # 0.9.2: el idioma del juego va delante del relleno (gui_text.language_pad).
        self.assertTrue(self.e.commands[0].startswith('help help AACPL1|uno|AAC_END| AACLANG=spanish xxxx'))
        self.assertEqual((self.e.values['aac_t_box'], self.e.values['aac_t_cool']), ('', 'cccc'))
        self.e.values['aac_t_box'] = 'dos'
        for remaining in ('ccc', 'cc', 'c'):
            self.e.run(self.states['aac_t_clock_step'])
            self.assertEqual(self.e.values['aac_t_cool'], remaining)
            self.assertFalse(self.ready())
        self.e.run(self.states['aac_t_clock_step'])
        self.assertTrue(self.ready())

    def test_showing_it_again_hides_the_emitter_so_its_show_runs_anew(self):
        self.e.values.update(aac_t_box='pendiente', aac_t_cool='')
        self.e.run(self.states['_show'])
        self.assertFalse(self.ready())
        self.assertEqual(self.states['_show'].get('next'), 'aac_t_clock_step')
        self.assertEqual(self.e.values['aac_t_box'], 'pendiente')


class MainMenuEntryTests(unittest.TestCase):
    def block(self, confirmable, **values):
        # Sesión 45e62499: en la raíz del menú no existe FrontEndLoadView; el bloqueo solo puede leer variables.
        engine = GuiEvaluator()
        engine.values.update(aac_active='yes', **values)
        tree = parse('widget = {' + main_menu.navigation(False, confirmable) + '}')
        guard = next(b for b in tree.descendants() if b.get('name') == 'aac_block_confirm')
        return evaluate(engine, guard.get('enabled')[1:-1])

    def test_enter_is_released_for_load_and_settings_only_with_the_sheets(self):
        for focus in ('load', 'settings'):
            self.assertTrue(self.block(main_menu.CONFIRMABLE, aac_focus=focus))
            self.assertFalse(self.block(main_menu.OPENABLE, aac_focus=focus))
        self.assertTrue(self.block(main_menu.OPENABLE, aac_focus='credits'))
        self.assertFalse(self.block(main_menu.OPENABLE, aac_focus='continue'))
        guard = next(b for b in parse('widget = {' + main_menu.navigation(False, main_menu.OPENABLE) + '}').descendants()
                     if b.get('name') == 'aac_block_confirm')
        self.assertNotIn('FrontEnd', guard.get('enabled'))

    def test_without_saves_enter_on_load_is_blocked_from_the_disabled_button(self):
        blocker = parse(main_menu.block_receiver('load')).children[0]
        self.assertEqual((blocker.get('shortcut'), blocker.get('onclick')), ('confirm', '[NOP]'))
        engine = GuiEvaluator()
        engine.values.update(aac_active='yes', aac_focus='load')
        self.assertTrue(evaluate(engine, blocker.get('enabled')[1:-1]))
        engine.values['aac_focus'] = 'new'
        self.assertFalse(evaluate(engine, blocker.get('enabled')[1:-1]))

    def test_receivers_suspend_the_menu_cursor_before_the_native_action(self):
        mark = "onclick = \"[GetVariableSystem.Set('aac_cfg_front', 'yes')]\""
        settings = parse(confirm_receiver('settings', (mark,))).children[0]
        self.assertEqual([p.value for p in settings.properties if p.key == 'onclick'],
                         ["[GetVariableSystem.Clear('aac_active')]", "[GetVariableSystem.Set('aac_cfg_front', 'yes')]",
                          '[FrontEndMainView.OnSettings]'])
        load = parse(confirm_receiver('load')).children[0]
        self.assertEqual([p.value for p in load.properties if p.key == 'onclick'],
                         ["[GetVariableSystem.Clear('aac_active')]", '[FrontEndMainView.OnLoad]'])

    def test_coming_back_from_a_child_view_keeps_the_cursor_and_moving_drops_the_saved_notice(self):
        from test_main_menu import Menu
        menu = Menu()
        menu.values.update(aac_return_sub='load')
        menu.run(menu.states['aac_initialize'])
        self.assertEqual(menu.focus, 'load')
        self.assertNotIn('aac_return_sub', menu.values)
        menu.values[main_menu.SAVED] = 'Configuración guardada. '
        menu.down()
        self.assertEqual(menu.values[main_menu.SAVED], '')
        menu.values[main_menu.SAVED] = 'Configuración guardada. '
        menu.page('down')
        self.assertEqual(menu.values[main_menu.SAVED], '')


class ReturnWatchTests(unittest.TestCase):
    def test_a_pending_return_mark_is_applied_once_and_a_consumed_one_does_nothing(self):
        engine = GuiEvaluator()
        fired = []
        engine.environment['PdxGuiWidget'] = Live(live={}, TriggerAnimation=fired.append)
        states = {b.get('name'): b for b in parse(main_menu.return_watch()).descendants() if b.kind == 'state'}
        watch = states['aac_return_watch_when']
        self.assertFalse(evaluate(engine, watch.get('trigger_when')[1:-1]))
        engine.values.update(aac_return_sub='load', aac_generation='g', aac_revision='rr', aac_pending='viejo')
        self.assertTrue(evaluate(engine, watch.get('trigger_when')[1:-1]))
        engine.run(watch)
        self.assertEqual(fired, ['aac_return_apply'])
        engine.run(states['aac_return_apply'])
        self.assertEqual((engine.values['aac_generation'], engine.values['aac_revision'], engine.values['aac_active'],
                          engine.values['aac_pending']), ('gg', 'r', 'yes', ''))
        self.assertNotIn('aac_return_sub', engine.values)
        # El _show del menú ya consumió la marca: el vigilante no toca nada.
        engine.run(watch)
        self.assertEqual(fired[-1], 'aac_return_skip')
        self.assertEqual([p.key for p in states['aac_return_skip'].properties if p.key == 'on_finish'], ['on_finish'])


class FrontSettingsTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.e.environment.update(HasGameStartedForTheFirstTime=False, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
                                  HasOpenResetReactiveTutorialPopup=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)
        self.widgets = parse(ss.front_widgets(SESSION))
        self.states = {b.get('name'): b for b in self.widgets.descendants() if b.kind == 'state'}

    def test_settings_are_live_outside_the_game_only_with_the_main_menu_mark(self):
        self.e.values['aac_cfg_open'] = 'yes'
        self.assertFalse(evaluate(self.e, ss.CFG_BASE))
        self.e.values[ss.FRONT_FLAG] = 'yes'
        self.assertTrue(evaluate(self.e, ss.CFG_BASE))
        self.e.values['aac_cfg_open'] = ''
        self.assertFalse(evaluate(self.e, ss.CFG_BASE))

    def test_main_menu_hosts_the_driver_the_announcer_and_a_single_emitter(self):
        names = [b.get('name') for b in self.widgets.children]
        self.assertEqual(names, ['aac_front_settings', 'aac_cfg_announcer', 'aac_cfgf_transport', 'aac_front_settings_watch'])
        for block in self.widgets.children:
            self.assertEqual(block.get('visible'), f'[{ss.FRONT}]')
        self.assertEqual(ss.front_widgets(SESSION).count('ExecuteConsoleCommand'), 1)
        start = self.states['aac_cfg_round_start_when']
        self.e.values.update(aac_cfg_open='yes', aac_cfg_due='yes')
        self.assertFalse(evaluate(self.e, start.get('trigger_when')[1:-1]))
        self.e.values[ss.FRONT_FLAG] = 'yes'
        self.assertTrue(evaluate(self.e, start.get('trigger_when')[1:-1]))

    def test_closing_gives_the_cursor_back_when_the_native_submenu_mark_disappears(self):
        # Sesión 45e62499: la vuelta por el _hide de la ventana y un trigger_when del menú nunca corrió.
        watch = next(b for b in self.widgets.children if b.get('name') == 'aac_front_settings_watch')
        step = next(b for b in watch.children if (b.get('name') or '').endswith('_step'))
        back = next(b for b in watch.children if b.kind == 'widget')
        closed = lambda: evaluate(self.e, back.get('visible')[1:-1])
        self.e.values.update({ss.FRONT_FLAG: 'yes', 'aac_generation': 'gg', 'aac_revision': 'rrr', 'aac_pending': 'viejo',
                              'aac_cfg_open': 'yes'})
        self.e.run(step)
        self.assertFalse(closed(), 'durante el fundido de apertura aún no hay pause_submenu: no es un cierre')
        self.e.values['pause_submenu'] = 'settings'
        self.e.run(step)
        self.assertFalse(closed())
        del self.e.values['pause_submenu']
        self.assertTrue(closed())
        state = next(b for b in back.children if b.kind == 'state')
        self.assertEqual((state.get('name'), state.get('duration')), ('_show', '0.25'))
        self.e.run(state)
        self.assertEqual([self.e.values[name] for name in ('aac_generation', 'aac_revision', 'aac_active', 'aac_pending',
                                                           ss.FRONT_FLAG, ss.FRONT_SEEN, 'aac_cfg_open')],
                         ['ggg', 'r', 'yes', '', '', '', ''])
        self.assertFalse(closed())

    def test_the_window_does_not_clear_the_main_menu_mark_itself(self):
        from build_mod import GAME as game
        source = ss.adapt_setting_types((game / ss.SOURCE).read_text(encoding='utf-8-sig'), SESSION)
        self.assertNotIn(ss.FRONT_FLAG + "', ''", source)


class FrontGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name)
        cls.manifest = generate(GAME, cls.output, str(uuid.uuid4()), False)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def read(self, relative):
        return (self.output / relative).read_text(encoding='utf-8-sig')

    def test_main_menu_opens_both_with_enter_and_marks_settings_on_its_own_button(self):
        source = self.read('gui/frontend_main.gui')
        tree = parse(source)
        names = {b.get('name') for b in tree.descendants()}
        for name in ('aac_confirm_load', 'aac_confirm_settings', 'aac_block_load', 'aac_front_settings', 'aac_cfgf_transport',
                     'aac_front_settings_watch', 'aac_front_settings_back',
                     'aac_return_watch'):
            self.assertIn(name, names)
        native = next(b for b in tree.descendants() if b.kind == 'button_group'
                      and '[FrontEndMainView.OnSettings]' in [p.value for p in b.properties if p.key == 'onclick'])
        self.assertEqual([p.value for p in native.properties if p.key == 'onclick'],
                         ["[GetVariableSystem.Clear('aac_active')]", "[GetVariableSystem.Set('aac_cfg_front', 'yes')]",
                          '[FrontEndMainView.OnSettings]'])
        receiver = next(b for b in tree.descendants() if b.get('name') == 'aac_confirm_load')
        self.assertEqual(receiver.parent.get('name'), 'load_game_button')
        guard = next(b for b in tree.descendants() if b.get('name') == 'aac_block_confirm')
        self.assertNotIn('FrontEndLoadView', guard.get('enabled'))
        self.assertIn("Not(GetVariableSystem.HasValue('aac_focus', 'load'))", guard.get('enabled'))
        idle = next(b for b in tree.descendants() if b.get('name') == 'aac_block_load')
        self.assertEqual(idle.parent.get('name'), 'load_game_button_disabled')
        # El emisor del menú y el de Configuración: dos llamadas a la consola, nunca vivas a la vez (aac_active).
        self.assertEqual(source.count('ExecuteConsoleCommand'), 2)
        self.assertIn(f"GetVariableSystem.Get('{ss.SAVED}')", source)
        self.assertEqual(self.manifest['front_menus']['load']['protocol'], 'AACPL1')
        self.assertEqual(self.manifest['version'], '0.10.0-experimental')

    def test_load_view_is_generated_with_the_event_guards_and_settings_window_still_never_calls_the_console(self):
        load = self.read('gui/frontend_load.gui')
        self.assertIn('aac_front_load_sheet', load)
        self.assertEqual(load.count('ExecuteConsoleCommand'), 1)
        settings = self.read('gui/settings/setting_types.gui')
        self.assertNotIn('ExecuteConsoleCommand', settings)
        # La ventana de cargar de la partida no cambia de contexto ni de cesión.
        pause = self.read('gui/frontend_ingame_menu.gui')
        self.assertIn('aac_pause_load_sheet', pause)
        self.assertNotIn('aac_fl_', pause)


if __name__ == '__main__':
    unittest.main()
