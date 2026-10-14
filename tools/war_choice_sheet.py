"""Llamar a la guerra e intervenir en una guerra con el motor de hojas (0.4.2, AACCW1).

Dos ventanas de interacción casi iguales (docs/llamar-intervenir-guerra-0.4.2.md):
- call_ally_interaction_window (interaction_call_ally.gui), contexto propio
  CallAllyInteractionWindow: Llamar a la guerra, a seguidor, a miembro de la dinastía o
  de la casa, Pedir asistencia militar y bargain_fealty (6 interacciones). También la
  abren cuatro alertas de Pistas (llamar a un aliado, a la dinastía, a la casa, a un
  tributario).
- interfere_in_war_interaction_window (interaction_interfere_in_war.gui), contexto
  propio InterfereInWarInteractionWindow: Ofrecer unirse a la guerra, Proteger vasallo,
  Detener guerra de vasallos, Exigir la rendición, Ofrecer asistencia militar, Imponer
  tregua (6 interacciones).

Las dos tienen la raíz en CharacterInteractionConfirmationWindow (heading, efectos,
opciones, respuesta y enviar de interaction_parts) y una lista de guerras con el mismo
tipo de elemento (GetWar, IsSelected, IsEnabled, GetTooltip, OnClick). Una sola hoja
con una variante por ventana (main_tab_sheet.build_windows): las mismas claves, cada
una con las expresiones de su contexto.

Orden, el de la ventana: la interacción y a quién; la descripción; las guerras
(«Guerra por Viken, elegida»; Mayús+V: el tooltip del juego; Intro elige como el clic
y relee la guerra; el cursor se queda); los efectos (Ctrl+1…3 nativos); las opciones
(solo llamar a la guerra); la respuesta; «Llamar a la guerra: Ctrl+Intro» (el botón
nativo cede Intro). Decisiones del jugador (14 de octubre de 2026): el cursor no salta
al elegir, Mayús+V sobre una guerra es solo el tooltip del juego y la hoja declara
desde el principio las clases de ventana y el modo de la interfaz de declarar guerra
(lección de 0.4.1).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from gui_expr import YES
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('war_choice')
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = parts.W
NO = "'(bool)no'"
CALL_ALLY = 'CallAllyInteractionWindow'
INTERFERE = 'InterfereInWarInteractionWindow'
IDENTITY = join([f'{W}.GetSendName', "'/'", f'UIntToString({W}.GetRecipient.GetID)'])
# INTERFERE_IN_WAR_DESCRIPTION tiene el contexto Character del destinatario (text_single con su
# datacontext): fuera de él fallaría. Se rehace con sus datos, como los avisos de declarar guerra.
INTERFERE_DESCRIPTION = join(["'Selecciona una de las guerras de '", f'{W}.GetRecipient.GetShortUIName'])


def wars(window: str, item: str, empty: str) -> tuple[Scalar, Rows]:
    """«Sin guerras para seleccionar» o cada guerra; Intro hace el clic (o dice el motivo) y la relee."""
    war = f'{item}.GetWar.GetName'
    text = join([war, parts.optional(f'{item}.IsSelected', "', elegida'"),
                 parts.optional(f'Not({item}.IsEnabled)', "', no disponible'")])
    return (Scalar('no_wars', f"Localize('{empty}')", f'Not({window}.HasWars)'),
            Rows('wars', f'{window}.GetWarItems', text, f'{item}.GetTooltip',
                 action=Act(f'{item}.OnClick', enabled=f'{item}.IsEnabled', reason=f'{item}.GetTooltip')))


def variant(window: str, item: str, description: str, empty: str, options: str) -> Sheet:
    """La hoja de una de las dos ventanas; «options» es la condición de las opciones (no en intervenir)."""
    send = f'{window}.Send'
    enabled, reason = f'{window}.CanSendOffer', f'{window}.GetSendOfferTooltip'
    categories = (
        Category('war_choice', f'{W}.GetSendName', (
            parts.heading(),
            Scalar('description', description),
            *wars(window, item, empty),
            *parts.effects(YES),
            parts.options(options),
            parts.answer(),
            parts.send(shown=YES, enabled=enabled, reason=reason),
        )),
    )
    return Sheet(
        **sheet_options(SPEC), root=window, root_widget='aac_war_choice_sheet', identity=IDENTITY,
        categories=categories, tabs=(), fixed_count=1, notices=NOTICES,
        confirm=(parts.send_act(send, enabled=enabled, reason=reason),), ceded=(f'[{send}]',),
        jumps=(parts.effects_jump(),))


CALL_ALLY_SHEET = variant(CALL_ALLY, 'CallAllyWarItem', f'{CALL_ALLY}.GetCallAllyDescription', 'CALL_ALLY_NO_WARS',
                          f'{W}.HasOptions')
INTERFERE_SHEET = variant(INTERFERE, 'InterfereInWarWarItem', INTERFERE_DESCRIPTION, 'INTERFERE_IN_WAR_NO_WARS', NO)
SHEET = CALL_ALLY_SHEET
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)


def markers(window: str, item: str) -> tuple[str, ...]:
    return (f'onclick = "[{window}.Send]"', f'enabled = "[{window}.CanSendOffer]"',
            f'tooltip = "[{window}.GetSendOfferTooltip]"', f'datamodel = "[{window}.GetWarItems]"',
            f'onclick = "[{item}.OnClick]"', f'enabled = "[{item}.IsEnabled]"', f'tooltip = "[{item}.GetTooltip]"',
            f'datacontext = "[{window}.GetCharacterInteractionConfirmationWindow]"',
            'vbox_character_interaction_effects = {', 'hbox_character_interaction_acceptance = {',
            'text_multi_on_decline_summary = {}')


WINDOWS = (
    ('game/gui/interaction_call_ally.gui', 'call_ally_interaction_window',
     markers(CALL_ALLY, 'CallAllyWarItem') + (f'text = "[{CALL_ALLY}.GetCallAllyDescription]"', 'vbox_interaction_options = {',
                                              'text = "CALL_ALLY_NO_WARS"'),
     CALL_ALLY_SHEET),
    ('game/gui/interaction_interfere_in_war.gui', 'interfere_in_war_interaction_window',
     markers(INTERFERE, 'InterfereInWarWarItem') + ('text = "INTERFERE_IN_WAR_DESCRIPTION"', 'text = "INTERFERE_IN_WAR_NO_WARS"'),
     INTERFERE_SHEET),
)
SOURCE = WINDOWS[0][0]


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build_windows(SHEET, WINDOWS, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (elegir la guerra, alternar una opción)',
        'effects': 'Ctrl+1…3 (nativo: efectos al aceptar, bajo veto, al rechazar)',
        'confirm': 'Ctrl+Intro (enviar; el botón nativo cede Intro)', 'close': 'Escape (nativo)'})
