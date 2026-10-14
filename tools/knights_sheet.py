"""Caballeros (knight_view, window_knights.gui) con el motor de hojas (0.4.4, AACKN1).

Se abre con Intro sobre «Caballeros» en F3 (MilitaryView.ShowKnights). Run 4e372a52: era una
«ventana del juego sin lectura». Cabecera con el número de caballeros y el máximo; después la
lista nativa (MilitaryView.GetKnights): nombre, relación, proeza y el permiso marcado
(Obligar, Permitir o Prohibir, los tres botones de la fila nativa).

Teclas: Intro abre la ficha del personaje; Ctrl+Intro pasa al permiso siguiente (Permitir →
Obligar → Prohibir → Permitir), con las condiciones nativas: a un caballero aclamado no se le
puede prohibir (de Obligar vuelve a Permitir). A un invitado, Ctrl+Intro lo recluta (la
interacción del botón de su fila). Pendientes: galardones y el panel de permisos (proeza
mínima, casas, vasallos).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('knights')
SOURCE = 'game/gui/window_knights.gui'
ROOT = 'knight_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'KnightsView'
M = 'MilitaryView'
C = 'Character'
GUEST = f'{C}.IsGuest'
ACCLAIMED = f'{C}.IsAcclaimedKnight'
STATE = (f"Select_CString({C}.IsKnightForced, Localize('KNIGHTS_VIEW_FORCE'), "
         f"Select_CString({C}.IsKnightDisallowed, Localize('KNIGHTS_VIEW_FORBID'), Localize('KNIGHTS_VIEW_ALLOW')))")
TEXT = join([f'{C}.GetNameNoTooltip',
             f"Select_CString(EqualTo_string({C}.GetRelationToString(GetPlayer), ''), '', Concatenate(', ', {C}.GetRelationToString(GetPlayer)))",
             "', proeza '", num(f"{C}.GetSkill('prowess')"),
             f"Select_CString({ACCLAIMED}, ', caballero aclamado', '')",
             # Run cf37e8ca: «Tu Invitado, …, invitado» repetía la relación; se dice qué hace Ctrl+Intro.
             f"Select_CString({GUEST}, Concatenate(', Ctrl+Intro: ', {C}.GetPlayerInteractionName('recruit_guest_interaction')), "
             f"Concatenate(', ', Concatenate({STATE}, ' marcado')))"])
NAME = f'{C}.GetUINameNoTooltip'
CYCLE = (
    Act(f'{M}.SetKnightForced({C}.Self)', enabled=f'And(Not({GUEST}), {C}.IsKnightDefault)',
        said=join(["Localize('KNIGHTS_VIEW_FORCE')", "': '", NAME])),
    Act(f'{M}.SetKnightDisallowed({C}.Self)', enabled=f'And(Not({GUEST}), And({C}.IsKnightForced, Not({ACCLAIMED})))',
        said=join(["Localize('KNIGHTS_VIEW_FORBID')", "': '", NAME])),
    Act(f'{M}.SetKnightDefault({C}.Self)',
        enabled=f'And(Not({GUEST}), Or({C}.IsKnightDisallowed, And({C}.IsKnightForced, {ACCLAIMED})))',
        said=join(["Localize('KNIGHTS_VIEW_ALLOW')", "': '", NAME])),
    Act(f"{C}.OpenPlayerInteraction('recruit_guest_interaction')",
        enabled=f"And({GUEST}, {C}.IsPlayerInteractionValid('recruit_guest_interaction'))", reread=False),
)
# Mayús+V: el tooltip del botón del permiso marcado (y el aviso nativo de no poder prohibir a un
# aclamado); para un invitado, el de su interacción. SelectLocalization, como la ventana nativa.
DETAIL = (f"Select_CString({GUEST}, {C}.GetPlayerInteractionTooltip('recruit_guest_interaction'), "
          f"Concatenate(SelectLocalization({C}.IsKnightForced, 'KNIGHTS_VIEW_TITLE_FORCE_TT', "
          f"SelectLocalization({C}.IsKnightDisallowed, 'KNIGHTS_VIEW_TITLE_FORBID_TT', 'KNIGHTS_VIEW_TITLE_BY_PROWESS_TT')), "
          f"Select_CString({ACCLAIMED}, Concatenate('. ', Localize('CANNOT_FORBID_ACCLAIMED_KNIGHT')), '')))")
HEADER = join([f"{M}.GetCharacter.Custom('GetValidKnightsHeader')", "': '", num(f'GetDataModelSize({M}.GetKnights)'),
               "'. Caballeros: '", num('GetKnightCount(GetPlayer.Self)'), "' de '", num('GetKnightLimit(GetPlayer.Self)')])
CATEGORIES = (
    Category('knights', "Localize('KV_HEADER')", (
        Scalar('header', HEADER),
        Rows('knight_rows', f'{M}.GetKnights', TEXT, DETAIL,
             person=True, ctrl=CYCLE),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_knights_sheet', identity="'knights'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ('datamodel = "[MilitaryView.GetKnights]"', 'onclick = "[MilitaryView.SetKnightForced( Character.Self )]"',
           'onclick = "[MilitaryView.SetKnightDefault( Character.Self )]"',
           'onclick = "[MilitaryView.SetKnightDisallowed( Character.Self )]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (ficha F1)',
                                              'confirm': 'Ctrl+Intro (siguiente permiso; reclutar invitado)'})
