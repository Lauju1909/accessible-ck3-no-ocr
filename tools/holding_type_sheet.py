"""Elección del tipo de una posesión nueva (holding_type_selection_view, window_county_view.gui) con el motor de hojas
(0.5.2, AACHY1).

La abre Intro sobre «Baronía sin posesión» en la vista de condado (`HoldingView.OnConstructHoldingClick`). Lista los tipos
de posesión (`HoldingView.GetHoldingTypeItems`): Ctrl+Intro construye el elegido (el clic del botón nativo,
`HoldingTypeItem.OnClick`, que cobra y empieza la obra); si no se puede, dice el motivo del juego. Mayús+V lee su tooltip.
Escape (nativo) cierra la ventana y la vista de condado recupera el foco.

La ventana no tiene `_show` ni `_hide` propios (los hereda de la animación): la hoja la detecta con un latido.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('holding_type')
SOURCE = 'game/gui/window_county_view.gui'
ROOT = 'holding_type_selection_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HoldingView'
I = 'HoldingTypeItem'
NAME = f'{I}.GetHoldingType.GetName'
# CK3 1.21: la posesión se construye como distrito y el tooltip pide el personaje (GetTooltip( GetPlayer.Self )).
TOOLTIP = f'{I}.GetTooltip(GetPlayer.Self)'
BUILD = Act(f'{I}.OnClick', enabled=f'{I}.CanConstructDistrict', reason=TOOLTIP,
            said=join(["'Construyendo la posesión: '", NAME]), reread=False)
TYPES = Rows('types', f'{W}.GetHoldingTypeItems', "''", variants=(
    Variant(f'{I}.CanConstructDistrict', join([NAME, "'. Ctrl+Intro: construir'"]), TOOLTIP),
    Variant(f'And(Not({I}.CanConstructDistrict), Not({I}.IsValidForPlayer))',
            join([NAME, "'. No disponible: tipo erróneo para tu gobierno'"]), TOOLTIP),
    Variant(f'And(Not({I}.CanConstructDistrict), {I}.IsValidForPlayer)', join([NAME, "'. No disponible'"]), TOOLTIP)),
    ctrl=(BUILD,))
CATEGORIES = (
    Category('creation', "Localize('CREATE_NEW_HOLDING_HEADING')", (
        Scalar('vassal', "Localize('HOLDING_VIEW_BUILDING_IN_VASSAL')", f'Not(ObjectsEqual({W}.GetHolder, GetPlayer))'),
        TYPES,
    ), empty="'Sin tipos de posesión.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_holding_type_sheet', identity="'holding_type'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, foreign_roots=('holding_view', 'holding_tracks_view'))
VARIABLES = SHEET.variables()
MARKERS = ('datamodel = "[HoldingView.GetHoldingTypeItems]"', 'onclick = "[HoldingTypeItem.OnClick]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import county_view
    return main_tab_sheet.adapt_hud(hud, SHEET, session, beating=True, fresh=True), county_view.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'confirm': 'Ctrl+Intro (construir la posesión elegida)'})
