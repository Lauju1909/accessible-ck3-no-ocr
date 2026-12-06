"""Comprueba el contrato instalado sin generar ni escribir archivos del mod."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import uuid


def inspect_manifest(manifest_path: Path, game: Path, mode: str, installer: str = 'dev_install.bat',
                     release: bool = False) -> dict[str, str]:
    """release: el mod viene ya generado (0.9.1) y reinstalarlo no lo adapta a otro juego."""
    manifest = json.loads(manifest_path.read_text(encoding='utf-8-sig'))
    session = str(uuid.UUID(manifest['session']))
    character = manifest.get('character_probe', {}).get('enabled', False)
    collection = manifest.get('collection_probe', {}).get('enabled', False)
    if (bool(character), bool(collection)) != (mode == 'character', mode == 'collection'):
        flag = {'normal': '', 'character': ' -CharacterProbe', 'collection': ' -CollectionProbe'}[mode]
        raise ValueError(f'La variante instalada no corresponde al iniciador. Ejecuta {installer}{flag}.')
    if manifest.get('test_navigation') or manifest.get('gui_diagnostics', {}).get('experiment') != 'baseline':
        raise ValueError(f'La instalación contiene una variante de investigación. Ejecuta {installer}.')
    metadata = json.loads((game / 'launcher/launcher-settings.json').read_text(encoding='utf-8-sig'))
    if metadata.get('rawVersion') != manifest['game_version']:
        if release:
            raise ValueError(f'Esta versión del mod es para CK3 {manifest["game_version"]} y tu juego es CK3 '
                             f'{metadata.get("rawVersion")}. Hace falta una versión del mod para tu versión del juego.')
        raise ValueError(f'La versión de CK3 cambió; actualiza el mod con {installer}.')
    hashes = manifest.get('hashes')
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError(f'Falta el contrato de archivos del juego. Ejecuta {installer}.')
    for relative, expected in hashes.items():
        path = (game / relative).resolve()
        if not path.is_relative_to(game.resolve()):
            raise ValueError(f'Ruta de contrato fuera del juego: {relative}')
        if not path.is_file():
            raise ValueError(f'Falta un archivo de tu copia de CK3: {relative}. Verifica la integridad de los archivos '
                             'del juego en Steam.')
        with path.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest().upper()
        if actual != expected:
            if release:
                raise ValueError(f'Un archivo de tu copia de CK3 no es el que espera el mod: {relative}. Verifica la '
                                 'integridad de los archivos del juego en Steam; si sigue igual, hace falta una versión '
                                 'del mod para tu versión del juego.')
            raise ValueError(f'El archivo del juego cambió: {relative}. Actualiza el mod con {installer}.')
    return {'session': session, 'version': manifest['version'], 'game_version': manifest['game_version']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--game', required=True, type=Path)
    parser.add_argument('--mode', choices=('normal', 'character', 'collection'), default='normal')
    # 0.9.1: la release se instala con install.bat; los mensajes nombran el instalador que tiene el jugador.
    parser.add_argument('--installer', default='dev_install.bat')
    parser.add_argument('--release', action='store_true', help='el mod viene ya generado en la release')
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_manifest(args.manifest, args.game, args.mode, args.installer, args.release)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f'{error}\n')
