"""Ventana de cada situación con el motor de hojas (0.3.7, lectura).

Decisión del jugador (12 de octubre de 2026): además de la lista (tecla 0), la
ventana de cada situación. El juego tiene una ventana por tipo de situación
(gui_window_name en common/situation): la genérica, la Gran Estepa, la Iglesia
cristiana, el ciclo dinástico y el desastre natural. Todas tienen Situation en la
raíz, así que la misma hoja se añade a las cinco y lee lo común:

1. Nombre y fase actual (Mayús+V: descripción).
2. Regiones, si hay varias: nombre y fase (Mayús+V: avance hacia la siguiente).
3. Grupos de participantes de la región principal, desplegables con Intro: el
   número de personajes y cada uno con la fila común (Intro: ficha F1).

Lo propio de cada ventana (catalizadores, fases futuras, temporadas de la estepa,
cardenales…) queda como lectura pendiente. Las luchas tienen otra ventana
(window_struggle.gui, StruggleWindow), aún sin lectura. Apertura por _show/_hide,
como F1 y el detalle de una decisión: el juego solo consulta IsGameViewOpen con
algunas (christian_church), no con todas.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from gui_expr import INDEX, size
from sheet_engine import Category, NestedRows, Scalar, Sheet, sheet_options, window_output
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('situation')
# (archivo, raíz, marca de su contexto Situation)
WINDOWS = (
    ('game/gui/window_situation.gui', 'window_situation', 'datacontext = "[SituationWindow.GetSituation]"'),
    ('game/gui/window_the_great_steppe.gui', 'window_the_great_steppe', 'datacontext = "[SteppeWindow.GetSituation]"'),
    ('game/gui/window_pam_christian_church.gui', 'window_pam_christian_church',
     'datacontext = "[SituationChristianChurchWindow.GetSituation]"'),
    ('game/gui/window_tgp_dynastic_cycle.gui', 'window_tgp_dynastic_cycle', "datacontext = \"[GetSituation('dynastic_cycle')]\""),
    ('game/gui/window_tgp_natural_disaster.gui', 'window_tgp_natural_disaster', 'datacontext = "[SituationWindow.GetSituation]"'),
)
SOURCE = WINDOWS[0][0]
ROOT = WINDOWS[0][1]
NOTICES = ('', 'open', 'category', 'native')
S = 'Situation'
REGION = 'SituationSubRegion'
GROUP = 'SituationParticipantGroup'
FOLDS = 16
COUNT = size(f'{GROUP}.GetCharacters')
FOLD = f"Concatenate('aac_st_fold_', IntToString({INDEX}))"
CATEGORIES = (
    Category('situation', f'{S}.GetNameNoTooltip', (
        Scalar('name', join([f'{S}.GetNameNoTooltip', "', fase actual: '", f'{S}.GetTopCurrentPhase.GetName']),
               detail=f'{S}.GetDesc'),
        NestedRows('regions', f'{S}.GetSubRegions',
                   join([f'{REGION}.GetNameNoTooltip', "', fase actual: '", f'{REGION}.GetCurrentPhase.GetName']), None,
                   detail=f'{REGION}.GetNextPhaseProgressDesc', visible=f'{S}.HasMultipleSubRegions', numbered=False),
        NestedRows('groups', f'{S}.GetTopSubRegion.GetParticipantGroups',
                   join([f'{GROUP}.GetNameNoTooltip', "', '", f"IntToString({COUNT})",
                         f"Select_CString(EqualTo_int32({COUNT}, '(int32)1'), ' personaje', ' personajes')"]),
                   f'{GROUP}.GetCharacters', character_list.text(), detail=f'{GROUP}.GetDescription',
                   child_detail=character_list.detail(), expanded=f'GetVariableSystem.Exists({FOLD})',
                   toggle=f'GetVariableSystem.Toggle({FOLD})', child_person=True),
        Scalar('pending', "'Catalizadores, fases futuras y lo propio de esta ventana: lectura pendiente.'"),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=S, root_widget='aac_situation_sheet', identity=f'{S}.GetNameNoTooltip',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + tuple(f'aac_st_fold_{n}' for n in range(FOLDS))


def adapter(root: str, marker: str):
    def adapt(source: str, session: str) -> str:
        return main_tab_sheet.adapt_dialog(source, SHEET, root, (marker,), session)
    return adapt


def adapt_window(source: str, session: str) -> str:
    return adapter(WINDOWS[0][1], WINDOWS[0][2])(source, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    windows: dict[str, str] = {}
    for relative, root, marker in WINDOWS:
        windows.update(window_output(SHEET, game, relative, adapter(root, marker), session, bindings))
    return main_tab_sheet.adapt_hud(hud, SHEET, session), windows


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (grupo: desplegar; participante: ficha F1)'})
