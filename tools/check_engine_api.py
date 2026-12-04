"""Comprueba que las funciones de la GUI generada existen en el ck3.exe instalado (0.9.0).

Tras un parche, una función retirada o renombrada no hace fallar la generación: la expresión queda muda en el juego y
solo lo dice error.log. Los nombres de las funciones de datos están en el ejecutable como texto (los cortos, como
valores inmediatos), así que se buscan como subcadena. Sobre las funciones que usa la propia GUI de CK3 1.21.1 el método
encuentra 5125 de 5138. Se aceptan además las macros de game/data_binding y los GetX('clave') de cada base de datos,
que el motor genera sin texto propio. Limitación: comprueba nombres, no a qué tipo pertenecen (en 0.9.0 pasó
HoldingTypeItem.CanConstructBuilding, que existe en otro tipo y CK3 1.21 rechazó al cargar).

Segunda comprobación, la aridad: si la GUI nativa llama a Tipo.Función siempre con argumentos y el mod la llama sin
ellos, o al revés, el motor la rechaza al cargar (0.9.0: HoldingTypeItem.GetTooltip( GetPlayer.Self ) y
HoldingView.GetHoldingUnderConstructionTooltip( GetPlayer.Self )). La prueba definitiva sigue siendo error.log tras
arrancar: CK3 carga toda la GUI en el menú y anota allí cada función desconocida (pdx_data_factory).

Uso: python -B tools/check_engine_api.py <carpeta de una generación>
Lista cada nombre que falta con los archivos del mod (tools/*.py) que lo usan; termina con código 1 si alguno lo usa el
propio mod (no solo el original del juego copiado en la generación).
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_mod  # noqa: E402

EXPRESSION = re.compile(r'\[([^\[\]"]*)\]')
NAME = re.compile(r'\.\s*([A-Za-z_]\w+)|\b([A-Za-z_]\w+)\s*\(')
# Funciones que el juego construye o resuelve sin texto propio en el ejecutable (comprobadas a mano).
KNOWN: frozenset[str] = frozenset()


def used_names(payload: Path) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for path in payload.rglob('*'):
        if path.suffix not in ('.gui', '.yml', '.txt'):
            continue
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        for expression in EXPRESSION.findall(text):
            expression = re.sub(r"'[^']*'", "''", expression)   # los textos entre comillas no son funciones
            for dotted, called in NAME.findall(expression):
                name = dotted or called
                if name[0].isupper():
                    result.setdefault(name, set()).add(path.relative_to(payload).as_posix())
    return result


def game_names(game: Path) -> set[str]:
    """Nombres de la GUI del juego y de sus macros (game/data_binding: ActivityTypeHasCooldown, TenetPopularityIs…)."""
    names: set[str] = set()
    for path in [*(game / 'game/gui').rglob('*.gui'), *(game / 'game/data_binding').glob('*.txt')]:
        names.update(re.findall(r'[A-Za-z_]\w+', path.read_text(encoding='utf-8-sig', errors='replace')))
    return names


CALL = re.compile(r'\b([A-Z]\w*)\.([A-Z]\w*)(\s*\(\s*(\)?))?')


def arities(paths) -> dict[tuple[str, str], set[str]]:
    """Tipo.Función → formas de llamada: 'none' (sin paréntesis), 'empty' (()) o 'args'."""
    result: dict[tuple[str, str], set[str]] = {}
    for path in paths:
        for kind, name, paren, close in CALL.findall(path.read_text(encoding='utf-8-sig', errors='replace')):
            result.setdefault((kind, name), set()).add('none' if not paren else 'empty' if close else 'args')
    return result


def arity_mismatches(payload: Path, game: Path) -> list[tuple[str, str]]:
    native = arities([*(game / 'game/gui').rglob('*.gui'), *(game / 'game/localization/english').rglob('*.yml'),
                      *(game / 'game/data_binding').glob('*.txt')])
    used = arities(p for p in payload.rglob('*') if p.suffix in ('.gui', '.yml', '.txt'))
    bad = []
    for key, forms in sorted(used.items()):
        expected = native.get(key)
        if not expected:
            continue
        if (expected == {'args'} and forms - {'args'}) or ('args' not in expected and 'args' in forms):
            bad.append(key)
    return bad


def database_getter(name: str, exe: bytes) -> bool:
    """GetX('clave') se genera a partir de la base de datos de X (CXDatabase) y no está como texto: GetFaithType,
    GetGeographicalRegion o GetBookmarkGroup existen aunque su nombre no aparezca en el ejecutable."""
    return name.startswith('Get') and exe.find(f'{name[3:]}Database'.encode()) >= 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('payload', type=Path)
    parser.add_argument('--game', type=Path, default=build_mod.GAME)
    args = parser.parse_args()
    exe = (args.game / 'binaries/ck3.exe').read_bytes()
    known = game_names(args.game)
    sources = {p.name: p.read_text(encoding='utf-8') for p in TOOLS.glob('*.py') if p.name != Path(__file__).name}
    missing = 0
    for name, files in sorted(used_names(args.payload).items()):
        if name in KNOWN or name in known or exe.find(name.encode()) >= 0 or database_getter(name, exe):
            continue
        modules = sorted(k for k, text in sources.items() if re.search(rf'\b{name}\b', text))
        if not modules:
            continue   # texto en español o un nombre del original copiado, no del mod
        missing += 1
        print(f'{name}: {", ".join(modules)} ({", ".join(sorted(files)[:3])})')
    print(f'{missing} funciones del mod no existen en {args.game / "binaries/ck3.exe"}.')
    wrong = 0
    for kind, name in arity_mismatches(args.payload, args.game):
        modules = sorted(k for k, text in sources.items() if re.search(rf'\b{name}\b', text))
        if modules:
            wrong += 1
            print(f'{kind}.{name}: argumentos distintos de la GUI nativa ({", ".join(modules)})')
    print(f'{wrong} funciones del mod con argumentos distintos de la GUI nativa.')
    return 1 if missing or wrong else 0


if __name__ == '__main__':
    raise SystemExit(main())
