"""Opciones del mapa contra acciones nativas, límites y ventana efectiva."""
from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from control_model import parse_control
from gui_source import parse
from keyboard_trace import KeyEdges
from lobby_accessibility import observers, adapt_types, adapt_lobby
from lobby_options import LEVELS, build
from semantic_gui import SemanticControl, publisher
from setup_windows import adapt_modal
from test_gui_diagnostics import GuiEvaluator
from test_geography import fixture
from test_rules_accessibility import NativeActions
from window_navigation import PARENTS, active
from window_state import parse_transition


class DifficultyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig')
        source, cls.contracts = build(cls.native, 's', 'geography')
        cls.blocks = {b.get('name'): b for b in parse(source).descendants() if b.get('name')}
        definition = parse((GAME / 'game/common/game_rules/00_game_rules.txt').read_text(encoding='utf-8-sig'))
        cls.order = tuple(b.kind for b in definition.children[0].children if b.kind != 'categories')

    def setUp(self):
        self.e = GuiEvaluator()
        self.calls = []
        self.setting = SimpleNamespace(GetKey='normal_difficulty', GetName='Normal', HasFlag=lambda key: False)
        self.native_order = self.order
        self.circular = True
        self.views = set()
        self.applied = 'normal_difficulty'
        self.rule = NativeActions(GetSetting=self.setting, GetRule=SimpleNamespace(GetName='Dificultad'),
                                  Next=lambda: self.move(1), Prev=lambda: self.move(-1))
        self.game = NativeActions(ApplySettings=self.apply)
        self.e.environment.update(GameIsMultiplayer=False, IsHost=True, HasGameStartedForTheFirstTime=False,
            IsPauseMenuShown=False, IsGameViewOpen=lambda key: key in self.views,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, NOP=None,
            GuiGameRule=self.rule, JominiGameRules=self.game, Localize=lambda key: 'Logros deshabilitados.',
            PdxGuiWidget=SimpleNamespace(AccessParent=SimpleNamespace(TriggerAnimation=self.trigger)))
        self.e.values.update(aac_lobby_session='s', aac_lobby_active='yes', aac_window='geography',
            aac_generation='gg', aac_revision='r', aac_geo_open='yes', aac_geo_menu='territory',
            aac_geo_cursor='c_original', aac_bm_transport_pulse='yes')

    def move(self, delta):
        self.calls.append('next' if delta > 0 else 'prev')
        index = self.native_order.index(self.setting.GetKey) + delta
        index = index % len(self.native_order) if self.circular else max(0, min(len(self.native_order) - 1, index))
        self.setting.GetKey = self.native_order[index]
        self.setting.GetName = self.setting.GetKey

    def apply(self):
        self.calls.append('apply')
        self.applied = self.setting.GetKey

    def trigger(self, name):
        self.e.run(self.blocks[name], 'on_start')

    def enabled(self, suffix):
        value = self.blocks['aac_geography_' + suffix].get('enabled')
        return eval(value[1:-1], {'__builtins__': {}}, self.e.environment)

    def request(self, direction):
        self.e.run(self.blocks['aac_geography_difficulty_' + direction], 'onclick')

    def pulse(self):
        worker = self.blocks['aac_geography_difficulty_worker']
        self.e.run(next(b for b in worker.children if b.kind == 'state'))

    def complete(self):
        for _ in range(14):
            self.pulse()
            if self.e.values.get('aac_difficulty_phase') == 'announce':
                break
        self.assertEqual(self.e.values.get('aac_difficulty_phase'), 'announce')
        voice = self.blocks['aac_control_geography_difficulty_adjustment_publisher']
        self.e.run(next(b for b in voice.children if b.kind == 'state'))
        frame = self.e.values['aac_bm_pending'].split('AAC5|')[1].split('|AAC_END|')[0]
        item = parse_control(frame.encode(), 's', self.contracts)
        self.e.values['aac_bm_pending'] = ''  # Confirmación del transporte.
        self.e.run(self.blocks['aac_geography_difficulty_done'])
        self.assertEqual(self.e.values['aac_difficulty_busy'], '')
        return item

    def test_every_level_in_both_directions_uses_semantic_order_and_clamps(self):
        self.assertEqual(set(self.order), set(LEVELS))
        for order in (self.order, LEVELS, tuple(reversed(LEVELS))):
            for circular in (True, False):
                for index, level in enumerate(LEVELS):
                    for direction, delta in (('up', 1), ('down', -1)):
                        with self.subTest(order=order, circular=circular, level=level, direction=direction):
                            self.setUp()
                            self.native_order, self.circular = order, circular
                            self.setting.GetKey = self.applied = level
                            self.setting.GetName = level
                            self.request(direction)
                            item = self.complete()
                            expected = LEVELS[max(0, min(4, index + delta))]
                            self.assertEqual(self.setting.GetKey, expected)
                            self.assertEqual(self.applied, expected)
                            self.assertEqual(item.value, expected)
                            self.assertEqual(self.calls.count('apply'), int(expected != level))
                            self.assertNotIn('No se pudo', item.description)
                            self.assertEqual(self.e.values['aac_geo_cursor'], 'c_original')

    def test_intermediate_options_are_not_applied_and_repeated_press_cannot_double_step(self):
        self.request('down')
        self.assertFalse(self.enabled('difficulty_down'))
        self.request('down')
        self.pulse()
        self.assertEqual(self.applied, 'normal_difficulty')
        self.assertNotIn('apply', self.calls)
        self.complete()
        self.assertEqual(self.applied, 'easy_difficulty')
        self.assertEqual(self.calls.count('apply'), 1)

    def test_quick_change_invalidates_only_previous_difficulty_verification(self):
        self.e.values.update(aac_rules_expected_difficulty='normal_difficulty',
                             aac_rules_request_difficulty='r', aac_rules_edit_difficulty='normal_difficulty',
                             aac_rules_expected_other='preserved')
        self.request('up')
        self.complete()
        for field in ('expected', 'request', 'before', 'edit'):
            self.assertEqual(self.e.values['aac_rules_' + field + '_difficulty'], '')
        self.assertEqual(self.e.values['aac_rules_expected_other'], 'preserved')

    def test_announcement_is_not_overwritten_by_geographic_row(self):
        self.request('up')
        self.complete()
        base = SemanticControl('geography', 'holder', 'text', "'Territorio'", 'test')
        tree = parse(publisher(base, 's', focus_expression="'(bool)yes'"))
        self.e.run(next(b for b in tree.descendants() if b.kind == 'state'))
        self.assertEqual(self.e.values['aac_bm_pending'], '')

    def test_only_initial_map_without_modal_or_text_editor_accepts_keys(self):
        for field, value in (('aac_window', 'bookmarks'), ('aac_lobby_session', 'old'),
                             ('aac_bookmarks_active', 'yes'), ('aac_visible_rules', 'yes'),
                             ('aac_visible_rules_preset', 'yes'), ('aac_lc_request', 'open')):
            with self.subTest(field=field):
                self.setUp()
                self.e.values[field] = value
                self.assertFalse(self.enabled('difficulty_up'))
                self.request('up')
                self.assertNotEqual(self.e.values.get('aac_difficulty_busy'), 'yes')
        for field, value in (('GameIsMultiplayer', True), ('HasGameStartedForTheFirstTime', True),
                             ('IsHost', False), ('IsPauseMenuShown', True), ('IsAltDown', True),
                             ('IsShiftDown', True), ('IsCtrlDown', True)):
            self.setUp()
            self.e.environment[field] = value
            self.assertFalse(self.enabled('difficulty_up'), field)
        for name in ('barbershop', 'ruler_designer', 'find_title'):
            self.setUp()
            self.views.add(name)
            self.assertFalse(self.enabled('difficulty_up'), name)

    def test_missing_level_is_bounded_and_never_applied(self):
        self.native_order = tuple(key for key in self.order if key != 'hard_difficulty')
        self.request('up')
        item = self.complete()
        self.assertIn('No se pudo confirmar', item.description)
        self.assertNotIn('apply', self.calls)
        self.assertLessEqual(len(self.calls), 10)

    def test_generation_change_cancels_late_callbacks(self):
        self.request('up')
        self.e.values['aac_generation'] = 'ggg'
        self.pulse()
        self.e.run(self.blocks['aac_geography_difficulty_cancel'])
        self.assertFalse(self.calls)
        self.assertEqual(self.e.values['aac_difficulty_busy'], '')

    def test_rules_key_calls_original_action_only_in_its_context(self):
        self.e.environment['OpenGameRules'] = 'native callback'
        self.e.environment['IsAltDown'] = True
        self.assertTrue(self.enabled('rules_open'))
        self.e.run(self.blocks['aac_geography_rules_open'], 'onclick')
        self.e.values['aac_visible_rules'] = 'yes'
        self.assertFalse(self.enabled('rules_open'))
        self.assertEqual(self.blocks['aac_geography_open_rules_native'].get('on_start'), '[OpenGameRules]')
        self.e.environment['IsCtrlDown'] = True
        self.assertFalse(self.enabled('rules_open'))


class LobbyModalTests(unittest.TestCase):
    def test_generated_map_keeps_keys_inside_modal_and_drains_rule_identity_channel(self):
        native = (GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig')
        source, _ = adapt_lobby(native, fixture(), 's')
        blocks = {b.get('name'): b for b in parse(source).descendants() if b.get('name')}
        panel = blocks['aac_geography_window']
        names = {b.get('name') for b in panel.descendants()}
        self.assertIn('aac_geography_rules_open', names)
        self.assertIn('aac_lobby_character_difficulty_up', names)
        self.assertNotIn('aac_lobby_rules_open', names)
        e = GuiEvaluator()
        e.values.update(aac_lobby_active='yes', aac_identity_pending='rules identities',
                        aac_bm_transport_pulse='yes')
        emitter = next(b for b in blocks['aac_lobby_emitter'].children if b.kind == 'state')
        e.run(emitter)
        self.assertEqual(e.commands, ['rules identities'])
        self.assertEqual(e.values['aac_identity_pending'], '')
        e.values.update(aac_geo_open='yes', aac_visible_rules='yes')
        self.assertFalse(eval(panel.get('visible')[1:-1], {'__builtins__': {}}, e.environment))
        e.values['aac_visible_rules'] = ''
        self.assertTrue(eval(panel.get('visible')[1:-1], {'__builtins__': {}}, e.environment))

    def test_rules_and_preset_return_to_all_three_origins_with_valid_stack(self):
        blocks = {b.get('name'): b for b in parse(observers('s')).descendants() if b.get('name')}
        for origin in ('lobby', 'geography', 'lobby_character'):
            e = GuiEvaluator()
            e.environment['GameIsMultiplayer'] = False
            e.values.update(aac_lobby_session='s', aac_lobby_active='yes', aac_window=origin,
                aac_generation='gg', aac_revision='r', aac_geo_menu='saved_menu', aac_geo_cursor='saved_id',
                aac_geo_open='yes' if origin != 'lobby' else '', aac_lc_open='yes' if origin == 'lobby_character' else '')
            for window in ('rules', 'rules_preset', 'rules', origin):
                e.values['aac_visible_rules'] = 'yes' if window.startswith('rules') else ''
                e.values['aac_visible_rules_preset'] = 'yes' if window == 'rules_preset' else ''
                e.run(blocks['aac_lobby_observe_' + window])
                payload = e.values['aac_window_pending'].split('AACW1|')[1].split('|AAC_END|')[0]
                transition = parse_transition(payload.encode(), 's', PARENTS)
                self.assertEqual(transition.path[-1], window)
                e.values['aac_window_pending'] = ''
                if window.startswith('rules'):
                    self.assertTrue(eval(active(window), {'__builtins__': {}}, e.environment))
                generation = e.values['aac_generation']
                e.run(blocks['aac_lobby_observe_' + window])
                self.assertEqual(e.values['aac_generation'], generation)
            self.assertEqual(e.values['aac_geo_menu'], 'saved_menu')
            self.assertEqual(e.values['aac_geo_cursor'], 'saved_id')

    def test_native_escape_receivers_cede_to_rules_when_map_owns_it(self):
        rules = (GAME / 'game/gui/game_rules.gui').read_text(encoding='utf-8-sig')
        tree = parse(adapt_modal(rules, 'game_rules', 'rules', 's'))
        e = GuiEvaluator()
        e.values['aac_lobby_active'] = 'yes'
        fallbacks = [b for b in tree.descendants() if (b.get('name') or '').startswith('aac_native_fallback_rules_')]
        self.assertTrue(fallbacks)
        for button in fallbacks:
            self.assertFalse(eval(button.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        source = (GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig')
        back = next(b for b in parse(adapt_types(source)).descendants() if b.kind == 'button_standard_back')
        e.environment['LobbyView'] = SimpleNamespace(CanGoBack=True)
        e.values['aac_visible_rules'] = 'yes'
        self.assertFalse(eval(back.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        # Hide puede cambiar la visibilidad durante el despacho de Escape.
        # La misma pulsación no debe alcanzar Atrás antes de la transición.
        e.values.update(aac_visible_rules='', aac_window='rules')
        self.assertFalse(eval(back.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        e.values.update(aac_window='lobby', aac_window_pending='transition')
        self.assertFalse(eval(back.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        e.values['aac_window_pending'] = ''
        self.assertTrue(eval(back.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))

    def test_trace_observes_new_keys_and_preserves_alt_r_release(self):
        trace = KeyEdges(geography=True)
        self.assertIsNone(trace.observe(0x52, 0x100, True))
        self.assertEqual(trace.observe(0x52, 0x104, True, alt=True)['key'], 'alt_r')
        self.assertEqual(trace.observe(0x52, 0x101, True)['key'], 'alt_r')
        self.assertEqual(trace.observe(0x58, 0x100, True)['key'], 'x')
        self.assertEqual(trace.observe(0x5A, 0x100, True)['key'], 'z')
        self.assertIsNone(trace.observe(0x58, 0x100, False))


if __name__ == '__main__':
    unittest.main()
