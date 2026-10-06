"""Ctrl+Intro: requisitos nativos, falta de selección, duplicados y modales."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from campaign_start import build, context, adapt_bookmarks, adapt_lobby, adapt_types, finish_surface
from control_model import parse_control
from gui_source import parse
from lobby_accessibility import adapt_types as protect_types, adapt_lobby as base_lobby
from new_game import protect_bookmarks
from semantic_gui import SemanticControl, publisher
from tutorial import Reading, publisher as reading_publisher
from test_gui_diagnostics import GuiEvaluator
from test_geography import fixture
from test_rules_accessibility import NativeActions


class StartActions(NativeActions):
    def __getattribute__(self, name):
        member = super().__getattribute__(name)
        return member() if name in ('Ready', 'StartGame') else member


class StartTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.calls = []
        self.views = set()
        self.selected = True
        self.allowed = True
        self.character = SimpleNamespace(GetPlayable='rodrigo', IsRuler=True)
        lobby = StartActions(HasSelectedPlayable=True,
            CanControl=lambda character: self.allowed,
            GetControlToolTip=lambda character: 'Falta un requisito nativo.',
            Control=lambda character: self.calls.append(('control', character)),
            Ready=lambda: self.calls.append(('ready',)))
        self.e.environment.update(LobbyView=lobby, Character=self.character,
            IsCtrlDown=True, IsAltDown=False, IsShiftDown=False,
            HasGameStartedForTheFirstTime=False, IsPauseMenuShown=False, IsPreparationLobby=False,
            IsGameViewOpen=lambda key: key in self.views, NOP=None,
            CloseGameView=lambda key: self.calls.append(('close', key)),
            PdxGuiWidget=SimpleNamespace(AccessParent=SimpleNamespace(TriggerAnimation=self.trigger)))
        self.e.values.update(aac_lobby_session='s', aac_lobby_active='yes', aac_window='geography',
            aac_generation='gg', aac_revision='r', aac_bm_transport_pulse='yes')
        native = (GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig')
        button = next(b for b in parse(native).descendants() if any(p.value == '[LobbyView.Ready]' for p in b.properties))
        actions = tuple(p.value for p in button.properties if p.key == 'onclick')
        source, self.contracts = build('s', 'geography', 'LobbyView.HasSelectedPlayable',
            'And(Not(IsPreparationLobby), ' + button.get('enabled')[1:-1] + ')',
            button.get('tooltip')[1:-1], actions, 'game/gui/multiplayer_types.gui')
        self.blocks = {b.get('name'): b for b in parse(source).descendants() if b.get('name')}

    def trigger(self, name):
        self.e.run(self.blocks[name], 'on_start')

    def enabled(self, kind):
        return eval(self.blocks['aac_start_geography_' + kind].get('enabled')[1:-1],
                    {'__builtins__': {}}, self.e.environment)

    def request(self, kind):
        self.e.run(self.blocks['aac_start_geography_' + kind], 'onclick')

    def announcement(self):
        voice = self.blocks['aac_control_geography_start_status_publisher']
        self.e.run(next(b for b in voice.children if b.kind == 'state'))
        frame = self.e.values['aac_bm_pending'].split('AAC5|')[1].split('|AAC_END|')[0]
        return parse_control(frame.encode(), 's', self.contracts)

    def test_no_selection_announces_without_character_context_or_action(self):
        self.e.environment['LobbyView'].HasSelectedPlayable = False
        del self.e.environment['Character']
        self.assertTrue(self.enabled('missing'))
        self.request('missing')
        self.assertIn('No hay ningún personaje seleccionado', self.announcement().value)
        self.assertEqual(self.calls, [])

    def test_selected_native_action_runs_once_in_original_order(self):
        self.assertTrue(self.enabled('activate'))
        self.request('activate')
        self.assertEqual(self.calls, [('close', 'find_title'), ('control', 'rodrigo'), ('ready',)])
        self.assertFalse(self.enabled('activate'))
        self.request('activate')  # Incluso un callback obsoleto queda rechazado.
        self.e.environment['IsCtrlDown'] = False
        self.e.run(self.blocks['aac_start_geography_release'])
        self.e.environment['IsCtrlDown'] = True
        self.request('activate')
        self.assertEqual(len(self.calls), 3)

    def test_unplayable_selection_reads_native_reason_without_starting(self):
        self.allowed = False
        self.assertTrue(self.enabled('blocked'))
        self.assertFalse(self.enabled('activate'))
        self.request('blocked')
        self.assertIn('Falta un requisito nativo.', self.announcement().value)
        self.assertFalse(self.calls)

    def test_each_callback_revalidates_modality_session_and_input(self):
        for key, value in (('aac_lobby_session', 'old'), ('aac_visible_rules', 'yes'),
            ('aac_visible_rules_preset', 'yes'), ('aac_window_pending', 'transition'),
            ('aac_difficulty_busy', 'yes'), ('aac_lc_request', 'open'),
            ('aac_geo_action', 'enter'), ('aac_window', 'lobby')):
            with self.subTest(key=key):
                self.setUp(); self.e.values[key] = value
                self.assertFalse(self.enabled('activate'))
                self.request('activate'); self.assertFalse(self.calls)
        for key, value in (('GameIsMultiplayer', True), ('HasGameStartedForTheFirstTime', True),
            ('IsPauseMenuShown', True), ('IsCtrlDown', False), ('IsAltDown', True), ('IsShiftDown', True)):
            with self.subTest(key=key):
                self.setUp(); self.e.environment[key] = value
                self.assertFalse(self.enabled('activate'))
                self.request('activate'); self.assertFalse(self.calls)
        for view in ('find_title', 'ruler_designer', 'barbershop'):
            self.setUp(); self.views.add(view)
            self.request('activate'); self.assertFalse(self.calls)

    def test_failed_request_can_be_repeated_after_releasing_chord(self):
        self.e.environment['LobbyView'].HasSelectedPlayable = False
        self.request('missing'); first = self.announcement()
        self.assertFalse(self.enabled('missing'))
        self.e.environment['IsCtrlDown'] = False
        self.e.run(self.blocks['aac_start_geography_release'])
        self.e.environment['IsCtrlDown'] = True
        self.assertTrue(self.enabled('missing'))
        self.request('missing'); second = self.announcement()
        self.assertGreater(second.revision, first.revision)

    def test_notice_is_not_overwritten_and_navigation_clears_it(self):
        self.e.environment['LobbyView'].HasSelectedPlayable = False
        self.request('missing'); self.announcement()
        pending = self.e.values['aac_bm_pending']
        control = SemanticControl('geography', 'holder', 'text', "'Castilla'", 'test')
        other = parse(publisher(control, 's', focus_expression="'(bool)yes'"))
        self.e.run(next(b for b in other.descendants() if b.kind == 'state'))
        self.assertEqual(self.e.values['aac_bm_pending'], pending)
        adapted = finish_surface('button = { name = aac_up shortcut = _up onclick = "[NOP]" }')
        self.e.run(parse(adapted).children[0], 'onclick')
        self.assertEqual(self.e.values['aac_start_notice'], '')

    def test_legacy_summary_cannot_overwrite_start_notice(self):
        self.e.environment['GameSetup'].ShouldShowTutorialPrompt = False
        self.e.values.update(aac_bookmarks_active='yes', aac_window='bookmarks', aac_bookmarks_focus='summary',
                             aac_start_notice='yes', aac_bm_pending='aviso pendiente')
        source = reading_publisher(Reading('bookmarks', 'summary', 'text', "'Resumen'"), 's')
        state = next(b for b in parse(source).descendants() if b.kind == 'state')
        self.e.run(state)
        self.assertEqual(self.e.values['aac_bm_pending'], 'aviso pendiente')


    def test_selection_disappearing_before_activation_never_starts(self):
        self.assertTrue(self.enabled('activate'))
        self.e.environment['LobbyView'].HasSelectedPlayable = False
        self.request('activate')
        self.assertFalse(self.calls)
        self.assertIn('|rejected|', self.e.commands[-1])

    def test_bookmark_missing_blocked_and_native_start(self):
        native = (GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        button = next(b for b in parse(native).descendants() if b.get('name') == 'start_button')
        actions = tuple(p.value for p in button.properties if p.key == 'onclick')
        source, contracts = build('s', 'bookmarks', 'GameSetup.HasSelectedCharacter', 'GameSetup.CanStart',
                                  'GameSetup.PlayTooltip', actions, 'game/gui/frontend_bookmarks.gui')
        self.blocks = {b.get('name'): b for b in parse(source).descendants() if b.get('name')}
        game = StartActions(ShouldShowTutorialPrompt=False, HasSelectedCharacter=False, CanStart=False,
                            PlayTooltip='El escenario no se puede jugar.', StartGame=lambda: self.calls.append(('start',)))
        self.e.environment.update(GameSetup=game, PdxGuiTriggerAllAnimations=lambda name: self.calls.append(('animation', name)))
        self.e.values.update(aac_lobby_active='', aac_bookmarks_active='yes', aac_window='bookmarks', aac_character_session='s')
        self.e.run(self.blocks['aac_start_bookmarks_missing'], 'onclick')
        self.assertIn('No hay ningún personaje', self.e.values['aac_start_message'])
        game.HasSelectedCharacter=True
        self.e.values['aac_start_held']=''
        self.e.run(self.blocks['aac_start_bookmarks_blocked'], 'onclick')
        self.assertIn(game.PlayTooltip, self.e.values['aac_start_message'])
        self.assertFalse(self.calls)
        self.e.values['aac_start_held']=''
        game.CanStart=True
        self.e.run(self.blocks['aac_start_bookmarks_activate'], 'onclick')
        self.assertEqual(self.calls, [('start',), *[('animation', name) for name in (
            'bookmarks_game_start', 'bookmarks_game_start_selected_character',
            'bookmarks_hide_any_character', 'start_game_audio')]])



class IntegrationTests(unittest.TestCase):
    def test_map_receivers_are_inside_geographic_modal(self):
        source = (GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig')
        adapted, _ = base_lobby(source, fixture(), 's')
        adapted, contracts = adapt_lobby(adapted, 's')
        tree = parse(adapted)
        modal = next(b for b in tree.descendants() if b.get('name') == 'aac_geography_window')
        names = {b.get('name') for b in modal.descendants()}
        self.assertIn('aac_start_geography_activate', names)
        self.assertIn('aac_start_lobby_character_activate', names)
        self.assertNotIn('aac_start_lobby_activate', names)
        self.assertEqual(len(contracts), 3)

    def test_frontend_creation_never_queries_uncreated_game_views(self):
        # CK3 evalúa los argumentos de And incluso con el padre aún inactivo.
        # Reproduce el getter que produjo 0xc0000005 en 47b16475.
        def unavailable_view(name):
            raise AssertionError('IsGameViewOpen no existe durante la creación del frontend')
        for window in ('bookmarks', 'character'):
            with self.subTest(window=window):
                engine = GuiEvaluator()
                engine.environment.update(GameSetup=SimpleNamespace(ShouldShowTutorialPrompt=False),
                    HasGameStartedForTheFirstTime=False, IsPauseMenuShown=False,
                    IsGameViewOpen=unavailable_view)
                self.assertFalse(eval(context('s', window), {'__builtins__': {}}, engine.environment))
                self.assertNotIn('IsPauseMenuShown', context('s', window))
                self.assertNotIn('IsGameViewOpen', context('s', window))

    def test_bookmarks_preserve_full_native_start_sequence(self):
        native = (GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        adapted, contracts = adapt_bookmarks(protect_bookmarks(native), 's')
        tree = parse(finish_surface(adapted))
        native_button = next(b for b in tree.descendants() if b.get('name') == 'start_button')
        actions = [p.value for p in native_button.properties if p.key == 'onclick']
        for window in ('bookmarks', 'character'):
            state = next(b for b in tree.descendants() if b.get('name') == f'aac_start_{window}_native')
            self.assertEqual([p.value for p in state.properties if p.key == 'on_start'], actions)
        guard = next(b for b in tree.descendants() if b.get('name') == 'aac_bookmarks_block_confirm')
        self.assertIn('Not(IsCtrlDown)', guard.get('enabled'))
        self.assertEqual(len(contracts), 2)

    def test_map_native_button_restored_without_multiplayer_or_preparation_changes(self):
        native = (GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig')
        protected = protect_types(native)
        adapted, _ = adapt_types(protected, 's')
        before, after = parse(protected), parse(adapted)
        def start(tree, action):
            return next(b for b in tree.descendants() if any(p.value == action for p in b.properties))
        self.assertEqual(start(before, '[LobbyView.Start]').get('enabled'), start(after, '[LobbyView.Start]').get('enabled'))
        self.assertIn('aac_start_busy', start(after, '[LobbyView.Ready]').get('enabled'))
        self.assertEqual([p.value for p in start(before, '[LobbyView.Ready]').properties if p.key == 'onclick'],
                         [p.value for p in start(after, '[LobbyView.Ready]').properties if p.key == 'onclick'])


if __name__ == '__main__':
    unittest.main()
