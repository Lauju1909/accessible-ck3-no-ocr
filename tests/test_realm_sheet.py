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

SESSION = 'realm-test'
CATEGORIES = rs.contract()['categories']
CONTEXTS = {'MyRealmWindow.GetDomainItems': 'DuchyGroup', 'DuchyGroup.GetCounties': 'CountyGroup',
            'CountyGroup.GetHoldings': 'HoldingItem', 'CountyGroup.GetEmptyHoldings': 'HoldingItem',
            'MyRealmWindow.GetRealmLaws': 'GuiLawGroup', 'GuiLawGroup.GetLaws': 'GuiLaw',
            'MyRealmWindow.GetTitlesCanVote': 'TitleItem'}
# datacontext de los datos fijos (contrato con el señor y con el soberano) y de las leyes.
DATACONTEXTS = {'MyRealmWindow.GetCharacter.GetLiege': 'Character', 'MyRealmWindow.GetCharacter.GetSuzerain': 'Character',
                'GuiLawGroup.GetLawGroup': 'LawGroup', 'GuiLaw.GetLaw': 'Law', 'TitleItem.GetTitle': 'Title',
                'MyRealmWindow.GetKurultaiSuccession': 'KurultaiSuccession'}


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
    def __init__(self, name, development, holdings, vacant=(), growth=(), control=()):
        super().__init__(GetCounty=Obj(GetNameNoTooltip=name, GetCOADefaultTooltip=f'Escudo de {name}', GetID=name),
                         GetCapitalProvince=Obj(GetCounty=Obj(
                             GetDevelopmentLevel=development, GetControlLevelOutOfMax='100/100',
                             GetCountyControlEffectsDesc='Sin penalización', GetDevelopmentProgressOutOfMax='40/100',
                             GetCountyDevelopmentEffectsDesc='+10 % de impuestos',
                             GetCount=Obj(GetGovernment=Obj(IsAffectedByDevelopment=True, GetName='feudal')))),
                         AccessBreakdowns=Obj(AccessDevelopmentChange=lambda county: Obj(GetSubValues=list(growth)),
                                              AccessControl=lambda county: Obj(GetSubValues=list(control))),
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
                              GetProvince=Obj(GetTerrain=Obj(GetNameNoTooltip='Colinas')), GetHolder=Obj(HasBarterGoods=False),
                              GetBarterGoodsIncome=0, GetMaxLevySize=levies, IsConstructionInProgress=building,
                              CanConstructAnyBuilding=lambda player: building is False and kind == 'Castillo'))


def duchy(name, counties, held=True):
    # GetHolder es el jugador (GetPlayer del entorno) si es tuyo: lo fija setUp.
    return Obj(GetDuchy=Obj(GetNameNoTooltip=name, GetHolder=held, GetCOADefaultTooltip=f'Escudo de {name}', GetID=name),
               GetCounties=counties)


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
            duchy('Ducado de Trøndelag', [
                County('Condado de Þrándheimr', 7, [holding(c, 'Niðaróss', capital=True), holding(c, 'Steinkjer', 'Ciudad', 1.5, 120)],
                       [holding(c, 'Orkdal', building=True)],
                       growth=[value('Crecimiento base', '+0,10', value('Cultura', '+0,05')), value('Edificios', '+0,02')]),
                County('Condado de Naumdœla', 3, [holding(c, 'Namsos', 'Templo', 0.8, 60)])]),
            duchy('Ducado de Vestlandet', [
                County('Condado de Bjǫrgvin', 5, [holding(c, 'Bjǫrgvin', 'Ciudad', 3.1, 210)])], held=False),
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
        self.window = Obj(GetCharacter=self.player, GetDomainItems=self.duchies, IsOverDomainLimit=False,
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
        for item in self.duchies:
            item.GetDuchy.GetHolder = self.e.environment['GetPlayer'] if item.GetDuchy.GetHolder else Obj(IsValid=True)
        self.e.environment['ObjectsEqual'] = lambda a, b: a is b
        self.enacted = []
        self.add_laws()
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

    # --- simulador de modelos anidados ---
    def evaluate(self, expression, **context):
        environment = {**self.e.environment, **context}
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
        bound = block.get('datacontext')
        if bound and bound[1:-1] in DATACONTEXTS:
            context = {**context, DATACONTEXTS[bound[1:-1]]: self.evaluate(bound, **context)}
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
        self.assertEqual(self.e.values['aac_mr_said'], 'Ventana de la diarquía. Su ventana aún no tiene lectura; Escape la cierra')

    def test_active_diarchy_reads_its_balance(self):
        self.player.GetDiarchy = Obj(IsValid=True, GetPowerLevel=3)
        self.claim()
        self.publish()
        for _ in range(3):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Compartiendo poder en una regencia.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'regencia. Nivel de la balanza de poder: 3. Intro abre la ventana de la diarquía.')

    def test_domain_is_linear_down_and_up_across_counties_and_duchies(self):
        self.claim()
        self.publish()
        self.assertEqual(self.speak('zoom_in'), 'Dominio. Ducado de Trøndelag. 1 de 2.')
        down = [self.speak('_down') for _ in range(13)]
        self.assertEqual(down, [
            'Condado de Þrándheimr.',
            'Desarrollo: 7. Intro: desplegar el desglose.',
            'Control: absoluto. Intro: desplegar el desglose.',
            'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.',
            'Steinkjer, Ciudad. Oro 1,5, levas 120.',
            'Posesiones vacías: 1, plegadas.',
            'Condado de Naumdœla.',
            'Desarrollo: 3. Intro: desplegar el desglose.',
            'Control: absoluto. Intro: desplegar el desglose.',
            'Namsos, Templo. Oro 0,8, levas 60.',
            # Decisión del jugador: el ducado de iure que no es tuyo lo dice.
            'Ducado de Vestlandet, de iure, no es tuyo.',
            'Condado de Bjǫrgvin.',
            'Desarrollo: 5. Intro: desplegar el desglose.'])
        down += [self.speak('_down') for _ in range(2)]
        self.assertEqual(down[-2:], ['Control: absoluto. Intro: desplegar el desglose.', 'Bjǫrgvin, Ciudad. Oro 3,1, levas 210.'])
        # Último elemento: se queda y lo repite.
        self.assertEqual(self.speak('_down'), 'Bjǫrgvin, Ciudad. Oro 3,1, levas 210.')
        # Al subir, las marcas «/last» llevan a la última fila del condado o ducado anterior.
        up = [self.speak('_up') for _ in range(16)]
        self.assertEqual(up, list(reversed(down[:-1])) + ['Ducado de Trøndelag.', 'Ducado de Trøndelag.'])
        self.assertEqual(self.e.values['aac_mr_cursor'], 'domain_tree/0')

    def test_duchy_and_county_open_their_title_with_coat_of_arms_tooltip(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Escudo de Ducado de Trøndelag')
        self.press('confirm')
        self.speak('_down')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Escudo de Condado de Þrándheimr')
        self.press('confirm')
        self.assertEqual(self.titles, ['Ducado de Trøndelag', 'Condado de Þrándheimr'])

    def test_development_breakdown_unfolds_with_intro_and_is_walked_both_ways(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Desarrollo: 7. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Desarrollo: 7/100. +10 % de impuestos. 40/100')
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Desglose desplegado')
        self.assertIsNone(self.publish())
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Desarrollo: 7. Intro: plegar el desglose.')
        down = [self.speak('_down') for _ in range(5)]
        self.assertEqual(down, ['Crecimiento base: +0,10.', 'Cultura: +0,05.', 'Edificios: +0,02.',
                                'Control: absoluto. Intro: desplegar el desglose.',
                                'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.'])
        up = [self.speak('_up') for _ in range(5)]
        self.assertEqual(up, list(reversed(down[:-1])) + ['Desarrollo: 7. Intro: plegar el desglose.'])
        self.press('confirm')
        self.assertEqual(self.e.values['aac_mr_said'], 'Desglose plegado')
        self.assertEqual(self.speak('_down'), 'Control: absoluto. Intro: desplegar el desglose.')
        # El control sin elementos se despliega sin filas: Abajo sigue con las posesiones.
        self.press('confirm')
        self.assertEqual(self.speak('_down'), 'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.')

    def test_upward_from_next_county_ends_in_unfolded_breakdown(self):
        self.duchies[0].GetCounties[1] = County('Condado de Naumdœla', 3, [], control=[value('Gobernante', '+1', value('Rasgo', '+0,5'))])
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(7):
            self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Desarrollo: 3. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_down'), 'Control: absoluto. Intro: desplegar el desglose.')
        self.press('confirm')
        self.assertEqual(self.speak('_down'), 'Gobernante: +1.')
        self.assertEqual(self.speak('_down'), 'Rasgo: +0,5.')
        # Sin posesiones, tras el desglose sigue el ducado siguiente.
        self.assertEqual(self.speak('_down'), 'Ducado de Vestlandet, de iure, no es tuyo.')
        self.assertEqual(self.speak('_up'), 'Rasgo: +0,5.')

    def test_vacant_holdings_unfold_with_intro_and_holdings_open_natively(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(4):
            self.speak('_down')
        self.press('confirm')
        self.assertEqual(self.clicks, ['Niðaróss'])
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Niðaróss. Terreno: Colinas. Capital del señorío. Impuestos de Niðaróss. Levas de Niðaróss')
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
        self.assertEqual(self.speak('_up'), 'Steinkjer, Ciudad. Oro 1,5, levas 120.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Steinkjer. Terreno: Colinas. Impuestos de Steinkjer. Levas de Steinkjer')
        self.assertEqual(self.speak('_up'), 'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.')
        self.assertEqual(self.speak('_up'), 'Control: absoluto. Intro: desplegar el desglose.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Control del condado: 100/100. Sin penalización')

    def test_holding_under_construction_adds_its_tooltip(self):
        self.duchies[0].GetCounties[0].GetHoldings[1] = holding(self.clicks, 'Steinkjer', 'Ciudad', 1.5, 120, building=True)
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(5):
            self.speak('_down')
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Steinkjer, Ciudad. Oro 1,5, levas 120. Construyendo: 40 %.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Posesión de Steinkjer. Terreno: Colinas. Impuestos de Steinkjer. Levas de Steinkjer. '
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
        self.assertEqual(self.publish().speech, 'Pestaña Súbditos. Lectura pendiente.')
        # Súbditos comparte la categoría Ingresos con Dominio (el mismo pie nativo).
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
        self.window.GetKurultaiSuccession = Obj(IsValid=True, GetVoteCount=4, GetObedientCount=3, GetDisobedientCount=1)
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
        for relative in ('game/gui/window_my_realm.gui', 'game/gui/shared/cooltip.gui', 'game/gui/window_succession_change_law.gui',
                         'game/localization/spanish/laws_l_spanish.yml'):
            known |= set(re.findall(pattern, (GAME/relative).read_text(encoding='utf-8-sig')))
        self.assertEqual(sorted(set(re.findall(pattern, text)) - known), [])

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
