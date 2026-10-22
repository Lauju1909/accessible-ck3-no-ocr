"""0.6.3: salir de la partida desde el menú de pausa (confirmación ingame_resign_confirmation)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
import campaign_sheets  # noqa: E402
from gui_source import parse  # noqa: E402
import pause_exit_sheet as px  # noqa: E402
import pause_menu_sheet as pm  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import BINDINGS, GAME, GUI, SESSION, harness  # noqa: E402
from test_pause_menu_sheet import LOC  # noqa: E402
from test_pause_save_load import Live  # noqa: E402

LOC = {**LOC, 'RESIGN': 'Salir al menú principal', 'EXIT_TO_DESKTOP': 'Salir a escritorio', 'CANCEL': 'Cancelar', 'EXIT': 'Salir de la partida'}


class ExitSheetTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.window = Live(GetText='¿Seguro que quieres salir al menú? Se perderá todo el progreso no guardado', IsShowSave=True,
                           ShouldSave=False,
                           live={'OnMenu': lambda: self.calls.append('menu'), 'OnDesktop': lambda: self.calls.append('desktop'),
                                 'Cancel': lambda: self.calls.append('cancel'), 'ToggleShouldSave': lambda: self.calls.append('save')})
        self.env = dict(IsPauseMenuShown=True, IsIronmanEnabled=False, GetAutosaveName='autosave_exit', GetString_CUTF8String=lambda text: text, StringIsEmpty=lambda t: t == '',
                        Localize=lambda key: LOC.get(key, key), ResignConfirmationWindow=self.window)
        self.h = harness(self, px, {}, {}, **self.env)
        self.h.e.values['aac_px_open'] = 'yes'

    def open(self):
        self.h.claim()
        return self.h.speak()

    def test_it_opens_with_the_question_and_walks_every_element(self):
        self.assertEqual(self.open(), 'Salir de la partida. ¿Seguro que quieres salir al menú? Se perderá todo el progreso no guardado.')
        self.assertEqual([self.h.speak('_down') for _ in range(5)], [
            'Guardar la partida como autosave_exit: no.', 'Salir al menú principal, tecla Control Intro.',
            'Salir a escritorio, tecla Control Intro.', 'Cancelar, tecla Escape.', 'Cancelar, tecla Escape.'])

    def test_ironman_always_saves_and_the_checkbox_does_not_toggle(self):
        self.h.e.environment['IsIronmanEnabled'] = True
        self.window.IsShowSave = False
        self.open()
        self.assertEqual(self.h.speak('_down'), 'Se guardará la partida como autosave_exit.')
        self.h.press('confirm')
        self.assertEqual(self.calls, [])
        self.assertEqual(self.h.e.values['aac_px_said'], 'Con Ironman la partida se guarda siempre')

    def test_enter_toggles_the_save_checkbox_and_cancels_but_never_exits(self):
        self.open()
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['save'])
        self.h.speak('_down')
        self.h.speak('_down')
        self.assertEqual([b for b, _ in self.h.live() if b.kind == 'button' and self.h.evaluate(b.get('enabled'), **_, IsAltDown=False)
                          and any(p.value in ('confirm', 'confirm_2') for p in b.properties if p.key == 'shortcut')], [])
        self.h.speak('_down')
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['save', 'cancel'])

    def test_ctrl_enter_exits_to_the_menu_or_the_desktop_depending_on_the_row(self):
        self.open()
        self.h.speak('_down')
        self.h.speak('_down')
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, ['menu'])
        self.h.speak('_down')
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, ['menu', 'desktop'])

    def test_the_menu_sheet_gives_way_while_the_confirmation_is_open_and_reads_its_row_after(self):
        menu = harness(self, pm, {}, {}, **self.env, PauseMenu=Obj(CanLoadIngame=True, LoadIngameTooltip='', IsLobbyOpen=False,
                                                                 GetExitName='Salir de la partida'),
                       GameIsMultiplayer=False, CanOpenLobby=True, AreAchievementsAvailable=True, CanGetAchievements=True)
        menu.claim()
        menu.speak()
        self.assertTrue(menu.live())
        menu.e.values['aac_px_open'] = 'yes'
        self.assertEqual([b for b, _ in menu.live() if b.kind == 'button'], [])
        menu.hud_pulse()
        del menu.e.values['aac_px_open']
        menu.hud_pulse()
        menu.settle()
        self.assertEqual(menu.speak(), 'Continuar, tecla Escape.')

    def test_enter_on_the_exit_row_of_the_menu_opens_the_confirmation(self):
        calls = []
        menu = harness(self, pm, {}, {}, **self.env, PauseMenu=Obj(CanLoadIngame=True, LoadIngameTooltip='', IsLobbyOpen=False,
                                                                 GetExitName='Salir de la partida',
                                                                 ExitGame=lambda arg: calls.append(arg)),
                       GameIsMultiplayer=False, CanOpenLobby=True, AreAchievementsAvailable=True, CanGetAchievements=True)
        menu.claim()
        menu.speak()
        for _ in range(5):
            menu.speak('_down')
        menu.press('confirm')
        self.assertEqual(calls, ['(bool)yes'])

    def test_alt_f4_opens_it_without_the_pause_menu(self):
        self.h.e.environment['IsPauseMenuShown'] = False
        self.assertEqual(self.open(), 'Salir de la partida. ¿Seguro que quieres salir al menú? Se perderá todo el progreso no guardado.')
        self.assertEqual(self.h.speak('_down'), 'Guardar la partida como autosave_exit: no.')
        self.assertNotIn('IsPauseMenuShown', px.SPEC.raw)

    def test_generation_marks_the_window_and_beats(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        new_hud, windows = px.build(GAME, hud, SESSION, BINDINGS)
        parse(new_hud)
        text = windows['gui/window_resign_confirmation.gui']
        parse(text)
        self.assertIn('aac_px_open', text)
        self.assertIn('aac_pause_exit_sheet', text)
        self.assertNotIn('Animation_ShowHide_Quick', text)
        self.assertIn('aac_px_watch', new_hud)
        self.assertEqual(px.contract()['protocol'], 'AACPX1')
        self.assertEqual(campaign_sheets.peers(px.SPEC), ())


if __name__ == '__main__':
    unittest.main()
