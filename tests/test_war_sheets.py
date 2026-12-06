"""0.4.1: declarar guerra (AACDW1), Ver guerra / Ofrecer paz (AACWO1) y la lista de guerras (Ctrl+Mayús+W, AACWL1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import declare_war_sheet as dw  # noqa: E402
from gui_source import parse  # noqa: E402
from protocol import Decoder  # noqa: E402
from sheet_harness import Obj, SheetHarness  # noqa: E402
import war_overview_sheet as wo  # noqa: E402
import wars_sheet as wl  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, candidate, environment, harness  # noqa: E402

MODULES = (dw, wo, wl)
W = 'CharacterInteractionConfirmationWindow'
DW = 'DeclareWarInteractionWindow'


class Live(Obj):
    """Objeto con atributos calculados al leerlos: acciones nativas (registran) y estados que cambian."""

    def __getattr__(self, name):
        live = self.__dict__.get('live', {})
        if name in live:
            return live[name]()
        raise AttributeError(f'Atributo no simulado: {name}')


FAITH = Obj(GetAdherentNamePlural='cristianos')


def fighter(name: str, ident: int, **values) -> Obj:
    base = dict(GetMilitaryStrengthText='4 500', GetShortUIName=name, GetFaith=FAITH, IsPlayer=False,
                GetTopLiege=Obj(HasRealmLaw=lambda law: False))
    return candidate(name, ident, **{**base, **values})


def side_item(character, soldiers: str, gold: int, allies: int) -> Obj:
    return Obj(GetCharacter=character, GetComposition=Obj(GetSoldierCountString=soldiers), GetGold=gold, GetAllyCount=allies)


class DeclareWarTests(unittest.TestCase):
    CONTEXTS = {f'{DW}.GetCasusBelliItems': 'CasusBelliItem', f'{DW}.GetTitleItems': 'CasusBelliTitleItem',
                f'{DW}.GetDefenders': 'WarAllyItem', dw.ALLY_LIST: 'CharacterListItem', f'{W}.GetOptionItems': 'OptionItem'}
    DATACONTEXTS = {'WarAllyItem.GetCharacter': 'Character', 'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log = log = []
        self.opened = []
        self.chosen = None
        self.tab = 'Si ganas'
        self.allies_shown = False
        self.hook = False
        test = self
        self.me = fighter('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        self.other = fighter('Bjorn', 2)
        self.liege = fighter('Magnus', 3)

        def cb(label, valid=True):
            item = Live(GetLabel=label, IsValid=valid, GetInvalidText='' if valid else 'No tienes derechos',
                        live={'OnClick': lambda: test.pick(item)})
            return item
        self.cbs = [cb('Reclamación de jure'), cb('Conquista', valid=False)]

        def goal(name):
            item = Live(GetName=name, GetBlockers='', selected=False,
                        live={'IsSelected': lambda: item.__dict__['selected'],
                              'OnClick': lambda: (log.append(('goal', name)), item.__dict__.update(selected=not item.__dict__['selected']))[0]})
            return item
        self.goals = [goal('Condado de Viken')]
        option = Live(GetName='Usar anzuelo', IsValid=True, CanBeChanged=True, IsShown=True, GetTooltip='Gastas un anzuelo',
                      live={'HasOption': lambda: test.hook,
                            'OnClick': lambda: (log.append(('option',)), setattr(test, 'hook', not test.hook))[0]})
        ally = Obj(GetCharacter=fighter('Tostig', 4))
        self.allies = Live(GetHeaderTitle='Atacantes', GetAllyList=Obj(GetList=[ally]),
                           live={'IsShown': lambda: test.allies_shown,
                                 'Close': lambda: setattr(test, 'allies_shown', False)})
        self.window = Live(
            GetHeader='Declarar guerra', GetAttackerCharacter=side_item(self.me, '3200', 120, 1),
            GetDefenderCharacter=side_item(self.other, '2100', 45, 0),
            GetMilitaryStrength='Su fuerza militar es baja respecto a la nuestra',
            GetMilitaryStrengthInfo=Obj(GetRatioDescription='Tú: 5000; ellos: 2000'),
            ShowAlliesForCharacter=lambda item: (log.append(('allies', item.GetCharacter.GetUINameNoTooltip)),
                                                 setattr(test, 'allies_shown', True)),
            GetAllyListContext=self.allies, DefenderTopLiegeMightJoinLater=True,
            GetDefenderRelationToTopLiegeDesc='Bjorn es vasallo de Magnus', GetDefenderTopLiegeCharacter=side_item(self.liege, '9000', 300, 0),
            GetProtectVassalInteractionValue=25, GetProtectVassalInteractionBreakdown='Protege a sus vasallos',
            HasNoValidCasusBellis=False, GetCasusBelliItems=self.cbs, CanShowWarGoalSubview=True, GetTitleItems=self.goals,
            UsesMutuallyExclusiveTitles=False, GetCurrentTabMainOutputDescription='Ganarás Viken',
            GetCurrentTabEffectsDescription='Tregua de 5 años', GetClaimant=Obj(IsValid=False),
            GetCbType=Obj(IsWhitePeacePossible=True, GuiAttackerFaithMightJoin=False, GuiDefenderFaithMightJoin=True),
            ShouldShowAdditionalWarning=True, WriteAdditionalWarningMessage='Gastará el anzuelo fuerte',
            GetDefenders=[Obj(GetCharacter=fighter('Olaf', 5), GetAllianceReason='Alianza por matrimonio')],
            HasCost=True, GetSpecificCost=lambda c: {'prestige': 100, 'gold': 50}.get(c, 0), CanAffordCosts=True,
            GetCostDescription='100 de prestigio y 50 de oro', GetDeclareWarButtonTooltip='Elige un casus belli',
            IsBreakingTruce=False, IsBreakingAlliance=False,
            live={'HasSelectedCasusBelli': lambda: test.chosen is not None, 'GetSelectedCasusBelliItem': lambda: test.chosen,
                  'CanSend': lambda: test.chosen is not None, 'GetCurrentTabEffectsLabel': lambda: test.tab,
                  'SetEffectsTabDefeat': lambda: setattr(test, 'tab', 'Si pierdes'),
                  'SetEffectsTabWhitePeace': lambda: setattr(test, 'tab', 'Paz blanca'),
                  'SetEffectsTabVictory': lambda: setattr(test, 'tab', 'Si ganas'),
                  'ToggleHookCheckbox': lambda: log.append(('hook',)), 'Send': lambda: log.append(('send',))})
        self.base = Obj(GetSendName='Declarar guerra', GetPuppetOrActor=self.me, GetRecipient=self.other,
                        IsActorRecipientSame=False, HasInteractionDescription=True,
                        GetInteractionDescription='Declara la guerra a un enemigo.', GetInteractionTooltip='',
                        GetOptionItems=[option], HasExclusiveOptions=False)
        self.h = harness(self, dw, self.CONTEXTS, self.DATACONTEXTS, **{DW: self.window, W: self.base},
                         ObjectsEqual=lambda a, b: a is b, **environment((), self.opened))
        self.h.e.values.update(aac_dw_open='yes')

    def pick(self, item):
        self.log.append(('cb', item.GetLabel))
        self.chosen = None if self.chosen is item else item

    def test_reading_order_choose_casus_belli_goal_effects_and_send(self):
        h = self.h
        h.e.values['aac_campaign_focus'] = 'interaction_menu'     # se abre desde el menú de interacciones
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'declare_war')
        self.assertEqual(h.speak(), 'Declarar guerra, a Bjorn.')
        self.assertEqual(h.speak('_down'), 'Soldados: Harold 3200, Bjorn 2100. Su fuerza militar es baja respecto a la nuestra.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tú: 5000; ellos: 2000')
        self.assertEqual(h.speak('_down'), 'Oro: Harold 120, Bjorn 45.')
        self.assertEqual(h.speak('_down'), 'Tus aliados: 1. Intro: ver la lista.')
        self.assertEqual(h.speak('_down'), 'Aliados de Bjorn: 0. Intro: ver la lista.')
        self.assertEqual(h.speak('_down'), 'Bjorn es vasallo de Magnus. Magnus se unirá a la guerra (25). Soldados: 9000. Oro: 300.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Protege a sus vasallos')
        self.assertEqual(h.speak('_down'), 'DECLARE_WAR_CHOOSE_CASUS_BELLI_INSTRUCTION.')
        self.assertEqual(h.speak('_down'), 'Reclamación de jure.')
        self.assertEqual(h.speak('_down'), 'Conquista, no válido.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'No tienes derechos')
        # Sin casus belli no se puede declarar: Ctrl+Intro dice el motivo.
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige un casus belli.')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('cb', 'Reclamación de jure')])
        self.assertEqual(h.announce(), 'Elegido: Reclamación de jure.')
        # Elegido, la lista se oculta: el cursor va al casus belli elegido y lo lee.
        h.settle()
        self.assertEqual(h.publish().speech, 'Casus belli: Reclamación de jure. Intro: cambiar.')
        self.assertEqual(h.speak('_down'), 'DECLARE_WAR_CHOOSE_WARGOAL_INSTRUCTION.')
        self.assertEqual(h.speak('_down'), 'Condado de Viken.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Elegido: Condado de Viken.')
        self.assertEqual(h.speak('_down'), 'Efectos: Si ganas.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Ctrl+1: TAB_DEFEAT. Ctrl+2: TAB_WHITE_PEACE. Ctrl+3: TAB_VICTORY')
        self.assertEqual(h.speak('_down'), 'Ganarás Viken.')
        self.assertEqual(h.speak('_down'), 'Tregua de 5 años.')
        self.assertEqual(h.speak('_down'), 'Usar anzuelo, desactivada.')
        h.press('confirm')
        # La casilla nativa llama a OptionItem.OnClick y después a ToggleHookCheckbox.
        self.assertEqual(self.log[-2:], [('option',), ('hook',)])
        self.assertEqual(h.announce(), 'Activada: Usar anzuelo.')
        self.assertEqual(h.speak('_down'), 'Otros cristianos pueden unirse a la guerra en el bando de Bjorn.')
        self.assertEqual(h.speak('_down'), 'Gastará el anzuelo fuerte.')
        self.assertEqual(h.speak('_down'), 'get_excommunicated_on_defeat_tt.')
        self.assertEqual(h.speak('_down'), 'Se unirán al defensor: 1.')
        self.assertEqual(h.speak('_down'), 'Olaf, fuerza militar 4 500.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Alianza por matrimonio')
        h.press('confirm')
        self.assertEqual(self.opened, [5])
        self.assertEqual(h.speak('_down'), 'WAR_COST game_concept_prestige 100, game_concept_gold 50.')
        self.assertEqual(h.speak('_down'), 'Declarar guerra: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('send',))
        self.assertEqual(h.announce(), 'Enviando: Declarar guerra.')

    def test_takes_the_focus_although_it_is_a_map_interaction_window(self):
        """Run 81c11cf2: con la ventana abierta la sonda vio «C1 … M1» y la hoja no tomó nunca el foco."""
        h = self.h
        h.e.environment.update(IsCenterWindowOpen=True, IsMapInteractionConfirmationWindowOpen=True)
        h.e.values['aac_campaign_focus'] = 'interaction_menu'
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'declare_war')
        self.assertEqual(h.speak(), 'Declarar guerra, a Bjorn.')
        # Otra ventana de mapa sin hoja (sin la de declarar guerra abierta) sigue cediendo.
        # 0.4.2: llamar a la guerra e intervenir también declaran la clase de mapa.
        own = ' '.join(s.raw for s in campaign_sheets.SHEETS if campaign_sheets.MAP_CLASS in s.classes)
        self.assertIn(dw.SPEC.raw, own)
        self.assertIn(f"And(IsMapInteractionConfirmationWindowOpen, Not(", campaign_sheets.NATIVE_BLOCKER)
        h.e.values.update(aac_dw_open='')
        self.assertTrue(h.evaluate(campaign_sheets.NATIVE_BLOCKER))

    def test_first_creation_run_does_not_move_the_cursor(self):
        """Runs e1ac1d96, 1db2f766 y ba389d0a: la primera apertura dejaba el cursor en «options/0/b».

        Los widgets de la hoja se crean la primera vez que su raíz se ve y su ciclo corre una vez
        aunque no sean visibles. Se simula: cada resolutor fuera de las listas corre una vez.
        """
        import re
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Declarar guerra, a Bjorn.')
        markers = re.compile(r'_(forward|back|next|first|last|firstk|lastk|skip)$')

        def outside_items(block):
            parent = block.parent
            while parent is not None:
                if parent.kind == 'item':
                    return False
                parent = parent.parent
            return True
        resolvers = [b for b in h.window.descendants() if b.kind == 'widget' and markers.search(b.get('name') or '')
                     and outside_items(b)]
        self.assertTrue(any(b.get('name') == 'aac_dw_options_last' for b in resolvers))
        for block in resolvers:
            h.step(block)
        self.assertEqual(h.e.values['aac_dw_cursor'], 'heading')
        self.assertEqual(h.speak('_down'), 'Soldados: Harold 3200, Bjorn 2100. Su fuerza militar es baja respecto a la nuestra.')

    def test_effects_tabs_with_ctrl_1_to_3(self):
        h = self.h
        self.chosen = self.cbs[0]
        h.claim()
        h.publish()
        h.press('tab_1')
        self.assertEqual(h.publish().speech, 'Efectos: Si pierdes.')
        h.press('tab_2')
        self.assertEqual(h.publish().speech, 'Efectos: Paz blanca.')
        h.press('tab_3')
        self.assertEqual(h.publish().speech, 'Efectos: Si ganas.')

    def test_without_white_peace_ctrl_2_is_victory(self):
        h = self.h
        self.chosen = self.cbs[0]
        self.window.__dict__['GetCbType'] = Obj(IsWhitePeacePossible=False, GuiAttackerFaithMightJoin=False,
                                                GuiDefenderFaithMightJoin=False)
        h.claim()
        h.publish()
        h.press('tab_1')
        h.publish()
        h.press('tab_2')
        self.assertEqual(h.publish().speech, 'Efectos: Si ganas.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Ctrl+1: TAB_DEFEAT. Ctrl+2: TAB_VICTORY')

    def test_ally_list_opens_reads_and_closes(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Tus aliados: 1. Intro: ver la lista.')
        h.press('confirm')
        self.assertEqual(self.log, [('allies', 'Harold')])
        h.settle()
        self.assertEqual(h.publish().speech, 'Atacantes: 1.')
        self.assertEqual(h.speak('_down'), 'Tostig, fuerza militar 4 500.')
        self.assertEqual(h.speak('_down'), 'Cerrar la lista de aliados: Intro.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Lista de aliados cerrada.')
        h.settle()
        self.assertEqual(h.publish().speech, 'Tus aliados: 1. Intro: ver la lista.')

    def test_generated_window_beats_and_cedes_declare(self):
        source = (GAME / dw.SOURCE).read_text(encoding='utf-8-sig')
        self.assertEqual(dw.SHEET.audit(source, GUI, BINDINGS), [])
        hud, windows = dw.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/interaction_declare_war.gui'])
        root = next(b for b in tree.children if b.get('name') == dw.ROOT)
        self.assertTrue(any(b.get('name') == 'aac_dw_beat' for b in root.descendants()))
        send = next(b for b in tree.descendants() if (b.get('name') or '').strip('"') == 'send_button')
        self.assertIn('aac_campaign_focus', next(p.value for p in send.properties if p.key == 'enabled'))
        self.assertIn('name = aac_dw_watch', hud)


# --- Ver guerra ---
HX = wo.HX


class WarOverviewTests(unittest.TestCase):
    CONTEXTS = {f'{wo.WO}.GetLeftSideParticipantItems': 'WarParticipantItem',
                f'{wo.WO}.GetRightSideParticipantItems': 'WarParticipantItem', wo.HOSTAGE_LIST: 'CharacterListItem'}
    DATACONTEXTS = {'WarParticipantItem.GetCharacter': 'Character', 'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log = log = []
        self.opened = []
        self.tab = 'Paz blanca'
        self.hostage_open = False
        self.offered = None
        test = self
        self.me = fighter('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        self.enemy = fighter('Harald', 2)
        self.edith = fighter('Edith', 6)
        war = Obj(GetName='Guerra por Inglaterra', GetActiveCB=Obj(GetType=Obj(GetName='Invasión', IsWhitePeacePossible=True)),
                  GetStartDate=Obj(GetString='1 de septiembre de 1066'), GetID=7, IsValid=True)

        def losses(battle, attrition, characters):
            return Obj(GetBattleLosses=battle, GetAttritionLosses=attrition, GetCharactersLost=characters,
                       GetParticipantLossesTooltip='Por participante', GetCharacterLossesTooltip='Personajes caídos')

        def participant(character, soldiers, share):
            return Obj(GetCharacter=character, GetComposition=Obj(GetSoldierCountString=soldiers), ShowContribution=True,
                       GetContributionPercentage=share, GetParticipantTooltip=f'Participa {character.GetUINameNoTooltip}')

        listed = Live(GetCharacter=self.edith, IsSelectable=True, GetUnselectableReason='',
                      live={'OnClick': lambda: lambda what: (log.append(('hostage', what)), setattr(test, 'offered', test.edith))})
        self.hostages = Live(
            CanExchangeHostage=True, HasSelectedDemandCharacter=False, GetHeader='Ofrecer un cautivo',
            GetActionInfo='Elige a quién ofrecer', GetCharacterList=Obj(GetList=[listed]), GetRecipient=Obj(IsPlayer=False),
            WouldPotentiallyAcceptHostage=lambda item: True, GetAcceptanceTooltipBreakdown=lambda item: 'Valor +20',
            CanClear=False, CanSend=True,
            live={'IsOpen': lambda: test.hostage_open, 'HasSelectedOfferCharacter': lambda: test.offered is not None,
                  'GetOfferCharacter': lambda: test.offered,
                  'OpenOfferHostage': lambda: (log.append(('offer',)), setattr(test, 'hostage_open', True))[0],
                  'Send': lambda: (log.append(('hostage_send',)), setattr(test, 'hostage_open', False))[0],
                  'Close': lambda: setattr(test, 'hostage_open', False)})
        self.window = Live(
            GetWar=war, GetWarDuration='2 meses', GetMilitaryStrengthInfo=Obj(GetRatioName='Superior', GetRatioDescription='Tienes más tropas'),
            GetWarScore='+12', GetWarScoreTooltip='Desglose total', GetTickingWarScore='+5', GetTickingWarScoreTooltip='Objetivo',
            GetBattlesWarScore='+7', GetBattlesWarScoreTooltip='Batallas ganadas', IsBattlesWarScoreCapped=True,
            GetOccupationWarScore='0', GetOccupationWarScoreTooltip='Nada ocupado', GetImprisonmentWarScore='0',
            GetImprisonmentWarScoreTooltip='Nadie preso', GetLeftSide=losses(1200, 300, 2), GetRightSide=losses(800, 100, 0),
            GetLeftSideHeader='Inglaterra', GetRightSideHeader='Noruega',
            GetPlayerParticipantItem=Obj(ShowContribution=True, GetContribution=40, GetContributionPercentage=60,
                                         GetContributionTooltip='Por batallas'),
            ShowContributionRank=True, GetContributionRank=lambda who: 1, ShowBeneficiary=False, GetBeneficiaryName='',
            GetLeftSideLeaderItem=Obj(GetCharacter=self.me, IsAttacker=False, GetLeaderTooltip='Rey de Inglaterra'),
            GetRightSideLeaderItem=Obj(GetCharacter=self.enemy, IsAttacker=True, GetLeaderTooltip='Rey de Noruega'),
            GetWarStanceName=lambda attacker: 'Atacante' if attacker else 'Defensor',
            GetWarStanceDesc=lambda attacker: 'Declaró la guerra' if attacker else 'Defiende su reino',
            GetLeftSideComposition=Obj(GetSoldierCountString='5000', GetArmyQualityName='Calidad buena',
                                       GetArmyCompositionTooltip='Levas y hombres de armas'),
            GetRightSideComposition=Obj(GetSoldierCountString='7000', GetArmyQualityName='', GetArmyCompositionTooltip='Vikingos'),
            GetLeftSideAlliesHeader='Aliados del defensor', GetRightSideAlliesHeader='Aliados del atacante',
            GetLeftSideParticipantItems=[participant(fighter('Tostig', 3), '800', 10)], GetRightSideParticipantItems=[],
            GetCurrentTabMainOutputDescription='Nadie gana nada', GetCurrentTabEffectsDescription='',
            DoesAllowHostages=True, GetPlayer=Obj(GetGovernment=Obj(IsType=lambda kind: False)),
            GetHostageExchangeWindow=self.hostages, IsPlayerParticipant=True, NeedsAnswer=True, GetAnswer='Aceptará',
            GetAnswerReason='Va perdiendo', GetSendButtonLabel='Proponer paz blanca', CanSend=True,
            GetSendButtonTooltip='Termina la guerra',
            live={'IsPeaceTermsOpen': lambda: True, 'GetCurrentTabEffectsLabel': lambda: test.tab,
                  'IsEffectsTabDefeat': lambda: test.tab == 'Rendición', 'Send': lambda: log.append(('send',))})
        self.h = harness(self, wo, self.CONTEXTS, self.DATACONTEXTS, **{wo.WO: self.window},
                         IsDataModelEmpty=lambda model: not model, **environment((), self.opened))
        self.h.e.values.update(aac_wo_open='yes')

    def test_war_sides_and_peace_terms(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'war_overview')
        # Orden de la ventana: cabecera (nombre, «Guerra iniciada», icono del casus belli) y puntuación bélica.
        self.assertEqual(h.speak(), 'Guerra por Inglaterra.')
        self.assertEqual(h.speak('_down'), 'Guerra iniciada: hace 2 meses.')
        self.assertEqual(h.speak('_down'), 'Casus belli: Invasión.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Invasión')
        self.assertEqual(h.speak('_down'), 'game_concept_war_score: +12.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Desglose total')
        self.assertEqual(h.speak('_down'), 'Marcando: +5.')
        self.assertEqual(h.speak('_down'), 'Batallas: +7, BATTLES_WAR_SCORE_CAPPED.')
        self.assertEqual(h.speak('_down'), 'Ocupación: 0.')
        self.assertEqual(h.speak('_down'), 'Encarcelamiento: 0.')
        self.assertEqual(h.speak('_down'), 'LOSSES_WAR_OVERVIEW de Inglaterra: 1200 en batalla, 300 por desgaste, 2 personajes.')
        self.assertEqual(h.speak('_down'), 'LOSSES_WAR_OVERVIEW de Noruega: 800 en batalla, 100 por desgaste, 0 personajes.')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_MY_CONTRIBUTION: 40 (60 %), puesto 1.')
        # Panel del bando: retrato del líder, postura, soldados (con calidad) y «Aliados (n)».
        self.assertEqual(h.speak('zoom_in'), 'Inglaterra. Líder: Harold.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Rey de Inglaterra')
        self.assertEqual(h.speak('_down'), 'Defensor.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Defiende su reino')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_TOTAL_SOLDIERS: 5000, Calidad buena.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), '5000. Calidad buena. Levas y hombres de armas')
        self.assertEqual(h.speak('_down'), 'Aliados (1).')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'WAR_OVERVIEW_SHOW_ALLIES')
        h.press('confirm')                       # el clic nativo de «Aliados»: despliega la lista del bando
        self.assertIn('characterlist_left', h.e.values)
        self.assertEqual(h.announce(), 'Aliados mostrados.')
        h.press('confirm')
        self.assertNotIn('characterlist_left', h.e.values)
        self.assertEqual(h.announce(), 'Aliados ocultos.')
        self.assertEqual(h.speak('_down'), 'Tostig, 800 soldados, contribución 10 %.')
        h.press('confirm')
        self.assertEqual(self.opened, [3])
        self.assertEqual(h.speak('zoom_in'), 'Noruega. Líder: Harald.')
        self.assertEqual(h.speak('_down'), 'Atacante.')
        # La comparación de fuerzas está junto a los soldados del bando de la derecha, con su icono.
        self.assertEqual(h.speak('_down'), 'Comparación de fuerzas: Superior.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tienes más tropas')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_TOTAL_SOLDIERS: 7000.')
        self.assertEqual(h.speak('_down'), 'Aliados (0).')
        h.press('zoom_in')
        h.settle()
        self.assertEqual(h.publish().speech, 'WAR_OVERVIEW_PEACE_TERMS. Condiciones: Paz blanca.')
        h.press('zoom_out')
        h.settle()
        self.assertEqual(h.publish().speech, 'Noruega. Líder: Harald.')
        h.press('confirm')
        self.assertEqual(self.opened, [3, 2])
        self.assertEqual(h.speak('zoom_in'), 'WAR_OVERVIEW_PEACE_TERMS. Condiciones: Paz blanca.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Ctrl+1: TAB_DEFEAT. Ctrl+2: TAB_WHITE_PEACE. Ctrl+3: TAB_VICTORY')
        # Orden de la ventana: el intercambio de cautivos (ofrecer, resumen, exigir) va sobre el texto de las condiciones.
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_OFFER: nadie. Intro: elegir.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'WAR_OVERVIEW_HOSTAGE_PICK_OFFER')
        self.assertEqual(h.speak('_down'), 'exchange_hostage_interaction. WAR_OVERVIEW_HOSTAGE_INFO.')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_DEMAND: nadie. Intro: elegir.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'WAR_OVERVIEW_HOSTAGE_PICK_DEMAND')
        self.assertEqual(h.speak('_down'), 'Nadie gana nada.')
        self.assertEqual(h.speak('_down'), 'Aceptará.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Va perdiendo')
        self.assertEqual(h.speak('_down'), 'Proponer paz blanca: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('send',)])
        self.assertEqual(h.announce(), 'Enviando: Proponer paz blanca.')

    def test_native_ctrl_1_moves_to_the_peace_tab(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('zoom_out')                    # Re Pág desde la primera: se queda
        for _ in range(3):
            h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_OFFER: nadie. Intro: elegir.')
        h.settle()
        self.tab = 'Rendición'                 # Ctrl+1 nativo
        h.settle()
        self.assertEqual(h.publish().speech, 'WAR_OVERVIEW_PEACE_TERMS. Condiciones: Rendición.')
        # En la rendición no se intercambian cautivos.
        self.assertEqual(h.speak('_down'), 'Nadie gana nada.')
        self.assertEqual(h.speak('_down'), 'Aceptará.')

    def test_choose_a_hostage(self):
        h = self.h
        h.claim()
        h.publish()
        for _ in range(3):
            h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_OFFER: nadie. Intro: elegir.')
        h.press('confirm')
        self.assertEqual(self.log, [('offer',)])
        h.settle()
        self.assertEqual(h.publish().speech, 'Ofrecer un cautivo. Elige a quién ofrecer.')
        self.assertEqual(h.speak('_down'), 'Edith, 28 años, Cortesano, opinión +5, lo aceptaría.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True).split('. ')[-1], 'Valor +20')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Elegido: Edith.')
        self.assertEqual(h.speak('_down'), 'CONFIRM: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('hostage_send',))
        self.assertEqual(h.announce(), 'Cautivo confirmado.')
        # Cerrada la elección, el cursor vuelve a la pestaña de la paz.
        h.settle()
        self.assertEqual(h.publish().speech, 'Condiciones: Paz blanca.')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_OFFER: Edith. Intro: elegir otro.')

    def test_observer_never_reads_the_missing_participant_item(self):
        """0.6: la guerra de otro gobernante (F1, Ctrl+Intro) cerró el juego: sin participar, GetPlayerParticipantItem es nulo."""
        self.window.__dict__.update(IsPlayerParticipant=False, GetPlayerParticipantItem=Obj())   # cualquier lectura falla
        h = self.h
        h.claim()
        spoken = [h.publish().speech]
        for _ in range(12):
            spoken.append(h.speak('_down'))
        self.assertEqual(spoken[0], 'Guerra por Inglaterra.')
        self.assertFalse([text for text in spoken if text and 'WAR_OVERVIEW_MY_CONTRIBUTION' in text], spoken)
        self.assertFalse(h.e.values.get('aac_wo_mine') == 'yes')

    def test_no_cycle_with_the_participant_item_starts_on_creation(self):
        """Un widget oculto ejecuta su ciclo al crearse: ninguno que lea al participante propio puede arrancar solo."""
        import re
        generated = wo.adapt_window((GAME / wo.SOURCE).read_text(encoding='utf-8-sig'), 'test')
        checked = 0
        for match in re.finditer(r'state = \{ name = (aac_wo_\w+?)_wait ([^\n]*)', generated):
            step = generated.index(f'name = {match.group(1)}_step ')
            body = generated[step:].split('\n', 3)[0]
            if 'GetPlayerParticipantItem' in body:
                checked += 1
                self.assertNotIn('trigger_on_create', match.group(2), match.group(1))
        self.assertGreater(checked, 0)
        # La disponibilidad que evalúan todos los ciclos (la primera guerra de cada categoría) tampoco lee al participante.
        first = re.search(r"GetVariableSystem\.Set\('aac_wo_first_war'[^\n]*", generated).group(0)
        self.assertNotIn('GetPlayerParticipantItem', first)

    def test_losses_give_each_native_tooltip_in_window_order(self):
        """0.6: la ventana da a cada cifra de bajas su tooltip (participantes, desgaste y personajes)."""
        h = self.h
        h.claim()
        h.publish()
        for _ in range(7):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'LOSSES_WAR_OVERVIEW de Inglaterra: 1200 en batalla, 300 por desgaste, 2 personajes.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Por participante. ATTRITION_LOSSES_TT. Personajes caídos')

    def test_battle_line_of_the_war_score_tooltip_is_read_as_losses_and_soldiers(self):
        """0.6: la línea de cada batalla (BATTLE_RESULT_POSTFIX, sesión del 22 de octubre) se lee con sus bajas y soldados."""
        sys.path.insert(0, str(ROOT / 'companion'))
        from character_sheet_model import clean_sheet_text
        raw = ('Batalla de \x15L; Leinster\x15!\x15!: \x15positive_value +50.0\x15!\x15!:\n'
               '\x15n -69\x15! \x16soldier_icon! 915  \x16war_icon! 657 \x16soldier_icon! \x15n -238\x15!')
        self.assertEqual(clean_sheet_text(raw), 'Batalla de Leinster: +50.0:\n-69 bajas, 915 soldados contra 657 soldados, -238 bajas')

    def test_without_peace_terms_there_is_no_peace_category(self):
        self.window.__dict__['live']['IsPeaceTermsOpen'] = lambda: False
        h = self.h
        h.claim()
        h.publish()
        h.speak('zoom_in')
        h.speak('zoom_in')
        self.assertEqual(h.speak('zoom_in'), 'Noruega. Líder: Harald.')

    def test_ctrl_1_to_3_open_the_peace_terms_from_the_war(self):
        """Run ba389d0a: las condiciones solo aparecen tras Ctrl+1…3; el salto cambia de categoría."""
        state = {'open': False}
        self.window.__dict__['live']['IsPeaceTermsOpen'] = lambda: state['open']
        h = self.h
        h.claim()
        h.publish()
        for _ in range(12):
            item = h.speak('_down')
        self.assertEqual(item, 'WAR_OVERVIEW_PEACE_TERMS: Ctrl+1: TAB_DEFEAT. Ctrl+2: TAB_WHITE_PEACE. Ctrl+3: TAB_VICTORY.')
        h.settle()
        state['open'] = True                   # Ctrl+2 nativo: paz blanca
        h.settle()
        self.assertEqual(h.publish().speech, 'WAR_OVERVIEW_PEACE_TERMS. Condiciones: Paz blanca.')
        self.assertEqual(h.speak('_down'), 'WAR_OVERVIEW_HOSTAGE_OFFER: nadie. Intro: elegir.')

    def test_generated_window_beats_and_cedes_both_primary_buttons(self):
        source = (GAME / wo.SOURCE).read_text(encoding='utf-8-sig')
        self.assertEqual(wo.SHEET.audit(source, GUI, BINDINGS), [])
        hud, windows = wo.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/window_war_overview.gui'])
        root = next(b for b in tree.children if b.get('name') == wo.ROOT)
        self.assertTrue(any(b.get('name') == 'aac_wo_beat' for b in root.descendants()))
        for click in (wo.SEND, wo.HOSTAGE_SEND):
            control = next(b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                           and any(p.key == 'onclick' and p.value == click for p in b.properties))
            self.assertIn('aac_campaign_focus', next(p.value for p in control.properties if p.key == 'enabled'), click)
        self.assertIn('name = aac_wo_watch', hud)


# --- lista de guerras (Ctrl+Mayús+W) ---
class WarsListTests(unittest.TestCase):
    CONTEXTS = {'InGameBottomBar.GetWarItems': 'WarItem'}

    def setUp(self):
        self.log = log = []
        war = lambda name: Obj(GetName=name)  # noqa: E731

        def item(name, mine=True, victory=False):
            return Live(GetWar=war(name), IsPlayerParticipant=mine, CanEnforceVictory=victory, GetTooltip=f'Puntuación de {name}',
                        live={'OnClick': lambda: log.append(('war', name))})
        self.items = [item('Guerra por Inglaterra', victory=True), item('Guerra por Gales', mine=False)]
        self.h = harness(self, wl, self.CONTEXTS, InGameBottomBar=Obj(GetWarItems=self.items), **environment((), []))

    def open(self):
        """Ctrl+Mayús+W con Campaña: la tecla del final de bottom_bar pide la lista y el latido la abre."""
        h = self.h
        h.e.values.setdefault('aac_campaign_focus', 'campaign')
        menu = parse(wl.window_widgets(SESSION))
        key = next(b for b in menu.descendants() if b.get('name') == 'aac_wl_open_key')
        keys = dict(IsCtrlDown=True, IsShiftDown=True, IsAltDown=False)
        self.assertTrue(h.evaluate(key.get('enabled'), **keys))
        h.execute(key, 'onclick', **keys)
        beat = next(b for b in menu.descendants() if b.get('name') == 'aac_wl_beat')
        self.assertTrue(h.evaluate(beat.get('visible')))
        h.step(beat)
        h.claim()

    def test_open_read_open_a_war_and_close(self):
        h = self.h
        self.open()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'wars')
        self.assertEqual(h.speak(), 'Guerra por Inglaterra, puedes imponer tus exigencias. 1 de 2.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Puntuación de Guerra por Inglaterra')
        self.assertEqual(h.speak('_down'), 'Guerra por Gales, guerra de tu señor.')
        h.press('confirm')
        self.assertEqual(self.log, [('war', 'Guerra por Gales')])
        h.press('close_window')
        self.assertEqual(h.e.values.get('aac_wl_on'), '')

    def test_beat_does_not_open_the_list_unrequested(self):
        """Run 81c11cf2: al cargar la partida la lista tomó el foco un instante (el latido corre al crearse)."""
        h = self.h
        h.e.values['aac_campaign_focus'] = 'campaign'
        beat = next(b for b in parse(wl.window_widgets(SESSION)).descendants() if b.get('name') == 'aac_wl_beat')
        h.step(beat)
        self.assertNotEqual(h.e.values.get('aac_wl_open'), 'yes')
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'campaign')

    def test_without_wars(self):
        self.items.clear()
        self.open()
        self.assertEqual(self.h.speak(), 'No estás en ninguna guerra.')

    def test_hud_gets_the_list_in_bottom_bar_and_cedes_the_sponsor_button(self):
        hud, windows = wl.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertEqual(windows, {})
        tree = parse(hud)
        bar = next(b for b in tree.children if b.get('name') == 'bottom_bar')
        self.assertTrue(any(b.get('name') == 'aac_wars_sheet' for b in bar.descendants()))
        meta = next(b for b in tree.children if b.get('name') == 'meta_info')
        self.assertTrue(any(b.get('name') == 'aac_wars_sheet_release' for b in meta.descendants()))
        sponsor = next(b for b in bar.descendants() if (b.get('name') or '').strip('"') == 'sponsor_inspiration')
        self.assertIn('aac_campaign_focus', next(p.value for p in sponsor.properties if p.key == 'enabled'))


class RegistryTests(unittest.TestCase):
    def test_manifest_entries_are_decoded_without_companion_code(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                contract = module.contract()
                entry = campaign_sheets.manifest_entry(module.SPEC, contract)
                decoder = Decoder(SESSION, {}, sheets={module.SHEET.window: entry})
                category = next(iter(contract['categories']))
                wire = (f'Running console command: help help {module.SPEC.protocol}|{SESSION}|g|r|category|0|{category}|scalar|-1|0'
                        '|AAC_CATEGORY|Categoría|AAC_TAB||AAC_TEXT|Dato|AAC_END|').encode()
                item = decoder.feed(wire)[0]
                self.assertEqual(decoder.errors, [])
                self.assertEqual((item.surface, item.speech), (module.SHEET.window, 'Categoría. Dato.'))
                for name in module.VARIABLES:
                    self.assertIn(name, campaign_sheets.variables())

    def test_meta_info_stays_visible_outside_the_default_gui_mode(self):
        """Run 6c496b86: con Ver guerra o declarar guerra abiertas no salía nada hasta Escape.

        meta_info (emisor único, sonda y toma del foco de todas las hojas) solo se veía en el
        modo normal de la interfaz, y las dos ventanas lo cambian. Ahora sigue visible con ellas;
        sus piezas nativas, no.
        """
        import main_tab_sheet
        from test_gui_diagnostics import GuiEvaluator
        hud = main_tab_sheet.keep_meta_info((GUI / 'hud.gui').read_text(encoding='utf-8-sig'))
        root = next(b for b in parse(hud).children if b.get('name') == 'meta_info')
        natives = [b for b in root.children if b.kind not in ('size', 'state')]
        e = GuiEvaluator()
        env = e.environment.derive({'IsGameViewOpen': lambda view: False, 'IsObserver': True, 'LiveMode': False})

        def shown(expression, **values):
            e.values.clear()
            e.values.update(values)
            return eval(expression[1:-1], {'__builtins__': {}}, {**env, 'IsDefaultGUIMode': values.pop('mode', False)})
        self.assertTrue(shown(root.get('visible'), mode=True))
        self.assertFalse(shown(root.get('visible')))
        for flag in ('aac_wo_open', 'aac_dw_open', 'aac_cw_open', 'aac_tv_open', 'aac_vc_open', 'aac_te_open'):
            self.assertTrue(shown(root.get('visible'), **{flag: 'yes'}), flag)
            for block in natives:
                self.assertFalse(shown(block.get('visible'), **{flag: 'yes'}), block.get('name'))
        self.assertTrue(all(shown(b.get('visible'), mode=True) for b in natives))
        # 0.4.2: llamar a la guerra e intervenir lo declaran desde el principio (decisión del jugador).
        # 0.4.3: el estilo de vida y el enfoque de educación también. 0.6.18: divergir de la cultura y crear rito; 0.6.23: la
        # corte real; 0.7.2: las creencias personales; 0.7.4: Pestes; 0.7.16: el planificador de actividades.
        self.assertEqual([s.focus for s in campaign_sheets.SHEETS if s.gui_mode],
                         ['transfer_vassal', 'vassal_contract', 'title_election', 'diverge_culture', 'rite_creation',
                          'personal_beliefs', 'domicile', 'lifestyle', 'education_focus', 'declare_war', 'war_choice',
                          'war_overview', 'battle_summary', 'activity_planner', 'royal_court', 'epidemics'])

    def test_windows_are_already_event_outputs(self):
        """Las dos ventanas ya las adapta la capa de eventos: no cambia el inventario del instalador."""
        import json
        events = set(json.loads((ROOT / 'tools/event_contract.json').read_text(encoding='utf-8'))['outputs'])
        self.assertIn('gui/interaction_declare_war.gui', events)
        self.assertIn('gui/window_war_overview.gui', events)


if __name__ == '__main__':
    unittest.main()
