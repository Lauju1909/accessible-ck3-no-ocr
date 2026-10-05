"""Comprueba la sonda Alt+D sin confundir copia, callback, teclado y audición."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Iterable
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'companion'))
from gui_diagnostics import CharacterProbeFeedback
from character_callback_probe import contract


@dataclass(frozen=True)
class ProbeResult:
    session: str
    load_verified: bool
    callback_verified: bool
    keyboard_sequence_verified: bool
    speech_outputs_accepted: bool
    player_heard: None
    counts: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return (self.load_verified and self.callback_verified and self.keyboard_sequence_verified
                and self.speech_outputs_accepted and not self.issues)


def analyze(records: Iterable[dict[str, object]], session: str) -> ProbeResult:
    feedback = CharacterProbeFeedback(session, contract(session))
    notices: list[str] = []
    counts: list[int] = []
    callbacks: list[dict[str, object]] = []
    keys: list[dict[str, object]] = []
    outputs: set[str] = set()
    starts: list[dict[str, object]] = []
    closed = False
    issues: list[str] = []
    for record in records:
        event = record.get('event')
        if event == 'start':
            starts.append(record)
        elif event == 'game_disconnected':
            closed = True
        elif event == 'gui_diagnostic':
            notice = feedback.accept(record)
            if notice is not None:
                notices.append(notice)
                counts.append(int(record['callback_count']))
                if record['callback_count']:
                    callbacks.append(record)
        elif event == 'key_input' and record.get('key') == 'alt_d':
            keys.append(record)
        elif event == 'tolk_output' and record.get('accepted') is True:
            outputs.add(str(record.get('text', '')))
        elif isinstance(event, str) and (event.endswith('_error') or event in (
                'keyboard_trace_overflow', 'log_restarted', 'keyboard_trace_shutdown_timeout')):
            issues.append(f'{event}: {record.get("error", "diagnóstico incompleto")}')
    valid_start = len(starts) == 1 and starts[0].get('session') == session
    if not valid_start:
        issues.append('El registro no corresponde a una única ejecución de esta sonda.')
    if not closed:
        issues.append('Falta el cierre registrado del juego; cierra CK3 y vuelve a comprobar.')
    load = valid_start and bool(counts)
    callback_ok = valid_start and bool(callbacks) and all(
        isinstance(r.get('last_callback'), dict)
        and r['last_callback'].get('window') == 'bookmarks'
        and r['last_callback'].get('bookmarks_active') is True
        and r['last_callback'].get('tutorial_prompt') is False
        for r in callbacks)
    phases = [key.get('phase') for key in keys]
    clean_keys = phases == ['down', 'up', 'down', 'up'] and all(
        key.get('injected') is False and key.get('repeat') is False
        and isinstance(key.get('modifiers'), dict)
        and key['modifiers'].get('ctrl') is False and key['modifiers'].get('shift') is False
        and (key.get('phase') == 'up' or key['modifiers'].get('alt') is True)
        for key in keys)
    # La recepción puede retrasarse: exigir orden causal, no atribuir el foco de
    # last_snapshot a la pulsación. El contexto decisivo viene del callback CK3.
    causal = False
    if clean_keys and len(callbacks) == 2:
        try:
            times = [float(key['input_monotonic']) for key in keys]
            arrivals = [float(record['monotonic']) for record in callbacks]
            causal = (times == sorted(times) and times[0] <= arrivals[0] < times[2]
                      and times[2] <= arrivals[1])
        except (KeyError, TypeError, ValueError):
            causal = False
    keyboard_ok = callback_ok and counts == [0, 1, 2] and clean_keys and causal
    accepted = bool(notices) and all(notice in outputs for notice in notices)
    if not load:
        issues.append('No se recibió una marca de carga válida desde CK3; la causa sigue sin aislar.')
    if not callback_ok:
        issues.append('No se acreditó el callback de Alt+D en Nueva partida.')
    if not keyboard_ok:
        issues.append('No se acreditó la secuencia física de dos pulsaciones y contadores 0, 1 y 2.')
    if not accepted:
        issues.append('Falta aceptación de Tolk para uno o más avisos recibidos del motor.')
    return ProbeResult(session, load, callback_ok, keyboard_ok, accepted, None,
                       tuple(counts), tuple(dict.fromkeys(issues)))


def check(user_dir: Path, *, report_root: Path = ROOT / 'runtime/character-callback-probe') -> tuple[ProbeResult, Path]:
    audit = user_dir / 'aac-dev-logs/current'
    launch = json.loads((audit / 'session.json').read_text(encoding='utf-8-sig'))
    manifest_path = audit / 'character-probe-manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8-sig'))
    session = str(manifest['session'])
    uuid.UUID(session)
    if (launch.get('character_probe') is not True or launch.get('session') != session
            or Path(launch['user_dir']).resolve() != user_dir.resolve()
            or manifest.get('character_probe') != contract(session)):
        raise ValueError('Los registros no pertenecen a la sonda Alt+D de este arranque y perfil.')
    receipt_path = audit / 'character-probe-install.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8-sig'))
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest().upper()
    if receipt['files']['aac-manifest.json'] != digest:
        raise ValueError('La copia del manifiesto no coincide con el recibo verificado al arrancar.')
    records: list[dict[str, object]] = []
    reader_path = audit / 'reader.jsonl'
    reader_hash = hashlib.sha256()
    with reader_path.open('rb') as stream:
        for line in stream:
            reader_hash.update(line)
            if not line.strip():
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError('Registro del lector sin objeto JSON.')
            event = record.get('event', '')
            relevant = (event in ('start', 'game_disconnected', 'foreground_lost', 'foreground_gained')
                or record.get('target') == 'character_probe_key'
                or record.get('key') == 'alt_d'
                or str(event).startswith('character_probe_')
                or str(event).endswith('_error')
                or event in ('keyboard_trace_overflow', 'log_restarted', 'keyboard_trace_shutdown_timeout')
                or (event == 'tolk_output' and ('Contador de Alt D:' in str(record.get('text'))
                                               or 'Sonda Alt D:' in str(record.get('text')))))
            if relevant:
                records.append(record)
    result = analyze(records, session)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination = report_root / session / stamp
    destination.mkdir(parents=True, exist_ok=False)
    for source in (manifest_path, receipt_path, audit / 'session.json'):
        (destination / source.name).write_bytes(source.read_bytes())
    (destination / 'events.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n'
                                                   for row in records), encoding='utf-8')
    engine_errors = user_dir / 'logs/error.log'
    error_bytes = engine_errors.stat().st_size if engine_errors.exists() else None
    report = {**asdict(result), 'passed': result.passed, 'reader_sha256': reader_hash.hexdigest(),
              'user_dir': str(user_dir), 'engine_error_log_bytes': error_bytes,
              'scope': 'Carga y callback diagnóstico; no ficha ni selección, campaña o audición humana.'}
    if error_bytes:
        with engine_errors.open('rb') as stream:
            stream.seek(max(0, error_bytes - 8192))
            (destination / 'error-tail.log').write_bytes(stream.read(8192))
        report['engine_errors_review_pending'] = True
    report_path = destination / 'result.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result, report_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--user-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        result, path = check(args.user_dir)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'Comprobación incompleta: {error}')
        return 2
    for label, value in (('Carga desde CK3', result.load_verified),
                         ('Callback Alt+D', result.callback_verified),
                         ('Teclado y contadores 0, 1, 2', result.keyboard_sequence_verified),
                         ('Avisos aceptados por Tolk', result.speech_outputs_accepted)):
        print(f'{label}: {"comprobado" if value else "no acreditado"}.')
    print('La audición requiere tu confirmación; el comprobador no la da por hecha.')
    for issue in result.issues:
        print(issue)
    if path.with_name('error-tail.log').exists():
        print('El motor dejó mensajes en error.log; se conserva su cola para revisión separada.')
    print(f'Evidencia conservada: {path}')
    return 0 if result.passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
