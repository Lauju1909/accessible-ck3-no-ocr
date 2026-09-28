"""Comprueba el alcance de la sonda contra los archivos locales del juego."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_mod import GAME
from gui_source import parse
from probe_new_game import BOOKMARKS, prepare


class NewGameProbeTests(unittest.TestCase):
    def test_preserves_native_actions_and_limits_automatic_actions(self) -> None:
        original = parse((GAME / BOOKMARKS).read_text(encoding='utf-8-sig'))
        with TemporaryDirectory() as folder, patch('probe_new_game.ROOT', Path(folder)):
            result = prepare(GAME, str(uuid.uuid4()))
            payload = Path(result['payload'])
            bookmarks = parse((payload / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))
            original_actions = [p.value for b in original.descendants() for p in b.properties if p.key == 'onclick']
            produced_actions = [p.value for b in bookmarks.descendants() for p in b.properties if p.key == 'onclick']
            self.assertEqual(produced_actions, original_actions)
            main = parse((payload / 'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
            probe = next(b for b in main.descendants() if b.get('name') == 'aac_research_open_new_game')
            callbacks = [p.value for b in probe.descendants() for p in b.properties if p.key == 'on_finish']
            self.assertEqual(callbacks, [
                "[GetVariableSystem.Set('aac_research_opened', 'yes')]",
                "[GetVariableSystem.Clear('aac_active')]",
                '[FrontEndMainView.OnNewGame]',
            ])
            self.assertTrue((Path(result['profile']) / 'dlc_load.json').is_file())
            with self.assertRaisesRegex(ValueError, 'sesión ya existe'):
                prepare(GAME, result['session'])

    def test_unknown_bookmarks_rejected_before_writing(self) -> None:
        with TemporaryDirectory() as folder:
            game = Path(folder) / 'game-root'
            source = game / BOOKMARKS
            source.parent.mkdir(parents=True)
            source.write_text('widget = {}', encoding='utf-8')
            output_root = Path(folder) / 'output'
            with patch('probe_new_game.ROOT', output_root):
                with self.assertRaisesRegex(ValueError, 'no reconocido'):
                    prepare(game, str(uuid.uuid4()))
            self.assertFalse(output_root.exists())


if __name__ == '__main__':
    unittest.main()
