"""Protocolo, foco y aislamiento contrastados con las filas observadas en CK3."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from collection_model import CollectionMessage, CollectionRow, CollectionStore
from protocol import Decoder, PREFIX3, PREFIX4, END
from gui_source import parse
from build_mod import GAME
from generation_cache import generate

SESSION = 'collections-test'
CONTRACT = {'groups': {'identities': ['group_a', 'group_b'], 'contexts': ['groups'],
                       'source': 'game/gui/frontend_bookmarks.gui:582'},
            'scenarios': {'identities': ['bm_a', 'bm_b', 'bm_hidden'], 'contexts': ['bm_group_1066'],
                          'source': 'game/gui/frontend_bookmarks.gui:708'},
            'characters': {'identities': ['bm_a:d_a', 'bm_b:d_b'], 'contexts': ['bm_a', 'bm_b'],
                           'source': 'game/gui/frontend_bookmarks.gui:193'}}


def frame(kind: str = 'row', **changes: str) -> bytes:
    fields = dict(session=SESSION, window='bookmarks', generation='gg', revision='rr',
                  collection='scenarios', context='bm_group_1066', kind=kind, intent='stay', count='1',
                  identity='bm_a', index='0', visible='yes', selected='yes', enabled='yes', status='known',
                  name='Intriga | y sucesión', description='Primer párrafo.\n\n#bold Segundo | párrafo.#!')
    if kind != 'row':
        for key in ('identity', 'index', 'visible', 'selected', 'enabled', 'status', 'name', 'description'):
            fields[key] = ''
    fields.update(changes)
    values = list(fields.values())
    payload = '|'.join((*values[:15], values[15] + '|AAC_DESCRIPTION|' + values[16]))
    return PREFIX4 + payload.encode('utf-8') + END


class CollectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.model = CollectionStore(SESSION, CONTRACT)

    def deliver(self, names: tuple[str, ...], revision: int, *, intent: str = 'stay', generation: int = 2):
        begin = CollectionMessage(SESSION, 'bookmarks', generation, revision, 'scenarios', 'bm_group_1066', 'begin', intent, len(names))
        self.model.accept(begin)
        for i, name in enumerate(names):
            self.model.accept(replace(begin, kind='row', row=CollectionRow(name, i, True, i == 0, True, 'known', name)))
        return self.model.accept(replace(begin, kind='end'))

    def test_every_utf8_split_and_mixed_stream(self):
        wire = frame('begin') + frame() + frame('end')
        for split in range(len(wire) + 1):
            decoder = Decoder(SESSION, {})
            messages = decoder.feed(wire[:split]) + decoder.feed(wire[split:])
            self.assertEqual(len(messages), 3)
            self.assertEqual(messages[1].row.name, 'Intriga | y sucesión')
            self.assertEqual(messages[1].row.description, 'Primer párrafo.\n\nSegundo | párrafo.')
            self.assertFalse(decoder.errors)

    def test_sessions_invalid_and_hidden_text(self):
        decoder = Decoder(SESSION, {})
        self.assertEqual(decoder.feed(frame(session='old')), [])
        for changes in ({'name': '[Unresolved]'}, {'description': '[Unresolved]'}, {'visible': 'no'},
                        {'index': '3'}, {'kind': 'move'}, {'count': '999999'}):
            self.assertEqual(decoder.feed(frame(**changes)), [])
        self.assertEqual(len(decoder.errors), 6)

    def test_aac3_rows_remain_compatible_without_description(self):
        fields = (SESSION, 'bookmarks', 'gg', 'rr', 'scenarios', 'bm_group_1066', 'row', 'stay',
                  '1', 'bm_a', '0', 'yes', 'yes', 'yes', 'known', 'Escenario anterior')
        decoder = Decoder(SESSION, {})
        messages = decoder.feed(PREFIX3 + '|'.join(fields).encode('utf-8') + END)
        self.assertEqual(messages[0].row.description, '')
        self.assertFalse(decoder.errors)

    def test_engine_formatting_preserves_paragraphs_and_rejects_unknown_controls(self):
        # Formato observado en debug.log, sesión d8653aff, Espadas de la fe.
        description = 'Su guerra santa les ganó el reino de Jerusalén.\n\n\x15bold Esta es la era de las cruzadas.\x15!'
        decoder = Decoder(SESSION, {})
        rows = decoder.feed(frame(description=description))
        self.assertFalse(decoder.errors)
        self.assertEqual(rows[0].row.description,
                         'Su guerra santa les ganó el reino de Jerusalén.\n\nEsta es la era de las cruzadas.')
        for invalid in ('Texto\x01oculto', '\x15unknown texto\x15!', '[GetUnresolved]', '$unresolved$'):
            self.assertFalse(decoder.feed(frame(description=invalid)))
        self.assertEqual(len(decoder.errors), 4)

    def test_observed_story_content_icon_and_evaluated_links_keep_meaning(self):
        # Prefijo real de Temüjin en la sesión d8653aff, sin el relato del juego.
        description = ('\x15E; \x15TOOLTIP:GAME_CONCEPT,story_content_temujin '
                       '\x16story_content_icon!\x15!\x15! '
                       '\x15E; \x15TOOLTIP:GAME_CONCEPT,story_content_temujin '
                       '\x15font:TitleFont \x15size:15 Disponible contenido especial de historia'
                       '\x15!\x15!\x15!\x15!\x15!\nPrimer párrafo.\n\n'
                       '\x15bold Segundo \x15EMP párrafo\x15!.\x15!')
        decoder = Decoder(SESSION, {})
        rows = decoder.feed(frame(description=description))
        self.assertFalse(decoder.errors)
        self.assertEqual(rows[0].row.description,
            'Contenido especial de historia. Disponible contenido especial de historia\n'
            'Primer párrafo.\n\nSegundo párrafo.')
        self.assertFalse(decoder.feed(frame(description='\x16unknown_icon!')))
        self.assertTrue(decoder.errors)

    def test_focused_row_announces_complete_description_after_state(self):
        begin = CollectionMessage(SESSION, 'bookmarks', 2, 1, 'scenarios', 'bm_group_1066',
                                  'begin', 'stay', 1)
        self.model.accept(begin)
        self.model.accept(replace(begin, kind='row', row=CollectionRow(
            'bm_a', 0, True, True, True, 'known', 'La ira del norte',
            'Primer párrafo.\n\nSegundo párrafo.')))
        view = self.model.accept(replace(begin, kind='end'))
        self.assertIn('Pulsa Intro para seleccionar.\n\nPrimer párrafo.\n\nSegundo párrafo.',
                      view.description)

    def test_navigation_reorder_and_generation_preserve_identity(self):
        self.assertEqual(self.deliver(('bm_a', 'bm_b'), 1).identity, 'bm_a')
        self.assertEqual(self.deliver(('bm_a', 'bm_b'), 2, intent='down').identity, 'bm_b')
        self.assertEqual(self.deliver(('bm_b', 'bm_a'), 3).identity, 'bm_b')
        self.assertEqual(self.deliver(('bm_a', 'bm_b'), 1, generation=3).identity, 'bm_b')
        result = self.deliver(('bm_a',), 2, generation=3)
        self.assertEqual(result.identity, 'bm_a')
        self.assertIn('desapareció', result.description)

    def test_duplicate_unknown_and_ambiguous_fail_closed(self):
        self.assertEqual(self.deliver(('bm_a', 'bm_a'), 1).state, 'error')
        self.assertEqual(self.deliver(('unknown',), 2).state, 'error')
        begin = CollectionMessage(SESSION, 'bookmarks', 2, 3, 'scenarios', 'bm_group_1066', 'begin', 'stay', 1)
        self.model.accept(begin)
        self.model.accept(replace(begin, kind='row', row=CollectionRow('bm_a', 0, True, False, False, 'ambiguous', 'A')))
        self.assertEqual(self.model.accept(replace(begin, kind='end')).state, 'error')

    def test_empty_partial_stale_and_window_change(self):
        self.assertEqual(self.deliver((), 1).state, 'empty')
        begin = CollectionMessage(SESSION, 'bookmarks', 2, 2, 'scenarios', 'bm_group_1066', 'begin', 'stay', 1)
        self.model.accept(begin)
        self.assertEqual(self.model.accept(replace(begin, kind='end')).state, 'error')
        self.assertIsNone(self.model.accept(begin))
        self.model.accept(replace(begin, revision=3))
        self.model.observe(SESSION, 'tutorial', 3, 1)
        self.assertIsNone(self.model.accept(replace(begin, revision=3, kind='end')))
        self.assertFalse(self.model.collections)

    def test_timeout_and_other_session_do_not_replace_focus(self):
        begin = CollectionMessage(SESSION, 'bookmarks', 2, 1, 'scenarios', 'bm_group_1066', 'begin', 'stay', 1)
        self.model.accept(begin)
        self.assertIsNone(self.model.accept(replace(begin, session='another', revision=99)))
        self.assertEqual(self.model.expire(self.model.transaction.started + 13).state, 'error')
        self.assertIsNone(self.model.accept(replace(begin, kind='end')))

    def test_character_from_previous_scenario_is_rejected(self):
        begin = CollectionMessage(SESSION, 'bookmarks', 2, 1, 'characters', 'bm_b', 'begin', 'stay', 1)
        self.model.accept(begin)
        self.model.accept(replace(begin, kind='row', row=CollectionRow('bm_a:d_a', 0, True, False, True, 'known', 'A')))
        self.assertEqual(self.model.accept(replace(begin, kind='end')).state, 'error')

    def test_native_selection_change_invalidates_only_dependent_positions(self):
        def groups(revision: int, selected: str) -> None:
            begin = CollectionMessage(SESSION, 'bookmarks', 2, revision, 'groups', 'groups',
                                      'begin', 'stay', 2)
            self.model.accept(begin)
            for index, identity in enumerate(('group_a', 'group_b')):
                self.model.accept(replace(begin, kind='row', row=CollectionRow(
                    identity, index, True, identity == selected, True, 'known', identity)))
            self.assertEqual(self.model.accept(replace(begin, kind='end')).state, 'complete')

        groups(1, 'group_a')
        self.model.positions = {('groups', 'groups'): ('group_a', 0),
                                ('scenarios', 'group_a'): ('bm_b', 1),
                                ('characters', 'bm_b'): ('bm_b:d_b', 0)}
        groups(2, 'group_a')
        self.assertIn(('scenarios', 'group_a'), self.model.positions)
        groups(3, 'group_b')
        self.assertEqual(self.model.positions, {('groups', 'groups'): ('group_a', 0)})

    def test_hidden_rows_do_not_count_as_navigation_destinations(self):
        decoder = Decoder(SESSION, {})
        wire = (frame('begin', count='2') + frame(count='2') +
                frame(count='2', identity='bm_hidden', index='1', visible='no', enabled='no',
                      name='', description='') + frame('end', count='2'))
        views = [view for m in decoder.feed(wire) if (view := self.model.accept(m))]
        self.assertIn('1 de 1', views[-1].description)
        self.assertEqual(len(self.model.collections[('scenarios', 'bm_group_1066')]), 1)

    def test_batched_navigation_keeps_order_and_never_replays(self):
        self.deliver(('bm_a', 'bm_b'), 1)
        move = CollectionMessage(SESSION, 'bookmarks', 2, 2, 'scenarios', 'bm_group_1066', 'navigate', 'UD', 2)
        # En el límite superior U no mueve; D sí. Una suma neta daría un resultado incorrecto.
        self.assertEqual(self.model.accept(move).identity, 'bm_b')
        self.assertIsNone(self.model.accept(move))
        self.assertEqual(self.model.accept(replace(move, revision=3, intent='DU')).identity, 'bm_a')
        self.assertEqual(self.model.accept(replace(move, revision=4, intent='D')).identity, 'bm_b')
        self.assertIsNone(self.model.transaction)
        self.assertFalse(self.model.errors)

    def test_queued_burst_reaches_fifth_element_after_load(self):
        names = tuple('bm_' + str(i) for i in range(5))
        self.model.contract = {'scenarios': {**CONTRACT['scenarios'], 'identities': names}}
        self.deliver(names, 1)
        move = CollectionMessage(SESSION, 'bookmarks', 2, 8, 'scenarios', 'bm_group_1066', 'navigate', 'DDDD', 5)
        self.assertEqual(self.model.accept(move).identity, names[4])
        self.assertEqual(self.model.accept(replace(move, revision=9, intent='DU')).identity, names[3])
        self.model.observe(SESSION, 'main', 3, 1)
        self.assertIsNone(self.model.accept(replace(move, revision=10)))

    def test_navigation_parser_and_repeated_batch(self):
        decoder = Decoder(SESSION, {})
        self.assertEqual(decoder.feed(frame('navigate', intent='UDD'))[0].intent, 'UDD')
        for intent in ('', 'stay', 'DX', 'D' * 4097):
            self.assertFalse(decoder.feed(frame('navigate', intent=intent)))
        self.deliver(('bm_a', 'bm_b'), 1)
        move = CollectionMessage(SESSION, 'bookmarks', 2, 2, 'scenarios', 'bm_group_1066', 'navigate', 'D', 2)
        self.model.accept(move)
        self.assertEqual(self.model.accept(replace(move, revision=3, intent='U')).identity, 'bm_a')
        self.assertIsNone(self.model.accept(move))

    def test_navigation_rejects_wrong_context_count_and_incomplete_snapshot(self):
        view = self.deliver(('bm_a', 'bm_b'), 1)
        move = replace(view.message, kind='navigate', revision=2, intent='D')
        self.assertIsNone(self.model.accept(replace(move, count=3)))
        self.assertIsNone(self.model.accept(replace(move, collection='characters', context='bm_a')))
        self.model.accept(replace(move, kind='begin', intent='stay'))
        self.assertIsNone(self.model.accept(replace(move, revision=3)))

    def test_generation_rollover_preserves_focus_and_applies_only_pending_batch(self):
        self.deliver(('bm_a', 'bm_b'), 1023)
        move = CollectionMessage(SESSION, 'bookmarks', 2, 1024, 'scenarios', 'bm_group_1066', 'navigate', 'D', 2)
        self.assertEqual(self.model.accept(move).identity, 'bm_b')
        self.assertEqual(self.deliver(('bm_a', 'bm_b'), 2, generation=3).identity, 'bm_b')
        self.assertIsNone(self.model.accept(move))
        self.assertEqual(self.model.accept(replace(move, generation=3, revision=3, intent='U')).identity, 'bm_a')


class CollectionGuiTests(unittest.TestCase):
    @staticmethod
    def run_state(state, values: dict[str, str]) -> None:
        variables = SimpleNamespace(
            Get=lambda key: values.get(key, ''),
            Set=lambda key, value: values.__setitem__(key, value),
            Exists=lambda key: key in values,
            HasValue=lambda key, value: values.get(key, '') == value,
        )
        environment = {
            'GetVariableSystem': variables,
            'Select_CString': lambda condition, yes, no: yes if condition else no,
            'And': lambda a, b: a and b,
            'Or': lambda a, b: a or b,
            'Not': lambda value: not value,
            'EqualTo_string': lambda a, b: a == b,
            'Concatenate': lambda a, b: a + b,
            'GameSetup': SimpleNamespace(ShouldShowTutorialPrompt=False),
            'IsAltDown': False,
            'IsCtrlDown': False,
            'IsShiftDown': False,
        }
        for prop in state.properties:
            if prop.key == 'on_finish':
                eval(prop.value[1:-1], {'__builtins__': {}}, environment)

    def test_replay_observed_rows_without_inventing_labels_or_positions(self):
        evidence = json.loads((ROOT / 'docs/evidencia/colecciones-51a70912-revision4.json').read_text(encoding='utf-8-sig'))
        with TemporaryDirectory() as directory:
            manifest = generate(GAME, Path(directory), str(uuid.uuid4()), False)
        # Esta captura histórica no incluía foco emitido por el motor. Mantener
        # su contrato anterior; el contrato nuevo se prueba con frames nuevos.
        legacy = {key: {name: value for name, value in spec.items() if name != 'focus'}
                  for key, spec in manifest['collections'].items()}
        model = CollectionStore(SESSION, legacy)
        revision = 0
        for section, context, expected in (('groups', 'groups', 3), ('scenarios', 'bm_group_1066', 5),
                                           ('characters', 'bm_1066_rags_to_riches', 5)):
            rows = [row for row in evidence['rows'] if row['generation'] == 'g' and row['collection'] == section]
            spoken = []
            for step in range(expected):
                revision += 1
                begin = CollectionMessage(SESSION, 'bookmarks', 2, revision, section, context, 'begin', 'stay', len(rows))
                if step == 0:
                    model.accept(begin)
                    for row in rows:
                        model.accept(replace(begin, kind='row', row=CollectionRow(row['identity'], row['index'], row['visible'], row['selected'], row['activation'] == 'enabled', row['identity_status'], row['name'])))
                    view = model.accept(replace(begin, kind='end'))
                else:
                    view = model.accept(replace(begin, kind='navigate', intent='D'))
                self.assertEqual(view.state, 'complete')
                self.assertIn('Pulsa Intro para seleccionar', view.description)
                spoken.append(view.name)
            self.assertEqual(spoken, [row['name'] for row in rows if row['visible']])
        self.assertFalse(model.errors)

    def test_real_contract_single_emitter_and_native_selection_actions(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            manifest = generate(GAME, output, str(uuid.uuid4()), False)
            source = (output / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
            tree = parse(source)
            original = parse((GAME / 'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))
            self.assertEqual(set(manifest['collections']), {'groups', 'scenarios', 'characters'})
            writers = [(block.get('name'), prop.value) for block in tree.descendants()
                       for prop in block.properties if 'ExecuteConsoleCommand(' in prop.value]
            start_writers = [(name,value) for name,value in writers if 'help help AAC_START1|' in value]
            self.assertEqual({name for name,_ in start_writers},
                {f'aac_start_{window}_{kind}' for window in ('bookmarks','character')
                 for kind in ('missing','blocked','activate')})
            self.assertEqual(len(start_writers),6)
            voice = [value for _,value in writers if 'help help AAC_START1|' not in value]
            self.assertEqual(len(voice),1)
            self.assertIn('aac_bm_transport_wire',voice[0])
            self.assertNotIn('AACT1|',source)
            self.assertIn("Localize('bm_867_northmen_desc')", source)
            self.assertIn('BookmarkCharacter.GetDescription', source)
            self.assertIn('help help AAC4|', source)
            self.assertIn('BookmarkCharacter.GetLandedTitleTemplate.Self', source)
            self.assertNotIn('aac_probe_phase', source)
            expected = {}
            for section, action, extra in (
                    ('groups', 'GameSetup.SelectBookmarkGroup', ''),
                    ('scenarios', 'GameSetup.SetSelectedBookmark', 'bookmark_tab_reset'),
                    ('characters', 'GameSetup.SetSelectedCharacter', '')):
                candidates = []
                for block in original.descendants():
                    callbacks = tuple(p.value for p in block.properties if p.key == 'onclick')
                    if any(action in value for value in callbacks) and (
                            not extra or any(extra in value for value in callbacks)):
                        candidates.append(callbacks)
                self.assertEqual(len(candidates), 1)
                expected[section] = candidates[0]
            for section in ('groups', 'scenarios', 'characters'):
                request = next(b for b in tree.descendants() if b.get('name') == 'aac_collection_request_' + section)
                self.assertEqual(request.kind, 'state')
                self.assertIn('aac_bookmarks_focus', request.get('trigger_when'))
                activate = next(b for b in tree.descendants() if b.get('name') == 'aac_collection_activate_' + section)
                self.assertEqual(activate.get('shortcut'), 'confirm')
                self.assertIn('aac_col_activation_ready', activate.get('enabled'))
                self.assertEqual(manifest['collections'][section]['activation'], {
                    'groups': 'GameSetup.SelectBookmarkGroup',
                    'scenarios': 'GameSetup.SetSelectedBookmark',
                    'characters': 'GameSetup.SetSelectedCharacter',
                }[section])
                callbacks = tuple(p.value for p in activate.properties if p.key == 'onclick')
                self.assertEqual(callbacks[-len(expected[section]):], expected[section])
                self.assertTrue(any('aac_diag_count_collection_activate_' + section in value
                                    for value in callbacks))
            for block in tree.descendants():
                name = block.get('name') or ''
                if name.startswith('aac_collection_key_'):
                    self.assertIn('enabled', [p.key for p in block.properties])
                    self.assertNotIn('tab_14', block.get('shortcut'))
                    self.assertTrue(any('aac_diag_count_collection_' in p.value for p in block.properties))
                    self.assertNotIn('aac_col_phase', block.get('enabled'))
                if name.startswith('aac_collection_'):
                    for prop in block.properties:
                        self.assertFalse(any(action in prop.value for action in ('StartGame', 'OnPlayTutorial')))
            guard = next(b for b in tree.descendants() if b.get('name') == 'aac_bookmarks_block_confirm')
            self.assertEqual(guard.get('shortcut'), 'confirm')
            self.assertIn('aac_col_activation_ready', guard.get('enabled'))
            start = next(b for b in tree.descendants() if b.get('name') == 'start_button')
            self.assertFalse(any(p.key == 'shortcut' for p in start.properties))
            # Las claves de los cinco personajes observados siguen en el contrato.
            self.assertTrue(all('bm_1066_rags_to_riches:' + title in manifest['collections']['characters']['identities']
                                for title in ('d_munster', 'd_toscana', 'd_toledo', 'd_bohemia', 'd_apulia')))

    def test_engine_cursor_and_spoken_cursor_share_live_visible_count(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            generate(GAME, output, str(uuid.uuid4()), False)
            tree = parse((output / 'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))
        down = next(b for b in tree.descendants() if b.get('name') == 'aac_collection_move_down')
        up = next(b for b in tree.descendants() if b.get('name') == 'aac_collection_move_up')
        values = {'aac_bookmarks_active': 'yes', 'aac_window': 'bookmarks',
                  'aac_bookmarks_focus': 'scenarios', 'aac_col_seen': 'c5',
                  'aac_col_pos_scenarios_5': 'p3', 'aac_col_journal': '', 'aac_col_activation_ready': 'yes'}
        values.update({f'aac_col_slot_scenarios_{index}': f'bm_{index}' for index in range(5)})
        self.run_state(down, values)
        self.assertEqual(values['aac_col_pos_scenarios_5'], 'p4')
        self.assertEqual(values['aac_col_focus_identity'], 'bm_4')
        self.run_state(down, values)
        self.assertEqual(values['aac_col_pos_scenarios_5'], 'p4')
        self.run_state(up, values)
        self.assertEqual(values['aac_col_pos_scenarios_5'], 'p3')
        self.assertEqual(values['aac_col_focus_identity'], 'bm_3')


if __name__ == '__main__':
    unittest.main()
