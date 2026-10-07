"""Sonda evaluada contra GUI local y protocolo real; no simula teclas de CK3."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from types import SimpleNamespace
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from generation_cache import generate
from character_callback_probe import TARGET, additions, adapt, contract
from check_character_probe import analyze, check
from gui_diagnostics import CharacterProbeFeedback, DiagnosticDecoder
from gui_source import parse
from keyboard_trace import KeyEdges
from shortcut_diagnostics import transport
from test_gui_diagnostics import GuiEvaluator

SESSION = '7b11b665-e0f3-4c45-b9a2-fcb008c3ceae'


def engine() -> GuiEvaluator:
    result = GuiEvaluator()
    result.environment.update(IsAltDown=True, IsCtrlDown=False, IsShiftDown=False)
    result.environment['GameSetup'] = SimpleNamespace(ShouldShowTutorialPrompt=False)
    result.values.update(aac_bookmarks_active='yes', aac_window='bookmarks',
                         aac_generation='gg', aac_revision='r', aac_bookmarks_focus='summary')
    return result


def blocks(session: str = SESSION):
    init, widgets = additions(session)
    return (parse(f'state = {{ {init} }}').children[0],
            next(b for b in parse(widgets).descendants() if b.get('name') == TARGET.selector),
            next(b for b in parse(widgets).descendants() if b.kind == 'state'))


def observe(evaluator: GuiEvaluator, observer, decoder: DiagnosticDecoder):
    evaluator.run(observer)
    command = evaluator.values[f'aac_diag_out_{TARGET.identity}']
    return decoder.feed(('Running console command: ' + command).encode())[-1]


def successful_records():
    evaluator = engine()
    init, button, observer = blocks()
    evaluator.run(init, 'on_start')
    decoder = DiagnosticDecoder(SESSION, [TARGET.identity])
    feedback = CharacterProbeFeedback(SESSION, contract(SESSION))
    records = [{'event': 'start', 'session': SESSION}]
    for count in range(3):
        if count:
            evaluator.run(button, 'onclick')
            for phase, offset in (('down', 0), ('up', .2)):
                records.append(dict(event='key_input', key='alt_d', phase=phase, repeat=False,
                    injected=False, input_monotonic=count * 10 + offset,
                    modifiers=dict(alt=phase == 'down', ctrl=False, shift=False)))
        row = observe(evaluator, observer, decoder)
        row['monotonic'] = count * 10 + 1
        records.append(row)
        notice = feedback.accept(row)
        records.append(dict(event='tolk_output', accepted=True, text=notice))
    records.append({'event': 'game_disconnected'})
    return records


class CharacterProbeGuiTests(unittest.TestCase):
    def test_zero_then_two_callbacks_cross_real_decoder_without_character_getters(self):
        init, widgets = additions(SESSION)
        for forbidden in ('GetSelectedCharacter', 'HasSelectedCharacter', 'GetAge', 'SetSelectedCharacter',
                          'StartGame', 'OnStart', 'ExecuteConsoleCommand', 'tab_14'):
            self.assertNotIn(forbidden, init + widgets)
        result = analyze(successful_records(), SESSION)
        self.assertTrue(result.passed, result)
        self.assertIsNone(result.player_heard)

    def test_callback_revalidates_modal_modifiers_window_and_session(self):
        for values, environment in (
            ({'aac_window': 'main'}, {}), ({'aac_window_pending': 'pending'}, {}),
            ({'aac_visible_rules': 'yes'}, {}), ({'show_dlc_list': 'yes'}, {}),
            ({'aac_character_probe_session': 'old'}, {}),
            ({}, {'IsAltDown': False}), ({}, {'IsCtrlDown': True}), ({}, {'IsShiftDown': True}),
            ({}, {'GameSetup': SimpleNamespace(ShouldShowTutorialPrompt=True)}),
        ):
            with self.subTest(values=values, environment=environment):
                evaluator = engine()
                init, button, _ = blocks()
                evaluator.run(init, 'on_start')
                evaluator.values.update(values)
                evaluator.environment.update(environment)
                evaluator.run(button, 'onclick')
                self.assertEqual(evaluator.values['aac_diag_count_character_probe_key'], '')

    def test_initialization_preserves_count_on_reopen_and_resets_new_session(self):
        evaluator = engine()
        init, button, _ = blocks()
        evaluator.run(init, 'on_start')
        evaluator.run(button, 'onclick')
        evaluator.run(init, 'on_start')
        self.assertEqual(evaluator.values['aac_diag_count_character_probe_key'], 'c')
        evaluator.run(blocks(str(uuid.uuid4()))[0], 'on_start')
        self.assertEqual(evaluator.values['aac_diag_count_character_probe_key'], '')

    def test_counter_saturates_and_announces_overflow_once(self):
        evaluator = engine()
        init, button, observer = blocks()
        evaluator.run(init, 'on_start')
        evaluator.values['aac_diag_count_character_probe_key'] = 'c' * 255
        decoder = DiagnosticDecoder(SESSION, [TARGET.identity])
        feedback = CharacterProbeFeedback(SESSION, contract(SESSION))
        evaluator.run(button, 'onclick')
        self.assertIn('256', feedback.accept(observe(evaluator, observer, decoder)))
        evaluator.run(button, 'onclick')
        row = observe(evaluator, observer, decoder)
        self.assertEqual(row['callback_count'], 256)
        self.assertIn('saturado', feedback.accept(row))
        self.assertIsNone(feedback.accept(row))

    def test_existing_transport_includes_probe_and_clears_no_native_voice(self):
        evaluator = engine()
        init, button, observer = blocks()
        evaluator.run(init, 'on_start')
        evaluator.run(button, 'onclick')
        evaluator.run(observer)
        source = transport(collections=True, windows=True, extra_targets=(TARGET,))
        state = next(b for b in parse(source).descendants() if b.get('name') == '_show')
        evaluator.values.update(aac_diag_cursor=TARGET.identity, aac_active='yes', aac_pending='voz nativa')
        evaluator.run(state)
        decoded = DiagnosticDecoder(SESSION, [TARGET.identity]).feed(
            ('Running console command: ' + evaluator.commands[-1]).encode())
        self.assertEqual(decoded[0]['callback_count'], 1)
        self.assertEqual(evaluator.values['aac_pending'], 'voz nativa')

    def test_conflicting_shortcut_requires_review(self):
        source = 'window = { name = frontend_bookmarks state = { name = _show } button = { shortcut = domicile } }'
        with self.assertRaisesRegex(ValueError, 'competidor'):
            adapt(source, SESSION)

    def test_generation_against_game_preserves_native_actions_and_baseline(self):
        with TemporaryDirectory() as folder:
            base = Path(folder) / 'base'
            probe = Path(folder) / 'probe'
            normal = generate(GAME, base, SESSION, False)
            manifest = generate(GAME, probe, SESSION, False, character_probe=True)
            before = (base / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
            after = (probe / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
            # La variante diagnóstica histórica permanece sin lectura de ficha.
            # Comparar acciones originales del juego, no las nuevas de 0.1.25.
            native = (GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
            original_callbacks = Counter(p.value for b in parse(native).descendants()
                                         for p in b.properties if p.key == 'onclick')
            new_callbacks = Counter(p.value for b in parse(after).descendants()
                                    for p in b.properties if p.key == 'onclick')
            self.assertFalse(original_callbacks - new_callbacks)
            self.assertNotIn('character_probe', normal)
            self.assertNotIn(TARGET.selector, before)
            self.assertEqual(manifest['character_probe'], contract(SESSION))
            self.assertIn(TARGET.identity, manifest['gui_diagnostics']['targets'])
            button = next(b for b in parse(after).descendants() if b.get('name') == TARGET.selector)
            self.assertEqual(button.get('shortcut'), '_alt_d')
            self.assertTrue(button.get('enabled'))
            shortcuts = (GAME / 'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
            self.assertIn('_alt_d = "alt+d"', shortcuts)
            with self.assertRaises(ValueError):
                generate(GAME, probe, SESSION, False, character_probe=True, collection_probe=True)


class CharacterProbeEvidenceTests(unittest.TestCase):
    def test_report_preserves_bound_session_and_rejects_manifest_from_another_run(self):
        with TemporaryDirectory() as folder:
            profile = Path(folder) / 'profile'
            audit = profile / 'aac-dev-logs/current'
            audit.mkdir(parents=True)
            (audit / 'session.json').write_text(json.dumps(dict(session=SESSION, character_probe=True,
                user_dir=str(profile))), encoding='utf-8')
            manifest = json.dumps(dict(session=SESSION, character_probe=contract(SESSION))).encode()
            (audit / 'character-probe-manifest.json').write_bytes(manifest)
            (audit / 'character-probe-install.json').write_text(json.dumps(dict(files={
                'aac-manifest.json': hashlib.sha256(manifest).hexdigest().upper()})), encoding='utf-8')
            (audit / 'reader.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in successful_records()), encoding='utf-8')
            result, path = check(profile, report_root=Path(folder) / 'evidence')
            self.assertTrue(result.passed)
            self.assertTrue(path.is_file())
            saved = json.loads(path.read_text(encoding='utf-8'))
            self.assertIsNone(saved['player_heard'])
            (audit / 'character-probe-manifest.json').write_bytes(manifest + b' ')
            with self.assertRaisesRegex(ValueError, 'recibo'):
                check(profile, report_root=Path(folder) / 'evidence')

    def test_manifest_alone_wrong_marker_and_old_session_never_announce(self):
        feedback = CharacterProbeFeedback(SESSION, contract(SESSION))
        self.assertIsNone(feedback.accept({}))
        row = next(row for row in successful_records() if row['event'] == 'gui_diagnostic')
        for changes in ({'session': 'old'}, {'widget_name': 'wrong'}, {'target': 'main_new'}):
            self.assertIsNone(feedback.accept({**row, **changes}))
        self.assertIsNone(feedback.accept(row, current_generation=3))
        self.assertIsNotNone(feedback.accept(row, current_generation=2))
        self.assertIsNone(CharacterProbeFeedback(SESSION, {}).accept(row))

    def test_keys_alone_and_callbacks_alone_do_not_validate_physical_path(self):
        records = successful_records()
        no_engine = analyze([r for r in records if r['event'] != 'gui_diagnostic'], SESSION)
        self.assertFalse(no_engine.load_verified)
        no_keys = analyze([r for r in records if r['event'] != 'key_input'], SESSION)
        self.assertTrue(no_keys.callback_verified)
        self.assertFalse(no_keys.keyboard_sequence_verified)

    def test_repeat_injected_missing_release_late_first_message_and_rejection_fail(self):
        for mutation in ('repeat', 'injected', 'release', 'late', 'speech', 'session', 'closed'):
            rows = deepcopy(successful_records())
            key = next(r for r in rows if r['event'] == 'key_input')
            if mutation in ('repeat', 'injected'):
                key[mutation] = True
            elif mutation == 'release':
                rows = [r for r in rows if r.get('phase') != 'up']
            elif mutation == 'late':
                next(r for r in rows if r.get('callback_count') == 1)['monotonic'] = 30
            elif mutation == 'speech':
                next(r for r in rows if r['event'] == 'tolk_output')['accepted'] = False
            elif mutation == 'session':
                rows[0]['session'] = 'old'
            else:
                rows.pop()
            with self.subTest(mutation=mutation):
                self.assertFalse(analyze(rows, SESSION).passed)

    def test_alt_d_tracing_opt_in_never_plain_d_and_release_after_alt(self):
        self.assertIsNone(KeyEdges().observe(0x44, 0x104, True, alt=True))
        edges = KeyEdges(character_probe=True)
        self.assertIsNone(edges.observe(0x44, 0x100, True))
        self.assertEqual(edges.observe(0x44, 0x104, True, alt=True)['key'], 'alt_d')
        self.assertEqual(edges.observe(0x44, 0x101, True)['phase'], 'up')
        self.assertIsNone(edges.observe(0x44, 0x100, True))
        self.assertIsNone(edges.observe(0x44, 0x104, False, alt=True))


if __name__ == '__main__':
    unittest.main()
