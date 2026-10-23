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


def building(name: str, level: int) -> Obj:
    return Obj(GetNameNoTooltip=name, GetLevel=level)


def slot(state: str, name: str = '', level: int = 0, potential: bool = False, desc: str = '') -> Obj:
    """Casilla de edificio. Una casilla sin edificio no tiene GetCurrentOrConstrucingBuilding: leerlo falla, como el juego."""
    values = dict(IsBuildingRuined=state == 'ruined', IsConstructing=state == 'building', HasLevel=state in ('built', 'disabled'),
                  IsBuildingDisabled=state == 'disabled', HasPotentialBuilding=potential, CanUpgrade=state == 'built', IsBuildingButtonEnabled=True, OnClick=None, GetTooltip=f'Tooltip de {name or state}',
                  GetBuildingRuinedDesc='Ruina del edificio', GetBuildingDisabledDesc=desc)
    if state in ('built', 'disabled'):
        values['GetCurrentOrConstrucingBuilding'] = building(name, level)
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
                                                      GetHolder=Loose(GetUINameNoTooltip='Alfred')),
                                       GetTerrain=Loose(GetNameNoTooltip='Colinas')),
                     GetType=Loose(GetName=self.kind, GetConceptName=self.kind), IsEmpty=self.index == 4,
                     CanConstructAnyBuilding=lambda who: self.index == 1)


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
                   GetLoot=Obj(), GetLootTooltip='Botín', RazeHolding=lambda who: 'raze')

    @property
    def HasHolding(self):
        return self.barony.index != 2

    @property
    def GetHoldingDesc(self):
        return f'Tu posesión {self.barony.kind}'

    @property
    def GetTitle(self):
        return Loose(HasHolder=True, IsLeasedOut=False, IsUnderTheocraticLease=False, CanUseFindVassal=lambda who: False,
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
    def GetGUIHoldingBuilding(self):
        return self.world.slots[self.world.selected][0]


class World:
    def __init__(self):
        self.selected = 0
        self.log = []
        self.player = Obj(GetUINameNoTooltip='Alfred', GetID=1, IsValid=True, IsPlayer=True, IsOtherLiegeOrAbove=lambda who: False,
                          GetRelationToString=lambda who: '', GetTopLiege=Obj(GetPrimaryTitle=Obj(GetNameNoTooltip='Inglaterra')),
                          MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetCulture=Obj(GetID=7), GetFaith=Obj(GetID=3),
                          GetCapitalLocation=Obj(Self='capital'), IsLocalPlayer=True)
        self.county = Loose(
            UsesCountyFertility=False, IsFullyOccupied=False, GetControlLevel='Control absoluto', GetControl=100,
            GetDevelopmentLevel=8, GetDevelopmentProgressOutOfMax='3/10', GetCulture=Obj(GetNameNoTooltip='anglosajona', GetID=7, GetAcceptance=lambda culture: 100),
            GetFaith=Obj(GetNameNoTooltip='Cristianismo', GetID=3), GetRite=Obj(GetNameNoTooltip='Rito romano'),
            GetControlLevelOutOfMax='Control absoluto 3/3', Self='condado', IsInSituation=lambda key: False,
            GetHerdFromCounty=0, GetHerdFromCountyTooltip='', GetCountyFertility=50)
        self.baronies = [Barony(self, 0, 'Carisbrooke', 'Castillo'), Barony(self, 1, 'Newport', 'Ciudad'),
                         Barony(self, 2, 'Yarmouth', 'Sin posesión')]
        self.slots = [
            [slot('built', 'Murallas', 2), slot('building'), slot('ruined'), slot('empty', potential=True), slot('disabled', 'Mercado', 1, desc='Sin carretera')],
            [slot('empty')], [slot('empty')]]
        self.view = View(self)


COUNTY = 'HoldingView.GetProvince.GetCounty.Self'
CONTROL_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessControl({COUNTY}).GetSubValues'
DEVELOPMENT_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessDevelopmentChange({COUNTY}).GetSubValues'
OPINION_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessOpinion({COUNTY}).GetSubValues'
FERTILITY_MODEL = f'HoldingView.AccessCountyBreakdowns.AccessFertilityChange({COUNTY}).GetSubValues'


def sub_value(name, value, children=()):
    return Obj(GetName=name, GetValue=value, ShouldShowValue=True, HasTooltip=bool(children), GetSubValues=list(children))


def breakdown(value, *rows):
    return Obj(GetValue=value, GetFixedPointValue=0.5, GetSubValues=list(rows))


class CountyTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetDeJureLieges': 'Title', 'HoldingView.GetCountyModifiers': 'ModifierItem',
                'HoldingView.GetCountyHoldings': 'GUICountyHolding', 'HoldingView.GetHoldingStatuses': 'HoldingStatus',
                'HoldingView.GetBuildings': 'GUIBuildingItem', 'ValueBreakdown.GetSubValues': 'ValueBreakdown',
                CONTROL_MODEL: 'ValueBreakdown', DEVELOPMENT_MODEL: 'ValueBreakdown', OPINION_MODEL: 'ValueBreakdown', FERTILITY_MODEL: 'ValueBreakdown',
                'HoldingView.AccessPlagueResistanceBreakdown.GetSubValues': 'ValueBreakdown'}

    # Los datos con contexto (Scalar.context): la expresión del datacontext y el nombre de tipo con que se llama dentro.
    DATACONTEXTS = {'HoldingView.GetGUIHoldingBuilding': 'GUIBuildingItem', 'HoldingView.GetGUIDuchyCapitalBuilding': 'GUIBuildingItem',
                    'HoldingView.GetGUISpecialBuilding': 'GUIBuildingItem', 'HoldingView.GetGUIGreatBuilding': 'GUIBuildingItem',
                    'HoldingView.GetProvince': 'Province', 'HoldingView.GetTitle': 'Title', 'Title.GetLessee': 'Character'}

    def setUp(self):
        self.w = World()
        w = self.w
        view = w.view
        view.GetCountyTitle = Loose(GetNameNoTooltip='Earldom de Wight', GetKey='c_wight', GetHolder=w.player,
                                    CreateHerderForTitle=lambda who: 'herder')
        view.CanGoToNextCounty = True
        view.GetDeJureLieges = [Loose(GetNameNoTooltip='Ducado de Wessex', HasHolder=True, GetHolder=Loose(GetUINameNoTooltip='Duque Eadwin'))]
        view.GetCountyModifiers = [Obj(GetName='Granja próspera', GetStaticModifier=Obj(GetDescWithEffects='+10% impuestos'))]
        view.GetHoldingStatuses = [Obj(IsTerrainType=True, GetTerrainType=Obj(GetName='Colinas'), IsMAAOriginHere=False,
                                       IsMAATypeOriginHere=False, IsWinterLevel=False, IsEpidemic=False, IsLegend=False,
                                       IsTimedModifier=False)]
        view.GetCountyHoldings = w.baronies
        view.GetBuildings = []
        view.AccessCountyBreakdowns = Obj(
            AccessControl=lambda county: breakdown('+0,5', sub_value('Base', '+0,5')),
            AccessDevelopmentChange=lambda county: breakdown('+1', sub_value('Edificios', '+1', [sub_value('Mercado', '+1')])),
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
        view.GetHoldingUnderConstructionTooltip = ''
        view.GetGUIDuchyCapitalBuilding = view.GetGUISpecialBuilding = view.GetGUIGreatBuilding = slot('empty')
        view.HasDuchyCapitalBuildingSlot = False
        view.HasSpecialBuildingSlot = False
        view.HasGreatBuildingSlot = False
        view.GetConstructionTimeLeftForSlot = lambda slot_: ''
        self.opened = []
        env = environment((), self.opened, HoldingView=view, StringIsEmpty=lambda text: text == '',
                          ObjectsEqual=lambda a, b: a is b or a == b, IsValidCommand=lambda c: True, GetCommandDesc=lambda c: 'Arrasar',
                          CanRazeHoldings=lambda who: False, CreateCommandPopup=lambda c: None, GetDataModelSize=len,
                          PdxGuiTriggerAllAnimations=lambda name: None, HasViewHistory=True,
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
        for expected in ('Titular: Tú', 'De iure: Ducado de Wessex', 'Control: Control absoluto', 'Desarrollo: 8. 3/10',
                         'Cultura: anglosajona', 'Rito: Rito romano', 'Granja próspera', 'Impuesto: 1,37',
                         'Edificio principal: Murallas, nivel 2', 'Terreno: Colinas'):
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
        h.e.values['aac_co_ex_development'] = 'true'
        h.e.values['aac_co_cat'] = 'stats'
        h.e.values['aac_co_cursor'] = 'development'
        h.e.values['aac_co_sig'] = ''
        self.assertEqual(h.speak('_down'), 'Edificios: +1.')
        self.assertEqual(h.speak('_down'), 'Mercado: +1.')
        self.assertEqual(h.speak('_down'), 'Opinión popular: -5. Intro: desplegar el desglose.')
        # Hacia atrás: del dato siguiente al último hijo y después al padre y al dato.
        self.assertEqual(h.speak('_up'), 'Mercado: +1.')
        self.assertEqual(h.speak('_up'), 'Edificios: +1.')
        self.assertEqual(h.speak('_up'), 'Desarrollo: 8. 3/10. Intro: plegar el desglose.')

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
        known += (GAME / co.SOURCE).read_text(encoding='utf-8-sig')
        missing = sorted(n for n in names if not re.search(r'\b' + n + r'\b', known))
        self.assertEqual(missing, [])

    def test_no_building_name_is_read_for_slots_without_a_building(self):
        """Los productores de una casilla vacía, arruinada o en construcción no nombran el edificio."""
        for suffix, condition, text, detail in co.slot_states('GUIBuildingItem', "'x'"):
            if suffix in ('ruined', 'building', 'empty'):
                self.assertNotIn('GetCurrentOrConstrucingBuilding', text)


if __name__ == '__main__':
    unittest.main()
