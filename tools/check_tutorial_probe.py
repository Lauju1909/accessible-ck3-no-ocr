"""Valida el recorrido de la sonda interna del tutorial y guarda evidencia compacta."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'companion'))
from protocol import Decoder, Focus

EXPECTED = [('main','continue'), ('tutorial','title'), ('tutorial','intro'),
            ('tutorial','recommend'), ('tutorial','close'), ('bookmarks','summary'),
            ('bookmarks','back'), ('main','new')]


def check(pointer: Path) -> dict[str, object]:
    probe = json.loads(pointer.read_text(encoding='utf-8-sig'))
    payload, profile = Path(probe['payload']), Path(probe['profile'])
    manifest = json.loads((payload/'aac-manifest.json').read_text(encoding='utf-8-sig'))
    identities = {c['identity']: (c['logical_id'], c['section']) for c in manifest['controls']}
    readings = {c['identity']: (c['window'], c['logical_id'], c['section'], c['role']) for c in manifest['reading_controls']}
    decoder = Decoder(manifest['session'], identities, readings)
    focus = Focus()
    items = []
    with (profile/'logs/debug.log').open('rb') as stream:
        while chunk := stream.read(65536):
            items.extend(decoder.feed(chunk))
    accepted = [i for i in items if focus.accept(i)]
    route = [(i.window, i.logical_id) for i in accepted]
    error_bytes = (profile/'logs/error.log').stat().st_size
    passed = route == EXPECTED and not decoder.errors and error_bytes == 0 and len(accepted) == len(items)
    result = {**probe, 'scope': 'Sonda interna; sin teclado físico ni salida de voz',
              'passed': passed, 'expected': EXPECTED,
              'items': [asdict(i) for i in accepted], 'protocol_errors': decoder.errors,
              'error_log_bytes': error_bytes, 'rejected_snapshots': len(items)-len(accepted),
              'payload_hashes': {f: hashlib.sha256((payload/f).read_bytes()).hexdigest()
                                 for f in ('gui/frontend_main.gui','gui/frontend_bookmarks.gui')},
              'game_hashes': manifest['hashes']}
    evidence = ROOT/'docs/evidencia'/('tutorial-sonda-'+manifest['session']+'.json')
    evidence.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return {'evidence': str(evidence), 'passed': passed, 'route': route, 'errors': decoder.errors, 'error_log_bytes': error_bytes}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pointer', nargs='?', type=Path, default=ROOT/'out/tutorial-probe-current.json')
    result = check(parser.parse_args().pointer)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result['passed'] else 1)
