"""0.6.2: eco de lo que se escribe en el nombre de la partida."""
from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'companion')]
from keyboard_trace import key_text  # noqa: E402


class TypingEchoTests(unittest.TestCase):
    def test_letters_signs_and_editing_keys(self):
        self.assertEqual(key_text(0x41, 'a'), 'a')
        self.assertEqual(key_text(0x41, 'A'), 'mayúscula A')
        self.assertEqual(key_text(0x20, ' '), 'espacio')
        self.assertEqual(key_text(0xBD, '_'), 'guion bajo')
        self.assertEqual(key_text(0xDC, chr(92)), 'barra invertida')
        self.assertEqual(key_text(0x31, '1'), '1')
        self.assertEqual(key_text(0x08, '\b'), 'borrar')
        self.assertEqual(key_text(0x25, ''), 'izquierda')

    def test_keys_that_write_nothing_are_silent(self):
        self.assertEqual(key_text(0x0D, '\r'), '')
        self.assertEqual(key_text(0x10, ''), '')


if __name__ == '__main__':
    unittest.main()
