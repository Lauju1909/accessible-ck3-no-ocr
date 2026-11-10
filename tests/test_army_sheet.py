"""0.8.0: ventana del ejército (army_window, AACAR1) y del combate (combat_window, AACBT1), solo lectura."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import army_sheet as ar  # noqa: E402
import combat_sheet as bt  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
YOU = Obj(GetID=1)


COMPARISONS = dict(EqualTo_CFixedPoint=lambda a, b: float(a) == float(str(b).rsplit(')', 1)[-1]),
                   NotEqualTo_int32=lambda a, b: int(a) != int(str(b).rsplit(')', 1)[-1]))


def commander(name, advantage, mine=False):
    return Obj(IsValid=True, GetNameNoTooltip=name, GetCommanderAdvantage=advantage, Self=YOU if mine else Obj(),
               GetCommanderAdvantageDesc='Ventaja de mando')


class ArmyTests(unittest.TestCase):
    CONTEXTS = {'ArmyWindow.GetTroopItems': 'TroopItem'}
    DATACONTEXTS = {'Army.GetCommander': 'Character', 'ArmyWindow.GetAttachedToArmy': 'Army'}

    def setUp(self):
        self.boss = commander('Tú', 12, mine=True)
        composition = Obj(GetSoldierCountString='1261', GetArmyQualityName='Calidad buena')
        self.army = Obj(GetNameNoTooltip='1º Ejército de Úlster', GetComposition=composition, IsRaidArmy=False,
                        IsBarterArmy=False, GetArmyAttritionPercentage=0, GetSupplyStateTooltip='Suministros llenos',
                        GetCommander=self.boss, HasEventTroops=False, HasAcclaimedKnights=True, GetNumAcclaimedKnights=2,
                        BuildAcclaimedKnightsBreakdown='Caballeros aclamados', IsControlledByCompanionAI=False,
                        CommanderIsOwner=True, GetMovementInfoForTooltip='Quedan 12 días', GetAIOrderDesc='Reunirse',
                        GetRaidLoot=0, GetLootCap=0, GetBarterLoot=0, GetArmyAttrition=0,
                        GetOwner=Obj(Custom=lambda key: {'KnightCulturePluralNoTooltip': 'Campeones'}[key]),
                        GetArmyAttritionBreakdownPercentage='', GetTruncatedSupplyChange=0)
        self.window = Obj(GetUnitItem=Obj(GetStatusDescription='En movimiento: quedan 12 días'), GetCurrentSupply=870,
                          GetFullSupplyCapacity=1000, ShowSupplyTrend=False, GetMaxNumberOfSoldiers=1400,
                          GetCurrentNumberOfSoldiers=1261,
                          GetArmyCompositionString='Levas 900', IsAttachedToAnyUnit=False,
                          GetAttachedToArmy=Obj(GetNameNoTooltip='2º Ejército'), BuildDetachFromUnitTooltip='Separar',
                          BuildEventTroopList='', GetTroopItems=[
                              Obj(GetName='Levas', GetCount=900, IsKnight=False, BuildTroopItemTooltip=lambda army: 'Levas de tu dominio'),
                              Obj(GetName='Campeones: TOTAL', GetCount=8, IsKnight=True, BuildTroopItemTooltip=lambda army: 'Campeones: 8')])
        env = environment(('army',), [], GetPlayer=YOU)
        env.update(ArmyWindow=self.window, Army=self.army, ObjectsEqual=lambda a, b: a is b, **COMPARISONS)
        self.h = harness(self, ar, self.CONTEXTS, self.DATACONTEXTS, **env)

    def test_reads_the_window_in_order(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'army')
        self.assertEqual(h.speak(), 'Ejército. 1º Ejército de Úlster. 1261 soldados. En movimiento: quedan 12 días.')
        self.assertEqual(h.speak('_down'), 'Desgaste: 0%.')
        self.assertEqual(h.speak('_down'), 'Suministros: 870 de 1000.')
        self.assertEqual(h.speak('_down'), 'Comandante: Tú (tú), ventaja 12, comandado por el gobernante.')
        self.assertEqual(h.speak('_down'), 'Soldados: 1261, Calidad buena, de 1400.')
        self.assertEqual(h.speak('_down'), 'Levas: 900.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Levas de tu dominio')
        self.assertEqual(h.speak('_down'), 'Campeones: 8.')
        self.assertEqual(h.speak('_down'), 'Caballeros aclamados: 2.')
        self.assertEqual(h.speak('_down'), 'En movimiento: quedan 12 días.')

    def test_review_fixes_attrition_trend_full_army_and_followed_army(self):
        # Revisión de 0.8.0: el desgaste es una fracción (0,05 se ve 5%), la tendencia sigue el cambio de suministros, el
        # máximo solo se lee con el ejército incompleto y el ejército seguido se lee dentro de su datacontext.
        self.army.GetArmyAttritionPercentage, self.army.GetArmyAttrition = 0.05, -63
        self.army.GetArmyAttritionBreakdownPercentage = 'Invierno: 5%'
        self.window.ShowSupplyTrend, self.army.GetTruncatedSupplyChange = True, 12
        self.window.GetCurrentNumberOfSoldiers = 1400
        self.window.IsAttachedToAnyUnit = True
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('_down'), 'Desgaste: 5%.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Desgaste mensual: 5%, soldados al mes: -63. Invierno: 5%')
        self.assertEqual(h.speak('_down'), 'Suministros: 870 de 1000, subiendo.')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Soldados: 1261, Calidad buena.')
        for _ in range(4):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Siguiendo a 2º Ejército.')
        self.assertTrue(next(s for c in ar.CATEGORIES for s in c.segments if s.key == 'attached').lazy)

    def test_disband_key_is_ceded_and_other_native_keys_are_announced(self):
        source = ar.SHEET.announce_native((GAME / ar.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertIn('aac_ar_said', source)
        click = source.index('onclick = [ArmyWindow.DisbandSelected]')
        disband = source[source.rindex('{', 0, click):click]
        self.assertIn('enabled', disband)
        for label in ('Fusionar ejércitos', 'Dividir el ejército por la mitad', 'Crear un ejército nuevo',
                      'Separar tropas para el asedio', 'Detener el ejército'):
            self.assertIn(label, source)


class CombatTests(unittest.TestCase):
    CONTEXTS = {'CombatWindow.GetLeftSideMaaTypes': 'CombatMaaItem', 'CombatWindow.GetRightSideMaaTypes': 'CombatMaaItem'}
    DATACONTEXTS = {'CombatWindow.GetLeftSideCommander': 'Character', 'CombatWindow.GetRightSideCommander': 'Character'}

    def setUp(self):
        side = lambda men, fighting, casualties, label, still=True: Obj(
            GetComposition=Obj(GetSoldierCountString=men, GetArmyCompositionTooltip='Composición'),
            GetCurrentFightingMen=fighting, GetSoftCasualties=casualties, GetPursuingRetreatingLabel=label,
            IsStillFighting=still)
        item = Obj(GetMenAtArmsType=Obj(GetNameNoTooltip='Huscarles'), GetCurrentStrength=200, GetMaxStrength=250,
                   GetRegimentCount=2, GetStat=lambda key: {'damage': 40, 'toughness': 25, 'pursuit': 10, 'screen': 5}[key])
        self.right_commander = Obj(IsValid=False, GetNameNoTooltip='', GetCommanderAdvantage=0, Self=Obj())
        self.window = Obj(
            GetWonLostLabel='Victoria', GetName='Batalla de Adragh', IsCombatInPursuitPhase=True, IsAttackerOnLeftSide=True,
            GetLeftSideCommander=commander('Tú', 30, mine=True), GetRightSideCommander=self.right_commander,
            GetLeftSideCommanderTooltip='Tu comandante', GetRightSideCommanderTooltip='Su comandante',
            GetLeftSideMainParticipant=Obj(GetNameNoTooltip='Úlster'), GetRightSideMainParticipant=Obj(GetNameNoTooltip='Meath'),
            GetLeftSideRealmFlagTooltip='Estandarte', GetRightSideRealmFlagTooltip='Estandarte',
            GetLeftCombatSide=side('3550', 3550, 433, 'Persiguiendo'), GetRightCombatSide=side('792', 0, 0, 'En retirada', still=False),
            GetLeftSideRelation='tuyo(s)', GetRightSideRelation='del enemigo',
            GetLeftKnightCount=15, GetRightKnightCount=0, GetLeftKnightBreakdown='Campeones', GetRightKnightBreakdown='',
            GetAdvantage=9, GetLeftRoll=7, GetRightRoll=3, GetAdvantageDescription='Desglose',
            GetCurrentPhaseTooltip='Persecución',
            GetCombat=Obj(GetProvince=Obj(GetTerrain=Obj(GetName='Llanuras'))),
            GetLeftSideMaaTypes=[item], GetRightSideMaaTypes=[])
        env = environment(('combat',), [], GetPlayer=YOU)
        env.update(CombatWindow=self.window, ObjectsEqual=lambda a, b: a is b)
        self.h = harness(self, bt, self.CONTEXTS, self.DATACONTEXTS, **env)

    def test_reads_header_sides_and_knights(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'combat')
        self.assertEqual(h.speak(), 'Victoria. Batalla de Adragh. Fase: persecución.')
        self.assertEqual(h.speak('_down'), 'Bando izquierdo tuyo(s), atacante. Comandante: Tú (tú), ventaja 30.')
        self.assertEqual(h.speak('_down'), 'Estandarte: Úlster.')
        self.assertEqual(h.speak('_down'), 'Bando izquierdo: 3550 luchando, 433 en desbandada. Persiguiendo.')
        self.assertEqual(h.speak('_down'), 'Bando izquierdo, campeones: 15.')
        self.assertEqual(h.speak('_down'), 'Bando derecho del enemigo, defensor. Sin comandante.')
        h.speak('_down')
        # El bando que huye solo muestra su total, como la ventana.
        self.assertEqual(h.speak('_down'), 'Bando derecho: 792 soldados. En retirada.')

    def test_main_phase_header_has_no_result_and_figures_are_truncated(self):
        # Revisión de 0.8.0: el resultado solo se ve en la persecución y el |0 del juego trunca (3549,6 se ve 3549).
        self.window.IsCombatInPursuitPhase, self.window.GetWonLostLabel = False, ''
        left = self.window.GetLeftCombatSide
        left.GetCurrentFightingMen, left.GetSoftCasualties, left.GetPursuingRetreatingLabel = 3549.6, 433.5, 'Persiguiendo'
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Batalla de Adragh. Fase: batalla.')
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Bando izquierdo: 3549 luchando, 433 en desbandada.')

    def test_missing_commander_never_reads_character_getters(self):
        # El comandante nulo se lee solo con «Sin comandante»: la variante con datos está en un contenedor lazy.
        self.assertTrue(any(s.key == 'right_no_commander' for c in bt.CATEGORIES for s in c.segments))
        self.assertTrue(next(s for c in bt.CATEGORIES for s in c.segments if s.key == 'left_commander').lazy)


if __name__ == '__main__':
    unittest.main()
