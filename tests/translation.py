"""Textos del mod en los evaluadores de las pruebas (0.9.2, docs/traduccion-infraestructura-0.9.2.md).

La GUI generada pide los textos propios con `Localize('AAC_<clave>')`. `Environment` es el entorno de evaluación de
`GuiEvaluator`: al leer `Localize` devuelve una función que resuelve antes las claves del mod con el catálogo del
idioma del entorno (español por defecto, como las expectativas de las pruebas) y deja las demás a la `Localize` que
haya puesto la prueba (o devuelve la clave). Así una prueba que sustituye `Localize` por su propia tabla de claves del
juego sigue oyendo los textos del mod.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import lru_cache
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
for folder in ('tools', 'companion'):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))
import gui_text
import voice_text

# La compañera habla en inglés hasta saber el idioma del juego; las expectativas de las pruebas son en español. Lo
# fija una vez quien importa este módulo (GuiEvaluator lo hace); las pruebas en inglés usan voice_text.speaking().
voice_text.set_language('spanish')


def localizer(language: str = 'spanish', base: Callable[[str], str] | None = None) -> Callable[[str], str]:
    def localize(key: str) -> str:
        value = gui_text.resolve(key, language)
        if value is not None:
            return value
        return base(key) if base is not None else key
    return localize


class Environment(dict):
    """Entorno de `eval` cuya `Localize` conoce los textos del mod en `language`."""

    def __init__(self, *args, language: str = 'spanish', **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.language = language

    def __getitem__(self, key: str):
        if key == 'Localize':
            return localizer(self.language, dict.get(self, 'Localize'))
        return dict.__getitem__(self, key)

    def derive(self, extra: Mapping[str, object] | None = None) -> 'Environment':
        """Copia con más nombres (el contexto de una fila), en el mismo idioma."""
        return Environment({**self, **(extra or {})}, language=self.language)


@lru_cache(maxsize=None)
def game_texts(language: str) -> dict[str, str]:
    """Localización del juego instalado (`clave: valor`), con las referencias `$clave$` resueltas."""
    from build_mod import GAME
    pattern = re.compile(r'^[ \t]+([A-Za-z0-9_.\-]+):\d*[ \t]*"(.*)"[ \t]*$', re.MULTILINE)
    texts: dict[str, str] = {}
    for path in sorted((GAME / 'game/localization' / language).rglob('*.yml')):
        texts.update(pattern.findall(path.read_text(encoding='utf-8-sig', errors='replace')))
    reference = re.compile(r'\$([A-Za-z0-9_.\-]+)\$')
    for _ in range(3):
        texts = {k: reference.sub(lambda m: texts.get(m.group(1), m.group(0)), v) for k, v in texts.items()}
    return texts


def game_localize(language: str = 'spanish', keys: tuple[str, ...] = ()) -> Callable[[str], str]:
    """`Localize` de las claves del juego `keys` con su texto real en `language`; las demás devuelven la clave."""
    texts = game_texts(language)
    known = {key: texts[key] for key in keys}
    return lambda key: known.get(key, key)
