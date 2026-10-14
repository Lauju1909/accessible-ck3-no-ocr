"""0.4.4: crear un regimiento de hombres de armas (menatarmstype_view, AACMT1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import maa_type_sheet as mt  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class TypeItem(Obj):
    @property
    def OnClick(self):
        self.__dict__['view'].selected = self
        self.__dict__['log'].append(('select', self.GetMenAtArmsType.GetNameNoTooltip))


class View(Obj):
    @property
    def Create(self):
        self.__dict__['log'].append(('create', self.selected.GetMenAtArmsType.GetNameNoTooltip))


class TypeTests(unittest.TestCase):
    CONTEXTS = {'MenAtArmsTypeView.GetMenAtArmsTypes': 'MenAtArmsTypeViewTypeItem'}

    def setUp(self):
        self.log = []
        view = View(GetSelectedTitle=Obj(IsValid=False), CanCreate=True, GetCreateTooltip='',
                    GetCostString=lambda who: '45 de oro', GetMenAtArmsTypes=[])
        view.__dict__.update(log=self.log, selected=None)
        maa = lambda name: Obj(GetNameNoTooltip=name, GetCostString=lambda who: '45 de oro',
                               GetTitleRegimentCostString=lambda who: '', GetBaseTypeName='Infantería pesada',
                               GetStat=lambda who, province, title, key: {'damage': 40, 'toughness': 27}.get(key, 0),
                               GetCountersString='Lanceros', GetStackSizeString='Tamaño regimiento: 100',
                               GetFullStrengthMaintenanceCostForPlayerString='Mantenimiento sin reclutar: 1,5 de oro', GetFlavorString='Muro de escudos.')
        items = []
        for name, ok in (('Lanceros', True), ('Caballería pesada', False)):
            item = TypeItem(GetMenAtArmsType=maa(name), CanCreate=ok, GetCreateWarning='' if ok else 'Necesitas una innovación')
            item.__dict__.update(view=view, log=self.log)
            items.append(item)
        view.__dict__['GetMenAtArmsTypes'] = items
        view.__dict__['IsAnyMenAtArmsTypeSelected'] = property(lambda s: s.selected is not None)
        self.view, self.items = view, items
        env = environment((), [], MenAtArmsTypeView=view, GetNullProvince=None, GetNullLandedTitle=None,
                          GreaterThan_CFixedPoint=lambda a, b: a > 0, Localize=lambda key: 'Crear regimiento de hombres de armas')
        self.h = harness(self, mt, self.CONTEXTS, **env)
        self.h.e.values['aac_mt_open'] = 'yes'

    def test_choose_and_create(self):
        h = self.h
        for item in self.items:
            item.__dict__['IsSelected'] = False
        h.claim()
        self.assertEqual(h.speak(), 'Lanceros, coste 45 de oro. Ctrl+Intro: crear. 1 de 2.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Tipo: Infantería pesada. Daño 40, Dureza 27, Persecución 0, Pantalla 0. Contrarresta: Lanceros. '
                         'Tamaño regimiento: 100. Mantenimiento sin reclutar: 1,5 de oro. Muro de escudos.')
        self.assertEqual(h.speak('_down'), 'Caballería pesada, coste 45 de oro. No disponible: Necesitas una innovación.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [])                                     # no disponible: solo el motivo
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('select', 'Lanceros')])
        # Sin elegir antes: Ctrl+Intro elige y crea en el mismo clic.
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-2:], [('select', 'Lanceros'), ('create', 'Lanceros')])

    def test_no_selection_dependent_view_functions(self):
        # Run 14c53c5e: CK3 se cerró al abrir la vista; solo funciones de la fila.
        widgets = mt.SHEET.window_widgets('S') + mt.SHEET.hud_widgets('S')
        for name in ('CanCreate', 'GetCostString', 'GetCreateTooltip', 'GetSelectedMenAtArmsType'):
            self.assertNotIn(f'MenAtArmsTypeView.{name}', widgets)

    def test_audit(self):
        source = mt.SHEET.announce_native((GAME / mt.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(mt.SHEET.audit(source, GUI, BINDINGS), [])


if __name__ == '__main__':
    unittest.main()
