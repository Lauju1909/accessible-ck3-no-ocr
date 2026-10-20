"""Latencias de una sesión: pulsación → llegada del mensaje → voz (0.5.15).

Lee reader.jsonl de la compañera. Cada pulsación (key_input, bajada sin repetición)
se cruza con el primer bloque de mensajes leído después (log_chunk) y con la
primera salida de voz (tolk_output), siempre antes de la pulsación siguiente:

- juego: de la pulsación a la llegada del mensaje a debug.log (GUI, emisor y volcado);
- compañera: de la llegada a la voz (sondeo, decodificación y Tolk).

Con --debug-log cuenta además los mensajes AAC, sus bytes y los rechazos de consola
(console.cpp:1245). Uso:

    python tools/latency_report.py <reader.jsonl> [--debug-log <debug.log>]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from statistics import median

WINDOW = 3.0


def records(path: Path) -> list[dict]:
    result = []
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            result.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return result


def pairs(entries: list[dict]) -> list[dict]:
    """Una fila por pulsación con sus latencias en milisegundos (None si no hubo respuesta)."""
    keys = [r for r in entries if r.get('event') == 'key_input' and r.get('phase') == 'down'
            and not r.get('repeat') and 'input_perf' in r]
    chunks = [r for r in entries if r.get('event') == 'log_chunk' and 'read_perf' in r]
    speech = [r for r in entries if r.get('event') == 'tolk_output' and 'perf' in r]
    rows = []
    for index, key in enumerate(keys):
        start = key['input_perf']
        end = min(start + WINDOW, keys[index + 1]['input_perf'] if index + 1 < len(keys) else start + WINDOW)
        chunk = next((c for c in chunks if start <= c['read_perf'] < end), None)
        said = next((s for s in speech if start <= s['perf'] < end), None)
        modifiers = '+'.join(name for name, down in (key.get('modifiers') or {}).items() if down)
        rows.append({'key': f"{modifiers}+{key['key']}" if modifiers else key['key'],
                     'game_ms': (chunk['read_perf'] - start) * 1000 if chunk else None,
                     'companion_ms': (said['perf'] - chunk['read_perf']) * 1000 if chunk and said and said['perf'] >= chunk['read_perf'] else None,
                     'total_ms': (said['perf'] - start) * 1000 if said else None,
                     'text': (said or {}).get('text', '')})
    return rows


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))]


def summary(rows: list[dict]) -> list[str]:
    lines = []
    for field, label in (('game_ms', 'Juego (pulsación → debug.log)'), ('companion_ms', 'Compañera (debug.log → voz)'),
                         ('total_ms', 'Total (pulsación → voz)')):
        values = [r[field] for r in rows if r[field] is not None]
        if values:
            lines.append(f'{label}: {len(values)} medidas, mediana {median(values):.0f} ms, '
                         f'p90 {percentile(values, 0.9):.0f} ms, máximo {max(values):.0f} ms')
        else:
            lines.append(f'{label}: sin medidas')
    return lines


def debug_stats(path: Path) -> list[str]:
    data = path.read_bytes()
    lines = [line for line in data.split(b'\n') if b'Running console command: help help AAC' in line]
    rejected = data.count(b'console.cpp:1245')
    total = sum(len(line) for line in lines)
    average = total / len(lines) if lines else 0
    protocols: dict[str, int] = {}
    for line in lines:
        match = re.search(rb'help help (AAC[A-Z0-9]+)\|', line)
        if match:
            name = match.group(1).decode()
            protocols[name] = protocols.get(name, 0) + 1
    detail = ', '.join(f'{name} {count}' for name, count in sorted(protocols.items(), key=lambda p: -p[1]))
    return [f'debug.log: {len(data)} bytes, {len(lines)} mensajes AAC ({total} bytes, media {average:.0f} por línea)',
            f'Rechazos de consola (console.cpp:1245): {rejected}', f'Por protocolo: {detail or "ninguno"}']


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reader', type=Path)
    parser.add_argument('--debug-log', type=Path)
    parser.add_argument('--rows', action='store_true', help='Muestra cada pulsación.')
    args = parser.parse_args()
    # La consola de Windows usa cp1252 y no tiene «→».
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    rows = pairs(records(args.reader))
    print(f'{len(rows)} pulsaciones con sello preciso')
    for line in summary(rows):
        print(line)
    if args.rows:
        for row in rows:
            cells = [f"{row[f]:6.0f}" if row[f] is not None else '     -' for f in ('game_ms', 'companion_ms', 'total_ms')]
            print(f"{row['key']:>16} {' '.join(cells)}  {row['text'][:60]!r}")
    if args.debug_log:
        for line in debug_stats(args.debug_log):
            print(line)


if __name__ == '__main__':
    main()
