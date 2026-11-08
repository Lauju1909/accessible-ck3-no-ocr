"""Adaptación conjunta de window_activity_list.gui (0.7.15), como county_view.

El archivo tiene tres ventanas del juego, cada una con su hoja: la lista (`activity_list`, activity_list_sheet; apertura
por IsGameViewOpen), el detalle de celebrar (`activity_list_detail_host`, activity_host_sheet) y la invitación
(`activity_list_detail_invite`, activity_invite_sheet), ambas con apertura por _show/_hide. build_mod escribe la
ventana de cada hoja y la última sobrescribe a las demás: las tres devuelven la misma combinación.
"""
from __future__ import annotations

from pathlib import Path

import main_tab_sheet
from gui_source import apply_edits, parse

RELATIVE = 'game/gui/window_activity_list.gui'


def sheets() -> tuple:
    """(hoja, raíz, marcas, apertura por _show/_hide)."""
    import activity_host_sheet
    import activity_invite_sheet
    import activity_list_sheet
    return ((activity_list_sheet.SHEET, activity_list_sheet.ROOT, activity_list_sheet.MARKERS, False),
            (activity_host_sheet.SHEET, activity_host_sheet.ROOT, activity_host_sheet.MARKERS, True),
            (activity_invite_sheet.SHEET, activity_invite_sheet.ROOT, activity_invite_sheet.MARKERS, True))


def adapt(source: str, session: str) -> str:
    tree = parse(source)
    edits = []
    for sheet, root, markers, lifecycle in sheets():
        block = main_tab_sheet.root_block(source, root)
        for marker in markers:
            if marker not in source:
                raise ValueError(f'Estructura nativa de {root} no reconocida: {marker}')
        sheet.check_shortcuts(tree)
        if lifecycle:
            edits += main_tab_sheet.lifecycle(source, root, sheet.v('open'))
        edits.append((block.closing, block.closing, '\n' + sheet.window_widgets(session)))
    return apply_edits(source, edits)


def window(game: Path, session: str, bindings: dict[str, str]) -> dict[str, str]:
    source = (game / RELATIVE).read_text(encoding='utf-8-sig')
    gui = game / 'game/gui'
    for sheet, *_ in sheets():
        problems = sheet.audit(source, gui, bindings)
        if problems:
            raise ValueError(f'Atajos nativos sin declarar en {RELATIVE} ({sheet.window}): {problems}')
    text = adapt(source, session)
    for sheet, *_ in sheets():
        text = sheet.announce_native(text, gui, bindings)
    return {RELATIVE.removeprefix('game/'): text}
