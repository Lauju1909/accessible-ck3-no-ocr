"""Memorias de un personaje (memories_window, window_memories.gui) con el motor de hojas (0.3.9).

Investigación en docs/investigacion-memorias-2026-10-12.md. La ventana se abre con
el botón de memorias de la cabecera de F1 (en el juego solo aparece al pasar el
ratón por el retrato): el mod la abre con el elemento «Memorias» de la categoría
Identidad de F1 (ToggleGameViewData('memories', …), como el botón).

Decisiones del jugador (12 de octubre de 2026): se abre desde un elemento de F1;
el orden es el del juego (Intro sobre «Orden» lo invierte); se ofrece «Copiar al
portapapeles» como acción explícita y anunciada; sin filtro por categoría.

Orden: «Memorias de Harold» (Mayús+V: la fecha de nacimiento o de muerte); si ha
muerto, la causa y la fecha; el orden; copiar; los recuerdos («fecha: descripción»,
Mayús+V: el tipo y, si caduca, hasta cuándo dura); fijar la ventana. Escape cierra
(nativo) y vuelve a F1.

Apertura con latido: la raíz usa Animation_ShowHide_Standard, sin _show/_hide
propios, como el menú de interacciones. Su clase de ventana no se ha comprobado (la
sonda AACZ1 lo dirá); las clases centrales no la bloquean.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('memories')
SOURCE = 'game/gui/window_memories.gui'
ROOT = 'memories_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
M = 'MemoriesWindow'
C = f'{M}.GetCharacter'
MEMORY = 'CharacterMemory'
# CHARACTER_HAS_NO_MEMORIES usa Character como contexto: se monta con la función.
EMPTY = f"Select_CString({C}.IsAlive, 'Aún no ha pasado nada reseñable…', 'Estos recuerdos se han perdido en el tiempo…')"
ORDER = f"Select_CString({M}.IsListOrderDescending, 'más recientes primero', 'más antiguos primero')"
# Un recuerdo con duración dice hasta cuándo; GetEndDate de uno sin duración es una fecha vacía.
MEMORY_DETAIL = join([f'{MEMORY}.GetName',
                      f"Select_CString({MEMORY}.HasDuration, Concatenate('. Hasta el ', {MEMORY}.GetEndDate.GetString), '')"])
CATEGORIES = (
    Category('memories', join(["'Memorias de '", f'{C}.GetShortUINameNoTooltip']), (
        Scalar('heading', join(["'Memorias de '", f'{C}.GetShortUINameNoTooltip']), detail=f'{C}.GetDeathOrBirthDateInfo'),
        Scalar('death', f'{C}.GetDeathOrBirthDateInfo', f'{C}.IsDeadAndValid'),
        Scalar('order', join(["'Orden: '", ORDER, "'. Intro: invertir'"]),
               action=Act(f'{M}.ToggleListOrder', said=join(["'Orden: '", f"Select_CString({M}.IsListOrderDescending, "
                                                                          f"'más antiguos primero', 'más recientes primero')"]))),
        Scalar('copy', "Concatenate(Localize('COA_DESIGNER_COPY_TO_CLIPBOARD_BUTTON'), ': Intro')",
               f'Not(IsDataModelEmpty({M}.GetFilteredMemories))',
               detail="'Copia todos los recuerdos con su fecha, para leerlos en un editor de texto.'",
               action=Act(f'{M}.CopyMemoriesToClipboard', said="'Memorias copiadas al portapapeles.'")),
        Rows('memory_rows', f'{M}.GetFilteredMemories',
             join([f'{MEMORY}.GetCreationDate.GetString', "': '", f'{MEMORY}.GetDescription']), MEMORY_DETAIL),
        Scalar('none', EMPTY, f'IsDataModelEmpty({M}.GetFilteredMemories)'),
        Scalar('pin', f"Select_CString({M}.IsPinned, 'Ventana fijada. Intro: dejar de fijar', 'Fijar la ventana: Intro')",
               detail="Localize('MEMORIES_WINDOW_PIN_IT')",
               action=Act(f'{M}.TogglePinned', said=f"Select_CString({M}.IsPinned, 'Ventana sin fijar.', 'Ventana fijada.')")),
    )),
)
# Al invertir el orden el cursor va al principio de la lista y la lee.
ORDER_JUMP = (f"Select_CString({M}.IsListOrderDescending, 'desc', 'asc')", "'memory_rows/0'")
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_memories_sheet', identity=f'UIntToString({C}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, jumps=(ORDER_JUMP,))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'datacontext = "[{C}]"', 'using = Animation_ShowHide_Standard', 'text = "MEMORIES_WINDOW_HEADING"',
           f'onclick = "[{M}.CopyMemoriesToClipboard]"', f'onclick = "[{M}.TogglePinned]"',
           f'onclick = "[{M}.ToggleListOrder]"', f'datamodel = "[{M}.GetFilteredMemories]"',
           'text = "MEMORIES_WINDOW_ENTRY"', 'text = "CHARACTER_HAS_NO_MEMORIES"')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la raíz; sin _show/_hide propios, no hay marca de ciclo de vida."""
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
                                   shortcuts={'open': 'Intro en F1 sobre «Memorias» (Identidad)',
                                              'activate': 'Intro (orden, copiar al portapapeles, fijar)',
                                              'close': 'Escape (nativo, vuelve a F1)'})
