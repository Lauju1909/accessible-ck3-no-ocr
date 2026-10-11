"""Decisiones (F8, decisions_view) navegable con el motor común de hojas (0.3.5, solo lectura).

Pestañas nativas (Ctrl+1…2): Decisiones y Grandes proyectos («Lectura
pendiente»). Decisiones es una lista de dos niveles (NestedRows): grupo
(DecisionGroupItem) y sus decisiones, con «no disponible» cuando el jugador no
puede tomarla. Intro sobre una decisión llama a DecisionsViewItem.OnSelect, como
el botón nativo, y abre su detalle (decision_detail_sheet), donde se toma.

Los grupos se pliegan y despliegan con Intro (propuesta aceptada). El plegado
nativo es un PdxGuiFoldOut ligado a su widget, inaccesible desde la hoja: el mod
guarda el suyo por posición del grupo (aac_dc_fold_N) y la ventana no cambia.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX
from sheet_engine import Category, NestedRows, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('decisions')
SOURCE = 'game/gui/window_decisions.gui'
ROOT = 'decisions_view'
NOTICES = ('', 'category', 'tab', 'native')
TABS = (
    Tab('decisions', "GetVariableSystem.Exists('decision')", "Localize('DECISIONS_VIEW_DECISIONS')"),
    Tab('great_projects', "GetVariableSystem.Exists('great_projects')", "Localize('GREAT_PROJECTS_TAB')"),
)
FOLDS = 64
FOLD = f"Concatenate('aac_dc_fold_', IntToString({INDEX}))"
DECISION = 'DecisionsViewItem.GetDecision'
CATEGORIES = (
    Category('decision_groups', TABS[0].label, (
        NestedRows('groups', 'DecisionsView.GetDecisionGroupItems', 'DecisionGroupItem.GetGroupTitle',
                   'DecisionGroupItem.GetDecisions',
                   join([f'{DECISION}.GetTitleForPlayer',
                         "Select_CString(DecisionsViewItem.IsPossibleForPlayer, '', ', no disponible')"]),
                   child_detail=f'{DECISION}.GetDescriptionForPlayer',
                   expanded=f'Not(GetVariableSystem.Exists({FOLD}))', toggle=f'GetVariableSystem.Toggle({FOLD})',
                   child_action='DecisionsViewItem.OnSelect'),
    ), empty="'Ninguna.'", tab='decisions'),
    pending(TABS[1]),
)
SHEET = Sheet(
    **sheet_options(SPEC), root='DecisionsView', root_widget='aac_decisions_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES)
VARIABLES = SHEET.variables() + tuple(f'aac_dc_fold_{n}' for n in range(FOLDS))
MARKERS = ("GetVariableSystem.Exists( 'decision' )", "GetVariableSystem.Exists( 'great_projects' )",
           'datamodel = "[DecisionsView.GetDecisionGroupItems]"', 'datamodel = "[DecisionGroupItem.GetDecisions]"',
           'onclick = "[DecisionsViewItem.OnSelect]"', 'text = "[Decision.GetTitleForPlayer]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source="GetVariableSystem 'decision'/'great_projects'",
                                   shortcuts={'tabs': 'Ctrl+1…2 (nativo)',
                                              'open': 'Intro (grupo: desplegar o plegar; decisión: su detalle)'})
