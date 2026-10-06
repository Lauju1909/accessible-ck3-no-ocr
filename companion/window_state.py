"""Pila observada del motor. Nunca abre ventanas ni restaura foco por su cuenta."""
from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class WindowTransition:
    session: str
    generation: int
    revision: int
    path: tuple[str, ...]


class WindowStack:
    def __init__(self, session: str, parents: dict[str, list[str]]) -> None:
        self.session = session
        self.parents = parents
        self.path: tuple[str, ...] = ()
        self.stamp = (0, 0)
        self.focus: dict[tuple[str, ...], str] = {}

    def validate(self, path: tuple[str, ...]) -> None:
        if not path or len(path) > 8 or len(set(path)) != len(path):
            raise ValueError('Pila vacía, recursiva o demasiado profunda.')
        for index, window in enumerate(path):
            parent = path[index - 1] if index else ''
            if parent not in self.parents.get(window, []):
                raise ValueError('Jerarquía de ventanas ajena al contrato.')

    def apply(self, event: WindowTransition) -> bool:
        if event.session != self.session:
            return False
        self.validate(event.path)
        stamp = (event.generation, event.revision)
        if stamp <= self.stamp:
            return False
        if event.path != self.path and event.generation <= self.stamp[0]:
            return False
        # Retirar referencias a ventanas cerradas; conservar las de sus padres.
        for path in tuple(self.focus):
            if path != event.path[:len(path)]:
                del self.focus[path]
        self.path, self.stamp = event.path, stamp
        return True

    def accepts(self, session: str, window: str, generation: int, revision: int) -> bool:
        return (session == self.session and bool(self.path) and window == self.path[-1]
                and (generation, revision) >= self.stamp)

    def remember(self, identity: str, generation: int | None = None, revision: int | None = None) -> None:
        if self.path:
            self.focus[self.path] = identity
            if generation is not None and revision is not None:
                self.stamp = max(self.stamp, (generation, revision))


def parse_transition(payload: bytes, session: str, parents: dict[str, list[str]]) -> WindowTransition | None:
    fields = payload.decode('utf-8', errors='strict').split('|')
    if len(fields) != 4:
        raise ValueError('Campos AACW1 inválidos.')
    sid, generation, revision, path = fields
    if sid != session:
        return None
    generation_pattern = 'g{1,4096}'
    if not re.fullmatch(generation_pattern, generation) or not re.fullmatch('r{1,4096}', revision):
        raise ValueError('Secuencia AACW1 inválida.')
    result = WindowTransition(sid, len(generation), len(revision), tuple(path.split('>')))
    WindowStack(session, parents).validate(result.path)
    return result
