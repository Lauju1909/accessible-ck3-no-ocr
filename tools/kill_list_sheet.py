"""Lista de muertes de un personaje (kill_list, window_kill_list.gui) con el motor de hojas (0.5, AACKL1).

Se abre con Intro sobre «Muertes» en la categoría «Modificadores y muertes» de F1
(ToggleGameViewData('kill_list', …), el botón de la calavera). Run a2fd7666: sin hoja la ventana
se abría sin lectura y Intro, al alternarla, la cerraba. La ventana usa la plantilla de listas de
personajes (CharacterSelectionList.GetList): cada fila dice nombre, edad, relación, opinión y la
causa de la muerte (CHARACTER_DEAD_TOOLTIP_HIDE_KILLER, sin el asesino: es el de la cabecera);
Mayús+V da habilidades, relación completa y la fecha. Intro abre la ficha del personaje; Escape
cierra (nativo) y vuelve a F1.
Run 724e1864: Intro sobre un personaje abrió su ficha, pero esta hoja (capa de diálogos, sobre F1) se quedó
con el foco y nadie la leyó; ahora Intro abre la ficha y cierra la lista (KillListWindow.Close). Solo la ventana «kill_list»: la de víctimas de un artefacto
(artifact_kill_list) queda sin lectura.

Apertura con latido: la instancia no tiene _show/_hide propios (están en la plantilla).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from gui_expr import num
from sheet_engine import Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('kill_list')
SOURCE = 'game/gui/window_kill_list.gui'
ROOT = 'kill_list'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'KillListWindow'
C = f'{W}.GetCharacter'
LIST = 'CharacterSelectionList.GetList'
BUILDING = 'CharacterSelectionList.IsBuildingList'
TITLE = join(["'Muertes de '", f'{C}.GetUINameNoTooltip'])
KILLS = character_list.candidates('kill_rows', LIST, extra='Character.GetDeathReasonHideKiller',
                                  more='Character.GetDeathOrBirthDateInfo', person=True,
                                  available=f'Not({BUILDING})', person_then=(f'{W}.Close',))
CATEGORIES = (
    Category('kills', TITLE, (
        Scalar('heading', join([TITLE, f"Select_CString({BUILDING}, '', Concatenate(': ', {num(f'GetDataModelSize({LIST})')}))"])),
        Scalar('building', "'Cargando la lista'", BUILDING),
        KILLS,
    ), empty="'Ninguna muerte que conozcas.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_kill_list_sheet', identity=f'UIntToString({C}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = ('name = "kill_list"', 'datacontext = "[KillListWindow.GetKills]"', 'text = "KILL_LIST"',
           'onclick = "[KillListWindow.Close]"', 'datamodel = "[CharacterSelectionList.GetList]"',
           'text = CHARACTER_DEAD_TOOLTIP_HIDE_KILLER')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la instancia «kill_list»; la plantilla no se toca."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    from gui_source import apply_edits, parse
    SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing,
                                 '\n' + main_tab_sheet.beat(SHEET) + '\n' + SHEET.window_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro en F1 sobre «Muertes» (Modificadores y muertes)',
                                              'person': 'Intro (ficha F1 del personaje)',
                                              'close': 'Escape (nativo, vuelve a F1)'})
