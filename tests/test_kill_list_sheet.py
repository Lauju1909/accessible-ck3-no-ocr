"""0.5: lista de muertes (kill_list, AACKL1), abierta con Intro sobre «Muertes» en F1."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import character_sheet as cs  # noqa: E402
import kill_list_sheet as kl  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import Logged, candidate, environment, harness, listed_candidate  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class KillListTests(unittest.TestCase):
    CONTEXTS = {'CharacterSelectionList.GetList': 'CharacterListItem'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log, self.opened = [], []
        self.items = [listed_candidate(candidate('Ragnar', 7, GetDeathReasonHideKiller='Muerto en combate',
                                                 GetDeathOrBirthDateInfo='Murió el 3 de mayo de 1063'), self.log),
                      listed_candidate(candidate('Sven', 8, GetDeathReasonHideKiller='Asesinado',
                                                 GetDeathOrBirthDateInfo='Murió en 1060'), self.log)]
        self.building = False
        test = self

        class Selection(Obj):
            @property
            def IsBuildingList(self):
                return test.building

        self.closed = []
        self.window = Logged(GetCharacter=Obj(GetUINameNoTooltip='Harold', GetID=1066), log=self.closed, actions={'Close': ('close',)})
        self.h = harness(self, kl, self.CONTEXTS, self.DATACONTEXTS, KillListWindow=self.window,
                         CharacterSelectionList=Selection(GetList=self.items),
                         **environment((), self.opened))
        self.h.e.values['aac_kl_open'] = 'yes'

    def test_reads_the_kills_with_their_cause_and_opens_the_character(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'kill_list')
        self.assertEqual(h.speak(), 'Muertes de Harold: 2.')
        self.assertEqual(h.speak('_down'), 'Ragnar, 28 años, Cortesano, opinión +5, Muerto en combate.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).endswith('Murió el 3 de mayo de 1063'))
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        # Run 724e1864: la hoja está sobre F1; Intro cierra la lista tras abrir la ficha para que F1 se lea.
        self.assertEqual(self.closed, [('close',)])
        self.assertEqual(h.speak('_down'), 'Sven, 28 años, Cortesano, opinión +5, Asesinado.')

    def test_says_when_the_list_is_still_loading(self):
        self.building = True
        self.h.claim()
        self.assertEqual(self.h.speak(), 'Muertes de Harold.')
        self.assertEqual(self.h.speak('_down'), 'Cargando la lista.')

    def test_f1_opens_this_window_and_registration_is_complete(self):
        kills = next(s for s in cs.SHEET.segments if s.key == 'kills')
        self.assertEqual(kills.action.action, "ToggleGameViewData('kill_list', CharacterWindow.GetCharacter.GetID)")
        self.assertEqual(kl.SPEC.protocol, 'AACKL1')
        source = kl.SHEET.announce_native((GAME / kl.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(kl.SHEET.audit(source, GUI, BINDINGS), [])


if __name__ == '__main__':
    unittest.main()
