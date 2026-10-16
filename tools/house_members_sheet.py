"""Miembros de una casa o de una dinastía (dynasty_house_members_view, window_dynasty_house_members.gui, 0.5.7, AACHM1).

Se abre con Intro sobre «Miembros vivos» en la hoja de casa y dinastía (DynastyHouseView.ToggleMembersWindow). La
ventana usa la plantilla de listas de personajes (CharacterSelectionList.GetList): cada fila dice nombre, edad,
relación y opinión; Mayús+V da habilidades y relación completa. Intro abre la ficha del personaje y cierra la
lista (como la lista de muertes: la hoja está sobre F1 y conservaría el foco). Escape cierra (nativo) y vuelve a
la hoja de casa. Los filtros (vivos, culturas, religiones, gobernantes) quedan para la fase 2: se lee la lista con
el filtro de vivos que el juego aplica por defecto.

Apertura por los _show/_hide de la raíz (la ventana los tiene propios).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from gui_expr import num
from sheet_engine import Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('house_members')
SOURCE = 'game/gui/window_dynasty_house_members.gui'
ROOT = 'dynasty_house_members_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'DynastyHouseMembersWindow'
LIST = 'CharacterSelectionList.GetList'
BUILDING = 'CharacterSelectionList.IsBuildingList'
TITLE = f'{W}.GetHeader'
MEMBERS = character_list.candidates('member_rows', LIST, person=True, available=f'Not({BUILDING})', person_then=(f'{W}.Close',))
CATEGORIES = (
    Category('members', TITLE, (
        Scalar('heading', join([TITLE, f"Select_CString({BUILDING}, '', Concatenate(': ', {num(f'GetDataModelSize({LIST})')}))"])),
        Scalar('building', "'Cargando la lista'", BUILDING),
        MEMBERS,
    ), empty="'Ningún miembro.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_house_members_sheet', identity=TITLE,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[DynastyHouseMembersWindow.GetCharacterList]"', 'text = "[DynastyHouseMembersWindow.GetHeader]"',
           'onclick = "[DynastyHouseMembersWindow.Close]"', 'datamodel = "[CharacterSelectionList.GetList]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro sobre «Miembros vivos» en la hoja de casa y dinastía',
                                              'person': 'Intro (ficha F1 del personaje)',
                                              'close': 'Escape (nativo, vuelve a la casa)'})
