"""Protocolo de instantáneas propias. No infiere datos de logs ordinarios."""
from __future__ import annotations
from dataclasses import dataclass
import re

PREFIX = b'Running console command: help help AAC1|'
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
            return self.name
        return f'{self.name}. No disponible. {self.description}'.strip()

class Decoder:
    def __init__(self, session: str, identities: dict[str, tuple[str, str]]) -> None:
        self.session = session
        self.identities = identities
        self.pending = b''
        self.errors: list[str] = []

    def feed(self, chunk: bytes) -> list[Item]:
        self.pending += chunk
        result: list[Item] = []
        while True:
            start = self.pending.find(PREFIX)
            if start < 0:
                self.pending = self.pending[-len(PREFIX):]
                return result
            self.pending = self.pending[start:]
            end = self.pending.find(END, len(PREFIX))
            nested = self.pending.find(PREFIX, len(PREFIX))
            if nested >= 0 and (end < 0 or nested < end):
                self.errors.append('Mensaje anterior incompleto; se descarta.')
                self.pending = self.pending[nested:]
                continue
            if end < 0:
                if len(self.pending) > MAX_MESSAGE:
                    self.errors.append('Mensaje demasiado largo.')
                    self.pending = self.pending[-len(PREFIX):]
                return result
            payload = self.pending[len(PREFIX):end]
            self.pending = self.pending[end+len(END):]
            try:
                item = self.parse(payload)
                if item is not None:
                    result.append(item)
            except (ValueError, UnicodeDecodeError) as error:
                self.errors.append(str(error))

    def parse(self, payload: bytes) -> Item | None:
        if len(payload) > MAX_MESSAGE:
            raise ValueError('Mensaje demasiado largo.')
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

class Focus:
    def __init__(self) -> None:
        self.latest: Item | None = None

    def accept(self, item: Item) -> bool:
        previous = self.latest
        if previous is not None:
            if (item.generation, item.revision) < (previous.generation, previous.revision):
                return False
            if item == previous:
                return False
        self.latest = item
        return True
