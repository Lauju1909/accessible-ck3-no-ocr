"""Piezas comunes de las propuestas que te hace el juego (0.3.9).

Cuando otro personaje te envía una interacción (alianza, regalo, matrimonio,
llamada a la guerra…), el juego abre una ventana de notificación con el contexto
CharacterInteractionNotificationWindow: título, carta del remitente con su firma,
efectos (vbox_character_interaction_effects, el mismo tipo que en la interacción
de 0.3.7) y las respuestas. Hay cuatro ventanas
(docs/ventanas-sin-accesibilidad-2026-10-12.md, sección 2): la genérica, la de
intervenir en una guerra (las dos solo con lo común), la de matrimonio y la de
llamada a la guerra (con sus piezas propias). Run 12f7e8cf: aparecieron solas,
con las clases centro e interacción (C1 I1), y F1 las anunció como «Ventana del
juego sin lectura».

Decisiones del jugador (12 de octubre de 2026): al aparecer se anuncia solo el
título; la carta es el primer elemento de la lista. Aceptar, Rechazar, Enterado
y Bloquear son elementos, y Ctrl+Intro hace la acción del elemento enfocado
(las dos respuestas son irreversibles); los botones nativos ceden Intro.
"""
from __future__ import annotations

import copy
from pathlib import Path

import interaction_parts as parts
import main_tab_sheet
from gui_expr import ACTIVE
from sheet_engine import Act, Scalar, Sheet
from shortcut_diagnostics import join

N = 'CharacterInteractionNotificationWindow'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
EFFECTS = f'{N}.GetEffectsDescription'
SHOW_EFFECTS = f'{N}.GetCharacterInteraction.ShowEffectsInNotification'
AUTO = f'{N}.IsAutoAcceptNotification'
ACCEPT = f'[{N}.Accept]'
ACKNOWLEDGE = f'[{N}.Acknowledge]'
IDENTITY = join([f'{N}.GetContextName', "'/'", f'UIntToString({N}.GetSender.GetID)'])
# Los botones nativos de respuesta (button_primary: Intro y Alt+C) ceden mientras la hoja,
# otra hoja o un evento tienen el foco; su acción la hace Ctrl+Intro sobre el elemento.
CEDED = (ACCEPT, ACKNOWLEDGE)
# 0.7.1: la X de la cabecera (Escape, close_window). En la llamada a la guerra cerrar es rechazar (comprobado por el
# jugador); las otras tres ventanas cierran con el Close genérico, sin comprobar desde 0.3.9, y se protegen igual.
CLOSE = f'[{N}.Close]'
CALL_ALLY_CLOSE = '[CallAllyInteractionNotificationWindow.Close]'
ESCAPE_WARNING = join(["'Escape no cierra esta propuesta, para no rechazarla sin querer. Responde con Control Intro sobre '",
                       f'{N}.GetAnswerAcceptText', "' o '", f'{N}.GetAnswerRejectText'])


class ProposalSheet(Sheet):
    """Hoja de propuesta recibida: Escape no responde por el jugador (0.7.1).

    Un jugador desorientado pulsa Escape para volver a la campaña, y la X nativa cerraba la propuesta: en la llamada
    a la guerra, rechazarla. Mientras la propuesta espera respuesta la X no actúa con el mod activo, tenga quien tenga
    el foco, y el Escape de la hoja solo avisa. Las que el juego acepta solas («Enterado») cierran como siempre.
    """

    def cede_guard(self, click: str) -> str:
        if click in (CLOSE, CALL_ALLY_CLOSE):
            return f'And(Or(Not({ACTIVE}), {AUTO}), {self.native_guard()})'
        return super().cede_guard(click)

    def extra_keys(self) -> str:
        return self.button(f'{self.p}escape', 'close_window', f'And({self.live}, Not({AUTO}))',
                           [(self.v('said'), ESCAPE_WARNING)])


def title() -> Scalar:
    """Primer elemento y anuncio de apertura: el título de la ventana («Propuesta de alianza»)."""
    return Scalar('title', f'{N}.GetContextName')


def letter() -> Scalar:
    """La carta del remitente con su firma. Mayús+V: la relación del remitente contigo."""
    text = join([f'{N}.GetNotificationText', "'. '", f'{N}.GetSigned', "' '", f'{N}.GetSignature'])
    return Scalar('letter', text, detail=f'{N}.GetSender.GetRelationToStringExtended(GetPlayer)')


def effects() -> tuple:
    return parts.effects(SHOW_EFFECTS, EFFECTS)


def effects_jump() -> tuple[str, str]:
    return parts.effects_jump(EFFECTS)


def answer(key: str, label: str, action: str, available: str, enabled: str = "'(bool)yes'", reason: str = "''",
           detail: str = "''") -> Scalar:
    """«Aceptar: Ctrl+Intro» o «Aceptar. No disponible»; Ctrl+Intro responde (irreversible)."""
    text = (f"Select_CString({enabled}, {join([label, chr(39) + ': Ctrl+Intro' + chr(39)])}, "
            f"{join([label, chr(39) + '. No disponible' + chr(39)])})")
    return Scalar(key, text, available, detail=detail,
                  ctrl=(Act(action, enabled=enabled, reason=reason, said=join(["'Respuesta enviada: '", label])),))


def answers(reject_detail: str = "''") -> tuple[Scalar, ...]:
    """Aceptar y Rechazar (o Enterado, si la propuesta se acepta sola) y Bloquear, como la ventana."""
    return (
        answer('accept', f'{N}.GetAnswerAcceptText', f'{N}.Accept', f'Not({AUTO})', f'{N}.CanAccept'),
        answer('reject', f'{N}.GetAnswerRejectText', f'{N}.Reject', f'Not({AUTO})', f'{N}.CanReject',
               detail=reject_detail),
        answer('acknowledge', f'{N}.GetAnswerAcknowledgeText', f'{N}.Acknowledge', AUTO),
    )


def block() -> Scalar:
    """Bloquear (el juego deja de enviarte esta propuesta), solo en las ventanas que lo ofrecen."""
    return answer('block', f'{N}.GetAnswerBlockText', f'{N}.Block', f'{N}.CanPotentiallyBeBlocked',
                  f'{N}.CanBeBlocked', f'{N}.GetCanBeBlockedTooltip', f'{N}.GetCanBeBlockedTooltip')


def build(sheet: Sheet, windows: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...]], ...], game: Path, hud: str,
          session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """HUD con el vigilante del latido y cada ventana adaptada y auditada.

    Cada ventana es (archivo, raíz, marcas, botones cedidos): no todas tienen «Enterado».
    """
    variants = []
    for relative, root, markers, ceded in windows:
        own = copy.copy(sheet)
        own.ceded = ceded
        variants.append((relative, root, markers, own))
    return main_tab_sheet.build_windows(sheet, tuple(variants), game, hud, session, bindings, fresh=True)


SHORTCUTS = {'answer': 'Ctrl+Intro sobre Aceptar, Rechazar, Enterado o Bloquear (los botones nativos ceden Intro)',
             'effects': 'Ctrl+1…3 (nativo: efectos al aceptar, bajo veto, al rechazar)',
             'close': 'Escape solo avisa mientras la propuesta espera respuesta (la X nativa la rechazaría); '
                      'con «Enterado», Escape (nativo) cierra'}
