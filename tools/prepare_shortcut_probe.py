"""Prepara una variante aislada. No instala en Documentos ni arranca CK3."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import uuid

from build_mod import GAME, ROOT, generate
from shortcut_diagnostics import EXPERIMENTS


def prepare(experiment: str, game: Path = GAME) -> dict[str, str]:
    if experiment not in EXPERIMENTS:
        raise ValueError('Experimento desconocido.')
    session = str(uuid.uuid4())
    payload = ROOT / 'out/shortcut-probes' / session
    profile = ROOT / 'runtime/shortcut-probes' / session
    generate(game, payload, session, False, experiment)
    (profile/'mod').mkdir(parents=True)
    (profile/'mod/alfreds-accessible-ck3.mod').write_text(
        (payload/'descriptor.mod').read_text(encoding='utf-8') + f'path="{payload.as_posix()}"\n', encoding='utf-8')
    (profile/'dlc_load.json').write_text(json.dumps(
        {'enabled_mods': ['mod/alfreds-accessible-ck3.mod'], 'disabled_dlcs': []}), encoding='utf-8')
    (profile/'pdx_settings.txt').write_text(
        '"System"={ "language"={ version=0 value="l_spanish" } }', encoding='utf-8')
    result = {'session': session, 'experiment': experiment, 'payload': str(payload), 'profile': str(profile),
              'scope': 'Sin acciones automáticas. Requiere teclado; no valida atajos mediante callbacks.'}
    (profile/'probe.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment', choices=EXPERIMENTS, default='baseline', nargs='?')
    parser.add_argument('--game', type=Path, default=GAME)
    args = parser.parse_args()
    print(json.dumps(prepare(args.experiment, args.game), ensure_ascii=False))
