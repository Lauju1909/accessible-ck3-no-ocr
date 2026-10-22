"""0.6.1: menú de pausa (Escape) con el motor de hojas: recorrido, bloqueos, teclas del juego anunciadas y aislamiento."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
import campaign_sheets  # noqa: E402
from gui_source import parse  # noqa: E402
import pause_menu_sheet as pm  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import BINDINGS, GAME, GUI, SESSION, harness  # noqa: E402

LOC = {
    'RESUME': 'Continuar', 'SAVE_GAME': 'Guardar partida', 'LOAD_GAME': 'Cargar partida', 'OPEN_LOBBY': 'Abrir para multijugador',
    'FRONTEND_SWITCH_CHARACTER': 'Cambiar personaje', 'ACCOUNT': 'Cuenta', 'SETTINGS': 'Configuración',
    'ACHIEVEMENTS_LABEL': 'Logros', 'GAME_RULES': 'Reglas de juego', 'IRONMAN_ENABLED': 'Ironman activado',
    'IRONMAN_DISBLED': 'Ironman desactivado', 'IRONMAN_PAUSE_MENU_EXPLANATION': 'La partida se guarda automáticamente.',
    'VERSION_SHORT': 'Crozier (1.20.1.2)', 'INGAME_MENU_SWITCH_CHARACTER': 'Cambiar de personaje desactiva los logros',
    'ACHIEVEMENTS_ENABLED': 'Se puede desbloquear logros', 'ACHIEVEMENTS_DISABLED': 'No se puede desbloquear logros',
}


class PauseMenuTests(unittest.TestCase):
    def setUp(self):
        self.menu = Obj(CanLoadIngame=True, LoadIngameTooltip='Cargar otra partida', IsLobbyOpen=False,
                        GetExitName='Salir de la partida')
        self.env = dict(IsPauseMenuShown=True, IsIronmanEnabled=False, GameIsMultiplayer=False, CanOpenLobby=True,
                        GetOpenLobbyTooltip='Abre la partida a otros jugadores', AreAchievementsAvailable=True,
                        GetAchievementsAvailableString='Logros disponibles hoy', CanGetAchievements=True,
                        Localize=lambda key: LOC.get(key, key), PauseMenu=self.menu)
        self.h = harness(self, pm, {}, {}, **self.env)

    def open(self):
        self.h.claim()
        return self.h.speak()

    def walk(self, count: int) -> list[str]:
        return [self.h.speak('_down') for _ in range(count)]

    def test_opens_with_its_name_and_walks_every_row_in_window_order(self):
        self.assertEqual(self.open(), 'Menú de pausa. Continuar, tecla Escape.')
        self.assertEqual(self.walk(10), [
            'Guardar partida, tecla 1.', 'Cargar partida, tecla 2.', 'Abrir para multijugador.',
            'Cambiar personaje, tecla 3.', 'Salir de la partida.', 'Cuenta.', 'Configuración, tecla 0.', 'Logros.',
            'Reglas de juego.', 'Ironman desactivado. Logros disponibles.'])
        self.assertEqual(self.walk(2), ['Crozier (1.20.1.2).', 'Crozier (1.20.1.2).'])
        self.assertEqual(self.h.speak('_up'), 'Ironman desactivado. Logros disponibles.')

    def test_ironman_adds_its_row_and_hides_save_and_switch(self):
        self.h.e.environment['IsIronmanEnabled'] = True
        self.assertEqual(self.open(), 'Menú de pausa. Continuar, tecla Escape.')
        self.assertEqual(self.walk(3), ['Ironman activado. La partida se guarda automáticamente.', 'Cargar partida, tecla 2.',
                                        'Salir de la partida.'])

    def test_blocked_items_say_not_available_and_shift_v_gives_the_reason(self):
        self.menu.CanLoadIngame = False
        self.env['AreAchievementsAvailable'] = False
        self.h.e.environment['AreAchievementsAvailable'] = False
        self.open()
        self.assertEqual(self.walk(2)[1], 'Cargar partida, tecla 2, no disponible.')
        self.assertEqual(self.h.speak('_shift_v', IsShiftDown=True), 'Cargar otra partida')
        for _ in range(5):
            self.h.speak('_down')
        self.assertEqual(self.h.speak('_down'), 'Logros, no disponible.')
        self.assertEqual(self.h.speak('_shift_v', IsShiftDown=True), 'Logros disponibles hoy')

    def test_without_a_paradox_session_the_lobby_row_is_the_login_variant_and_is_not_blocked(self):
        self.h.e.environment['CanOpenLobby'] = False
        self.open()
        self.assertEqual(self.walk(3)[2], 'Abrir para multijugador.')
        self.assertEqual(self.h.speak('_shift_v', IsShiftDown=True), 'Abre la partida a otros jugadores')

    def test_open_lobby_and_multiplayer_hide_their_rows(self):
        self.menu.IsLobbyOpen = True
        self.open()
        self.assertEqual(self.walk(4), ['Guardar partida, tecla 1.', 'Cargar partida, tecla 2.', 'Salir de la partida.',
                                        'Cuenta.'])

    def test_keys_are_ignored_with_a_window_on_top_or_without_the_menu(self):
        self.open()
        self.h.e.values['pause_submenu'] = 'load'
        self.assertEqual([b for b, _ in self.h.live() if b.kind == 'button'], [])
        del self.h.e.values['pause_submenu']
        self.h.e.environment['IsPauseMenuShown'] = False
        self.assertEqual([b for b, _ in self.h.live() if b.kind == 'button'], [])

    def test_each_opening_starts_again_at_resume(self):
        self.open()
        self.walk(3)
        self.h.e.environment['IsPauseMenuShown'] = False
        self.h.hud_pulse()
        self.assertEqual(self.h.e.values['aac_pa_char'], '')
        self.h.e.environment['IsPauseMenuShown'] = True
        self.h.claim()
        self.assertEqual(self.h.speak(), 'Menú de pausa. Continuar, tecla Escape.')

    def test_it_does_not_take_the_campaign_focus_and_the_others_do_not_see_it(self):
        self.h.e.values['aac_campaign_focus'] = 'event'
        self.h.claim()
        self.assertEqual(self.h.e.values['aac_campaign_focus'], 'event')
        self.assertNotIn('aac_campaign_focus', pm.SHEET.hud_widgets(SESSION).replace("GetVariableSystem", ''))
        self.assertEqual(campaign_sheets.peers(pm.SPEC), ())
        for spec in campaign_sheets.SHEETS:
            if spec is pm.SPEC:
                continue
            self.assertNotIn('pause_menu', [focus for focus, _ in campaign_sheets.peers(spec)])
            self.assertNotIn('aac_pa_', spec.load().SHEET.hud_widgets(SESSION))
        self.assertNotIn('IsPauseMenuShown', campaign_sheets.NATIVE_BLOCKER)

    def test_native_keys_announce_what_they_do_and_never_block_the_game(self):
        source = (GAME / pm.SOURCE).read_text(encoding='utf-8-sig')
        adapted = pm.SHEET.announce_native(pm.adapt_window(source, SESSION), GUI, BINDINGS)
        tree = parse(adapted)
        for key in pm.NATIVE_KEYS:
            controls = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                        and any(p.key == 'onclick' and p.value == key.onclick for p in b.properties)]
            with self.subTest(key=key.key):
                self.assertEqual(len(controls), 1)
                values = [p.value for p in controls[0].properties if p.key == 'onclick']
                self.assertIn('aac_pa_said', values[0])
                self.assertEqual(values[1], key.onclick)
                for p in controls[0].properties:
                    if p.key == 'enabled':
                        self.assertNotIn('aac_campaign_focus', p.value)
        self.assertEqual(pm.SHEET.audit(source, GUI, BINDINGS), [])

    def test_an_announced_key_is_spoken_once_the_menu_closes(self):
        self.open()
        self.h.e.values['aac_pa_said'] = 'Menú de pausa cerrado'
        self.assertEqual(self.h.announce(), 'Menú de pausa cerrado.')

    def test_the_event_layer_leaves_the_pause_keys_alone_over_an_event(self):
        import event_accessibility as ea
        source = (GAME / pm.SOURCE).read_text(encoding='utf-8-sig')
        generated = ea.block_background(source, ea.PAUSE_MENU)
        guard = f'Or(IsPauseMenuShown, {ea.BACKGROUND})'
        self.assertEqual(generated.count(guard), 5, 'Escape, 1, 2, 3 y 0')

    def test_generation_adapts_only_the_pause_menu_and_the_hud(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        new_hud, windows = pm.build(GAME, hud, SESSION, BINDINGS)
        self.assertEqual(list(windows), ['gui/frontend_ingame_menu.gui'])
        parse(new_hud)
        generated = windows['gui/frontend_ingame_menu.gui']
        parse(generated)
        self.assertIn(pm.SPEC.protocol, generated)
        self.assertIn('aac_pause_menu_sheet', generated)
        self.assertEqual(pm.contract()['protocol'], 'AACPA1')


if __name__ == '__main__':
    unittest.main()
