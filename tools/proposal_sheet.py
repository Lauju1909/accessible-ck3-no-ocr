"""Propuesta recibida genérica e intervenir en una guerra con el motor de hojas (0.3.9).

Dos ventanas con la misma hoja (solo las piezas comunes de proposal_parts):
- character_interaction_notification_window (interaction_notification_window.gui):
  alianza, regalo, invitación… con Aceptar y Rechazar (o Enterado, si se acepta
  sola) y Bloquear cuando el juego lo ofrece.
- interfere_in_war_interaction_notification_window
  (interaction_interfere_in_war_notification.gui): petición de unirte a una guerra
  o de intervenir en ella.

Orden: título; carta del remitente con la firma (Mayús+V: su relación contigo);
efectos (Ctrl+1…3, pestañas nativas); Aceptar, Rechazar o Enterado; Bloquear.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
import proposal_parts as pp
from sheet_engine import Category, sheet_options

SPEC = campaign_sheets.spec('proposal')
N = pp.N
CATEGORIES = (
    Category('proposal', f'{N}.GetContextName', (
        pp.title(),
        pp.letter(),
        *pp.effects(),
        *pp.answers(),
        pp.block(),
    )),
)
SHEET = pp.ProposalSheet(
    **sheet_options(SPEC), root=N, root_widget='aac_proposal_sheet', identity=pp.IDENTITY,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=pp.NOTICES, ceded=pp.CEDED, jumps=(pp.effects_jump(),))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
ANSWER_MARKERS = (f'onclick = "{pp.ACCEPT}"', f'onclick = "[{N}.Reject]"', 'vbox_sender_portrait_message = {',
                  'vbox_character_interaction_effects = {', f'datacontext = "[{pp.EFFECTS}]"')
WINDOWS = (
    ('game/gui/interaction_notification_window.gui', 'character_interaction_notification_window',
     ANSWER_MARKERS + (f'onclick = "{pp.ACKNOWLEDGE}"', f'onclick = "[{N}.Block]"', f'onclick = "{pp.CLOSE}"'),
     pp.CEDED + (pp.CLOSE,)),
    ('game/gui/interaction_interfere_in_war_notification.gui', 'interfere_in_war_interaction_notification_window',
     ANSWER_MARKERS + (f'onclick = "{pp.CLOSE}"',), (pp.ACCEPT, pp.CLOSE)),
)
SOURCE = WINDOWS[0][0]


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return pp.build(SHEET, WINDOWS, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts=dict(pp.SHORTCUTS))
