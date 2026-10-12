"""Propuesta de matrimonio recibida (marriage_interaction_notification_window) con el motor de hojas (0.3.9).

Además de lo común (proposal_parts), la pareja que se propone y los datos del
matrimonio, de MarriageInteractionNotificationWindow.GetMarriageInfo (MarriageInfo
y su MatchOffer, como en concertar matrimonio de 0.3.7): matrimonio o compromiso,
la casa de los hijos, la probabilidad de tener hijos y la consanguinidad con
Mayús+V, y el prestigio que gana cada lado. Sin efectos ni Bloquear: la ventana
no los muestra.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
import proposal_parts as pp
from gui_expr import tenths, whole
from sheet_engine import Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('marriage_proposal')
N = pp.N
INFO = 'MarriageInteractionNotificationWindow.GetMarriageInfo'
OFFER = f'{INFO}.GetBaseOffer'
OURS = f'{OFFER}.GetSecondaryActor'
THEIRS = f'{OFFER}.GetSecondaryRecipient'
MATRILINEAL_DESC = f'{INFO}.GetMatrilinealDesc'
INFO_DETAIL = join([parts.optional(f"Not(EqualTo_string({MATRILINEAL_DESC}, ''))", join([MATRILINEAL_DESC, "'. '"])),
                    f'{OFFER}.GetChanceOfChildrenDesc',
                    parts.optional(f'{OFFER}.HasInbreedingRisk', join(["'. '", f'{OFFER}.GetInbreedingDesc']))])


def prestige(character: str, value: str) -> str:
    """MARRIAGE_PRESTIGE_DESC_OUR y _THEIR («X consigue: +50 de prestigio»), montados con sus funciones.

    El valor es CFixedPoint con el formato nativo |+0: entero redondeado con signo.
    """
    return join([f"Select_CString({character}.IsLocalPlayer, 'Tú', {character}.GetShortUINameNoTooltip)",
                 f"Select_CString({character}.IsLocalPlayer, ' consigues: ', ' consigue: ')",
                 f"Select_CString(GreaterThan_int32({tenths(value)}, '(int32)4'), '+', '')", whole(value),
                 "' de prestigio'"])


CATEGORIES = (
    Category('marriage_proposal', f'{N}.GetContextName', (
        pp.title(),
        pp.letter(),
        Scalar('couple', join([f'{INFO}.GetMarriageOrBetrothal', "': '", parts.name(OURS), "' y '", parts.name(THEIRS)]),
               f'And({OURS}.IsValid, {THEIRS}.IsValid)', detail=INFO_DETAIL),
        Scalar('prestige', join([prestige(OURS, f'{OFFER}.GetActorPrestige'), "'. '",
                                 prestige(THEIRS, f'{OFFER}.GetRecipientPrestige')]),
               f'And({OURS}.IsValid, {THEIRS}.IsValid)'),
        *pp.answers(),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=N, root_widget='aac_marriage_proposal_sheet', identity=pp.IDENTITY,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=pp.NOTICES, ceded=(pp.ACCEPT,))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
WINDOWS = (
    ('game/gui/interaction_marriage_notification_window.gui', 'marriage_interaction_notification_window',
     (f'onclick = "{pp.ACCEPT}"', f'onclick = "[{N}.Reject]"', 'vbox_sender_portrait_message = {',
      f'datacontext = "[{INFO}]"', 'datacontext = "[MarriageInfo.GetBaseOffer]"', 'text = "MARRIAGE_PRESTIGE_DESC_OUR"',
      'text = "MARRIAGE_PRESTIGE_DESC_THEIR"', 'vbox_marriage_interaction_marriage_details = {'), (pp.ACCEPT,)),
)
SOURCE = WINDOWS[0][0]


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return pp.build(SHEET, WINDOWS, game, hud, session, bindings)


def contract() -> dict[str, object]:
    shortcuts = {k: v for k, v in pp.SHORTCUTS.items() if k != 'effects'}
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts=shortcuts)
