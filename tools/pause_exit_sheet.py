"""Salir de la partida desde el menú de pausa (ventana ingame_resign_confirmation, 0.6.3).

Intro sobre «Salir de la partida» del menú hace el clic nativo (PauseMenu.ExitGame) y abre esta confirmación: el texto
(«¿Seguro que quieres salir…? Se perderá todo el progreso no guardado»), la casilla de guardar antes de salir (o el aviso de
Ironman), Salir al menú principal, Salir a escritorio y Cancelar.

A diferencia de guardar y cargar, esta ventana no fija pause_submenu: su apertura es un latido (main_tab_sheet.beat y watch)
y la marca <prefijo>open, como las confirmaciones del juego (game_dialog_sheet). Los estados _show/_hide de la animación
se escriben explícitos para el latido de la ventana; la hoja es de la capa «pause» y no toca el foco de campaña.

**Salir es Ctrl+Intro** (decisión del jugador, 23 de octubre de 2026, y lo irreversible va con Ctrl+Intro): cada botón
dice su tecla. Intro alterna la casilla y cancela; Escape cancela (nativo).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import YES
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('pause_exit')
# GetAutosaveName es CUTF8String: sin convertirla Concatenate descarta el texto en silencio (0.6.4, Alt+F4 sin lectura).
SOURCE = 'game/gui/window_resign_confirmation.gui'
ROOT = 'ingame_resign_confirmation'
NOTICES = ('', 'category', 'nativekey')
R = 'ResignConfirmationWindow'
IRONMAN = 'IsIronmanEnabled'
SEGMENTS = (
    Scalar('text', f'{R}.GetText', f'Not(StringIsEmpty({R}.GetText))'),
    Scalar('autosave', f"Select_CString({IRONMAN}, Concatenate('Se guardará la partida como ', GetString_CUTF8String(GetAutosaveName)), "
                                 f"Concatenate('Guardar la partida como ', Concatenate(GetString_CUTF8String(GetAutosaveName), Select_CString({R}.ShouldSave, ': sí', ': no'))))",
           f'Or({R}.IsShowSave, {IRONMAN})', action=Act(f'{R}.ToggleShouldSave', enabled=f'Not({IRONMAN})',
                                                        reason="'Con Ironman la partida se guarda siempre'")),
    Scalar('menu', join(["Localize('RESIGN')", "', tecla Control Intro'"]), YES,
           ctrl=(Act(f'{R}.OnMenu', reread=False, said="'Saliendo al menú principal'"),)),
    Scalar('desktop', join(["Localize('EXIT_TO_DESKTOP')", "', tecla Control Intro'"]),
           ctrl=(Act(f'{R}.OnDesktop', reread=False, said="'Saliendo al escritorio'"),)),
    Scalar('cancel', join(["Localize('CANCEL')", "', tecla Escape'"]), action=Act(f'{R}.Cancel', reread=False)),
)
CATEGORIES = (Category('exit_window', "Localize('EXIT')", SEGMENTS, empty="'Salir vacío.'"),)
SHEET = Sheet(
    **sheet_options(SPEC), root=R, root_widget='aac_pause_exit_sheet', identity="'exit'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = ('using = Animation_ShowHide_Quick', f'onclick = "[{R}.OnMenu]"', f'onclick = "[{R}.OnDesktop]"',
           f'onclick = [{R}.Cancel]', f'onclick = "[{R}.ToggleShouldSave]"', 'shortcut = "close_window"',
           f'text = "[{R}.GetText]"')
SHOW_HIDE = '''state = {{
		name = _show
		using = Animation_FadeIn_Quick
		{show}
	}}

	state = {{
		name = _hide
		using = Animation_FadeOut_Quick
		{hide}
	}}'''


def adapt_window(source: str, session: str) -> str:
    """Estados _show/_hide explícitos con la marca de apertura, latido y hoja al final de la raíz."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    using = [p for p in block.properties if p.key == 'using' and p.value == 'Animation_ShowHide_Quick']
    if len(using) != 1:
        raise ValueError(f'Animación de {ROOT} no reconocida.')
    states = SHOW_HIDE.format(show=set_value(SHEET.v('open'), "'yes'", 'on_start'),
                              hide=set_value(SHEET.v('open'), "''", 'on_start'))
    SHEET.check_shortcuts(parse(source))
    widgets = main_tab_sheet.beat(SHEET) + '\n' + SHEET.window_widgets(session)
    return apply_edits(source, [(using[0].start, using[0].end, states), (block.closing, block.closing, '\n' + widgets)])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'items': 'Arriba/Abajo', 'open': 'Intro (casilla de guardar, cancelar)',
                                              'exit': 'Ctrl+Intro (salir al menú principal o a escritorio)',
                                              'close': 'Escape (nativo, cancela)'})
