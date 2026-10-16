"""Legados de una dinastía (dynasty_legacy_window, window_dynasty_legacy.gui) con el motor de hojas (0.5.8, AACLG1).

Se abre con Intro sobre «Legados» en la categoría Dinastía de la hoja de casa y dinastía (OpenGameViewData, el botón
de legados nativo). Una categoría con la cabecera (renombre y coste del siguiente legado), cuántos legados hay
desbloqueados, la explicación del juego y los legados como lista de dos niveles: cada legado con sus perks. Un perk
dice si está desbloqueado, si se puede desbloquear o por qué no; Mayús+V da su efecto y su coste. Intro sobre un perk
desbloqueable llama a DynastyView.SelectPerk, como el botón nativo, y el juego abre su confirmación (la hoja de
confirmaciones la lee). Escape cierra (nativo) y vuelve a la casa.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num, whole
from sheet_engine import Act, Category, NestedRows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('legacy')
SOURCE = 'game/gui/window_dynasty_legacy.gui'
ROOT = 'dynasty_legacy_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'DynastyView'
D = 'Dynasty'
LEGACY = 'DynastyLegacy'
PERK = 'DynastyPerk'
UNLOCKED = f'{D}.HasPerk({PERK}.Self)'
SELECTABLE = f'{W}.CanSelectPerk({PERK}.Self)'
TITLE = join(["'Legados dinásticos '", f'{D}.GetBaseNameNoTooltip'])
# Las explicaciones del juego (DYNASTY_VIEW_SHOW_LEGACY_EXPLANATION_*) usan contexto: no pueden pasar por Localize.
EXPLANATION = join([
    "'Todos los miembros de la dinastía '", f'{D}.GetBaseNameNoTooltip',
    "' reciben los efectos de estos legados. Conseguir uno nuevo cuesta más renombre cada vez. '",
    "Select_CString(GetPlayer.IsDynast, 'Como dinasta, puedes gastar renombre para desbloquear legados.', "
    "'Al no ser dinasta, no puedes gastar renombre para desbloquear legados.')"])
PROGRESS = join(["'Progreso: '", whole(f'{D}.GetPrestige'), "' de '", num(f'{D}.GetNextPerkCost'),
                 "' de renombre para el siguiente legado'"])
# Estado de un perk: sin condiciones solapadas (Select_CString no cortocircuita, pero ninguna función falla sin perk).
PERK_STATE = (f"Select_CString({UNLOCKED}, 'desbloqueado', Select_CString({SELECTABLE}, 'se puede desbloquear. Intro: desbloquear', "
              "'bloqueado'))")
PERK_DETAIL = join([f'{PERK}.GetEffectDescription({D}.GetDynast)', "'. '",
                    f'{W}.CanSelectPerkDesc({PERK}.Self)', f'{PERK}.GetCostString(GetPlayer)'])
CATEGORIES = (
    Category('legacy', TITLE, (
        Scalar('heading', join([TITLE, "'. Renombre: '", whole(f'{D}.GetPrestige'), "'. Coste del siguiente legado: '",
                                num(f'{D}.GetNextPerkCost')]), detail=PROGRESS),
        Scalar('unlocked', join(["'Legados desbloqueados: '", num(f'{W}.GetTotalUnlockedPerks')])),
        Scalar('explanation', EXPLANATION),
        NestedRows('legacies', f'{W}.GetLegacies',
                   join([f'{LEGACY}.GetName', "': '", num(f'{W}.GetUnlockedPerkCountForTrack({LEGACY}.Self)'), "' de '",
                         num(f'GetDataModelSize({LEGACY}.GetPerks)'), "' desbloqueados'"]),
                   f'{LEGACY}.GetPerks',
                   join([f'{PERK}.GetNameNoTooltip', "', '", PERK_STATE]),
                   detail=f'{LEGACY}.GetDesc', child_detail=PERK_DETAIL,
                   child_action=Act(f'{W}.SelectPerk({PERK}.Self)', enabled=SELECTABLE,
                                    reason=f'{W}.CanSelectPerkDesc({PERK}.Self)', reread=False)),
    ), empty="'Sin legados.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_legacy_sheet', identity=f'UIntToString({D}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, foreign_roots=('dynasty_perk_confirmation_popup',))
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[DynastyView.GetDynasty]"', 'text = "DYNASTY_VIEW_HEADING"', 'onclick = "[DynastyView.Close]"',
           'datamodel = "[DynastyView.GetLegacies]"', 'onclick = "[DynastyView.SelectPerk( DynastyPerk.Self )]"',
           'text = "[DynastyLegacy.GetName]"')


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella; la confirmación del perk es otra raíz del archivo."""
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro sobre «Legados» en la hoja de casa y dinastía',
                                              'activate': 'Intro sobre un perk desbloqueable (abre la confirmación del juego)',
                                              'close': 'Escape (nativo, vuelve a la casa)'})
