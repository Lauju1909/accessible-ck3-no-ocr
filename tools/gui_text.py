"""Textos propios de la interfaz generada, por idioma (0.9.2, docs/traduccion-infraestructura-0.9.2.md).

La GUI no lleva literales en español: cada texto del mod es `Localize('AAC_<clave>')` y el generador escribe
`localization/<idioma>/aac_ui_l_<idioma>.yml` para los nueve idiomas de CK3. El juego carga el de su idioma: el
español sale en `spanish` y el inglés en los demás, hasta que haya más catálogos. El inglés es la referencia
(`gui_text_english.TEXTS`); `gui_text_spanish.TEXTS` debe tener las mismas claves.

Cada archivo lleva además `AAC_LANG` con el nombre del idioma del juego («english», «spanish»…): los emisores lo
añaden tras `|AAC_END|` (`language_pad`) y la compañera habla en ese idioma (companion/voice_text.py).

0.9.3 (docs/traduccion-gui-0.9.3.md): las frases que el generador sigue escribiendo en español ('Ubicación: ') se
traducen al final de la generación. `gui_text_english.PHRASES` lleva {frase española: frase inglesa}; la clave de cada
una es `p` y diez cifras de su SHA-1 (`phrase_key`), y `localize_output` cambia cada literal de la GUI que coincida
exactamente con una frase, solo dentro de las expresiones `[...]`, por `Localize('AAC_p…')`. El español es la propia
frase. Un texto con dos traducciones según el contexto usa `t('clave')` en el código, que el paso no toca.

Reglas de los valores (`check`), aprendidas del motor:
- texto fijo, sin `[ ] $ # @ £ § " \\ |` ni saltos de línea: `Localize` no recibe el contexto de datos del widget
  (0.6.22) y la barra es el separador del transporte;
- una clave ausente se oiría como la propia clave, así que los dos catálogos tienen las mismas;
- las claves son cortas (el presupuesto de las expresiones del HUD, tests/test_expression_budget.py).
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

import gui_phrases_english
import gui_phrases_german
import gui_text_english
import gui_text_german
import gui_text_spanish

PREFIX = 'AAC_'
LANGUAGE_KEY = 'AAC_LANG'
# Los mismos nueve idiomas que la localización del mapa (province_navigation.LANGUAGES).
LANGUAGES = ('english', 'french', 'german', 'japanese', 'korean', 'polish', 'russian', 'simp_chinese', 'spanish')
CATALOGS = {'english': gui_text_english.TEXTS, 'german': gui_text_german.TEXTS, 'spanish': gui_text_spanish.TEXTS}
PHRASE_CATALOGS = {'english': gui_phrases_english.PHRASES, 'german': gui_phrases_german.PHRASES}
REFERENCE = 'english'
KEY = re.compile(r'[a-z][a-z0-9_]{0,23}')
FORBIDDEN = re.compile(r'[\[\]$#@£§"\\|\r\n\x15\x16]')
# Marca del idioma tras |AAC_END|, antes del relleno que fuerza el volcado de debug.log; la compañera la lee del
# texto en bruto (Decoder descarta lo que sigue a |AAC_END|). Sin comando de consola nuevo (console.cpp:1245).
LANGUAGE_MARK = 'AACLANG='
PHRASES = gui_phrases_english.PHRASES
# Valores de protocolo que la compañera interpreta: nunca pueden traducirse aunque parezcan palabras.
PROTOCOL_VALUES = frozenset({'guerra', 'mar', 'sea', 'des', 'ple', 'senor', 'none', 'yes', 'no', 'known', 'unknown',
                             'ambiguous', 'cancel', 'apply', 'open', 'category', 'tab', 'row', 'scalar', 'empty'})
# Salidas que el paso final no traduce. 0.9.3 dejó fuera la vista de condado por sus dos onclick gigantes del cursor;
# 0.9.5 (docs/traduccion-condado-0.9.5.md) la traduce: esas expresiones no llevan texto y no crecen al traducir.
UNTRANSLATED_OUTPUTS: frozenset[str] = frozenset()


def phrase_key(phrase: str) -> str:
    return 'p' + hashlib.sha1(phrase.encode('utf-8')).hexdigest()[:10]


_PHRASE_KEYS = {phrase_key(phrase): phrase for phrase in PHRASES}


def t(key: str) -> str:
    """Expresión GUI del texto `key` en el idioma del juego."""
    if key not in CATALOGS[REFERENCE]:
        raise KeyError(f'Texto de la interfaz sin catálogo: {key}')
    return f"Localize('{PREFIX}{key}')"


def text(key: str, language: str = REFERENCE) -> str:
    """Texto de `key` (o de una frase, `p…`) en `language`; los idiomas sin catálogo usan el inglés."""
    if key in _PHRASE_KEYS:
        phrase = _PHRASE_KEYS[key]
        lang = catalog_language(language)
        if lang == 'spanish':
            return phrase
        return PHRASE_CATALOGS.get(lang, PHRASES).get(phrase, PHRASES[phrase])
    catalog = CATALOGS.get(language, CATALOGS[REFERENCE])
    return catalog.get(key, CATALOGS[REFERENCE][key])


def catalog_language(language: str) -> str:
    return language if language in CATALOGS else REFERENCE


def resolve(key: str, language: str = 'spanish') -> str | None:
    """Valor de una clave `Localize` del mod, o None si no es del mod (para los evaluadores de las pruebas)."""
    if key == LANGUAGE_KEY:
        return language
    if key.startswith(PREFIX) and (key[len(PREFIX):] in CATALOGS[REFERENCE] or key[len(PREFIX):] in _PHRASE_KEYS):
        return text(key[len(PREFIX):], language)
    return None


# Un literal entre comillas simples; el argumento de un Localize('…') existente es una clave, nunca una frase, y se
# consume entero para que las comillas sigan emparejadas.
LITERAL = re.compile(r"Localize\('[^'\n]*'\)|'([^'\n]*)'")


def literals(expression: str) -> list[str]:
    """Literales de una expresión, sin los argumentos de Localize."""
    return [m.group(1) for m in LITERAL.finditer(expression) if m.group(1) is not None]


def _localize_expression(expression: str, used: set[str]) -> str:
    def replace(match: re.Match[str]) -> str:
        phrase = match.group(1)
        if phrase is None or phrase not in PHRASES:
            return match.group(0)
        used.add(phrase)
        return f"Localize('{PREFIX}{phrase_key(phrase)}')"
    return LITERAL.sub(replace, expression)


def localize_phrases(text: str, used: set[str] | None = None) -> str:
    """Cambia por Localize las frases de PHRASES que aparecen como literal entero dentro de una expresión `[...]`.

    Recorre el .gui como el motor: fuera de comillas dobles, # abre un comentario; dentro, solo los tramos entre
    corchetes son expresiones. También acepta una expresión suelta, sin comillas (las pruebas)."""
    used = set() if used is None else used
    if '"' not in text and text.lstrip().startswith(('Concatenate', 'Select_', 'Localize', "'")):
        return _localize_expression(text, used)
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '#':
            end = text.find('\n', i)
            end = n if end < 0 else end
            out.append(text[i:end])
            i = end
        elif c == '"':
            end = text.find('"', i + 1)
            if end < 0:
                raise ValueError('Comillas sin cerrar en la GUI generada.')
            out.append('"' + _localize_quoted(text[i + 1:end], used) + '"')
            i = end + 1
        else:
            j = i
            while j < n and text[j] not in '#"':
                j += 1
            out.append(text[i:j])
            i = j
    return ''.join(out)


def _localize_quoted(value: str, used: set[str]) -> str:
    out, depth, start, i = [], 0, 0, 0
    in_token = False
    while i < len(value):
        c = value[i]
        if depth and c == "'":
            in_token = not in_token
        elif not in_token and c == '[':
            if depth == 0:
                out.append(value[start:i])
                start = i
            depth += 1
        elif not in_token and c == ']' and depth:
            depth -= 1
            if depth == 0:
                out.append(_localize_expression(value[start:i + 1], used))
                start = i + 1
        i += 1
    out.append(value[start:])
    return ''.join(out)


def localize_output(output: Path) -> set[str]:
    """Paso final de la generación sobre los .gui del mod; devuelve las frases usadas."""
    used: set[str] = set()
    for path in sorted((output / 'gui').rglob('*.gui')):
        relative = path.relative_to(output).as_posix()
        if relative in UNTRANSLATED_OUTPUTS:
            continue
        text = path.read_text(encoding='utf-8-sig')
        new = localize_phrases(text, used)
        if new != text:
            path.write_text(new, encoding='utf-8-sig')
    return used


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
    for phrase, english in PHRASES.items():
        for value in (phrase, english):
            if not isinstance(value, str) or not value.strip() or FORBIDDEN.search(value) or "'" in value:
                raise ValueError(f'Frase no admitida: {phrase!r} -> {english!r}')
        if phrase.strip().lower() in PROTOCOL_VALUES:
            raise ValueError(f'Valor de protocolo en las frases: {phrase!r}')
    for language, phrase_catalog in PHRASE_CATALOGS.items():
        if language == REFERENCE:
            continue
        missing_p, extra_p = set(PHRASES) - set(phrase_catalog), set(phrase_catalog) - set(PHRASES)
        if missing_p or extra_p:
            raise ValueError(f'Frases de {language} distintas del inglés: faltan {len(missing_p)}, sobran {len(extra_p)}')
        for phrase, translated in phrase_catalog.items():
            if not isinstance(translated, str) or not translated.strip() or FORBIDDEN.search(translated) or "'" in translated:
                raise ValueError(f'Frase no admitida en {language}: {phrase!r} -> {translated!r}')
    if set(_PHRASE_KEYS) & set(reference) or len(_PHRASE_KEYS) != len(PHRASES):
        raise ValueError('Clave de frase repetida o igual a una clave de texto.')


def localization(language: str) -> str:
    catalog = CATALOGS[catalog_language(language)]
    lines = [f'l_{language}:', f' {LANGUAGE_KEY}:0 "{language}"']
    lines += [f' {PREFIX}{key}:0 "{catalog[key]}"' for key in sorted(CATALOGS[REFERENCE])]
    lines += [f' {PREFIX}{key}:0 "{text(key, language)}"' for key in sorted(_PHRASE_KEYS)]
    return '\n'.join(lines) + '\n'


def localization_outputs() -> list[str]:
    return [f'localization/{language}/aac_ui_l_{language}.yml' for language in LANGUAGES]


def keys() -> list[str]:
    return [LANGUAGE_KEY, *(PREFIX + key for key in sorted(CATALOGS[REFERENCE])),
            *(PREFIX + key for key in sorted(_PHRASE_KEYS))]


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
