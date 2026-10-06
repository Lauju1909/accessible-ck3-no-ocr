from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]

from event_model import EventEnterGuard, EventKeyGuard, EventReader, parse_event
from event_accessibility import PROVIDERS, adapt, block_background, contract, read_contract, observe_expansion, frontend, campaign, generate_localization, struggle
from gui_source import parse
from protocol import Decoder, PREFIX_EVENT, PREFIX, END
from window_state import WindowStack, WindowTransition
from build_mod import GAME

SESSION = 'event-test'


def wire(kind: str = 'title', *, generation: str = 'g', revision: str = 'r',
         index: int = -1, count: int = 2, expanded: bool = False,
         preview: bool = False, enabled: bool = True, name: str = 'La Contienda ibérica',
         description: str = '', surface: str = 'fullscreen_event') -> bytes:
    header = f'{SESSION}|{generation}|{revision}|{surface}|{kind}|{index}|{count}|{int(expanded)}|{int(preview)}|{int(enabled)}'
    return PREFIX_EVENT + f'{header}|AAC_TEXT|{name}|AAC_DESCRIPTION|{description}'.encode('utf-8') + END


class EventProtocolTests(unittest.TestCase):
    def test_struggle_live_effect_heading_preserves_text_and_cost(self) -> None:
        # Fragmento de la descripción que falló el 6 de octubre (7a115947).
        text = ('\x15S Efectos para los \x15E; \x15TOOLTIP:GAME_CONCEPT,struggle_involved involucrados\x15!\x15!:\x15!\n'
                '• Coste de contratar mercenarios: \x15TOOLTIP:GAME_CONCEPT,gold_i \x16gold_icon!\x15!\x15P -30.0%\x15!')
        decoder = self.decoder()
        message = decoder.feed(wire('description', name=text))[0]
        self.assertIn('Efectos para los involucrados:', message.name)
        self.assertIn('-30.0%', message.name)
        self.assertIn('Oro', message.name)
        self.assertNotIn('\x15', message.name)
        self.assertEqual(decoder.errors, [])
        self.assertEqual(decoder.feed(wire('description', revision='rr', name='\x15UNKNOWN texto')), [])
        self.assertEqual(len(decoder.errors), 1)

    def decoder(self) -> Decoder:
        return Decoder(SESSION, {}, event_surfaces=contract()['surfaces'])

    def test_every_byte_split_preserves_accents_paragraphs_and_pipes(self) -> None:
        text = 'El año 867.\n\nDecide: diplomacia | guerra.'
        frame = wire('description', name=text)
        for split in range(len(frame) + 1):
            decoder = self.decoder()
            messages = decoder.feed(frame[:split]) + decoder.feed(frame[split:])
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].name, text)
            self.assertEqual(decoder.errors, [])

    def test_long_description_is_not_truncated(self) -> None:
        decoder = self.decoder()
        text = ('Un párrafo localizado.\n\n' * 1600).strip()
        self.assertGreater(len(text.encode()), 16384)
        self.assertEqual(decoder.feed(wire('description', name=text))[0].name, text)
        self.assertEqual(decoder.errors, [])

    def test_native_markup_preserves_effect_values(self) -> None:
        message = self.decoder().feed(wire('tooltip', index=0, expanded=True,
            name='#P +25#! @gold_icon!\n#N +10#! @stress_gain_icon!'))[0]
        self.assertIn('+25', message.name)
        self.assertIn('Oro', message.name)
        self.assertIn('+10', message.name)
        self.assertIn('Ganancia de estrés', message.name)

    def test_rejects_stale_session_unknown_surface_and_hidden_tooltip(self) -> None:
        decoder = self.decoder()
        self.assertEqual(decoder.feed(wire().replace(b'event-test', b'old-test')), [])
        for frame in (wire(surface='fake'), wire('tooltip', index=0), wire('option', index=2),
                      wire(preview=True), wire(name='[Unresolved.GetTitle]'),
                      wire(name='@unknown_icon!')):
            self.assertEqual(decoder.feed(frame), [])
        self.assertEqual(len(decoder.errors), 6)
        self.assertTrue(all(e.startswith('AACE1:') for e in decoder.errors))

    def test_no_contract_no_event_and_resynchronization_after_broken_frame(self) -> None:
        self.assertEqual(Decoder(SESSION, {}).feed(wire()), [])
        decoder = self.decoder()
        self.assertEqual(len(decoder.feed(wire()[:-len(END)] + wire())), 1)
        self.assertEqual(len(decoder.errors), 1)

    def test_empty_narrative_gets_explicit_fallback(self) -> None:
        decoder = self.decoder()
        message = decoder.feed(wire('description', name='\n'))[0]
        self.assertEqual(message.name, 'Sin descripción.')

    def test_event_links_and_icons_preserve_native_labels_and_values(self) -> None:
        message = self.decoder().feed(wire('description',
            name='\x15TOOLTIP:FAITH,catholic \x15L Católica\x15!\n+25 @dynasty_prestige_icon!\n+1 @development_icon!'))[0]
        self.assertIn('Católica', message.name)
        self.assertIn('+25', message.name)
        self.assertIn('Renombre', message.name)
        self.assertIn('Desarrollo', message.name)
        self.assertNotIn('TOOLTIP:', message.name)


class EventFocusTests(unittest.TestCase):
    def message(self, frame: bytes):
        return self_decoder(frame)

    def test_expansion_announced_once_and_disabled_option_has_no_false_success(self) -> None:
        reader = EventReader()
        title = self.message(wire())
        self.assertIn('Opciones no expandidas', reader.accept(title))
        option = self.message(wire('option', revision='rr', index=0, name='Pagar', enabled=False,
                                   description='Necesitas 50 de oro.'))
        speech = reader.accept(option)
        self.assertIn('No disponible', speech)
        self.assertIn('50 de oro', speech)
        self.assertNotIn('no expandidas', speech)
        expanded = replace(option, revision=3, expanded=True)
        self.assertIn('Opciones expandidas', reader.accept(expanded))
        self.assertIsNone(reader.accept(option))
        tooltip = self.message(wire('tooltip', revision='rrrr', index=0, expanded=True, name='Pierdes 50 de oro.'))
        self.assertEqual(reader.accept(tooltip), 'Consecuencias de la opción 1. Pierdes 50 de oro.')

    def test_same_title_new_instance_resets_identity(self) -> None:
        reader = EventReader()
        first = self.message(wire())
        next_event = self.message(wire(generation='gg'))
        self.assertNotEqual(first.identity, next_event.identity)
        reader.accept(first)
        self.assertIn('Evento', reader.accept(next_event))

    def test_surface_or_model_cannot_change_without_new_generation(self) -> None:
        reader = EventReader()
        first = self.message(wire())
        reader.accept(first)
        self.assertIsNone(reader.accept(replace(first, revision=2, surface='character_event')))
        self.assertIsNone(reader.accept(replace(first, revision=2, count=3)))

    def test_title_always_reports_expansion_and_empty_model_is_explicit(self) -> None:
        reader = EventReader()
        first = self.message(wire(count=0))
        self.assertIn('Sin opciones', reader.accept(first))
        self.assertIn('Opciones no expandidas', reader.accept(replace(first, revision=2)))

    def test_campaign_event_stack_rejects_background_and_restores_campaign(self) -> None:
        stack = WindowStack(SESSION, {'campaign': [''], 'event': ['campaign']})
        self.assertTrue(stack.apply(WindowTransition(SESSION, 1, 1, ('campaign',))))
        self.assertTrue(stack.apply(WindowTransition(SESSION, 2, 1, ('campaign', 'event'))))
        self.assertFalse(stack.accepts(SESSION, 'campaign', 2, 2))
        self.assertFalse(stack.apply(WindowTransition(SESSION, 1, 10, ('campaign',))))
        self.assertTrue(stack.apply(WindowTransition(SESSION, 3, 1, ('campaign',))))

    def test_return_to_menu_after_many_event_generations_keeps_protocol_valid(self) -> None:
        header = f'{SESSION}|main|{"g"*300}|r|new|new_button|single|enabled|Nueva partida|'
        decoder = Decoder(SESSION, {'new_button': ('new', 'single')})
        item = decoder.feed(PREFIX + header.encode() + END)[0]
        self.assertEqual(item.generation, 300)
        self.assertEqual(decoder.errors, [])


def self_decoder(frame: bytes):
    return Decoder(SESSION, {}, event_surfaces=contract()['surfaces']).feed(frame)[0]


class EventKeyboardTests(unittest.TestCase):
    def test_held_enter_does_not_select_next_event_until_release(self) -> None:
        guard = EventEnterGuard()
        self.assertFalse(guard.observe(13, True, False, foreground=True, event_focus=True))
        self.assertTrue(guard.observe(13, True, False, foreground=True, event_focus=False))
        self.assertTrue(guard.observe(13, True, False, foreground=True, event_focus=True))
        self.assertFalse(guard.observe(13, False, True, foreground=True, event_focus=True))
        self.assertFalse(guard.observe(13, True, False, foreground=True, event_focus=True))

    def test_reader_chords_and_foreground_loss_release_input(self) -> None:
        guard = EventEnterGuard()
        guard.observe(13, True, False, foreground=True, event_focus=True)
        self.assertFalse(guard.observe(13, True, False, foreground=True, event_focus=True, modified=True))
        self.assertFalse(guard.observe(13, True, False, foreground=False, event_focus=True))
        self.assertFalse(guard.observe(13, True, False, foreground=True, event_focus=True))
        keys = EventKeyGuard()
        for key in (0x26, 0x28, 0x24, 0x23, 0x0D):
            self.assertFalse(keys.observe(key, True, False, foreground=True, event_focus=True))
        for key in (0x45, 0x56):
            self.assertFalse(keys.observe(key, True, False, foreground=True, event_focus=True, alt=True))
        self.assertFalse(keys.observe(0x57, True, False, foreground=True, event_focus=True, reader_chord=True))
        self.assertFalse(keys.observe(0x57, True, False, foreground=False, event_focus=True))

    def test_background_press_and_release_consumed_even_after_event_closes(self) -> None:
        keys = EventKeyGuard()
        for key in (0x57, 0x20, 0x25, 0x27, 0x5A):
            self.assertTrue(keys.observe(key, True, False, foreground=True, event_focus=True))
            self.assertTrue(keys.observe(key, False, True, foreground=True, event_focus=False))
            self.assertFalse(keys.observe(key, True, False, foreground=True, event_focus=False))
        self.assertTrue(keys.observe(0x1B, True, False, foreground=True, event_focus=True))
        keys.observe(0x1B, False, True, foreground=True, event_focus=True)
        self.assertFalse(keys.observe(0x1B, True, False, foreground=True, event_focus=True, expanded=True))

    def test_windows_and_reader_chords_do_not_leave_a_key_held(self) -> None:
        keys = EventKeyGuard()
        for code in (0x09, 0x73, 0x20, 0x1B):
            self.assertFalse(keys.observe(code, True, False, foreground=True, event_focus=True, alt=True))
        self.assertTrue(keys.observe(0x57, True, False, foreground=True, event_focus=True))
        self.assertFalse(keys.observe(0x57, True, False, foreground=True, event_focus=True, reader_chord=True))
        self.assertFalse(keys.observe(0x57, False, True, foreground=True, event_focus=True))

    def test_enter_requires_a_valid_read_option_and_releases_after_block(self) -> None:
        keys = EventKeyGuard()
        self.assertTrue(keys.observe(13, True, False, foreground=True, event_focus=True, can_activate=False))
        self.assertTrue(keys.observe(13, False, True, foreground=True, event_focus=True, can_activate=False))
        self.assertFalse(keys.observe(13, True, False, foreground=True, event_focus=True, can_activate=True))


class EventGuiTests(unittest.TestCase):
    def test_event_transport_survives_hidden_timeline_and_serializes_messages(self) -> None:
        source = (GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        tree = parse(campaign(source, SESSION))
        # Una raíz nueva declarada en hud.gui no se instancia automáticamente.
        native_root = next(b for b in tree.children if b.get('name') == 'meta_info')
        transport = next(b for b in native_root.children if b.get('name') == 'aac_campaign_focus_state')
        self.assertEqual([b.get('name') for b in tree.children],
                         [b.get('name') for b in parse(source).children])
        self.assertNotIn('TimelineWidget', transport.get('visible'))
        self.assertNotIn('aac_campaign_active', str(transport.properties))
        receivers = [p.value for b in transport.descendants() for p in b.properties if 'ExecuteConsoleCommand' in p.value]
        self.assertEqual(len(receivers), 1)
        native = (GAME/'game'/PROVIDERS[6].path).read_text(encoding='utf-8-sig')
        adapted = adapt(native, PROVIDERS[6], SESSION)
        self.assertNotIn('ExecuteConsoleCommand', adapted)
        title = next(b for b in parse(adapted).descendants() if b.get('name') == 'aac_event_publish_fullscreen_event_title')
        self.assertIsNone(title.get('visible'))
        self.assertTrue(any(b.get('name') == 'aac_event_sample_wait' for b in title.children))
        self.assertNotIn("'\\n'", adapted)

    def test_localized_struggle_text_uses_captured_context_preserving_native_formats(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            generate_localization(GAME, Path(directory))
            for relative in read_contract()['localization_outputs']:
                generated = (Path(directory)/relative).read_text(encoding='utf-8-sig')
                self.assertIn("GetVariableSystem.Get('aac_struggle_name')", generated)
                self.assertIn("GetVariableSystem.Get('aac_struggle_phase')", generated)
                self.assertNotIn('Struggle.Self', generated)
                self.assertNotIn('Struggle.GetName', generated)
            spanish = (Path(directory)/'localization/spanish/aac_events_l_spanish.yml').read_text(encoding='utf-8-sig')
            self.assertIn("[GetVariableSystem.Get('aac_struggle_involvement')|l]", spanish)
            self.assertIn('[struggle|lE]', spanish)
            self.assertIn(r'\n\n', spanish)
        source = (GAME/'game/gui/event_window_widgets/event_window_widget_struggle_info.gui').read_text(encoding='utf-8-sig')
        adapted = struggle(source)
        for name in ('aac_event_struggle_start', 'aac_event_struggle_end'):
            state = next(b for b in parse(adapted).descendants() if b.get('name') == name)
            callbacks = [p.value for p in state.properties if p.key == 'on_start']
            self.assertIn('Struggle.GetName', callbacks[0])
            self.assertIn('StrugglePhase.GetName', callbacks[1])
            self.assertIn('Localize', callbacks[-1])

    def test_home_background_keeps_fixed_shortcut_and_live_enabled(self) -> None:
        source = 'window = { name = hud button = { shortcut = go_to_capital enabled = "[HasGameStartedForTheFirstTime]" onclick = "[OnGoToCapital]" } }'
        adapted = block_background(source, 'gui/hud.gui')
        self.assertIn('shortcut = go_to_capital', adapted)
        self.assertIn('And(HasGameStartedForTheFirstTime, Not(', adapted)
        self.assertIn('onclick = "[OnGoToCapital]"', adapted)
        self.assertNotIn('tab_14', adapted)
        parse(adapted)

    def test_each_native_provider_has_bound_options_and_separate_tooltip_rows(self) -> None:
        for provider in PROVIDERS:
            with self.subTest(provider=provider.surface):
                source = (GAME/'game'/provider.path).read_text(encoding='utf-8-sig')
                adapted = block_background(adapt(source, provider, SESSION), provider.path)
                tree = parse(adapted)
                activate = next(b for b in tree.descendants() if b.get('name') == 'aac_event_activate')
                self.assertEqual([p.value for p in activate.properties if p.key == 'onclick'][-1], '[EventOption.Select]')
                self.assertIn('EventOption.IsValid', activate.get('enabled'))
                self.assertIn('aac_event_option_generation', activate.get('enabled'))
                self.assertIn('aac_event_option_tooltip', activate.get('enabled'))
                passive = next(b for b in tree.descendants() if b.get('name') == 'aac_event_passive_enter')
                self.assertEqual(passive.get('onclick'), '[NOP]')
                self.assertNotIn('EventOption', passive.get('enabled'))
                self.assertIn('datamodel = "[EventWindowData.GetOptions]"', adapted)
                self.assertIn('aac_event_tooltip_down', adapted)
                self.assertIn("GetVariableSystem.HasValue('event_tooltip', EventOption.GetText)", adapted)

    def test_frozen_contract_includes_all_background_receivers_and_event_sources(self) -> None:
        frozen = read_contract()
        self.assertEqual(frozen['game_version'], '1.20.0.3')
        self.assertIn('gui/hud.gui', frozen['outputs'])
        self.assertIn('gui/shared/event_windows.gui', frozen['outputs'])
        for provider in PROVIDERS:
            self.assertIn(provider.path, frozen['outputs'])
        self.assertEqual(len(frozen['outputs']), len(set(frozen['outputs'])))
        self.assertEqual({'game/' + p for p in frozen['outputs']}, set(frozen['hashes']))

    def test_inherited_background_shortcuts_cede_without_disabling_native_preview(self) -> None:
        source = 'button = { using = SubTabShortcut enabled = "[IsShown]" onclick = "[OnOpen]" }'
        adapted = block_background(source, 'gui/window_test.gui')
        self.assertIn('And(IsShown, Not(', adapted)
        shared = (GAME/'game/gui/shared/event_windows.gui').read_text(encoding='utf-8-sig')
        adapted = block_background(observe_expansion(shared), 'gui/shared/event_windows.gui')
        preview = next(b for b in parse(adapted).descendants()
                       if any(p.key == 'using' and p.value == 'SubTabShortcut' for p in b.properties))
        self.assertIn('aac_event_fingerprint', preview.get('enabled'))
        self.assertIn("Or(Not(GetVariableSystem.HasValue('aac_campaign_focus', 'event'))", preview.get('enabled'))

    def test_frontend_return_increases_generation_and_releases_event_keys(self) -> None:
        source = """widget = { name = mainmenu_panel_bottom
            state = { name = _show
                on_finish = "[GetVariableSystem.Set('aac_generation', Select_CString(GetVariableSystem.Exists('aac_return_main'), 'gg', 'g'))]"
            }
        }"""
        adapted = frontend(source)
        self.assertIn("Or(GetVariableSystem.Exists('aac_return_main')", adapted)
        self.assertIn("GetVariableSystem.Clear('aac_campaign_focus')", adapted)
        self.assertNotIn('IsGameViewOpen', adapted)
        parse(adapted)


if __name__ == '__main__':
    unittest.main()
