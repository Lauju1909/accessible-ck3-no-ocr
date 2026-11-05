"""Llamada a la guerra recibida (call_ally_interaction_notification_window) con el motor de hojas (0.3.9).

Además de lo común (proposal_parts), los bandos de la guerra
(CallAllyInteractionNotificationWindow): el aliado principal y los demás aliados,
el enemigo principal y los demás enemigos, cada uno con su nombre. Mayús+V sobre
Rechazar: lo que pasa si rechazas (GetRejectEffectDescription), cuando el juego
lo dice.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
import proposal_parts as pp
from sheet_engine import Category, Rows, Scalar, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('call_ally_proposal')
N = pp.N
W = 'CallAllyInteractionNotificationWindow'
REJECT_DETAIL = f"Select_CString({W}.HasRejectEffectDescription, {W}.GetRejectEffectDescription, '')"


def side(key: str, label: str, primary: str, others: str) -> tuple[Scalar, Rows]:
    """«Aliados: Ragnar» y, después, cada uno de los demás aliados de ese bando."""
    return (Scalar(key, join([f"Localize('{label}')", "': '", parts.name(primary)]), f'{primary}.IsValid'),
            Rows(f'{key}_others', others, parts.name('Character'), available=f'{primary}.IsValid'))


CATEGORIES = (
    Category('call_ally_proposal', f'{N}.GetContextName', (
        pp.title(),
        pp.letter(),
        *side('allies', 'WAR_ALLIES', f'{W}.GetPrimaryAlly', f'{W}.GetSecondaryAllies'),
        *side('enemies', 'WAR_ENEMIES', f'{W}.GetPrimaryEnemy', f'{W}.GetSecondaryEnemies'),
        *pp.effects(),
        *pp.answers(REJECT_DETAIL),
    )),
)
SHEET = pp.ProposalSheet(
    **sheet_options(SPEC), root=N, root_widget='aac_call_ally_proposal_sheet', identity=pp.IDENTITY,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=pp.NOTICES, ceded=(pp.ACCEPT,), jumps=(pp.effects_jump(),))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
WINDOWS = (
    ('game/gui/interaction_call_ally_notification_window.gui', 'call_ally_interaction_notification_window',
     (f'onclick = "{pp.ACCEPT}"', f'onclick = "[{N}.Reject]"', 'vbox_sender_portrait_message = {',
      f'datamodel = "[{W}.GetSecondaryAllies]"', f'datamodel = "[{W}.GetSecondaryEnemies]"',
      f'datacontext = "[{W}.GetPrimaryAlly]"', f'datacontext = "[{W}.GetPrimaryEnemy]"',
      'vbox_character_interaction_effects = {', f'onclick = "{pp.CALL_ALLY_CLOSE}"'), (pp.ACCEPT, pp.CALL_ALLY_CLOSE)),
)
SOURCE = WINDOWS[0][0]


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return pp.build(SHEET, WINDOWS, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts=dict(pp.SHORTCUTS))
