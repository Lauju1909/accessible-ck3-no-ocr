"""Arma una release: carpeta y zip con install.bat, start.bat, uninstall.bat y un Python propio (0.9.1).

La release lleva el mod ya generado (app/payload) a partir de la copia de CK3 del desarrollador: es el
mismo para todos los jugadores con esa versión exacta del juego, y install.bat solo lo copia tras
comprobar que el juego del jugador coincide (launch_manifest.py). Decisión del jugador del 6 de
diciembre de 2026: las reglas de Paradox para mods permiten distribuirlo gratis, sin el ejecutable y
útil solo con el juego. app/python es una copia del intérprete que ejecuta este script, sin paquetes
de terceros: lo usan la compañera y la comprobación del juego. Los scripts de instalación son los de
desarrollo: app/aac-release.json los pone en modo release (dev-common.ps1).

Uso: python -B tools/build_release.py [--output CARPETA] [--game CARPETA_DE_CK3] [--no-zip]
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
TEMPLATES = TOOLS / 'release'
NAME = 'alfreds-accessible-ck3'
MARKER = 'aac-release.json'
# Scripts de instalación, arranque y desinstalación (sin las sondas), los datos que leen y la comprobación
# del juego. El generador no viaja: el mod va ya generado.
TOOL_FILES = ('dev-common.ps1', 'dev-install.ps1', 'dev-start.ps1', 'dev-uninstall.ps1', 'dev-logs.ps1',
              'DevPathInfo.cs', 'event_contract.json', 'launch_manifest.py')
# Documentación para jugadores, en inglés (idioma principal) y en español: documents/<idioma>/ en la release.
# Las instrucciones de instalación van en la raíz: README.txt y LEEME.txt (plantillas en tools/release/).
DOCS = {'english': ('STATUS.md', 'KEYS.md', 'THIRD-PARTY-NOTICES.md'),
        'spanish': ('ESTADO.md', 'ATAJOS.md', 'COMPONENTES-DE-TERCEROS.md')}
# Los que dicen la versión del mod y del juego: una traducción sin actualizar no la diría.
VERSIONED_DOCS = ('STATUS.md', 'KEYS.md', 'ESTADO.md', 'ATAJOS.md')
README_TEMPLATES = ('README.txt', 'LEEME.txt')
LAUNCHERS = ('install.bat', 'start.bat', 'uninstall.bat')
LIB_SKIP = {'site-packages', 'test', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'lib2to3'}
# En cualquier nivel de Lib. Los .pyc guardan la ruta de su fuente, que nombra el perfil del desarrollador;
# el Python del jugador los vuelve a compilar en su carpeta la primera vez.
LIB_SKIP_ANYWHERE = {'tests', 'idle_test', '__pycache__'}
DLL_SKIP = re.compile(r'^(_test|xxlimited|_ctypes_test|_tkinter|tcl|tk)|_d\.(pyd|dll|exe)$|\.pdb$', re.I)
# Lo derivado del juego solo puede estar en app/payload; nunca texturas, modelos ni el ejecutable.
GAME_SUFFIXES = ('.gui', '.yml', '.shortcuts', '.mod')
FORBIDDEN_SUFFIXES = ('.dds', '.mesh', '.exe', '.dll')


def mod_versions() -> tuple[str, str]:
    text = (TOOLS / 'build_mod.py').read_text(encoding='utf-8')
    version = re.search(r"^VERSION = '([^']+)'", text, re.M).group(1)
    game = re.search(r"^GAME_VERSION = '([^']+)'", text, re.M).group(1)
    return version, game


def skip_common(path: Path) -> bool:
    name = path.name
    return name.endswith(('.pdb', '.opt-1.pyc', '.opt-2.pyc'))


def copy_tree(source: Path, target: Path, skip_dir=lambda path: False, skip_file=skip_common) -> None:
    # os.walk ve también los archivos ocultos.
    for current, dirs, files in os.walk(source):
        current = Path(current)
        dirs[:] = sorted(name for name in dirs if not skip_dir(current / name))
        destination = target / current.relative_to(source)
        destination.mkdir(parents=True, exist_ok=True)
        for name in sorted(files):
            if not skip_file(current / name):
                shutil.copy2(current / name, destination / name)


def copy_python(target: Path) -> str:
    if sys.platform != 'win32' or sys.maxsize <= 2**32 or sys.implementation.name != 'cpython':
        raise SystemExit('La release necesita CPython de 64 bits para Windows.')
    base = Path(sys.base_prefix)
    stem = f'python{sys.version_info.major}{sys.version_info.minor}'
    for name in ('python.exe', 'pythonw.exe', 'python3.dll', f'{stem}.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt'):
        if not (base / name).is_file():
            raise SystemExit(f'Falta {base / name}; la release copia un Python instalado completo.')
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / name, target / name)
    copy_tree(base / 'DLLs', target / 'DLLs', skip_file=lambda path: bool(DLL_SKIP.search(path.name)))
    lib = base / 'Lib'
    copy_tree(lib, target / 'Lib',
              skip_dir=lambda path: (path.parent == lib and path.name in LIB_SKIP) or path.name in LIB_SKIP_ANYWHERE)
    (target / 'Lib/site-packages').mkdir(parents=True, exist_ok=True)
    return '.'.join(map(str, sys.version_info[:3]))


def home_leaks(folder: Path, home: Path | None = None) -> list[str]:
    """Archivos de `folder` que nombran el perfil del desarrollador, que delataría su nombre de usuario.

    Busca la ruta sin la unidad (`\\users\\nombre`), con barras de los dos tipos y dobladas, sin distinguir
    mayúsculas: así la encuentra también en binarios como los .pyc, que guardan la ruta de su fuente.
    """
    tail = str(home or Path.home()).lower().split(':', 1)[-1]
    needles = {tail.encode(), tail.replace('\\', '/').encode(), tail.replace('\\', '\\\\').encode()}
    return [str(path.relative_to(folder)) for path in sorted(folder.rglob('*'))
            if path.is_file() and any(needle in path.read_bytes().lower() for needle in needles)]


def generate_payload(game: Path, payload: Path, version: str, game_version: str) -> dict[str, object]:
    """Genera el mod con el Python del desarrollador (el generador necesita numpy y Pillow) y lo comprueba."""
    result = subprocess.run([sys.executable, '-B', str(TOOLS / 'build_mod.py'), '--game', str(game), '--output', str(payload)],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        raise SystemExit(f'No se pudo generar el mod:\n{result.stderr or result.stdout}')
    manifest = json.loads((payload / 'aac-manifest.json').read_text(encoding='utf-8-sig'))
    problems = []
    if manifest.get('version') != version or manifest.get('game_version') != game_version:
        problems.append(f'versión {manifest.get("version")} para CK3 {manifest.get("game_version")}')
    if (manifest.get('test_navigation') or manifest.get('gui_diagnostics', {}).get('experiment') != 'baseline'
            or manifest.get('collection_probe', {}).get('enabled') or manifest.get('character_probe', {}).get('enabled')):
        problems.append('variante de investigación o sonda')
    if not manifest.get('hashes'):
        problems.append('sin contrato de archivos del juego')
    leaks = home_leaks(payload)
    if leaks:
        problems.append(f'rutas del equipo en {leaks[:5]}')
    if problems:
        raise SystemExit(f'El mod generado no sirve para la release: {"; ".join(problems)}')
    return manifest


def check_docs(version: str, game_version: str) -> None:
    """Se niega si falta un documento en algún idioma o si alguno no nombra la versión actual."""
    problems = []
    for language, names in DOCS.items():
        for name in names:
            path = ROOT / name
            if not path.is_file():
                problems.append(f'falta {name} ({language})')
            elif name in VERSIONED_DOCS:
                text = path.read_text(encoding='utf-8')
                if version.replace('-', ' ') not in text or game_version not in text:
                    problems.append(f'{name} no dice la versión {version} para CK3 {game_version}')
    for name in README_TEMPLATES:
        if not (TEMPLATES / name).is_file():
            problems.append(f'falta la plantilla {name}')
    if problems:
        raise SystemExit('La documentación de la release no está completa: ' + '; '.join(problems))


def git_state() -> dict[str, object]:
    def git(*args: str) -> str:
        return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    try:
        return {'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain', '--untracked-files=no'))}
    except (OSError, subprocess.CalledProcessError):
        return {'commit': None, 'dirty': None}


CHECK = r'''
import ctypes, json, os, sys
app = os.path.abspath(sys.argv[1])
outside = [p for p in sys.path if p and not os.path.abspath(p).lower().startswith(app.lower() + os.sep)]
sys.path.insert(0, os.path.join(app, 'tools'))
import launch_manifest
companion = os.path.join(app, 'companion')
sys.path.insert(0, companion)
modules = sorted(name[:-3] for name in os.listdir(companion) if name.endswith('.py'))
for module in modules:
    __import__(module)
ctypes.WinDLL(os.path.join(app, 'mod', 'Tolk.dll'))
print(json.dumps({'prefix': sys.prefix, 'outside': outside, 'companion': modules}))
'''


def verify(release: Path) -> dict[str, object]:
    """Ejecuta el Python incluido como lo hará el jugador: sin el PATH del desarrollador y con variables trampa."""
    app = release / 'app'
    python = app / 'python/python.exe'
    system = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    env.update(PATH=f'{system / "System32"};{system}', PYTHONPATH=r'C:\aac-no-existe', PYTHONHOME=r'C:\aac-no-existe')
    with tempfile.TemporaryDirectory() as scratch:
        result = subprocess.run([str(python), '-E', '-s', '-B', '-c', CHECK, str(app)], cwd=scratch, env=env,
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            raise SystemExit(f'El Python de la release falla:\n{result.stderr}')
        report = json.loads(result.stdout.strip().splitlines()[-1])
        marker = Path(scratch) / 'pythonw.txt'
        subprocess.run([str(app / 'python/pythonw.exe'), '-E', '-s', '-B', '-c',
                        'import sys; open(sys.argv[1], "w", encoding="utf-8").write(sys.prefix)', str(marker)],
                       cwd=scratch, env=env, check=True, timeout=60)
        pythonw_prefix = marker.read_text(encoding='utf-8')
    if report['outside']:
        raise SystemExit(f'El Python de la release ve rutas ajenas: {report["outside"]}')
    for prefix in (report['prefix'], pythonw_prefix):
        if Path(prefix).resolve() != (app / 'python').resolve():
            raise SystemExit(f'El Python de la release no usa su propia carpeta: {prefix}')
    payload = app / 'payload'
    forbidden = []
    for path in release.rglob('*'):
        inside = payload in path.parents
        if (inside and path.suffix.lower() in FORBIDDEN_SUFFIXES) or (
                not inside and (path.suffix.lower() in GAME_SUFFIXES or path.name == 'aac-manifest.json')):
            forbidden.append(str(path.relative_to(release)))
    # Todo el paquete, no solo el mod: el Python copiado también puede nombrar el perfil.
    leaks = home_leaks(release)
    if leaks:
        raise SystemExit(f'La release nombra el perfil del desarrollador en {len(leaks)} archivos: {leaks[:5]}')
    if (app / 'out').exists() or forbidden:
        raise SystemExit(f'La release contiene archivos del juego fuera de app/payload: {forbidden[:10] or ["app/out"]}')
    return report


def remove_previous(path: Path) -> None:
    if not path.exists():
        return
    if not (path / 'app' / MARKER).is_file() and not path.name.endswith('.partial'):
        raise SystemExit(f'{path} existe y no es una release; no se borra.')
    shutil.rmtree(path)


def replace_release(stage: Path, final: Path) -> None:
    """Pone la release nueva en su sitio aunque haya una consola abierta en la carpeta.

    Una consola con la carpeta como directorio actual (la ventana de install.bat esperando una tecla)
    impide borrarla o renombrarla, pero no vaciarla. Se apartan primero todos sus elementos; si alguno
    está en uso (el Python de la release ejecutando la compañera), se devuelven y no se toca nada.
    """
    if not final.exists():
        stage.rename(final)
        return
    children = list(final.iterdir())
    if children and not (final / 'app' / MARKER).is_file():
        raise SystemExit(f'{final} existe y no es una release; no se borra.')
    trash = final.with_name(final.name + '.old')
    remove_previous(trash)
    trash.mkdir()
    moved: list[Path] = []
    try:
        for child in children:
            child.rename(trash / child.name)
            moved.append(child)
    except OSError as error:
        for child in moved:
            (trash / child.name).rename(child)
        trash.rmdir()
        raise SystemExit(f'La release anterior está en uso ({error.filename}); cierra el juego y la compañera y repite. '
                         f'La nueva queda en {stage}.')
    for child in stage.iterdir():
        child.rename(final / child.name)
    stage.rmdir()
    shutil.rmtree(trash)


def build(output: Path, game: Path, make_zip: bool) -> Path:
    version, game_version = mod_versions()
    check_docs(version, game_version)
    folder = f'{NAME}-{version.removesuffix("-experimental")}'
    final = output / folder
    stage = output / f'{folder}.partial'
    remove_previous(stage)
    app = stage / 'app'
    (app / 'tools').mkdir(parents=True)
    for name in TOOL_FILES:
        shutil.copy2(TOOLS / name, app / 'tools' / name)
    shutil.copytree(ROOT / 'companion', app / 'companion', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'mod', app / 'mod')
    python_version = copy_python(app / 'python')
    manifest = generate_payload(game, app / 'payload', version, game_version)
    for name in LAUNCHERS:
        shutil.copy2(TEMPLATES / name, stage / name)
    for name in README_TEMPLATES:
        readme = (TEMPLATES / name).read_text(encoding='utf-8').format(version=version, game_version=game_version)
        (stage / name).write_bytes(b'\xef\xbb\xbf' + readme.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))
    shutil.copy2(ROOT / 'LICENSE', stage / 'LICENSE')
    for language, names in DOCS.items():
        (stage / 'documents' / language).mkdir(parents=True)
        for name in names:
            shutil.copy2(ROOT / name, stage / 'documents' / language / name)
    shutil.copytree(ROOT / 'LICENSES', stage / 'LICENSES')
    info = {'name': NAME, 'version': version, 'game_version': game_version, 'session': manifest['session'],
            'python': python_version, **git_state(), 'built': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    (app / MARKER).write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    report = verify(stage)
    replace_release(stage, final)
    size = sum(path.stat().st_size for path in final.rglob('*') if path.is_file())
    print(f'Release: {final} ({size / 2**20:.0f} MB; mod {version} para CK3 {game_version}, sesión {manifest["session"]}; '
          f'Python {python_version}; {len(report["companion"])} módulos de la compañera)')
    if make_zip:
        archive = output / f'{folder}.zip'
        partial = output / f'{folder}.zip.partial'
        with zipfile.ZipFile(partial, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
            for path in sorted(final.rglob('*')):
                if path.is_file():
                    bundle.write(path, Path(folder) / path.relative_to(final))
        partial.replace(archive)
        print(f'Zip: {archive} ({archive.stat().st_size / 2**20:.0f} MB)')
    return final


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, default=ROOT, help='carpeta donde dejar la release (por defecto, la raíz del proyecto)')
    parser.add_argument('--game', type=Path, help='carpeta de CK3 (por defecto, la que encuentra build_mod.py)')
    parser.add_argument('--no-zip', action='store_true', help='no crear el zip')
    args = parser.parse_args()
    if args.game is None:
        from build_mod import GAME
        args.game = GAME
    build(args.output.resolve(), args.game, not args.no_zip)
