"""Comprueba el recorrido interno contra instantáneas recibidas de CK3 real."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from build_mod import ORDER


def check(path: Path, error_log: Path | None = None) -> dict[str, object]:
    records = [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    items = [record['item'] for record in records if record.get('event') == 'snapshot']
    observed: list[str] = []
    for item in items:
        if not observed or observed[-1] != item['logical_id']:
            observed.append(item['logical_id'])
    expected = list(ORDER) + list(reversed(ORDER[:-1]))
    errors = [record for record in records if record.get('event') == 'protocol_error']
    console_errors = [line for line in error_log.read_text(encoding='utf-8-sig').splitlines() if 'console.cpp:1245' in line] if error_log else []
    return {
        'passed': observed == expected and not errors and not console_errors,
        'scope': 'Solo recorrido automático interno; no acredita teclas, activación ni audición.',
        'source': str(path),
        'expected': expected,
        'observed': observed,
        'snapshots': len(items),
        'protocol_errors': errors,
        'console_errors': console_errors,
        'console_checked': error_log is not None,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--error-log', type=Path)
    args = parser.parse_args()
    result = check(args.audit, args.error_log)
    serialized = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(serialized + '\n', encoding='utf-8')
    print(serialized)
    raise SystemExit(0 if result['passed'] else 1)
