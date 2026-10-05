"""Regresión de mensajes reales con enlaces de apodos en los titulares."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'companion'))
from collection_model import _clean_description
from control_model import ControlSnapshot
from protocol import Decoder, Item


class GeographyNicknameTests(unittest.TestCase):
    def test_actual_rejected_messages_reach_speech_with_complete_nickname(self) -> None:
        fixture = json.loads((ROOT / 'tests/fixtures/geography-nicknames-fe7f3814.json').read_text(encoding='utf-8'))
        for case in fixture['cases']:
            with self.subTest(expected=case['expected_value']):
                identity = case['raw'].split('|')[4]
                decoder = Decoder(fixture['session'], {}, controls={identity: case['contract']})
                wire = ('Running console command: help help AAC5|' + case['raw'] + '|AAC_END|').encode()
                messages = []
                for offset in range(0, len(wire), 17):
                    messages.extend(decoder.feed(wire[offset:offset + 17]))
                self.assertEqual(decoder.errors, [])
                self.assertEqual(len(messages), 1)
                control = messages[0]
                self.assertIsInstance(control, ControlSnapshot)
                self.assertEqual(control.value, case['expected_value'])
                item = Item(control.session, control.window, control.generation, control.revision,
                            identity, identity, control.section, True, control.name, control.description,
                            role=control.role, value=control.value)
                self.assertIn(case['expected_value'], item.speech)

    def test_unknown_or_malformed_metadata_remains_an_error(self) -> None:
        for token in ('NICKNAME,nick_young', 'NICKNAME,nick_young,bad',
                      'NICKNAME,nick_young,12extra', 'UNKNOWN,nick_young,12'):
            with self.subTest(token=token), self.assertRaises(ValueError):
                _clean_description('\x15TOOLTIP:' + token + ' Apodo\x15!')


if __name__ == '__main__':
    unittest.main()
