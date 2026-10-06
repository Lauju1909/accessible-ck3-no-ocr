"""Validación transaccional de identidades observadas. No autoriza acciones."""
from __future__ import annotations

from dataclasses import dataclass, field
import re
import time


@dataclass(frozen=True)
class IdentityObservation:
    session: str
    window: str
    generation: int
    family: str
    kind: str
    count: int
    index: int | None = None
    identity: str = ''
    status: str = ''


@dataclass
class IdentityTransaction:
    begin: IdentityObservation
    rows: dict[int, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    started: float = field(default_factory=time.monotonic)


class IdentityStore:
    def __init__(self, session: str, contracts: dict[str, dict]) -> None:
        self.session, self.contracts = session, contracts
        self.pending: IdentityTransaction | None = None
        self.validated: dict[tuple[int, str], tuple[str, ...]] = {}
        self.latest_generation = 0

    def reset(self) -> None:
        self.pending = None
        self.validated.clear()
        self.latest_generation = 0

    def cancel(self, reason: str) -> dict[str, object] | None:
        tx = self.pending
        self.reset()
        if tx is None:
            return None
        return dict(event='identity_validation', family=tx.begin.family, window=tx.begin.window,
                    generation=tx.begin.generation, count=tx.begin.count, valid=False,
                    received_count=len(tx.rows), errors=[reason], activation_enabled=False)

    def accept(self, event: IdentityObservation) -> dict[str, object] | None:
        spec = self.contracts.get(event.family)
        if event.session != self.session or spec is None or event.window != spec['window']:
            return None
        if event.kind == 'begin':
            if event.generation <= self.latest_generation:
                return None
            self.reset()
            self.latest_generation = event.generation
            self.pending = IdentityTransaction(event)
            return None
        if event.kind == 'error' and (event.generation, event.family) in self.validated:
            del self.validated[(event.generation, event.family)]
            return dict(event='identity_validation', family=event.family, window=event.window,
                        generation=event.generation, count=event.count, valid=False,
                        errors=['El modelo cambió después del inventario.'], activation_enabled=False)
        tx = self.pending
        if tx is None or (event.generation, event.window, event.family, event.count) != (
                tx.begin.generation, tx.begin.window, tx.begin.family, tx.begin.count):
            return None
        if event.kind == 'row':
            if event.status != 'known' or event.identity not in spec['identities']:
                tx.errors.append('Identidad desconocida o ambigua.')
            if event.index in tx.rows or event.identity in tx.rows.values():
                tx.errors.append('Fila o identidad duplicada.')
            assert event.index is not None
            tx.rows[event.index] = event.identity
            return None
        self.pending = None
        if event.kind == 'error':
            tx.errors.append('El modelo cambió durante el inventario.')
        if set(tx.rows) != set(range(event.count)):
            tx.errors.append('Inventario incompleto.')
        if not tx.errors:
            self.validated[(event.generation, event.family)] = tuple(tx.rows[i] for i in range(event.count))
        return dict(event='identity_validation', family=event.family, window=event.window,
                    generation=event.generation, count=event.count, valid=not tx.errors,
                    errors=tx.errors, activation_enabled=False)

    def expire(self, now: float | None = None) -> dict[str, object] | None:
        tx = self.pending
        if tx is None or (time.monotonic() if now is None else now) - tx.started < 60:
            return None
        self.pending = None
        return dict(event='identity_validation', family=tx.begin.family, window=tx.begin.window,
                    generation=tx.begin.generation, count=tx.begin.count, valid=False,
                    errors=['Inventario incompleto: tiempo de espera agotado.'], activation_enabled=False)


def parse_identity(payload: bytes, session: str, contracts: dict[str, dict]) -> IdentityObservation | None:
    fields = payload.decode('utf-8', errors='strict').split('|')
    if len(fields) != 9:
        raise ValueError('Campos AACI1 inválidos.')
    sid, window, generation, family, kind, count, index, identity, status = fields
    if sid != session:
        return None
    spec = contracts.get(family)
    if spec is None or window != spec['window'] or not re.fullmatch('g{1,4096}', generation):
        raise ValueError('Contexto AACI1 ajeno al contrato.')
    if kind not in ('begin', 'row', 'end', 'error') or not count.isdecimal() or not 0 <= int(count) <= 4096:
        raise ValueError('Operación AACI1 inválida.')
    if kind == 'row':
        if not index.isdecimal() or not 0 <= int(index) < int(count):
            raise ValueError('Índice AACI1 inválido.')
        if status not in ('known', 'unknown', 'ambiguous') or not re.fullmatch('[A-Za-z0-9_]+', identity):
            raise ValueError('Identidad AACI1 inválida.')
    elif any((index, identity, status)):
        raise ValueError('Límite AACI1 con datos de fila.')
    return IdentityObservation(sid, window, len(generation), family, kind, int(count),
                               int(index) if kind == 'row' else None, identity, status)
