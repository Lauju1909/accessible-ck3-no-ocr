"""Protocolo de instantáneas propias. No infiere datos de logs ordinarios."""
from __future__ import annotations
from dataclasses import dataclass
from collections import deque
import re
from collection_model import CollectionMessage, parse_collection

PREFIX = b'Running console command: help help AAC1|'
PREFIX2 = b'Running console command: help help AAC2|'
PREFIX3 = b'Running console command: help help AAC3|'
PREFIX4 = b'Running console command: help help AAC4|'
PREFIXES = (PREFIX, PREFIX2, PREFIX3, PREFIX4)
END = b'|AAC_END|'
MAX_MESSAGE = 16384

@dataclass(frozen=True)
class Item:
    session: str
    window: str
    generation: int
    revision: int
    logical_id: str
    identity: str
    section: str
    enabled: bool
    name: str
    description: str
    role: str = 'button'
    value: str = ''

    @property
    def speech(self) -> str:
        if self.enabled:
            return f'{self.name}. {self.description}'.strip() if self.window != 'main' and self.description else self.name
        return f'{self.name}. No disponible. {self.description}'.strip()

class Decoder:
    def __init__(self, session: str, identities: dict[str, tuple[str, str]],
                 readings: dict[str, tuple[str, str, str, str]] | None = None) -> None:
        self.session = session
        self.identities = identities
        self.readings = readings or {}
        self.pending = b''
        self.errors: list[str] = []

    def feed(self, chunk: bytes) -> list[Item | CollectionMessage]:
        self.pending += chunk
        result: list[Item | CollectionMessage] = []
        while True:
            candidates = [(self.pending.find(p), p) for p in PREFIXES if p in self.pending]
            if not candidates:
                self.pending = self.pending[-len(PREFIX):]
                return result
            start, prefix = min(candidates)
            self.pending = self.pending[start:]
            end = self.pending.find(END, len(prefix))
            nested_positions = [self.pending.find(p, len(prefix)) for p in PREFIXES]
            nested = min((n for n in nested_positions if n >= 0), default=-1)
            if nested >= 0 and (end < 0 or nested < end):
                self.errors.append('Mensaje anterior incompleto; se descarta.')
                self.pending = self.pending[nested:]
                continue
            if end < 0:
                if len(self.pending) > MAX_MESSAGE:
                    self.errors.append('Mensaje demasiado largo.')
                    self.pending = self.pending[-len(PREFIX):]
                return result
            payload = self.pending[len(prefix):end]
            self.pending = self.pending[end+len(END):]
            try:
                if prefix in (PREFIX3, PREFIX4):
                    item = parse_collection(payload, self.session, version=4 if prefix == PREFIX4 else 3)
                else:
                    item = self.parse(payload, version=2 if prefix == PREFIX2 else 1)
                if item is not None:
                    result.append(item)
            except (ValueError, UnicodeDecodeError) as error:
                self.errors.append(str(error))

    def parse(self, payload: bytes, version: int = 1) -> Item | None:
        if len(payload) > MAX_MESSAGE:
            raise ValueError('Mensaje demasiado largo.')
        if version == 2:
            return self.parse_reading(payload)
        fields = payload.decode('utf-8', errors='strict').split('|')
        if len(fields) != 10:
            raise ValueError('Campos de protocolo inválidos.')
        session, window, generation, revision, logical, identity, section, state, name, description = fields
        if session != self.session:
            return None
        if window != 'main' or not re.fullmatch('g{1,256}', generation) or not re.fullmatch('r{1,4096}', revision):
            raise ValueError('Ventana, generación o revisión inválida.')
        if self.identities.get(identity) != (logical, section):
            raise ValueError('Identidad ajena al contrato verificado.')
        if state not in ('enabled', 'disabled') or not name.strip():
            raise ValueError('Estado o etiqueta inválida.')
        if '[' in name or ']' in name or any(ord(c) < 32 for c in name):
            raise ValueError('Etiqueta sin resolver o con caracteres de control.')
        if '[' in description or ']' in description:
            raise ValueError('Descripción sin resolver.')
        # Solo formato tipográfico documentado; no se borran expresiones ni iconos.
        description = re.sub(r'#(?:weak|bold|italic|P|N|V|EMP|low)\s*|#!', '', description)
        return Item(session, window, len(generation), len(revision), logical, identity, section,
                    state == 'enabled', name, description)


    def parse_reading(self, payload: bytes) -> Item | None:
        fields = payload.decode('utf-8', errors='strict').split('|', 9)
        if len(fields) != 10:
            raise ValueError('Campos AAC2 inválidos.')
        session, window, generation, revision, logical, identity, section, role, state, text = fields
        if session != self.session:
            return None
        if self.readings.get(identity) != (window, logical, section, role):
            raise ValueError('Identidad, ventana o rol AAC2 ajenos al contrato.')
        if not re.fullmatch('g{1,256}', generation) or not re.fullmatch('r{1,4096}', revision):
            raise ValueError('Generación o revisión AAC2 inválida.')
        if role not in ('text', 'button') or state not in ('enabled', 'disabled'):
            raise ValueError('Rol o estado AAC2 inválido.')
        if text.count('|AAC_DESCRIPTION|') != 1:
            raise ValueError('Encuadre de texto AAC2 inválido.')
        name, description = text.split('|AAC_DESCRIPTION|')
        for value in (name, description):
            if any(c in value for c in '[]$'):
                raise ValueError('Texto AAC2 sin resolver.')
            if any(ord(c) < 32 and c not in '\r\n\t' for c in value):
                raise ValueError('Texto AAC2 con caracteres de control.')
        if not name.strip():
            raise ValueError('Texto AAC2 vacío.')
        return Item(session, window, len(generation), len(revision), logical, identity, section,
                    state == 'enabled', name, description, role)

class Focus:
    def __init__(self) -> None:
        self.latest: Item | None = None
        self.history: deque[Item] = deque(maxlen=128)

    def accept(self, item: Item) -> bool:
        previous = self.latest
        if previous is not None:
            if (item.generation, item.revision) < (previous.generation, previous.revision):
                return False
            if item.window != previous.window and item.generation <= previous.generation:
                return False
            if item == previous:
                return False
        self.latest = item
        self.history.append(item)
        return True
