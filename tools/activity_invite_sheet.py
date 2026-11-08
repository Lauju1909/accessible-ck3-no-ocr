"""Invitación a una actividad (activity_list_detail_invite, vista activity_list_detail_invite_window; 0.7.15).

En el orden de la ventana: título, anfitrión con su opinión de ti (Intro abre su ficha), la carta firmada, la línea
de fases (Planificación, cada fase como pasada, en curso o próxima con su descripción en Mayús+V, y Conclusión),
lugar y tiempo de viaje, efectos, el plazo de partida (o el aviso de que no llegarás a tiempo) y los dos botones.
Decisión del jugador (9 de noviembre de 2026): «Unirse» y «Rechazar invitación» son filas propias con Ctrl+Intro,
para no rechazar por error. Se abre desde F9, un icono del mapa, la administración o el ciclo dinástico: apertura
por _show/_hide (aac_ai_open). Sin actividad válida ningún widget evalúa la ventana (valid).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import signed
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('activity_invite')
ROOT = 'activity_list_detail_invite'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
V = 'ActivityListDetailJoinView'
A = f'{V}.GetActivity'
HOST = f'{A}.GetHost'
NAME = f'{A}.GetNameNoTooltip'
CONFIRM, DECLINE = f'[{V}.Confirm]', '[Activity.DeclineInvite]'
LOCATION = f'{A}.GetCurrentPhase.GetLocation.GetBaronyNameExplicitly'
LATE = f'IsDateAfter(GetCurrentDate, {V}.GetLatestDepartureDate)'
SPECIAL = f'{A}.IsSpecialGuest(GetPlayer)'
DEPART = join(["'Tienes que partir en '", f'{V}.GetLatestDepartureDate.GetTimeToDate'])
GUEST = 'ActivitySpecialGuestType'
REQUIRED = join(["'Como '", f'{GUEST}.GetNameForGuest', "', la actividad no comenzará hasta que llegues'"])
INDEX_OF = f'{A}.GetPhaseIndexOf(PlannedActivityPhase.Self)'
CURRENT = f'{A}.GetCurrentPhaseIndex'
PHASE_STATE = (f"Select_CString(EqualTo_int32({INDEX_OF}, {CURRENT}), ', en curso', "
               f"Select_CString(LessThan_int32({INDEX_OF}, {CURRENT}), ', pasada', ', próxima'))")
CATEGORIES = (
    Category('invitation', "'Invitación'", (
        Scalar('title', join(["'Invitación a '", NAME])),
        Scalar('host', join([f'{HOST}.GetUINameNoTooltip', "', opinión '", signed(f'{HOST}.GetOpinionOf(GetPlayer)')]),
               person=HOST),
        Scalar('letter', join([f'{V}.GetInvitationText', "'. Firmado, '", f'{HOST}.GetUINameNoTooltip'])),
        Scalar('phase_start', join(["'Fases de la actividad: '", "Localize('ACTIVITY_TIMELINE_START')"])),
        Rows('phases', f'{A}.GetPlannedPhases', join(['PlannedActivityPhase.GetPhase.GetName', PHASE_STATE]),
             detail=join(['PlannedActivityPhase.GetPhase.GetName', "'. '",
                          f'PlannedActivityPhase.GetPhase.GetDescription({A}.Self)'])),
        Scalar('phase_end', "Localize('ACTIVITY_TIMELINE_CONCLUSION')"),
        Scalar('location', join(["'Tiene lugar en '", LOCATION, "'. Tiempo de viaje: ~'",
                                 f'GetTimeDifferenceWithDays({V}.GetEstimatedTravelTime)'])),
        Scalar('effects', join(["Localize('DECISION_DETAIL_EFFECTS')", "': Te unes a '", NAME, "' en '", LOCATION, "'. '",
                                f'{A}.GetGuestDescription(GetPlayer)'])),
        Scalar('departure', DEPART, f'And(Not({LATE}), Not({SPECIAL}))'),
        # Concatenate solo admite dos argumentos (error.log de la primera prueba, 9 de noviembre de 2026).
        Scalar('special', f'Select_CString({GUEST}.IsRequired, {REQUIRED}, {DEPART})',
               f'And(Not({LATE}), {SPECIAL})', context=f'{A}.GetSpecialGuestTypeForCharacter(GetPlayer)', lazy=True),
        Scalar('late', join(["'Puede que no llegues a '", f'{A}.GetShortNameNoTooltip', "' a tiempo'"]), LATE),
        Scalar('join', join(["'Unirse a '", NAME, "', Control Intro'"]),
               ctrl=(Act(f'{V}.Confirm', said=join(["'Te unes a '", NAME])),)),
        Scalar('decline', "'Rechazar invitación, Control Intro'", f'Not({A}.GetType.IsOpenInvite)',
               detail=join(["'Rechazar la invitación a '", NAME]), context=A,
               ctrl=(Act('Activity.DeclineInvite', said="'Invitación rechazada'"),)),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=V, root_widget='aac_activity_invite_sheet', identity=f'UIntToString({A}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, ceded=(CONFIRM, DECLINE), valid=f'{A}.IsValid',
    foreign_roots=('activity_list', 'activity_list_detail_host'))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "{CONFIRM}"', f'onclick = "{DECLINE}"', 'text = "[ActivityListDetailJoinView.GetInvitationText]"',
           'text = "ACTIVITY_LIST_DETAIL_JOIN_PHASES_HEADER"', 'text = "ACTIVITY_LIST_DETAIL_JOIN_EFFECTS"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import activity_window
    return main_tab_sheet.adapt_hud(hud, SHEET, session), activity_window.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'confirm': 'Ctrl+Intro (en la fila: unirse o rechazar la invitación)'})
