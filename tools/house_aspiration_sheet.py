"""Aspiración de casa (window_house_aspiration, window_house_aspiration.gui) con el motor de hojas (0.5.8, AACHA1).

Se abre con Intro sobre «Aspiración de casa» en la categoría Casa de la hoja de casa y dinastía
(ToggleGameViewData('house_aspiration_window', …), el botón de cambiar de la casa; solo el jefe de la casa puede).
Las dos disposiciones de la ventana (aspiraciones especiales y por defecto) comparten los datos del juego, y la hoja
lee esos datos: la aspiración actual y las disponibles (Intro elige una), los niveles de la elegida (Intro elige
el nivel; Mayús+V lo describe), el enfriamiento, los avisos y el coste. Lo que gasta o cambia la casa va con
Ctrl+Intro, que anuncia el motivo cuando el juego no lo permite: «Cambiar aspiración» (o «Mejorar» si la elegida ya
es la actual y tiene varios niveles). El juego abre su confirmación (CreateCommandPopup) y la ventana se cierra.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, num
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('house_aspiration')
SOURCE = 'game/gui/window_house_aspiration.gui'
ROOT = 'window_house_aspiration'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HouseAspirationWindow'
H = 'DynastyHouse'
SELECTED = f'{W}.GetHouseAspiration'
CONFIRM = f'{W}.ConfirmHouseAspiration'
UPGRADE = f'{W}.UpgradeHouseAspiration'
MULTIPLE = f'{SELECTED}.HasMultipleLevels'
IS_CURRENT = f'{W}.IsCurrentHouseAspirationSelected'
UPGRADING = f'And({IS_CURRENT}, {MULTIPLE})'
TITLE = join(["'Aspiración de la casa '", f'{H}.GetBaseNameNoTooltip'])
CURRENT = join(["'Aspiración actual: '", f'{H}.GetHouseAspirationFlavorNameNoTooltip', "', nivel '",
                num(f'{H}.GetHouseAspirationLevelIndex')])
ASPIRATIONS = Rows(
    'aspirations', f'{W}.GetAvailableHouseAspirations',
    join(['HouseAspiration.GetName', f"Select_CString(ObjectsEqual(HouseAspiration.Self, {SELECTED}), ', elegida', '')",
          "'. Intro: elegir'"]),
    'HouseAspiration.GetHouseAspirationChangeEffectDesc',
    action=Act(f'{W}.SelectHouseAspiration(HouseAspiration.Self)', reread=False,
               said=join(["'Elegida: '", 'HouseAspiration.GetName'])))
LEVELS = Rows(
    'levels', f'{SELECTED}.GetLevels',
    join([f'{SELECTED}.GetLevelName({INDEX})', f"Select_CString({W}.IsSelectedLevelIndex({INDEX}), ', elegido', '')",
          f"Select_CString(And({IS_CURRENT}, EqualTo_int32({INDEX}, {H}.GetHouseAspirationLevelIndex)), ', el actual', '')",
          "'. Intro: elegir'"]),
    f'{SELECTED}.GetLevelDesc({H}.Self, {INDEX})',
    available=MULTIPLE,
    action=Act(f'{W}.SetSelectedLevelIndex({INDEX})', reread=False,
               said=join(["'Nivel elegido: '", f'{SELECTED}.GetLevelName({INDEX})'])))
CHANGE = Scalar(
    'change', join(["'Cambiar la aspiración. Ctrl+Intro'",
                    f"Select_CString(IsValidCommand({CONFIRM}), '', Concatenate('. No disponible: ', GetCommandDesc({CONFIRM})))"]),
    f'And({W}.CanEdit, Not({UPGRADING}))', f'{SELECTED}.GetHouseAspirationChangeEffectDesc',
    ctrl=(Act(f'CreateCommandPopup( {CONFIRM} )', enabled=f'IsValidCommand({CONFIRM})', reason=f'GetCommandDesc({CONFIRM})',
              reread=False, then=(f'{W}.Close',)),))
UPGRADE_ROW = Scalar(
    'upgrade', join(["'Mejorar la aspiración. Ctrl+Intro'",
                     f"Select_CString(IsValidCommand({UPGRADE}), '', Concatenate('. No disponible: ', GetCommandDesc({UPGRADE})))"]),
    f'And({W}.CanEdit, {UPGRADING})', f'{SELECTED}.GetHouseAspirationUpgradeEffectDesc',
    ctrl=(Act(f'CreateCommandPopup( {UPGRADE} )', enabled=f'IsValidCommand({UPGRADE})', reason=f'GetCommandDesc({UPGRADE})',
              reread=False, then=(f'{W}.Close',)),))
CATEGORIES = (
    Category('aspiration', TITLE, (
        Scalar('heading', join([TITLE, "'. '", CURRENT])),
        Scalar('alert', "'La aspiración de la casa está inactiva.'", f'{H}.IsHouseAttributeInactive'),
        Scalar('cooldown', join(["'Enfriamiento: '", f'{W}.GetSelectedHouseAspirationCooldown']),
               f'{W}.ShouldShowCooldownNotification'),
        Scalar('cost', join(["'Coste: '", f'{W}.GetSelectedHouseAspirationCostDesc']), f'{W}.HasSelectedHouseAspirationCost'),
        Scalar('read_only', "'Solo el jefe de la casa puede cambiarla.'", f'Not({W}.CanEdit)'),
        ASPIRATIONS, LEVELS, CHANGE, UPGRADE_ROW,
    ), empty="'Sin aspiraciones.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_house_aspiration_sheet', identity=f'UIntToString({H}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    # Los botones nativos de cambiar y mejorar llevan Intro y Alt+C: con la hoja en foco son de la hoja (Ctrl+Intro).
    ceded=(f'[CreateCommandPopup( {CONFIRM} )]', f'[CreateCommandPopup( {UPGRADE} )]'))
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[HouseAspirationWindow.GetDynastyHouse]"', 'onclick = "[HouseAspirationWindow.Close]"',
           'datamodel = "[HouseAspirationWindow.GetAvailableHouseAspirations]"',
           'onclick = "[HouseAspirationWindow.SelectHouseAspiration( HouseAspiration.Self )]"',
           'onclick = "[CreateCommandPopup( HouseAspirationWindow.ConfirmHouseAspiration )]"',
           'onclick = "[CreateCommandPopup( HouseAspirationWindow.UpgradeHouseAspiration )]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro sobre «Aspiración de casa» en la hoja de casa y dinastía',
                                              'activate': 'Intro (elegir aspiración o nivel)',
                                              'confirm': 'Ctrl+Intro (cambiar o mejorar; el juego pide confirmación)',
                                              'close': 'Escape (nativo, vuelve a la casa)'})
