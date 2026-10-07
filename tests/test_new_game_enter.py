"""Contratos de Intro contra las GUI y atajos reales de la versión local."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_mod import GAME
from generation_cache import generate
from gui_source import parse
from new_game import BOOKMARKS, NEW_GAME_SHORTCUT, protect_bookmarks


class NewGameEnterTests(unittest.TestCase):
    def test_enter_is_bound_to_original_new_game_and_not_continue(self) -> None:
        with TemporaryDirectory() as folder:
            generate(GAME, Path(folder), str(uuid.uuid4()), False)
            tree = parse((Path(folder)/'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
            button = next(b for b in tree.descendants() if b.get('name') == 'new_game_button')
            self.assertEqual([p.value for p in button.properties if p.key == 'onclick' and "GetVariableSystem.Set('aac_diag_" not in p.value], [
                "[GetVariableSystem.Clear('aac_active')]", '[FrontEndMainView.OnNewGame]'])
            self.assertEqual([p.value for p in button.properties if p.key == 'shortcut'], ['menu_1', NEW_GAME_SHORTCUT])
            conditional = [b for b in tree.descendants() if any(p.key == 'shortcut' and "'confirm'" in p.value for p in b.properties)]
            self.assertEqual(conditional, [button])
            guard = next(b for b in tree.descendants() if b.get('name') == 'aac_block_confirm')
            self.assertIn("Not(GetVariableSystem.HasValue('aac_focus', 'new'))", guard.get('enabled'))
            for b in tree.descendants():
                if b.get('name') in ('continue_button', 'continue_button_disabled'):
                    self.assertFalse(any(p.key == 'shortcut' and p.value in ('confirm','confirm_2') for p in b.properties))

    def test_destination_keeps_native_actions_but_cannot_start_on_enter(self) -> None:
        source = (GAME/BOOKMARKS).read_text(encoding='utf-8-sig')
        original = parse(source)
        guarded = parse(protect_bookmarks(source))
        start = next(b for b in guarded.descendants() if b.get('name') == 'start_button')
        self.assertFalse(any(p.key == 'shortcut' for p in start.properties))
        original_actions = [p.value for b in original.descendants() for p in b.properties if p.key == 'onclick']
        preserved_actions = [p.value for b in guarded.descendants() if b.get('name') != 'aac_bookmarks_block_confirm' for p in b.properties if p.key == 'onclick']
        self.assertEqual(preserved_actions, original_actions)
        bound = [b for b in guarded.descendants() if any(p.key == 'shortcut' and p.value in ('confirm','confirm_2') for p in b.properties)]
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0].get('onclick'), '[NOP]')

    def test_unbound_shortcut_and_enter_match_local_contract(self) -> None:
        source = (GAME/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        properties = {p.key:p.value for b in parse(source).descendants() for p in b.properties}
        self.assertEqual(properties['tab_14'], '')
        self.assertEqual(properties['confirm'], 'RETURN')

    def test_changed_destination_confirmation_is_rejected(self) -> None:
        source = (GAME/BOOKMARKS).read_text(encoding='utf-8-sig')
        with self.assertRaisesRegex(ValueError, 'incompatibles'):
            protect_bookmarks(source + '\nbutton = { shortcut = confirm }')


if __name__ == '__main__':
    unittest.main()
