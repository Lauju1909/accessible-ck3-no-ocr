"""Diagnóstico acotado: no registra escritura ni teclas de otras aplicaciones."""
from pathlib import Path
import os
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'companion'))
from keyboard_trace import KeyEdges, KeyboardTrace

class KeyboardTraceTests(unittest.TestCase):
    def test_directions_enter_escape_repeat_and_release(self) -> None:
        edges = KeyEdges()
        for code, key in ((0x25,'left'),(0x26,'up'),(0x27,'right'),(0x28,'down'),(0x0D,'enter'),(0x1B,'escape')):
            first = edges.observe(code, 0x100, True)
            repeat = edges.observe(code, 0x100, True)
            released = edges.observe(code, 0x101, True)
            self.assertEqual(first['key'],key)
            self.assertFalse(first['repeat'])
            self.assertTrue(repeat['repeat'])
            self.assertEqual(released['phase'],'up')
            self.assertFalse(edges.observe(code,0x100,True)['repeat'])
            edges.observe(code,0x101,True)

    def test_never_records_text_other_apps_or_unknown_messages(self) -> None:
        edges = KeyEdges()
        for code in range(256):
            self.assertIsNone(edges.observe(code,0x100,False))
            if code not in (0x25,0x26,0x27,0x28,0x0D,0x1B):
                self.assertIsNone(edges.observe(code,0x100,True))
        self.assertEqual(edges.held,set())
        self.assertIsNone(edges.observe(0x26,0x999,True))

    def test_losing_foreground_clears_held_keys(self) -> None:
        edges = KeyEdges()
        edges.observe(0x26,0x100,True)
        self.assertIsNone(edges.observe(0x41,0x100,False))
        self.assertFalse(edges.observe(0x26,0x100,True)['repeat'])

    @unittest.skipUnless(sys.platform == 'win32', 'API de Windows')
    def test_native_hook_installs_and_unhooks_without_sending_input(self) -> None:
        trace = KeyboardTrace(os.getpid(),lambda: None)
        try:
            self.assertTrue(trace.ready.wait(timeout=3))
        finally:
            trace.close()
        events = trace.drain()
        self.assertIn('keyboard_trace_started',[e['event'] for e in events])
        self.assertIn('keyboard_trace_stopped',[e['event'] for e in events])
        self.assertFalse(any('error' in e['event'] or 'timeout' in e['event'] for e in events),events)
        self.assertFalse(trace.worker.is_alive())

if __name__ == '__main__': unittest.main()
