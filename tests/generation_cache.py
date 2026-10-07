"""Reutiliza una generación completa del mod entre pruebas del mismo proceso.

Generar cuesta unos 50 s y la salida solo depende de la sesión por sustitución
textual del UUID. Se genera una vez por combinación de opciones con una sesión
canónica y cada llamada recibe una copia con su sesión. Los errores (opciones
incompatibles, destino con archivos ajenos) se delegan siempre al generador real.
"""
from __future__ import annotations

import atexit
import json
from pathlib import Path
import shutil
import tempfile
import uuid

import build_mod

CANONICAL = str(uuid.UUID(int=0x0AAC0000_0000_4000_8000_000000000000))
_ROOT = Path(tempfile.mkdtemp(prefix='aac-generation-cache-'))
atexit.register(shutil.rmtree, _ROOT, ignore_errors=True)
_CACHE: dict[tuple, Path] = {}


def _copy(source: Path, target: Path, session: str) -> None:
    old, new = CANONICAL.encode(), session.encode()
    for path in source.rglob('*'):
        if path.is_file():
            destination = target / path.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(path.read_bytes().replace(old, new))


def generate(game: Path, output: Path, session: str, test: bool,
             experiment: str = 'baseline', **options) -> dict[str, object]:
    output = Path(output)
    uuid.UUID(session)
    occupied = output.exists() and any(output.iterdir())
    if occupied or session == CANONICAL:
        return build_mod.generate(game, output, session, test, experiment, **options)
    key = (str(Path(game).resolve()), test, experiment, tuple(sorted(options.items())))
    if key not in _CACHE:
        folder = _ROOT / str(len(_CACHE))
        folder.mkdir()
        build_mod.generate(game, folder, CANONICAL, test, experiment, **options)
        _CACHE[key] = folder
    output.mkdir(parents=True, exist_ok=True)
    _copy(_CACHE[key], output, session)
    return json.loads((output / 'aac-manifest.json').read_text(encoding='utf-8'))
