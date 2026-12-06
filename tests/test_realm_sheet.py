"""Mi señorío F2 (0.3.0, 0.6.11): foco desde el HUD, Resumen, Dominio anidado con desgloses, Ingresos, pestañas y AACR1."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import realm_sheet as rs
from sheet_engine import Category, Scalar, Sheet, Tab
from character_sheet_model import CharacterSheetMessage
from event_accessibility import OUTBOXES, campaign_emitter, frontend
from gui_source import parse
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator
from window_navigation import PARENTS
from test_courtier_item import courtier, skill

SESSION = 'realm-test'
CATEGORIES = rs.contract()['categories']
CONTEXTS = {'MyRealmWindow.GetTradeMarketDomainItems': 'TradeMarketGroup', 'TradeMarketGroup.GetCounties': 'CountyGroup',
            'CountyGroup.GetHoldings': 'HoldingItem', 'CountyGroup.GetEmptyHoldings': 'HoldingItem',
            'MyRealmWindow.GetRealmLaws': 'GuiLawGroup', 'GuiLawGroup.GetLaws': 'GuiLaw',
            'MyRealmWindow.GetTitlesCanVote': 'TitleItem', 'MyRealmWindow.GetLineOfSuccession': 'LineOfSuccessionItem',
            'MyRealmWindow.GetMyPartitionShare': 'TitleItem', 'MyRealmWindow.GetSuccessionExceptions': 'TitleItem',
            'MyRealmWindow.GetTitleSuccession': 'TitleSuccessionItem', 'TitleSuccessionItem.GetPartitionTitles': 'TitleItem',
            'TitleSuccessionItem.GetExceptionTitles': 'TitleItem', 'TitleSuccessionItem.GetRequiredGovernmentTitles': 'TitleItem',
            'MyRealmWindow.GetKurultaiSuccession.GetElectors': 'Character', 'GetAllVassalStances': 'VassalStance',
            'MyRealmWindow.GetPowerfulVassals.GetList': 'CharacterListItem', 'MyRealmWindow.GetTributaries.GetList': 'CharacterListItem',
            'MyRealmWindow.GetRegularVassals.GetList': 'CharacterListItem', "GetNullCharacterDataModel('(int32)2')": 'Character'}
# datacontext de los datos fijos (contrato con el señor y con el soberano) y de las leyes.
DATACONTEXTS = {'MyRealmWindow.GetCharacter.GetLiege': 'Character', 'MyRealmWindow.GetCharacter.GetSuzerain': 'Character',
                'GuiLawGroup.GetLawGroup': 'LawGroup', 'GuiLaw.GetLaw': 'Law', 'TitleItem.GetTitle': 'Title',
                'MyRealmWindow.GetKurultaiSuccession': 'KurultaiSuccession', 'MyRealmWindow.GetCharacter.GetPlayerHeir': 'Character',
                'TitleSuccessionItem.GetHeir': 'Character', 'LineOfSuccessionItem.GetCharacter': 'Character',
                'CharacterListItem.GetCharacter': 'Character', 'MyRealmWindow.GetVassalInfo( Character.Self )': 'MyRealmWindowVassalItem',
                'MyRealmWindowVassalItem.GetContract': 'SubjectContract'}


def number(value):
    if isinstance(value, str):
        match = re.fullmatch(r'\((?:int32|CFixedPoint)\)(-?\d+)', value)
        return int(match.group(1)) if match else value
    return value


class Obj:
    """Objeto del motor con atributos explícitos; un nombre ausente es un error de la prueba."""
    def __init__(self, **values):
        self.__dict__.update(values)
        self.__dict__.setdefault('Self', self)

    def __getattr__(self, name):
        raise AttributeError(f'Atributo no simulado: {name}')


def value(name, amount, *children):
    """Elemento de un desglose (ValueBreakdown) con sus hijos."""
    return Obj(GetName=name, ShouldShowValue=True, GetValue=amount, GetSubValues=list(children))


class County(Obj):
    # 0.9.0 (CK3 1.21): prosperidad en vez de desarrollo, y opinión popular.
    def __init__(self, name, prosperity, holdings, vacant=(), growth=(), control=(), opinion=()):
        super().__init__(GetCounty=Obj(GetNameNoTooltip=name, GetCOADefaultTooltip=f'Escudo de {name}', GetID=name),
                         GetCapitalProvince=Obj(GetCounty=Obj(
                             GetProsperityLevel=prosperity, GetControlLevelOutOfMax='100/100',
                             GetProsperityProgressOutOfMax='40/100', GetCurrentOpinion=12, GetOpinionLevel=3,
                             GetBaseOpinionLevel=2, GetBaseOpinion=10, GetMonthlyOpinionChange=0.5,
                             GetCount=Obj(GetGovernment=Obj(IsAffectedByProsperity=True, GetName='feudal')))),
                         AccessBreakdowns=Obj(AccessProsperityChange=lambda county: Obj(GetSubValues=list(growth)),
                                              AccessControl=lambda county: Obj(GetSubValues=list(control)),
                                              AccessOpinion=lambda county: Obj(GetSubValues=list(opinion))),
                         GetCountyControlColored='Control: absoluto', GetHoldings=list(holdings), GetEmptyHoldings=list(vacant),
                         IsExpanded=False)

    @property
    def ToggleExpanded(self):
        # En la GUI «[CountyGroup.ToggleExpanded]» es una llamada.
        self.IsExpanded = not self.IsExpanded


class Holding(Obj):
    def __init__(self, clicks, **values):
        super().__init__(**values)
        self.__dict__['clicks'] = clicks

    @property
    def OnClick(self):
        # «[HoldingItem.OnClick]» abre la vista nativa de la posesión.
        self.clicks.append(self.GetBarony.GetNameNoTierNoTooltip)


def holding(clicks, name, kind='Castillo', income=2.7, levies=399, capital=False, building=False):
    extra = dict(GetConstructionBuilding=Obj(GetNameNoTooltip='Murallas', GetEffectDescription=lambda player: '+2 defensa',
                                             GetDescription='Muros de piedra')) if building else {}
    return Holding(clicks, GetBarony=Obj(GetNameNoTierNoTooltip=name), IsRealmCapital=capital,
               GetStatusText='Construyendo: 40 %', **extra,
               GetHolding=Obj(GetType=Obj(GetName=kind), GetIncome=income, GetTooltip=f'Posesión de {name}',
                              GetTaxTooltip=f'Impuestos de {name}', GetLeviesTooltip=f'Levas de {name}',
                              GetBarterGoodsIncomeTooltip='', GetConstructionTimeLeft='Quedan 90 días',
                              GetProvince=Obj(GetTerrain=Obj(GetNameNoTooltip='Colinas'), GetProvinceSizeLevel=2),
                              GetHolder=Obj(HasBarterGoods=False),
                              GetBarterGoodsIncome=0, GetMaxLevySize=levies, IsHoldingConstructionInProgress=building,
                              CanConstructAnyDistrict=lambda player: building is False and kind == 'Castillo'))


class Market(Obj):
    """0.9.0 (CK3 1.21): el dominio se agrupa por mercados (TradeMarketGroup), desplegados al abrir."""
    def __init__(self, name, counties, location, expanded=True):
        super().__init__(GetTradeMarket=Obj(GetNameNoTooltip=name, GetLocationTitle=Obj(GetNameNoTooltip=location)),
                         GetCounties=counties, IsExpanded=expanded)

    @property
    def ToggleExpanded(self):
        self.IsExpanded = not self.IsExpanded


def law(name, index, *, enacted=False, can=False, cost='', why='', effects='', enact_effects=''):
    """Un nivel de un grupo de leyes (GuiLaw y su Law). La propiedad Enact la sustituye el grupo."""
    return Obj(GetLaw=Obj(GetName=name, GetNameNoTooltip=name, GetPassLawPhrase=f'Promulgar {name}', HasSubName=False,
                          GetSubName='', GetEffectDescription=effects, GetIndexInLawGroup=index),
               IsEnacted=enacted, CanEnact=can, HasCost=bool(cost), GetShortCostString=cost, GetCostDescription=f'{cost} de oro',
               GetCanEnactDescription=why, GetEnactEffectDescription=enact_effects)


def law_group(name, flags, levels, current, *, available=True, can_change=True, why=''):
    levels = list(levels)
    group = Obj(GetLawGroup=Obj(HasFlag=lambda flag: flag in flags, GetNameSingular=name, CanRulerChange=lambda ruler: can_change),
                IsAvailable=available, GetLaws=levels, GetCanChangeTooltip=why)
    if current is not None:
        group.GetCurrentLevel = levels[current]
    return group


class RealmSheetTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.clicks = []
        self.opened = []
        self.view_open = True
        c = self.clicks
        self.duchies = [
            Market('Trøndelag', [
                County('Condado de Þrándheimr', 7, [holding(c, 'Niðaróss', capital=True), holding(c, 'Steinkjer', 'Ciudad', 1.5, 120)],
                       [holding(c, 'Orkdal', building=True)],
                       growth=[value('Crecimiento base', '+0,10', value('Cultura', '+0,05')), value('Edificios', '+0,02')]),
                County('Condado de Naumdœla', 3, [holding(c, 'Namsos', 'Templo', 0.8, 60)])], 'Condado de Þrándheimr'),
            Market('Bjǫrgvin', [
                County('Condado de Bjǫrgvin', 5, [holding(c, 'Bjǫrgvin', 'Ciudad', 3.1, 210)])], 'Condado de Bjǫrgvin'),
        ]
        self.titles = []
        self.views = []
        nobody = Obj(IsValid=False, GetShortUIName='', GetID=0, GetRelationToStringExtended=lambda other: '')
        self.player = Obj(GetID=7, IsValid=True,
                          GetPrimaryTitle=Obj(GetNameNoTooltip='Reino de Noruega', GetRankConcept='Reino', GetID='k_norway',
                                              GetCOADefaultTooltip='Reino de Noruega. Titular: tú'),
                          GetActiveLawInGroupWithFlag=lambda flag: Obj(
                              IsValid=flag == 'realm_law', GetNameNoTooltip='Autoridad de la corona baja', HasSubName=False,
                              GetSubName='', GetEffectDescription='Los vasallos pueden guerrear entre sí'),
                          GetGovernment=Obj(GetName='Feudal', GetDescription='Gobierno de vasallaje'), RealmSize=12,
                          NumberOfDirectlyHeldCounties=4, GetDomainSize=5, GetDomainLimit=6,
                          GetDomainLimitTooltip='Dominio: 5/6 posesiones',
                          HasOverlord=False, HasSuzerain=False, HasLiege=False, GetOverlord=nobody, GetLiege=nobody,
                          GetSuzerain=nobody,
                          GetGoldTooltipWithBalance='Oro: 378. Balance mensual: +24,1',
                          GetDiarchy=Obj(IsValid=False, GetPowerLevel=0), Custom=lambda key: 'una', GetDiarchyTypeName='regencia',
                          HasDomicile=False, GetDomicile=Obj(GetYourDomicileText='', GetLocation=Obj(GetBaronyNameExplicitly='')),
                          HasBarterGoods=False)
        breakdown = lambda amount, *items: Obj(GetFixedPointValue=amount, GetSubValues=list(items))
        sub = {'GetVassalsIncome': [value('Jarl Sveinn', '10,5'), value('Jarl Eirik', '4,0')],
               'GetDomainIncome': [value('Niðaróss', '2,7')]}
        self.window = Obj(GetCharacter=self.player, GetTradeMarketDomainItems=self.duchies, IsOverDomainLimit=False,
                          **{name: breakdown(amount, *sub.get(name, ())) for name, amount in (
                              ('GetVassalsIncome', 14.5), ('GetTributariesIncome', 0), ('GetDomainIncome', 9.64),
                              ('GetVassalsLevy', 1681), ('GetTributariesLevy', 0), ('GetDomainLevy', 1044.4),
                              ('GetVassalsHerd', 0), ('GetTributariesHerd', 0), ('GetDomainHerd', 0),
                              ('GetVassalsBarterGoods', 0), ('GetTributariesBarterGoods', 0), ('GetDomainBarterGoods', 0),
                              ('GetIncomeTax', 1.25), ('GetLevyTax', 300), ('GetHerdTax', 0), ('GetBarterGoodsTax', 0))})
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False, IsMapInteractionConfirmationWindowOpen=False,
            IsRightWindowOpen=False, IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
            IsFullScreenWindowOpen=False, IsLeftWindowOpen=False,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, IsGameViewOpen=lambda view: view == 'my_realm' and self.view_open,
            IntToString=lambda v: str(number(v)), UIntToString=str, FixedPointToInt=lambda v: int(round(number(v), 6)),
            Multiply_CFixedPoint=lambda a, b: number(a) * number(b), Abs_int32=lambda v: abs(number(v)),
            Add_CFixedPoint=lambda a, b: number(a) + number(b), NotZero_CFixedPoint=lambda v: number(v) != 0,
            Divide_int32=lambda a, b: number(a) // number(b), Modulo_int32=lambda a, b: number(a) % number(b),
            LessThan_int32=lambda a, b: number(a) < number(b),
            GreaterThan_int32=lambda a, b: number(a) > number(b), EqualTo_int32=lambda a, b: number(a) == number(b),
            Add_int32=lambda a, b: number(a) + number(b), Subtract_int32=lambda a, b: number(a) - number(b),
            GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b),
            GetDataModelSize=len, Localize=lambda key: {'MY_REALM_WINDOW_HEADER': 'Dominio',
                                                       'MY_REALM_WINDOW_BODY_TITLE_SUBJECTS': 'Súbditos',
                                                       'MY_REALM_WINDOW_BODY_TITLE_LAWS': 'Leyes',
                                                       'MY_REALM_WINDOW_BODY_TITLE_SUCCESSION': 'Sucesión',
                                                       'REALM_CAPITAL_TOOLTIP': 'Capital del señorío',
                                                       'MY_REALM_WINDOW_LAWS_REALM_LAWS': 'Leyes del señorío',
                                                       'MY_REALM_WINDOW_LAWS_PROVINCIAL_LAWS': 'Leyes provinciales',
                                                       'MY_REALM_WINDOW_LAWS_TREASURY_BUDGET_LAWS': 'Leyes de presupuesto del tesoro',
                                                       'MY_REALM_WINDOW_LAWS_SPECIFIC_SUCCESSION_LAWS':
                                                           'Leyes de sucesión específica'}.get(key, key),
            IsLandlessAdventurer=lambda c: False, IsNomad=lambda c: False,
            GetPlayer=Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0))),
            DefaultOnCharacterClick=self.opened.append, DefaultOnCoatOfArmsClick=self.titles.append,
            ToggleGameViewData=lambda view, target: self.views.append(view), MyRealmWindow=self.window)
        self.e.environment['GetPopularOpinionLevelNameNoTooltip'] = lambda level: {2: 'Neutral', 3: 'Favorable'}[number(level)]
        self.e.environment['ObjectsEqual'] = lambda a, b: a is b
        self.enacted = []
        self.add_laws()
        self.add_succession()
        self.add_subjects()
        self.sheet = parse(rs.window_widgets(SESSION))
        self.hud = parse(rs.hud_widgets(SESSION))

    def add_laws(self):
        """Leyes de la ventana: autoridad con cuatro niveles, sucesión, provincial, un grupo oculto y un título con voto."""
        enacted = self.enacted

        class Level(Obj):
            @property
            def Enact(self):
                enacted.append(self.GetLaw.GetName)

        def level(*args, **kwargs):
            made = law(*args, **kwargs)
            return Level(**made.__dict__)

        crown = [level('Autoridad baja', 0, enacted=True), level('Autoridad limitada', 1, can=True, cost='150', effects='Menos guerras',
                                                                enact_effects='Los vasallos se quejan'),
                 level('Autoridad alta', 2, why='Necesitas más prestigio')]
        self.groups = [
            law_group('Autoridad de la corona', {'realm_law'}, crown, 0),
            law_group('Orden de sucesión', {'succession_order_laws'}, [level('Primogenitura', 0, enacted=True)], 0, can_change=False,
                      why='Solo el gobernante puede cambiarla'),
            law_group('Género de sucesión', {'succession_gender_laws'}, [level('Igualdad', 0, enacted=True)], 0),
            law_group('Política eclesiástica', {'church_policy'}, [], None, available=False),
            law_group('Reforma agraria', {'admin_law'}, [level('Tradicional', 0, enacted=True)], 0),
            law_group('Presupuesto', {'treasury_budget_law'}, [level('Equilibrado', 0, enacted=True)], 0)]
        self.primary = self.player.GetPrimaryTitle
        self.other_title = Obj(GetNameNoTooltip='Ducado de Vestlandet', GetTitleLawsTooltip='Elección por nobleza', Self=None)
        self.other_title.Self = self.other_title
        self.elections = []
        government = Obj(GetName='Feudal', GetDescription='Gobierno de vasallaje', IsType=lambda kind: False,
                         HasRule=lambda rule: False, HasGovernmentFlag=lambda flag: False)
        self.e.environment['GetPlayer'].__dict__.update(
            GetGovernment=government, HasTreasury=False, IsIndependentRuler=True, HasOverlord=False, GetPrimaryTitle=self.primary,
            GetTopLiege=Obj(Custom=lambda key: 'el', GetTitleAsName='rey', GetPrimaryTitle=Obj(GetDefinitiveName='Noruega')))
        self.government = government
        self.window.__dict__.update(
            GetRealmLaws=self.groups, GetPowerfulVassalLawVoteCount=5, GetPowerfulVassalLawApproves=3,
            GetPowerfulVassalLawOpposes=2, CanVote=True, HasBudgetLaws=False,
            GetTitlesCanVote=[Obj(GetTitle=self.primary), Obj(GetTitle=self.other_title)],
            GetKurultaiSuccession=Obj(IsValid=False, GetVoteCount=0, GetObedientCount=0, GetDisobedientCount=0))
        self.e.environment.update(
            ProvincialLawCharacter=lambda character: True, And3=lambda a, b, c: a and b and c,
            OpenGameViewData=lambda view, target: self.views.append(view) or self.elections.append(target),
            Add_int32=lambda a, b: number(a) + number(b))


    def add_succession(self):
        """Pestaña Sucesión: heredero con su retrato, reparto, títulos perdidos con excepciones, línea y un kurultái."""
        self.heir = courtier('Brian', 20, GetAge=20, GetRelationToString=lambda other: 'Tu hijo', GetShortUINameNoTooltip='Brian')
        self.cousin = courtier('Donnchad', 21, GetAge=33, GetRelationToString=lambda other: 'Tu sobrino')
        self.stranger = courtier('Ailean', 22, GetAge=40, GetRelationToString=lambda other: '', IsLocalPlayer=False)
        for who in (self.heir, self.cousin, self.stranger):
            who.GetHouse.GetDynasty = Obj(Self=None)
        dynasty = Obj(Self=None)
        dynasty.Self = dynasty
        self.heir.GetHouse.GetDynasty = self.cousin.GetHouse.GetDynasty = dynasty
        other = Obj(Self=None)
        other.Self = other
        self.stranger.GetHouse.GetDynasty = other
        self.e.environment.update(StringIsEmpty=lambda text: text == '')
        player = self.e.environment['GetPlayer']
        player.__dict__.update(GetActiveLawInGroupWithFlag=lambda flag: Obj(GetName='Reparto confederado'),
                               GetHouse=Obj(GetDynasty=dynasty), GetPlayerHeir=self.heir)
        player.GetGovernment.HasRule = lambda rule: False
        self.window.GetKurultaiSuccession.__dict__.update(IsStable=True, GetElectors=[], GetStatusTooltip='')

        def title(name, laws=False, heir=None, **values):
            made = Obj(GetNameNoTooltip=name, HasLaws=laws, GetCOADefaultTooltip=f'Escudo de {name}', GetID=name,
                       GetTitleLawsTooltip='Elección por nobleza', GetHeir=heir or Obj(IsValid=False), **values)
            made.Self = made
            return Obj(GetTitle=made)

        self.shares = [title('Reino de Munster', True), title('Condado de Desmond')]
        self.lost = [Obj(GetHeir=self.stranger, GetTitlesLostToText=lambda who: 'Títulos perdidos para Ailean',
                         GetPartitionTitles=[title('Ducado de Tiperary')], GetExceptionTitles=[title('Condado de Kerry')],
                         GetRequiredGovernmentTitles=[]),
                     Obj(GetHeir=self.cousin, GetTitlesLostToText=lambda who: 'Títulos perdidos para Donnchad',
                         GetPartitionTitles=[title('Condado de Cork'), title('Condado de Waterford')], GetExceptionTitles=[],
                         GetRequiredGovernmentTitles=[title('Condado de Clare')]),
                     Obj(GetHeir=Obj(IsValid=False), GetTitlesLostToText=None, GetPartitionTitles=[title('Condado huérfano')],
                         GetExceptionTitles=[], GetRequiredGovernmentTitles=[])]
        self.exceptions = [title('Ducado de Kerry', True, heir=self.cousin), title('Condado de Clare', True)]
        self.line = [Obj(GetCharacter=self.heir, GetOrder=1), Obj(GetCharacter=self.cousin, GetOrder=2)]
        stances = {20: 'Conservadores', 21: ''}
        self.primary.GetHeir = self.heir
        self.player.__dict__.update(GetPlayerHeir=self.heir, GetPrimaryTitle=self.primary,
                                    GetVassalStancesThatPrefer=lambda who: stances.get(who.GetID, ''))
        self.window.__dict__.update(HasHeir=True, CanDesignateHeir=False, GetDesignateTooltip='Necesitas 100 de oro',
                                    GetNumTitlesLost=3, HasPartition=True, GetMyPartitionShare=self.shares,
                                    GetTitleSuccession=self.lost, GetSuccessionExceptions=self.exceptions, HasSingleHeir=True,
                                    GetLineOfSuccession=self.line)

    def open_succession(self):
        self.claim()
        self.publish()
        self.e.values['bookmark'] = 'succession'
        self.settle()
        return self.publish().speech

    def add_subjects(self):
        """Pestaña Súbditos: un poderoso feudal con lealtad de título, un tributario y un vasallo de un clan; tres posturas."""
        self.interactions = []
        calls = self.interactions
        valid = {'give_vassal_directive_interaction', 'liege_modify_vassal_contract_interaction'}

        def vassal(name, ident, group, *, tributary=False, loyal=None, **values):
            base = dict(
                GetAge=40, HasOverlord=True, UsesObedience=True, IsObedientTo=lambda other: ident != 31, GetOverlord=Obj(),
                GetVassalStance=Obj(GetNameNoTooltip='Leal', GetDescription='Les importa la tradición'), IsVassalOf=lambda who: not tributary, HasSuzerain=tributary,
                GetLiege=Obj(IsLocalPlayer=not tributary), GetPrimaryTitle=Obj(GetNameNoTooltip=f'Condado de {name}', GetTierFrame=3),
                RealmSize=5, NumberOfDirectlyHeldCounties=2, IsAssignedAsTaxpayer=False, GetShortUINameNoTooltip=name,
                IsPlayerInteractionShown=lambda key: key in valid or (tributary and key == 'release_tributary_interaction'),
                IsPlayerInteractionValid=lambda key: key in valid or (tributary and key == 'release_tributary_interaction'),
                GetPlayerInteractionTooltip=lambda key: f'Tooltip de {key}',
                OpenPlayerInteraction=lambda key: calls.append((ident, key)),
                Custom=lambda key: {'vassal_directive_text_and_icon': 'Sin directiva', 'vassal_directive_text': 'No tiene directiva',
                                    'SubjectStanding': 'Posición', 'SubjectStandingLoss': 'Pierde posición si no paga'}[key])
            who = courtier(name, ident, **{**base, **values})
            contract = Obj(
                GetContractGroup=Obj(GetName=group, IsType=lambda kind: kind == {'Contrato feudal': 'feudal_vassal',
                                                                                'Contrato de clan': 'clan_vassal'}.get(group)),
                GetTaxRatioForLiege=0.5, GetLevyRatioForLiege=0.5 if not tributary else 0, GetPietyRatioForLiege=0, GetHerdRatioForLiege=0,
                GetBarterGoodsRatioForLiege=0, IsRightfulLiege=ident != 32, GetSubjectStanding=3, GetCeasePayingTributeChanceLabel='Baja',
                GetCeasePayingTributeChanceDesc='Poco probable', GetTitleAllegiance=Obj(IsValid=loyal is not None, **(
                    {'GetNameNoTooltip': loyal} if loyal else {})),
                GetShortObligationLevelNameWithHighlightFor=lambda key: {'feudal_government_taxes': 'Moderados',
                                                                          'feudal_government_levies': 'Altas'}[key])
            info = Obj(GetContract=contract, GetCachedTax=2.7, GetCachedLeviesFormatted='120', GetCachedPiety=0, GetCachedHerd=0,
                       GetCachedBarterGoods=0)
            return Obj(GetCharacter=who, info=info), who

        def entry(who):
            names = zip(('Diplomacy', 'Martial', 'Stewardship', 'Intrigue', 'Learning'), ('Diplomacia', 'Marcial', 'Administración', 'Intriga', 'Saber'))
            return Obj(GetCharacter=who, **{f'Get{key}Skill': skill(name, 10 + n) for n, (key, name) in enumerate(names)})

        (powerful, self.baron), (tribute, self.tributary), (regular, self.clan) = (
            vassal('Cormac', 30, 'Contrato feudal', loyal='Reino de Munster', IsMyPowerfulVassal=True),
            vassal('Mathgamain', 31, 'Contrato de tributo', tributary=True),
            vassal('Domnall', 32, 'Contrato de clan'))
        self.vassal_info = {item.GetCharacter.GetID: item.info for item in (powerful, tribute, regular)}
        stances = [Obj(GetNameNoTooltip=name, GetModifierValueFor=lambda who, n=n: n, GetModifierDescriptionFor=lambda who, n=name: f'Fuente de {n}')
                   for name, n in (('Leal', 10), ('Oportunista', -5), ('Rebelde', 0))]
        counts = {'Leal': 2, 'Oportunista': 1, 'Rebelde': 0}
        self.e.environment.update(
            GetAllVassalStances=stances, GetNullCharacterDataModel=lambda count: [Obj(), Obj()],
            NotEqualTo_int32=lambda a, b: number(a) != number(b), GreaterThanOrEqualTo_CFixedPoint=lambda a, b: number(a) >= number(b))
        self.e.environment['GetPlayer'].__dict__.update(GetDread=25, GetDreadBreakdown='Temor base +20')
        self.player.__dict__.update(GetNumVassalsTowardsLimit=3, GetVassalLimit=2, GetVassalLimitTooltip='Límite por tu rango')
        self.window.__dict__.update(
            GetVassalCount=3, GetVassalOpinion=12, GetVassalOpinionBreakdown='Cormac +10',
            GetNumVassalsWithStance=lambda stance: counts[stance.GetNameNoTooltip], HasActiveGovernmentTypeFilter=False,
            HasActiveVassalStanceFilter=False,
            GetActiveGovernmentTypeFilter=Obj(GetVassalsLabel='Gobiernos feudales (2)'),
            GetActiveVassalStanceFilter=Obj(GetNameNoTooltip='Leal'), GetVassalInfo=lambda who: self.vassal_info[who.GetID],
            GetPowerfulVassals=Obj(IsBuildingList=False, GetList=[entry(self.baron)]),
            GetTributaries=Obj(IsBuildingList=False, GetList=[entry(self.tributary)]),
            GetRegularVassals=Obj(IsBuildingList=False, GetList=[entry(self.clan)]))

    def open_subjects(self):
        self.claim()
        self.publish()
        self.e.values['bookmark'] = 'subjects'
        self.settle()
        return self.publish().speech

    # --- simulador de modelos anidados ---
    def evaluate(self, expression, **context):
        environment = self.e.environment.derive(context)
        return eval(expression[1:-1] if expression.startswith('[') else expression, {'__builtins__': {}}, environment)

    def execute(self, block, event='on_finish', **context):
        saved = dict(self.e.environment)
        self.e.environment.update(context)
        try:
            self.e.run(block, event)
        finally:
            self.e.environment.clear()
            self.e.environment.update(saved)

    def walk(self, block, context):
        visible = block.get('visible')
        if visible is not None and not self.evaluate(visible, **context):
            return
        for prop in block.properties:
            if prop.key == 'datacontext' and prop.value[1:-1] in DATACONTEXTS:
                context = {**context, DATACONTEXTS[prop.value[1:-1]]: self.evaluate(prop.value, **context)}
        yield block, context
        model = block.get('datamodel')
        for child in block.children:
            if child.kind == 'item':
                for index, value in enumerate(self.evaluate(model, **context)):
                    kind = 'ValueBreakdown' if model.endswith('GetSubValues]') else CONTEXTS[model[1:-1]]
                    inner = {**context, kind: value, 'PdxGuiWidget': Obj(GetIndexInDataModel=index)}
                    for grandchild in child.children:
                        yield from self.walk(grandchild, inner)
            elif child.kind in ('widget', 'button'):
                yield from self.walk(child, context)

    def live(self, tree=None):
        return [pair for top in (tree or self.sheet).children if top.kind in ('widget', 'button')
                for pair in self.walk(top, {})]

    def step(self, block, context):
        state = next(b for b in block.children if (b.get('name') or '').endswith('_step'))
        self.execute(state, **context)

    def named(self, name):
        return [(b, c) for b, c in self.live() if b.get('name') == name]

    def settle(self):
        """Un pulso del observador, del ciclo de 0,2 s y de los resolutores de marcas."""
        for name in ('aac_realm_sheet', 'aac_mr_work'):
            for block, context in self.named(name):
                self.step(block, context)
        # Cada grupo de leyes oculto cuesta un pulso del resolutor «/f».
        for _ in range(16):
            markers = [(b, c) for b, c in self.live()
                       if re.search(r'_(last|next|forward|back|first|firstk|lastk)$', b.get('name') or '') and b.kind == 'widget']
            if not markers:
                return
            self.assertEqual(len(markers), 1, [b.get('name') for b, _ in markers])
            self.step(*markers[0])
        self.fail('Marca sin resolver.')

    def claim(self):
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.step(self.hud.children[0], {})
        self.settle()

    def press(self, shortcut, **modifiers):
        keys = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        buttons = [(b, c) for b, c in self.live() if b.kind == 'button'
                   and any(p.key == 'shortcut' and p.value == shortcut for p in b.properties)
                   and self.evaluate(b.get('enabled'), **c, **keys)]
        self.assertEqual(len(buttons), 1, [b.get('name') for b, _ in buttons])
        block, context = buttons[0]
        self.execute(block, 'onclick', **context, **keys)
        self.settle()

    def publish(self):
        live = [(b, c) for b, c in self.live() if b.kind == 'widget' and
                ((b.get('name') or '').endswith('_publish') or (b.get('name') or '').startswith('aac_mr_empty_'))]
        self.assertLessEqual(len(live), 1, [b.get('name') for b, _ in live])
        if not live:
            return None
        before = self.e.values.get(rs.OUTBOX)
        self.step(*live[0])
        wire = self.e.values.get(rs.OUTBOX)
        if wire == before:
            return None
        decoder = Decoder(SESSION, {}, realm_sheet=CATEGORIES)
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(decoder.errors, [])
        return items[0]

    def speak(self, shortcut=None, **modifiers):
        if shortcut:
            self.press(shortcut, **modifiers)
        item = self.publish()
        return item.speech if item else None

    # --- pruebas ---
    def test_claim_announces_only_the_title(self):
        self.claim()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>realm_sheet')
        item = self.publish()
        self.assertIsInstance(item, CharacterSheetMessage)
        self.assertEqual(item.surface, 'realm_sheet')
        self.assertEqual(item.path, ('campaign', 'realm_sheet'))
        self.assertEqual(item.speech, 'Reino de Noruega.')
        self.assertIsNone(self.publish())

    def test_summary_skips_absent_overlord(self):
        self.claim()
        self.publish()
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Reino de Noruega. Titular: tú')
        self.assertEqual(self.speak('_down'), 'Ley del señorío: Autoridad de la corona baja.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Autoridad de la corona baja. Los vasallos pueden guerrear entre sí')
        self.assertEqual(self.speak('_down'), 'Reino Feudal. Tamaño del señorío: 12.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Feudal: Gobierno de vasallaje. Tamaño del señorío: 12 condados. Condados en tu dominio: 4. '
                         'Condados en señoríos vasallos: 8')
        self.assertEqual(self.speak('_down'), 'No compartiendo poder.')
        self.assertEqual(self.speak('_down'), 'No compartiendo poder.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Diarquía: no compartes el poder. Intro abre la ventana de la diarquía.')

    def test_title_and_diarchy_open_their_windows(self):
        self.claim()
        self.publish()
        self.press('confirm')
        self.assertEqual(self.titles, ['k_norway'])
        for _ in range(3):
            self.speak('_down')
        self.press('confirm')
        self.assertEqual(self.views, ['diarchy'])
        # La ventana de la diarquía tiene hoja (0.6.16) y se anuncia sola: la acción ya no dice nada.
        self.assertNotIn('Su ventana aún no tiene lectura', self.e.values.get('aac_mr_said', ''))

    def test_active_diarchy_reads_its_balance(self):
        self.player.GetDiarchy = Obj(IsValid=True, GetPowerLevel=3)
        self.claim()
        self.publish()
        for _ in range(3):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Compartiendo poder en una regencia.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'regencia. Nivel de la balanza de poder: 3. Intro abre la ventana de la diarquía.')

    # 0.9.0 (CK3 1.21): el dominio se agrupa por mercados; cada condado lee prosperidad, control y opinión popular.
    def test_domain_is_linear_down_and_up_across_counties_and_markets(self):
        self.claim()
        self.publish()
        self.assertEqual(self.speak('zoom_in'),
                         'Dominio. Mercado Trøndelag. Condados con mercado: 2, desplegados. Intro: plegar. 1 de 2.')
        down = [self.speak('_down') for _ in range(15)]
        self.assertEqual(down, [
            'Condado de Þrándheimr.',
            'Prosperidad: 7. Intro: desplegar el desglose.',
            'Control: absoluto. Intro: desplegar el desglose.',
            'Opinión popular: 12. Intro: desplegar el desglose.',
            'Niðaróss, Castillo, capital. Tamaño 2. Oro 2,7, levas 399. Se puede construir edificio.',
            'Steinkjer, Ciudad. Tamaño 2. Oro 1,5, levas 120.',
            'Posesiones vacías: 1, plegadas.',
            'Condado de Naumdœla.',
            'Prosperidad: 3. Intro: desplegar el desglose.',
            'Control: absoluto. Intro: desplegar el desglose.',
            'Opinión popular: 12. Intro: desplegar el desglose.',
            'Namsos, Templo. Tamaño 2. Oro 0,8, levas 60.',
            'Mercado Bjǫrgvin. Condados con mercado: 1, desplegados. Intro: plegar.',
            'Condado de Bjǫrgvin.',
            'Prosperidad: 5. Intro: desplegar el desglose.'])
        down += [self.speak('_down') for _ in range(3)]
        self.assertEqual(down[-3:], ['Control: absoluto. Intro: desplegar el desglose.',
                                     'Opinión popular: 12. Intro: desplegar el desglose.',
                                     'Bjǫrgvin, Ciudad. Tamaño 2. Oro 3,1, levas 210.'])
        # Último elemento: se queda y lo repite.
        self.assertEqual(self.speak('_down'), 'Bjǫrgvin, Ciudad. Tamaño 2. Oro 3,1, levas 210.')
        # Al subir, las marcas «/last» llevan a la última fila del condado o mercado anterior.
        up = [self.speak('_up') for _ in range(19)]
        first = 'Mercado Trøndelag. Condados con mercado: 2, desplegados. Intro: plegar.'
        self.assertEqual(up, list(reversed(down[:-1])) + [first, first])
        self.assertEqual(self.e.values['aac_mr_cursor'], 'domain_tree/0')

    def test_market_folds_its_counties_with_intro_and_county_opens_its_title(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Mercado Trøndelag, en Condado de Þrándheimr')
        self.press('confirm')
        self.assertFalse(self.duchies[0].IsExpanded)
        self.assertEqual(self.speak('_alt_v', IsAltDown=True),
                         'Mercado Trøndelag. Condados con mercado: 2, plegados. Intro: desplegar.')
        # Plegado, Abajo salta sus condados.
        self.assertEqual(self.speak('_down'), 'Mercado Bjǫrgvin. Condados con mercado: 1, desplegados. Intro: plegar.')
        self.assertEqual(self.speak('_up'), 'Mercado Trøndelag. Condados con mercado: 2, plegados. Intro: desplegar.')
        self.press('confirm')
        self.assertTrue(self.duchies[0].IsExpanded)
        self.speak('_down')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Escudo de Condado de Þrándheimr')
        self.press('confirm')
        self.assertEqual(self.titles, ['Condado de Þrándheimr'])

    def test_prosperity_breakdown_unfolds_with_intro_and_is_walked_both_ways(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Prosperidad: 7. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Prosperidad actual: 7/100. 40/100')
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Desglose desplegado')
        self.assertIsNone(self.publish())
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Prosperidad: 7. Intro: plegar el desglose.')
        down = [self.speak('_down') for _ in range(6)]
        self.assertEqual(down, ['Crecimiento base: +0,10.', 'Cultura: +0,05.', 'Edificios: +0,02.',
                                'Control: absoluto. Intro: desplegar el desglose.',
                                'Opinión popular: 12. Intro: desplegar el desglose.', 'Niðaróss, Castillo, capital. Tamaño 2. Oro 2,7, levas 399. Se puede construir edificio.'])
        up = [self.speak('_up') for _ in range(6)]
        self.assertEqual(up, list(reversed(down[:-1])) + ['Prosperidad: 7. Intro: plegar el desglose.'])
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Desglose plegado')
        self.assertEqual(self.speak('_down'), 'Control: absoluto. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Control del condado: 100/100')
        # El control sin elementos se despliega sin filas: Abajo sigue con la opinión popular.
        self.press('confirm')
        self.assertEqual(self.speak('_down'), 'Opinión popular: 12. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Opinión popular: Favorable (12). Base: Neutral (10). Cambio mensual: 0,5')

    def test_upward_from_next_county_ends_in_unfolded_breakdown(self):
        self.duchies[0].GetCounties[1] = County('Condado de Naumdœla', 3, [], opinion=[value('Gobernante', '+1', value('Rasgo', '+0,5'))])
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(8):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Prosperidad: 3. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_down'), 'Control: absoluto. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_down'), 'Opinión popular: 12. Intro: desplegar el desglose.')
        self.press('confirm')
        self.assertEqual(self.speak('_down'), 'Gobernante: +1.')
        self.assertEqual(self.speak('_down'), 'Rasgo: +0,5.')
        # Sin posesiones, tras el desglose sigue el mercado siguiente.
        self.assertEqual(self.speak('_down'), 'Mercado Bjǫrgvin. Condados con mercado: 1, desplegados. Intro: plegar.')
        self.assertEqual(self.speak('_up'), 'Rasgo: +0,5.')

    def test_vacant_holdings_unfold_with_intro_and_holdings_open_natively(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(5):
            self.speak('_down')
        self.press('confirm')
        self.assertEqual(self.clicks, ['Niðaróss'])
        # 0.9.0: CK3 1.21 cambia el tooltip del oro por un desglose sin texto: ya no se lee.
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Niðaróss. Terreno: Colinas. Capital del señorío. Levas de Niðaróss')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Posesiones vacías: 1, plegadas.')
        self.assertEqual(self.speak('confirm'), 'Desplegadas.')
        self.assertEqual(self.speak('_down'), 'Orkdal. Construyendo: 40 %.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Posesión de Orkdal. Terreno: Colinas')
        self.press('confirm')
        self.assertEqual(self.clicks, ['Niðaróss', 'Orkdal'])
        self.assertEqual(self.speak('_down'), 'Condado de Naumdœla.')
        # Al subir, la marca «/last» del condado anterior acaba en la vacía desplegada.
        self.assertEqual(self.speak('_up'), 'Orkdal. Construyendo: 40 %.')
        self.assertEqual(self.speak('_up'), 'Posesiones vacías: 1, desplegadas.')
        self.assertEqual(self.speak('confirm'), 'Plegadas.')
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Posesiones vacías: 1, plegadas.')
        self.assertEqual(self.speak('_up'), 'Steinkjer, Ciudad. Tamaño 2. Oro 1,5, levas 120.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Steinkjer. Terreno: Colinas. Levas de Steinkjer')
        self.assertEqual(self.speak('_up'), 'Niðaróss, Castillo, capital. Tamaño 2. Oro 2,7, levas 399. Se puede construir edificio.')
        self.assertEqual(self.speak('_up'), 'Opinión popular: 12. Intro: desplegar el desglose.')

    def test_holding_under_construction_adds_its_tooltip(self):
        self.duchies[0].GetCounties[0].GetHoldings[1] = holding(self.clicks, 'Steinkjer', 'Ciudad', 1.5, 120, building=True)
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(6):
            self.speak('_down')
        self.assertEqual(self.speak('_alt_v', IsAltDown=True),
                         'Steinkjer, Ciudad. Tamaño 2. Oro 1,5, levas 120. Construyendo: 40 %.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Steinkjer. Terreno: Colinas. Levas de Steinkjer. '
                         'Construyendo Murallas. +2 defensa. Quedan 90 días. Muros de piedra')

    def test_income_rows_breakdowns_and_pending_tabs(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        # Run ad098774: total primero y solo los orígenes distintos de cero.
        self.assertEqual(self.speak('zoom_in'), 'Ingresos. Oro: 24,1. Vasallos 14,5. Dominio 9,6. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Oro: 378. Balance mensual: +24,1')
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Desglose desplegado')
        down = [self.speak('_down') for _ in range(6)]
        self.assertEqual(down, ['Vasallos: 14,5.', 'Jarl Sveinn: 10,5.', 'Jarl Eirik: 4,0.', 'Dominio: 9,6.', 'Niðaróss: 2,7.',
                                'Levas: 2725. Vasallos 1681. Dominio 1044. Intro: desplegar el desglose.'])
        self.assertEqual(self.speak('_down'), 'Límite de dominio: 5 de 6 posesiones.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Dominio: 5/6 posesiones')
        self.window.IsOverDomainLimit = True
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Límite de dominio: 5 de 6 posesiones. Superado.')
        self.assertEqual(self.speak('_up'), 'Levas: 2725. Vasallos 1681. Dominio 1044. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_up'), 'Niðaróss: 2,7.')
        # Ctrl+3 es nativo: el mod observa «bookmark» y anuncia la pestaña sin repetir su nombre.
        self.e.values['bookmark'] = 'laws'
        self.settle()
        self.assertEqual(self.publish().speech, 'Pestaña Leyes. Leyes del señorío. Autoridad baja, nivel 1.')
        self.e.values['bookmark'] = 'subjects'
        self.settle()
        self.assertEqual(self.publish().speech, 'Pestaña Súbditos. Opinión de vasallos: 12.')
        # Súbditos comparte la categoría Ingresos con Dominio (el mismo pie nativo), tras sus cuatro categorías.
        for _ in range(3):
            self.speak('zoom_in')
        self.assertEqual(self.speak('zoom_in'), 'Ingresos. Oro: 24,1. Vasallos 14,5. Dominio 9,6. Intro: plegar el desglose.')

    def test_overlord_opens_character_sheet_and_contract(self):
        opened = []
        liege = Obj(IsValid=True, GetShortUIName='Sveinn', GetID=42, GetRelationToStringExtended=lambda other: 'Soberano',
                    IsPlayerInteractionShown=lambda key: key == 'admin_vassal_modify_vassal_contract_interaction',
                    GetPlayerInteractionTooltip=lambda key: f'Tooltip de {key}', OpenPlayerInteraction=opened.append)
        self.player.HasOverlord = True
        self.player.HasLiege = True
        self.player.GetOverlord = self.player.GetLiege = liege
        self.claim()
        self.publish()
        self.speak('_down')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Señor feudal: Sveinn.')
        self.press('confirm')
        self.assertEqual(self.opened, [42])
        self.speak('zoom_in')
        self.speak('zoom_in')
        for _ in range(2):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Al señor feudal, Sveinn: oro 1,3, levas 300. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_down'), 'Modificar tu contrato administrativo. Intro: abrir.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Tooltip de admin_vassal_modify_vassal_contract_interaction')
        self.press('confirm')
        self.assertEqual(opened, ['admin_vassal_modify_vassal_contract_interaction'])

    def test_release_when_view_closes_and_reset_on_reopen(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.view_open = False
        self.step(self.hud.children[0], {})
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertFalse([b for b, _ in self.live() if b.get('name') == 'aac_realm_sheet'])
        self.view_open = True
        self.claim()
        self.assertEqual(self.publish().speech, 'Reino de Noruega.')

    def test_character_sheet_takes_over_and_gives_focus_back(self):
        # Con F1 abierta, F2 no le quita el foco.
        self.e.values['aac_campaign_focus'] = 'character'
        self.e.values['aac_cs_open'] = 'yes'
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.values['aac_cs_open'] = ''
        # F1 abierta sobre F2 (Intro sobre el señor): F2 no vuelve a Campaña; F1 toma el foco desde «realm».
        import character_sheet as cs
        f1 = parse(cs.hud_widgets(SESSION)).children[0]
        self.claim()
        self.e.values['aac_cs_open'] = 'yes'
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>character_sheet')
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        # Run ad098774: al cerrar F1 con F2 abierta, F2 la toma directamente, sin «Campaña».
        # Run 9394d473: F1 se cierra un pulso antes de que Mi señorío conste abierto.
        self.e.values['aac_cs_alive'] = 'yes'
        self.e.values['aac_cs_open'] = ''
        self.view_open = False
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.view_open = True
        self.e.values['aac_cs_alive'] = 'yes'
        # 0.3.6: cada hoja lee la apertura de las demás de su último pulso (open_now). F2 late
        # entre dos pulsos de F1: la toma antes de que F1 complete su segundo pulso de cierre.
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>realm_sheet')
        self.settle()
        self.assertEqual(self.publish().speech, 'Reino de Noruega.')
        # Sin otra hoja abierta, cerrar vuelve a Campaña.
        self.view_open = False
        self.step(self.hud.children[0], {})
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')

    # --- pestaña Leyes (0.6.14) ---
    def open_laws(self):
        self.claim()
        self.publish()
        self.e.values['bookmark'] = 'laws'
        self.settle()
        return self.publish().speech

    def test_laws_tab_reads_each_group_in_one_line_and_skips_unavailable_ones(self):
        self.assertEqual(self.open_laws(), 'Pestaña Leyes. Leyes del señorío. Autoridad baja, nivel 1.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Autoridad baja')
        self.assertEqual(self.speak('_down'), 'Aprobación de vasallos poderosos: 3 a favor, 2 en contra, de 5.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Para cambiar las leyes de tu señorío, necesitas la aprobación de tus vasallos poderosos.')
        self.assertEqual(self.speak('_down'), 'Aprobación de vasallos poderosos: 3 a favor, 2 en contra, de 5.')
        self.assertEqual(self.speak('zoom_in'), 'Leyes de sucesión. Orden de sucesión: Primogenitura. No se puede cambiar.')
        # El grupo no disponible (política eclesiástica) no se lee y no se evalúa su ley vigente (no existe).
        self.assertEqual(self.speak('_down'), 'Género de sucesión: Igualdad. Intro: cambiar.')
        self.assertEqual(self.speak('_down'), 'Ver elección: Reino de Noruega. Intro: abrir.')

    def test_authority_levels_unfold_with_enter_and_say_state_and_cost(self):
        self.open_laws()
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_law_open'], 'authority/0')
        levels = [self.speak('_down') for _ in range(3)]
        self.assertEqual(levels, ['Autoridad baja, nivel 1, vigente.',
                                  'Autoridad limitada, nivel 2, se puede promulgar. Ctrl+Intro: promulgar. Coste: 150.',
                                  'Autoridad alta, nivel 3, no disponible.'])
        self.speak('_up')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Promulgar Autoridad limitada. Menos guerras. Los vasallos se quejan. Coste: 150. 150 de oro. '
                         'Ctrl+Intro: promulgar')
        self.speak('_down')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Promulgar Autoridad alta. Necesitas más prestigio')
        # Abajo desde el último nivel sigue con la fila siguiente; Arriba vuelve al último nivel.
        self.assertEqual(self.speak('_down'), 'Aprobación de vasallos poderosos: 3 a favor, 2 en contra, de 5.')
        self.assertEqual(self.speak('_up'), 'Autoridad alta, nivel 3, no disponible.')

    def test_ctrl_enter_enacts_only_what_can_be_enacted(self):
        self.open_laws()
        self.press('confirm')
        self.speak('_down')
        # Vigente: no se promulga y se dice por qué.
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.enacted, [])
        self.assertEqual(self.e.values['aac_mr_said'], 'Es la ley vigente')
        self.speak('_down')
        # Intro solo no promulga (en un nivel no hay acción de Intro).
        self.assertEqual([b.get('name') for b, _ in self.live()
                          if b.kind == 'button' and 'authority_laws_child_open' in (b.get('name') or '')], [])
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.enacted, ['Autoridad limitada'])
        self.assertEqual(self.e.values['aac_mr_said'], 'Promulgando Autoridad limitada')
        self.speak('_down')
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.enacted, ['Autoridad limitada'])
        self.assertEqual(self.e.values['aac_mr_said'], 'Necesitas más prestigio')

    def test_only_one_group_is_unfolded_at_a_time(self):
        crown = law_group('Dominancia', {'realm_law', 'realm_law_no_number'}, [law('Fuerte', 0, enacted=True), law('Débil', 1)], 0)
        self.groups.insert(1, crown)
        self.open_laws()
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_law_open'], 'authority/0')
        for _ in range(3):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Fuerte.')
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_law_open'], 'authority/1')
        self.assertEqual(self.speak('_down'), 'Fuerte, vigente.')
        self.assertEqual(self.speak('_down'), 'Débil, no disponible.')

    def test_succession_laws_open_the_change_window_or_say_why_not(self):
        self.open_laws()
        self.speak('zoom_in')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Primogenitura. No se puede cambiar: Solo el gobernante puede cambiarla')
        self.press('confirm')
        self.assertEqual(self.views, [])
        self.assertEqual(self.e.values['aac_mr_said'], 'Solo el gobernante puede cambiarla')
        self.speak('_down')
        self.press('confirm')
        self.assertEqual(self.views, ['succession_law_change'])
        self.assertEqual(self.e.values['aac_mr_said'], 'Cambio de ley. Su ventana aún no tiene lectura; Escape la cierra')

    def test_elections_open_the_title_election_sheet(self):
        self.open_laws()
        self.speak('zoom_in')
        self.speak('_down')
        self.speak('_down')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Proponer heredero. Intro: proponer un heredero.')
        self.press('confirm')
        self.assertEqual(self.views, ['title_election'])
        self.assertIs(self.elections[-1], self.primary)
        self.assertEqual(self.speak('_down'), 'Leyes de sucesión específica.')
        self.assertEqual(self.speak('_down'), 'Ducado de Vestlandet: Elección por nobleza. Intro: ver elección.')
        self.press('confirm')
        self.assertIs(self.elections[-1], self.other_title)

    def test_provincial_and_budget_laws_follow_their_conditions(self):
        player = self.e.environment['GetPlayer']
        self.open_laws()
        self.assertEqual(self.speak('zoom_in'), 'Leyes de sucesión. Orden de sucesión: Primogenitura. No se puede cambiar.')
        self.assertEqual(self.speak('zoom_in'), 'Leyes provinciales. Solo el rey de Noruega puede cambiar las leyes provinciales.')
        self.assertEqual(self.speak('_down'), 'Reforma agraria: Tradicional. Intro: cambiar.')
        player.HasOverlord = True
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Reforma agraria: Tradicional. No se puede cambiar.')
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Solo el rey de Noruega puede cambiar las leyes provinciales')
        player.HasOverlord = False
        # Sin tesoro ni presupuesto la categoría no existe (Av Pág no avanza); con ellos, grupos de solo lectura y el botón.
        self.assertEqual(self.speak('zoom_in'), 'Leyes provinciales. Reforma agraria: Tradicional. Intro: cambiar.')
        player.HasTreasury = True
        self.window.HasBudgetLaws = True
        self.assertEqual(self.speak('zoom_in'), 'Leyes de presupuesto del tesoro. Presupuesto: Equilibrado.')
        self.assertEqual(self.speak('_down'), 'Gestionar presupuesto del tesoro. Su ventana aún no tiene lectura.')
        # Su botón primario nativo hereda Intro: la hoja no abre la ventana hasta tener lectura propia.
        self.assertEqual([b.get('name') for b, _ in self.live() if b.kind == 'button' and 'budget_manage_open' in (b.get('name') or '')], [])
        self.assertNotIn('treasury_budget_change', rs.window_widgets(SESSION))

    def test_kurultai_replaces_nothing_but_is_read_by_nomads(self):
        self.window.GetPowerfulVassalLawVoteCount = 0
        self.e.environment['IsNomad'] = lambda character: True
        self.window.GetKurultaiSuccession = Obj(IsValid=True, GetVoteCount=4, GetObedientCount=3, GetDisobedientCount=1, IsStable=True,
                                                GetElectors=[], GetStatusTooltip='')
        self.open_laws()
        self.assertEqual(self.speak('_down'), 'Aprobación de sucesión de kurultái: 3 aprueban, 1 se oponen, de 4.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Los personajes obedientes aceptarán al sucesor que elijas.')

    def test_unavailable_group_text_is_never_evaluated(self):
        """Su ley vigente no existe (GetCurrentLevel ausente): el productor del padre cuelga de un contenedor con el filtro."""
        self.assertFalse(hasattr(self.groups[3], 'GetCurrentLevel'))
        self.open_laws()
        self.speak('zoom_in')
        lazy = {(b.get('name'), c['PdxGuiWidget'].GetIndexInDataModel) for b, c in self.live()
                if (b.get('name') or '').endswith('_lazy') and 'PdxGuiWidget' in c}
        self.assertIn(('aac_mr_succession_laws_lazy', 1), lazy)
        self.assertNotIn(('aac_mr_succession_laws_lazy', 3), lazy)

    def test_laws_use_only_gui_functions(self):
        """Las funciones de las leyes son las de window_my_realm.gui, shared/cooltip.gui o las claves de localización de leyes."""
        text = rs.window_widgets(SESSION)
        for name in ('GuiLaw.Enact', 'GuiLaw.CanEnact', 'GuiLaw.GetCanEnactDescription', 'GuiLaw.GetEnactEffectDescription',
                     'GuiLaw.GetCostDescription', 'GuiLaw.GetShortCostString',
                     'GuiLawGroup.GetCanChangeTooltip', 'LawGroup.CanRulerChange', 'MyRealmWindow.GetTitlesCanVote'):
            self.assertIn(name, text)
        self.assertNotIn('GetEnactCostForPlayer', text)
        self.assertNotIn('GetEnactBreakdownForPlayer', text)
        pattern = r'\b((?:GuiLawGroup|GuiLaw|LawGroup|Law)\.\w+)'
        known = set()
        for relative in ('game/gui/window_my_realm.gui', 'game/gui/shared/cooltip.gui', 'game/gui/window_change_law.gui',
                         'game/localization/spanish/laws_l_spanish.yml'):
            known |= set(re.findall(pattern, (GAME/relative).read_text(encoding='utf-8-sig')))
        self.assertEqual(sorted(set(re.findall(pattern, text)) - known), [])


    # --- pestaña Sucesión (0.6.15) ---
    def test_heir_is_read_with_the_portrait_and_who_prefers_them(self):
        self.assertEqual(self.open_succession(), 'Pestaña Sucesión. Heredero. Al morir, pasarás a controlar a tu heredero jugable.')
        self.assertEqual(self.speak('_down'), 'Heredero jugable: Brian, 20 años, Tu hijo, opinión +5. Preferida por Conservadores.')
        detail = self.speak('_shift_v', IsShiftDown=True)
        self.assertIn('Cortesano tuyo', detail)
        self.assertIn('Preferida por Conservadores', detail)
        # Intro abre la ficha del heredero (F1), no otra cosa.
        self.press('confirm')
        self.assertEqual(self.opened, [self.heir.GetID])

    def test_designate_heir_is_announced_but_never_opened(self):
        self.open_succession()
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Nombrar heredero. No disponible.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Cambiar heredero designado. Necesitas 100 de oro')
        self.window.CanDesignateHeir = True
        self.assertEqual(self.speak('_alt_v', IsAltDown=True),
                         'Nombrar heredero. Se puede, pero su ventana aún no tiene lectura y la hoja no la abre.')
        # Ninguna acción de Intro sobre esta fila: ni abre la ventana nativa ni la menciona la hoja.
        self.assertEqual([b.get('name') for b, _ in self.live() if b.kind == 'button' and 'designate' in (b.get('name') or '')], [])
        self.assertEqual(self.views, [])
        self.assertNotIn('designate_heir', rs.window_widgets(SESSION))

    def test_not_primary_heir_warns_only_for_vassals(self):
        self.e.environment['GetPlayer'].IsIndependentRuler = False
        self.primary.GetHeir = self.cousin
        self.open_succession()
        self.speak('_down')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Brian no es tu heredero principal.')

    def test_titles_read_the_share_the_losses_and_the_exceptions(self):
        self.open_succession()
        self.assertEqual(self.speak('zoom_in'), 'Títulos de la sucesión. Títulos heredados de Reparto confederado del señorío.')
        self.assertEqual(self.speak('_down'), 'Reino de Munster, con sus propias leyes de sucesión. Intro: abrir el título.')
        self.press('confirm')
        self.assertEqual(self.titles, ['Reino de Munster'])
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Títulos perdidos en la sucesión: 3.')
        self.assertEqual(self.speak('_down'), 'Títulos perdidos para Ailean. No es parte de tu dinastía. 1 título. 1 título con excepción.')
        self.assertEqual(self.speak('_down'), 'Ducado de Tiperary. Intro: abrir el título.')
        # El reparto de un heredero sin ficha válida no se lee; sigue el del siguiente.
        self.assertEqual(self.speak('_down'), 'Títulos perdidos para Donnchad. 2 títulos.')
        self.speak('_down')
        self.speak('_down')
        self.assertEqual(self.speak('_down'),
                         'Condados perdidos por el tipo de posesión. No hay sucesor válido que posea estos condados.')
        self.assertEqual(self.speak('_down'), 'Condado de Clare. Intro: abrir el título.')
        self.assertEqual(self.speak('_down'), 'Títulos con sus propias leyes de sucesión.')
        self.assertEqual(self.speak('_down'), 'Ducado de Kerry: Elección por nobleza. Heredero: Donnchad. Intro: abrir el título.')
        self.assertEqual(self.speak('_down'), 'Condado de Clare: Elección por nobleza. Sin heredero. Intro: abrir el título.')
        self.assertEqual(self.speak('_up'), 'Ducado de Kerry: Elección por nobleza. Heredero: Donnchad. Intro: abrir el título.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Escudo de Ducado de Kerry')

    def test_line_of_succession_reads_each_person_with_their_portrait(self):
        self.open_succession()
        self.assertEqual(self.speak('zoom_in').split('.')[0], 'Títulos de la sucesión')
        self.assertEqual(self.speak('zoom_in'), 'Línea de sucesión. Línea de sucesión (Reparto confederado).')
        self.assertEqual(self.speak('_down'), 'Brian, 20 años, Tu hijo, opinión +5, heredero jugable. Preferido por Conservadores.')
        self.assertEqual(self.speak('_down'), 'Donnchad, 33 años, Tu sobrino, opinión +5.')
        self.assertIn('Orden 2', self.speak('_shift_v', IsShiftDown=True))
        self.press('confirm')
        self.assertEqual(self.opened, [self.cousin.GetID])
        # Sin heredero único la línea desaparece.
        self.window.HasSingleHeir = False
        self.assertEqual(self.speak('zoom_out').split('.')[0], 'Títulos de la sucesión')
        self.assertEqual(self.speak('zoom_in').split('.')[0], 'Títulos de la sucesión')

    def test_without_an_heir_nothing_about_them_is_evaluated(self):
        """GetPlayerHeir y GetHeir del título primario son nulos: solo IsValid y Self existen (cualquier otro dato es un error)."""
        nobody = Obj(IsValid=False)
        nobody.Self = nobody
        self.player.GetPlayerHeir = nobody
        self.primary.GetHeir = nobody
        self.e.environment['GetPlayer'].GetPlayerHeir = nobody
        self.window.__dict__.update(HasHeir=False, HasSingleHeir=False, HasPartition=False, GetMyPartitionShare=[],
                                    GetTitleSuccession=[], GetSuccessionExceptions=[], GetLineOfSuccession=[])
        self.assertEqual(self.open_succession(),
                         'Pestaña Sucesión. Heredero. No tienes heredero. La partida terminará cuando mueras.')
        self.assertEqual(self.speak('_down'), 'Nombrar heredero. No disponible.')
        self.assertEqual(self.speak('zoom_in'), 'Heredero. Nombrar heredero. No disponible.')

    def test_kurultai_replaces_the_normal_heir_block_and_reads_electors(self):
        self.e.environment['IsNomad'] = lambda character: True
        self.window.GetKurultaiSuccession.__dict__.update(
            IsValid=True, IsStable=False, GetVoteCount=4, GetObedientCount=3, GetDisobedientCount=1,
            GetStatusTooltip='Un kurultái desobediente', GetElectors=[self.cousin, self.stranger])
        self.assertEqual(self.open_succession(), 'Pestaña Sucesión. Heredero. Sucesión caótica.')
        self.assertIn('Un kurultái desobediente', self.speak('_shift_v', IsShiftDown=True))
        self.assertEqual(self.speak('_down'), 'Tu sucesor preferido: Brian, 20 años, Tu hijo, opinión +5. Preferido por Conservadores.')
        self.assertEqual(self.speak('_down'), '¡Sucederá una consecuencia al azar!')
        self.assertEqual(self.speak('_down'), 'Nombrar heredero. No disponible.')
        self.assertEqual(self.speak('_down'), 'Aprobación de sucesión de kurultái: 3 aprueban, 1 se oponen, de 4.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Los personajes obedientes aceptarán al sucesor que elijas.')
        # La línea de sucesión normal no existe con kurultái; los electores sí.
        self.assertEqual(self.speak('zoom_in').split('.')[0], 'Títulos de la sucesión')
        self.assertEqual(self.speak('zoom_in'), 'Kurultái. El kurultái y otra gente que tengan impacto en esta sucesión.')
        self.assertEqual(self.speak('_down'), 'Donnchad, 33 años, Tu sobrino, opinión +5.')

    def test_succession_uses_only_gui_functions(self):
        """Las funciones de la pestaña son las de window_my_realm.gui o las claves de su localización (lección de IsHeldBy)."""
        text = rs.window_widgets(SESSION)
        pattern = r'\b((?:MyRealmWindow|LineOfSuccessionItem|TitleSuccessionItem|KurultaiSuccession)\.\w+)'
        known = set(re.findall(pattern, (GAME/'game/gui/window_my_realm.gui').read_text(encoding='utf-8-sig')))
        for path in (GAME/'game/localization/spanish').glob('*.yml'):
            known |= set(re.findall(pattern, path.read_text(encoding='utf-8-sig')))
        # La clave del juego en español repite GetPowerfulVassalLawApproves en «se opone»: lo lee la pestaña Leyes, no ésta.
        known.add('MyRealmWindow.GetPowerfulVassalLawOpposes')
        self.assertEqual(sorted(set(re.findall(pattern, text)) - known), [])
        self.assertNotIn('designate_heir', text)


    # --- pestaña Súbditos (0.6.15) ---
    def test_subjects_overview_reads_opinion_dread_limit_and_stances(self):
        self.assertEqual(self.open_subjects(), 'Pestaña Súbditos. Opinión de vasallos: 12.')
        self.assertIn('Cormac +10', self.speak('_shift_v', IsShiftDown=True))
        self.assertEqual(self.speak('_down'), 'Temor: 25.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Temor base +20')
        self.assertEqual(self.speak('_down'), 'Límite de vasallaje: 3 de 2. Superado.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Límite por tu rango')
        self.assertEqual(self.speak('_down'), 'Posturas vasallas.')
        # La postura sin vasallos (Rebelde) no se lee; cada una dice su opinión y sus fuentes con Mayús+V.
        self.assertEqual(self.speak('_down'), 'Leal: 2.')
        self.assertEqual(self.speak('_down'), 'Oportunista: 1.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Opinión de Oportunista: -5. Vasallos con la postura Oportunista: 1. Fuentes: Fuente de Oportunista')
        self.assertEqual(self.speak('_down'), 'Oportunista: 1.')

    def test_active_government_filter_is_announced_but_cannot_be_changed(self):
        self.window.HasActiveGovernmentTypeFilter = True
        self.open_subjects()
        for _ in range(7):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Filtrando por gobierno: Gobiernos feudales (2). La hoja no puede cambiar el filtro.')

    def test_each_powerful_vassal_is_read_in_three_lines(self):
        self.open_subjects()
        self.assertEqual(self.speak('zoom_in'),
                         'Vasallos poderosos: 1. Cormac, Cortesano, postura Leal, obediente, opinión +5. '
                         'Diplomacia 10, Marcial 11, Administración 12, Intriga 13, Saber 14. Directiva: Sin directiva. Ctrl+Intro: dar directiva. 1 de 1.')
        self.assertEqual(self.speak('_down'), 'Señorío: Condado de Cormac. Tamaño del señorío: 5 condados. Oro 2,7. Levas 120.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Tamaño del señorío: 5 condados. Condados en su dominio: 2. Condados en señoríos vasallos: 3')
        self.assertEqual(self.speak('_down'),
                         'Contrato: Contrato feudal. Impuestos: Moderados, levas: Altas. Es leal al título Reino de Munster en vez de a ti. '
                         'Ctrl+Intro: modificar el contrato.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), '. Reino de Munster: Cormac es leal a ese título en vez de a ti')
        # Intro abre la ficha desde cualquiera de las tres líneas.
        self.press('confirm')
        self.assertEqual(self.opened, [self.baron.GetID])
        self.speak('_up')
        self.press('confirm')
        self.assertEqual(self.opened, [self.baron.GetID] * 2)
        self.speak('_up')
        detail = self.speak('_shift_v', IsShiftDown=True)
        self.assertIn('Cortesano tuyo', detail)
        self.assertIn('Postura: Leal. Les importa la tradición', detail)
        self.assertIn('Diplomacia 10: Base de Diplomacia', detail)

    def test_tributaries_and_clan_vassals_read_only_what_their_contract_has(self):
        self.open_subjects()
        self.speak('zoom_in')
        self.assertEqual(self.speak('zoom_in'),
                         'Tributarios: 1. Mathgamain, Cortesano, desobediente, opinión +5. Diplomacia 10, Marcial 11, Administración 12, Intriga 13, Saber 14. 1 de 1.')
        self.assertEqual(self.speak('_down'), 'Señorío: Condado de Mathgamain. Tamaño del señorío: 5 condados. Oro 2,7. '
                                              'Ctrl+Intro: liberar tributario.')
        self.assertEqual(self.speak('_down'), 'Contrato: Contrato de tributo. Posición actual: 3. '
                                              'Probabilidad de cese de pago de tributo: Baja. Ctrl+Intro: modificar el contrato.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), '. Pierde posición si no paga. Poco probable')
        self.assertEqual(self.speak('zoom_in'),
                         'Vasallos: 1. Domnall, Cortesano, postura Leal, obediente, opinión +5. '
                         'Diplomacia 10, Marcial 11, Administración 12, Intriga 13, Saber 14. Directiva: Sin directiva. Ctrl+Intro: dar directiva. 1 de 1.')
        self.assertEqual(self.speak('_down'), 'Señorío: Condado de Domnall. Tamaño del señorío: 5 condados. Oro 2,7. Levas 120. '
                                              'Se reducen las levas y los impuestos porque no eres su señor de iure.')
        self.assertEqual(self.speak('_down'), 'Contrato: Contrato de clan. Circunscripción fiscal: sin asignar '
                                              '(su ventana aún no tiene lectura). Ctrl+Intro: modificar el contrato.')

    def test_ctrl_enter_runs_the_interaction_of_the_line(self):
        self.open_subjects()
        self.speak('zoom_in')
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.interactions, [(30, 'give_vassal_directive_interaction')])
        self.speak('_down')
        # En la línea 2 de un vasallo no hay nada que hacer: ni abre una ventana ni dice nada.
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(len(self.interactions), 1)
        self.speak('_down')
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.interactions[-1], (30, 'liege_modify_vassal_contract_interaction'))
        # El tributario: liberarlo en la línea 2; la línea 1 no tiene directiva.
        self.speak('zoom_in')
        self.assertEqual([b.get('name') for b, _ in self.live() if b.kind == 'button' and 'tributaries_ctrl' in (b.get('name') or '')], [])
        self.speak('_down')
        self.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.interactions[-1], (31, 'release_tributary_interaction'))

    def test_a_list_still_building_is_skipped(self):
        self.window.GetPowerfulVassals.IsBuildingList = True
        self.open_subjects()
        self.assertEqual(self.speak('zoom_in').split('.')[0], 'Tributarios: 1')

    def test_without_subjects_the_sheet_says_so(self):
        for name in ('GetPowerfulVassals', 'GetTributaries', 'GetRegularVassals'):
            getattr(self.window, name).GetList = []
        self.window.GetVassalCount = 0
        self.assertEqual(self.open_subjects(), 'Pestaña Súbditos. No tienes súbditos.')
        self.assertEqual(self.speak('zoom_in').split('.')[0], 'Ingresos')

    def test_subjects_use_only_gui_functions(self):
        """Las funciones de la pestaña figuran en la ventana, en shared/lists.gui o en la localización del juego."""
        text = rs.window_widgets(SESSION)
        pattern = r'\b((?:MyRealmWindowVassalItem|SubjectContract|VassalStance|SubjectContractGroup|MyRealmWindow)\.\w+)'
        known = set()
        for path in (GAME/'game/gui/window_my_realm.gui', GAME/'game/gui/shared/lists.gui', *(GAME/'game/localization/spanish').glob('*.yml')):
            known |= set(re.findall(pattern, path.read_text(encoding='utf-8-sig')))
        known.add('MyRealmWindow.GetPowerfulVassalLawOpposes')
        # La ventana llama a GetContractGroup desde SubjectContract y a la ley con SubjectContractGroup: ambos son del juego.
        known |= {'SubjectContract.GetContractGroup'}
        # La localización del juego llama a GetNameNoTooltip por VassalStanceFilter.GetVassalStance; aquí el receptor es el propio VassalStance.
        known.add('VassalStance.GetNameNoTooltip')
        self.assertEqual(sorted(set(re.findall(pattern, text)) - known), [])
        characters = set(re.findall(r'\bCharacter\.(\w+)', text))
        game = ''.join(path.read_text(encoding='utf-8-sig') for path in (
            GAME/'game/gui/window_my_realm.gui', GAME/'game/gui/shared/lists.gui', GAME/'game/gui/window_character.gui'))
        for name in ('GetVassalStance', 'UsesObedience', 'IsObedientTo', 'HasSuzerain', 'IsAssignedAsTaxpayer', 'IsPlayerInteractionValid',
                     'IsPlayerInteractionShown', 'GetPlayerInteractionTooltip', 'OpenPlayerInteraction', 'RealmSize'):
            self.assertIn(name, characters)
            self.assertIn(f'Character.{name}', game)
        self.assertNotIn('GetActiveVassalStanceFilter', text)

    def test_decoder_contract_and_emitter(self):
        self.assertEqual(PARENTS['realm_sheet'], ['campaign'])
        self.assertIn(('realm', rs.OUTBOX), OUTBOXES)
        self.assertIn(rs.OUTBOX, campaign_emitter())
        self.assertIn('aac_mr_cursor', frontend((GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig')))
        base = f'{SESSION}|g|r|open|0|summary|scalar|-1|0|AAC_CATEGORY|Resumen|AAC_TAB|Dominio|AAC_TEXT|Hola'
        decoder = Decoder(SESSION, {}, realm_sheet=CATEGORIES)
        decoder.feed(f'Running console command: help help AACR1|{base.replace("summary", "otra")}|AAC_END| x'.encode())
        self.assertTrue(decoder.errors[0].startswith('AACR1: Categoría AACR1'))
        decoder = Decoder(SESSION, {}, character_sheet={'identity': 'fixed'})
        decoder.feed(f'Running console command: help help AACR1|{base}|AAC_END| x'.encode())
        self.assertEqual(decoder.errors, ['AACR1: AACR1 fuera del contrato instalado.'])

    def test_adapts_real_window_and_hud(self):
        source = (GAME/rs.SOURCE).read_text(encoding='utf-8-sig')
        adapted = rs.adapt_window(source, SESSION)
        self.assertTrue(adapted.startswith(source[:source.index('window_mass_directives')]))
        names = {b.get('name') for b in parse(adapted).descendants()}
        self.assertTrue({'aac_realm_sheet', 'aac_mr_work', 'aac_mr_domain_tree', 'aac_mr_tree_last'} <= names)
        hud = rs.adapt_hud((GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig'), SESSION)
        self.assertIn("IsGameViewOpen('my_realm')", hud)
        with self.assertRaises(ValueError):
            rs.adapt_window(source.replace('[HoldingItem.OnClick]', '[NOP]'), SESSION)

    def test_uses_only_gui_functions(self):
        """0.6.11 (prueba del 24 de octubre de 2026): Title.IsHeldBy figura en data_types pero la GUI no la encuentra."""
        self.assertNotIn('IsHeldBy', rs.window_widgets(SESSION))

    def test_engine_rejects_tabs_without_categories(self):
        with self.assertRaises(ValueError):
            Sheet(prefix='x_', root='R', focus='f', window='w', protocol='P', outbox='o', root_widget='r', identity="''",
                  opened='yes', categories=(Category('a', "'A'", (Scalar('s', "''"),)),),
                  tabs=(Tab('t', 'yes', "'T'"),), fixed_count=1, notices=())


if __name__ == '__main__':
    unittest.main()
