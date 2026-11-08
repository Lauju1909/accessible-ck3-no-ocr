"""Actividades (F9, activity_list_window) navegable con el motor común de hojas (0.7.15).

Diseño en docs/diseno-actividades-2026-11-08.md. En el orden de la ventana: el estado (sin actividad, o a cuál
asistes o de cuál eres anfitrión, con la fase, tu estado y el progreso del viaje), los grupos plegables con su
recuento («Actividades no disponibles (7)») y sus actividades, y las casillas de notificación. Cada actividad que se
puede celebrar dice su coste medio y, atenuada, «no disponible»; con la X roja del juego (no se puede planificar
nunca: can_always_plan = no), «no se puede planificar» (palabras aceptadas por el jugador el 9 de noviembre de 2026).
Intro sobre una actividad es el interruptor nativo de su detalle (activity_host_sheet, activity_invite_sheet); la
abierta se anuncia «seleccionada». Los grupos se pliegan con Intro con un plegado propio del mod, como F8.

La actividad en curso puede no existir (Character.GetInvolvedActivity nulo, el caso habitual): sus datos son Scalar
«lazy» con su datacontext, creados solo con la actividad válida (lección de Ver guerra en 0.6).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, whole
from sheet_engine import Act, Category, NestedRows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('activity_list')
SOURCE = 'game/gui/window_activity_list.gui'
ROOT = 'activity_list'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'ActivityListWindow'
HOST_VIEW, INVITE_VIEW = 'activity_list_detail_host_window', 'activity_list_detail_invite_window'
FOLDS = 16
FOLD = f"Concatenate('aac_al_fold_', IntToString({INDEX}))"

# --- estado ---
INVOLVED = 'GetPlayer.GetInvolvedActivity'
IN_ACTIVITY = f'{INVOLVED}.IsValid'
IS_HOST = 'ObjectsEqual(Activity.GetHost.Self, GetPlayer.Self)'
STATUS = join([f"Select_CString({IS_HOST}, 'Eres anfitrión de ', 'Estás asistiendo a ')",
               f'Select_CString({IS_HOST}, Activity.GetShortName, Activity.GetName)'])
TRAVEL = join(["'Viaje: '", whole("Multiply_CFixedPoint(GetPlayer.GetTravelPlan.GetData.GetNextDestinationProgress, "
                                  "'(CFixedPoint)100')"), "' %'"])

# --- actividades ---
TYPE = 'ActivityItem.GetType'
ONGOING = 'ActivityItem.IsOngoing'
STATE = (f"Select_CString({TYPE}.CanPlanActivity(GetPlayer), '', "
         f"Select_CString({TYPE}.CanAlwaysPlan, ', no disponible', ', no se puede planificar'))")
HOSTABLE = join([f'{TYPE}.GetNameNoTooltip', "', coste medio: '", f'{TYPE}.GetUiPredictedCost(GetPlayer)', STATE,
                 f"Select_CString(IsGameViewDataShown('{HOST_VIEW}', {TYPE}.Self), ', seleccionada', '')"])
# SHOW_ACTIVITY_TOOLTIP sin «Haz clic para seleccionar»: nombre, lo que falta para planificarla y su resumen.
HOSTABLE_TIP = join([f'{TYPE}.GetNameNoTooltip', "'. '", f'{TYPE}.GetCanPlanActivityTooltip(GetPlayer)', "'. '",
                     f"{TYPE}.GetLocalizedText('selection_tooltip')"])
JOINABLE = join(['ActivityItem.GetActivity.GetNameNoTooltip',
                 f"Select_CString(IsGameViewDataShown('{INVITE_VIEW}', ActivityItem.GetActivity.Self), ', seleccionada', '')"])
GROUPS = NestedRows(
    'groups', f'{W}.GetActivityGroupItems', 'ActivityGroupItem.GetGroupTitle', 'ActivityGroupItem.GetActivities',
    visible='Not(IsDataModelEmpty(ActivityGroupItem.GetActivities))',
    expanded=f'Not(GetVariableSystem.Exists({FOLD}))', toggle=f'GetVariableSystem.Toggle({FOLD})', numbered=False,
    child_lazy=True, child_variants=(
        Variant(ONGOING, JOINABLE, 'ActivityItem.GetActivity.GetNameNoTooltip',
                Act(f"ToggleGameViewData('{INVITE_VIEW}', ActivityItem.GetActivity.Self)", reread=False)),
        Variant(f'Not({ONGOING})', HOSTABLE, HOSTABLE_TIP,
                Act(f"ToggleGameViewData('{HOST_VIEW}', {TYPE}.Self)", reread=False)),
    ))


def notify(key: str, label: str, available: str) -> Scalar:
    checked = 'ActivityType.ShouldNotifyCanJoinOpenActivity'
    return Scalar(key, join([f"Localize('{label}')", f"Select_CString({checked}, ': marcada', ': sin marcar')"]),
                  available, context=f"GetActivityType('{key.removeprefix('notify_')}')", lazy=True,
                  action=Act('ActivityType.ToggleShouldNotifyCanJoinOpenActivity',
                             said=f"Select_CString({checked}, 'Desmarcada', 'Marcada')"))


DEBATES = "GetSituation('dynastic_cycle').GetParticipantGroupByCharacter(GetPlayer.Self).IsValid"
CATEGORIES = (
    Category('activities', "Localize('ACTIVITY_LIST')", (
        Scalar('idle', "Localize('ACTIVITY_LIST_NO_ONGOING_ACTIVITY')", f'Not({IN_ACTIVITY})'),
        Scalar('involved', STATUS, IN_ACTIVITY, context=INVOLVED, lazy=True,
               detail="Activity.GetInvolvementText(GetPlayer.Self, 'hud')",
               action=Act('Activity.OpenActivityView', reread=False)),
        Scalar('phase', "Concatenate('Fase actual: ', Activity.GetCurrentPhase.GetPhase.GetName)", IN_ACTIVITY,
               context=INVOLVED, lazy=True),
        Scalar('state', "Concatenate('Estado actual: ', GetPlayer.GetActivityStateText('short'))", IN_ACTIVITY, lazy=True),
        Scalar('travel', TRAVEL, f'And({IN_ACTIVITY}, GetPlayer.IsTraveling)', lazy=True),
        GROUPS,
        notify('notify_activity_tournament', 'ACTIVITY_LIST_NOTIFY_ME_ABOUT_TOURNAMENTS',
               "And(HasDlcFeature('advanced_activities'), HasDlcFeature('tours_and_tournaments'))"),
        notify('notify_activity_debate', 'ACTIVITY_LIST_NOTIFY_ME_ABOUT_DEBATES', DEBATES),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_activity_list_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    foreign_roots=('activity_list_detail_host', 'activity_list_detail_invite'))
VARIABLES = SHEET.variables() + tuple(f'aac_al_fold_{n}' for n in range(FOLDS))
MARKERS = ('datamodel = "[ActivityListWindow.GetActivityGroupItems]"', 'datamodel = "[ActivityGroupItem.GetActivities]"',
           f"onclick = \"[ToggleGameViewData( '{HOST_VIEW}', ActivityType.Self )]\"",
           f"onclick = \"[ToggleGameViewData( '{INVITE_VIEW}', Activity.Self )]\"",
           'text = "ACTIVITY_LIST_NO_ONGOING_ACTIVITY"', 'text = "ACTIVITY_LIST_NOTIFY_ME_ABOUT_TOURNAMENTS"',
           'text = "ACTIVITY_LIST_NOTIFY_ME_ABOUT_DEBATES"', 'text = "ACTIVITY_BASE_COST"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import activity_window
    return main_tab_sheet.adapt_hud(hud, SHEET, session), activity_window.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (grupo: desplegar o plegar; actividad: su detalle; casilla: marcar)'})
