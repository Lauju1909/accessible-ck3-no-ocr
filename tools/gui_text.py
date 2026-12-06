"""Textos propios de la interfaz generada, por idioma (0.9.2, docs/traduccion-infraestructura-0.9.2.md).

La GUI no lleva literales en español: cada texto del mod es `Localize('AAC_<clave>')` y el generador escribe
`localization/<idioma>/aac_ui_l_<idioma>.yml` para los nueve idiomas de CK3. El juego carga el de su idioma: el
español sale en `spanish` y el inglés en los demás, hasta que haya más catálogos. El inglés es la referencia
(`gui_text_english.TEXTS`); `gui_text_spanish.TEXTS` debe tener las mismas claves.

Cada archivo lleva además `AAC_LANG` con el nombre del idioma del juego («english», «spanish»…): los emisores lo
añaden tras `|AAC_END|` (`language_pad`) y la compañera habla en ese idioma (companion/voice_text.py).

Reglas de los valores (`check`), aprendidas del motor:
- texto fijo, sin `[ ] $ # @ £ § " \\ |` ni saltos de línea: `Localize` no recibe el contexto de datos del widget
  (0.6.22) y la barra es el separador del transporte;
- una clave ausente se oiría como la propia clave, así que los dos catálogos tienen las mismas;
- las claves son cortas (el presupuesto de las expresiones del HUD, tests/test_expression_budget.py).
"""
from __future__ import annotations

from pathlib import Path
import re

import gui_text_english
import gui_text_spanish

PREFIX = 'AAC_'
LANGUAGE_KEY = 'AAC_LANG'
# Los mismos nueve idiomas que la localización del mapa (province_navigation.LANGUAGES).
LANGUAGES = ('english', 'french', 'german', 'japanese', 'korean', 'polish', 'russian', 'simp_chinese', 'spanish')
CATALOGS = {'english': gui_text_english.TEXTS, 'spanish': gui_text_spanish.TEXTS}
REFERENCE = 'english'
KEY = re.compile(r'[a-z][a-z0-9_]{0,23}')
FORBIDDEN = re.compile(r'[\[\]$#@£§"\\|\r\n\x15\x16]')
# Marca del idioma tras |AAC_END|, antes del relleno que fuerza el volcado de debug.log; la compañera la lee del
# texto en bruto (Decoder descarta lo que sigue a |AAC_END|). Sin comando de consola nuevo (console.cpp:1245).
LANGUAGE_MARK = 'AACLANG='


def t(key: str) -> str:
    """Expresión GUI del texto `key` en el idioma del juego."""
    if key not in CATALOGS[REFERENCE]:
        raise KeyError(f'Texto de la interfaz sin catálogo: {key}')
    return f"Localize('{PREFIX}{key}')"


def text(key: str, language: str = REFERENCE) -> str:
    """Texto de `key` en `language`; los idiomas sin catálogo usan el inglés."""
    catalog = CATALOGS.get(language, CATALOGS[REFERENCE])
    return catalog.get(key, CATALOGS[REFERENCE][key])


def catalog_language(language: str) -> str:
    return language if language in CATALOGS else REFERENCE


def resolve(key: str, language: str = 'spanish') -> str | None:
    """Valor de una clave `Localize` del mod, o None si no es del mod (para los evaluadores de las pruebas)."""
    if key == LANGUAGE_KEY:
        return language
    if key.startswith(PREFIX) and key[len(PREFIX):] in CATALOGS[REFERENCE]:
        return text(key[len(PREFIX):], language)
    return None


def language_pad(pad: str) -> str:
    """Relleno de un mensaje con la marca del idioma delante: ` AACLANG=<idioma> xxxx…`."""
    # El espacio inicial del relleno separa el nombre del idioma de las «x».
    if not (pad.startswith("' x") and pad.endswith("x'")):
        raise ValueError('El relleno debe ser un literal de la GUI que empiece por un espacio.')
    return f"Concatenate(' {LANGUAGE_MARK}', Concatenate(Localize('{LANGUAGE_KEY}'), {pad}))"


def check() -> None:
    """Catálogos completos y valores admitidos por la localización de CK3 y por el transporte."""
    reference = CATALOGS[REFERENCE]
    for language, catalog in CATALOGS.items():
        missing, extra = set(reference) - set(catalog), set(catalog) - set(reference)
        if missing or extra:
            raise ValueError(f'Catálogo {language} distinto del inglés: faltan {sorted(missing)}, sobran {sorted(extra)}')
        for key, value in catalog.items():
            if not KEY.fullmatch(key):
                raise ValueError(f'Clave de texto no admitida: {key}')
            if not isinstance(value, str) or not value or FORBIDDEN.search(value):
                raise ValueError(f'Texto no admitido en {language}/{key}: {value!r}')


def localization(language: str) -> str:
    catalog = CATALOGS[catalog_language(language)]
    lines = [f'l_{language}:', f' {LANGUAGE_KEY}:0 "{language}"']
    lines += [f' {PREFIX}{key}:0 "{catalog[key]}"' for key in sorted(CATALOGS[REFERENCE])]
    return '\n'.join(lines) + '\n'


def localization_outputs() -> list[str]:
    return [f'localization/{language}/aac_ui_l_{language}.yml' for language in LANGUAGES]


def keys() -> list[str]:
    return [LANGUAGE_KEY, *(PREFIX + key for key in sorted(CATALOGS[REFERENCE]))]


def check_collisions(game: Path, output: Path) -> None:
    """Las claves del mod no pueden repetir el hash de otra del juego ni de otra del mod (localización por murmur3)."""
    from province_navigation import game_localization_hashes, murmur3
    taken = game_localization_hashes(game)
    pattern = re.compile(r'^[ \t]*([^\s:#"]+):\d*[ \t]*"', re.MULTILINE)
    others: set[int] = set()
    for path in sorted((output / 'localization/english').glob('*.yml')):
        if path.name != 'aac_ui_l_english.yml':
            others.update(murmur3(k) for k in pattern.findall(path.read_text(encoding='utf-8-sig')))
    own = [murmur3(k) for k in keys()]
    clashes = [k for k, h in zip(keys(), own) if h in taken or h in others]
    if len(set(own)) != len(own) or clashes:
        raise ValueError(f'Colisión de hash en las claves de texto del mod: {clashes}')


def write_localization(game: Path, output: Path) -> None:
    check()
    for relative, language in zip(localization_outputs(), LANGUAGES):
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(localization(language), encoding='utf-8-sig')
    check_collisions(game, output)
