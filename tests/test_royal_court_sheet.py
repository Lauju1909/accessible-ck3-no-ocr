"""0.6.23: corte real (royal_court_window, AACRK1): encabezado, pestañas y Salón del Trono."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import royal_court_sheet as rk  # noqa: E402
import tempfile  # noqa: E402
from generation_cache import generate  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'ROYAL_COURT_TAB_THRONE': 'Salón del Trono', 'ROYAL_COURT_TAB_COURT_ARTIFACTS': 'Artefactos de la corte',
       'ROYAL_COURT_TAB_COURT_GRANDEUR': 'Grandeza de la corte', 'ROYAL_COURT_TAB_COURT_VISUALS': 'Elementos visuales de la corte'}


class Court(Obj):
    """RoyalCourtWindow: las pestañas son banderas y las acciones sin argumentos se anotan."""

    def __init__(self, log, **values):
        super().__init__(log=log, tab='throne', **values)
        self.SetActiveTab = self.set_tab

    def set_tab(self, key):
        self.log.append(('tab', key))
        self.tab = key

    IsActiveThroneTab = property(lambda self: self.tab == 'throne')
    IsActiveArtifactsTab = property(lambda self: self.tab == 'artifacts')
    IsActiveGrandeurTab = property(lambda self: self.tab == 'grandeur')
    IsActiveVisualsTab = property(lambda self: self.tab == 'visuals')


class RoyalCourtTests(unittest.TestCase):
    CONTEXTS = {'CourtEventWindow.GetCourtEventItems': 'CourtEventItem'}
    DATACONTEXTS = {'AccessLocalPlayerCachedData.AccessCourtEvents': 'LocalPlayerCourtEvents',
                    'AccessLocalPlayerCachedData.AccessNewArtifacts': 'LocalPlayerNewArtifacts'}

    def setUp(self):
        self.log, self.opened = [], []
        self.decision = Obj(IsShownForPlayer=True, GetTitleForPlayer='Celebrar corte', IsPossibleForPlayer=True,
                            GetShortDescForPlayer='Recibe a tus súbditos', GetCommandDescForPlayer='')
        self.events = [Obj(GetTooltip='Un noble pide audiencia, quedan 12 días', GetDaysRemaining=12, Self='evento1')]
        self.insert = Obj(HasOpenEvent=False)
        self.window = Court(
            self.log, GetCharacter=Obj(IsLocalPlayer=True), IsLiegesCourt=False, ShouldShowCourtVisualsTab=False,
            GetCourtGrandeurWindow=Obj(GetModifierDescForLevelCumulative=lambda level: 'Prestigio +10%'),
            ClearSelectedArtifact=None, ClearSelectedSlot=None, OpenDecisionDetailView=lambda decision: self.log.append(('decision', decision.GetTitleForPlayer)))
        self.court_events = Obj(GetCourtEventItems=self.events, GetEventWindowInsert=self.insert,
                                OpenEvent=lambda item: self.log.append(('event', item)))
        character = Obj(GetPrimaryTitle=Obj(GetNameNoTierNoTooltip='Alba'), GetNumPendingCourtEvents=1, GetID=7,
                        GetLastTriggeredPendingCourtEventsDate=Obj(GetStringLong='1 de enero'))
        grandeur = Obj(GetCurrentLevel=3, GetMinimumExpectedLevel=4)
        env = environment((), self.opened, RoyalCourtWindow=self.window, CourtEventWindow=self.court_events, Character=character,
                          CourtGrandeurData=grandeur, HasDlcFeature=lambda key: True, StringIsEmpty=lambda text: text == '',
                          GetCourtGrandeurLevelModifier=lambda level: Obj(GetName='Nivel 3 de grandeza de la corte'),
                          AccessLocalPlayerCachedData=Obj(
                              AccessCourtEvents=Obj(GetNumberCourtEvents=1),
                              AccessNewArtifacts=Obj(GetNumNewArtifactsOfCategory=lambda key: 4)),
                          GetDecisionWithKey=lambda key: self.decision if key == 'hold_court_decision' else Obj(IsShownForPlayer=False),
                          Decision=self.decision, VariableSystem=Obj(Clear=lambda key: None), Add_int32=lambda a, b: number(a) + number(b),
                          GreaterThan_int32=lambda a, b: number(a) > number(b), Localize=lambda key: LOC.get(key, key))
        self.h = harness(self, rk, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_rk_open'] = 'yes'

    def read(self, count):
        return [self.h.speak('_down') for _ in range(count)]

    def test_registered_before_nothing_else_uses_its_prefix(self):
        spec = campaign_sheets.spec('royal_court')
        self.assertEqual((spec.prefix, spec.protocol, spec.layer, spec.gui_mode), ('aac_rk_', 'AACRK1', 'maintab', True))
        order = [s.focus for s in campaign_sheets.SHEETS]
        self.assertLess(order.index('decision_detail'), order.index('royal_court'))

    def test_opening_reads_the_header_and_the_tabs(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), '3. Corte real de Alba. Nivel 3 de grandeza de la corte. Salón del Trono.')
        self.assertEqual(self.read(4), ['Salón del Trono, activa, 2, Ctrl+1.', 'Artefactos de la corte, 4, Ctrl+2.',
                                        'Grandeza de la corte, por debajo de lo esperado, Ctrl+3.',
                                        'Grandeza de la corte, por debajo de lo esperado, Ctrl+3.'])
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tu grandeza de la corte está por debajo de lo que esperan de ti.')

    def test_the_throne_lists_the_court_events_and_hold_court(self):
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('zoom_in'), 'Salón del Trono. Un noble pide audiencia, quedan 12 días. 1 de 1.')
        h.press('confirm')
        self.assertEqual(self.log, [('event', 'evento1')])
        self.assertEqual(h.speak('_down'), 'Celebrar corte. Intro: abrir.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Celebrar corte. Recibe a tus súbditos')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('decision', 'Celebrar corte'))

    def test_ctrl_4_opens_the_visuals_tab_and_the_photo_mode_is_read(self):
        h = self.h
        self.window.ShouldShowCourtVisualsTab = True
        h.claim()
        h.speak()
        h.press('tab_4')
        self.assertEqual(self.log, [('tab', 'visuals')])
        self.window.tab = 'throne'
        h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'Celebrar corte. Intro: abrir.')
        self.assertEqual(h.speak('_down'), 'ROYAL_COURT_SCREENSHOT_BUTTON_TT.')

    def test_hold_court_says_why_it_is_not_available_with_an_open_event(self):
        h = self.h
        self.insert.HasOpenEvent = True
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'Celebrar corte. No disponible.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Hay un evento de corte abierto. Recibe a tus súbditos.')
        self.assertEqual(self.log, [])

    def test_in_the_liege_court_the_petition_replaces_hold_court(self):
        h = self.h
        self.window.GetCharacter = Obj(IsLocalPlayer=False)
        self.window.IsLiegesCourt = True
        self.decision.GetTitleForPlayer = 'Pedir audiencia'
        self.window.SetPetitionerCharacter = lambda who: self.log.append('petitioner')
        self.window.OpenDecisionDetailView = lambda d: self.log.append(('decision', d.GetTitleForPlayer))
        env = h.e.environment
        env['GetDecisionWithKey'] = lambda key: self.decision if key == 'petition_liege_decision' else Obj(IsShownForPlayer=False)
        original = env['GetVariableSystem'].Set

        def record(key, value):
            if key == 'show_decision_step_two':
                self.log.append(('set', key))
            return original(key, value)
        env['GetVariableSystem'].Set = record
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'Pedir audiencia. Intro: abrir.')
        h.press('confirm')
        self.assertEqual(self.log, ['petitioner', ('decision', 'Pedir audiencia'), ('set', 'show_decision_step_two')])

    def test_enter_on_a_tab_asks_the_game_for_it(self):
        h = self.h
        h.claim()
        h.speak()
        self.read(2)
        h.press('confirm')
        self.assertEqual(self.log, [('tab', 'artifacts')])


class GeneratedTests(unittest.TestCase):
    def test_the_court_window_keeps_both_lifecycle_marks(self):
        with tempfile.TemporaryDirectory() as directory:
            generate(GAME, Path(directory), '6f0c1d2e-3a4b-4c5d-8e9f-0a1b2c3d4e5f', False)
            source = (Path(directory) / 'gui/window_royal_court.gui').read_text(encoding='utf-8-sig')
        show = source[source.index('name = _show'):source.index('name = _hide')]
        self.assertIn("'aac_rk_open', 'yes'", show)
        self.assertIn("'aac_court_window_active', 'yes'", show)

    def test_uses_only_gui_functions(self):
        loc = ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME / 'game/localization/spanish').rglob('*.yml'))
        gui = ''.join(p.read_text(encoding='utf-8-sig') for p in GUI.rglob('*.gui'))
        known = gui + loc
        pattern = r'\b((?:RoyalCourtWindow|CourtEventWindow|CourtEventItem|CourtGrandeurData|CourtGrandeurWindow|Decision|LocalPlayerCourtEvents|LocalPlayerNewArtifacts)\.\w+)'
        missing = {name for name in set(re.findall(pattern, rk.SHEET.window_widgets('x'))) if name not in known}
        self.assertEqual(sorted(missing), [])


if __name__ == '__main__':
    unittest.main()
