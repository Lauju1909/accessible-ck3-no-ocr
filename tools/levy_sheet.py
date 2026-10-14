"""Levas (levy_view, window_levy.gui) con el motor de hojas (0.4.4, AACLV1).

Se abre con Intro sobre «Levas» en F3 (MilitaryView.ShowLevies). Lo de la vista nativa: vivas
y máximo, reclutadas o «Sin reclutar», mantenimiento con las levas reclutadas, las
estadísticas del tipo de leva (Mayús+V, como los hombres de armas) y la descripción. Solo
lectura: la vista nativa no tiene acciones.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import decimal, whole
from maa_stats import stats
from sheet_engine import Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('levy')
SOURCE = 'game/gui/window_levy.gui'
ROOT = 'levy_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'LevyView'
COUNTS = join(["Localize('LV_HEADER')", "': '", whole(f'{W}.GetLivingCount'), "' de '", whole(f'{W}.GetMaxCount'),
               f"Select_CString({W}.HasRaisedLevies, Concatenate(', ', Concatenate({whole(f'{W}.GetRaisedCount')}, ' reclutadas')), "
               f"Concatenate(', ', Localize('LV_UNRAISED')))"])
MAINTENANCE = join(["'Mantenimiento: '", decimal(f'{W}.GetMaintenanceCost'), "' de oro al mes'"])
CATEGORIES = (
    Category('levy', "Localize('LV_HEADER')", (
        Scalar('counts', COUNTS, detail=stats(f'{W}.GetLevyType', 'GetNullProvince', 'GetNullLandedTitle')),
        Scalar('maintenance', MAINTENANCE, f'{W}.HasRaisedLevies'),
        Scalar('counters', "Localize('LV_NO_COUNTERS')"),
        Scalar('flavor', "Localize('LV_FLAVOR')"),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_levy_sheet', identity="'levy'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[LevyView.GetLevyType]"', 'onclick = "[LevyView.Close]"', 'text = "LV_COUNTS"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={})
