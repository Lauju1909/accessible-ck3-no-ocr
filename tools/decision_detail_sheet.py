"""Detalle de una decisión (decisiondetail_view, vista decision_detail) para tomar decisiones (0.3.5).

Segunda hoja pequeña de F8, solo de datos sueltos: título, descripción,
efectos, requisitos, coste y el botón que actúa con Intro. Se abre desde F8
(DecisionsViewItem.OnSelect), desde una pista o desde otras ventanas; su raíz
fija aac_dd_open en sus _show/_hide nativos (como F1), porque decision_detail no
se observa en ningún IsGameViewOpen del juego.

Intro es del juego y se anuncia (NativeKey, decisión del jugador): toma la
decisión (decision_confirm_button, enabled = CanConfirm) o, en las decisiones de
varios pasos, pasa al siguiente (ToggleCustomWidgetState). Sus opciones propias
(elegir personaje, título…) aún no se leen y se avisa.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Category, NativeKey, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('decision_detail')
SOURCE = 'game/gui/window_decisions_detail.gui'
ROOT = 'decisiondetail_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
D = 'DecisionDetailView'
DEFAULT = f'{D}.IsDefaultWidgetShown'
# Botón con Intro visible (decision_detail_buttons): «siguiente paso» o el de confirmar.
NEXT_STEP = f'And(Not({DEFAULT}), {D}.HasNextStep)'
BUTTON = (f"Select_CString({NEXT_STEP}, Concatenate({D}.GetNextStepButtonLabel, ': Intro'), "
          f"Concatenate({D}.GetConfirmText, Select_CString({D}.CanConfirm, ': Intro', "
          f"Concatenate('. No disponible. ', {D}.GetConfirmTooltip))))")
NATIVE_KEYS = (
    NativeKey('confirm', 'confirm', f'[{D}.Confirm]', f"Concatenate('Decisión tomada: ', {D}.GetTitle)"),
    NativeKey('next', 'confirm', f'[{D}.ToggleCustomWidgetState]', f'{D}.GetNextStepButtonLabel'),
)
CATEGORIES = (
    Category('decision', "'Decisión'", (
        Scalar('title', f'{D}.GetTitle'),
        Scalar('description', f'{D}.GetDescription', DEFAULT),
        Scalar('effects', join(["Localize('DECISION_DETAIL_EFFECTS')", "': '", f'{D}.GetEffectDescription']),
               f'And({DEFAULT}, {D}.HasEffect)'),
        Scalar('requirements', join(["Localize('DECISION_DETAIL_REQUIREMENTS')", "': '", f'{D}.GetRequirementsDescription']),
               f'And({DEFAULT}, {D}.HasRequirements)'),
        Scalar('options', "'Esta decisión tiene opciones sin lectura todavía.'", f'Not({DEFAULT})'),
        Scalar('cost', f'{D}.GetCostDescription', f'{D}.HasCost'),
        Scalar('button', BUTTON, detail=f'{D}.GetConfirmTooltip'),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=D, root_widget='aac_decision_detail_sheet', identity=f'{D}.GetDecision.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, native_keys=NATIVE_KEYS,
    valid=f'{D}.GetDecision.IsValid')
# aac_dd_open es <prefijo>open, ya entre las variables del motor (como aac_cs_open en F1).
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "[{D}.Confirm]"', f'onclick = "[{D}.ToggleCustomWidgetState]"', f'text = "[{D}.GetTitle]"',
           f'text = "[{D}.GetDescription]"', 'type decision_confirm_button = button_primary')


def adapt_window(source: str, session: str) -> str:
    root = main_tab_sheet.root_block(source, ROOT)
    edits = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            value = "'yes'" if state.get('name') == '_show' else "''"
            edits.append((state.closing, state.closing, '\n' + set_value('aac_dd_open', value, 'on_start')))
    if len(edits) != 2:
        raise ValueError(f'Ciclo de vida de {ROOT} no reconocido.')
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session, edits)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'confirm': 'Intro (nativo, anunciado: toma la decisión o pasa al siguiente paso)'})
