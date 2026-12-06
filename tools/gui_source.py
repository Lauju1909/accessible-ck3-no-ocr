"""Lectura mínima de bloques GUI; conserva posiciones y no reescribe el juego."""
from __future__ import annotations
from collections import OrderedDict
from contextlib import contextmanager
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

# 0.9.1: en una generación se analiza 1231 veces texto GUI y casi la mitad repite uno ya leído: hud.gui crece
# con cada hoja hasta 9 MB, y apply_edits valida el resultado que el llamador vuelve a leer. Con esta caché de
# los últimos 64 textos la generación baja de unos 130 a unos 80 s, con la misma salida y unos 175 MB más de
# memoria en el pico (sin límite serían 2,3 GB). Solo la activa build_mod.generate: allí nadie modifica los
# árboles, que se comparten entre llamadas. Fuera de ella (las pruebas sí los amplían), cada parse da un árbol
# nuevo.
PARSE_CACHE_SIZE = 64
_parse_cache: OrderedDict[str, Block] | None = None


@contextmanager
def parse_cache():
    """Reutiliza el árbol de un texto ya analizado mientras dure el bloque (también sirve de decorador)."""
    global _parse_cache
    previous = _parse_cache
    _parse_cache = OrderedDict()
    try:
        yield
    finally:
        _parse_cache = previous


def parse(source: str) -> Block:
    cache = _parse_cache
    if cache is None:
        return _parse(source)
    tree = cache.get(source)
    if tree is None:
        tree = _parse(source)
        cache[source] = tree
        if len(cache) > PARSE_CACHE_SIZE:
            cache.popitem(last=False)
    else:
        cache.move_to_end(source)
    return tree


def _parse(source: str) -> Block:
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
