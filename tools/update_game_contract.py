"""Reescribe el contrato de versión del generador con los hashes de la instalación de CK3 (0.9.0).

Tras un parche del juego: `python -B tools/update_game_contract.py --list` dice qué archivos contratados cambiaron
sin tocar nada; sin `--list` sustituye cada hash antiguo por el nuevo y la versión de `launcher-settings.json` en
build_mod.py, new_game.py, province_navigation.py, probe_bookmark_collections.py y event_contract.json; el contrato
geográfico (geography_contract.json) se rehace con todos los archivos de sus carpetas.
Actualizar el contrato no porta el mod: antes hay que generar, comparar con la generación anterior y revisar.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_mod  # noqa: E402
import geography_inventory  # noqa: E402
import new_game  # noqa: E402
import probe_bookmark_collections as bookmarks  # noqa: E402
import province_navigation  # noqa: E402

CONTRACT = TOOLS / 'event_contract.json'
SOURCES = ('build_mod.py', 'new_game.py', 'province_navigation.py', 'probe_bookmark_collections.py')


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def contracted() -> dict[str, str]:
    frozen = json.loads(CONTRACT.read_text(encoding='utf-8'))
    result = {**build_mod.HASHES, **frozen['hashes'], **frozen['localization_hashes'],
              **province_navigation.MAP_HASHES}
    result[new_game.BOOKMARKS] = new_game.BOOKMARKS_HASH
    result[bookmarks.GROUPS] = bookmarks.GROUPS_HASH
    result[bookmarks.BOOKMARK_DEFINITIONS] = bookmarks.BOOKMARK_DEFINITIONS_HASH
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, default=build_mod.GAME)
    parser.add_argument('--list', action='store_true', help='solo enumera los archivos cambiados')
    args = parser.parse_args()
    version = json.loads((args.game / 'launcher/launcher-settings.json').read_text(encoding='utf-8-sig'))['rawVersion']
    old = contracted()
    new = {relative: sha(args.game / relative) for relative in old}
    changed = sorted(r for r in old if old[r] != new[r])
    print(f'CK3 {version}; contrato {build_mod.GAME_VERSION}; {len(changed)} de {len(old)} archivos cambiados.')
    for relative in changed:
        print(' ', relative)
    if args.list:
        return 0
    replacements = {old[r]: new[r] for r in changed}
    for name in SOURCES:
        path = TOOLS / name
        text = path.read_text(encoding='utf-8')
        text = re.sub(r'[0-9A-F]{64}', lambda m: replacements.get(m.group(0), m.group(0)), text)
        if name == 'build_mod.py':
            text = re.sub(r"^GAME_VERSION = '[^']*'", f"GAME_VERSION = '{version}'", text, count=1, flags=re.M)
        path.write_text(text, encoding='utf-8')
    frozen = json.loads(CONTRACT.read_text(encoding='utf-8'))
    frozen['game_version'] = version
    for key in ('hashes', 'localization_hashes'):
        frozen[key] = {relative: new[relative] for relative in frozen[key]}
    CONTRACT.write_text(json.dumps(frozen, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    geography = {p.relative_to(args.game).as_posix(): sha(p) for directory in (geography_inventory.REGIONS,
                 geography_inventory.TITLES) for p in sorted((args.game / directory).glob('*.txt'))}
    previous = json.loads(geography_inventory.CONTRACT.read_text(encoding='utf-8'))
    print(f'Contrato geográfico: {sum(k in previous and previous[k] != v for k, v in geography.items())} cambiados, '
          f'{len(geography.keys() - previous.keys())} nuevos, {len(previous.keys() - geography.keys())} retirados.')
    geography_inventory.CONTRACT.write_text(json.dumps(geography, indent=2, ensure_ascii=False) + '\n',
                                            encoding='utf-8')
    print(f'Contrato reescrito para CK3 {version}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
