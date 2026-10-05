"""Regresión: flechas durante la reconstrucción al volver de la ficha."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from bookmark_accessibility import CollectionSpec, navigation, scan
from bookmark_inventory import IdentityExpression
from collection_model import CollectionStore, CollectionMessage, CollectionRow
from gui_source import parse
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator


class RestorationTests(unittest.TestCase):
    def test_engine_focus_missing_or_not_visible_never_falls_back_to_reader_cursor(self):
        contract={'characters':dict(contexts=['bm_a'], identities=['bm_a:a','bm_a:b'],
                                    source='observed',focus='engine')}
        for focus in ('', 'bm_a:b'):
            store=CollectionStore('s',contract)
            store.accept(CollectionMessage('s','bookmarks',2,1,'characters','bm_a','begin','stay',1))
            store.accept(CollectionMessage('s','bookmarks',2,1,'characters','bm_a','row','stay',1,
                                           CollectionRow('bm_a:a',0,True,False,True,'known','A','')))
            view=store.accept(CollectionMessage('s','bookmarks',2,1,'characters','bm_a','end','stay',1,
                                                focus_identity=focus))
            self.assertEqual(view.state,'error')
            self.assertTrue(store.errors)

    def test_keys_during_reload_preserve_identity_and_clamped_order(self):
        evidence = json.loads((ROOT/'docs/evidencia/ficha-7208a992-0.1.25.json').read_text(encoding='utf-8'))
        rows = sorted(evidence['characters'], key=lambda row: row['index'])
        identities = [row['identity'] for row in rows]
        spec = CollectionSpec('characters', 'Rows', "'bm_1066_hastings'",
                              IdentityExpression('Row.identity', "'known'", 'Row.visible'),
                              'Row.name', 'Row.visible', 'Row.selected', 'observed', 5,
                              authoritative_focus=True)
        tree = parse(scan('restore', spec, ('[NOP]',), ()) + navigation((spec,)))
        blocks = {block.get('name'): block for block in tree.descendants() if block.get('name')}
        contract = {'characters':dict(contexts=['bm_1066_hastings'],identities=identities,
                                      source='observed',focus='engine')}
        for start, keys, before in ((2, 'D', 2), (3, 'D', 2), (4, 'D', 2),
                                    (0, 'UUUD', 0), (4, 'DDDU', 2), (2, 'DUDDDUU', 4)):
            with self.subTest(start=start, keys=keys, before=before):
                engine = GuiEvaluator()
                engine.environment.update(Rows=rows, GetDataModelSize=len, IntToString=str,
                    Add_int32=lambda a,b:a+int(b.removeprefix('(int32)')),
                    IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
                    PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0))
                engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
                engine.values.update(aac_bookmarks_active='yes',aac_window='bookmarks',
                    aac_bookmarks_focus='characters',aac_generation='gggggg',aac_revision='r',
                    aac_saved_focus_characters=identities[start])
                decoder = Decoder('restore', {}, collections=contract)
                store = CollectionStore('restore', contract)
                # Simular también un cursor viejo del lector: manda la identidad del motor.
                store.positions[('characters','bm_1066_hastings')] = (identities[0],0)
                def receive():
                    wire = ('Running console command: '+engine.values['aac_collection_pending']).encode()
                    frames = decoder.feed(wire)
                    self.assertFalse(decoder.errors)
                    self.assertEqual(len(frames),1)
                    view = store.accept(frames[0])
                    engine.values['aac_collection_pending']=''
                    return view
                engine.run(blocks['aac_collection_request_characters'])
                receive()
                for index,row in enumerate(rows):
                    if index == before:
                        for key in keys:
                            engine.run(blocks['aac_collection_move_'+('down' if key=='D' else 'up')])
                        self.assertEqual(engine.values['aac_saved_focus_characters'],identities[start])
                    engine.environment['PdxGuiWidget'].GetIndexInDataModel=index
                    engine.environment['Row']=SimpleNamespace(identity=row['identity'],name=row['name'],
                                                              visible=True,selected=index==start)
                    engine.run(blocks['aac_collection_row_characters'])
                    receive()
                engine.run(blocks['aac_collection_complete_characters'])
                view=receive()
                expected=start
                for key in keys:
                    expected=max(0,min(4,expected+(1 if key=='D' else -1)))
                self.assertEqual(engine.values['aac_col_focus_identity'],identities[expected])
                self.assertEqual(view.identity,identities[expected])
                self.assertEqual(engine.values['aac_col_journal'],'')
                # Solo el receptor de la identidad anunciada queda habilitado.
                for row in rows:
                    engine.environment['Row']=SimpleNamespace(identity=row['identity'],visible=True)
                    gate=blocks['aac_collection_activate_characters'].get('enabled')
                    self.assertEqual(bool(eval(gate[1:-1],{'__builtins__':{}},engine.environment)),row['identity']==view.identity)


if __name__ == '__main__':
    unittest.main()
