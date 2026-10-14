"""0.4.4: vista de un regimiento de hombres de armas (menatarms_view, AACRG1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
from gui_source import parse  # noqa: E402
import regiment_sheet as rg  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class Logged(Obj):
    """Funciones sin argumentos de la vista nativa: se registran al evaluarse en un onclick."""
    def __init__(self, log, actions, **values):
        super().__init__(**values)
        self.__dict__['log'] = log
        self.__dict__['actions'] = actions

    def __getattr__(self, name):
        if name in self.__dict__['actions']:
            self.__dict__['log'].append(name)
            return None
        raise AttributeError(name)


class RegimentTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.regiment = Obj(GetNameNoTooltip='Huscarles', BuildCurrentRegimentCountString='400', GetMAAChunkCount=4,
                            CalcMaxMAAChunkCount=8, GetMAATooltip='Infantería pesada', GetTotalCostString='2,04 de oro',
                            GetOriginProvince=Obj(IsValid=True, GetBaronyNameExplicitlyNoTooltip='Winchester'))
        self.view = Logged(self.log, {'BuyMaa', 'SellMaa', 'DestroyMaaRegiment', 'OpenOriginProvinceSelect', 'RemoveOriginProvince'},
                           CanBuyMaa=False, CanSellMaa=True, CanDestroyMaa=True, CanChangeOriginProvince=True,
                           GetIncreaseSizeBlockers='No tienes oro suficiente', GetReduceSizeBlockers='',
                           GetIncreaseSizeTooltip='', GetDecreaseSizeTooltip='', GetCanChangeOriginProvinceTooltip='Cambiar')
        env = environment((), [], GetPlayer=Obj(HasDomainProvincesForMAAOrigin=True))
        env.update(MenAtArmsView=self.view, Regiment=self.regiment, Add_int32=lambda a, b: int(a) + int(str(b).split(')')[-1]),
                   Subtract_int32=lambda a, b: int(a) - int(str(b).split(')')[-1]))
        env['Localize'] = lambda key: {'game_concept_stationed': 'Acantonado', 'MAA_UNSTATIONED': 'Desacantonado',
                                       'MAA_AT_MAX_SIZE': 'Tamaño máximo'}.get(key, key)
        self.h = harness(self, rg, **env)
        self.h.e.values['aac_rg_open'] = 'yes'

    def test_reads_and_acts_like_the_native_view(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'regiment')
        self.assertEqual(h.speak(), 'Huscarles: 400, tamaño 4 de 8.')
        self.assertEqual(h.speak('_down'), 'Acantonado en Winchester. Intro: elegir dónde acantonarlo. '
                                           'Ctrl+Intro: quitar el acantonamiento.')
        h.press('confirm')
        self.assertEqual(self.log, ['OpenOriginProvinceSelect'])
        self.assertEqual(h.speak('_down'), 'Aumentar tamaño a 5. No disponible: No tienes oro suficiente.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['OpenOriginProvinceSelect'])           # sin oro: motivo, sin clic
        self.assertEqual(h.speak('_down'), 'Reducir tamaño a 3: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'SellMaa')
        self.assertEqual(h.speak('_down'), 'Destruir regimiento: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Coste mensual: 2,04 de oro.')

    def test_native_buttons_cede_their_keys(self):
        source = rg.SHEET.announce_native((GAME / rg.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        for click in ('[MenAtArmsView.BuyMaa]', '[MenAtArmsView.DestroyMaaRegiment]'):
            button = next(b for b in parse(source).descendants() if any(p.value == click for p in b.properties if p.key == 'onclick'))
            self.assertIn("HasValue('aac_campaign_focus', 'regiment')", button.get('enabled'))
        self.assertEqual(rg.SHEET.audit(source, GUI, BINDINGS), [])


if __name__ == '__main__':
    unittest.main()
