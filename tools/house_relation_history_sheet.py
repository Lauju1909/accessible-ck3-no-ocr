"""Historia de una relación entre casas (window_house_relation_history, 0.5.8, AACHR1).

Se abre con Intro sobre una relación en «Relaciones de casa» de la hoja de casa y dinastía
(ToggleGameViewData('house_relation_history_window', …), el botón de historia nativo). Solo lectura: la cabecera dice
la relación actual con la casa y cada cambio, del más reciente al más antiguo, su fecha, su descripción, cuánto
cambió y el nivel al que llegó la relación. Escape cierra (nativo) y vuelve a la casa.

Apertura con latido: la ventana no tiene _show/_hide propios (se crea en cada uso).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, balance, num
from sheet_engine import Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('house_relation_history')
SOURCE = 'game/gui/window_house_relation_history.gui'
ROOT = 'window_house_relation_history'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HouseRelationHistoryWindow'
R = 'HouseRelation'
CHANGE = 'HouseRelationChange'
LEFT = f'{W}.GetLeftHouse'
RIGHT = f'{W}.GetRightHouse'
TITLE = join(["'Historia de la relación entre las casas '", f'{LEFT}.GetBaseNameNoTooltip', "' y '",
              f'{RIGHT}.GetBaseNameNoTooltip'])
CHANGES = Rows(
    'changes', f'{R}.GetHistory',
    join([f'{CHANGE}.GetChangeDate.GetString', "': '", f'{CHANGE}.GetDescription',
          f"Select_CString({CHANGE}.NonZeroAmount, Concatenate(', ', {balance(f'{CHANGE}.GetChangeAmount')}), '')",
          f"Select_CString({R}.IsIndexAtRelationChange({INDEX}), Concatenate('. Nivel: ', {CHANGE}.GetLevel.GetName), '')"]))
CATEGORIES = (
    Category('history', TITLE, (
        Scalar('heading', join([TITLE, "'. Relación actual: '", f'{R}.GetLevel.GetName']), detail=f'{R}.GetTooltip'),
        Scalar('count', join([num(f'GetDataModelSize({R}.GetHistory)'),
                    f"Select_CString(EqualTo_int32(GetDataModelSize({R}.GetHistory), '(int32)1'), ' cambio', ' cambios')"])),
        CHANGES,
    ), empty="'Sin cambios.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_house_relation_history_sheet', identity=f'{R}.GetNameNoTooltip',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = ('datacontext = "[HouseRelationHistoryWindow.GetHouseRelation]"', 'onclick = "[HouseRelationHistoryWindow.Close]"',
           'datamodel = "[HouseRelation.GetHistory]"', 'text= "[HouseRelationChange.GetDescription]"')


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
                                   shortcuts={'open': 'Intro sobre una relación en «Relaciones de casa»',
                                              'close': 'Escape (nativo, vuelve a la casa)'})
