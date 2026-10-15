"""Adaptación conjunta de window_county_view.gui (0.5.2, fase 2).

El archivo tiene tres ventanas del juego, cada una con su hoja: la vista de condado (`holding_view`, county_sheet),
la construcción de edificios (`holding_tracks_view`, county_building_sheet) y la elección del tipo de una posesión
nueva (`holding_type_selection_view`, holding_type_sheet); además `province_navigation` añade la lectura de
provincias a la primera. build_mod escribe cada ventana de cada hoja del registro y la última sobrescribe a las
demás, así que todas escriben el mismo resultado: la combinación de las cuatro adaptaciones, con una sola
auditoría de atajos y los avisos y cesiones de teclas de cada hoja.
"""
from __future__ import annotations

from pathlib import Path

import main_tab_sheet
import province_navigation
from gui_source import apply_edits, parse

RELATIVE = 'game/gui/window_county_view.gui'
VIEW, TRACKS, TYPES = 'holding_view', 'holding_tracks_view', 'holding_type_selection_view'


def sheets() -> tuple:
    """Las tres hojas con su raíz y si la ventana tiene su propio _show/_hide (la de tipos no: late)."""
    import county_building_sheet
    import county_sheet
    import holding_type_sheet
    return ((county_sheet.SHEET, VIEW, county_sheet.MARKERS, True),
            (county_building_sheet.SHEET, TRACKS, county_building_sheet.MARKERS, True),
            (holding_type_sheet.SHEET, TYPES, holding_type_sheet.MARKERS, False))


def adapt(source: str, session: str) -> str:
    """Lectura de provincias y las tres hojas, todas calculadas sobre el original y aplicadas de una vez."""
    tree = parse(source)
    edits = list(province_navigation.view_edits(source, session))
    for sheet, root, markers, lifecycle in sheets():
        block = main_tab_sheet.root_block(source, root)
        for marker in markers:
            if marker not in source:
                raise ValueError(f'Estructura nativa de {root} no reconocida: {marker}')
        sheet.check_shortcuts(tree)
        widgets = sheet.window_widgets(session)
        if lifecycle:
            edits += main_tab_sheet.lifecycle(source, root, sheet.v('open'))
        else:
            widgets = main_tab_sheet.beat(sheet) + '\n' + widgets
        edits.append((block.closing, block.closing, '\n' + widgets))
    return apply_edits(source, edits)


def window(game: Path, session: str, bindings: dict[str, str]) -> dict[str, str]:
    """La ventana adaptada: auditoría de atajos de cada hoja y avisos de sus teclas nativas."""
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
