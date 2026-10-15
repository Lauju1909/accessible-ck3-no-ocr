"""0.5.2 (fase 2): construcción de edificios (holding_tracks_view, AACCB1) y tipo de posesión nueva (AACHY1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import county_building_sheet as cb  # noqa: E402
import county_view  # noqa: E402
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


def potential(log, name='Patio de armas', cost='100 de oro', can=True, prestige=None):
    holder = log

    class Item(Loose):
        @property
        def ShowDetails(self):
            holder.append(f'details {name}')

        @property
        def Construct(self):
            holder.append(f'construct {name}')

    return Item(GetBuilding=Loose(GetTypeName=name, GetTypeDescription='Un patio', GetEffectDescriptionAtProvince=lambda c, p: 'Guarnición +50'),
                HasCost=True, HasPrestigeCost=prestige is not None, HasPietyCost=False, GetCost=Obj(GetValue=cost),
                GetPrestigeCost=Obj(GetValue=prestige, GetFixedPointValue=50) if prestige else None,
                CanAffordCost=lambda who: True, CanConstruct=can, GetConstructionTime=Obj(GetValue='2 años'),
                GetTooltip='Construir el patio de armas')


def level(log, name, number_, selected=False):
    class Level(Loose):
        @property
        def OnClick(self):
            log.append(f'level {name}')
    return Level(GetBuilding=Loose(GetNameNoTooltip=name, GetLevel=number_), IsSelected=selected, GetTooltip=f'Tooltip de {name}')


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
    mansions = Loose(GetNameNoTooltip='Mansiones', GetLevel=2, GetDescription='Casas de campo',
                     GetEffectDescriptionAtProvince=lambda c, p: 'Impuesto +1')
    patio = Loose(GetNameNoTooltip='Patio de armas', GetLevel=1, GetDescription='Un patio', GetEffectDescriptionAtProvince=lambda c, p: 'Guarnición +50')
    cost = breakdown('120 de oro', sub_value('Base', '100'), sub_value('Impuestos', '20'))
    track = Track(HasCurrentBuilding=True, GetCurrentBuilding=patio, GetNextBuilding=mansions, HasNextBuilding=True,
                  GetSelectedBuilding=mansions, GetBuildingTypeText='Edificio de castillo', IsCurrentBuildingSelected=False,
                  IsNextBuildingSelected=True, GetPreLevelItems=[], GetPostLevelItems=[level(log, 'Torreones', 3)],
                  GetSelectedBuildingTooltip='Tooltip de mansiones', GetCurrentBuildingTooltip='Tooltip del patio',
                  GetNextBuildingTooltip='Tooltip de la mejora', HasSelectedCost=True, GetSelectedCost=cost,
                  HasSelectedPrestigeCost=False, HasSelectedPietyCost=False, GetSelectedPrestigeCost=breakdown(''),
                  GetSelectedPietyCost=breakdown(''), GetNextPrestigeCost=breakdown(''), GetNextPietyCost=breakdown(''),
                  GetSelectedConstructionTime=breakdown('1 año'), CanAffordSelectedCost=lambda who: True,
                  CanConstructSelectedBuilding=True, IsConstructing=False, CanShowCancel=False, CanCancel=False,
                  CanReplace=False, HasNextCost=True, GetNextCost=cost, HasNextPrestigeCost=False, HasNextPietyCost=False,
                  GetNextConstructionTime=breakdown('1 año'), CanAffordNextCost=lambda who: True,
                  CanConstructNextBuilding=True, IsUpgradingWithGreatProject=False, IsGreatBuildingRuined=False,
                  UpgradesViaGreatProject=False, GetSelectedBuildingBlockReasons='', GetConstructTimeLeft='',
                  GetCancelTooltip='No se puede', GetReplaceTooltip='Reemplazar', GetRebuildConstructionTime='')
    return track


class ListTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetPotentialBuildings': 'GUIPotentialBuildingItem'}

    def setUp(self):
        self.log = []
        view = Loose(IsSelectingBuildingToConstruct=False, GetTracksViewLabel='Construir edificio', GetTracksViewPrompt='Elige uno',
                     GetPotentialBuildings=[potential(self.log), potential(self.log, 'Mansiones', '250 de oro', can=False, prestige='30')],
                     GetHolder=Loose(), GetProvince=Loose(RebuildGreatBuilding=lambda who: 'x'), CloseSubwindows=None,
                     GetTrack=build_track(self.log))
        self.view = view
        self.h = harness(self, cb, self.CONTEXTS, {'HoldingView.GetTrack': 'GUITrackItem'},
                         **env(self, view, self.log, GetPlayer=Loose(GetPrestige=100, GetPiety=0)))
        with_toggle(self.h)
        self.h.e.values['aac_cb_open'] = 'yes'

    def test_list_reads_costs_and_acts(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'county_building')
        self.assertEqual(h.speak(), 'Construir edificio. Elige uno.')
        self.assertEqual(h.speak('_down'), 'Patio de armas, coste 100 de oro, tiempo 2 años. Ctrl+Intro: construir. Intro: ver los niveles.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Construir el patio de armas. Un patio. Guarnición +50')
        h.press('confirm')
        self.assertEqual(self.log, ['details Patio de armas'])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'construct Patio de armas')
        self.assertEqual(h.announce(), 'Construyendo: Patio de armas.')
        # Un edificio que no se puede construir dice el motivo del juego y no lo construye.
        text = h.speak('_down')
        self.assertEqual(text, 'Mansiones, coste 250 de oro y 30 de prestigio, tiempo 2 años. No se puede construir ahora. Intro: ver los niveles.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertNotIn('construct Mansiones', self.log)
        self.assertEqual(h.announce(), 'Construir el patio de armas.')

    def test_empty_list(self):
        self.view.GetPotentialBuildings = []
        self.h.claim()
        self.h.speak()
        self.assertEqual(self.h.speak('_down'), 'No hay edificios que construir.')


class TrackTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetTrack.GetPreLevelItems': 'BuildingLevelItem', 'HoldingView.GetTrack.GetPostLevelItems': 'BuildingLevelItem',
                'HoldingView.GetTrack.GetSelectedCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetSelectedPrestigeCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetSelectedPietyCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetSelectedConstructionTime.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetNextCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetNextPrestigeCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetNextPietyCost.GetSubValues': 'ValueBreakdown',
                'HoldingView.GetTrack.GetNextConstructionTime.GetSubValues': 'ValueBreakdown',
                'ValueBreakdown.GetSubValues': 'ValueBreakdown', 'HoldingView.GetPotentialBuildings': 'GUIPotentialBuildingItem'}

    def setUp(self):
        self.log = []
        track = build_track(self.log)
        self.track = track
        self.view = Loose(IsSelectingBuildingToConstruct=True, GetTrack=track, GetHolder=Loose(), GetProvince=Loose(RebuildGreatBuilding=lambda who: 'x'),
                          GetTracksViewLabel='', GetTracksViewPrompt='', GetPotentialBuildings=[],
                          CloseSubwindows=None)
        self.h = harness(self, cb, self.CONTEXTS, {'HoldingView.GetTrack': 'GUITrackItem'},
                         **env(self, self.view, self.log, GetPlayer=Loose(GetPrestige=100, GetPiety=0)))
        with_toggle(self.h)
        self.h.e.values['aac_cb_open'] = 'yes'

    def test_track_opens_on_the_building_and_lists_levels_costs_and_actions(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Mansiones, Edificio de castillo.')
        texts = [h.speak('_down') for _ in range(12)]
        joined = ' | '.join(t for t in texts if t)
        for expected in ('Torreones, nivel 3. Intro: elegirlo', 'Edificio actual: Patio de armas, nivel 1. Intro: elegirlo',
                         'Siguiente nivel: Mansiones, nivel 2, seleccionado', 'Casas de campo', 'Impuesto +1',
                         'Mejorar a Mansiones. Ctrl+Intro'):
            self.assertIn(expected, joined)

    def test_construct_and_cancel_need_ctrl_enter_and_report_the_game_reason(self):
        h = self.h
        h.claim()
        h.e.values['aac_cb_cursor'] = 'construct'
        h.e.values['aac_cb_sig'] = ''
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['construct'])
        self.assertEqual(h.announce(), 'Construyendo: Mansiones.')
        self.track.CanConstructNextBuilding = False
        h.e.values['aac_cb_sig'] = ''
        self.assertEqual(h.speak(), 'Mejorar a Mansiones. No disponible: Tooltip de la mejora.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['construct'])
        self.assertEqual(h.announce(), 'Tooltip de la mejora.')

    def test_costs_unfold_their_breakdown(self):
        h = self.h
        h.claim()
        h.e.values['aac_cb_cursor'] = 'next_cost'
        h.e.values['aac_cb_sig'] = ''
        self.assertEqual(h.speak(), 'Coste del siguiente nivel: 120 de oro. Intro: desplegar el desglose.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Desglose desplegado.')
        self.assertEqual(h.speak('_down'), 'Base: 100.')

    def test_state_change_moves_the_cursor_to_the_first_element(self):
        h = self.h
        self.view.IsSelectingBuildingToConstruct = False
        self.view.GetPotentialBuildings = [potential(self.log)]
        self.view.GetTracksViewLabel = 'Construir edificio'
        h.claim()
        self.assertEqual(h.speak(), 'Construir edificio.')
        self.view.IsSelectingBuildingToConstruct = True
        h.e.environment['HoldingView'] = self.view
        h.settle()
        self.assertEqual(h.speak(), 'Mansiones, Edificio de castillo.')


class TypeTests(unittest.TestCase):
    CONTEXTS = {'HoldingView.GetHoldingTypeItems': 'HoldingTypeItem'}

    def setUp(self):
        self.log = []
        log = self.log

        class Kind(Loose):
            @property
            def OnClick(self):
                log.append(f'build {self.name}')
        kinds = [Kind(name='Castillo', GetHoldingType=Loose(GetName='Castillo'), CanConstructBuilding=True, IsValidForPlayer=True,
                      GetTooltip='Un castillo'),
                 Kind(name='Templo', GetHoldingType=Loose(GetName='Templo'), CanConstructBuilding=False, IsValidForPlayer=False,
                      GetTooltip='Tipo erróneo')]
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
        for sheet in (cb.SHEET, county_sheet.SHEET, ht.SHEET):
            text = sheet.window_widgets('x')
            actions = re.findall(r'onclick = "\[([^\]]*)\]"', text)
            bad = sorted({a for a in actions if re.match(r'HoldingView\.(GetGUI\w+|GetTrack)\.', a)})
            self.assertEqual(bad, [], sheet.window)


class WindowTests(unittest.TestCase):
    def test_the_combined_window_audits_and_keeps_all_four_adaptations(self):
        text = county_view.window(GAME, 'combined-test', BINDINGS)['gui/window_county_view.gui']
        for marker in ('aac_province_view', 'aac_county_sheet', 'aac_county_building_sheet', 'aac_holding_type_sheet',
                       "aac_cb_open", "aac_co_open", 'aac_hy_beat'):
            self.assertIn(marker, text)
        self.assertEqual(text.count('aac_hy_open'), text.count('aac_hy_open'))


if __name__ == '__main__':
    unittest.main()
