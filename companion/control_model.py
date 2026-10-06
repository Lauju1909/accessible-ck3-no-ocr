"""Contrato AAC5: estado observado, valores y acciones por identidad técnica."""
from __future__ import annotations

from dataclasses import dataclass, replace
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
class RuleEvidence:
    setting: str
    before: str
    expected: str
    result: str
    request: str
    apply_generation: int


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
    rule: RuleEvidence | None = None


def parse_rule_control(payload: bytes, session: str, contracts: dict[str, dict]) -> ControlSnapshot | None:
    """AAC6 conserva AAC5 y añade evidencia técnica sin usar etiquetas como claves."""
    if payload.split(b'|', 1)[0] != session.encode():
        return None
    if payload.count(b'|AAC_RULE|') != 1:
        raise ValueError('Encuadre AAC6 inválido.')
    control_payload, evidence = payload.split(b'|AAC_RULE|')
    control = parse_control(control_payload, session, contracts)
    if control is None:
        return None
    fields = evidence.decode('utf-8', errors='strict').split('|')
    if len(fields) != 6:
        raise ValueError('Evidencia AAC6 inválida.')
    setting, before, expected, result, request, applied = fields
    if not re.fullmatch('g{0,256}', applied):
        raise ValueError('Generación de aplicación AAC6 inválida.')
    settings = contracts[control.identity].get('settings', [])
    if control.window != 'rules' or control.role != 'adjustable' or setting not in settings:
        raise ValueError('Ajuste AAC6 ajeno al contrato.')
    if any(key and key not in settings for key in (before, expected)):
        raise ValueError('Referencia de ajuste AAC6 desconocida.')
    if result not in ('none', 'changed', 'unchanged', 'match', 'mismatch') or not re.fullmatch('r{0,4096}', request):
        raise ValueError('Resultado o solicitud AAC6 inválido.')
    if result in ('match', 'mismatch') and (not expected or not applied or len(applied) >= control.generation or (setting == expected) != (result == 'match')):
        raise ValueError('Comprobación AAC6 contradictoria.')
    if result in ('changed', 'unchanged') and (not before or not request or (setting == before) != (result == 'unchanged')):
        raise ValueError('Cambio AAC6 contradictorio.')
    return replace(control, rule=RuleEvidence(setting, before, expected, result, request, len(applied)))


def parse_control(payload: bytes, session: str, contracts: dict[str, dict]) -> ControlSnapshot | None:
    fields = payload.decode('utf-8', errors='strict').split('|', 13)
    if len(fields) != 14:
        raise ValueError('Campos AAC5 inválidos.')
    sid, window, gen, rev, identity, section, role, visible, enabled, checked, selected, busy, actions, text = fields
    if sid != session:
        return None
    spec = contracts.get(identity)
    if spec is not None and spec.get('dynamic_character_id') is True:
        raise ValueError('Falta la identidad del personaje en el control AAC5.')
    if spec is None:
        base, _, person = identity.rpartition('/')
        candidate = contracts.get(base)
        if (candidate and candidate.get('dynamic_character_id') is True
                and re.fullmatch(r'[1-9][0-9]{0,9}', person) and int(person) <= 4294967295):
            spec = candidate
    if spec is None or (window, section, role) != (spec['window'], spec['section'], spec['role']):
        raise ValueError('Control AAC5 ajeno al contrato.')
    if role not in ROLES or not re.fullmatch('g{1,4096}', gen) or not re.fullmatch('r{1,4096}', rev):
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
    # GetRelation devuelve etiquetas como «(hijo)»: conservar el parentesco
    # como nombre semántico, sin el envoltorio visual del retrato.
    if window == 'character' and identity.startswith('aac_character/') and identity.endswith('/related'):
        if name.startswith('(') and name.endswith(')'):
            name = name[1:-1].strip()
    if visible == 'no' and any((name, value, description)):
        raise ValueError('Un control oculto no debe publicar su contenido.')
    if visible == 'yes' and not name:
        raise ValueError('Control visible sin nombre.')
    return ControlSnapshot(sid, window, len(gen), len(rev), identity, section, role,
        ControlState(visible == 'yes', enabled == 'yes', None if checked == 'na' else checked == 'yes',
                     None if selected == 'na' else selected == 'yes', busy == 'yes'),
        name, value, description, operations, spec['source'])
