"""Situaciones (tecla 0, window_situation_list) con el motor de hojas (0.3.7, lectura).

La ventana tiene tres pestañas nativas que son vistas distintas del juego
(OpenGameView 'situations', 'legends', 'epidemics'): esta hoja lee la primera.
Ctrl+2 se anuncia («Leyendas: lectura pendiente»); Ctrl+3 abre Pestes, que tiene hoja propia
desde 0.7.4 (epidemics_sheet) y se anuncia sola.

Grupos de situaciones (SituationGroupItem) plegables con Intro, con el plegado
propio por posición de F8 (aac_sl_fold_N). Cada elemento es una historia en
curso (StoryCycle: nombre; Mayús+V, su descripción), una situación (nombre, fase
actual y si participas; Intro abre su ventana, situation_sheet) o una lucha
(nombre y fase; Intro abre su ventana, aún sin lectura). La lista nativa separa
«tuyas» y «otras» con pestañas internas: la hoja las lee todas y dice
«participas». Decisión del jugador (12 de octubre de 2026): lista y ventana de
cada situación.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, size
from sheet_engine import Act, Category, NativeKey, NestedRows, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('situations')
SOURCE = 'game/gui/window_situation_list.gui'
ROOT = 'window_situation_list'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
L = 'SituationListWindow'
ITEM = 'SituationItem'
SITUATION = f'{ITEM}.GetSituation'
STRUGGLE = f'{ITEM}.GetStruggle'
STORY = f'{ITEM}.GetStoryCycle'
FOLDS = 16
FOLD = f"Concatenate('aac_sl_fold_', IntToString({INDEX}))"
# Run 7cfbfa4b: GetGroupTitle cuenta solo en las que participas («Mayor (0)»); la hoja lista todas.
GROUP_TITLE = join(['SituationGroupItem.GetGroupType.GetName', "' ('", f"IntToString({size('SituationGroupItem.GetItems')})", "')'"])
PARTICIPANT = f"Select_CString({ITEM}.IsParticipant, ', participas', '')"
CHILDREN = (
    Variant(f'{ITEM}.IsStoryCycle', f'{STORY}.GetName', f'{STORY}.GetDesc'),
    Variant(f'{ITEM}.IsSituation',
            join([f'{SITUATION}.GetNameNoTooltip', "', fase actual: '", f'{SITUATION}.GetTopCurrentPhase.GetName', PARTICIPANT]),
            f'{SITUATION}.GetDesc',
            Act(f'ToggleGameViewData({SITUATION}.GetWindowName, {SITUATION}.GetID)', reread=False)),
    Variant(f'{ITEM}.IsStruggle',
            join([f'{STRUGGLE}.GetNameNoTooltip', "', fase actual: '", f'{STRUGGLE}.GetCurrentPhase.GetName', PARTICIPANT]),
            f'{STRUGGLE}.GetSummary',
            Act(f"ToggleGameViewData('struggle', {STRUGGLE}.GetID)", said="'Ventana de la lucha: lectura pendiente.'")),
)
GROUPS = NestedRows(
    'groups', f'{L}.GetSituationGroupItems', GROUP_TITLE, 'SituationGroupItem.GetItems',
    visible='Not(IsDataModelEmpty(SituationGroupItem.GetItems))', expanded=f'Not(GetVariableSystem.Exists({FOLD}))',
    toggle=f'GetVariableSystem.Toggle({FOLD})', numbered=False, child_variants=CHILDREN)
CATEGORIES = (
    Category('situations', "Localize('SITUATION_LIST_WINDOW_HEADER')", (GROUPS,),
             empty="Localize('SITUATION_LIST_NO_SITUATIONS')"),
)
NATIVE_KEYS = tuple(NativeKey(view, shortcut, f"[OpenGameView( '{view}' )]", join([f"Localize('{label}')", "': lectura pendiente'"]))
                    for view, shortcut, label in (('legends', 'tab_2', 'LEGENDS_TITLE'),))
SHEET = Sheet(
    **sheet_options(SPEC), root=L, root_widget='aac_situations_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, native_keys=NATIVE_KEYS)
VARIABLES = SHEET.variables() + tuple(f'aac_sl_fold_{n}' for n in range(FOLDS))
MARKERS = (f'datamodel = "[{L}.GetSituationGroupItems]"', 'datamodel = "[SituationGroupItem.GetItems]"',
           f'datacontext = "[{ITEM}.GetStoryCycle]"', f'datacontext = "[{ITEM}.GetSituation]"',
           f'datacontext = "[{ITEM}.GetStruggle]"', 'onclick = "[ToggleGameViewData( Situation.GetWindowName, Situation.GetID )]"',
           "onclick = \"[ToggleGameViewData( 'struggle', Struggle.GetID )]\"", "onclick = \"[OpenGameView( 'legends' )]\"",
           "onclick = \"[OpenGameView( 'epidemics' )]\"")


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (grupo: desplegar; situación: abrir su ventana)',
                                              'tabs': 'Ctrl+2 (nativo, anunciado: leyendas) y Ctrl+3 (Pestes, hoja propia)'})
