"""Ficha de reconocimiento de ventanas (tools/survey_window.py) contra la instalación verificada."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools')]
from build_mod import GAME  # noqa: E402
from survey_window import survey  # noqa: E402


class SurveyTests(unittest.TestCase):
    def test_military_window_sheet_facts(self):
        report = survey(GAME, 'window_military.gui', 'military_view')
        self.assertIn('Raíz: military_view', report)
        self.assertIn('MilitaryView ×', report)
        self.assertIn('military con military_window (f3)', report)
        self.assertIn("down [MilitaryView.IsTabActive( 'owned_armies' )]; atajo ['tab_1'] ['ctrl+1']", report)
        # Intro heredado de button_primary: «Levantar todos» (decisión del jugador: se anuncia).
        self.assertIn('* confirm = return en tutorial_highlight_raise_troops_button', report)
        self.assertIn('(heredado de button_primary)', report)
        self.assertIn('knights = q', report)
        self.assertIn('  - línea 2737: [MilitaryItem.GetOwnedMaa]', report)   # CK3 1.21.1 (1.20: 2713)
        self.assertNotIn('administrative = ', report)

    def test_court_prison_mass_actions_are_listed(self):
        report = survey(GAME, 'window_court.gui')
        self.assertIn("sub_tab_3 = alt+3", report)
        self.assertIn("[CourtWindow.MassPrisonerAction('execute')]", report)


if __name__ == '__main__':
    unittest.main()
