"""0.5.15: medición por etapas (pulsación → llegada a debug.log → voz)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'companion'))

from latency_report import debug_stats, pairs, summary  # noqa: E402


def key(perf: float, name: str = 'down', repeat: bool = False) -> dict:
    return {'event': 'key_input', 'phase': 'down', 'key': name, 'repeat': repeat, 'input_perf': perf,
            'modifiers': {'shift': False, 'ctrl': False, 'alt': False}}


class LatencyReportTests(unittest.TestCase):
    def test_each_key_is_paired_with_the_next_chunk_and_speech_before_the_next_key(self) -> None:
        entries = [
            key(10.0),
            {'event': 'log_chunk', 'read_perf': 10.120, 'messages': 1},
            {'event': 'tolk_output', 'perf': 10.125, 'text': 'Salud'},
            key(10.5, repeat=True),
            key(11.0, 'escape'),
            # Sin respuesta antes de la pulsación siguiente: no se atribuye la voz posterior.
            key(11.2, 'up'),
            {'event': 'log_chunk', 'read_perf': 11.25, 'messages': 2},
            {'event': 'tolk_output', 'perf': 11.26, 'text': 'Edad'},
        ]
        rows = pairs(entries)
        self.assertEqual([r['key'] for r in rows], ['down', 'escape', 'up'])
        self.assertAlmostEqual(rows[0]['game_ms'], 120, places=3)
        self.assertAlmostEqual(rows[0]['companion_ms'], 5, places=3)
        self.assertAlmostEqual(rows[0]['total_ms'], 125, places=3)
        self.assertEqual((rows[1]['game_ms'], rows[1]['total_ms']), (None, None))
        self.assertAlmostEqual(rows[2]['total_ms'], 60, places=3)
        self.assertIn('Juego (pulsación → debug.log): 2 medidas', summary(rows)[0])

    def test_debug_log_counts_messages_bytes_and_console_rejections(self) -> None:
        log = (b'[10:00:00][D][console.cpp:1164]: Running console command: help help AACF1|s|g|r|AAC_END| xxxx\n'
               b'[10:00:00][D][console.cpp:1245]: You can\'t add new commands while the console is still running commands\n'
               b'[10:00:01][D][console.cpp:1164]: Running console command: help help AACW1|s|g|r|AAC_END| xxxx\n')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'debug.log'
            path.write_bytes(log)
            stats = debug_stats(path)
        self.assertIn('2 mensajes AAC', stats[0])
        self.assertEqual(stats[1], 'Rechazos de consola (console.cpp:1245): 1')
        self.assertIn('AACF1 1', stats[2])

    def test_recorder_stamps_every_record_with_perf_counter(self) -> None:
        from main import Recorder
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'reader.jsonl'
            recorder = Recorder(path)
            recorder.write({'event': 'x'})
            recorder.close()
            record = json.loads(path.read_text(encoding='utf-8'))
        self.assertIsInstance(record['perf'], float)
        self.assertEqual(record['event'], 'x')


if __name__ == '__main__':
    unittest.main()
