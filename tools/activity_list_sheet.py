"""Actividades (Mayús+F9 desde 0.9.1; F9 en CK3 1.20; activity_list_window) navegable con el motor común de hojas (0.7.15).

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
import re

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, whole
from gui_source import apply_edits, parse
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


# 0.9.1: CK3 1.21 dio F9 a Decisiones y dejó Actividades sin tecla (solo el botón del HUD). El botón nativo recibe
# Mayús+F9, como el juego pone Mayús+F2 (corte real) junto a F2; conserva su onclick, su down y su tooltip, así que
# la misma tecla abre y cierra la ventana, y la hoja la sigue por IsGameViewOpen como antes.
OPEN_KEY = '_shift_f9'
HUD_TAB = 'tab_activities'
HUD_CLICK = "[ToggleGameView('activity_list_window')]"
KEY_PATTERN = re.compile(r'(?:shortcut\s*=\s*"?_shift_f9\b|shift\+f9)', re.IGNORECASE)


def free_key(gui: Path) -> None:
    """Ningún archivo GUI del juego recibe ya Mayús+F9 (shortcuts.shortcuts solo define el nombre genérico)."""
    for path in gui.rglob('*.gui'):
        if KEY_PATTERN.search(path.read_text(encoding='utf-8-sig')):
            raise ValueError(f'Mayús+F9 tiene otro receptor: {path}')


def adapt_hud_key(hud: str) -> str:
    """Añade Mayús+F9 al botón de Actividades del HUD (blockoverride maintab_button de tab_activities)."""
    found = [b for b in parse(hud).descendants()
             if any(p.key == 'onclick' and p.value == HUD_CLICK for p in b.properties)]
    if len(found) != 1 or found[0].parent is None or found[0].parent.get('name') != HUD_TAB \
            or found[0].get('tooltip') != 'ACTIVITY_LIST_BUTTON':
        raise ValueError('Botón nativo de Actividades no reconocido en hud.gui.')
    button = found[0]
    if any(p.key == 'shortcut' for p in button.properties):
        raise ValueError('El botón de Actividades ya tiene tecla: revisar antes de añadir Mayús+F9.')
    click = next(p for p in button.properties if p.key == 'onclick')
    return apply_edits(hud, [(click.end, click.end, f'\n\t\t\t\t\t\tshortcut = {OPEN_KEY}')])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import activity_window
    if bindings.get(OPEN_KEY) != 'shift+f9':
        raise ValueError('Nombre de atajo _shift_f9 no definido en shortcuts.shortcuts.')
    named = sorted(name for name, key in bindings.items() if key == 'shift+f9' and name != OPEN_KEY)
    if named:
        raise ValueError(f'Mayús+F9 ya es una tecla con nombre del juego: {named}')
    free_key(game / 'game/gui')
    hud = adapt_hud_key(hud)
    return main_tab_sheet.adapt_hud(hud, SHEET, session), activity_window.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (grupo: desplegar o plegar; actividad: su detalle; casilla: marcar)',
                                              'window': 'Mayús+F9 abre y cierra Actividades (botón nativo del HUD)'})
