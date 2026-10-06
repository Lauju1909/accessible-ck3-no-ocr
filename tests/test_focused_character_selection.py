"""Reproduce seleccionado A / foco B y ejercita selección y reescaneo reales."""
from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from bookmark_accessibility import CollectionSpec, _native_actions, navigation, scan
from bookmark_inventory import IdentityExpression
from bookmark_tooltip import build
from build_mod import GAME
from control_model import parse_control
from gui_source import parse
from shortcut_diagnostics import transport
from test_gui_diagnostics import GuiEvaluator


class FocusedSelectionTests(unittest.TestCase):
    def setUp(self):
        self.spec = CollectionSpec('characters', 'Rows', "'bm_test'",
            IdentityExpression('BookmarkCharacter.identity', "'known'", 'BookmarkCharacter.ShouldDisplay'),
            'BookmarkCharacter.GetName', 'BookmarkCharacter.ShouldDisplay',
            'GameSetup.IsCharacterSelected(BookmarkCharacter.Self)', 'observed', 2, authoritative_focus=True)
        self.native = _native_actions(parse((GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')))['characters']
        content, control = build('s', self.spec, self.native)
        self.tree = parse(content + scan('s', self.spec, self.native, ()) + navigation((self.spec,)))
        self.blocks = {b.get('name'): b for b in self.tree.descendants() if b.get('name')}
        self.contracts = {'aac_character_tooltip/bm_test:b': control.contract()}
        self.rows = [SimpleNamespace(identity='bm_test:' + key, ShouldDisplay=True, Self=key, GetName=name, GetTooltip='Ficha de ' + name)
                     for key, name in (('a', 'Harald'), ('b', 'Svend'))]
        self.e = GuiEvaluator()
        self.selected = 'a'
        self.calls = []
        self.e.environment.update(Rows=self.rows, GetDataModelSize=len, IntToString=str,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            Add_int32=lambda a, b: a + int(b.removeprefix('(int32)')),
            PdxGuiTriggerAllAnimations=lambda name: self.calls.append(name),
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0, AccessParent=SimpleNamespace(TriggerAnimation=self.trigger)),
            GameSetup=SimpleNamespace(ShouldShowTutorialPrompt=False,
                IsCharacterSelected=lambda character: character == self.selected,
                SetSelectedCharacter=self.select))
        self.e.values.update(aac_bookmarks_active='yes', aac_window='bookmarks', aac_bookmarks_focus='characters',
            aac_character_session='s', aac_generation='gg', aac_revision='r', aac_saved_focus_characters='bm_test:b')
        wire = transport(collections=True, windows=True)
        for original, replacement in (('aac_pending', 'aac_bm_pending'), ('aac_dispatch', 'aac_bm_dispatch')):
            wire = wire.replace(original, replacement)
        emitter = next(b for b in parse(wire).descendants() if b.get('name') == 'aac_single_emitter')
        self.emitter = next(b for b in emitter.children if b.get('name') == '_show')
        # El emisor real conserva el último anuncio en dispatch; no es un buzón.
        self.e.values['aac_bm_pending'] = 'Resumen de Nueva partida ya anunciado'
        self.e.run(self.emitter)
        self.assertEqual(self.e.values['aac_bm_dispatch'], 'Resumen de Nueva partida ya anunciado')
        self.scan()
        self.e.environment['BookmarkCharacter'] = self.rows[1]

    def trigger(self, name):
        self.e.run(self.blocks[name], 'on_start')

    def select(self, character):
        self.calls.append(character)
        self.selected = character

    def scan(self):
        self.e.run(self.blocks['aac_collection_request_characters'])
        self.e.values['aac_collection_pending'] = ''
        for index, row in enumerate(self.rows):
            self.e.environment['PdxGuiWidget'].GetIndexInDataModel = index
            self.e.environment['BookmarkCharacter'] = row
            self.e.run(self.blocks['aac_collection_row_characters'])
            self.e.values['aac_collection_pending'] = ''
        self.e.run(self.blocks['aac_collection_complete_characters'])
        self.e.values['aac_collection_pending'] = ''

    def test_both_shortcuts_select_focused_before_reading_and_keep_native_actions(self):
        for mode, button, modifier in (('open', 'aac_character_open_key', 'IsAltDown'), ('tooltip', 'aac_bookmark_tooltip_key', 'IsShiftDown')):
            with self.subTest(mode=mode):
                self.setUp()
                self.e.environment[modifier] = True
                self.e.run(self.blocks[button], 'onclick')
                self.assertEqual(self.selected, 'b')
                self.assertEqual(self.calls, ['bookmark_character_change', 'b'])
                self.assertEqual(self.e.values['show_character_info'], 'true')
                self.assertNotEqual(self.e.values.get('aac_character_open'), 'yes')
                self.e.run(self.blocks['aac_inspect_complete'])
                self.assertEqual(self.e.values['aac_inspect_mode'], mode)
                self.scan()
                self.e.environment[modifier] = False  # Soltar la tecla no cancela la consulta.
                self.e.run(self.blocks['aac_inspect_complete'])
                self.assertEqual(self.e.values['aac_inspect_mode'], '')
                if mode == 'open':
                    self.assertEqual(self.e.values['aac_character_open'], 'yes')
                else:
                    payload = self.e.values['aac_bm_pending'].split('AAC5|')[1].split('|AAC_END|')[0]
                    item = parse_control(payload.encode(), 's', self.contracts)
                    self.assertEqual(item.value, 'Ficha de Svend')

    def test_stale_callback_does_not_select_or_publish_and_movement_cancels(self):
        self.e.environment['IsAltDown'] = True
        for key, value in (('aac_visible_rules', 'yes'), ('aac_character_session', 'old'), ('aac_col_generation', 'old')):
            saved = self.e.values.get(key, '')
            self.e.values[key] = value
            self.e.run(self.blocks['aac_character_open_key'], 'onclick')
            self.assertEqual(self.selected, 'a')
            self.assertEqual(self.calls, [])
            self.e.values[key] = saved
        self.e.run(self.blocks['aac_character_open_key'], 'onclick')
        self.e.environment['IsAltDown'] = False
        self.e.run(self.blocks['aac_collection_move_up'])
        self.scan()
        self.e.run(self.blocks['aac_inspect_complete'])
        self.assertNotEqual(self.e.values.get('aac_character_open'), 'yes')
        self.assertEqual(self.e.values['aac_inspect_mode'], '')

    def test_failed_selection_never_opens_previous_person(self):
        self.e.environment['NOP'] = None
        self.e.environment['GameSetup'].SetSelectedCharacter = lambda character: None
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_character_open_key'], 'onclick')
        self.scan()
        self.e.run(self.blocks['aac_inspect_complete'])
        self.assertEqual(self.selected, 'a')
        self.assertNotEqual(self.e.values.get('aac_character_open'), 'yes')
        current = 'aac_inspect_clock'
        for _ in range(40):
            state = self.blocks[current]
            self.assertTrue(any(p.key in ('on_start', 'on_finish') for p in state.properties))
            self.e.run(state)
            current = state.get('next')
        self.assertEqual(self.e.values['aac_inspect_status'], 'failed')

    def test_cancelled_request_cannot_expire_a_later_one(self):
        self.e.environment['GameSetup'].SetSelectedCharacter = lambda character: None
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_character_open_key'], 'onclick')
        for _ in range(19):
            self.e.run(self.blocks['aac_inspect_timeout'])
        self.e.environment['IsAltDown'] = False
        self.e.run(self.blocks['aac_collection_move_up'])
        self.e.values['aac_saved_focus_characters'] = 'bm_test:b'
        self.scan()
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_character_open_key'], 'onclick')
        self.e.run(self.blocks['aac_inspect_timeout'])
        self.assertEqual(self.e.values['aac_inspect_mode'], 'open')
        self.assertNotEqual(self.e.values['aac_inspect_status'], 'failed')
        for _ in range(19):
            self.e.run(self.blocks['aac_inspect_timeout'])
        self.assertEqual(self.e.values['aac_inspect_status'], 'failed')

    def test_lobby_disables_featured_receivers_even_with_stale_bookmarks_window(self):
        self.e.values['aac_lobby_active'] = 'yes'
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_character_open_key'], 'onclick')
        self.e.environment['IsAltDown'] = False
        self.e.environment['IsShiftDown'] = True
        self.e.run(self.blocks['aac_bookmark_tooltip_key'], 'onclick')
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
