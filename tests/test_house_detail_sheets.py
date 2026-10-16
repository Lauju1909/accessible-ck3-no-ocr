"""0.5.8: legados (legacy, AACLG1), aspiración de casa (house_aspiration, AACHA1) e historia de relación (AACHR1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import house_aspiration_sheet as ha  # noqa: E402
import house_relation_history_sheet as hr  # noqa: E402
import house_sheet as hs  # noqa: E402
import legacy_sheet as lg  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import Logged, environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


def player(**values) -> Obj:
    return Obj(**{**dict(GetID=1, IsDynast=True, MakeScope=Obj(Var=lambda key: Obj(GetValue=0))), **values})


class LegacyTests(unittest.TestCase):
    CONTEXTS = {'DynastyView.GetLegacies': 'DynastyLegacy', 'DynastyLegacy.GetPerks': 'DynastyPerk'}

    def setUp(self):
        self.log = []
        log = self.log
        self.perks = [Obj(GetNameNoTooltip='Sed de aventura', owned=True, selectable=False),
                      Obj(GetNameNoTooltip='Exploradores', owned=False, selectable=True),
                      Obj(GetNameNoTooltip='Mapas', owned=False, selectable=False)]
        for perk in self.perks:
            perk.__dict__.update(GetEffectDescription=lambda who: 'Efecto del perk', GetCostString=lambda who: ' Cuesta 250')
        legacy = Obj(GetName='Aventura', GetDesc='Los que viajan', GetPerks=self.perks)
        self.dynasty = Obj(GetID=9, GetBaseNameNoTooltip='Kimiko', GetPrestige=300, GetNextPerkCost=250, GetDynast=player(),
                           HasPerk=lambda perk: perk.owned)
        self.view = Logged(GetLegacies=[legacy], GetTotalUnlockedPerks=1, GetUnlockedPerkCountForTrack=lambda track: 1,
                           CanSelectPerk=lambda perk: perk.selectable,
                           CanSelectPerkDesc=lambda perk: '' if perk.selectable else 'Falta renombre. ',
                           SelectPerk=lambda perk: log.append(('perk', perk.GetNameNoTooltip)), log=log, actions={})
        self.h = harness(self, lg, self.CONTEXTS, {}, DynastyView=self.view, Dynasty=self.dynasty,
                         **environment((), [], GetPlayer=player()))
        self.h.e.values['aac_lg_open'] = 'yes'

    def test_reads_the_header_the_legacies_and_unlocks_a_perk(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'legacy')
        self.assertEqual(h.speak(), 'Legados dinásticos Kimiko. Renombre: 300. Coste del siguiente legado: 250.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).startswith('Progreso: 300 de 250'))
        self.assertEqual(h.speak('_down'), 'Legados desbloqueados: 1.')
        self.assertIn('Como dinasta', h.speak('_down'))
        self.assertEqual(h.speak('_down'), 'Aventura: 1 de 3 desbloqueados.')
        self.assertEqual(h.speak('_down'), 'Sed de aventura, desbloqueado.')
        self.assertEqual(h.speak('_down'), 'Exploradores, se puede desbloquear. Intro: desbloquear.')
        self.assertIn('Efecto del perk', h.speak('_shift_v', IsShiftDown=True))
        h.press('confirm')
        self.assertIn(('perk', 'Exploradores'), self.log)
        self.assertEqual(h.speak('_down'), 'Mapas, bloqueado.')
        h.press('confirm')
        self.assertNotIn(('perk', 'Mapas'), self.log)

    def test_registration_and_audit(self):
        self.assertEqual(lg.SPEC.protocol, 'AACLG1')
        source = lg.SHEET.announce_native((GAME / lg.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(lg.SHEET.audit(source, GUI, BINDINGS), [])
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        for focus in ('legacy', 'house_aspiration', 'house_relation_history'):
            self.assertLess(order.index(focus), order.index('house'))
        self.assertFalse(campaign_sheets.spec('legacy').gui_mode)


class AspirationTests(unittest.TestCase):
    CONTEXTS = {'HouseAspirationWindow.GetAvailableHouseAspirations': 'HouseAspiration',
                'HouseAspirationWindow.GetHouseAspiration.GetLevels': 'HouseAspirationLevel'}

    def setUp(self):
        self.log = []
        log = self.log
        self.current = Obj(GetName='Guerreros', HasMultipleLevels=True, GetLevels=[1, 2],
                           GetHouseAspirationChangeEffectDesc='Cambia a guerreros', GetHouseAspirationUpgradeEffectDesc='Mejora',
                           GetLevelName=lambda index: f'Nivel {int(str(index).strip("(int32)")) + 1}',
                           GetLevelDesc=lambda house, index: f'Bono {index}')
        self.other = Obj(GetName='Mercaderes', HasMultipleLevels=False, GetLevels=[1], GetHouseAspirationChangeEffectDesc='Cambia',
                         GetLevelName=lambda index: 'Único', GetLevelDesc=lambda house, index: 'Bono')
        self.valid = True
        test = self
        self.window = Logged(GetHouseAspiration=self.current, GetAvailableHouseAspirations=[self.current, self.other],
                             CanEdit=True, IsCurrentHouseAspirationSelected=True, ShouldShowCooldownNotification=False,
                             HasSelectedHouseAspirationCost=False, GetSelectedHouseAspirationCostDesc='',
                             GetSelectedHouseAspirationCooldown='', ConfirmHouseAspiration='confirm',
                             UpgradeHouseAspiration='upgrade', IsSelectedLevelIndex=lambda index: True,
                             SelectHouseAspiration=lambda aspiration: log.append(('select', aspiration.GetName)),
                             SetSelectedLevelIndex=lambda index: log.append(('level', index)), log=log,
                             actions={'Close': ('close',)})
        house = Obj(GetID=5, GetBaseNameNoTooltip='Kimiko', GetHouseAspirationFlavorNameNoTooltip='Guerreros',
                    GetHouseAspirationLevelIndex=0, IsHouseAttributeInactive=False)
        self.h = harness(self, ha, self.CONTEXTS, {}, HouseAspirationWindow=self.window, DynastyHouse=house,
                         IsValidCommand=lambda command: test.valid, GetCommandDesc=lambda command: 'Sin oro',
                         CreateCommandPopup=lambda command: log.append(('popup', command)),
                         ObjectsEqual=lambda a, b: a is b, **environment((), [], GetPlayer=player()))
        self.h.e.values['aac_ha_open'] = 'yes'

    def test_reads_aspirations_and_upgrade_needs_ctrl_enter(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'house_aspiration')
        self.assertEqual(h.speak(), 'Aspiración de la casa Kimiko. Aspiración actual: Guerreros, nivel 0.')
        self.assertEqual(h.speak('_down'), 'Guerreros, elegida. Intro: elegir.')
        self.assertEqual(h.speak('_down'), 'Mercaderes. Intro: elegir.')
        h.press('confirm')
        self.assertIn(('select', 'Mercaderes'), self.log)
        for _ in range(3):
            h.speak('_down')
        said = h.speak('_down')
        self.assertTrue(said.startswith('Mejorar la aspiración. Ctrl+Intro'), said)
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertIn(('popup', 'upgrade'), self.log)
        self.assertIn(('close',), self.log)

    def test_upgrade_is_refused_with_the_game_reason(self):
        self.valid = False
        h = self.h
        h.claim()
        for _ in range(5):
            h.speak('_down')
        self.assertIn('No disponible: Sin oro', h.speak('_down'))
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertNotIn(('popup', 'upgrade'), self.log)

    def test_registration_and_audit(self):
        self.assertEqual(ha.SPEC.protocol, 'AACHA1')
        source = ha.SHEET.announce_native((GAME / ha.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(ha.SHEET.audit(source, GUI, BINDINGS), [])


class RelationHistoryTests(unittest.TestCase):
    CONTEXTS = {'HouseRelation.GetHistory': 'HouseRelationChange'}

    def setUp(self):
        change = Obj(GetChangeDate=Obj(GetString='3 de mayo de 1066'), GetDescription='Matrimonio entre casas',
                     GetChangeAmount=10, NonZeroAmount=True, GetLevel=Obj(GetName='Aliadas'))
        self.relation = Obj(GetHistory=[change], GetLevel=Obj(GetName='Aliadas'), GetTooltip='Alianza duradera',
                            GetNameNoTooltip='Kimiko-Taira', IsIndexAtRelationChange=lambda index: True)
        window = Obj(GetLeftHouse=Obj(GetBaseNameNoTooltip='Kimiko'), GetRightHouse=Obj(GetBaseNameNoTooltip='Taira'))
        self.h = harness(self, hr, self.CONTEXTS, {}, HouseRelationHistoryWindow=window, HouseRelation=self.relation,
                         **environment((), [], GetPlayer=player()))
        self.h.e.values['aac_hr_open'] = 'yes'

    def test_reads_the_history(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'house_relation_history')
        self.assertEqual(h.speak(), 'Historia de la relación entre las casas Kimiko y Taira. Relación actual: Aliadas.')
        self.assertEqual(h.speak('_down'), '1 cambio.')
        self.assertEqual(h.speak('_down'), '3 de mayo de 1066: Matrimonio entre casas, +10,0. Nivel: Aliadas.')

    def test_registration_and_audit(self):
        self.assertEqual(hr.SPEC.protocol, 'AACHR1')
        source = hr.SHEET.announce_native((GAME / hr.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(hr.SHEET.audit(source, GUI, BINDINGS), [])
        hr.adapt_window((GAME / hr.SOURCE).read_text(encoding='utf-8-sig'), 'sesion')


class HouseSheetOpenersTests(unittest.TestCase):
    def test_house_sheet_opens_the_three_windows(self):
        rows = {s.key: s for c in hs.SHEET.categories for s in c.segments}
        self.assertIn("OpenGameViewData('dynasty_legacy_window'", rows['perk_cost'].action.action)
        self.assertIn("ToggleGameViewData('house_aspiration_window'", rows['aspiration'].action.action)
        self.assertIn("ToggleGameViewData('house_relation_history_window'", rows['house_relations'].action.action)


if __name__ == '__main__':
    unittest.main()
