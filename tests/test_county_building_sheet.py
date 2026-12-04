"""0.5.2 (fase 2): construcción de edificios (holding_tracks_view, AACCB1) y tipo de posesión nueva (AACHY1).

0.9.0: CK3 1.21 sustituye los edificios por distritos; la hoja de construcción se porta a la subventana district_view."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import county_building_sheet as cb  # noqa: E402
import county_view  # noqa: E402
from gui_source import parse  # noqa: E402
import main_tab_sheet  # noqa: E402
from character_sheet_model import follows_confirmation  # noqa: E402
import holding_type_sheet as ht  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_county_sheet import Loose, breakdown, sub_value  # noqa: E402
from test_main_tab_sheets import environment, harness, with_toggle  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'NO_POTENTIAL_BUILDINGS_WARNING': 'No hay edificios que construir', 'CREATE_NEW_HOLDING_HEADING': 'Construir nueva posesión',
       'HOLDING_VIEW_BUILDING_IN_VASSAL': 'Construyendo en la posesión de tu vasallo'}


def env(test, view, log, **extra):
    values = environment((), [], HoldingView=view, IsDataModelEmpty=lambda model: not model, GetDataModelSize=len,
                         ObjectsEqual=lambda a, b: a is b or a == b, IsValidCommand=lambda c: True,
                         GetCommandDesc=lambda c: 'Reconstruir el gran edificio', CreateCommandPopup=lambda c: log.append('rebuild'),
                         LessThan_CFixedPoint=lambda a, b: number(a) < number(b), EqualTo_int32=lambda a, b: number(a) == number(b),
                         GreaterThan_int32=lambda a, b: number(a) > number(b), **extra)
    values['Localize'] = lambda key: LOC.get(key, key)
    return values


def action(log, name):
    class Property:
        pass
    return name


class Logged(Loose):
    """Un objeto cuyas acciones (propiedades sin paréntesis, como en la GUI) quedan registradas."""

    def __init__(self, log, **values):
        super().__init__(**values)
        self.__dict__['log'] = log

    def act(self, name):
        self.log.append(name)


class Province(Loose):
    pass


PROVINCE = Province(RebuildGreatDistrict=lambda who: 'x')


def btype(name, level=1, description='', effects=''):
    """Un BuildingType o DistrictType: su nombre depende de la provincia (CalcTriggeredNameNoTooltip)."""
    return Loose(CalcTriggeredNameNoTooltip=lambda province: name, GetLevel=level, GetDescription=description,
                 GetEffectDescriptionAtProvinceWithoutNeedsOrMarketEffect=lambda who, province: effects,
                 GetGameplayDescription=f'Descripción de {name}')


def potential_item(name, cost='100', can=True, queue=True, prestige=None):
    return Loose(GetBuilding=btype(name, description='Un patio', effects='Guarnición +50'), HasCost=True,
                 HasPrestigeCost=prestige is not None, HasPietyCost=False, GetGoldCost=lambda who: Obj(GetValue=cost),
                 GetPrestigeCost=lambda who: Obj(GetValue=prestige, GetFixedPointValue=50),
                 CanAffordCost=lambda who: True, GetConstructionTime=Obj(GetValue='2 años'), IsRecommendedConstruction=False)


def potential(log, name='Patio de armas', cost='100', can=True, queue=True, prestige=None, district=False):
    """GUIPotentialBuildingItem o GUIPotentialDistrictItem: Queue construye o encola según CanConstruct/CanQueue."""
    class Item(Loose):
        @property
        def Queue(self):
            log.append(f'queue {name}')
    return Item(AccessAsPotentialItem=potential_item(name, cost, can, queue, prestige), CanConstruct=can, CanQueue=queue,
                GetTooltip=lambda who: f'Tooltip de {name}', GetDistrictType=btype(name), IsSponsorConstructionVisible=False)


def building_item(log, state, name=''):
    class Item(Loose):
        @property
        def OnClick(self):
            log.append(f'open {name or state}')
    values = dict(HasBuilding=state in ('built', 'disabled'), IsInQueue=state == 'queued', IsConstructing=state == 'building',
                  IsBuildingDisabled=state == 'disabled', CanUpgradeImmediately=state == 'built',
                  CanConstructAnyBuildingImmediately=state == 'empty', IsBuildingButtonEnabled=True,
                  IsRecommendedConstruction=False, IsPrimaryBuilding=False, GetTooltip=f'Tooltip de {name or state}')
    if state in ('built', 'disabled'):
        values['GetCurrentOrConstrucingBuilding'] = Loose(GetNameNoTooltip=name)
    return Item(**values)


def level(log, name, selected=False):
    class Level(Loose):
        @property
        def OnClick(self):
            log.append(f'level {name}')
    return Level(IsSelected=selected, GetTooltip=lambda who: name)


def build_track(log):
    class Track(Loose):
        @property
        def OnClick(self):
            log.append('construct')

        @property
        def Cancel(self):
            log.append('cancel')

        @property
        def GoBack(self):
            log.append('back')

        @property
        def Replace(self):
            log.append('replace')

        @property
        def OnNextBuildingClick(self):
            log.append('next')
    mansions = btype('Mansiones', 2, 'Casas de campo', 'Impuesto +1')
    patio = btype('Patio de armas', 1, 'Un patio', 'Guarnición +50')
    cost = breakdown('120 de oro', sub_value('Base', '100'), sub_value('Impuestos', '20'))
    return Track(HasCurrentBuilding=True, GetCurrentBuilding=patio, GetNextBuilding=mansions, HasNextBuilding=True,
                 GetSelectedBuilding=mansions, IsCurrentBuildingSelected=False, IsNextBuildingSelected=True,
                 GetPreLevelItems=[], GetPostLevelItems=[level(log, 'Torreones, nivel 3')],
                 GetCurrentBuildingTooltip=lambda who: 'Tooltip del patio', GetNextBuildingTooltip=lambda who: 'Tooltip de la mejora',
                 HasSelectedCost=True, GetSelectedCost=lambda who: cost, HasSelectedPrestigeCost=False, HasSelectedPietyCost=False,
                 GetSelectedPrestigeCost=breakdown(''), GetSelectedPietyCost=breakdown(''), GetNextPrestigeCost=breakdown(''),
                 GetNextPietyCost=breakdown(''), GetSelectedConstructionTime=breakdown('1 año'),
                 CanAffordSelectedCost=lambda who: True, CanConstructSelectedBuilding=True, IsConstructing=False,
                 CanShowCancel=False, CanCancel=False, CanReplace=False, HasNextGoldCost=True, GetNextGoldCost=lambda who: cost,
                 HasNextPrestigeCost=False, HasNextPietyCost=False, GetNextConstructionTime=breakdown('1 año'),
                 CanAffordNextCost=lambda who: True, CanConstructNextBuilding=True, CanQueueNextBuilding=True,
                 IsUpgradingWithGreatProject=False, IsGreatBuildingRuined=False, IsSponsorConstructionVisible=False,
                 UpgradesViaGreatProject=False, GetSelectedBuildingBlockReasons='', GetConstructTimeLeft='',
                 GetCancelTooltip='No se puede', GetReplaceTooltip='Reemplazar', GetRebuildConstructionTime='')


class View(Loose):
    """La subventana: los estados (IsSelecting…) deciden qué categoría de la hoja existe."""

    def __init__(self, log, **values):
        super().__init__(**values)
        self.__dict__['log'] = log

    @property
    def CloseTracksView(self):
        self.log.append('close')

    @property
    def ReturnToDistrictView(self):
        self.log.append('return')

    @property
    def OnReplaceDistrict(self):
        self.log.append('replace district')


def district_view(log, **states):
    values = dict(IsBuildingTracksViewShown=True, IsSelectingNewDistrict=False, IsReplacingDistrict=False,
                  IsSelectingNewBuilding=False, IsReplacingBuilding=False, IsSelectingConstruction=False,
                  IsViewingNewDistrict=False, GetProvince=PROVINCE, GetViewedDistrictType=btype('Distrito agrícola'),
                  CalcNumOccupiedBuildSlots=2, EstimateTotalNumAvailableBuildSlots=3, CanReplaceDistrict=False,
                  GetBuildingItems=[building_item(log, 'built', 'Granjas')],
                  GetNonPrimaryBuildingItems=[building_item(log, 'built', 'Molino'), building_item(log, 'building'),
                                              building_item(log, 'empty')],
                  GetTracksViewLabel='Construir', GetTracksViewPrompt='Elige uno',
                  GetPotentialDistricts=[potential(log, 'Distrito minero', '300'), potential(log, 'Puerto', '500', can=False)],
                  GetPotentialBuildings=[potential(log), potential(log, 'Mansiones', '250', can=False, queue=False, prestige='30')],
                  GetLockedBuildings=[potential(log, 'Universidad')], GetTrack=build_track(log))
    values.update(states)
    return View(log, **values)


CONTEXTS = {'HoldingView.GetPotentialBuildings': 'GUIPotentialBuildingItem', 'HoldingView.GetLockedBuildings': 'GUIPotentialBuildingItem',
            'HoldingView.GetPotentialDistricts': 'GUIPotentialDistrictItem',
            "DataModelFirst(HoldingView.GetBuildingItems, '(int32)1')": 'GUIBuildingItem',
            'HoldingView.GetNonPrimaryBuildingItems': 'GUIBuildingItem',
            'HoldingView.GetTrack.GetPreLevelItems': 'BuildingLevelItem', 'HoldingView.GetTrack.GetPostLevelItems': 'BuildingLevelItem',
            'ValueBreakdown.GetSubValues': 'ValueBreakdown',
            **{f'HoldingView.GetTrack.{name}.GetSubValues': 'ValueBreakdown'
               for name in ('GetSelectedCost(GetPlayer.Self)', 'GetSelectedPrestigeCost', 'GetSelectedPietyCost',
                            'GetSelectedConstructionTime', 'GetNextGoldCost(GetPlayer.Self)', 'GetNextPrestigeCost',
                            'GetNextPietyCost', 'GetNextConstructionTime')}}


class DistrictSheetTests(unittest.TestCase):
    """0.9.0 (prueba del jugador del 5 de diciembre de 2026): la construcción vuelve en la subventana de distritos."""

    def make(self, **states):
        self.log = []
        self.view = district_view(self.log, **states)
        self.h = harness(self, cb, CONTEXTS, {'HoldingView.GetTrack': 'GUITrackItem'},
                         **env(self, self.view, self.log, GetPlayer=Loose(GetPrestige=100, GetPiety=0),
                               DataModelFirst=lambda model, n: list(model)[:number(n)]))
        with_toggle(self.h)
        self.h.e.values['aac_cb_open'] = 'yes'
        self.h.claim()
        self.assertEqual(self.h.e.values['aac_campaign_focus'], 'county_building')
        return self.h

    def test_district_lists_its_buildings_and_opens_them(self):
        h = self.make()
        self.assertEqual(h.speak(), 'Distrito agrícola. Casillas de edificio ocupadas: 2 de 3.')
        self.assertEqual([h.speak('_down') for _ in range(5)], [
            'Edificio principal: Granjas, se puede mejorar ya. Intro: abrir.',
            'Casilla 1: Molino, se puede mejorar ya. Intro: abrir.',
            'Casilla 2: en construcción. Intro: abrir.',
            'Casilla 3: casilla vacía, se puede construir ya. Intro: elegir un edificio.',
            'Cerrar la construcción. Intro: cerrar.'])
        h.press('confirm')
        self.assertEqual(self.log, ['close'])
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log[-1], 'open empty')

    def test_new_district_builds_or_queues_with_ctrl_enter(self):
        h = self.make(IsSelectingNewDistrict=True, IsViewingNewDistrict=True)
        self.assertEqual(h.speak(), 'Distritos posibles. Construir. Elige uno.')
        self.assertEqual(h.speak('_down'), 'Distrito minero, coste 300, tiempo 2 años. Ctrl+Intro: construir.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['queue Distrito minero'])
        self.assertEqual(h.announce(), 'Construcción iniciada: Distrito minero.')
        self.assertEqual(h.speak('_down'), 'Puerto, coste 500, tiempo 2 años. Ctrl+Intro: poner en cola.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'queue Puerto')
        self.assertEqual(h.announce(), 'Obra en cola: Puerto.')

    def test_the_confirmation_survives_the_view_change_after_queueing(self):
        # El juego aplica Queue después del onclick y vuelve a la vista del distrito: el salto de categoría que provoca
        # ese cambio no debe tapar la confirmación.
        h = self.make(IsSelectingNewDistrict=True, IsViewingNewDistrict=True)
        h.speak()
        h.speak('_down')
        h.press('_ctrl_return', IsCtrlDown=True)
        announcer = next(b for b in h.hud.children if b.get('name') == 'aac_cb_announcer')
        h.step(announcer)
        said = h.decode(h.e.values[h.sheet.outbox])
        h.e.values[h.sheet.outbox] = ''
        h.step(announcer)
        self.assertEqual(said.speech, 'Construcción iniciada: Distrito minero.')
        self.view.IsSelectingNewDistrict = False
        self.view.IsViewingNewDistrict = False
        h.settle()
        jump = h.publish()
        self.assertEqual(jump.speech, 'Distrito. Distrito agrícola. Casillas de edificio ocupadas: 2 de 3.')
        # La compañera dice el salto detrás de la confirmación (sale 0,2–0,4 s después) en vez de cortarla.
        self.assertTrue(follows_confirmation((said.surface, said.notice, 10.0), jump, 10.4))
        self.assertFalse(follows_confirmation((said.surface, said.notice, 10.0), jump, 12.0))
        self.assertFalse(follows_confirmation((jump.surface, jump.notice, 10.0), jump, 10.4))

    def test_the_sheet_does_not_open_while_the_construction_view_is_hidden(self):
        # La subventana se crea con holding_view aunque esté oculta: su latido no debe abrir la hoja.
        self.log = []
        view = district_view(self.log, IsBuildingTracksViewShown=False)
        h = harness(self, cb, CONTEXTS, {'HoldingView.GetTrack': 'GUITrackItem'},
                    **env(self, view, self.log, GetPlayer=Loose(GetPrestige=100, GetPiety=0),
                          DataModelFirst=lambda model, n: list(model)[:number(n)]))
        with_toggle(h)
        beat = parse(main_tab_sheet.beat(cb.SHEET, cb.SHEET.beat_condition)).children[0]
        step = next(s for s in beat.children if s.get('name') == 'aac_cb_beat_step')
        h.execute(step)
        self.assertNotEqual(h.e.values.get('aac_cb_open'), 'yes')
        self.assertNotEqual(h.e.values.get('aac_cb_seen'), 'yes')
        view.IsBuildingTracksViewShown = True
        h.execute(step)
        self.assertEqual(h.e.values.get('aac_cb_open'), 'yes')

    def test_new_building_explains_why_not_and_goes_back(self):
        h = self.make(IsSelectingNewBuilding=True)
        self.assertEqual(h.speak(), 'Edificios posibles. Construir. Elige uno.')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Mansiones, coste 250 y 30 de prestigio, tiempo 2 años. No se puede construir ahora.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertNotIn('queue Mansiones', self.log)
        self.assertEqual(h.announce(), 'Tooltip de Mansiones.')
        self.assertEqual(h.speak('_down'), 'Universidad, aún no disponible.')
        self.assertEqual(h.speak('_down'), 'Volver al distrito. Intro: volver.')
        h.press('confirm')
        self.assertEqual(self.log[-1], 'return')

    def test_track_reads_levels_costs_and_builds(self):
        h = self.make(IsSelectingConstruction=True)
        # La hoja abre en el distrito; Av Pág pasa al edificio elegido.
        h.speak()
        self.assertEqual(h.speak('zoom_in'), 'Edificio. Mansiones, nivel 2.')
        texts = ' | '.join(t for t in (h.speak('_down') for _ in range(14)) if t)
        for expected in ('Torreones, nivel 3. Intro: elegirlo', 'Edificio actual: Patio de armas, nivel 1. Intro: elegirlo',
                         'Siguiente nivel: Mansiones, nivel 2, seleccionado', 'Casas de campo', 'Impuesto +1',
                         'Coste del siguiente nivel: 120 de oro', 'Mejorar a Mansiones. Ctrl+Intro'):
            self.assertIn(expected, texts)
        h.e.values['aac_cb_cursor'] = 'construct'
        h.e.values['aac_cb_sig'] = ''
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['construct'])
        self.assertEqual(h.announce(), 'Construcción iniciada: Mansiones.')

    def test_cancel_and_block_reasons_only_where_the_window_shows_them(self):
        """Run f3092a33: «Cancelar la construcción» sin obra y «Ya se ha construido» con el edificio actual elegido."""
        h = self.make(IsSelectingConstruction=True)
        track = self.view.GetTrack
        track.CanShowCancel = track.CanCancel = True
        track.CanConstructSelectedBuilding = False
        track.GetSelectedBuildingBlockReasons = 'Ya se ha construido'
        h.speak()
        h.speak('zoom_in')
        texts = ' | '.join(t for t in (h.speak('_down') for _ in range(16)) if t)
        self.assertNotIn('Cancelar la construcción', texts)
        self.assertNotIn('No se puede construir ahora', texts)
        track.IsConstructing = True
        h.e.values['aac_cb_cursor'] = 'selected'
        texts = ' | '.join(t for t in (h.speak('_down') for _ in range(16)) if t)
        self.assertIn('Cancelar la construcción. Ctrl+Intro: cancelar', texts)

    def test_choosing_a_building_jumps_to_its_category(self):
        h = self.make()
        self.assertEqual(h.speak(), 'Distrito agrícola. Casillas de edificio ocupadas: 2 de 3.')
        self.view.IsSelectingConstruction = True
        h.settle()
        self.assertEqual(h.speak(), 'Edificio. Mansiones, nivel 2.')


class TypeTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetHoldingTypeItems': 'HoldingTypeItem'}

    def setUp(self):
        self.log = []
        log = self.log

        class Kind(Loose):
            @property
            def OnClick(self):
                log.append(f'build {self.name}')
        kinds = [Kind(name='Castillo', GetHoldingType=Loose(GetName='Castillo'), CanConstructDistrict=True, IsValidForPlayer=True,
                      GetTooltip=lambda who: 'Un castillo'),
                 Kind(name='Templo', GetHoldingType=Loose(GetName='Templo'), CanConstructDistrict=False, IsValidForPlayer=False,
                      GetTooltip=lambda who: 'Tipo erróneo')]
        player = Loose()
        view = Loose(GetHoldingTypeItems=kinds, GetHolder=player)
        self.h = harness(self, ht, self.CONTEXTS, **env(self, view, self.log, GetPlayer=player))
        self.h.e.values['aac_hy_open'] = 'yes'

    def test_types_build_with_ctrl_enter_and_explain_why_not(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Castillo. Ctrl+Intro: construir. 1 de 2.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['build Castillo'])
        self.assertEqual(h.announce(), 'Construyendo la posesión: Castillo.')
        self.assertEqual(h.speak('_down'), 'Templo. No disponible: tipo erróneo para tu gobierno.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tipo erróneo')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['build Castillo'])
        self.assertEqual(h.announce(), 'Tipo erróneo.')


class CrashRegressionTests(unittest.TestCase):
    def test_no_action_is_called_on_the_temporary_result_of_a_promote_function(self):
        """Run del 16 de octubre: Intro sobre el edificio principal (HoldingView.GetGUIHoldingBuilding.OnClick) cerró el juego."""
        import re
        import county_sheet
        for sheet in (county_sheet.SHEET, ht.SHEET):
            text = sheet.window_widgets('x')
            actions = re.findall(r'onclick = "\[([^\]]*)\]"', text)
            bad = sorted({a for a in actions if re.match(r'HoldingView\.(GetGUI\w+|GetTrack)\.', a)})
            self.assertEqual(bad, [], sheet.window)


class WindowTests(unittest.TestCase):
    def test_the_combined_window_audits_and_keeps_the_registered_adaptations(self):
        text = county_view.window(GAME, 'combined-test', BINDINGS)['gui/window_county_view.gui']
        for marker in ('aac_province_view', 'aac_county_sheet', 'aac_holding_type_sheet', "aac_co_open", 'aac_hy_beat'):
            self.assertIn(marker, text)
        self.assertIn('aac_county_building_sheet', text)   # 0.9.0: dentro de la subventana district_view
        # 0.9.0: el latido de la construcción solo marca la hoja abierta si la subventana se ve.
        self.assertIn(main_tab_sheet.beat(cb.SHEET, cb.SHOWN), text)


if __name__ == '__main__':
    unittest.main()
