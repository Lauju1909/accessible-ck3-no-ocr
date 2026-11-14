from __future__ import annotations
import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
import uuid
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from gui_source import parse, apply_edits
from protocol import Decoder, Focus, PREFIX, END
from build_mod import GAME, controls, ORDER
from generation_cache import generate

SESSION = 'test-session'
IDENTITIES = {'load_game_button_disabled': ('load', 'single')}
PAYLOAD = 'test-session|main|g|rr|load|load_game_button_disabled|single|disabled|Cargar|No hay partidas'
WIRE = PREFIX + PAYLOAD.encode('utf-8') + END

class ProtocolTests(unittest.TestCase):
    def test_every_byte_split_including_utf8(self) -> None:
        wire = WIRE.replace(b'Cargar', 'Configuración'.encode('utf-8'))
        for split in range(len(wire)+1):
            decoder = Decoder(SESSION, IDENTITIES)
            items = decoder.feed(wire[:split]) + decoder.feed(wire[split:])
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0].name, 'Configuración')
            self.assertFalse(items[0].enabled)
            self.assertEqual(decoder.errors, [])

    def test_padding_partial_line_and_multiple_frames(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        self.assertEqual(len(decoder.feed(WIRE+b' x'*10000+WIRE)), 2)
        self.assertLessEqual(len(decoder.pending), len(PREFIX))

    def test_sessions_and_invalid_identity(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        self.assertEqual(decoder.feed(WIRE.replace(b'test-session', b'old-session')), [])
        self.assertEqual(decoder.feed(WIRE.replace(b'load_game_button_disabled', b'unknown')), [])
        self.assertEqual(len(decoder.errors), 1)

    def test_unresolved_label_is_an_error(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        self.assertEqual(decoder.feed(WIRE.replace(b'Cargar', b'[Unknown.GetText]')), [])
        self.assertEqual(len(decoder.errors), 1)

    def test_unresolved_description_is_an_error(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        self.assertEqual(decoder.feed(WIRE.replace(b'No hay partidas', b'[Unknown.GetReason]')), [])
        self.assertEqual(len(decoder.errors), 1)

    def test_stale_and_duplicate(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        item = decoder.feed(WIRE)[0]
        focus = Focus()
        self.assertTrue(focus.accept(item))
        self.assertFalse(focus.accept(item))
        old = decoder.feed(WIRE.replace(b'|rr|', b'|r|'))[0]
        self.assertFalse(focus.accept(old))

    def test_incomplete_record_resynchronizes(self) -> None:
        decoder = Decoder(SESSION, IDENTITIES)
        self.assertEqual(len(decoder.feed(PREFIX+b'incomplete'+WIRE)), 1)
        self.assertEqual(len(decoder.errors), 1)

class GuiTests(unittest.TestCase):
    def test_braces_comments_and_strings(self) -> None:
        tree = parse('widget = { name = "a}#b" # }\n button = { onclick = "[Do()]" } }')
        self.assertEqual(tree.children[0].get('name'), 'a}#b')
        self.assertEqual(tree.children[0].children[0].get('onclick'), '[Do()]')
        with self.assertRaises(ValueError):
            parse('widget = {')

    def test_overlapping_edits_rejected(self) -> None:
        with self.assertRaises(ValueError):
            apply_edits('widget = {}', [(0, 8, ''), (2, 10, '')])

    def test_generated_payload_preserves_actions_and_blocks_continue_shortcut(self) -> None:
        original = parse((GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
        original_actions = [p.value for b in original.descendants() for p in b.properties if p.key == 'onclick']
        with TemporaryDirectory() as directory:
            output = Path(directory)
            manifest = generate(GAME, output, str(uuid.uuid4()), False)
            result = parse((output/'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
            actions = [p.value for b in result.descendants() for p in b.properties if p.key == 'onclick']
            for action in original_actions:
                self.assertIn(action, actions)
            bound = [b for b in result.descendants() if any(p.key == 'shortcut' and p.value in ('confirm', 'confirm_2') for p in b.properties)]
            # Intro solo lo reciben los receptores fijos (Continuar, Nueva partida y, desde 0.8.1, Cargar y Configuración),
            # cada uno por foco.
            self.assertEqual([b.get('name') for b in bound],
                             ['aac_confirm_continue', 'aac_confirm_new', 'aac_block_load', 'aac_confirm_load',
                              'aac_confirm_settings', 'aac_block_confirm', 'aac_block_alt_confirm'])
            bound = bound[5:]
            self.assertEqual(bound[0].get('name'), 'aac_block_confirm')
            actions = [p.value for p in bound[0].properties if p.key == 'onclick']
            self.assertEqual(actions[-1], '[NOP]')
            self.assertTrue(all("GetVariableSystem.Set('aac_diag_" in a for a in actions[:-1]))
            self.assertFalse(manifest['test_navigation'])
            self.assertFalse(manifest['collection_probe']['enabled'])
            self.assertFalse(any((b.get('name') or '').startswith('aac_test_') for b in result.descendants()))

    def test_inventory_against_actual_game(self) -> None:
        source = (GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig')
        found = controls(source, parse(source))
        self.assertEqual(len(found), 15)
        self.assertEqual({c.logical_id for c in found}, set(ORDER))
        disabled = next(c for c in found if c.identity == 'load_game_button_disabled')
        self.assertIn('(bool)no', disabled.enabled)
        self.assertEqual(disabled.label, "Localize('LOAD')")
        self.assertIn('FRONTEND_NO_CONTINUE_TT', disabled.description)
        self.assertEqual(len([c for c in found if c.logical_id == 'settings']), 1)

if __name__ == '__main__':
    unittest.main()
