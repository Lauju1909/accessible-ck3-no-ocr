"""Foco de campaña y filas vivas del evento; no ejecuta acciones del motor."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import re

from collection_model import DESCRIPTION_ICONS, _clean_description

EventKind = Literal['campaign', 'title', 'description', 'option', 'tooltip']
EVENT_ICONS = {**DESCRIPTION_ICONS, 'opinion_icon': 'Opinión', 'culture_icon': 'Cultura',
               'dynasty_prestige_icon': 'Renombre', 'development_icon': 'Desarrollo'}


def clean_event_text(value: str) -> str:
    # Encabezados de efectos observados en la Contienda ibérica (sesión 7a115947).
    value = re.sub(r'(?:#|\x15)S(?=[ \t\r\n]|$)[ \t]*', '', value)
    # Tipos nativos adicionales de enlaces evaluados en eventos y Contiendas.
    value = re.sub(r'\x15(?:ONCLICK|TOOLTIP):(?:FAITH|DYNASTY|HOUSE|STRUGGLE|STRUGGLE_PHASE),[A-Za-z0-9_]+[ \t]+', '', value)
    return _clean_description(value, EVENT_ICONS)


@dataclass(frozen=True)
class EventMessage:
    session: str
    generation: int
    revision: int
    surface: str
    kind: EventKind
    index: int
    count: int
    expanded: bool
    preview: bool
    enabled: bool
    name: str
    description: str

    @property
    def path(self) -> tuple[str, ...]:
        return ('campaign',) if self.kind == 'campaign' else ('campaign', 'event')

    @property
    def identity(self) -> str:
        # El ordinal solo identifica la fila de este modelo nativo en esta instancia.
        return f'{self.session}/event/{self.generation}/{self.surface}/{self.kind}/{self.index}'


def parse_event(payload: bytes, session: str, surfaces: list[str]) -> EventMessage | None:
    parts = payload.decode('utf-8', errors='strict').split('|AAC_TEXT|')
    if len(parts) != 2 or parts[1].count('|AAC_DESCRIPTION|') != 1:
        raise ValueError('Encuadre de evento inválido.')
    values = parts[0].split('|')
    if len(values) != 10:
        raise ValueError('Campos de evento inválidos.')
    sid, generation, revision, surface, kind, index, count, expanded, preview, enabled = values
    if sid != session:
        return None
    if not re.fullmatch('g{1,4096}', generation) or not re.fullmatch('r{1,4096}', revision):
        raise ValueError('Secuencia de evento inválida.')
    if kind not in ('campaign', 'title', 'description', 'option', 'tooltip'):
        raise ValueError('Rol de evento desconocido.')
    if surface not in surfaces and not (surface == 'campaign' and kind == 'campaign'):
        raise ValueError('Superficie de evento ajena al contrato.')
    if not re.fullmatch(r'-1|0|[1-9][0-9]{0,3}', index) or not re.fullmatch(r'0|[1-9][0-9]{0,3}', count):
        raise ValueError('Ordinal o tamaño de modelo inválido.')
    ordinal, size = int(index), int(count)
    if expanded not in ('0', '1') or preview not in ('0', '1') or enabled not in ('0', '1'):
        raise ValueError('Estado de evento inválido.')
    if kind in ('option', 'tooltip'):
        if not 0 <= ordinal < size or (kind == 'tooltip' and expanded != '1'):
            raise ValueError('Fila fuera del modelo visible.')
    elif ordinal != -1:
        raise ValueError('Texto narrativo con ordinal de opción.')
    if preview == '1' and expanded != '1':
        raise ValueError('Vista previa plegada.')
    if kind == 'campaign' and (surface != 'campaign' or size != 0 or expanded != '0' or preview != '0'):
        raise ValueError('Estado de campaña inválido.')
    name, description = (clean_event_text(v) for v in parts[1].split('|AAC_DESCRIPTION|'))
    if not name.strip() and kind in ('description', 'tooltip'):
        name = 'Sin descripción.' if kind == 'description' else 'Sin información adicional.'
    if not name.strip():
        raise ValueError('Fila de evento sin texto.')
    return EventMessage(sid, len(generation), len(revision), surface, kind, ordinal, size,
                        expanded == '1', preview == '1', enabled == '1', name, description)


class EventReader:
    """Acepta solo el foco más reciente y anuncia cambios reales de expansión."""
    def __init__(self) -> None:
        self.latest: EventMessage | None = None

    def accept(self, message: EventMessage) -> str | None:
        previous = self.latest
        if previous is not None and (message.generation, message.revision) <= (previous.generation, previous.revision):
            return None
        if previous is not None and message.generation == previous.generation and (
                previous.surface != message.surface or previous.count != message.count):
            return None
        self.latest = message
        parts: list[str] = []
        new_event = previous is None or previous.generation != message.generation or previous.kind == 'campaign'
        if message.kind == 'campaign':
            return 'Campaña.'
        if new_event:
            parts.append('Evento')
        if message.kind == 'option':
            parts.append(f'Opción {message.index + 1} de {message.count}')
        elif message.kind == 'tooltip':
            parts.append(f'Consecuencias de la opción {message.index + 1}')
        parts.append(message.name)
        if not message.enabled and message.kind == 'option':
            parts.append('No disponible')
            if message.description:
                parts.append(message.description)
        if new_event or message.kind == 'title' or (previous and (previous.expanded, previous.preview) != (message.expanded, message.preview)):
            parts.append('Opciones expandidas' if message.expanded else 'Opciones no expandidas')
            if message.preview:
                parts.append('Vista previa de una opción')
        if new_event and message.count == 0:
            parts.append('Sin opciones de respuesta en este momento')
        return '. '.join(parts)


class EventActivationWatch:
    """Libera el teclado si tras activar una opción no llega ningún mensaje nuevo.

    En 0.2.4 el evento se cerró, pero «Campaña» nunca llegó y la compañera siguió
    absorbiendo Shift+Z y Espacio indefinidamente. El bloqueo del fondo en la GUI
    sigue gobernado por aac_campaign_focus; esta es solo la protección adicional.
    """
    def __init__(self, timeout: float = 3.0) -> None:
        self.timeout = timeout
        self.started: float | None = None
        self.stamp: tuple[int, int] = (0, 0)
        self.released = False

    def activate(self, stamp: tuple[int, int], now: float) -> None:
        self.started, self.stamp = now, stamp

    def observe(self, stamp: tuple[int, int]) -> None:
        if stamp > self.stamp:
            self.started, self.stamp, self.released = None, stamp, False

    def expire(self, now: float) -> bool:
        if self.started is None or now - self.started < self.timeout:
            return False
        self.started, self.released = None, True
        return True


class EventEnterGuard:
    """Una pulsación sostenida no puede elegir en dos eventos consecutivos."""
    def __init__(self) -> None:
        self.held = False

    def observe(self, code: int, down: bool, up: bool, *, foreground: bool,
                event_focus: bool, modified: bool = False) -> bool:
        if not foreground:
            self.held = False
            return False
        if code != 0x0D:
            return False
        if up:
            self.held = False
            return False
        if down:
            if modified:
                return False
            if self.held:
                return True
            if event_focus and not modified:
                self.held = True
        return False


class EventKeyGuard:
    """Cede los comandos del lector y absorbe teclas ajenas al evento."""
    def __init__(self) -> None:
        self.blocked: set[int] = set()

    def observe(self, code: int, down: bool, up: bool, *, foreground: bool,
                event_focus: bool, alt: bool = False, shift: bool = False,
                reader_chord: bool = False, expanded: bool = False,
                can_activate: bool = True) -> bool:
        if not foreground:
            self.blocked.clear()
            return False
        if up:
            if code in self.blocked:
                self.blocked.discard(code)
                return True
            return False
        if not down or not event_focus:
            return False
        if reader_chord:
            self.blocked.discard(code)
            return False
        # Los modificadores y NVDA no deben quedar retenidos por el mod.
        if code in (0x10, 0x11, 0x12, 0x14, 0x2D, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
            return False
        allowed = (not alt and not shift and code in (0x26, 0x28, 0x24, 0x23))
        allowed |= not alt and not shift and can_activate and code == 0x0D
        allowed |= not alt and not shift and expanded and code == 0x1B
        allowed |= alt and not shift and code in (0x45, 0x56)
        # Cambiar de aplicación o cerrarla sigue siendo una función de Windows.
        allowed |= alt and code in (0x09, 0x1B, 0x73, 0x20)
        # Atajos nativos de vista previa y de opciones, con sus requisitos.
        allowed |= alt and not shift and 0x31 <= code <= 0x39
        allowed |= shift and not alt and (0x30 <= code <= 0x39 or code in (0xBD, 0xBB, 0x08))
        if allowed:
            self.blocked.discard(code)
            return False
        self.blocked.add(code)
        return True
