from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]

from event_model import EventActivationWatch, EventEnterGuard, EventKeyGuard, EventReader, parse_event
from event_accessibility import PROVIDERS, adapt, block_background, contract, read_contract, observe_expansion, frontend, campaign, generate_localization, struggle
import event_names
from event_model import is_editing, name_speech, echo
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


class EventActivationWatchTests(unittest.TestCase):
    def test_releases_keyboard_only_without_new_message(self) -> None:
        watch = EventActivationWatch(timeout=3.0)
        watch.activate((13, 6), 10.0)
        watch.observe((13, 6))
        self.assertFalse(watch.expire(12.9))
        self.assertTrue(watch.expire(13.0))
        self.assertTrue(watch.released)
        self.assertFalse(watch.expire(20.0))
        # Un mensaje nuevo (otro evento o «Campaña») restablece la protección.
        watch.observe((14, 1))
        self.assertFalse(watch.released)
        watch.activate((14, 1), 30.0)
        watch.observe((15, 1))
        self.assertFalse(watch.expire(40.0))

    def test_companion_announces_and_logs_release(self) -> None:
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        import main
        enter = {'event': 'key_input', 'key': 'enter', 'phase': 'down', 'repeat': False,
                 'modifiers': {'shift': False, 'ctrl': False, 'alt': False},
                 'last_snapshot': {'window': 'event', 'can_activate': True}}
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            log = directory/'debug.log'
            log.write_bytes(b'')
            manifest = directory/'manifest.json'
            manifest.write_text(json.dumps(dict(session=SESSION, controls=[],
                event_accessibility={'enabled': True})), encoding='utf-8')
            turns = iter((True,) * 4)
            drains = iter(([enter],))
            clock = iter(range(0, 1000, 2))
            spoken = []
            process = SimpleNamespace(alive=lambda: next(turns, False), foreground=lambda: True, close=lambda: None)
            speech = SimpleNamespace(say=spoken.append, silence=lambda: None, close=lambda text: None)
            keyboard = SimpleNamespace(drain=lambda: next(drains, []), close=lambda: None, event_navigation=True)
            with patch.object(main, 'GameProcess', return_value=process), patch.object(main, 'Speech', return_value=speech),                  patch.object(main, 'KeyboardTrace', return_value=keyboard), patch.object(main.time, 'sleep'),                  patch.object(main.time, 'monotonic', side_effect=lambda: float(next(clock))):
                main.run(log, manifest, 1, False, directory/'reader.jsonl')
            rows = [json.loads(line) for line in (directory/'reader.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertEqual(sum(row['event'] == 'event_activation_unconfirmed' for row in rows), 1)
            self.assertIn('No se confirmó el regreso a la campaña. El teclado queda libre.', spoken)


class EventGuiTests(unittest.TestCase):
    def test_event_transport_survives_hidden_timeline_and_serializes_messages(self) -> None:
        source = (GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        tree = parse(campaign(source, SESSION))
        # Una raíz nueva declarada en hud.gui no se instancia automáticamente.
        native_root = next(b for b in tree.children if b.get('name') == 'meta_info')
        focus = next(b for b in native_root.children if b.get('name') == 'aac_campaign_focus_state')
        transport = next(b for b in native_root.children if b.get('name') == 'aac_campaign_transport')
        self.assertEqual([b.get('name') for b in tree.children],
                         [b.get('name') for b in parse(source).children])
        for widget in (focus, transport):
            self.assertNotIn('TimelineWidget', widget.get('visible'))
            self.assertNotIn('aac_campaign_active', str(widget.properties))
        # El ciclo de foco no comparte widget con el emisor ni dispara animaciones.
        focus_text = str([p.value for b in focus.descendants() for p in b.properties])
        self.assertNotIn('ExecuteConsoleCommand', focus_text)
        self.assertNotIn('TriggerAnimation', focus_text)
        receivers = [p for b in transport.descendants() for p in b.properties if 'ExecuteConsoleCommand' in p.value]
        self.assertEqual([p.key for p in receivers], ['on_finish'])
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

    def test_new_map_modes_cede_the_mod_keys(self) -> None:
        """0.9.0: CK3 1.21 da Ctrl+Mayús+S y Ctrl+Mayús+T a modos de mapa nuevos; ceden ante acantonar y la lección."""
        for shortcut, condition in (('map_mode_settlement_size', "IsGameViewOpen('men_at_arms')"),
                                    ('map_mode_trade_good_top_production', "HasValue('aac_lc_seen', 'yes')")):
            source = f'window = {{ name = hud button = {{ shortcut = "{shortcut}" onclick = "[SetMapMode]" }} }}'
            adapted = block_background(source, 'gui/shared/mapmodes.gui')
            enabled = next(b for b in parse(adapted).descendants() if b.kind == 'button').get('enabled')
            self.assertIn(condition, enabled)
            self.assertIn("Not(GetVariableSystem.HasValue('aac_campaign_focus', 'event'))", enabled)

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

    def test_reader_lives_where_the_native_foldout_context_is_bound(self) -> None:
        """Run 15b7bdef (0.3.9): en las cartas el desplegable (Alt+E) se enlaza en un bloque interior.

        Con el lector en la raíz, toda expresión con PdxGuiFoldOut fallaba en silencio: la carta de
        aceptación de matrimonio tomaba el foco y no publicaba nada; Intro caía en el receptor pasivo.
        """
        hosts = {'letter_event': 'letter_content', 'anonymous_letter_event': 'letter_paper'}
        for provider in PROVIDERS:
            with self.subTest(provider=provider.surface):
                source = (GAME/'game'/provider.path).read_text(encoding='utf-8-sig')
                tree = parse(adapt(source, provider, SESSION))
                reader = next(b for b in tree.descendants() if b.get('name') == f'aac_event_reader_{provider.surface}')
                host = next(b for b in tree.descendants() if reader in b.children)
                self.assertTrue(any(p.key == 'using' and p.value == 'Event_Window_Debug_EventTools' for p in host.properties))
                if provider.surface in hosts:
                    self.assertEqual(host.get('name').strip('"'), hosts[provider.surface])

    def test_event_without_title_names_its_window(self) -> None:
        """Run 671767af (0.3.9): una carta sin título publicaba una fila vacía que se rechazaba."""
        for provider in PROVIDERS:
            with self.subTest(provider=provider.surface):
                source = (GAME/'game'/provider.path).read_text(encoding='utf-8-sig')
                tree = parse(adapt(source, provider, SESSION))
                publisher = next(b for b in tree.descendants() if b.get('name') == f'aac_event_publish_{provider.surface}_title')
                text = adapt(source, provider, SESSION)[publisher.opening:publisher.closing]
                fallback = {'letter_event': 'Carta', 'anonymous_letter_event': 'Carta anónima'}.get(provider.surface, 'Evento sin título')
                self.assertIn(f"Select_CString(EqualTo_string(EventWindowData.GetTitle, ''), '{fallback}', EventWindowData.GetTitle)", text)

    def test_frozen_contract_includes_all_background_receivers_and_event_sources(self) -> None:
        frozen = read_contract()
        self.assertEqual(frozen['game_version'], '1.21.1.1')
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

    def test_open_court_event_claims_focus_from_the_court_sheet_once(self) -> None:
        # 0.6.23 (prueba del 30 de octubre): con «Celebrar corte» abierto desde antes, entrar en la corte dejaba
        # el foco en la hoja (sonda «p1 … s0 … froyal_court»). Un latido propio reclama mientras no sea suyo.
        from types import SimpleNamespace
        sys.path.insert(0, str(ROOT/'tests'))
        from test_gui_diagnostics import GuiEvaluator
        provider = next(p for p in PROVIDERS if p.surface == 'court_event')
        adapted = adapt((GAME/'game'/provider.path).read_text(encoding='utf-8-sig'), provider, SESSION)
        widget = next(b for b in parse(adapted).descendants() if b.get('name') == 'aac_event_claim_tick_court_event')
        step = next(b for b in widget.children if b.get('name') == 'aac_event_claim_tick_step')
        self.assertEqual(next(b for b in widget.children if b.get('name') == 'aac_event_claim_tick_wait').get('trigger_on_create'), 'yes')
        e = GuiEvaluator()
        e.environment.update(GameHasMultiplePlayers=False, IsPauseMenuShown=False, Localize=lambda key: '\n\n',
            EventWindowViewInsert=SimpleNamespace(HasOpenEvent=True), CourtEventWindow=SimpleNamespace(IsVisible=True),
            EventWindowData=SimpleNamespace(GetTitle='Celebrar corte: Comienzo', GetDescription='Sentado en el trono',
                                            GetOptions=[1, 2], IsShowingTransition=False),
            GetDataModelSize=len, IntToString=str)
        e.values.update(aac_court_window_active='yes', aac_campaign_focus='royal_court', aac_generation='gggg')
        e.run(step)
        self.assertEqual((e.values['aac_campaign_focus'], e.values['aac_event_surface']), ('event', 'court_event'))
        self.assertEqual(e.values['aac_generation'], 'ggggg')
        self.assertIn('campaign>event', e.values['aac_event_pending_transition'])
        # Ya es suyo: el siguiente paso no vuelve a reclamar, aunque la huella cambie.
        e.values['aac_event_fingerprint'] = 'otra'
        e.run(step)
        self.assertEqual(e.values['aac_generation'], 'ggggg')
        # Sin la corte marcada no reclama.
        e.values.update(aac_campaign_focus='royal_court', aac_court_window_active='')
        e.run(step)
        self.assertEqual((e.values['aac_campaign_focus'], e.values['aac_generation']), ('royal_court', 'ggggg'))

    def test_court_event_never_reads_portrait_slots(self) -> None:
        # 0.6.23 (crash 17:01:20, minidump: RSI = 'left_portrait', pila con aac_event_person_0/noop): elegir una
        # opción cambia la escena de la corte y las posiciones de retrato se leyeron sobre un nulo. El evento de
        # corte no tiene posiciones (GetInvolvedCharacters); las demás superficies las conservan.
        for provider in PROVIDERS:
            adapted = adapt((GAME/'game'/provider.path).read_text(encoding='utf-8-sig'), provider, SESSION)
            reads = 'PortraitCharacter' in adapted or 'ShouldShowPortraitInfo' in adapted
            self.assertEqual(reads, provider.portraits, provider.surface)
        court = next(p for p in PROVIDERS if p.surface == 'court_event')
        adapted = adapt((GAME/'game'/court.path).read_text(encoding='utf-8-sig'), court, SESSION)
        self.assertNotIn('aac_event_person', adapted)


class CampaignTransportTests(unittest.TestCase):
    """0.2.4: emisor único de partida, prioridades, reenvío y primer foco «Campaña»."""
    def setUp(self) -> None:
        from types import SimpleNamespace
        sys.path.insert(0, str(ROOT/'tests'))
        from test_gui_diagnostics import GuiEvaluator
        from campaign_clock import adapt as adapt_clock
        source = (GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        shortcuts = (GAME/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        self.native = source
        self.clock_hud = adapt_clock(source, shortcuts, SESSION)
        self.hud = campaign(self.clock_hud, SESSION)
        self.blocks = {b.get('name'): b for b in parse(self.hud).descendants() if b.get('name')}
        self.e = GuiEvaluator()
        self.e.environment.update(HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False,
            IsPauseMenuShown=False, TimelineWidget=SimpleNamespace(ShouldBeVisible=True),
            IntToString=lambda value: str(int(str(value).removeprefix('(int32)'))))

    def evaluate(self, expression: str):
        # Los literales tipados de CK3 no son booleanos de Python.
        expression = expression.replace("'(bool)yes'", 'True').replace("'(bool)no'", 'False')
        return eval(expression, {'__builtins__': {}}, self.e.environment)

    def run_block(self, block, event: str = 'on_finish') -> None:
        for prop in block.properties:
            if prop.key == event:
                self.evaluate(prop.value[1:-1])

    def step(self, parent: str, state: str) -> None:
        self.run_block(next(b for b in self.blocks[parent].children if b.get('name') == state))

    def clock(self, steps: int) -> None:
        for _ in range(steps):
            self.step('aac_campaign_transport', 'aac_console_clock_step')

    def emitter_visible(self) -> bool:
        return bool(self.evaluate(self.blocks['aac_campaign_emitter'].get('visible')[1:-1]))

    def emit(self, steps: int = 5) -> str | None:
        """Pasos del reloj y, si el emisor se ve, su _show: un comando y nuevo enfriamiento."""
        from event_accessibility import CONSOLE_PAD
        self.clock(steps)
        if not self.emitter_visible():
            return None
        before = len(self.e.commands)
        self.run_block(next(b for b in self.blocks['aac_campaign_emitter'].children if b.get('name') == '_show'))
        self.assertEqual(len(self.e.commands), before + 1)
        self.assertFalse(self.emitter_visible())
        # 0.5.15: el relleno lo añade solo el emisor.
        command = self.e.commands[-1]
        self.assertTrue(command.endswith(CONSOLE_PAD[1:-1]))
        # 0.9.2: el idioma del juego va delante del relleno (gui_text.language_pad).
        command = command[:-len(CONSOLE_PAD[1:-1])]
        self.assertTrue(command.endswith(' AACLANG=spanish'))
        return command[:-len(' AACLANG=spanish')]

    def test_interrupted_emitter_recovers_when_the_next_campaign_shows_the_transport(self) -> None:
        # 0.6.22.1 (sesión ca4c2365): salir de la partida cortó el _show del emisor con un mensaje
        # pendiente. En la partida siguiente seguía «visible» sin transición y no volvía a emitir.
        self.e.values.update(aac_console_ready='yes', aac_console_age='c' * 10, aac_console_quiet='yes',
                             aac_clock_outbox='help help AACT1|viejo|AAC_END|')
        self.assertTrue(self.emitter_visible())
        self.step('aac_campaign_transport', '_show')
        self.assertFalse(self.emitter_visible())
        self.assertEqual(self.e.values['aac_console_age'], '')
        # Cinco pasos después vuelve a verse: la transición de visibilidad dispara su _show.
        self.assertIsNotNone(self.emit())

    def test_main_menu_clears_the_campaign_emitter_state(self) -> None:
        from event_accessibility import OUTBOXES
        adapted = frontend((GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
        for name in ('aac_console_ready', 'aac_console_age', 'aac_console_quiet', 'aac_console_kind',
                     'aac_console_wire', *(box for _, box in OUTBOXES)):
            self.assertIn(f"GetVariableSystem.Clear('{name}')", adapted, name)

    def test_fresh_campaign_publishes_campaign_focus_through_single_emitter(self) -> None:
        self.e.values.update(aac_generation='ggggg', aac_revision='rr')
        # TimelineWidget no existe en meta_info: sin latido del reloj no hay dueño.
        native_root = next(b for b in parse(self.hud).children if b.get('name') == 'meta_info')
        self.assertNotIn('TimelineWidget', str([p.value for b in native_root.descendants() for p in b.properties]))
        self.step('aac_campaign_focus_state', 'aac_campaign_focus_step')
        self.assertEqual(self.e.values.get('aac_campaign_focus', ''), '')
        self.step('aac_campaign_clock', 'aac_timeline_step')
        self.step('aac_campaign_focus_state', 'aac_campaign_focus_step')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertNotIn('aac_timeline_alive', self.e.values)
        self.step('aac_event_publish_campaign_campaign', 'aac_event_sample_step')
        self.assertEqual(self.e.commands, [])
        command = self.emit()
        decoder = Decoder(SESSION, {}, event_surfaces=contract()['surfaces'])
        message = decoder.feed(b'Running console command: ' + command.encode())[0]
        self.assertEqual(decoder.errors, [])
        self.assertEqual(message.kind, 'campaign')
        reader = EventReader()
        self.assertEqual(reader.accept(message), 'Campaña.')
        # El reenvío idéntico (tras 0,5 s de silencio) se descarta en la compañera.
        self.assertIsNone(self.emit())
        self.assertEqual(self.emit(), command)
        self.assertIsNone(reader.accept(decoder.feed(b'Running console command: ' + command.encode())[0]))
        self.assertIsNone(self.emit(steps=10))

    def test_closed_event_returns_to_campaign_when_timeline_is_back(self) -> None:
        # 021e45a9: tras Intro en «¡Asumir el destino!» nunca llegó «Campaña».
        self.e.values.update(aac_generation='gg', aac_revision='rrrrrr', aac_campaign_focus='event',
                             aac_event_priority='3', aac_event_alive='')
        for _ in range(2):
            self.step('aac_campaign_clock', 'aac_timeline_step')
            self.step('aac_campaign_focus_state', 'aac_campaign_focus_step')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertEqual(self.e.values['aac_generation'], 'ggg')
        self.step('aac_event_publish_campaign_campaign', 'aac_event_sample_step')
        message = Decoder(SESSION, {}, event_surfaces=contract()['surfaces']).feed(
            b'Running console command: ' + self.emit().encode())[0]
        self.assertEqual((message.kind, message.generation), ('campaign', 3))

    def test_open_event_keeps_focus_while_alive(self) -> None:
        self.e.values.update(aac_campaign_focus='event', aac_event_priority='3')
        for _ in range(3):
            self.e.values['aac_event_alive'] = 'yes'
            self.step('aac_campaign_clock', 'aac_timeline_step')
            self.step('aac_campaign_focus_state', 'aac_campaign_focus_step')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'event')

    def test_priority_one_command_per_cooldown_and_single_retry(self) -> None:
        self.e.values.update(aac_event_pending='E', aac_clock_outbox='C', aac_event_pending_transition='T')
        # 0.5.15: el reenvío espera 0,5 s de silencio (10 pasos) y sale una sola vez.
        self.assertEqual([self.emit() for _ in range(5)], ['T', 'C', 'E', None, 'E'])
        for name in ('aac_event_pending', 'aac_clock_outbox', 'aac_event_pending_transition'):
            self.assertEqual(self.e.values[name], '')
        self.assertIsNone(self.emit(steps=10))
        self.e.values['aac_clock_outbox'] = 'C2'
        self.assertEqual([self.emit(), self.emit(steps=10), self.emit(steps=10)], ['C2', 'C2', None])
        # Un mensaje nuevo tras emitir no cede su turno al reenvío pendiente.
        self.e.values['aac_event_pending'] = 'E2'
        self.assertEqual(self.emit(), 'E2')
        self.e.values['aac_event_pending'] = 'E3'
        self.assertEqual([self.emit(), self.emit(steps=10)], ['E3', 'E3'])

    def test_window_probe_waits_for_silence_and_never_takes_the_navigation_turn(self) -> None:
        # Sesión c3a2fd22: AACZ1 (cursor nuevo) salía antes que F1 y F1 esperaba 0,2 s detrás.
        from campaign_sheets import PROBE_OUTBOX
        self.e.values[PROBE_OUTBOX] = 'Z'
        self.assertIsNone(self.emit())
        self.e.values['aac_character_outbox'] = 'F'
        self.assertEqual(self.emit(steps=0), 'F')
        self.assertEqual(self.e.values[PROBE_OUTBOX], 'Z')
        # Tras 0,5 s de silencio sale la sonda, antes que el reenvío de F1.
        self.assertIsNone(self.emit(steps=9))
        self.assertEqual(self.emit(steps=1), 'Z')

    def test_cooldown_keeps_two_tenths_between_commands_and_clock_saturates(self) -> None:
        from event_accessibility import CONSOLE_READY, CONSOLE_QUIET, CONSOLE_TICK
        self.assertGreaterEqual(len(CONSOLE_READY) * float(CONSOLE_TICK), 0.2)
        self.assertEqual(self.emit(steps=0), None)
        self.e.values['aac_clock_outbox'] = 'C'
        self.clock(4)
        self.assertFalse(self.emitter_visible())
        self.assertEqual(self.emit(steps=1), 'C')
        # Justo después de emitir, otro mensaje espera los 5 pasos completos.
        self.e.values['aac_clock_outbox'] = 'C2'
        self.clock(4)
        self.assertFalse(self.emitter_visible())
        self.clock(1)
        self.assertTrue(self.emitter_visible())
        # Con un mensaje esperando, el emisor sale en cuanto queda listo; el reloj sigue saturado.
        self.clock(50)
        self.assertEqual(self.e.values['aac_console_age'], CONSOLE_QUIET)
        self.assertEqual(self.emit(steps=0), 'C2')

    def test_clock_reaches_console_only_through_emitter(self) -> None:
        clock = self.blocks['aac_clock_query']
        self.e.environment.update(IsShiftDown=True, IsAltDown=False, IsCtrlDown=False,
            GetCurrentGameSpeed=3, EqualTo_int32=lambda a, b: a == int(b.removeprefix('(int32)')),
            IsManuallyPaused=True, IsPausedByEvent=False, IsPausedBySuccession=False, GetPausedByEventReason='')
        from types import SimpleNamespace
        self.e.environment['GetCurrentDate'] = SimpleNamespace(GetStringLong='16º de septiembre de 1066  d. C.')
        self.run_block(clock, 'onclick')
        self.run_block(next(b for b in self.blocks['aac_clock_publish'].children if b.get('name') == 'aac_clock_check'))
        self.assertEqual(self.e.commands, [])
        command = self.emit()
        item = Decoder(SESSION, {}, campaign_clock=True).feed(b'Running console command: ' + command.encode())[0]
        self.assertEqual(item.speech, '16º de septiembre de 1066 d. C. Velocidad 3. En pausa.')

    def test_campaign_files_have_no_console_caller_besides_emitter(self) -> None:
        from event_accessibility import generate
        self.assertEqual(self.hud.count('ExecuteConsoleCommand'), self.native.count('ExecuteConsoleCommand') + 1)
        overlays = ('gui/frontend_main.gui', 'gui/frontend_bookmarks.gui', 'gui/game_rules.gui',
                    'gui/window_dlc_info.gui', 'gui/multiplayer_lobby.gui', 'gui/multiplayer_types.gui')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for relative in overlays:
                (output/relative).parent.mkdir(parents=True, exist_ok=True)
                (output/relative).write_text((GAME/'game'/relative).read_text(encoding='utf-8-sig'), encoding='utf-8-sig')
            (output/'gui/hud.gui').write_text(self.clock_hud, encoding='utf-8-sig')
            generate(GAME, output, SESSION, True)
            for relative in read_contract()['outputs']:
                generated = (output/relative).read_text(encoding='utf-8-sig')
                native = (GAME/'game'/relative).read_text(encoding='utf-8-sig')
                extra = 1 if relative == 'gui/hud.gui' else 0
                self.assertEqual(generated.count('ExecuteConsoleCommand'),
                                 native.count('ExecuteConsoleCommand') + extra, relative)


class CampaignCycleResumeTests(unittest.TestCase):
    """0.6.22.1: salir al menú y empezar otra partida en el mismo proceso dejaba muda la compañera.

    El HUD no se recrea; los ciclos cuyo visible propio exige estar en partida se detenían al
    ocultarse en el menú y solo arrancaban con trigger_on_create. _show debe reanudarlos.
    """
    def test_campaign_cycles_resume_on_show(self) -> None:
        from generation_cache import generate
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            generate(GAME, output, '6f0c1d2e-3a4b-4c5d-8e9f-0a1b2c3d4e5f', False)
            cycles = {}
            for path in (output/'gui').rglob('*.gui'):
                for block in parse(path.read_text(encoding='utf-8-sig')).descendants():
                    name, visible = block.get('name') or '', block.get('visible') or ''
                    if not name.startswith('aac_') or 'HasGameStartedForTheFirstTime' not in visible:
                        continue
                    states = [c for c in block.children if c.kind == 'state']
                    for state in states:
                        if state.get('trigger_on_create') == 'yes' and state.get('next'):
                            shows = [s.get('next') for s in states if s.get('name') == '_show']
                            cycles[name] = (state.get('next'), shows)
        for name in ('aac_campaign_transport', 'aac_campaign_clock', 'aac_campaign_focus_state',
                     'aac_campaign_summary', 'aac_campaign_summary_watch', 'aac_province_navigation',
                     'aac_province_view'):
            self.assertIn(name, cycles)
            self.assertEqual(cycles[name][1], [cycles[name][0]], name)
        # Cualquier otro ciclo de partida necesita su _show (los avisos ya lo tenían, con su propio destino).
        for name, (_step, shows) in cycles.items():
            self.assertEqual(len(shows), 1, name)


class NameRowTests(unittest.TestCase):
    def message(self, kind='name', *, index='00', expanded=False, description='ninguno;Lann', name='Niño 1', revision='r'):
        payload = (f'{SESSION}|g|{revision}|character_event|{kind}|{index}|1|{int(expanded)}|0|1|AAC_TEXT|{name}'
                   f'|AAC_DESCRIPTION|{description}').encode('utf-8')
        return parse_event(payload, SESSION, [p.surface for p in PROVIDERS])

    def test_person_rows(self):
        row = self.message(kind='person', index='1', name='Síthmaith, Tu Cortesano, opinión -13', description='')
        self.assertEqual((row.kind, row.index), ('person', 1))
        self.assertEqual(EventReader().accept(row), 'Evento. Síthmaith, Tu Cortesano, opinión -13')
        with self.assertRaises(ValueError):
            self.message(kind='person', index='5', name='x', description='')

    def test_root_reader_has_person_rows(self):
        provider = next(p for p in PROVIDERS if p.surface == 'character_event')
        source = (GAME/'game'/provider.path).read_text(encoding='utf-8-sig')
        patched = adapt(source, provider, SESSION)
        for index in range(5):
            self.assertIn(f"'char/{index}'", patched)
        self.assertIn('aac_event_person_state', patched)

    def test_enter_on_a_person_opens_the_character_sheet(self):
        # 0.7.7 (Médico de la corte): Intro sobre un protagonista abre su ficha con el clic nativo del retrato.
        provider = next(p for p in PROVIDERS if p.surface == 'character_event')
        source = (GAME/'game'/provider.path).read_text(encoding='utf-8-sig')
        patched = adapt(source, provider, SESSION)
        blocks = {b.get('name'): b for b in parse(patched).descendants() if b.get('name')}
        for index, slot in enumerate(('left_portrait', 'right_portrait', 'lower_left_portrait',
                                      'lower_center_portrait', 'lower_right_portrait')):
            button = blocks[f'aac_event_person_open_{index}']
            enabled = button.get('enabled')
            self.assertIn(f"'char/{index}'", enabled)
            self.assertIn(f"ShouldShowPortraitInfo('{slot}')", enabled)
            # El personaje solo se lee en el onclick, nunca en la condición.
            self.assertNotIn('GetPortraitCharacter', enabled)
            clicks = [prop.value for prop in button.properties if prop.key == 'onclick']
            self.assertEqual(clicks[-1], f"[DefaultOnCharacterClick(EventWindowData.GetPortraitCharacter('{slot}').GetID)]")
            self.assertTrue(any("'aac_event_inspect', 'yes'" in c for c in clicks))
            self.assertTrue(any(f"'aac_event_inspect_cursor', 'char/{index}'" in c for c in clicks))
        # Mientras la ficha tiene el foco, el evento no lo recupera; al volver, la misma fila.
        claim = blocks['aac_event_claim']
        self.assertIn("HasValue('aac_event_inspect', 'yes')", claim.get('visible'))
        self.assertIn("Get('aac_event_inspect_cursor')", patched)

    def test_character_sheet_takes_the_focus_from_an_inspecting_event(self):
        import character_sheet
        hud = character_sheet.SHEET.hud_widgets(SESSION)
        self.assertIn("And(GetVariableSystem.HasValue('aac_campaign_focus', 'event'), "
                      "GetVariableSystem.HasValue('aac_event_inspect', 'yes'))", hud)
        # Al cerrarse vuelve por «native» (sin «Campaña») y suelta la consulta.
        release = dict(character_sheet.SHEET.release_changes())
        self.assertIn("HasValue('aac_event_inspect', 'yes')", release['aac_campaign_focus'])
        self.assertEqual(release['aac_event_inspect'], "''")

    def test_parse_and_identity(self):
        first = self.message(index='13', kind='suggest', description='Lann', name='Como su padre, Cathal')
        self.assertEqual((first.kind, first.index), ('suggest', 13))
        with self.assertRaises(ValueError):
            self.message(index='-1')

    def test_name_row_speech_follows_focus_edit_echo_and_result(self):
        row = self.message()
        self.assertEqual(name_speech(None, row, False), 'Niño 1: Lann. Intro edita')
        editing = self.message(expanded=True, revision='rr')
        self.assertEqual(name_speech(row, editing, False), 'Editando. Lann')
        typed = self.message(expanded=True, description=';Lannx', revision='rrr')
        self.assertEqual(name_speech(editing, typed, False), 'x')
        erased = self.message(expanded=True, description=';Lann', revision='rrrr')
        self.assertEqual(name_speech(typed, erased, False), 'borrado x')
        done = self.message(description='apply;Lann', revision='rrrrr')
        self.assertEqual(name_speech(erased, done, False), 'Aplicado. Lann')
        cancelled = self.message(description='cancel;Lann', revision='rrrrrr')
        self.assertEqual(name_speech(erased, cancelled, False), 'Cancelado. Lann')
        self.assertTrue(is_editing(editing) and not is_editing(row))
        self.assertEqual(echo('a', 'a '), 'espacio')
        self.assertEqual(echo('niña', 'aniña'), 'a')
        self.assertEqual(echo('ani niña', 'ani niñ'), 'borrado a')
        self.assertEqual(echo('Cú', 'Cú U'), 'espacio U')

    def test_guard_lets_text_through_while_editing_or_after_intro_on_a_name(self):
        keys = EventKeyGuard()
        kw = dict(foreground=True, event_focus=True)
        self.assertTrue(keys.observe(0x41, True, False, **kw))
        keys.observe(0x41, False, True, **kw)
        self.assertFalse(keys.observe(0x41, True, False, editing=True, **kw))
        self.assertFalse(keys.observe(0x2C, True, False, **kw))
        self.assertFalse(keys.observe(0x4E, True, False, alt=True, **kw))
        late = EventKeyGuard()
        self.assertFalse(late.observe(0x0D, True, False, name_row=True, now=10.0, **kw))
        self.assertFalse(late.observe(0x41, True, False, name_row=True, now=10.5, **kw))
        self.assertTrue(late.observe(0x42, True, False, now=12.0, **kw))

    def test_widgets_are_patched_and_wired_to_the_root(self):
        for relative in event_names.WIDGETS:
            source = (GAME/'game'/relative).read_text(encoding='utf-8-sig')
            patched = event_names.adapt(source, relative, SESSION)
            self.assertEqual(patched.count('focus_on_visible = yes'), 1, relative)
            self.assertEqual(len(parse(patched).children), len(parse(source).children))
            self.assertIn('shortcut = close_window', patched)
            self.assertIn('aac_nm_reg', patched)
        child = event_names.adapt((GAME/'game'/event_names.WIDGETS[0]).read_text(encoding='utf-8-sig'), event_names.WIDGETS[0], SESSION)
        pope = event_names.adapt((GAME/'game'/event_names.WIDGETS[1]).read_text(encoding='utf-8-sig'), event_names.WIDGETS[1], SESSION)
        self.assertEqual(child.count('aac_event_nm_choose_'), 6)
        self.assertEqual(pope.count('aac_event_nm_choose_'), 2)


if __name__ == '__main__':
    unittest.main()
