"""Contratos nuevos, ciclos de GUI y rechazo de estados del fondo."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from build_mod import GAME
from generation_cache import generate
from collection_model import CollectionMessage, CollectionRow, CollectionStore
from control_model import ControlSnapshot
from identity_gui import MAX_MATCHES_PER_EXPRESSION, observer
from identity_model import IdentityObservation, IdentityStore
from protocol import Decoder, END, PREFIX5, PREFIX_WINDOW, Item, Focus
from semantic_gui import CONTROLS, publisher
from setup_identities import IdentityFamily, load_families
from shortcut_diagnostics import transport
from test_gui_diagnostics import GuiEvaluator
from window_navigation import PARENTS, active, controller
from window_state import WindowStack, WindowTransition
from gui_source import parse
from bookmark_accessibility import CollectionSpec, scan
from bookmark_inventory import IdentityExpression
from new_game import BOOKMARKS, protect_bookmarks
from tutorial import adapt_tutorial
from setup_windows import adapt_bookmarks

SESSION = 'foundations-test'
CONTRACTS = {c.identity: c.contract() for c in CONTROLS}


def decoder() -> Decoder:
    return Decoder(SESSION, {}, controls=CONTRACTS, windows=PARENTS)


def checkbox(**changes: str) -> bytes:
    fields = dict(session=SESSION, window='bookmarks', gen='gg', rev='rr',
        identity='aac_control_bookmarks_ironman', section='options', role='checkbox',
        visible='yes', enabled='yes', checked='no', selected='na', busy='no', actions='',
        text='Modo Ironman|AAC_VALUE||AAC_DESCRIPTION|Estado real.\n\nOtro párrafo | íntegro.')
    fields.update(changes)
    return PREFIX5 + '|'.join(fields.values()).encode() + END


class SemanticTests(unittest.TestCase):
    def test_all_fragment_boundaries_preserve_states_and_text(self):
        wire = checkbox()
        for split in range(len(wire) + 1):
            d = decoder()
            result = d.feed(wire[:split]) + d.feed(wire[split:])
            self.assertFalse(d.errors)
            self.assertEqual(len(result), 1)
            self.assertIsInstance(result[0], ControlSnapshot)
            self.assertFalse(result[0].state.checked)
            self.assertIn('párrafo | íntegro', result[0].description)

    def test_invalid_states_actions_and_contracts_rejected(self):
        for changes in ({'checked': 'na'}, {'role': 'button'}, {'actions': 'apply'},
                        {'window': 'rules'}, {'visible': 'no'}, {'enabled': 'perhaps'},
                        {'gen': ''}, {'text': '[Unknown.GetState]|AAC_VALUE||AAC_DESCRIPTION|'}):
            with self.subTest(changes=changes):
                d = decoder()
                self.assertEqual(d.feed(checkbox(**changes)), [])
                self.assertEqual(len(d.errors), 1)

    def test_wrong_session_and_oversized_complete_frame_rejected(self):
        d = decoder()
        self.assertEqual(d.feed(checkbox(session='old')), [])
        self.assertFalse(d.errors)
        self.assertEqual(d.feed(checkbox(text='x'*17000+'|AAC_VALUE||AAC_DESCRIPTION|')), [])
        self.assertTrue(d.errors)

    def test_speech_uses_observed_checkbox_and_value(self):
        item = Item(SESSION, 'bookmarks', 2, 2, 'ironman', 'ironman', 'options', True,
                    'Ironman', 'Estado del motor', 'checkbox', checked=False)
        self.assertIn('Desactivado', item.speech)
        self.assertIn('Activado', replace(item, checked=True).speech)
        self.assertIn('Difícil', replace(item, role='adjustable', checked=None, value='Difícil').speech)
        self.assertTrue(Focus().accept(item))

    def test_text_dlc_speech_includes_observed_status_before_description(self):
        item = Item(SESSION, 'dlc', 3, 46, 'aac_dlc_dlc_012', 'aac_dlc_dlc_012',
                    'dlc', True, 'North African Attire', 'DLC 30 de 30. Descripción.',
                    'text', value='No habilitado')
        self.assertEqual(item.speech, 'North African Attire. No habilitado. DLC 30 de 30. Descripción.')
        active = replace(item, name='Roads to Power', value='Habilitado')
        self.assertIn('Roads to Power. Habilitado.', active.speech)
        self.assertNotIn('No disponible', item.speech)

    def test_plain_text_without_value_preserves_speech(self):
        item = Item(SESSION, 'dlc', 3, 1, 'summary', 'summary', 'dlc', True,
                    'Lista de DLC', 'Ayuda de navegación.', 'text')
        self.assertEqual(item.speech, 'Lista de DLC. Ayuda de navegación.')

    def test_generated_publisher_observes_state_change_without_navigation(self):
        control = next(c for c in CONTROLS if c.key == 'ironman')
        block = next(b for b in parse(publisher(control, SESSION)).descendants() if b.kind == 'state')
        engine = GuiEvaluator()
        engine.environment.update(IsIronmanEnabled=False, HasGameStartedForTheFirstTime=False,
                                  Localize=lambda key: 'Ironman')
        engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
        engine.values.update(aac_bookmarks_active='yes', aac_window='bookmarks',
            aac_bookmarks_focus='options', aac_options_focus='ironman', aac_generation='gg', aac_revision='r')
        engine.run(block)
        command = engine.values['aac_bm_pending']
        self.assertFalse(decoder().feed(('Running console command: '+command).encode())[0].state.checked)
        engine.values['aac_bm_pending'] = ''
        engine.run(block)
        self.assertEqual(engine.values['aac_bm_pending'], '')
        engine.environment['IsIronmanEnabled'] = True
        engine.run(block)
        result = decoder().feed(('Running console command: '+engine.values['aac_bm_pending']).encode())[0]
        self.assertTrue(result.state.checked)
        self.assertEqual(result.revision, 3)
        # El modal aparece antes de actualizar aac_window: tampoco se publica el fondo.
        engine.values.update(aac_visible_rules='yes', aac_bm_pending='')
        engine.environment['IsIronmanEnabled'] = False
        engine.run(block)
        self.assertEqual(engine.values['aac_bm_pending'], '')


class WindowTests(unittest.TestCase):
    def test_nested_modal_pop_retains_parent_identity(self):
        stack = WindowStack(SESSION, PARENTS)
        for gen, path, identity in ((1, ('bookmarks',), 'options'),
                                   (2, ('bookmarks', 'rules'), 'preset_button'),
                                   (3, ('bookmarks', 'rules', 'rules_preset'), 'name')):
            self.assertTrue(stack.apply(WindowTransition(SESSION, gen, 1, path)))
            stack.remember(identity)
        self.assertFalse(stack.accepts(SESSION, 'bookmarks', 999, 1))
        self.assertFalse(stack.accepts(SESSION, 'rules_preset', 2, 999))
        self.assertTrue(stack.apply(WindowTransition(SESSION, 4, 1, ('bookmarks', 'rules'))))
        self.assertEqual(stack.focus[('bookmarks', 'rules')], 'preset_button')
        self.assertNotIn(('bookmarks', 'rules', 'rules_preset'), stack.focus)
        self.assertFalse(stack.apply(WindowTransition(SESSION, 3, 99, ('bookmarks',))))
        self.assertFalse(stack.apply(WindowTransition('old', 5, 1, ('bookmarks',))))

    def test_window_decoder_fragmentation_and_invalid_hierarchy(self):
        wire = PREFIX_WINDOW + f'{SESSION}|gg|r|bookmarks>rules>rules_preset'.encode() + END
        for split in range(len(wire) + 1):
            d = decoder()
            result = d.feed(wire[:split]) + d.feed(wire[split:])
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0].path[-1], 'rules_preset')
        d = decoder()
        self.assertEqual(d.feed(wire.replace(b'bookmarks>rules>', b'bookmarks>dlc>')), [])
        self.assertTrue(d.errors)

    def test_generated_controller_rechecks_modal_and_restores_focus(self):
        blocks = {b.get('name'): b for b in parse(controller(SESSION)).descendants() if b.get('name')}
        engine = GuiEvaluator()
        engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
        engine.values.update(aac_bookmarks_active='yes', aac_window='bookmarks', aac_generation='g',
                             aac_revision='rr', aac_bookmarks_focus='characters', aac_bm_pending='old')
        engine.values['aac_visible_rules'] = 'yes'
        state = next(
            b for b in blocks['aac_window_observer_rules'].children if b.kind == 'state')
        engine.run(state)
        self.assertEqual(engine.values['aac_window'], 'rules')
        self.assertEqual(engine.values['aac_bookmarks_focus'], 'characters')
        self.assertEqual(engine.values['aac_bm_pending'], '')
        transition = decoder().feed(('Running console command: '+engine.values['aac_window_pending']).encode())[0]
        self.assertEqual(transition.path, ('bookmarks', 'rules'))
        engine.values['aac_window_pending'] = ''
        engine.values['aac_visible_rules'] = ''
        engine.run(next(b for b in blocks['aac_enter_bookmarks'].children if b.kind == 'state'))
        self.assertEqual(engine.values['aac_window'], 'bookmarks')
        self.assertEqual(engine.values['aac_bookmarks_focus'], 'characters')
        # Un callback de entrada al modal que terminó tarde no vuelve a apropiarse del foco.
        engine.run(state)
        self.assertEqual(engine.values['aac_window'], 'bookmarks')

    def test_bookmarks_initializes_without_observer_show_and_reopens(self):
        source = adapt_bookmarks(adapt_tutorial(protect_bookmarks(
            (GAME / BOOKMARKS).read_text(encoding='utf-8-sig')), SESSION, '', collections=True), SESSION)
        root = next(b for b in parse(source).children if b.get('name') == 'frontend_bookmarks')
        states = {b.get('name'): b for b in root.descendants()
                  if b.kind == 'state' and (b.get('name') or '').startswith('aac_initialize_')}
        show = next(b for b in root.children if b.get('name') == '_show')
        hide = next(b for b in root.children if b.get('name') == '_hide')
        for tutorial in (False, True):
            with self.subTest(tutorial=tutorial):
                engine = GuiEvaluator()
                engine.environment['GameSetup'].ShouldShowTutorialPrompt = tutorial
                engine.environment['PdxGuiTriggerAllAnimations'] = lambda name: engine.run(states[name]) if name in states else None
                engine.values.update(aac_generation='g', aac_window='', aac_bookmarks_focus='')
                window = 'tutorial' if tutorial else 'bookmarks'
                initial = 'title' if tutorial else 'summary'
                state = states['aac_initialize_' + window]
                self.assertEqual(state.get('trigger_on_create'), 'yes')
                # Creación temprana antes de activar la pantalla: no mutar.
                engine.run(state)
                self.assertEqual(engine.values['aac_window'], '')
                # Reproduce el fallo: ningún _show de los observadores se ejecuta.
                for _ in range(2):
                    engine.run(show, 'on_start')
                    engine.run(show)
                    self.assertEqual(engine.values['aac_window'], window)
                    self.assertEqual(engine.values['aac_' + window + '_focus'], initial)
                    transition = decoder().feed(('Running console command: ' + engine.values['aac_window_pending']).encode())[0]
                    self.assertEqual(transition.path[-1], window)
                    generation = engine.values['aac_generation']
                    pending = engine.values['aac_window_pending']
                    engine.run(state)
                    self.assertEqual(engine.values['aac_generation'], generation)
                    self.assertEqual(engine.values['aac_window_pending'], pending)
                    engine.run(hide, 'on_start')
                    engine.run(state)
                    self.assertEqual(engine.values['aac_generation'], generation)

    def test_modal_gate_needs_no_gamesetup_context(self):
        engine = GuiEvaluator()
        del engine.environment['GameSetup']
        engine.values.update(aac_bookmarks_active='yes', aac_visible_rules='yes', aac_window='rules')
        self.assertTrue(eval(active('rules'), {'__builtins__': {}}, engine.environment))
        engine.values['aac_visible_rules_preset'] = 'yes'
        self.assertFalse(eval(active('rules'), {'__builtins__': {}}, engine.environment))

    def test_window_transition_preempts_voice_collection_and_diagnostics(self):
        tree = parse(transport(collections=True, windows=True))
        emitter = next(b for b in tree.descendants() if b.get('name') == 'aac_single_emitter')
        state = next(b for b in emitter.children if b.kind == 'state')
        engine = GuiEvaluator()
        engine.values.update(aac_active='yes', aac_window_pending='window', aac_pending='voice',
            aac_collection_pending='collection', aac_identity_pending='identity',
            aac_diag_cursor='tutorial_close', aac_diag_out_tutorial_close='diagnostic')
        engine.run(state)
        self.assertEqual(engine.commands, ['window'])
        self.assertEqual(engine.values['aac_window_pending'], '')
        self.assertEqual(engine.values['aac_collection_pending'], 'collection')


class IdentityTests(unittest.TestCase):
    def test_engine_restores_identity_after_reorder_not_old_slot(self):
        spec = CollectionSpec('characters', 'Rows', "'ctx'",
            IdentityExpression('Row.identity', "'known'", "'(bool)yes'"),
            'Row.name', "'(bool)yes'", "'(bool)no'", 'native', 2)
        blocks = {b.get('name'): b for b in parse(scan(SESSION, spec, ('[NOP]',), ())).descendants() if b.get('name')}
        engine = GuiEvaluator()
        engine.environment.update(Rows=[1,2], IntToString=str, GetDataModelSize=len,
            Add_int32=lambda a,b:a+int(b.removeprefix('(int32)')),
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0), Row=SimpleNamespace(),
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)
        engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
        engine.values.update(aac_bookmarks_active='yes', aac_window='bookmarks',
            aac_bookmarks_focus='characters', aac_generation='gg', aac_revision='r',
            aac_saved_focus_characters='b', aac_col_pos_characters_2='p1')
        engine.run(blocks['aac_collection_request_characters'])
        for index, identity in enumerate(('b', 'a')):
            engine.values['aac_collection_pending'] = ''
            engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
            engine.environment['Row'] = SimpleNamespace(identity=identity, name=identity)
            engine.run(blocks['aac_collection_row_characters'])
        engine.values['aac_collection_pending'] = ''
        engine.run(blocks['aac_collection_complete_characters'])
        self.assertEqual(engine.values['aac_col_focus_identity'], 'b')
        self.assertEqual(engine.values['aac_col_pos_characters_2'], 'p0')

    def test_native_inventory_keys_and_ambiguous_matches(self):
        families = load_families(GAME)
        self.assertIn('difficulty', dict(families[0].candidates))
        self.assertIn('dlc_001', dict(families[1].candidates))
        family = IdentityFamily('rules', 'rules', 'Rows', 'row', (('a', 'a'), ('b', 'b')), 'native')
        expression = family.expression()
        for row, a, b, status in ((1, 1, 2, 'known'), (3, 1, 2, 'unknown'), (1, 1, 1, 'ambiguous')):
            def integer(value):
                return int(value.removeprefix('(int32)')) if isinstance(value, str) else value
            env = dict(row=row, a=a, b=b, ObjectsEqual=lambda a,b:a==b,
                       Select_int32=lambda c,a,b:integer(a if c else b),
                       Select_CString=lambda c,a,b:a if c else b,
                       Add_int32=lambda a,b:integer(a)+integer(b),
                       EqualTo_int32=lambda a,b:integer(a)==integer(b))
            self.assertEqual(eval(expression.status, {'__builtins__': {}}, env), status)
            if status != 'known':
                self.assertEqual(eval(expression.value, {'__builtins__': {}}, env), 'unknown')

    def test_identity_validation_rejects_incomplete_duplicate_and_stale(self):
        contract = {'rules': dict(window='rules', identities=['a', 'b'])}
        for identities, valid in ((('a', 'b'), True), (('a',), False), (('a', 'a'), False), (('x', 'b'), False)):
            store = IdentityStore(SESSION, contract)
            begin = IdentityObservation(SESSION, 'rules', 2, 'rules', 'begin', 2)
            store.accept(begin)
            self.assertIsNone(store.accept(replace(begin, generation=1, kind='end')))
            for index, identity in enumerate(identities):
                store.accept(replace(begin, kind='row', index=index, identity=identity, status='known'))
            result = store.accept(replace(begin, kind='end'))
            self.assertEqual(result['valid'], valid)
            self.assertFalse(result['activation_enabled'])

    def test_identity_timeout_and_duplicate_begin_do_not_revalidate(self):
        store = IdentityStore(SESSION, {'rules': dict(window='rules', identities=['a'])})
        begin = IdentityObservation(SESSION, 'rules', 2, 'rules', 'begin', 1)
        store.accept(begin)
        first = store.pending
        store.accept(begin)
        self.assertIs(store.pending, first)
        self.assertFalse(store.expire(first.started + 61)['valid'])
        self.assertIsNone(store.accept(replace(begin, kind='end')))

    def test_generated_identity_frames_validate_only_after_complete_inventory(self):
        family = IdentityFamily('dlcs', 'dlc', 'Rows', 'row', (('a', 'a'), ('b', 'b')), 'native')
        blocks = {b.get('name'): b for b in parse(observer(family, SESSION)).descendants() if b.get('name')}
        engine = GuiEvaluator()
        def integer(value):
            return int(value.removeprefix('(int32)')) if isinstance(value, str) else value
        engine.environment.update(Rows=[1, 2], row=1, a=1, b=2, GetDataModelSize=len, IntToString=str,
            ObjectsEqual=lambda a,b:a==b, Select_int32=lambda c,a,b:integer(a if c else b),
            Add_int32=lambda a,b:integer(a)+integer(b), EqualTo_int32=lambda a,b:integer(a)==integer(b),
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0))
        engine.values.update(aac_bookmarks_active='yes', show_dlc_list='yes', aac_window='dlc', aac_generation='gg')
        d = Decoder(SESSION, {}, identity_families={'dlcs': family.contract()})
        store = IdentityStore(SESSION, {'dlcs': family.contract()})
        def consume():
            messages = d.feed(('Running console command: '+engine.values['aac_identity_pending']).encode())
            self.assertFalse(d.errors)
            self.assertEqual(len(messages), 1)
            engine.values['aac_identity_pending'] = ''
            return store.accept(messages[0])
        engine.run(blocks['aac_identity_begin_dlcs'])
        self.assertIsNone(consume())
        for index, row in enumerate((1, 2)):
            engine.environment['row'] = row
            engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
            engine.run(blocks['aac_identity_row_dlcs'])
            self.assertIsNone(consume())
            self.assertFalse(store.validated)
        engine.run(blocks['aac_identity_end_dlcs'])
        self.assertTrue(consume()['valid'])
        engine.environment['Rows'] = [1]
        engine.run(blocks['aac_identity_error_dlcs'])
        self.assertFalse(consume()['valid'])
        self.assertFalse(store.validated)

    def test_large_identity_family_is_evaluated_in_bounded_chunks(self):
        candidates = tuple((f'rule_{index}', f'rule_{index}') for index in range(81))
        family = IdentityFamily('rules', 'rules', 'Rows', 'row', candidates, 'native')
        tree = parse(observer(family, SESSION))
        names = [b.get('name') for b in tree.descendants()]
        expected_chunks = (len(candidates) + MAX_MATCHES_PER_EXPRESSION - 1) // MAX_MATCHES_PER_EXPRESSION
        self.assertEqual(sum(name.startswith('aac_identity_match_rules_') for name in names if name),
                         expected_chunks)
        self.assertIn('aac_identity_emit_rules', names)
        for block in tree.descendants():
            if (block.get('name') or '').startswith('aac_identity_match_rules_'):
                source = '\n'.join(prop.value for prop in block.properties)
                self.assertLessEqual(source.count('ObjectsEqual('), MAX_MATCHES_PER_EXPRESSION * 8)

    def test_generic_collection_preserves_identity_across_modal(self):
        store = CollectionStore(SESSION, {'rules': dict(window='rules', label='Reglas', contexts=['rules'],
            identities=['difficulty'], source='game/gui/game_rules.gui', instruction='Lectura')})
        begin = CollectionMessage(SESSION, 'rules', 2, 1, 'rules', 'rules', 'begin', 'stay', 1)
        store.accept(begin)
        store.accept(replace(begin, kind='row', row=CollectionRow('difficulty', 0, True, False, True, 'known', 'Dificultad')))
        self.assertEqual(store.accept(replace(begin, kind='end')).identity, 'difficulty')
        store.observe(SESSION, 'rules_preset', 3, 1)
        self.assertEqual(store.positions[('rules', 'rules')][0], 'difficulty')
        self.assertIsNone(store.accept(replace(begin, kind='end')))

    def test_rules_vector_context_and_full_inventory(self):
        # Contrato exportado por CK3: GetSelectedCategoryIndex -> CVector2i.
        # str() aceptaba cualquier objeto y ocultaba el error de IntToString.
        family = load_families(GAME)[0]
        blocks = {b.get('name'): b for b in parse(observer(family, SESSION)).descendants() if b.get('name')}
        engine = GuiEvaluator()
        rules = [object() for _ in family.candidates]
        named = dict(zip((key for key, _ in family.candidates), rules))
        def integer(value):
            if isinstance(value, str):
                return int(value.removeprefix('(int32)'))
            if type(value) is not int:
                raise TypeError('IntToString requiere int32; recibido CVector2i')
            return value
        game_rules = SimpleNamespace(GetVisibleSettings=rules, GetSelectedCategoryIndex=(0, 0),
            AccessNamedGameRule=lambda key: SimpleNamespace(GetRule=SimpleNamespace(Self=named[key])))
        engine.environment.update(JominiGameRules=game_rules,
            GuiGameRule=SimpleNamespace(GetRule=SimpleNamespace(Self=rules[0])),
            GetDataModelSize=len, IntToString=lambda value: str(integer(value)),
            GetString_CVector2i=lambda value: f'{value[0]},{value[1]}',
            ObjectsEqual=lambda a,b:a is b, Select_int32=lambda c,a,b:integer(a if c else b),
            Add_int32=lambda a,b:integer(a)+integer(b), EqualTo_int32=lambda a,b:integer(a)==integer(b),
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0))
        engine.values.update(aac_bookmarks_active='yes', aac_visible_rules='yes', aac_window='rules', aac_generation='gg')
        d = Decoder(SESSION, {}, identity_families={'rules': family.contract()})
        store = IdentityStore(SESSION, {'rules': family.contract()})
        def consume():
            frames = d.feed(('Running console command: '+engine.values['aac_identity_pending']).encode())
            self.assertFalse(d.errors)
            self.assertEqual(len(frames), 1)
            engine.values['aac_identity_pending'] = ''
            return store.accept(frames[0])
        # Reproduce la conversión incorrecta anterior con el tipo real.
        with self.assertRaises(TypeError):
            eval('IntToString(JominiGameRules.GetSelectedCategoryIndex)', {'__builtins__': {}}, engine.environment)
        engine.run(blocks['aac_identity_begin_rules'])
        consume()
        self.assertEqual(engine.values['aac_identity_context'], '0,0')
        matches = [b for name,b in blocks.items() if name.startswith('aac_identity_match_rules_')]
        for index, rule in enumerate(rules):
            engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
            engine.environment['GuiGameRule'].GetRule.Self = rule
            engine.run(blocks['aac_identity_row_rules'])
            for block in matches:
                engine.run(block)
            engine.run(blocks['aac_identity_emit_rules'])
            consume()
        engine.run(blocks['aac_identity_end_rules'])
        self.assertTrue(consume()['valid'])
        self.assertEqual(len(store.validated[(2, 'rules')]), len(rules))
        # Cambiar solo el segundo eje, sin cambiar el número de filas, invalida.
        game_rules.GetSelectedCategoryIndex = (0, 1)
        engine.run(blocks['aac_identity_error_rules'])
        self.assertFalse(consume()['valid'])
        self.assertFalse(store.validated)

    def test_closing_rules_reports_partial_inventory(self):
        store = IdentityStore(SESSION, {'rules': dict(window='rules', identities=['a'])})
        store.accept(IdentityObservation(SESSION, 'rules', 2, 'rules', 'begin', 1))
        result = store.cancel('Cambio de ventana')
        self.assertFalse(result['valid'])
        self.assertEqual(result['received_count'], 0)
        self.assertIsNone(store.pending)
        self.assertIsNone(store.cancel('Cambio de ventana'))


class GeneratedSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = TemporaryDirectory()
        cls.output = Path(cls.directory.name)
        cls.manifest = generate(GAME, cls.output, str(uuid.uuid4()), False)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_native_modal_callbacks_preserved_and_new_shortcuts_fixed(self):
        for filename in ('game_rules.gui', 'window_dlc_info.gui'):
            native = parse((GAME/'game/gui'/filename).read_text(encoding='utf-8-sig'))
            generated = parse((self.output/'gui'/filename).read_text(encoding='utf-8-sig'))
            callbacks = [p.value for b in generated.descendants() for p in b.properties if p.key == 'onclick']
            for b in native.descendants():
                for p in b.properties:
                    if p.key == 'onclick':
                        self.assertIn(p.value, callbacks)
            for b in generated.descendants():
                for p in b.properties:
                    if p.key == 'shortcut' and p.value in ('confirm', 'close_window'):
                        if (b.get('name') or '').startswith('aac_native_fallback_'):
                            engine = GuiEvaluator()
                            gate = b.get('enabled')[1:-1]
                            self.assertTrue(eval(gate, {'__builtins__': {}}, engine.environment))
                            for owner in ('aac_bookmarks_active', 'aac_lobby_active'):
                                engine.values.clear()
                                engine.values[owner] = 'yes'
                                blocked = owner == 'aac_bookmarks_active' or b.get('name').startswith('aac_native_fallback_rules_')
                                self.assertEqual(bool(eval(gate, {'__builtins__': {}}, engine.environment)), not blocked)
                        else:
                            self.assertTrue((b.get('name') or '').startswith('aac_semantic_'))
                            self.assertIn('aac_window', b.get('enabled'))

    def test_new_contracts_and_identity_producers_are_packaged(self):
        self.assertEqual(self.manifest['windows'], PARENTS)
        self.assertEqual({key: self.manifest['semantic_controls'][key] for key in CONTRACTS}, CONTRACTS)
        self.assertEqual(len([key for key in self.manifest['semantic_controls'] if key.startswith('aac_rule_')]), 86)
        for filename, expected in (('frontend_bookmarks.gui', 'aac_identity_dlcs'), ('game_rules.gui', 'aac_identity_rules')):
            source = (self.output/'gui'/filename).read_text(encoding='utf-8-sig')
            self.assertIn(expected, source)
        self.assertFalse(self.manifest['identity_families']['rules']['activation'])
