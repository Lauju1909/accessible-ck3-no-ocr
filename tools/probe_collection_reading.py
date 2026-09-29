"""Comprobación interna del enlace AAC3; nunca acredita teclado físico o audición."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

from gui_source import apply_edits, parse
from probe_tutorial import prepare as prepare_tutorial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'companion'))
from protocol import Decoder, Item
from collection_model import CollectionStore


def prepare() -> dict[str, str]:
    result = prepare_tutorial()
    payload = Path(result['payload'])
    for filename in ('frontend_main.gui', 'frontend_bookmarks.gui'):
        path = payload / 'gui' / filename
        source = path.read_text(encoding='utf-8-sig')
        edits = []
        tree = parse(source)
        # Los marcadores antiguos no deben constituir un segundo emisor.
        for block in tree.descendants():
            if (block.get('name') or '').startswith('aac_probe_'):
                for prop in block.properties:
                    if 'ExecuteConsoleCommand(' in prop.value:
                        edits.append((prop.start, prop.end, 'on_finish = "[NOP]"'))
        if filename == 'frontend_bookmarks.gui':
            first = next(b for b in tree.descendants() if b.get('name') == 'aac_probe_focus_back')
            # Sustituir solo el interior evita depender de offsets del tipo de bloque.
            sequence = ['aac_collection_section_right'] + ['aac_collection_move_down'] * 2
            sequence += ['aac_collection_section_right'] + ['aac_collection_move_down'] * 4
            sequence += ['aac_collection_section_right'] + ['aac_collection_move_down'] * 4
            # Volver a escenarios y enviar cuatro Abajo durante la carga. Al
            # conservar el foco en el quinto, U,D,U deben terminar en el cuarto.
            sequence += ['aac_collection_section_left']
            burst_start = len(sequence)
            sequence += ['aac_collection_move_down'] * 4
            sequence += ['aac_collection_move_up', 'aac_collection_move_down', 'aac_collection_move_up']
            sequence += ['aac_collection_section_left', 'aac_collection_section_left']
            sequence += ['aac_bookmarks_down']
            chain = ''
            for i, animation in enumerate(sequence):
                name = 'aac_probe_focus_back' if i == 0 else f'aac_probe_collection_step_{i}'
                following = f'aac_probe_collection_step_{i+1}' if i + 1 < len(sequence) else 'aac_probe_return'
                duration = 0.12 if burst_start <= i < burst_start + 7 else 2
                chain += f'''state = {{ name = {name} duration = {duration} next = {following}
                    on_finish = "[PdxGuiTriggerAllAnimations('{animation}')]"
                }}'''
            edits.append((first.opening, first.closing + 1, chain[chain.index('{'):chain.index('}') + 1]))
            parent = first.parent
            assert parent is not None
            edits.append((parent.closing, parent.closing, chain[chain.index('}') + 1:]))
        path.write_text(apply_edits(source, edits), encoding='utf-8-sig')
    return result


def check(pointer: Path) -> dict[str, object]:
    probe = json.loads(pointer.read_text(encoding='utf-8-sig'))
    payload, profile = Path(probe['payload']), Path(probe['profile'])
    manifest = json.loads((payload / 'aac-manifest.json').read_text(encoding='utf-8-sig'))
    decoder = Decoder(manifest['session'], {c['identity']: (c['logical_id'], c['section']) for c in manifest['controls']},
                      {c['identity']: (c['window'], c['logical_id'], c['section'], c['role']) for c in manifest['reading_controls']})
    model = CollectionStore(manifest['session'], manifest['collections'])
    views = []
    snapshots = []
    messages = []
    with (profile / 'logs/debug.log').open('rb') as stream:
        while chunk := stream.read(65536):
            for m in decoder.feed(chunk):
                if isinstance(m, Item):
                    model.observe(m.session, m.window, m.generation, m.revision)
                    snapshots.append(asdict(m))
                else:
                    messages.append(asdict(m))
                    view = model.accept(m)
                    if view:
                        views.append(asdict(view))
    complete = [v for v in views if v['state'] == 'complete']
    errors = (profile / 'logs/error.log').read_text(encoding='utf-8-sig', errors='replace')
    failures = []
    if decoder.errors or model.errors:
        failures += decoder.errors + model.errors
    if errors.strip():
        failures.append('error.log no está vacío.')
    for section, count in (('groups', 3), ('scenarios', 5), ('characters', 5)):
        seen = {v['identity'] for v in complete if v['message']['collection'] == section}
        if len(seen) != count:
            failures.append(f'{section}: {len(seen)} identidades; esperadas {count}.')
    if not any(i['window'] == 'main' and i['logical_id'] == 'new' for i in snapshots):
        failures.append('No se observó el regreso al menú.')
    selected = {m['row']['identity'] for m in messages if m['row'] and m['collection'] == 'scenarios' and m['row']['selected']}
    if selected != {'bm_1066_rags_to_riches'}:
        failures.append('Selección de escenario inesperada.')
    if any(m['row'] and m['row']['selected'] for m in messages if m['collection'] == 'characters'):
        failures.append('Se seleccionó un personaje.')
    bursts = [v for v in complete if v['message']['kind'] == 'navigate'
              and v['message']['intent'] == 'DDDDUDU']
    if not bursts or bursts[-1]['identity'] != 'bm_1066_laamps':
        failures.append('La ráfaga durante carga no conservó el orden/foco esperado.')
    begins = [m for m in messages if m['kind'] == 'begin']
    if len(begins) != 5:
        failures.append(f'Se esperaban cinco cargas por entrada de sección, recibidas {len(begins)}.')
    report = {**probe, 'passed': not failures, 'failures': failures,
              'scope': 'Comprobación interna AAC3; sin teclas físicas, voz ni campaña.',
              'views': views, 'selected_scenarios': sorted(selected), 'error_log': errors[:8000],
              'message_count': len(messages), 'version': manifest['version'],
              'payload_hashes': {name: hashlib.sha256((payload / 'gui' / name).read_bytes()).hexdigest() for name in ('frontend_main.gui', 'frontend_bookmarks.gui')}}
    evidence = ROOT / 'docs/evidencia' / f'lectura-colecciones-{manifest["session"]}.json'
    evidence.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'passed': report['passed'], 'failures': failures, 'evidence': str(evidence), 'messages': len(messages), 'views': len(views)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', type=Path)
    args = parser.parse_args()
    result = check(args.check) if args.check else prepare()
    print(json.dumps(result, ensure_ascii=False))
    if args.check:
        raise SystemExit(0 if result['passed'] else 1)
