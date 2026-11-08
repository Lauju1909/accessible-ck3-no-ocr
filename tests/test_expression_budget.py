"""Presupuesto de las expresiones de la interfaz generada (0.7.14, docs/pico-memoria-arranque-0.7.14.md).

El pico de memoria de arranque de CK3 sigue a las expresiones más largas, no al tamaño de la interfaz: dos
expresiones de 1,1 MB en hud.gui (campaign_sheets.any_opened) lo llevaban a 28,8 GB, y sin ellas se queda en
8,6-8,9 GB. Una expresión que crezca con el cuadrado del número de hojas debe fallar aquí antes de llegar al juego.
"""
from pathlib import Path
import re
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tests'))

from build_mod import GAME
import campaign_sheets
from generation_cache import generate

# En 0.7.14 la mayor del HUD ronda los 21 KB (devolución del foco de cada hoja, lineal en el número de hojas); la
# mayor de las demás ventanas, 123 KB (interaction_marriage.gui; también window_county_view y frontend_bookmarks pasan
# de 100 KB), con el pico de arranque medido en 8,6-8,9 GB. El HUD se carga siempre y es donde crecían las hojas.
MAX_EXPRESSION = 128 * 1024
MAX_HUD_EXPRESSION = 64 * 1024
STRING = re.compile(r'"((?:[^"\\]|\\.)*)"', re.S)


class ExpressionBudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.tmp.name) / 'payload'
        generate(GAME, cls.output, str(uuid.uuid4()), False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_expression_exceeds_budget(self):
        too_long = []
        for path in sorted((self.output / 'gui').rglob('*.gui')):
            text = path.read_text(encoding='utf-8-sig')
            budget = MAX_HUD_EXPRESSION if path.name == 'hud.gui' else MAX_EXPRESSION
            for match in STRING.finditer(text):
                if '[' in match.group(1) and len(match.group(1)) > budget:
                    line = text.count('\n', 0, match.start()) + 1
                    too_long.append(f'{path.name}:{line} ({len(match.group(1))} caracteres)')
        self.assertEqual(too_long, [])

    def test_any_opened_reads_each_sheet_pulse(self):
        # Antes repetía la apertura completa de cada hoja (1,1 MB); ahora una lectura de open_now por hoja.
        expression = campaign_sheets.any_opened()
        sheets = [s for s in campaign_sheets.SHEETS if s.layer != 'pause']
        self.assertEqual(expression.count('_open_now'), len(sheets))
        for sheet in sheets:
            self.assertIn(campaign_sheets.open_now(sheet), expression)
        self.assertNotIn('IsCenterWindowOpen', expression)
        self.assertLess(len(expression), 100 * len(sheets))


if __name__ == '__main__':
    unittest.main()
