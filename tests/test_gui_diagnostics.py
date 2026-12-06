"""Encuadre y entrega AACD1; contratos GUI contra la instalación verificada."""
from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from gui_diagnostics import DiagnosticDecoder, PREFIX, END, parse_context
from protocol import Decoder
from build_mod import GAME, TRANSPORT
from generation_cache import generate
from gui_source import Block, parse
from shortcut_diagnostics import LIMIT, callbacks, Target, instrument, initialization
from tutorial import adapt_tutorial
from new_game import protect_bookmarks, BOOKMARKS
from translation import Environment

SESSION = 'diagnostic-test'
CONTEXT = 'gg|rrrr|tutorial|new|close||0|1|1'
CALLBACK = CONTEXT.replace('|', ';')


def wire(count: int = 0, target: str = 'tutorial_close', overflow: bool = False) -> bytes:
    payload = (f'{SESSION}|{target}|{"c"*count}|{"1" if overflow else ""}|{CONTEXT}'
               '|AAC_NAME|button_close|AAC_RAW|confirm|close_window|AAC_SHORTCUT|Intro y Escape'
               f'|AAC_QUERY_CONTEXT|{CALLBACK}|AAC_CALLBACK|{CALLBACK if count else ""}')
    return PREFIX + payload.encode('utf-8') + END


class DiagnosticProtocolTests(unittest.TestCase):
    def decoder(self) -> DiagnosticDecoder:
        return DiagnosticDecoder(SESSION, ['tutorial_close', 'main_new'])

    def test_all_byte_splits_unicode_and_raw_pipe(self) -> None:
        value = wire(1).replace(b'Intro y Escape', 'Introducción | Escape'.encode())
        for split in range(len(value)+1):
            decoder = self.decoder()
            records = decoder.feed(value[:split]) + decoder.feed(value[split:])
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]['raw_shortcut'], 'confirm|close_window')
            self.assertEqual(records[0]['callback_delta'], 1)
            self.assertEqual(records[0]['last_callback']['tutorial_prompt'], True)
            self.assertFalse(decoder.errors)

    def test_coalescing_retains_count_and_last_context_not_fictitious_events(self) -> None:
        decoder = self.decoder()
        records = decoder.feed(wire(0) + b' x'*8192 + wire(3) + wire(3) + wire(4))
        self.assertEqual([r['callback_delta'] for r in records], [0, 3, 1])
        self.assertTrue(records[1]['callbacks_coalesced'])
        self.assertEqual(decoder.feed(wire(2)), [])
        self.assertIn('retrocedió', decoder.errors[-1])

    def test_session_identity_overflow_and_unresolved_query(self) -> None:
        decoder = self.decoder()
        self.assertEqual(decoder.feed(wire().replace(SESSION.encode(), b'old')), [])
        self.assertEqual(decoder.feed(wire(target='foreign')), [])
        self.assertTrue(decoder.errors)
        decoder.errors.clear()
        result = decoder.feed(wire(LIMIT, overflow=True))
        self.assertTrue(result[0]['counter_overflow'])
        self.assertIn('saturado', decoder.errors[-1])
        decoder.reset()
        result = decoder.feed(wire().replace(b'Intro y Escape', b'[PdxGuiWidget.GetShortcut]'))
        self.assertEqual(result[0]['shortcut_query_status'], 'unvalidated')
        self.assertTrue(result[0]['shortcut_contains_expression'])
        self.assertIn('main_new', decoder.coverage()['not_observed'])

    def test_fragment_resync_size_and_bad_context(self) -> None:
        decoder = self.decoder()
        self.assertEqual(len(decoder.feed(PREFIX+b'partial'+wire())), 1)
        self.assertTrue(decoder.errors)
        decoder.reset()
        self.assertEqual(decoder.feed(PREFIX + b'a'*40000), [])
        self.assertLessEqual(len(decoder.pending), len(PREFIX))
        self.assertTrue(decoder.errors)
        decoder.reset()
        self.assertEqual(decoder.feed(wire().replace(b'|0|1|1|AAC_NAME', b'|0|1|perhaps|AAC_NAME')), [])
        self.assertTrue(decoder.errors)

    def test_context_accepts_effective_modal_windows(self) -> None:
        for window in ('rules', 'rules_preset', 'dlc', 'dlc_info'):
            context = parse_context(f'gg|rr|{window}|new|close|options|0|1|0'.split('|'))
            self.assertEqual(context.window, window)
        with self.assertRaisesRegex(ValueError, 'Ventana AACD1 inválida'):
            parse_context('gg|rr|foreign|new|close|options|0|1|0'.split('|'))

    def test_mixed_real_snapshot_and_diagnostics_do_not_enter_speech_or_focus(self) -> None:
        # Formato y valores AAC2 observados en la sesión real 3057a619 (Cerrar).
        native = (f'Running console command: help help AAC2|{SESSION}|tutorial|gg|rrrr|close|'
                  'aac_tutorial_close|tutorial|button|enabled|Cerrar|AAC_DESCRIPTION|'
                  'Cierra la bienvenida y continúa en Nueva partida sin iniciar el tutorial.|AAC_END|').encode()
        stream = native + b' x'*8192 + wire(1) + wire(2)
        voice = Decoder(SESSION, {}, {'aac_tutorial_close': ('tutorial', 'close', 'tutorial', 'button')})
        items = voice.feed(stream)
        diagnostic = self.decoder().feed(stream)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].name, 'Cerrar')
        self.assertEqual([r['callback_count'] for r in diagnostic], [1, 2])
        self.assertFalse(voice.errors)


def literal(expression: str) -> str:
    """'(bool)no' es falso en la GUI del juego; como cadena de Python sería verdadero (0.4.2)."""
    return expression.replace("'(bool)no'", 'False')


class GuiEvaluator:
    """Evalúa expresiones emitidas; no simula registro ni despacho de atajos de CK3."""
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.commands: list[str] = []
        # 0.9.2: Localize resuelve los textos del mod (AAC_…) con el catálogo español (tests/translation.py).
        self.environment = Environment({
            'GetVariableSystem': SimpleNamespace(Get=lambda key: self.values.get(key, ''),
                Set=lambda key, value: self.values.__setitem__(key, value),
                Clear=lambda key: self.values.pop(key, None), Exists=lambda key: key in self.values,
                Toggle=lambda key: self.values.pop(key) if key in self.values else self.values.__setitem__(key, 'yes'),
                HasValue=lambda key, value: self.values.get(key, '') == value),
            'Select_CString': lambda condition, yes, no: yes if condition else no,
            'And': lambda a, b: a and b, 'Or': lambda a, b: a or b, 'Not': lambda a: not a,
            'EqualTo_string': lambda a, b: a == b, 'Concatenate': lambda a, b: a+b,
            'ExecuteConsoleCommand': self.commands.append,
            'GameSetup': SimpleNamespace(ShouldShowTutorialPrompt=True),
            'GameIsMultiplayer': False,
        })

    def run(self, block: Block, event: str = 'on_finish') -> None:
        for prop in block.properties:
            if prop.key == event:
                eval(literal(prop.value[1:-1]), {'__builtins__': {}}, self.environment)


class DiagnosticGuiTests(unittest.TestCase):
    def test_baseline_preserves_keyboard_actions_and_native_conditions(self) -> None:
        source = (GAME/BOOKMARKS).read_text(encoding='utf-8-sig')
        before = parse(adapt_tutorial(protect_bookmarks(source), SESSION, TRANSPORT))
        after = parse(instrument(adapt_tutorial(protect_bookmarks(source), SESSION, TRANSPORT), 'bookmarks', SESSION))
        relevant = {'onclick', 'shortcut', 'enabled'}
        original = [(p.key, p.value) for b in before.descendants() for p in b.properties if p.key in relevant]
        changed = [(p.key, p.value) for b in after.descendants() for p in b.properties
                   if p.key in relevant and "GetVariableSystem.Set('aac_diag_" not in p.value]
        self.assertEqual(changed, original)
        close = next(b for b in after.descendants() if b.kind == '"button_close"' and
                     any(p.value == '[GameSetup.OnSkipTutorial]' for p in b.properties))
        self.assertEqual(close.children[-1].get('name'), 'aac_diag_observe_tutorial_close')
        actions = [p.value for p in close.properties if p.key == 'onclick']
        self.assertIn('aac_diag_out_tutorial_close', actions[-2])
        self.assertEqual(actions[-1], '[GameSetup.OnSkipTutorial]')

    def test_emitter_is_exclusive_fair_and_keeps_callback_outboxes_across_surface(self) -> None:
        tree = parse(TRANSPORT)
        emitter = next(b for b in tree.descendants() if b.get('name') == 'aac_single_emitter')
        state = next(b for b in emitter.children if b.get('name') == '_show')
        engine = GuiEvaluator()
        engine.values.update(aac_active='yes', aac_diag_cursor='tutorial_close',
                             aac_diag_out_tutorial_close='diagnostic 1', aac_pending='speech 1')
        engine.run(state)
        self.assertEqual(engine.commands, ['diagnostic 1'])
        self.assertEqual(engine.values['aac_pending'], 'speech 1')
        engine.values['aac_diag_out_tutorial_close'] = 'diagnostic 2'
        engine.run(state)
        self.assertEqual(engine.commands[-1], 'speech 1')
        self.assertEqual(engine.values['aac_diag_sent_tutorial_close'], 'diagnostic 1')
        engine.run(state)
        self.assertEqual(engine.commands[-1], 'diagnostic 2')
        all_executes = [p for b in tree.descendants() for p in b.properties if 'ExecuteConsoleCommand' in p.value]
        self.assertEqual(len(all_executes), 1)

    def test_callback_survives_destroyed_widget_and_saturation_is_explicit(self) -> None:
        engine = GuiEvaluator()
        button = parse('button = {'+callbacks(Target('tutorial_close', 'bookmarks', 'button_close'), SESSION)+'}').children[0]
        engine.values.update(aac_generation='gg', aac_revision='rrrr', aac_window='tutorial',
                             aac_focus='new', aac_tutorial_focus='close', aac_bookmarks_active='yes')
        engine.run(button, 'onclick')
        # Leer el buzón sin ejecutar el observador: equivale a perder el botón después del callback.
        command = engine.values['aac_diag_out_tutorial_close']
        decoded = DiagnosticDecoder(SESSION, ['tutorial_close']).feed(b'Running console command: '+command.encode())
        self.assertEqual(decoded[0]['callback_count'], 1)
        self.assertEqual(decoded[0]['last_callback']['tutorial_focus'], 'close')
        self.assertIsNone(decoded[0]['shortcut_context'])
        for _ in range(LIMIT):
            engine.run(button, 'onclick')
        self.assertEqual(len(engine.values['aac_diag_count_tutorial_close']), LIMIT)
        self.assertEqual(engine.values['aac_diag_overflow_tutorial_close'], '1')
        init = parse('state = {'+initialization(SESSION)+'}').children[0]
        engine.values['aac_diag_session'] = SESSION
        engine.run(init, 'on_start')
        self.assertEqual(len(engine.values['aac_diag_count_tutorial_close']), LIMIT)
        engine.values['aac_diag_session'] = 'previous-session'
        engine.run(init, 'on_start')
        self.assertEqual(engine.values['aac_diag_count_tutorial_close'], '')

    def test_generated_variants_have_no_automatic_actions_or_start_shortcuts(self) -> None:
        with TemporaryDirectory() as folder:
            for variant in ('baseline', 'escape-no-guard', 'escape-static', 'root-escape'):
                output = Path(folder)/variant
                manifest = generate(GAME, output, str(uuid.uuid4()), False, variant)
                tree = parse((output/'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))
                start = next(b for b in tree.descendants() if b.get('name') == 'start_button')
                self.assertFalse(any(p.key == 'shortcut' for p in start.properties))
                self.assertFalse(any((b.get('name') or '').startswith('aac_probe') for b in tree.descendants()))
                self.assertEqual(manifest['gui_diagnostics']['experiment'], variant)
                guard = next(b for b in tree.descendants() if b.get('name') == 'aac_bookmarks_block_escape')
                if variant in ('escape-no-guard', 'escape-static'):
                    self.assertEqual(guard.get('shortcut'), 'tab_14')
                if variant == 'root-escape':
                    self.assertEqual(guard.get('shortcut'), 'close_window')
                    self.assertEqual(guard.get('enabled'), "[GetVariableSystem.Exists('aac_bookmarks_active')]")
                    self.assertEqual([p.value for p in guard.properties if p.key == 'onclick'][-1], '[NOP]')



class LoadWatchTests(unittest.TestCase):
    """Runs e38eea26/061f3ec8: aviso al pulsar Intro; la marca del motor solo lo confirma."""
    LINE = b"[15:34:13][D][gameapplication.cpp:583]: Setting idler 'Load Save' with init options\n"

    def enter(self, **changes):
        base = {'event': 'key_input', 'key': 'enter', 'phase': 'down', 'repeat': False,
                'modifiers': {'shift': False, 'ctrl': False, 'alt': False},
                'last_snapshot': {'window': 'main', 'focus': 'continue'}}
        return {**base, **changes}

    def test_enter_on_enabled_continue_announces_at_once_and_marker_confirms(self) -> None:
        from gui_diagnostics import LoadWatch
        watch = LoadWatch()
        self.assertEqual(watch.key(self.enter(), 100.0), 'Continuando partida')
        self.assertEqual(watch.feed(b'otra linea\n' + self.LINE, 109.0), (None, True))
        self.assertEqual(watch.feed(b'nada\n', 110.0), (None, False))
        self.assertEqual(watch.feed(self.LINE, 120.0), ('Cargando partida', False))

    def test_marker_split_between_reads_is_found_once(self) -> None:
        from gui_diagnostics import LoadWatch
        watch = LoadWatch()
        watch.key(self.enter(), 5.0)
        half = len(self.LINE) // 2
        self.assertEqual(watch.feed(self.LINE[:half], 6.0), (None, False))
        self.assertEqual(watch.feed(self.LINE[half:], 6.1), (None, True))
        self.assertEqual(watch.feed(b'siguiente\n', 6.2), (None, False))

    def test_enter_never_announces_when_disabled_or_not_on_continue(self) -> None:
        from gui_diagnostics import LoadWatch
        for event, enabled in ((self.enter(), False),
                               (self.enter(last_snapshot={'window': 'main', 'focus': 'new'}), True),
                               (self.enter(last_snapshot={'window': 'campaign', 'focus': 'continue'}), True),
                               (self.enter(repeat=True), True),
                               (self.enter(modifiers={'shift': False, 'ctrl': True, 'alt': False}), True),
                               (self.enter(phase='up'), True)):
            watch = LoadWatch()
            self.assertIsNone(watch.key(event, 0.0, enabled))
            self.assertEqual(watch.feed(self.LINE, 1.0), ('Cargando partida', False))

    def test_missing_marker_warns_once_and_a_late_load_is_announced(self) -> None:
        """Run f3092a33: el Intro anunciado no llegó al juego y el jugador esperó 27 s en el menú."""
        from gui_diagnostics import LoadWatch
        watch = LoadWatch()
        watch.key(self.enter(), 100.0)
        self.assertIsNone(watch.expired(114.9))
        self.assertEqual(watch.expired(115.0), 'La partida no ha empezado a cargar. Pulsa Intro en Continuar otra vez')
        self.assertIsNone(watch.expired(130.0))
        self.assertEqual(watch.feed(self.LINE, 131.0), ('Cargando partida', True))
        self.assertIsNone(watch.expired(200.0))

    def test_marker_in_time_never_warns(self) -> None:
        from gui_diagnostics import LoadWatch
        watch = LoadWatch()
        watch.key(self.enter(), 100.0)
        self.assertEqual(watch.feed(self.LINE, 104.0), (None, True))
        self.assertIsNone(watch.expired(200.0))

    def test_campaign_windows_are_valid_diagnostic_contexts(self) -> None:
        from gui_diagnostics import parse_context
        for window in ('campaign', 'event'):
            context = parse_context(['g', 'rr', window, 'continue', '', '', '1', '0', 'unknown'])
            self.assertEqual(context.window, window)


if __name__ == '__main__':
    unittest.main()
