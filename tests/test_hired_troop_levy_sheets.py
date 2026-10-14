"""0.4.4: levas (levy_view, AACLV1) y detalle de tropas contratables (hired_troop_detail_view, AACHT1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import hired_troop_sheet as ht  # noqa: E402
import levy_sheet as lv  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'LV_HEADER': 'Levas', 'LV_UNRAISED': 'Sin reclutar', 'LV_NO_COUNTERS': 'Las levas nunca pueden contrarrestar',
       'LV_FLAVOR': 'Milicias de campesinos.', 'MV_MERCENARIES_STATUS_AVAILABLE': 'Disponibles',
       'HIRED_TROOPS_VIEW_MC_CAPTAIN_LABEL': 'Capitán', 'HIRED_TROOPS_VIEW_HIRED_BY_ME_LEFT': 'Contratadas por ti,',
       'HIRED_TROOPS_VIEW_MC_EXTEND': 'Prorrogar', 'LEVIES_LABEL': 'Levas', 'RAISE_HIRED_TROOP': 'Reclutar'}
MAA = Obj(GetNameNoTooltip='Lanceros', GetBaseTypeName='Infantería', GetStat=lambda *a: 10, GetCountersString='Caballería',
          GetStackSizeString='100', GetFullStrengthMaintenanceCostForPlayerString='1 de oro', GetFlavorString='Picas.')
STATS = dict(GetNullProvince=None, GetNullLandedTitle=None, GreaterThan_CFixedPoint=lambda a, b: a > 0,
             Localize=lambda key: LOC.get(key, key))


def audit(module):
    source = module.SHEET.announce_native((GAME / module.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
    return module.SHEET.audit(source, GUI, BINDINGS)


class LevyTests(unittest.TestCase):
    def test_reads_the_native_view(self):
        view = Obj(GetLivingCount=2759, GetMaxCount=2759, GetRaisedCount=0, HasRaisedLevies=False, GetMaintenanceCost=0,
                   GetLevyType=MAA)
        h = harness(self, lv, **environment((), [], LevyView=view, **STATS))
        h.e.values['aac_lv_open'] = 'yes'
        h.claim()
        self.assertEqual(h.speak(), 'Levas: 2759 de 2759, Sin reclutar.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).startswith('Tipo: Infantería. Daño 10, Dureza 10'))
        self.assertEqual(h.speak('_down'), 'Las levas nunca pueden contrarrestar.')
        self.assertEqual(audit(lv), [])


class HiredTroopTests(unittest.TestCase):
    CONTEXTS = {'HiredTroopItem.GetRegiments': 'HiredTroopRegiment'}

    def test_company_hire_and_regiments(self):
        log = []

        class Item(Obj):
            @property
            def Hire(self):
                log.append('hire')

        captain = Obj(GetUINameNoTooltip='Capitán Ulf', GetID=9, IsValid=True, IsPlayerInteractionShown=lambda key: False,
                      IsPlayerInteractionValid=lambda key: False, GetPlayerInteractionTooltip=lambda key: '')
        regiment = Obj(IsLevies=False, GetMenAtArmsType=MAA, GetCurrentSoldiers=300, GetTotalSoldiers=300)
        item = Item(GetNameNoTooltip='Compañía Varega', GetCurrentSoldiers=800, IsHiredByPlayer=False, IsHired=False,
                    IsHolyOrder=False, IsAdministrativeArmy=False, IsHireableRuler=False, IsMercenaryCompany=True,
                    CanBeHired=True, GetHireTooltip='Contratar por 120 de oro', GetTitle=Obj(GetHolder=captain, CanReturnTitleMaaToOwner=False),
                    GetHireableRuler=captain, GetRegiments=[regiment], CanBeExtended=False, GetExtendTooltip='',
                    GetMercenaryCompany=Obj(IsHiredByLocalPlayer=False, CanBeRaised=False, GetCulture=Obj(GetName='escocesa'),
                                            GetHomeCounty=Obj(GetNameNoTier='Dunbar'), GetCostDesc='181 de oro',
                                            GetHireDurationDesc='3 años', GetHiredTimeLeft='3 años'))
        opened = []
        h = harness(self, ht, self.CONTEXTS, **environment((), opened, HiredTroopItem=item, HiredTroopDetailView=Obj(),
                                                           GetPlayer=Obj(IsIndependentRuler=True, MakeScope=Obj(Var=lambda key: Obj(GetValue=0))), **STATS))
        h.e.values['aac_ht_open'] = 'yes'
        h.claim()
        self.assertEqual(h.speak(), 'Compañía Varega, 800 soldados, Disponibles.')
        self.assertEqual(h.speak('_down'), 'Compañía mercenaria escocesa. Capital: Dunbar.')
        self.assertEqual(h.speak('_down'), 'Capitán: Capitán Ulf.')
        h.press('confirm')
        self.assertEqual(opened, [9])
        self.assertEqual(h.speak('_down'), '181 de oro por un contrato de 3 años.')
        self.assertEqual(h.speak('_down'), 'Contratar: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(log, ['hire'])
        self.assertTrue(h.speak('_down').startswith('Lanceros: 300 de 300.'))
        self.assertEqual(audit(ht), [])

    def test_hired_company_reads_time_left_and_extends(self):
        log = []

        class Item(Obj):
            @property
            def Extend(self):
                log.append('extend')

        company = Obj(IsHiredByLocalPlayer=True, CanBeRaised=True, GetCulture=Obj(GetName='escocesa'),
                      GetHomeCounty=Obj(GetNameNoTier='Dunbar'), GetCostDesc='181 de oro', GetHireDurationDesc='3 años',
                      GetHiredTimeLeft='2 años')
        captain = Obj(GetUINameNoTooltip='Capitán Ulf', GetID=9, IsValid=True, IsPlayerInteractionShown=lambda key: False,
                      IsPlayerInteractionValid=lambda key: False, GetPlayerInteractionTooltip=lambda key: '')
        item = Item(GetNameNoTooltip='Compañía Varega', GetCurrentSoldiers=800, IsHiredByPlayer=True, IsHired=True,
                    IsHolyOrder=False, IsAdministrativeArmy=False, IsHireableRuler=False, IsMercenaryCompany=True,
                    CanBeHired=False, GetHireTooltip='', CanBeExtended=True, GetExtendTooltip='Prorrogar 3 años',
                    GetTitle=Obj(GetHolder=captain, CanReturnTitleMaaToOwner=False), GetHireableRuler=captain,
                    GetMercenaryCompany=company, GetRegiments=[])
        h = harness(self, ht, self.CONTEXTS, **environment((), [], HiredTroopItem=item, HiredTroopDetailView=Obj(),
                                                           GetPlayer=Obj(IsIndependentRuler=True), **STATS))
        h.e.values['aac_ht_open'] = 'yes'
        h.claim()
        h.speak()
        self.assertEqual([h.speak('_down') for _ in range(4)][2:],
                         ['Contratadas por ti, quedan 2 años. 181 de oro por un contrato de 3 años.', 'Reclutar: Ctrl+Intro.'])
        self.assertEqual(h.speak('_down'), 'Prorrogar: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(log, ['extend'])


if __name__ == '__main__':
    unittest.main()
