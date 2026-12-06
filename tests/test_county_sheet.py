"""0.5.2: vista de condado (holding_view, AACCO1): lectura, cambio de baronía con Izquierda/Derecha y casillas de edificio."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import county_sheet as co  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_main_tab_sheets import environment, harness, with_toggle  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class Loose(Obj):
    """Objeto de la vista: lo no simulado vale vacío (Get…), falso (Is…, Has…, Can…, Uses…) o una lista vacía (Access…)."""

    def __getattr__(self, name):
        if name.startswith(('Get', 'Calc')):
            return ''
        if name.startswith(('Is', 'Has', 'Can', 'Uses', 'Potential')):
            return False
        raise AttributeError(f'Atributo no simulado: {name}')


def district(state: str, name: str = '', **flags) -> Obj:
    """Casilla de distrito (GUIDistrictItem). Una casilla vacía no tiene distrito: leerlo falla, como el juego."""
    values = dict(IsEmptySlot=state.startswith('empty'), IsDistrictButtonEnabled=state != 'empty_closed',
                  CanConstructDistrict=state == 'empty', IsInQueue=state == 'queued', IsConstructing=state == 'building',
                  IsDistrictRuined=state == 'ruined', IsRebuilding=False, IsDistrictInactive=False, IsDistrictDisabled=False,
                  IsOperational=state == 'built', IsConstructingBuilding=False, HasImmediatelyUpgradableBuilding=False,
                  HasImmediatelyConstructableBuilding=False, IsRecommendedConstruction=False, CanShowCancel=state in ('queued', 'building'),
                  CanCancel=True, GetCancelTooltip='Cancelar', GetCannotHaveDistrictReason='Hace falta más prosperidad',
                  GetRemainingConstructionTime='3 meses', GetDistrictTypeText='Distrito agrícola', GetDistrictRuinedDesc='Ruinas',
                  GetDistrictDisabledDesc='', OnClick=None, CancelConstruction=None, name=name)
    values.update(flags)
    if not state.startswith('empty'):
        values['GetCurrentOrConstrucingDistrict'] = Obj(CalcTriggeredNameNoTooltip=lambda province: name)
    return Obj(**values)


class Barony(Obj):
    def __init__(self, world, index, name, kind, **values):
        super().__init__(index=index, world=world, name=name, kind=kind, **values)

    @property
    def IsSelected(self):
        return self.world.selected == self.index

    @property
    def OnClick(self):
        self.world.selected = self.index
        self.world.log.append(self.name)

    @property
    def GetHolding(self):
        return Loose(GetProvince=Loose(GetTitle=Loose(GetNameNoTierNoTooltip=self.name, IsCountyCapital=self.index == 0,
                                                      GetHolder=Loose(GetUINameNoTooltip='Harold'),
                                                      HasHolder=self.index != 2),
                                       GetTerrain=Loose(GetNameNoTooltip='Colinas')),
                     GetType=Loose(GetName=self.kind, GetConceptName=self.kind), IsEmpty=self.index == 4,
                     CanConstructAnyDistrict=lambda who: self.index == 1)


class View(Loose):
    def __init__(self, world):
        super().__init__(world=world)

    @property
    def barony(self):
        return self.world.baronies[self.world.selected]

    # Las acciones de la vista (propiedades sin paréntesis, como en la GUI) quedan en el registro del mundo.
    def _do(name):
        return property(lambda self: self.world.log.append(name))
    SetCountyCapital = _do('county capital')
    SetRealmCapital = _do('realm capital')
    OnConstructHoldingClick = _do('construct holding')
    CancelHoldingConstruction = _do('cancel holding')
    OnGotoFaction = _do('faction')
    PanToCountyCapital = _do('pan')
    GoToNextCounty = _do('next')
    ToggleFindVassalListWindow = _do('find vassal')
    Close = _do('close')
    del _do

    @property
    def GetProvince(self):
        b = self.barony
        return Loose(GetCounty=self.world.county, GetTitle=Obj(GetNameNoTierNoTooltip=b.name, IsCountyCapital=b.index == 0),
                   HasActiveSiege=False, HasActiveRaid=False, IsRealmCapital=False, IsOccupied=False, HasFort=b.index == 0,
                   GetFortLevel=2, GetEpidemicResistance=15, GetFaithsWithHolySiteInHoldingDesc='',
                   GetLoot=Obj(), GetLootTooltip='Botín', RazeHolding=lambda who: 'raze',
                   # 0.9.0: invierno, terreno y acantonamiento son datos propios de la ventana en CK3 1.21.
                   GetTerrain=Obj(GetNameNoTooltip='Colinas'), GetTerrainTooltipFor=lambda who: 'Defensa +2',
                   HasWinter=self.world.winter > 0, HasWinterLevel=lambda level: number(level) == self.world.winter,
                   GetWinterSeverityName='Normal', GetWinterEffectsDesc='-10 % de suministros',
                   GetMaaOriginHere=Obj(IsValid=False), GetEpidemics=[], GetLegends=self.world.legends)

    @property
    def HasHolding(self):
        return self.barony.index != 2

    @property
    def GetHoldingDesc(self):
        return f'Tu posesión {self.barony.kind}'

    @property
    def GetTitle(self):
        return Loose(HasHolder=self.barony.index != 2, IsLeasedOut=False, IsUnderTheocraticLease=False, CanUseFindVassal=lambda who: False,
                     GetLesseeOrHolder=self.world.player, GetHolder=self.world.player,
                     GetLessee=Loose(GetUINameNoTooltip='Obispo', IsPlayerInteractionWithTargetTitleValid=lambda a, b: True,
                                     IsPlayerInteractionShownAndCanPickTitle=lambda a, b: False,
                                     GetPlayerInteractionWithTargetTitleTooltip=lambda a, b: 'Revocar'))

    @property
    def GetHolding(self):
        return Loose(GetIncome=1.37, GetTaxTooltip='Desglose del impuesto', GetMaxLevySize=30, GetLeviesTooltip='Desglose de levas',
                   GetBarterGoodsIncome=0, GetBarterGoodsIncomeTooltip='', GetHolder=Obj(HasBarterGoods=False),
                   GetType=Obj(HasParameter=lambda key: False),
                   GetProvince=Loose(GetLoot=0, GetLootTooltip='Botín'))

    @property
    def GetGUIHoldingDistrict(self):
        return self.world.districts[self.world.selected][0]

    @property
    def GetDistricts(self):
        return self.world.districts[self.world.selected][1:]


class World:
    def __init__(self):
        self.selected = 0
        self.winter = 0
        self.legends = []
        self.log = []
        self.player = Obj(GetUINameNoTooltip='Harold', GetID=1, IsValid=True, IsPlayer=True, IsOtherLiegeOrAbove=lambda who: False,
                          GetRelationToString=lambda who: '', GetTopLiege=Obj(GetPrimaryTitle=Obj(GetNameNoTooltip='Inglaterra')),
                          MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetCulture=Obj(GetID=7), GetFaith=Obj(GetID=3),
                          GetCapitalLocation=Obj(Self='capital'), IsLocalPlayer=True,
                          CanOwnTradePosts=False)
        self.county = Loose(
            UsesCountyFertility=False, IsFullyOccupied=False, GetControlLevel='Control absoluto', GetControl=100,
            GetProsperityLevel=8, GetProsperityProgressOutOfMax='3/10',
            GetCount=Obj(GetGovernment=Obj(IsAffectedByProsperity=True, GetName='feudal')), GetCulture=Obj(GetNameNoTooltip='anglosajona', GetID=7, GetAcceptance=lambda culture: 100),
            GetFaith=Obj(GetNameNoTooltip='Cristianismo', GetID=3), GetRite=Obj(GetNameNoTooltip='Rito romano'),
            GetControlLevelOutOfMax='Control absoluto 3/3', Self='condado', IsInSituation=lambda key: False,
            GetHerdFromCounty=0, GetHerdFromCountyTooltip='', GetCountyFertility=50)
        self.baronies = [Barony(self, 0, 'Carisbrooke', 'Castillo'), Barony(self, 1, 'Newport', 'Ciudad'),
                         Barony(self, 2, 'Yarmouth', 'Sin posesión')]
        self.districts = [
            [district('built', 'Castillo', HasImmediatelyUpgradableBuilding=True), district('building', 'Granjas'),
             district('queued', 'Mercado'), district('ruined', 'Cantera'), district('empty'), district('empty_closed')],
            [district('built', 'Ciudad')], [district('built', 'Nada')]]
        self.view = View(self)


COUNTY = 'HoldingView.GetProvince.GetCounty.Self'
CONTROL_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessControl({COUNTY}).GetSubValues'
PROSPERITY_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessProsperityChange({COUNTY}).GetSubValues'
OPINION_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessOpinion({COUNTY}).GetSubValues'
FERTILITY_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessFertilityChange({COUNTY}).GetSubValues'


def sub_value(name, value, children=()):
    return Obj(GetName=name, GetValue=value, ShouldShowValue=True, HasTooltip=bool(children), GetSubValues=list(children))


def breakdown(value, *rows):
    return Obj(GetValue=value, GetFixedPointValue=0.5, GetSubValues=list(rows))


class CountyTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetDeJureLieges': 'Title', 'HoldingView.GetCountyModifiers': 'ModifierItem',
                'HoldingView.GetCountyHoldings': 'GUICountyHolding', co.RARE_STATUSES: 'HoldingStatus', 'HoldingView.GetHoldingModifiers': 'ModifierItem',
                'HoldingView.GetDistricts': 'GUIDistrictItem', 'ValueBreakdown.GetSubValues': 'ValueBreakdown',
                CONTROL_MODEL: 'ValueBreakdown', PROSPERITY_MODEL: 'ValueBreakdown', OPINION_MODEL: 'ValueBreakdown', FERTILITY_MODEL: 'ValueBreakdown',
                'HoldingView.AccessPlagueResistanceBreakdown.GetSubValues': 'ValueBreakdown'}

    # Los datos con contexto (Scalar.context): la expresión del datacontext y el nombre de tipo con que se llama dentro.
    DATACONTEXTS = {**{f'HoldingView.GetGUI{kind}District': 'GUIDistrictItem'
                       for kind in ('Holding', 'Resource', 'TradePost', 'DuchyCapital', 'Special', 'Great', 'Entrepot')},
                    'HoldingView.GetProvince': 'Province', 'HoldingView.GetTitle': 'Title', 'Title.GetLessee': 'Character'}

    def setUp(self):
        self.w = World()
        w = self.w
        view = w.view
        view.GetCountyTitle = Loose(GetNameNoTooltip='Earldom de Wight', GetKey='c_wight', GetHolder=w.player,
                                    CreateHerderForTitle=lambda who: 'herder')
        view.CanGoToNextCounty = True
        view.GetHolder = w.player
        view.GetDeJureLieges = [Loose(GetNameNoTooltip='Ducado de Wessex', HasHolder=True, GetHolder=Loose(GetUINameNoTooltip='Duque Eadwin'))]
        view.GetCountyModifiers = [Obj(GetName='Granja próspera', GetStaticModifier=Obj(GetDescWithEffects='+10% impuestos'))]
        view.GetHoldingStatuses = [Obj(IsTerrainType=True, GetTerrainType=Obj(GetName='Colinas'), IsMAAOriginHere=False,
                                       IsMAATypeOriginHere=False, IsWinterLevel=False, IsEpidemic=False, IsLegend=False,
                                       IsTimedModifier=False)]
        view.GetCountyHoldings = w.baronies
        view.AccessCountyBreakdowns = Obj(
            AccessControl=lambda county: breakdown('+0,5', sub_value('Base', '+0,5')),
            AccessProsperityChange=lambda county: breakdown('+1', sub_value('Edificios', '+1', [sub_value('Mercado', '+1')])),
            AccessFertilityChange=lambda county: breakdown('+1', sub_value('Rebaño', '+1')),
            AccessOpinion=lambda county: breakdown('-5', sub_value('Impuestos', '-3'), sub_value('Religión', '-2')))
        view.AccessPlagueResistanceBreakdown = breakdown('15', sub_value('Base', '15'))
        view.IsInFaction = False
        view.GetSupplyLimit = 4960
        view.GetSupplyLimitTooltip = 'Suministros'
        view.GetOccupiedInfo = ''
        view.GetGarrisonTooltip = 'Guarnición'
        view.GetCurrentGarrisonSize = 40
        view.IsBeingConstructed = False
        view.CanNewHoldingBeConstructed = True
        view.GetHoldingConstructionTooltip = 'Construir'
        view.GetHoldingUnderConstructionTooltip = lambda who: ''
        view.GetGUIResourceDistrict = view.GetGUITradePostDistrict = view.GetGUIDuchyCapitalDistrict = district('empty')
        view.GetGUISpecialDistrict = view.GetGUIEntrepotDistrict = district('empty')
        view.GetGUIGreatDistrict = district('ruined', 'Gran mezquita')
        view.HasGreatDistrictSlot = True
        self.opened = []
        env = environment((), self.opened, HoldingView=view, StringIsEmpty=lambda text: text == '',
                          ObjectsEqual=lambda a, b: a is b or a == b, IsValidCommand=lambda c: True, GetCommandDesc=lambda c: 'Arrasar',
                          CanRazeHoldings=lambda who: False, CreateCommandPopup=lambda c: None, GetDataModelSize=len,
                          PdxGuiTriggerAllAnimations=lambda name: None, HasViewHistory=True,
                          DataModelSkipFirst=lambda model, n: list(model)[number(n):],
                          Subtract_int32=lambda a, b: number(a) - number(b), Add_int32=lambda a, b: number(a) + number(b),
                          OpenFromViewHistory=lambda: self.w.log.append('back'), IsLandlessAdventurer=lambda who: False,
                          OpenTitleCustomizationWindow=lambda title: self.w.log.append('customize'),
                          LessThan_CFixedPoint=lambda a, b: number(a) < number(b), EqualTo_uint32=lambda a, b: a == b,
                          EqualTo_int32=lambda a, b: number(a) == number(b), Modulo_int32=lambda a, b: number(a) % number(b),
                          Abs_int32=lambda v: abs(number(v)), Divide_int32=lambda a, b: number(a) // number(b),
                          FixedPointToInt=lambda v: int(round(number(v), 6)),
                          Multiply_CFixedPoint=lambda a, b: number(a) * number(b), LessThan_int32=lambda a, b: number(a) < number(b))
        env['GetPlayer'] = w.player
        self.h = harness(self, co, self.CONTEXTS, self.DATACONTEXTS, **env)
        with_toggle(self.h)
        self.h.e.values['aac_co_open'] = 'yes'

    def beat(self):
        """Un pulso de los widgets que anotan qué baronía está seleccionada (cada 0,05 s en el juego)."""
        for block, context in self.h.named('aac_co_sel_writer'):
            self.h.step(block, context)

    def read_category(self, count=30):
        """Arriba/Abajo hasta cambiar de categoría; devuelve lo leído."""
        lines = []
        for _ in range(count):
            lines.append(self.h.speak('_down'))
        return lines

    def test_opening_reads_the_county_and_its_relation(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'county')
        self.assertEqual(h.speak(), 'Earldom de Wight, tu condado.')
        self.assertEqual(h.speak('_down'), 'Titular: Tú.')

    def test_every_category_reads_without_touching_missing_data(self):
        """Recorre todo con Av Pág y Abajo: una lectura a un dato ausente lanzaría AttributeError."""
        h = self.h
        h.claim()
        spoken = [h.speak()]
        for _ in range(6):
            for _ in range(14):
                spoken.append(h.speak('_down'))
            spoken.append(h.speak('zoom_in'))
        text = '\n'.join(s for s in spoken if s)
        # 0.9.0 (CK3 1.21): prosperidad en vez de desarrollo y distritos en vez de casillas de edificio.
        for expected in ('Titular: Tú', 'De iure: Ducado de Wessex', 'Control: Control absoluto', 'Prosperidad: 8. 3/10',
                         'Cultura: anglosajona', 'Rito: Rito romano', 'Granja próspera', 'Impuesto: 1,37',
                         'Terreno: Colinas', 'Distrito de la posesión: Castillo'):
            self.assertIn(expected, text)
        self.assertNotIn('None', text)

    def test_barony_keys_switch_the_selected_holding_and_report_the_edges(self):
        h = self.h
        h.claim()
        w = self.w
        h.speak()
        self.beat()
        h.press('_left')
        self.assertEqual(h.announce(), 'Primera baronía.')
        self.assertEqual(w.selected, 0)
        h.press('_right')
        h.hud_pulse()
        self.assertEqual((w.selected, w.log), (1, ['Newport']))
        self.assertEqual(h.e.values['aac_co_cat'], 'holding')
        self.assertEqual(h.e.values['aac_co_cursor'], 'barony')
        self.assertEqual(h.speak(), 'Posesión seleccionada. Newport, Tu posesión Ciudad.')
        self.beat()
        h.press('_right')
        self.assertEqual(w.selected, 2)
        self.beat()
        h.press('_right')
        self.assertEqual(w.selected, 2)
        self.assertEqual(h.announce(), 'Última baronía.')
        h.press('_left')
        self.assertEqual(w.selected, 1)

    def test_moving_to_a_barony_without_holder_announces_it(self):
        """Prueba del jugador del 5 de diciembre de 2026: Derecha hasta Bangor (sin titular) no decía nada."""
        h = self.h
        h.claim()
        h.speak()
        self.beat()
        h.press('_right')
        h.hud_pulse()
        h.speak()
        self.beat()
        h.press('_right')
        h.hud_pulse()
        self.assertEqual(self.w.selected, 2)
        self.assertEqual(h.e.values['aac_co_cursor'], 'barony_free')
        self.assertEqual(h.speak(), 'Posesión seleccionada. Yarmouth, sin titular.')

    def test_only_the_statuses_the_window_shows_are_read(self):
        """CK3 1.21 deja el terreno en GetHoldingStatuses sin mostrarlo: era un elemento mudo tras «Terreno»."""
        h = self.h
        legend = Obj(IsTerrainType=False, IsEpidemic=False, IsLegend=True, GetLegend=Obj(GetName='La espada del rey'))
        self.w.view.GetHoldingStatuses = self.w.view.GetHoldingStatuses + [legend]
        self.w.legends = [legend]
        h.claim()
        h.speak()
        self.beat()
        h.press('_right')
        h.hud_pulse()
        h.speak()
        spoken = [h.speak('_down') for _ in range(4)]
        self.assertEqual(spoken[:2], ['Terreno: Colinas.', 'Leyenda: La espada del rey.'])
        self.assertNotIn(None, spoken)

    def test_districts_follow_the_holding_and_open_with_enter(self):
        """Prueba del jugador del 5 de diciembre de 2026: tras «Posesión seleccionada», Av Pág no llegaba a construir."""
        h = self.h
        h.claim()
        h.speak()
        for _ in range(3):
            h.speak('zoom_in')
        spoken = h.speak('zoom_in')
        self.assertEqual(spoken, 'Distritos. Distrito de la posesión: Castillo, se puede mejorar un edificio. Intro: abrir.')
        rows = [h.speak('_down') for _ in range(6)]
        self.assertEqual(rows, [
            'Gran edificio: Gran mezquita, en ruinas. Intro: abrir.',
            'Distrito 1: Granjas, en construcción, queda 3 meses. Ctrl+Intro: cancelar.',
            'Distrito 2: Mercado, en cola: 3 meses. Ctrl+Intro: cancelar.',
            'Distrito 3: Cantera, en ruinas. Intro: abrir.',
            'Distrito 4: casilla vacía, se puede construir un distrito. Intro: elegir un distrito.',
            'Distrito 5: casilla vacía, no disponible.'])
        h.press('confirm')
        self.assertEqual(h.announce(), 'Hace falta más prosperidad.')

    def test_breakdowns_unfold_with_enter_and_list_their_values(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak(), None)
        h.e.values['aac_co_cursor'] = 'control'
        h.e.values['aac_co_sig'] = ''
        h.press('confirm')
        self.assertEqual(h.announce(), 'Desglose desplegado.')
        self.assertEqual(h.speak('_down'), 'Base: +0,5.')
        h.press('_up')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Desglose plegado.')

    def test_nested_breakdown_values_follow_their_parent(self):
        h = self.h
        h.claim()
        h.e.values['aac_campaign_focus'] = 'county'
        h.e.values['aac_co_ex_prosperity'] = 'true'
        h.e.values['aac_co_cat'] = 'stats'
        h.e.values['aac_co_cursor'] = 'prosperity'
        h.e.values['aac_co_sig'] = ''
        self.assertEqual(h.speak('_down'), 'Edificios: +1.')
        self.assertEqual(h.speak('_down'), 'Mercado: +1.')
        # 0.9.0: en CK3 1.21 la prosperidad es el último de los tres datos; le sigue la cultura.
        self.assertEqual(h.speak('_down'), 'Cultura: anglosajona.')
        # Hacia atrás: del dato siguiente al último hijo y después al padre y al dato.
        self.assertEqual(h.speak('_up'), 'Mercado: +1.')
        self.assertEqual(h.speak('_up'), 'Edificios: +1.')
        self.assertEqual(h.speak('_up'), 'Prosperidad: 8. 3/10. Intro: plegar el desglose.')

    def test_stats_follow_the_window_order_opinion_control_prosperity(self):
        h = self.h
        self.goto('opinion', 'stats')
        self.assertEqual(h.speak(), 'Opinión popular: -5. Intro: desplegar el desglose.')
        self.assertEqual(h.speak('_down'), 'Control: Control absoluto. Intro: desplegar el desglose.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Control del condado: Control absoluto 3/3')
        self.assertEqual(h.speak('_down'), 'Prosperidad: 8. 3/10. Intro: desplegar el desglose.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Prosperidad actual: 8/100. 3/10')

    def test_winter_and_terrain_follow_the_barony_name(self):
        """0.9.0: en CK3 1.21 invierno y terreno son datos propios de la ventana, no estados de la posesión."""
        h = self.h
        self.w.winter = 2
        h.e.environment['Localize'] = lambda key: {'TERRAIN_NORMAL_WINTER': 'Invierno normal'}.get(key, key)
        self.goto('barony', 'holding')
        h.speak()
        self.assertEqual(h.speak('_down'), 'Invierno normal.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Severidad invernal: Normal. -10 % de suministros')
        self.assertEqual(h.speak('_down'), 'Terreno: Colinas.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Colinas. Defensa +2')

    def goto(self, key, category):
        h = self.h
        h.claim()
        h.e.values['aac_co_cat'] = category
        h.e.values['aac_co_cursor'] = key
        h.e.values['aac_co_sig'] = ''

    def test_phase_two_actions_use_enter_or_ctrl_enter_and_announce_themselves(self):
        h = self.h
        view = self.w.view
        # Capital del condado: Ctrl+Intro la traslada.
        view.CanSetCountyCapital = True
        self.goto('set_county_capital', 'holding')
        self.assertEqual(h.speak(), 'Se puede trasladar aquí la capital del condado. Ctrl+Intro: trasladarla.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.w.log, ['county capital'])
        self.assertEqual(h.announce(), 'Capital del condado trasladada.')
        # Baronía sin posesión: Intro abre la elección del tipo; en construcción, Ctrl+Intro cancela.
        self.w.selected = 2
        view.CanNewHoldingBeConstructed = True
        view.IsSelectingHoldingType = False
        self.goto('vacant', 'holding')
        self.assertIn('Intro: elegir el tipo', h.speak())
        h.press('confirm')
        self.assertEqual(self.w.log[-1], 'construct holding')

    def test_barony_rows_say_the_terrain(self):
        h = self.h
        h.claim()
        h.e.values['aac_co_cat'] = 'baronies'
        h.e.values['aac_co_cursor'] = 'barony_rows/0'
        h.e.values['aac_co_sig'] = ''
        spoken = [h.speak('_down') for _ in range(4)]
        text = '\n'.join(s for s in spoken if s)
        self.assertIn('terreno Colinas', text)

    def test_header_buttons_announce_themselves(self):
        h = self.h
        self.goto('goto', 'summary')
        self.assertEqual(h.speak(), 'Ir a la capital del condado en el mapa. Intro: centrar el mapa.')
        h.press('confirm')
        self.assertEqual(self.w.log, ['pan'])
        self.assertEqual(h.announce(), 'Mapa centrado en la capital del condado.')
        self.goto('next', 'summary')
        self.assertEqual(h.speak(), 'Ir a la siguiente posesión. Intro: ir.')
        h.press('confirm')
        self.assertEqual(self.w.log[-1], 'next')
        # OpenFromViewHistory es una función global sin paréntesis: el evaluador no la registra, solo se comprueba la lectura.
        self.goto('back', 'summary')
        self.assertEqual(h.speak(), 'Volver a la vista anterior. Intro: volver.')

    def test_dejure_titles_open_their_view_with_enter(self):
        """0.6.7: Intro sobre un título de iure llama al clic del escudo nativo (DefaultOnCoatOfArmsClick)."""
        h = self.h
        self.w.view.GetDeJureLieges[0].GetID = 77
        self.h.e.environment['DefaultOnCoatOfArmsClick'] = lambda ident: self.w.log.append(('title', ident))
        self.goto('jure/0', 'summary')
        self.assertEqual(h.speak(), 'De iure: Ducado de Wessex. Intro: abrir el título. 1 de 1.')
        h.press('confirm')
        self.assertEqual(self.w.log, [('title', 77)])

    def test_next_county_is_refused_with_a_reason_when_unavailable(self):
        self.w.view.CanGoToNextCounty = False
        self.goto('next', 'summary')
        self.assertEqual(self.h.speak(), 'Ir a la siguiente posesión. No disponible: no hay otra posesión.')
        self.h.press('confirm')
        self.assertEqual(self.w.log, [])

    def test_terrain_status_follows_the_barony_name(self):
        h = self.h
        self.goto('barony', 'holding')
        h.speak()
        self.assertEqual(h.speak('_down'), 'Terreno: Colinas.')

    def test_faction_goes_to_the_factions_and_closes_the_view(self):
        h = self.h
        view = self.w.view
        view.IsInFaction = True
        view.GetFaction = Loose(GetName='Rebeldes')
        view.GetAllFactionNames = 'Rebeldes'
        self.goto('faction', 'stats')
        self.assertEqual(h.speak(), 'El condado apoya a la facción Rebeldes. Intro: ir a las facciones.')
        h.press('confirm')
        self.assertEqual(self.w.log, ['faction', 'close'])

    def test_audit(self):
        source = co.SHEET.announce_native((GAME / co.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(co.SHEET.audit(source, GUI, BINDINGS), [])

    def test_the_sheet_sits_over_the_main_tabs_and_under_the_character_sheet(self):
        layers = [(s.focus, s.layer) for s in campaign_sheets.SHEETS]
        order = [focus for focus, _ in layers]
        self.assertEqual(dict(layers)['county'], 'maintab')
        for later in ('realm', 'military', 'council', 'decisions'):
            self.assertLess(order.index('county'), order.index(later))
        self.assertEqual(dict(layers)['character'], 'sidebar')

    def test_member_names_exist_in_engine_or_native_gui(self):
        sheet = co.SHEET.window_widgets('x') + co.SHEET.hud_widgets('x')
        names = set(re.findall(r'\.(Get\w+|Is\w+|Has\w+|Can\w+|Calc\w+|Access\w+|Uses\w+|Potential\w+|OnClick|Self)\b', sheet))
        dumps = ROOT / 'runtime/probe/logs/data_types'
        known = ''.join(p.read_text(encoding='utf-8', errors='replace') for p in dumps.glob('*.txt')) if dumps.exists() else ''
        # 0.9.0: el volcado de data_types es de 1.20; la GUI de CK3 1.21 aporta los nombres nuevos (CanConstructAnyDistrict).
        known += ''.join(p.read_text(encoding='utf-8-sig', errors='replace') for p in (GAME / 'game/gui').rglob('*.gui'))
        # GetRemainingConstructionTime (DISTRICT_TT_CONSTRUCTING) solo aparece en la localización.
        known += ''.join(p.read_text(encoding='utf-8-sig', errors='replace')
                         for p in (GAME / 'game/localization/english').rglob('*.yml'))
        missing = sorted(n for n in names if not re.search(r'\b' + n + r'\b', known))
        self.assertEqual(missing, [])

    def test_no_district_name_is_read_for_empty_slots(self):
        """Los productores de una casilla vacía no nombran el distrito (no existe: leerlo cerraría el juego)."""
        for suffix, condition, text, detail in co.district_states('GUIDistrictItem', "'x'"):
            if suffix.startswith('empty'):
                self.assertNotIn('GetCurrentOrConstrucingDistrict', text + detail)

if __name__ == '__main__':
    unittest.main()
