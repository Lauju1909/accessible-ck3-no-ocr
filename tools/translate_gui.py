"""Inventario de las frases en español que quedan en la GUI generada (0.9.3, docs/traduccion-gui-0.9.3.md).

    python -B tools/translate_gui.py <generación> [archivo.gui …]

Lista, por archivo .gui de la generación, los literales con letras que siguen dentro de expresiones `[...]` y no están
en `gui_text_english.PHRASES`, con cuántas veces aparecen. Sirve para llenar PHRASES superficie a superficie; la guarda
de las pruebas (test_translation) usa `spanish_tokens`. Herramienta del desarrollador: su salida no llega al jugador.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import gui_text  # noqa: E402

LETTERS = re.compile(r'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}')
# Literales técnicos: variables, identificadores, tipos, rutas de foco y separadores del transporte.
TECHNICAL = re.compile(r'^(?:[a-z0-9_:./~\-]*|\([a-zA-Z0-9]+\).*|[A-Z0-9_]+|[A-Za-z0-9_]+/.*|.*\|.*|help help.*|'
                       r'\w*_\w*|AAC\w*~.*|Get[A-Z]\w*|N[A-Z][a-z]\w*|\s*AACLANG=|\s*x+|'
                       # 0.9.4: rutas de foco (`campaign>…`), pares de diagnóstico (`foco=`), la huella de eventos, el
                       # VFX de las ventanas de evento, identificadores CamelCase y del juego, y nombres propios.
                       r'[\w>]*>[\w>]*|.*=\s*|\s*calentado|\s*fp|\w+ p|widget = .*|\s*container = .*|#\w+\s*|'
                       r'(?:[A-Z][a-z]+){2,}|[\w.]+\.[A-Z]\w+|\w+:/.*|YouTube|Discord)$')
SPANISH = re.compile(r'[áéíóúñÁÉÍÓÚÑ¿¡]|\b(?:de|del|la|las|el|los|en|por|para|con|sin|una?|al|que|sus?|más|años?|'
                     r'intro|mayús|tecla|espacio|retroceso|supr|pág|abrir|cerrar|disponible|ninguno|ninguna|sí|tu|tus|'
                     r'es|no|se|ya|hay|y|o)\b', re.IGNORECASE)


def expressions(text: str) -> list[str]:
    """Tramos `[...]` dentro de comillas dobles, recorridos como en gui_text.localize_phrases."""
    found: list[str] = []
    original = gui_text._localize_expression
    try:
        gui_text._localize_expression = lambda expression, used: found.append(expression) or expression
        gui_text.localize_phrases(text)
    finally:
        gui_text._localize_expression = original
    return found


def text_tokens(text: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for expression in expressions(text):
        for token in gui_text.literals(expression):
            if LETTERS.search(token) and not TECHNICAL.match(token) and token not in gui_text.PHRASES:
                counts[token] += 1
    return counts


def spanish_tokens(text: str) -> Counter[str]:
    return Counter({token: n for token, n in text_tokens(text).items() if SPANISH.search(token)})


if __name__ == '__main__':
    build = Path(sys.argv[1])
    names = set(sys.argv[2:])
    for path in sorted((build / 'gui').rglob('*.gui')):
        if names and path.name not in names:
            continue
        counts = text_tokens(path.read_text(encoding='utf-8-sig'))
        if counts:
            print(f'== {path.relative_to(build).as_posix()} ({len(counts)} frases)')
            for token, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
                print(f'{n:5} {token!r}')
