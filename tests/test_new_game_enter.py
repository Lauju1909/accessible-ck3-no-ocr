"""Contratos de Intro contra las GUI y atajos reales de la versión local."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_mod import GAME
from generation_cache import generate
from gui_source import parse
from new_game import BOOKMARKS, protect_bookmarks


class NewGameEnterTests(unittest.TestCase):
    def receivers(self, tree):
        return {b.get('name'): b for b in tree.descendants() if b.get('name') in ('aac_confirm_new', 'aac_confirm_continue')}

    def test_enter_uses_fixed_receivers_never_a_dynamic_shortcut(self) -> None:
        # Run f52579ef: un shortcut dinámico no se reevaluó e Intro en Continuar inició Nueva partida.
        with TemporaryDirectory() as folder:
            generate(GAME, Path(folder), str(uuid.uuid4()), False)
            tree = parse((Path(folder)/'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
            new = next(b for b in tree.descendants() if b.get('name') == 'new_game_button')
            cont = next(b for b in tree.descendants() if b.get('name') == 'continue_button')
            # CK3 1.21 retira los atajos nativos del menú (menu_1…); el mod no los añade.
            self.assertEqual([p.value for p in new.properties if p.key == 'shortcut'], [])
            self.assertEqual([p.value for p in cont.properties if p.key == 'shortcut'], [])
            for b in tree.descendants():
                for p in b.properties:
                    if p.key == 'shortcut':
                        self.assertNotIn('Select_CString', p.value)
            found = self.receivers(tree)
            self.assertEqual(set(found), {'aac_confirm_new', 'aac_confirm_continue'})
            for logical, action, parent in (('new', '[FrontEndMainView.OnNewGame]', new),
                                            ('continue', '[FrontEndLoadView.OnContinue]', cont)):
                receiver = found[f'aac_confirm_{logical}']
                self.assertIs(receiver.parent, parent)
                self.assertEqual([p.value for p in receiver.properties if p.key == 'shortcut'], ['confirm'])
                self.assertEqual([p.value for p in receiver.properties if p.key == 'onclick'
                                  and "GetVariableSystem.Set('aac_diag_" not in p.value],
                                 ["[GetVariableSystem.Clear('aac_active')]", action])
                self.assertIn(f"HasValue('aac_focus', '{logical}')", receiver.get('enabled'))
            # Los botones originales conservan su acción nativa.
            self.assertIn('[FrontEndMainView.OnNewGame]', [p.value for p in new.properties if p.key == 'onclick'])
            self.assertIn('[FrontEndLoadView.OnContinue]', [p.value for p in cont.properties if p.key == 'onclick'])
            self.assertIn("Not( SaveGameItem.HasMissingDLCs )", cont.get('enabled'))
            guard = next(b for b in tree.descendants() if b.get('name') == 'aac_block_confirm')
            self.assertIn("Not(GetVariableSystem.HasValue('aac_focus', 'new'))", guard.get('enabled'))
            self.assertIn("Not(GetVariableSystem.HasValue('aac_focus', 'continue'))", guard.get('enabled'))
            alt = next(b for b in tree.descendants() if b.get('name') == 'aac_block_alt_confirm')
            self.assertEqual(alt.get('shortcut'), 'confirm_2')
            confirmers = [b.get('name') for b in tree.descendants() if any(p.key == 'shortcut' and p.value == 'confirm' for p in b.properties)]
            # 0.8.1: Cargar y Configuración también tienen su receptor fijo (test_front_menus).
            self.assertEqual(sorted(confirmers), ['aac_block_confirm', 'aac_block_load', 'aac_confirm_continue', 'aac_confirm_load',
                                                  'aac_confirm_new', 'aac_confirm_settings'])

    def test_receivers_are_exclusive_for_every_focus(self) -> None:
        with TemporaryDirectory() as folder:
            generate(GAME, Path(folder), str(uuid.uuid4()), False)
            tree = parse((Path(folder)/'gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
            found = {b.get('name'): b for b in tree.descendants() if (b.get('name') or '').startswith('aac_confirm_')}
            self.assertEqual(len(found), 4)
            guard = next(b for b in tree.descendants() if b.get('name') == 'aac_block_confirm')
            from test_gui_diagnostics import GuiEvaluator
            for focus in ('continue', 'new', 'load', 'host', 'join', 'exit', 'settings'):
                engine = GuiEvaluator()
                engine.values.update(aac_active='yes', aac_focus=focus)
                state = {}
                for name, block in (('guard', guard), *found.items()):
                    state[name] = bool(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, engine.environment))
                self.assertEqual(sum(state.values()), 1, (focus, state))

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
