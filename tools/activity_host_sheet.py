"""Detalle para celebrar una actividad (activity_list_detail_host, vista activity_list_detail_host_window; 0.7.15).

El juego lo define como copia del detalle de decisión y la hoja lo sigue (decision_detail_sheet): título, descripción,
efectos (recompensas previstas y enfriamiento), requisitos, coste (Mayús+V: de qué depende), el botón «Planificar …»
y la casilla «Notificar cuando esta actividad esté disponible». Ctrl+Intro pulsa «Planificar» desde cualquier fila;
abre el planificador, que todavía no tiene lectura. Se abre desde F9, la administración del gobierno o el ciclo
dinástico: su apertura es su _show/_hide (aac_ah_open), como el detalle de decisión.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('activity_host')
ROOT = 'activity_list_detail_host'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
V = 'ActivityListDetailHostView'
T = f'{V}.GetType'
NAME = f'{T}.GetNameNoTooltip'
CONFIRM = f'[{V}.Confirm]'
COOLDOWN = (f"Select_CString(ActivityTypeHasCooldown({T}), Concatenate('. No se puede celebrar de nuevo durante ', "
            f"GetTimeDifferenceWithDays({T}.CalcCooldownDays(GetPlayer))), '')")
EFFECTS = join(["Localize('DECISION_DETAIL_EFFECTS')", "': Recompensas previstas por celebrar la actividad de '", NAME,
                "': '", f'{T}.GetHostDescription(GetPlayer)', COOLDOWN])
BUTTON = join(["'Planificar '", NAME, f"Select_CString({V}.CanConfirm, ', Control Intro', "
                                      f"Concatenate('. No disponible. ', {V}.GetConfirmTooltip))"])
NOTIFIED = 'ActivityType.ShouldNotifyCanHost'
CATEGORIES = (
    Category('activity', "'Actividad'", (
        Scalar('title', join(["'Celebra '", f"{T}.GetLocalizedText('host_an_a')", "' '", NAME])),
        Scalar('description', f'{T}.GetDescription'),
        Scalar('effects', EFFECTS),
        Scalar('requirements', join(["Localize('DECISION_DETAIL_REQUIREMENTS')", "': '", f'{V}.GetRequirementsDescription']),
               f'{V}.HasRequirements'),
        Scalar('cost', f'{V}.GetCostDescription', f'{V}.HasCost',
               detail=join(["'Coste medio. '", f"{T}.GetLocalizedText('predicted_cost')"])),
        Scalar('button', BUTTON, detail=f'{V}.GetConfirmTooltip'),
        Scalar('notify', join(["Localize('ACTIVITY_LIST_DETAIL_TOGGLE_SHOULD_NOTIFY_CAN_HOST')",
                               f"Select_CString({NOTIFIED}, ': marcada', ': sin marcar')"]),
               context=T, action=Act('ActivityType.ToggleShouldNotifyCanHost',
                                     said=f"Select_CString({NOTIFIED}, 'Desmarcada', 'Marcada')")),
    )),
)
CONFIRM_ACTS = (Act(f'{V}.Confirm', enabled=f'{V}.CanConfirm', reread=False,
                    reason=f"Concatenate('No se puede planificar. ', {V}.GetConfirmTooltip)"),)
SHEET = Sheet(
    **sheet_options(SPEC), root=V, root_widget='aac_activity_host_sheet', identity=f'{T}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=CONFIRM_ACTS, ceded=(CONFIRM,),
    foreign_roots=('activity_list', 'activity_list_detail_invite'))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "{CONFIRM}"', 'enabled = "[ActivityListDetailHostView.CanConfirm]"',
           'text = "ACTIVITY_LIST_DETAIL_HOST_EFFECTS"', 'onclick = "[ActivityType.ToggleShouldNotifyCanHost]"',
           'text = "[ActivityListDetailHostView.GetCostDescription]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import activity_window
    return main_tab_sheet.adapt_hud(hud, SHEET, session), activity_window.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'confirm': 'Ctrl+Intro (Planificar, desde cualquier fila)'})
