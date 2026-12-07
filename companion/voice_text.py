"""Textos que dice la compañera, en el idioma del juego (0.9.2, docs/traduccion-infraestructura-0.9.2.md).

El idioma lo dice el juego: cada `.yml` del mod lleva `AAC_LANG` («english», «spanish»…) y los emisores lo añaden
tras `|AAC_END|` como ` AACLANG=<idioma>` (tools/gui_text.py). Antes del primer mensaje se usa el valor `language`
de `pdx_settings.txt` del perfil. Hay catálogos de inglés y español; cualquier otro idioma usa el inglés, que es la
referencia (`voice_text_english.TEXTS`).

Los textos del juego llegan ya en su idioma y no pasan por aquí.
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from pathlib import Path
import re
from typing import Iterator

import voice_text_english
import voice_text_german
import voice_text_spanish

MODULES = {'english': voice_text_english, 'german': voice_text_german, 'spanish': voice_text_spanish}
CATALOGS = {language: module.TEXTS for language, module in MODULES.items()}
REFERENCE = 'english'
GAME_LANGUAGES = ('english', 'french', 'german', 'japanese', 'korean', 'polish', 'russian', 'simp_chinese', 'spanish')
MARK = re.compile(rb' AACLANG=([a-z_]{2,16}) ')
SETTINGS = re.compile(r'"language"\s*=\s*\{[^}]*?\bvalue\s*=\s*"l_([a-z_]+)"', re.DOTALL)

_state = {'game': '', 'language': REFERENCE}


def language() -> str:
    """Idioma del catálogo en uso («english» o «spanish»)."""
    return _state['language']


def game_language() -> str:
    """Idioma que publicó el juego o el perfil («french»…); vacío si aún no se sabe."""
    return _state['game']


def set_language(game: str) -> bool:
    """Fija el idioma del juego; devuelve True si cambia el catálogo o el idioma del juego."""
    if game not in GAME_LANGUAGES:
        raise ValueError(f'Idioma del juego desconocido: {game}')
    previous = (_state['game'], _state['language'])
    _state['game'] = game
    _state['language'] = game if game in CATALOGS else REFERENCE
    return previous != (_state['game'], _state['language'])


@contextmanager
def speaking(game: str) -> Iterator[None]:
    """Idioma temporal (pruebas): restaura el anterior al salir."""
    previous = dict(_state)
    set_language(game)
    try:
        yield
    finally:
        _state.update(previous)


def t(key: str, *args: object, **values: object) -> str:
    """Texto de `key` en el idioma en uso; los valores se insertan con str.format."""
    text = CATALOGS[_state['language']].get(key)
    if text is None:
        text = CATALOGS[REFERENCE][key]
    return text.format(*args, **values) if args or values else text


class Localized(Mapping):
    """Tabla de los catálogos (ICONS, SHEET_ICONS…) en el idioma en uso, leída en cada consulta.

    Cada capa sustituye a las anteriores; lo que falte en el idioma en uso sale del inglés."""

    def __init__(self, *layers: str) -> None:
        self.layers = layers
        self._tables: dict[str, dict[str, str]] = {}

    def table(self) -> dict[str, str]:
        language = _state['language']
        table = self._tables.get(language)
        if table is None:
            table = {}
            for layer in self.layers:
                table.update(getattr(MODULES[REFERENCE], layer))
                table.update(getattr(MODULES[language], layer, {}))
            self._tables[language] = table
        return table

    def __getitem__(self, key: str) -> str:
        return self.table()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.table())

    def __len__(self) -> int:
        return len(self.table())


_rules: dict[tuple[str, str], re.Pattern[str]] = {}


def rule(key: str) -> re.Pattern[str]:
    """Expresión regular de `RULES` para leer texto del juego en el idioma en uso (p. ej. «de estrés» / «stress»)."""
    language = _state['language']
    pattern = _rules.get((language, key))
    if pattern is None:
        source = MODULES[language].RULES.get(key, MODULES[REFERENCE].RULES[key])
        pattern = _rules[(language, key)] = re.compile(source, re.IGNORECASE)
    return pattern


def settings_language(profile: Path) -> str | None:
    """Idioma de `pdx_settings.txt` («l_english» → «english»), o None si no se puede leer."""
    try:
        text = (profile / 'pdx_settings.txt').read_text(encoding='utf-8-sig', errors='replace')
    except OSError:
        return None
    match = SETTINGS.search(text)
    return match.group(1) if match and match.group(1) in GAME_LANGUAGES else None


class LanguageMarks:
    """Busca la marca del idioma en el texto en bruto de debug.log, aunque llegue partida entre dos lecturas."""
    KEEP = 32

    def __init__(self) -> None:
        self.tail = b''

    def feed(self, chunk: bytes) -> str | None:
        data = self.tail + chunk
        matches = list(MARK.finditer(data))
        # Lo que sigue a la última marca completa puede ser el principio de otra; una marca ya leída no se repite.
        self.tail = data[matches[-1].end() if matches else 0:][-self.KEEP:]
        known = [m.group(1).decode('ascii') for m in matches if m.group(1).decode('ascii') in GAME_LANGUAGES]
        return known[-1] if known else None
