"""Ejecuta los callbacks del escaneo en orden con filas observadas en CK3."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from bookmark_accessibility import CollectionSpec, scan, message
from bookmark_inventory import IdentityExpression
from gui_source import parse
from test_gui_diagnostics import GuiEvaluator
from protocol import Decoder, Item
from collection_model import CollectionStore


class CollectionScanTests(unittest.TestCase):
    def test_generated_frames_reach_focus_and_speech(self):
        spec = CollectionSpec('scenarios', 'Rows', "'context'",
                              IdentityExpression('Row.identity', "'known'", 'Row.visible'),
                              'Row.name', 'Row.visible', 'Row.visible', 'observed', 1,
                              'Row.description')
        engine = GuiEvaluator()
        engine.environment.update(IntToString=str,
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0),
            Row=SimpleNamespace(identity='bm_1178_swords_of_faith', visible=True,
                name='Espadas de la fe', description='Primer párrafo.\n\n\x15bold Esta es la era de las cruzadas.\x15!'))
        engine.values.update(aac_col_generation='gg', aac_col_revision='r', aac_revision='rr',
                             aac_col_context='context', aac_col_intent='stay',
                             aac_col_count='1', aac_col_journal='D')
        decoder = Decoder('scan-test', {})
        store = CollectionStore('scan-test', {'scenarios': {
            'contexts': ['context'], 'identities': ['bm_1178_swords_of_faith'], 'source': 'observed'}})
        views = []
        for kind in ('begin', 'row', 'end', 'navigate'):
            command = eval(message('scan-test', spec, kind), {'__builtins__': {}}, engine.environment)
            wire = ('Running console command: ' + command).encode('utf-8')
            messages = []
            for offset in range(0, len(wire), 37):
                messages.extend(decoder.feed(wire[offset:offset + 37]))
            self.assertFalse(decoder.errors, kind)
            self.assertEqual(len(messages), 1, kind)
            view = store.accept(messages[0])
            if view:
                views.append(view)
        self.assertFalse(store.errors)
        self.assertEqual([v.state for v in views], ['loading', 'complete', 'complete'])
        view = views[-1]
        item = Item('scan-test', 'bookmarks', 2, 2, view.identity, view.identity,
                    'scenarios', True, view.name, view.description)
        self.assertTrue(item.speech.startswith('Espadas de la fe.'))
        self.assertTrue(item.speech.endswith('Primer párrafo.\n\nEsta es la era de las cruzadas.'))

    def test_observed_rows_complete_scan_and_enable_only_focused_identity(self):
        evidence = json.loads((ROOT / 'docs/evidencia/colecciones-51a70912-revision4.json')
                              .read_text(encoding='utf-8-sig'))
        for section in ('groups', 'scenarios', 'characters'):
            with self.subTest(section=section):
                rows = [r for r in evidence['rows']
                        if r['generation'] == 'g' and r['collection'] == section]
                spec = CollectionSpec(section, 'Rows', "'context'",
                                      IdentityExpression('Row.identity', 'Row.status', 'Row.known'),
                                      'Row.name', 'Row.visible', 'Row.selected', 'observed', len(rows))
                tree = parse(scan('scan-test', spec, ('[NOP]',), ()))
                blocks = {b.get('name'): b for b in tree.descendants() if b.get('name')}
                engine = GuiEvaluator()
                engine.environment.update(
                    Rows=rows, Row=SimpleNamespace(),
                    GetDataModelSize=len, IntToString=str,
                    Add_int32=lambda a, b: a + int(b.removeprefix('(int32)')),
                    PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0),
                    IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
                )
                engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
                engine.values.update(aac_bookmarks_active='yes', aac_window='bookmarks',
                                     aac_bookmarks_focus=section, aac_generation='gg', aac_revision='r')
                engine.run(blocks['aac_collection_request_' + section])
                self.assertEqual(engine.values['aac_col_activation_ready'], '')
                visible = []
                for index, row in enumerate(rows):
                    engine.values['aac_collection_pending'] = ''  # Acuse del emisor exclusivo.
                    engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
                    engine.environment['Row'] = SimpleNamespace(
                        identity=row['identity'], status=row['identity_status'],
                        known=row['identity_status'] == 'known', name=row['name'],
                        visible=row['visible'], selected=row['selected'], description='')
                    state = blocks['aac_collection_row_' + section]
                    engine.run(state)
                    if row['visible']:
                        visible.append(row['identity'])
                    self.assertEqual(engine.values['aac_col_seen'], f'c{len(visible)}')
                    self.assertEqual(engine.values['aac_col_phase'], f'row_{index + 1}')
                    self.assertIn('|row|', engine.values['aac_collection_pending'])
                    # Reejecutar el mismo callback no cuenta dos veces ni pisa el mensaje.
                    saved = dict(engine.values)
                    engine.run(state)
                    self.assertEqual(engine.values, saved)
                engine.values['aac_collection_pending'] = ''
                engine.run(blocks['aac_collection_complete_' + section])
                self.assertEqual(engine.values['aac_col_activation_ready'], 'yes')
                self.assertEqual(engine.values['aac_col_focus_identity'], visible[0])
                self.assertEqual([engine.values[f'aac_col_slot_{section}_{i}']
                                  for i in range(len(visible))], visible)
                for row in rows:
                    engine.environment['Row'] = SimpleNamespace(
                        identity=row['identity'], visible=row['visible'],
                        known=row['identity_status'] == 'known')
                    enabled = blocks['aac_collection_activate_' + section].get('enabled')
                    self.assertEqual(eval(enabled[1:-1], {'__builtins__': {}}, engine.environment),
                                     row['identity'] == visible[0])


if __name__ == '__main__':
    unittest.main()
