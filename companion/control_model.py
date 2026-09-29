"""Contrato AAC5: estado observado, valores y acciones por identidad técnica."""
from __future__ import annotations

from dataclasses import dataclass
import re

from collection_model import _clean_description


ROLES = frozenset(('text', 'button', 'checkbox', 'adjustable', 'edit', 'choice'))
ACTIONS = frozenset(('activate', 'toggle', 'previous', 'next', 'close', 'apply', 'edit', 'describe'))


@dataclass(frozen=True)
class ControlState:
    visible: bool
    enabled: bool
    checked: bool | None
    selected: bool | None
    busy: bool


@dataclass(frozen=True)
class ControlSnapshot:
    session: str
    window: str
    generation: int
    revision: int
    identity: str
    section: str
    role: str
    state: ControlState
    name: str
    value: str
    description: str
    actions: tuple[str, ...]
    source: str


def parse_control(payload: bytes, session: str, contracts: dict[str, dict]) -> ControlSnapshot | None:
    fields = payload.decode('utf-8', errors='strict').split('|', 13)
    if len(fields) != 14:
        raise ValueError('Campos AAC5 inválidos.')
    sid, window, gen, rev, identity, section, role, visible, enabled, checked, selected, busy, actions, text = fields
    if sid != session:
        return None
    spec = contracts.get(identity)
    if spec is None or (window, section, role) != (spec['window'], spec['section'], spec['role']):
        raise ValueError('Control AAC5 ajeno al contrato.')
    if role not in ROLES or not re.fullmatch('g{1,256}', gen) or not re.fullmatch('r{1,4096}', rev):
        raise ValueError('Rol o secuencia AAC5 inválida.')
    if any(s not in ('yes', 'no') for s in (visible, enabled, busy)) or any(s not in ('yes', 'no', 'na') for s in (checked, selected)):
        raise ValueError('Estados AAC5 inválidos.')
    if (role == 'checkbox') != (checked != 'na'):
        raise ValueError('Estado de casilla incoherente con el rol.')
    operations = tuple(actions.split(',')) if actions else ()
    if len(set(operations)) != len(operations) or not set(operations) <= ACTIONS or not set(operations) <= set(spec['actions']):
        raise ValueError('Acciones AAC5 ajenas al contrato.')
    if (visible == 'no' or enabled == 'no' or busy == 'yes') and operations:
        raise ValueError('Control no operable con acciones disponibles.')
    if text.count('|AAC_VALUE|') != 1 or text.count('|AAC_DESCRIPTION|') != 1:
        raise ValueError('Encuadre AAC5 inválido.')
    name, rest = text.split('|AAC_VALUE|')
    value, description = rest.split('|AAC_DESCRIPTION|')
    name, value, description = (_clean_description(s) for s in (name, value, description))
    if visible == 'no' and any((name, value, description)):
        raise ValueError('Un control oculto no debe publicar su contenido.')
    if visible == 'yes' and not name:
        raise ValueError('Control visible sin nombre.')
    return ControlSnapshot(sid, window, len(gen), len(rev), identity, section, role,
        ControlState(visible == 'yes', enabled == 'yes', None if checked == 'na' else checked == 'yes',
                     None if selected == 'na' else selected == 'yes', busy == 'yes'),
        name, value, description, operations, spec['source'])
