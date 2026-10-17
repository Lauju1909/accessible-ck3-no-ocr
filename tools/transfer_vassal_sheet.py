"""Transferir vasallo: piezas compartidas de interacción, envío de TransferVassalWindow (0.5.9)."""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from sheet_engine import Category, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('transfer_vassal')
SOURCE = 'game/gui/interaction_transfer_vassal.gui'
ROOT = 'transfer_vassal_interaction_window'
W = 'TransferVassalWindow'
I = parts.W
SEND = f'{W}.Send'
EXTRA = join([f"Select_CString({W}.IsRightfulLiege(Character.Self), 'Señor legítimo. ', '')",
              "'Fe: '", 'Character.GetFaith.GetName', "'. Cultura: '", 'Character.GetCulture.GetName'])
CATEGORIES = (Category('transfer', f'{I}.GetSendName', (
    parts.heading(), *parts.chosen(),
    *parts.candidates(f'{W}.GetAllianceItems.GetList', extra=EXTRA),
    *parts.effects(), parts.answer(), parts.options(parts.PICKED),
    parts.send(shown=parts.PICKED),
)),)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_transfer_vassal_sheet',
    identity=join([f'{I}.GetSendName', "'/'", f'UIntToString({I}.GetRecipient.GetID)']),
    categories=CATEGORIES, tabs=(), fixed_count=1,
    notices=('', 'open', 'category', 'native', 'nativekey'),
    confirm=(parts.send_act(SEND),), ceded=(f'[{SEND}]',),
    confirm_ready=(parts.PICKED, "'Elige primero el personaje.'"),
    jumps=((f"Select_CString({parts.PICKED}, 'elegido', 'eligiendo')", "'heading'"), parts.effects_jump()))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'datacontext = "[{W}.GetCharacterInteractionConfirmationWindow]"',
           f'datacontext = "[{W}.GetAllianceItems]"', f'onclick = "[{SEND}]"',
           f'enabled = "[{I}.CanSend]"', 'vbox_character_interaction_effects = {')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (elegir o cambiar personaje; alternar opción)',
        'confirm': 'Ctrl+Intro (transferir, con las condiciones del juego)', 'close': 'Escape (nativo)'})
