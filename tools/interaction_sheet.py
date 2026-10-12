"""Ventana de interacción genérica (character_interaction_confirmation_window) con el motor de hojas (0.3.7).

514 de las 558 interacciones de personaje usan esta ventana y 87 pistas llevan a
ella (docs/evaluacion-acciones-2026-10-11.md). Contexto
CharacterInteractionConfirmationWindow; las piezas están en interaction_parts.

Orden (decisión del jugador, 12 de octubre de 2026): la interacción y a quién;
los personajes que hay que elegir (lista común, Intro elige); el título,
artefacto u hombres de armas elegidos (elegir otro, lectura pendiente); los
efectos (Ctrl+1…3, pestañas nativas); las opciones (Intro alterna); la
respuesta; el coste; «Enviar: Ctrl+Intro». El botón nativo de enviar hereda
Intro y Alt+C: lo cede mientras la hoja, otra hoja o un evento tienen el foco.

Apertura: el juego crea la ventana para cada interacción (como sus diálogos), así
que se observa con un latido (main_tab_sheet.beat) además de _show/_hide. Su
clase de ventana (probablemente IsInteractionConfirmationWindowOpen) no se ha
comprobado: la sonda AACZ1 la dirá; el registro la excluye del bloqueo.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from sheet_engine import Category, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('interaction')
SOURCE = 'game/gui/interaction_confirmation.gui'
ROOT = 'character_interaction_confirmation_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = parts.W
SEND = f'[{W}.Send]'
HEADING = parts.heading()
CATEGORIES = (
    Category('interaction', f'{W}.GetSendName', (
        HEADING,
        *parts.chosen(),
        *parts.candidates(f'{W}.GetCharacterList.GetList'),
        *parts.targets(),
        parts.scheme(),
        *parts.effects(),
        parts.options(),
        parts.answer(),
        parts.cost(),
        parts.send(),
    ), empty="Localize('NO_CHARACTERS_TO_SELECT')"),
)
# Elegir un personaje oculta la lista y cambiarlo la muestra: el cursor vuelve al principio.
PICKED_JUMP = (f"Select_CString({parts.PICKED}, 'elegido', 'eligiendo')", "'heading'")
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_interaction_sheet',
    identity=join([f'{W}.GetSendName', "'/'", f'UIntToString({W}.GetRecipient.GetID)']),
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(parts.send_act(),), ceded=(SEND,),
    jumps=(PICKED_JUMP, parts.effects_jump()))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'onclick = "{SEND}"', f'enabled = "[{W}.CanSend]"', 'vbox_interaction_character_list = {',
           'hbox_character_interaction_acceptance = {', 'vbox_character_interaction_effects = {',
           f'datamodel = "[{W}.GetOptionItems]"', f'datacontext = "[{W}.GetCharacterList]"',
           f'text = "[{W}.GetCostDescription]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (elegir personaje, alternar opción, cambiar elegido)',
                                              'confirm': 'Ctrl+Intro (enviar; el botón nativo cede Intro)',
                                              'effects': 'Ctrl+1…3 (nativo: efectos al aceptar, bajo veto, al rechazar)',
                                              'close': 'Escape (nativo)'})
