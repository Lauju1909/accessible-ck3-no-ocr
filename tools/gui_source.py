"""Lectura mínima de bloques GUI; conserva posiciones y no reescribe el juego."""
from __future__ import annotations
from dataclasses import dataclass, field
import re

TOKEN = re.compile(r'#[^\r\n]*|"(?:\\.|[^"\\])*"|[{}=]|[^\s{}="#]+')

@dataclass(frozen=True)
class Property:
    key: str
    value: str
    start: int
    end: int

@dataclass
class Block:
    kind: str
    opening: int
    closing: int = -1
    parent: Block | None = None
    properties: list[Property] = field(default_factory=list)
    children: list[Block] = field(default_factory=list)

    def get(self, name: str) -> str | None:
        values = [p.value for p in self.properties if p.key == name]
        if len(values) > 1:
            raise ValueError(f'Propiedad no única: {name} en {self.opening}')
        return values[0] if values else None

    def descendants(self) -> list[Block]:
        return [node for child in self.children for node in [child, *child.descendants()]]

def unquote(value: str) -> str:
    return value[1:-1] if value.startswith('"') and value.endswith('"') else value

def parse(source: str) -> Block:
    tokens = [m for m in TOKEN.finditer(source) if not m.group().startswith('#')]
    root = Block('document', -1)
    stack = [root]
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token.group() == '}':
            if len(stack) == 1:
                raise ValueError('Llave de cierre sin apertura')
            stack.pop().closing = token.start()
        elif token.group() == '{':
            kind = tokens[i-2].group() if i >= 2 and tokens[i-1].group() == '=' else tokens[i-1].group()
            child = Block(kind, token.start(), parent=stack[-1])
            stack[-1].children.append(child)
            stack.append(child)
        elif i + 2 < len(tokens) and tokens[i+1].group() == '=' and tokens[i+2].group() != '{':
            value = tokens[i+2]
            stack[-1].properties.append(Property(token.group(), unquote(value.group()), token.start(), value.end()))
            i += 2
        i += 1
    if len(stack) != 1:
        raise ValueError('Bloque sin cierre')
    root.closing = len(source)
    return root

def apply_edits(source: str, edits: list[tuple[int, int, str]]) -> str:
    last_start = len(source) + 1
    for start, end, replacement in sorted(edits, reverse=True):
        if start < 0 or end < start or end > last_start:
            raise ValueError('Ediciones solapadas o fuera del documento')
        source = source[:start] + replacement + source[end:]
        last_start = start
    parse(source)
    return source
