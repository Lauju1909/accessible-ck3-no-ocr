"""Foco de campaña y filas vivas del evento; no ejecuta acciones del motor."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import re

from collection_model import DESCRIPTION_ICONS, _clean_description

EventKind = Literal['campaign', 'title', 'description', 'option', 'tooltip', 'name', 'suggest', 'person']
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
    if kind not in ('campaign', 'title', 'description', 'option', 'tooltip', 'name', 'suggest', 'person'):
        raise ValueError('Rol de evento desconocido.')
    if surface not in surfaces and not (surface == 'campaign' and kind == 'campaign'):
        raise ValueError('Superficie de evento ajena al contrato.')
    # Filas de nombre (0.5.17): el índice son dos cifras, posición del widget y casilla (0 = el nombre).
    named = kind in ('name', 'suggest')
    person = kind == 'person'
    if not re.fullmatch(r'[0-9]{2}' if named else r'[0-4]' if person else r'-1|0|[1-9][0-9]{0,3}', index) or not re.fullmatch(r'0|[1-9][0-9]{0,3}', count):
        raise ValueError('Ordinal o tamaño de modelo inválido.')
    ordinal, size = int(index), int(count)
    if expanded not in ('0', '1') or preview not in ('0', '1') or enabled not in ('0', '1'):
        raise ValueError('Estado de evento inválido.')
    if person:
        if preview != '0' or expanded != '0':
            raise ValueError('Estado de fila de personaje inválido.')
    elif named:
        if preview != '0' or (kind == 'suggest' and expanded != '0'):
            raise ValueError('Estado de fila de nombre inválido.')
    elif kind in ('option', 'tooltip'):
        if not 0 <= ordinal < size or (kind == 'tooltip' and expanded != '1'):
            raise ValueError('Fila fuera del modelo visible.')
    elif ordinal != -1:
        raise ValueError('Texto narrativo con ordinal de opción.')
    if preview == '1' and expanded != '1':
        raise ValueError('Vista previa plegada.')
    if kind == 'campaign' and (surface != 'campaign' or size != 0 or expanded != '0' or preview != '0'):
        raise ValueError('Estado de campaña inválido.')
    name, description = parts[1].split('|AAC_DESCRIPTION|')
    name = clean_event_text(name)
    if not named:
        description = clean_event_text(description)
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
        if message.kind in ('name', 'suggest'):
            return name_speech(previous, message, new_event)
        if message.kind == 'person':
            return '. '.join((['Evento'] if new_event else []) + [message.name])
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


def is_editing(message: 'EventMessage | None') -> bool:
    return message is not None and message.kind == 'name' and message.expanded


def name_text(message: EventMessage) -> tuple[str, str]:
    """(estado, nombre) de una fila de nombre: la descripción es «estado;nombre»."""
    if message.kind == 'name':
        status, _, text = message.description.partition(';')
        return status, text
    return '', message.description


def echo(old: str, new: str) -> str:
    """Lo que cambió al escribir: letras añadidas, letras borradas o el nombre entero."""
    def say(chars: str) -> str:
        return ' '.join('espacio' if c == ' ' else c for c in chars)
    if new == old:
        return new or 'vacío'
    # Parte común por delante y por detrás: lo demás es lo escrito o lo borrado (también si el
    # cursor no estaba al final).
    head = 0
    while head < min(len(old), len(new)) and old[head] == new[head]:
        head += 1
    tail = 0
    while tail < min(len(old), len(new)) - head and old[len(old) - 1 - tail] == new[len(new) - 1 - tail]:
        tail += 1
    added, removed = new[head:len(new) - tail], old[head:len(old) - tail]
    if added and not removed:
        return say(added)
    if removed and not added:
        return 'borrado ' + say(removed)
    return new or 'vacío'


def name_speech(previous: EventMessage | None, message: EventMessage, new_event: bool) -> str:
    status, text = name_text(message)
    same = (previous is not None and previous.kind == message.kind and previous.identity == message.identity)
    prefix = ['Evento'] if new_event else []
    if message.kind == 'suggest':
        if same and previous.description != message.description:
            return f'Nombre: {text or "vacío"}'
        return '. '.join(prefix + [message.name, f'Nombre actual: {text or "vacío"}'])
    if same:
        old_status, old_text = name_text(previous)
        if message.expanded and not previous.expanded:
            return f'Editando. {text or "vacío"}'
        if message.expanded and text != old_text:
            return echo(old_text, text)
        if previous.expanded and not message.expanded:
            return ('Cancelado. ' if status == 'cancel' else 'Aplicado. ') + (text or 'vacío')
    if message.expanded:
        return f'Editando. {text or "vacío"}'
    return '. '.join(prefix + [f'{message.name}: {text or "sin nombre"}', 'Intro edita'])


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
        self.edit_until = 0.0
        self.seen_editing = False

    def observe(self, code: int, down: bool, up: bool, *, foreground: bool,
                event_focus: bool, alt: bool = False, shift: bool = False,
                reader_chord: bool = False, expanded: bool = False,
                can_activate: bool = True, editing: bool = False,
                name_row: bool = False, now: float = 0.0) -> bool:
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
        # Intro sobre un nombre abre la edición; el estado «editando» llega con retraso, así que
        # durante un segundo (o hasta verlo) el campo nativo ya recibe todas las teclas.
        if editing:
            self.seen_editing = True
            self.edit_until = 0.0
        elif self.seen_editing:
            self.seen_editing = False
            self.edit_until = 0.0
        if code == 0x0D and name_row and not editing and not alt and not shift:
            self.edit_until = now + 1.0
        editing = editing or now < self.edit_until
        if reader_chord or editing:
            # Edición de texto: el campo nativo recibe todas las teclas.
            self.blocked.discard(code)
            return False
        # Los modificadores y NVDA no deben quedar retenidos por el mod.
        if code in (0x10, 0x11, 0x12, 0x14, 0x2D, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x2C):
            return False
        allowed = (not alt and not shift and code in (0x26, 0x28, 0x24, 0x23))
        allowed |= not alt and not shift and can_activate and code == 0x0D
        allowed |= not alt and not shift and expanded and code == 0x1B
        allowed |= alt and not shift and code in (0x45, 0x56, 0x4E)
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
