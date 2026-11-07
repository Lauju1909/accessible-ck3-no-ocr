"""0.7.11: resumen de batalla (battle_summary, AACBS1): la ventana en el orden de la imagen, detalles y Descartar."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import battle_summary_sheet as bs  # noqa: E402
import campaign_sheets  # noqa: E402
from gui_source import parse  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_main_tab_sheets import LOC, SESSION, environment, harness, person  # noqa: E402
from test_war_sheets import Live  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
W = bs.W
TEXTS = {'BATTLE_SUMMARY_FLAVOR_BATTLE': 'Batalla', 'BATTLE_SUMMARY_FLAVOR_MINOR_BATTLE': 'Escaramuza',
         'BATTLE_SUMMARY_FLAVOR_BIG_LOSSES': 'Masacre', 'game_concept_war_score': 'Puntuación bélica', 'game_concept_gold': 'Oro',
         'game_concept_prestige': 'Prestigio', 'game_concept_prestige_experience': 'Fama', 'game_concept_contribution': 'Contribución',
         'BS_INITIAL_SOLDIERS': 'Soldados iniciales', 'BS_LOSSES': 'Bajas', 'BS_SURVIVORS': 'Supervivientes',
         'BATTLE_SUMMARY_DETAILS': 'Detalles', 'DISMISS': 'Descartar', 'GOTO_PROVINCE': 'Ir allí', 'MINIMIZE': 'Ocultar',
         'BATTLE_SUMMARY_SOLDIERS': 'Soldados', 'BATTLE_SUMMARY_KNIGHTS': 'Caballeros', 'BATTLE_SUMMARY_TOTAL': 'Total',
         'BATTLE_SUMMARY_MAIN_PHASE': 'Fase principal', 'BATTLE_SUMMARY_PURSUIT': 'Persecución', 'ARMY_VIEW_LEVIES': 'Levas',
         'BATTLE_SUMMARY_KILLS': 'Muertes', 'BATTLE_SUMMARY_SORT_LOSSES': 'Bajas', 'BATTLE_SUMMARY_YOUR_SOLDIERS': 'Tus soldados',
         'BATTLE_SUMMARY_ENEMY_SOLDIERS': 'Soldados enemigos', 'BATTLE_SUMMARY_SORT_ORDER_DESC': 'Cambiar ordenación',
         'BATTLE_SUMMARY_AUTO_EXPAND': 'Expandir automáticamente', 'BATTLE_SUMMARY_KNIGHTS_STATS': 'Estadísticas',
         'BATTLE_SUMMARY_KNIGHTS_EVENTS': 'Eventos', 'game_concept_prowess': 'Destreza',
         'BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT': 'Sufrió heridas en esta batalla', 'BATTLE_SUMMARY_KNIGHTS_KILLED_TT': 'Murió en esta batalla',
         'BATTLE_SUMMARY_KILLS_TOTAL_TT': 'Muertes totales', 'BATTLE_SUMMARY_KILLS_MAIN_TT': 'Muertes durante fase principal',
         'BATTLE_SUMMARY_LOSSES_TOTAL_TT': 'Bajas totales', 'BATTLE_SUMMARY_REGIMENT_COUNT': 'Número de tropas. Restantes/Iniciales'}


def regiment(kind: str, final: int, initial: int, kills: int, losses: int, name: str = '') -> Obj:
    maa = Obj(GetNameNoTooltip=name, GetBaseTypeName='Infantería pesada')
    return Obj(IsLevy=kind == 'levy', IsKnight=kind == 'knight', IsMaa=kind == 'maa', GetMenAtArmsType=maa,
               GetFinalCount=final, GetInitialCount=initial, GetTotalKills=kills, GetMainKills=kills - 10,
               GetPursuitKills=10, GetTotalLosses=losses, GetMainLosses=losses, GetPursuitLosses=0,
               GetPursuitLossesByMaa=0, GetPursuitLossesSelf=0)


class BattleSummaryTests(unittest.TestCase):
    CONTEXTS = {bs.LEFT_SOLDIERS: 'RegimentCombatStats', bs.RIGHT_SOLDIERS: 'RegimentCombatStats',
                bs.LEFT_KNIGHTS: 'RegimentCombatStats', bs.RIGHT_KNIGHTS: 'RegimentCombatStats', bs.BATTLE_EVENTS: 'BattleEvent'}
    DATACONTEXTS = {f'{W}.GetLeftSideResult.GetCommander': 'Character', f'{W}.GetRightSideResult.GetCommander': 'Character',
                    f'{W}.GetLeftSideMainParticipant': 'Character', f'{W}.GetRightSideMainParticipant': 'Character',
                    bs.TERRAIN: 'Terrain', 'RegimentCombatStats.GetKnight': 'Character'}

    def setUp(self):
        self.log = log = []
        self.opened = []
        self.shown = None                       # None, 'soldiers' o 'knights'
        test = self
        self.me = person('Ívar', 1, IsLocalPlayer=True, IsRuler=True, GetProwess=12, Custom=lambda key: 'caballeros',
                         GetNameNoTooltip='Ívar', IsAlive=True, IsFemale=False)
        self.enemy = person('Áed', 2, IsRuler=True, GetProwess=8, Custom=lambda key: 'campeones',
                            GetNameNoTooltip='Áed', IsAlive=True, IsFemale=False)
        # La ventana pone Character.GetNameNoTooltip (nombre corto), no el nombre completo de la interfaz.
        self.knight = person('Ulf Ragnarsson de Dublín', 3, GetProwess=15, GetNameNoTooltip='Ulf', IsAlive=True, IsFemale=False)
        self.fallen = person('Domuel mac Fergus', 4, GetProwess=13, GetNameNoTooltip='Domuel', IsAlive=False, IsFemale=False,
                             GetOpinionOf=lambda other: -3)

        def side(commander, initial, lost):
            return Obj(GetCommander=commander, GetInitialNumberOfSoldiers=initial, GetNumberOfLostSoldiers=lost,
                       GetNumberOfSurvivingSoldiers=initial - lost)
        result = Obj(PlayerGotGold=False, PlayerGotPrestige=True, GetPlayerPrestigeGain=35, PlayerGotPiety=False,
                     PlayerIsWinnerWarLeader=True, GotWarContribution=lambda who: True, GetWarContribution=lambda who: 40,
                     GetPlayerGoldGain=0, GetPlayerPietyGain=0)
        knight_stats = Obj(GetKnight=self.knight, GetTotalKills=24.5)
        fallen_stats = Obj(GetKnight=self.fallen, GetTotalKills=15)
        self.window = Live(
            GetWonLostLabel='Victoria', IsMinorBattle=False, IsBigLosses=False,
            GetLocation=Obj(GetNameNoTooltip='Ailech', GetTerrain=Obj(GetNameNoTooltip='Colina', GetEffects='Ventaja del defensor: +5',
                                                                       IsValid=True)),
            GetEndDate='15 noviembre 874', GetLeftSideResult=side(self.me, 5135, 220), GetRightSideResult=side(self.enemy, 1500, 900),
            GetLeftSideMainParticipant=self.me, GetRightSideMainParticipant=self.enemy,
            GetLeftSideCommanderTooltip='Ívar, comandante', GetRightSideCommanderTooltip='Áed, comandante',
            GetLeftSideRealmFlagTooltip='Reino de Úlster', GetRightSideRealmFlagTooltip='Reino de Ailech',
            IsKnightWounded=lambda who: who is test.enemy, IsKnightKilled=lambda who: False,
            GetCombatResultData=result, GetWarScore=0.26,
            GetLeftTotalTooltip='Tamaño inicial del ejército: 5135', GetRightTotalTooltip='Tamaño inicial del ejército: 1500',
            IsAutoExpand=False, IsSortDescending=True, IsPlayerAttacker=True,
            GetLeftSoldiersStats=[regiment('levy', 4915, 5135, 700, 220), regiment('maa', 100, 100, 80, 0, 'Huscarles')],
            GetRightSoldiersStats=[regiment('levy', 600, 1500, 220.5, 900)],
            GetLeftKnightsStats=[knight_stats], GetRightKnightsStats=[fallen_stats], GetBattleEvents=[],
            GetKnightKills=lambda who: 24.5, GetEventSequenceSizeText=lambda who: '',
            live={'IsSoldiersShown': lambda: test.shown == 'soldiers', 'IsKnightsShown': lambda: test.shown == 'knights',
                  'OnShowSoldiers': lambda: (log.append('soldiers'), setattr(test, 'shown', 'soldiers'))[0],
                  'OnShowKnights': lambda: (log.append('knights'), setattr(test, 'shown', 'knights'))[0],
                  'RestoreSort': lambda: log.append('restore'), 'Dismiss': lambda: log.append('dismiss'),
                  'Close': lambda: log.append('close'), 'GoToProvince': lambda: log.append('goto'),
                  'SetDisplayedPhase': lambda: lambda phase: log.append(('phase', number(phase))),
                  'ToggleSortOrder': lambda: log.append('sort'), 'ToggleAutoExpand': lambda: log.append('auto')})
        env = environment((), self.opened, Localize=lambda key: {**LOC, **TEXTS}.get(key, key))
        self.h = harness(self, bs, self.CONTEXTS, self.DATACONTEXTS, **{W: self.window},
                         IsDataModelEmpty=lambda model: not model, EqualTo_CFixedPoint=lambda a, b: number(a) == number(b),
                         PdxGuiTriggerAllAnimations=lambda name: log.append(('animate', name)), **env)
        self.h.e.values.update(aac_bs_open='yes', regiment_tab='total', knight_tab='stats')

    def test_summary_reads_the_window_in_the_order_of_the_image(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'battle_summary')
        self.assertEqual(h.publish().speech, 'Victoria. Batalla en Ailech. 15 noviembre 874.')
        self.assertEqual(h.speak('_down'), 'Ívar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Ívar, comandante')
        h.press('confirm')
        self.assertEqual(self.opened, [1])
        self.assertEqual(h.speak('_down'), 'Estandarte: Ívar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Reino de Úlster')
        # Sin oro ni piedad; el líder vencedor gana fama.
        self.assertEqual(h.speak('_down'), '35 Fama.')
        self.assertEqual(h.speak('_down'), '+26% Puntuación bélica.')
        self.assertEqual(h.speak('_down'), '+40 Contribución.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Contribución bélica cambiada por +40')
        self.assertEqual(h.speak('_down'), 'Enemigo: Áed, BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT.'.replace(
            'BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT', 'Sufrió heridas en esta batalla'))
        self.assertEqual(h.speak('_down'), 'Estandarte: Áed.')
        self.assertEqual(h.speak('_down'), 'Tu ejército. Tamaño inicial del ejército: 5135.')
        self.assertEqual(h.speak('_down'), 'Ejército enemigo. Tamaño inicial del ejército: 1500.')
        self.assertEqual(h.speak('_down'), 'Tus soldados: Soldados iniciales: 5135, Bajas: 220, Supervivientes: 4915.')
        self.assertEqual(h.speak('_down'), 'Terreno: Colina.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Colina. Ventaja del defensor: +5')
        # El lado derecho se ve espejado: supervivientes, bajas e iniciales.
        self.assertEqual(h.speak('_down'), 'Soldados enemigos: Supervivientes: 600, Bajas: 900, Soldados iniciales: 1500.')
        self.assertEqual(h.speak('_down'), 'Detalles.')
        self.assertEqual(h.speak('_down'), 'Descartar.')
        self.assertEqual(h.speak('_down'), 'Ir allí.')
        self.assertEqual(h.speak('_down'), 'Ocultar: Escape.')
        h.press('confirm')
        self.assertEqual(self.log, ['close'])
        self.assertEqual(h.announce(), 'Resumen oculto.')

    def test_dismiss_takes_intro_from_the_native_button(self):
        h = self.h
        h.claim()
        h.publish()
        for _ in range(13):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Descartar.')
        h.press('confirm')
        self.assertEqual(self.log, ['dismiss'])
        self.assertEqual(h.announce(), 'Descartado.')
        # El botón primario nativo (Intro, Alt+C) está deshabilitado mientras la hoja tiene el foco.
        source = (GAME / bs.SOURCE).read_text(encoding='utf-8-sig')
        self.assertEqual(bs.SHEET.audit(source, GUI, BINDINGS), [])
        _, windows = bs.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        native = next(b for b in parse(windows['gui/window_battle_summary.gui']).descendants()
                      if b.kind == 'button_primary' and b.get('name') == 'dismiss')
        self.assertIn('aac_campaign_focus', next(p.value for p in native.properties if p.key == 'enabled'))

    def test_details_jump_to_the_soldiers_and_ctrl_2_to_the_knights(self):
        h = self.h
        h.claim()
        h.publish()
        for _ in range(12):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Detalles.')
        h.press('confirm')
        self.assertEqual(self.log, ['soldiers', 'restore'])
        h.settle()
        self.assertEqual(h.publish().speech, 'Soldados. Pestaña: Soldados.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Ctrl+1: Soldados. Ctrl+2: Caballeros')
        self.assertEqual(h.speak('_down'), 'Total, seleccionado.')
        self.assertEqual(h.speak('_down'), 'Fase principal.')
        h.press('confirm')
        self.assertEqual(h.e.values['regiment_tab'], 'main')
        self.assertIn(('phase', 1), self.log)
        self.assertEqual(h.announce(), 'Fase principal, seleccionado.')
        self.assertEqual(h.speak('_down'), 'Persecución.')
        self.assertEqual(h.speak('_down'), 'Cambiar ordenación: descendente.')
        self.assertEqual(h.speak('_down'), 'Tus soldados (2).')
        self.assertEqual(h.speak('_down'), 'Levas, Muertes: 690, tropas: 4915 de 5135, Bajas: 220.')
        self.assertEqual(h.speak('_down'), 'Huscarles, Muertes: 70, tropas: 100 de 100, Bajas: 0.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Huscarles. Tipo: Infantería pesada. Muertes durante fase principal. Número de tropas. Restantes/Iniciales. '
                         'BATTLE_SUMMARY_LOSSES_MAIN_TT')
        self.assertEqual(h.speak('_down'), 'Soldados enemigos (1).')
        self.assertEqual(h.speak('_down'), 'Levas, Muertes: 210, tropas: 600 de 1500, Bajas: 900.')
        self.assertEqual(h.speak('_down'), 'Expandir automáticamente: no.')
        # Ctrl+2 nativo: Caballeros.
        self.shown = 'knights'
        h.settle()
        self.assertEqual(h.publish().speech, 'Caballeros. Pestaña: Caballeros.')
        self.assertEqual(h.speak('_down'), 'Estadísticas, seleccionado.')
        self.assertEqual(h.speak('_down'), 'Eventos.')
        self.assertEqual(h.speak('_down'), 'Cambiar ordenación: descendente.')
        self.assertEqual(h.speak('_down'), 'Tus caballeros (1).')
        # 0.7.13: el |0 del juego trunca (24,5 se ve 24), el nombre es el corto y se añade la opinión del retrato.
        self.assertEqual(h.speak('_down'), 'Ulf, Muertes: 24, Destreza: 15, opinión +5.')
        h.press('confirm')
        self.assertEqual(self.opened, [3])
        self.assertEqual(h.speak('_down'), '(1) campeones enemigos.')
        # Calavera del retrato: muerto aunque la batalla no lo dé por caído; opinión negativa con su signo.
        self.assertEqual(h.speak('_down'), 'Domuel, Muertes: 15, Destreza: 13, opinión -3, muerto.')

    def test_registry_generation_and_event_layer(self):
        spec = bs.SPEC
        self.assertEqual((spec.prefix, spec.protocol, spec.layer, spec.gui_mode), ('aac_bs_', 'AACBS1', 'dialog', True))
        # 0.7.13: otra vez en el registro (experimento de memoria): el mod generado la lleva.
        self.assertIn(spec, campaign_sheets.SHEETS)
        hud, windows = bs.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        window = parse(windows['gui/window_battle_summary.gui'])
        names = {b.get('name') for b in window.descendants()}
        self.assertTrue({'aac_bs_beat', 'aac_battle_summary_sheet'} <= names)
        self.assertIn('aac_bs_watch', hud)
        # Ya es una salida de la capa de eventos: el instalador no cambia de inventario.
        import event_accessibility
        self.assertIn('gui/window_battle_summary.gui', event_accessibility.read_contract()['outputs'])


if __name__ == '__main__':
    unittest.main()
