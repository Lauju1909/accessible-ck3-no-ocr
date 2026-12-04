"""0.7.15: Actividades (F9, AACAL1), detalle de celebrar (AACAH1) e invitación (AACAI1)."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
from generation_cache import generate  # noqa: E402
import activity_host_sheet as ah  # noqa: E402
import activity_invite_sheet as ai  # noqa: E402
import activity_list_sheet as al  # noqa: E402
import activity_planner_sheet as pn  # noqa: E402
from gui_source import parse  # noqa: E402
import activity_window  # noqa: E402
import campaign_sheets  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import LOC, environment, harness, person, player, with_toggle  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
TEXTS = {'ACTIVITY_LIST': 'Actividades',
         'ACTIVITY_LIST_NO_ONGOING_ACTIVITY': 'No tienes actividades en curso. Puedes celebrar o unirte a una actividad',
         'ACTIVITY_LIST_NOTIFY_ME_ABOUT_TOURNAMENTS': 'Notificar cuando puedas unirte a torneos',
         'ACTIVITY_LIST_NOTIFY_ME_ABOUT_DEBATES': 'Notificar cuando puedas unirte a debates',
         'ACTIVITY_LIST_DETAIL_TOGGLE_SHOULD_NOTIFY_CAN_HOST': 'Notificar cuando esta actividad esté disponible',
         'ACTIVITY_TIMELINE_START': 'Planificación', 'ACTIVITY_TIMELINE_CONCLUSION': 'Conclusión',
         'ACTIVITY_PLANNER_QUIT': 'Dejar de planificar la actividad', 'CONFIRM': 'Confirmar'}


def localize(key):
    return {**LOC, **TEXTS}.get(key, key)


class Kind(Obj):
    """ActivityType con sus casillas de notificación."""

    def __getattr__(self, name):
        if name == 'ToggleShouldNotifyCanJoinOpenActivity':
            self.ShouldNotifyCanJoinOpenActivity = not self.ShouldNotifyCanJoinOpenActivity
            return None
        if name == 'ToggleShouldNotifyCanHost':
            self.ShouldNotifyCanHost = not self.ShouldNotifyCanHost
            return None
        raise AttributeError(name)


def kind(name, cost, plannable=False, always=True):
    return Kind(GetNameNoTooltip=name, GetKey=name, CanPlanActivity=lambda who: plannable, CanAlwaysPlan=always,
                GetUiPredictedCost=lambda who: f'{cost} de oro',
                GetCanPlanActivityTooltip=lambda who: '' if plannable else f'Necesitas {cost} de oro',
                GetLocalizedText=lambda key: {'selection_tooltip': f'Resumen de {name}', 'predicted_cost': 'Depende de las opciones',
                                              'host_an_a': 'un'}.get(key, key),
                ShouldNotifyCanJoinOpenActivity=False, ShouldNotifyCanHost=False, Self=name,
                GetDescription=f'Descripción de {name}', GetHostDescription=lambda who: 'Ganas prestigio',
                CalcCooldownDays=lambda who: 0, IsOpenInvite=False, IsSingleLocation=True, HasSpecialOptionCategory=True)


def item(activity_type):
    return Obj(GetType=activity_type, GetActivity=Obj(IsValid=False), IsOngoing=False)


class ListTests(unittest.TestCase):
    CONTEXTS = {'ActivityListWindow.GetActivityGroupItems': 'ActivityGroupItem', 'ActivityGroupItem.GetActivities': 'ActivityItem'}
    DATACONTEXTS = {'GetPlayer.GetInvolvedActivity': 'Activity', "GetActivityType('activity_tournament')": 'ActivityType',
                    "GetActivityType('activity_debate')": 'ActivityType'}

    def setUp(self):
        self.log, self.shown = [], set()
        self.tournament = kind('Gran torneo', 395)
        items = [item(kind('Gran gira', 305)), item(self.tournament), item(kind('Gran boda', 300, always=False)),
                 item(kind('Festín', 135))]
        groups = [Obj(GetGroupTitle='Actividades', GetActivities=[]),
                  Obj(GetGroupTitle='Actividades no disponibles (4)', GetActivities=items)]
        situation = Obj(GetParticipantGroupByCharacter=lambda who: Obj(IsValid=False))
        types = {'activity_tournament': self.tournament, 'activity_debate': kind('Debate', 0)}
        env = environment(('activity_list_window',), [], Localize=localize,
                          GetPlayer=player(GetInvolvedActivity=Obj(IsValid=False), IsTraveling=False, Self='yo'))
        self.h = harness(self, al, self.CONTEXTS, self.DATACONTEXTS, ActivityListWindow=Obj(GetActivityGroupItems=groups),
                         IsDataModelEmpty=lambda model: not model, ObjectsEqual=lambda a, b: a == b,
                         HasDlcFeature=lambda key: True, GetSituation=lambda key: situation,
                         GetActivityType=lambda key: types[key],
                         IsGameViewDataShown=lambda view, data: (view, data) in self.shown,
                         ToggleGameViewData=self.toggle, **env)
        with_toggle(self.h)

    def toggle(self, view, data):
        self.log.append((view, data))
        self.shown ^= {(view, data)}

    def test_reads_in_window_order_with_costs_and_states(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'No tienes actividades en curso. Puedes celebrar o unirte a una actividad.')
        self.assertEqual([h.speak('_down') for _ in range(6)],
                         ['Actividades no disponibles (4).', 'Gran gira, coste medio: 305 de oro, no disponible.',
                          'Gran torneo, coste medio: 395 de oro, no disponible.',
                          'Gran boda, coste medio: 300 de oro, no se puede planificar.',
                          'Festín, coste medio: 135 de oro, no disponible.',
                          'Notificar cuando puedas unirte a torneos: sin marcar.'])

    def test_intro_toggles_the_detail_and_shift_v_reads_the_tooltip(self):
        h = self.h
        h.claim()
        h.press('_down')
        h.press('_down')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Gran gira. Necesitas 305 de oro. Resumen de Gran gira')
        h.press('confirm')
        self.assertEqual(self.log, [('activity_list_detail_host_window', 'Gran gira')])
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Gran gira, coste medio: 305 de oro, no disponible, seleccionada.')

    def test_groups_fold_and_checkbox_toggles(self):
        h = self.h
        h.claim()
        h.press('_down')
        h.publish()
        self.assertEqual(h.speak('confirm'), 'Plegado.')
        self.assertEqual(h.speak('_down'), 'Notificar cuando puedas unirte a torneos: sin marcar.')
        h.press('confirm')
        self.assertTrue(self.tournament.ShouldNotifyCanJoinOpenActivity)
        self.assertEqual(h.announce(), 'Marcada.')

    def test_current_activity_is_read_with_phase_state_and_travel(self):
        h = self.h
        me = h.e.environment['GetPlayer']
        activity = Obj(IsValid=True, GetHost=Obj(Self='otro'), GetName='Festín de Murchad', GetShortName='festín',
                       GetCurrentPhase=Obj(GetPhase=Obj(GetName='Banquete')),
                       GetInvolvementText=lambda who, where: 'el festín')
        me.GetInvolvedActivity, me.IsTraveling = activity, True
        me.GetActivityStateText = lambda kind: 'Viajando'
        me.GetTravelPlan = Obj(GetData=Obj(GetNextDestinationProgress=0.4))
        h.claim()
        self.assertEqual(h.speak(), 'Estás asistiendo a Festín de Murchad.')
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Fase actual: Banquete.', 'Estado actual: Viajando.', 'Viaje: 40 %.'])


class HostTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.kind = kind('Festín', 135)
        log = self.log

        class View(Obj):
            @property
            def Confirm(self):
                log.append('confirm')
        self.view = View(GetType=self.kind, HasRequirements=True, GetRequirementsDescription='Ser adulto', HasCost=True,
                         GetCostDescription='135 de oro', CanConfirm=False, GetConfirmTooltip='Necesitas 135 de oro')
        self.h = harness(self, ah, {}, {'ActivityListDetailHostView.GetType': 'ActivityType'},
                         ActivityListDetailHostView=self.view, ActivityTypeHasCooldown=lambda t: False,
                         GetTimeDifferenceWithDays=lambda d: f'{d} días', **environment((), [], Localize=localize))
        self.h.e.values['aac_ah_open'] = 'yes'

    def test_reads_the_detail_and_ctrl_intro_plans(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Celebra un Festín.')
        self.assertEqual([h.speak('_down') for _ in range(6)],
                         ['Descripción de Festín.', 'Efectos: Recompensas previstas por celebrar la actividad de Festín: Ganas prestigio.',
                          'Requisitos: Ser adulto.', '135 de oro.',
                          'Planificar Festín. No disponible. Necesitas 135 de oro.',
                          'Notificar cuando esta actividad esté disponible: sin marcar.'])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual((self.log, h.announce()), ([], 'No se puede planificar. Necesitas 135 de oro.'))
        self.view.CanConfirm = True
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['confirm'])
        h.press('confirm')
        self.assertTrue(self.kind.ShouldNotifyCanHost)


class Activity(Obj):
    def __getattr__(self, name):
        if name == 'DeclineInvite':
            self.log.append('decline')
            return None
        raise AttributeError(name)


class InviteTests(unittest.TestCase):
    def setUp(self):
        self.log, self.opened = [], []
        log = self.log
        host = person('Murchad', 7, GetOpinionOf=lambda who: 12)
        phases = [Obj(GetPhase=Obj(GetName=n, GetDescription=lambda a, n=n: f'Descripción de {n}'), Self=i)
                  for i, n in enumerate(('Banquete', 'Brindis'))]
        self.activity = Activity(IsValid=True, GetID=3, GetHost=host, GetNameNoTooltip='Festín de Murchad',
                                 GetShortNameNoTooltip='festín', GetPlannedPhases=phases, GetCurrentPhaseIndex=0,
                                 GetPhaseIndexOf=lambda p: p, GetCurrentPhase=Obj(GetLocation=Obj(GetBaronyNameExplicitly='Ailech')),
                                 GetGuestDescription=lambda who: 'Ganas opinión', IsSpecialGuest=lambda who: False,
                                 GetType=kind('Festín', 0), Self='festín', log=self.log)

        class View(Obj):
            @property
            def Confirm(self):
                log.append('join')
        view = View(GetActivity=self.activity, GetInvitationText='Ven a mi festín.', GetEstimatedTravelTime=4,
                    GetLatestDepartureDate=Obj(GetTimeToDate='10 días'))
        self.h = harness(self, ai, {'ActivityListDetailJoinView.GetActivity.GetPlannedPhases': 'PlannedActivityPhase'},
                         {'ActivityListDetailJoinView.GetActivity': 'Activity'},
                         ActivityListDetailJoinView=view, IsDateAfter=lambda a, b: False, GetCurrentDate=None,
                         GetTimeDifferenceWithDays=lambda d: f'{d} días', **environment((), self.opened, Localize=localize))
        self.h.e.values['aac_ai_open'] = 'yes'

    def test_reads_the_invitation_and_its_buttons_need_ctrl_intro_on_their_row(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Invitación a Festín de Murchad.')
        self.assertEqual([h.speak('_down') for _ in range(10)],
                         ['Murchad, opinión +12.', 'Ven a mi festín. Firmado, Murchad.', 'Fases de la actividad: Planificación.',
                          'Banquete, en curso.', 'Brindis, próxima.', 'Conclusión.',
                          'Tiene lugar en Ailech. Tiempo de viaje: ~4 días.',
                          'Efectos: Te unes a Festín de Murchad en Ailech. Ganas opinión.',
                          'Tienes que partir en 10 días.', 'Unirse a Festín de Murchad, Control Intro.'])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual((self.log, h.announce()), (['join'], 'Te unes a Festín de Murchad.'))
        self.assertEqual(h.speak('_down'), 'Rechazar invitación, Control Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['join', 'decline'])


class Planner(Obj):
    """ActivityPlanner con sus etapas: el tipo especial y el lugar."""

    def __init__(self, log, **values):
        super().__init__(**values)
        self.__dict__['log'] = log

    def IsPlanningStage(self, name):
        return name == self.stage

    def SelectOption(self, name):
        option = next(o for o in self.GetEditingOption.GetCategory.GetOptions if o.Self == name)
        self.log.append(('select', name))
        self.GetEditingOption.GetOption = option
        self.GetSelectedSpecialOption = option

    def __getattr__(self, name):
        if name in ('Close', 'ProgressPlanningStage'):
            self.log.append(name)
            return None
        raise AttributeError(name)


def option(name, valid=True):
    return Obj(GetName=name, IsValid=lambda who, special: valid, IsShown=lambda who, special: True, Self=name,
               GetIsValidDesc=lambda who, special: '' if valid else 'Necesitas un halcón', GetDescription=f'Texto de {name}')


class PlannerTests(unittest.TestCase):
    CONTEXTS = {'ActiveActivityOption.GetCategory.GetOptions': 'ActivityOption',
                'ActivityPlanner.AccessOptions': 'ActiveActivityOption'}

    def setUp(self):
        self.log = []
        self.hunt, falconry, legend = option('Cacería'), option('Cetrería'), option('Legendaria', valid=False)
        editing = Obj(GetOption=self.hunt, GetCategory=Obj(GetName='Tipo', GetOptions=[self.hunt, falconry, legend]))
        self.planner = Planner(self.log, stage='special_option_category', IsEditingOption=True, GetEditingOption=editing,
                               HasSelectedSpecialOption=True, GetSelectedSpecialOption=self.hunt,
                               GetActivityType=kind('Cacería', 70), CanProgressPlanningStage=True,
                               GetCanProgressPlanningStageTooltip='', AccessOptions=[],
                               AccessAsTravelPlanner=Obj(GetTravelPlanData=Obj(HasNextDestination=False)),
                               GetNumInvitedCharacters=0, AccessCostBreakdown=Obj(GetDescription='70', CanAffordCosts=False),
                               GetTotalEstimatedTravelDays=0, GetSelectedHostIntent=Obj(GetType=Obj(GetName='Relajarse')))
        self.h = harness(self, pn, self.CONTEXTS, {'ActivityPlanner.GetSelectedSpecialOption': 'ActivityOption',
                                                    'ActivityPlanner.GetEditingOption': 'ActiveActivityOption'},
                         ActivityPlanner=self.planner, ObjectsEqual=lambda a, b: getattr(a, 'Self', a) == b, StringIsEmpty=lambda s: not s,
                         **environment((), [], Localize=localize))
        self.h.e.values['aac_pn_open'] = 'yes'

    def test_special_option_stage_reads_cards_and_ctrl_intro_confirms(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Dejar de planificar la actividad.')
        self.assertEqual([h.speak('_down') for _ in range(5)],
                         ['Cacería. Texto de Cacería.', 'Cacería, seleccionada.', 'Cetrería.', 'Legendaria, no disponible.',
                          'Confirmar, Control Intro.'])
        h.press('_up')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Legendaria. Necesitas un halcón. Texto de Legendaria')
        h.press('confirm')
        self.assertEqual((self.log, h.announce()), ([], 'No disponible. Necesitas un halcón.'))
        h.press('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('select', 'Cetrería')])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'ProgressPlanningStage')

    def test_quit_closes_the_planner(self):
        h = self.h
        h.claim()
        h.press('confirm')
        self.assertEqual(self.log, ['Close'])

    def test_map_icons_fill_slots_and_intro_clicks_the_icon(self):
        h, e = self.h, self.h.e
        # Sesión 76832965: en la etapa de lugar no hay opción en edición (nula).
        self.planner.stage, self.planner.IsEditingOption, self.planner.GetEditingOption = 'location', False, None
        self.planner.GetActivityType.GetLocalizedTextWithFallback = lambda key, fallback: 'Selección del destino'
        icons = parse(pn.icon_widgets())
        clicks = []

        def icon(ident, name, selected=False):
            return {'Province': Obj(GetID=ident, GetBaronyNameExplicitlyNoTooltip=name),
                    'ActivityPlannerMapIcon': Obj(CanSelectDestination=True, IsSelectedDestination=selected,
                                                  GetProvinceTooltip=f'Tooltip de {name}',
                                                  OnClick=None)}
        e.values['aac_pn_stage'] = 'location'
        found = [icon(12, 'Ailech'), icon(7, 'Derry', True), icon(12, 'Ailech')]
        for context in found:
            h.step(icons.children[1], context)
        self.assertEqual([e.values.get(f'aac_pn_li_{n}', '') for n in range(3)], ['12', '7', ''])
        h.claim()
        h.publish()
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Cacería, cambiar tipo de actividad.', 'Selección del destino. Las ubicaciones entre las que puedes elegir se muestran en el mapa. destination_selection.',
                          'Ailech.'])
        self.assertEqual(h.speak('_down'), 'Derry, elegido.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tooltip de Derry')
        h.press('_up')
        h.press('confirm')
        self.assertEqual(e.values['aac_pn_pick'], '12')
        pick = icons.children[2]
        self.assertTrue(h.evaluate(pick.get('visible'), **found[0]))
        self.assertFalse(h.evaluate(pick.get('visible'), **found[1]))


class GenerationTests(unittest.TestCase):
    def test_the_three_windows_are_adapted_together_with_lifecycle(self):
        windows = activity_window.window(GAME, 'activity-test', BINDINGS)
        text = windows['gui/window_activity_list.gui']
        for prefix in ('aac_al_', 'aac_ah_open', 'aac_ai_open'):
            self.assertIn(prefix, text)
        self.assertEqual([s.focus for s in campaign_sheets.SHEETS if s.focus.startswith('activity')],
                         ['activity_planner', 'activity_host', 'activity_invite', 'activity_list'])


class OpenKeyTests(unittest.TestCase):
    """0.9.1: Mayús+F9 en el botón nativo de Actividades del HUD (CK3 1.21 dejó la ventana sin tecla)."""

    def setUp(self):
        self.hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')

    def receivers(self, text):
        return [b for b in parse(text).descendants()
                if any(p.key == 'shortcut' and p.value == al.OPEN_KEY for p in b.properties)]

    def test_the_native_button_gets_shift_f9_and_keeps_its_click(self):
        self.assertEqual(self.receivers(self.hud), [])
        adapted = al.adapt_hud_key(self.hud)
        found = self.receivers(adapted)
        self.assertEqual(len(found), 1)
        button = found[0]
        self.assertEqual(button.parent.get('name'), 'tab_activities')
        self.assertEqual(button.get('onclick'), "[ToggleGameView('activity_list_window')]")
        self.assertEqual(button.get('down'), "[IsGameViewOpen('activity_list_window')]")
        self.assertEqual(button.get('tooltip'), 'ACTIVITY_LIST_BUTTON')
        # Solo se añade la línea de la tecla: el resto del HUD queda igual.
        self.assertEqual(adapted.replace(f'\n\t\t\t\t\t\tshortcut = {al.OPEN_KEY}', ''), self.hud)

    def test_the_key_is_free_in_the_game_and_decisions_keep_f9(self):
        al.free_key(GUI)
        self.assertEqual(BINDINGS[al.OPEN_KEY], 'shift+f9')
        self.assertEqual(BINDINGS['decision_window'], 'f9')
        self.assertEqual(sorted(n for n, k in BINDINGS.items() if k == 'shift+f9'), [al.OPEN_KEY])

    def test_refuses_a_button_that_already_has_a_key(self):
        taken = self.hud.replace("onclick = \"[ToggleGameView('activity_list_window')]\"",
                                 "onclick = \"[ToggleGameView('activity_list_window')]\"\n shortcut = activity_window", 1)
        with self.assertRaises(ValueError):
            al.adapt_hud_key(taken)
        with self.assertRaises(ValueError):
            al.adapt_hud_key(self.hud.replace("tooltip = \"ACTIVITY_LIST_BUTTON\"", 'tooltip = "OTRO"', 1))

    def test_the_generated_hud_has_one_receiver(self):
        with tempfile.TemporaryDirectory() as directory:
            generate(GAME, Path(directory), '6f0c1d2e-3a4b-4c5d-8e9f-0a1b2c3d4e5f', False)
            hud = (Path(directory) / 'gui/hud.gui').read_text(encoding='utf-8-sig')
        found = self.receivers(hud)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].get('onclick'), "[ToggleGameView('activity_list_window')]")


if __name__ == '__main__':
    unittest.main()
