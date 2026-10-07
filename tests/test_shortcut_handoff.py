"""Regresión de e4398166 y condiciones de cesión; no emula despacho de CK3."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from generation_cache import generate
from gui_source import Block, parse
from test_gui_diagnostics import GuiEvaluator


class ShortcutHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        output = Path(cls.folder.name)
        cls.manifest = generate(GAME, output, str(uuid.uuid4()), False)
        cls.tree = parse((output / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))

    def setUp(self) -> None:
        self.engine = GuiEvaluator()
        self.engine.environment['HasGameStartedForTheFirstTime'] = False
        self.engine.environment.update(IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)

    def widget(self, name: str) -> Block:
        return next(b for b in self.tree.descendants() if b.get('name') == name)

    def evaluate(self, expression: str | None) -> object:
        self.assertIsNotNone(expression)
        assert expression is not None
        return eval(expression[1:-1], {'__builtins__': {}}, self.engine.environment)

    def context(self, modal: bool, window: str, focus: str, active: bool = True) -> None:
        self.engine.environment['GameSetup'].ShouldShowTutorialPrompt = modal
        self.engine.values.clear()
        self.engine.values.update(aac_window=window)
        if active:
            self.engine.values['aac_bookmarks_active'] = 'yes'
        self.engine.values[f'aac_{window}_focus'] = focus

    def enabled(self, name: str) -> bool:
        return bool(self.evaluate(self.widget(name).get('enabled')))

    def test_recorded_failed_callbacks_now_disable_the_receiving_guards(self) -> None:
        # El fallo real ocurrió aun con los estados que debían ceder. Reutilizar
        # el contexto del callback, no inferir el foco a partir de last_snapshot.
        evidence = json.loads((ROOT / 'docs/evidencia/cierre-e4398166-0.1.5.json').read_text(encoding='utf-8-sig'))
        cases = {
            'bookmarks_confirm_guard': 'aac_bookmarks_block_confirm',
            'bookmarks_escape_guard': 'aac_bookmarks_block_escape',
        }
        observed = set()
        for record in evidence['incrementos_callback']:
            if record['target'] not in cases:
                continue
            observed.add(record['target'])
            state = record['last_callback']
            self.assertTrue(state['tutorial_prompt'])
            self.context(state['tutorial_prompt'], state['window'], state['tutorial_focus'], state['bookmarks_active'])
            self.assertFalse(self.enabled(cases[record['target']]))
        self.assertEqual(observed, set(cases))

    def test_text_close_transition_summary_and_back_have_distinct_handoffs(self) -> None:
        # Expectativas del recorrido del jugador, incluidas las dos fases entre
        # desaparecer el modal y que el controlador publique el resumen.
        cases = (
            (True, '', '', True, True),
            (True, 'tutorial', 'title', True, False),
            (True, 'tutorial', 'intro', True, False),
            (True, 'tutorial', 'recommend', True, False),
            (True, 'tutorial', 'close', False, False),
            (False, 'tutorial', 'close', True, True),
            (False, 'bookmarks', 'summary', True, True),
            (False, 'bookmarks', 'back', False, False),
            (True, 'bookmarks', 'back', True, True),
        )
        for modal, window, focus, block_enter, block_escape in cases:
            with self.subTest(modal=modal, window=window, focus=focus):
                self.context(modal, window, focus)
                self.assertEqual(self.enabled('aac_bookmarks_block_confirm'), block_enter)
                self.assertEqual(self.enabled('aac_bookmarks_block_escape'), block_escape)
                self.assertTrue(self.enabled('aac_bookmarks_block_alt_confirm'))

    def test_alt_guard_stays_independent_when_enter_is_released(self) -> None:
        self.context(True, 'tutorial', 'close')
        self.engine.environment['IsAltDown'] = True
        self.assertFalse(self.enabled('aac_bookmarks_block_confirm'))
        alt = self.widget('aac_bookmarks_block_alt_confirm')
        self.assertTrue(self.enabled('aac_bookmarks_block_alt_confirm'))
        self.assertEqual(alt.get('shortcut'), 'confirm_2')
        self.assertEqual([p.value for p in alt.properties if p.key == 'onclick'][-1], '[NOP]')
        self.assertIn('bookmarks_alt_guard', self.manifest['gui_diagnostics']['targets'])

    def test_inactive_surface_and_modifiers_release_plain_key_guards(self) -> None:
        for modifier in ('IsAltDown', 'IsCtrlDown', 'IsShiftDown'):
            with self.subTest(modifier=modifier):
                self.context(False, 'bookmarks', 'summary')
                self.engine.environment[modifier] = True
                self.assertFalse(self.enabled('aac_bookmarks_block_confirm'))
                self.assertFalse(self.enabled('aac_bookmarks_block_escape'))
                self.engine.environment[modifier] = False
        self.context(True, 'tutorial', 'close', active=False)
        for name in ('confirm', 'escape', 'alt_confirm'):
            self.assertFalse(self.enabled('aac_bookmarks_block_' + name))

    def test_native_close_and_back_shortcuts_still_check_current_window_and_focus(self) -> None:
        close = next(b for b in self.tree.descendants() if b.kind == '"button_close"' and
                     any(p.key == 'onclick' and p.value == '[GameSetup.OnSkipTutorial]' for p in b.properties))
        assert close.parent is not None
        tooltip = next(b for b in close.parent.children if b.kind == '"button_close_tooltip"')
        self.context(True, 'tutorial', 'intro')
        self.assertFalse(self.evaluate(close.get('enabled')))
        self.assertIsNone(tooltip.get('shortcut'))
        self.assertEqual([p.value for p in close.properties if p.key == 'shortcut'], ['confirm', 'close_window'])
        self.context(True, 'tutorial', 'close')
        self.assertTrue(self.evaluate(close.get('enabled')))
        self.context(False, 'tutorial', 'close')
        self.assertFalse(self.evaluate(close.get('enabled')))
        back = self.widget('back_button')
        self.engine.environment['GameSetup'].HasGameStarted = False
        self.context(False, 'bookmarks', 'summary')
        self.assertFalse(self.evaluate(back.get('enabled')))
        self.context(False, 'bookmarks', 'back')
        self.assertTrue(self.evaluate(back.get('enabled')))
        self.assertEqual([p.value for p in back.properties if p.key == 'shortcut'], ['confirm', 'close_window'])
        self.engine.values['aac_visible_rules'] = 'yes'
        self.assertFalse(self.evaluate(back.get('enabled')))

    def test_guard_keys_are_fixed_and_start_is_unbound(self) -> None:
        for suffix, key in (('confirm', 'confirm'), ('escape', 'close_window'), ('alt_confirm', 'confirm_2')):
            self.assertEqual(self.widget('aac_bookmarks_block_' + suffix).get('shortcut'), key)
        self.assertFalse(any(p.key == 'shortcut' for p in self.widget('start_button').properties))


if __name__ == '__main__':
    unittest.main()
