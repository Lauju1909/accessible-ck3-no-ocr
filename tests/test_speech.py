from __future__ import annotations
from contextlib import nullcontext
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'companion'))
from speech import Speech


class SpeechTests(unittest.TestCase):
    def test_controller_loaded_before_tolk_on_single_worker(self) -> None:
        directory = Path('C:/fake/lector').resolve()
        calls: list[tuple[str, int]] = []
        ready = threading.Event()
        spoken = threading.Event()
        records: list[dict[str, object]] = []
        dll = Mock()

        def remember(name: str) -> None:
            calls.append((name, threading.get_ident()))

        def preload(path: str) -> Mock:
            self.assertEqual(path, str(directory/'nvdaControllerClient64.dll'))
            remember('controller')
            return Mock()

        def load() -> None:
            self.assertEqual(calls[0][0], 'controller')
            remember('load')

        def report(record: dict[str, object]) -> None:
            records.append(record)
            if record['event'] == 'reader':
                ready.set()
            if record['event'] == 'tolk_output':
                spoken.set()

        dll.Tolk_Load.side_effect = load
        dll.Tolk_DetectScreenReader.return_value = 'NVDA'
        dll.Tolk_Output.side_effect = lambda *_: (remember('output') or True)
        dll.Tolk_Unload.side_effect = lambda: remember('unload')
        with patch('speech.os.add_dll_directory', return_value=nullcontext()), patch('speech.ctypes.WinDLL', side_effect=preload), patch('speech.ctypes.CDLL', return_value=dll):
            speech = Speech(directory, report)
            try:
                self.assertTrue(ready.wait(2), records)
                speech.say('Cargar')
                self.assertTrue(spoken.wait(2), records)
            finally:
                speech.close()
        self.assertEqual([name for name, _ in calls], ['controller', 'load', 'output', 'unload'])
        self.assertEqual(len({thread for _, thread in calls}), 1)
        self.assertNotEqual(calls[0][1], threading.get_ident())
        self.assertTrue(next(r for r in records if r['event'] == 'tolk_output')['accepted'])
        dll.Tolk_TrySAPI.assert_called_once_with(False)

    def test_missing_controller_is_explicit_error(self) -> None:
        records: list[dict[str, object]] = []
        with patch('speech.os.add_dll_directory', return_value=nullcontext()), patch('speech.ctypes.WinDLL', side_effect=OSError('controller missing')), patch('speech.ctypes.CDLL') as tolk:
            speech = Speech(Path('C:/fake'), records.append)
            speech.worker.join(timeout=2)
            self.assertFalse(speech.worker.is_alive())
            tolk.assert_not_called()
        self.assertEqual(records[-1]['event'], 'speech_error')
        self.assertIn('controller missing', str(records[-1]['error']))


if __name__ == '__main__':
    unittest.main()
