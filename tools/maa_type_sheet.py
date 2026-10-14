"""Crear un regimiento de hombres de armas (menatarmstype_view) con el motor de hojas (0.4.4, AACMT1).

Se abre con Intro sobre «Crear regimiento de hombres de armas» en F3 (MilitaryItem.OnClick).
Lista nativa de tipos (MenAtArmsTypeView.GetMenAtArmsTypes): nombre, coste y, si no se puede
crear, el aviso del juego (GetCreateWarning). Intro elige un tipo (OnClick, como el clic en la
fila); Ctrl+Intro lo elige si hace falta y crea el regimiento (Create, el botón nativo).

Run 14c53c5e: CK3 se cerró dos veces al abrir la vista. La primera versión evaluaba desde el
principio MenAtArmsTypeView.CanCreate, GetCostString y GetCreateTooltip, que la ventana nativa
solo usa con un tipo elegido (dentro de un bloque visible con IsAnyMenAtArmsTypeSelected);
con la selección vacía apuntan a un tipo nulo. La hoja solo usa ahora funciones de cada fila
(MenAtArmsTypeViewTypeItem.CanCreate, GetCreateWarning, IsSelected) y del tipo de la fila.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Rows, Sheet, sheet_options
from maa_stats import stats
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('maa_type')
SOURCE = 'game/gui/window_menatarms_type_view.gui'
ROOT = 'menatarmstype_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'MenAtArmsTypeView'
I = 'MenAtArmsTypeViewTypeItem'
T = f'{I}.GetMenAtArmsType'
COST = (f'Select_CString({W}.GetSelectedTitle.IsValid, {T}.GetTitleRegimentCostString(GetPlayer), '
        f'{T}.GetCostString(GetPlayer))')
ROW = join([f'{T}.GetNameNoTooltip', "', coste '", COST,
            f"Select_CString({I}.IsSelected, ', elegido', '')",
            f"Select_CString({I}.CanCreate, '', Concatenate('. No disponible: ', {I}.GetCreateWarning))"])
ROW = join([ROW, f"Select_CString({I}.CanCreate, '. Ctrl+Intro: crear', '')"])
CREATE_SAID = join(["'Creando: '", f'{T}.GetNameNoTooltip'])
# Elegida ya, se crea; si no, se elige y se crea en el mismo clic (OnClick y después Create).
CREATE = (Act(f'{W}.Create', enabled=f'And({I}.CanCreate, {I}.IsSelected)', reason=f'{I}.GetCreateWarning', said=CREATE_SAID),
          Act(f'{I}.OnClick', enabled=f'And({I}.CanCreate, Not({I}.IsSelected))', reason=f'{I}.GetCreateWarning',
              said=CREATE_SAID, then=(f'{W}.Create',)))
CATEGORIES = (
    Category('types', "Localize('ADD_MEN_AT_ARMS_LABEL')", (
        Rows('type_rows', f'{W}.GetMenAtArmsTypes', ROW,
             # Pedido del jugador (15 de octubre): Mayús+V con las estadísticas del tipo.
             join([stats(T, 'GetNullProvince', 'GetNullLandedTitle'),
                   f"Select_CString({I}.CanCreate, '', Concatenate('. ', {I}.GetCreateWarning))"]),
             action=Act(f'{I}.OnClick', said=join(["'Elegido: '", f'{T}.GetNameNoTooltip'])), ctrl=CREATE),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_maa_type_sheet', identity="'maa_type'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, ceded=('[MenAtArmsTypeView.Create]',))
VARIABLES = SHEET.variables()
MARKERS = ('datamodel = "[MenAtArmsTypeView.GetMenAtArmsTypes]"', 'onclick = "[MenAtArmsTypeViewTypeItem.OnClick]"',
           'onclick = "[MenAtArmsTypeView.Create]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'choose': 'Intro (elegir tipo)', 'confirm': 'Ctrl+Intro (crear regimiento)'})
