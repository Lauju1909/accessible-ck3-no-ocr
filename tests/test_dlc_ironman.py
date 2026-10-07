"""Acciones nativas de Ironman y consulta DLC contra el contrato instalado."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from build_mod import GAME
from generation_cache import generate
from dlc_accessibility import initialize
from gui_source import parse
from protocol import Decoder
from setup_identities import load_families
from test_gui_diagnostics import GuiEvaluator
from test_rules_navigation import integer, boolean

SESSION = '49231e60-eabe-4ed8-901d-bb90b04a6eab'


class DlcIronmanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.manifest = generate(GAME, Path(cls.temp.name), SESSION, False)
        cls.source = (Path(cls.temp.name)/'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        cls.tree = parse(cls.source)
        cls.blocks = {b.get('name'): b for b in cls.tree.descendants() if b.get('name')}
        cls.family = load_families(GAME)[1]
        cls.publisher = next(b for b in cls.blocks['aac_dlc_row_publisher'].children if b.kind == 'state')
        cls.ironman_publisher = next(b for b in cls.blocks['aac_control_bookmarks_ironman_publisher'].children if b.kind == 'state')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.engine = GuiEvaluator()
        self.keys = [key for key, _ in self.family.candidates]
        self.objects = {key: SimpleNamespace(Self=object(), GetName='Contenido '+key,
            GetDesc='Descripción | completa.\nSegundo párrafo.', IsEnabled=False) for key in self.keys}
        self.model = SimpleNamespace(GetDlcs=[self.objects[key] for key in self.keys])
        self.engine.environment.update(DlcCollection=self.model, GetDlc=lambda key:self.objects[key],
            GetDataModelSize=len, IntToString=lambda v:str(integer(v)),
            Add_int32=lambda a,b:integer(a)+integer(b), Subtract_int32=lambda a,b:integer(a)-integer(b),
            Max_int32=lambda a,b:max(integer(a),integer(b)), Min_int32=lambda a,b:min(integer(a),integer(b)),
            EqualTo_int32=lambda a,b:integer(a)==integer(b),
            LessThanOrEqualTo_int32=lambda a,b:integer(a)<=integer(b),
            Select_int32=lambda c,a,b:integer(a if boolean(c) else b),
            Select_CString=lambda c,a,b:a if boolean(c) else b,
            SelectLocalization=lambda c,a,b:a if c else b, Localize=lambda key:key,
            ObjectsEqual=lambda a,b:a is b, PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0),
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, HasGameStartedForTheFirstTime=False,
            IsIronmanEnabled=False, SetIronmanEnabledStatus=self.set_ironman)
        self.calls = []
        self.engine.environment['GameSetup'].ShouldShowTutorialPrompt = False
        self.engine.values.update(aac_bookmarks_active='yes', show_dlc_list='yes', aac_window='dlc',
            aac_generation='gg', aac_revision='r', aac_dlc_focus='summary')
        self.decoder = Decoder(SESSION, {}, controls=self.manifest['semantic_controls'])
        block = parse('state = {' + initialize(self.family) + '}').children[0]
        self.engine.run(block, 'on_start')
        self.row(0)

    def set_ironman(self, value):
        self.calls.append(value)
        self.engine.environment['IsIronmanEnabled'] = value

    def row(self, index):
        self.engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
        self.engine.environment['DlcItem'] = SimpleNamespace(GetDlc=self.model.GetDlcs[index])

    def condition(self, name, property='enabled'):
        return eval(self.blocks[name].get(property)[1:-1], {'__builtins__': {}}, self.engine.environment)

    def run_if(self, name):
        if self.condition(name, 'trigger_when'):
            self.engine.run(self.blocks[name])

    def prepare(self, reverse=False):
        self.run_if('aac_dlc_begin')
        for index in (reversed(range(len(self.model.GetDlcs))) if reverse else range(len(self.model.GetDlcs))):
            self.row(index)
            self.run_if('aac_dlc_prepare_row')
        for first in range(0, len(self.keys), 24):
            self.run_if('aac_dlc_checked_'+str(first))
        self.run_if('aac_dlc_complete')
        self.row(int(self.engine.values['aac_dlc_cursor'])) if self.model.GetDlcs else None

    def press(self, key):
        name = 'aac_dlc_'+key
        self.assertTrue(self.condition(name))
        old = int(self.engine.values['aac_dlc_cursor'])
        self.engine.run(self.blocks[name], 'onclick')
        if self.engine.values['aac_dlc_nav']:
            self.row(old)
            self.run_if('aac_dlc_move_'+key)
        self.row(int(self.engine.values['aac_dlc_cursor']))
        return int(self.engine.values['aac_dlc_cursor'])

    def publish(self):
        self.engine.values['aac_bm_pending'] = ''
        self.engine.run(self.publisher)
        return self.decoder.feed(('Running console command: '+self.engine.values['aac_bm_pending']).encode())

    def test_prepares_without_transport_and_reads_disabled_content(self):
        self.engine.values['aac_identity_pending'] = 'diagnóstico pendiente'
        self.prepare(reverse=True)
        self.assertEqual(self.engine.values['aac_dlc_ready'], 'yes')
        self.assertEqual(self.engine.values['aac_identity_pending'], 'diagnóstico pendiente')
        self.press('down')
        result = self.publish()[0]
        self.assertTrue(result.state.enabled)
        self.assertEqual(result.value, 'DLC_DISABLED_SHORT')
        self.assertIn('Descripción | completa.', result.description)
        self.assertIn('Segundo párrafo.', result.description)
        self.assertNotIn('DLC anterior', result.description)
        self.assertFalse(result.actions)
        self.assertFalse(self.decoder.errors)

    def test_navigation_all_rows_pages_and_close(self):
        self.prepare()
        self.assertEqual(self.press('home'), 0)
        self.assertEqual(self.press('page_down'), min(20,len(self.keys)-1))
        self.assertEqual(self.press('end'), len(self.keys)-1)
        self.press('down')
        self.assertEqual(self.engine.values['aac_dlc_focus'], 'close')
        self.press('up')
        self.assertEqual(self.engine.values['aac_dlc_focus'], 'rows')
        self.assertEqual(self.press('page_up'), max(0,len(self.keys)-21))
        self.press('home')
        self.press('up')
        self.assertEqual(self.engine.values['aac_dlc_focus'], 'summary')

    def test_reopen_restores_identity_after_reordering(self):
        self.prepare()
        self.press('end')
        saved = self.engine.values['aac_dlc_saved']
        self.model.GetDlcs.reverse()
        self.engine.values['aac_generation'] = 'ggg'
        self.assertFalse(self.condition('aac_dlc_home'))
        self.prepare(reverse=True)
        self.assertEqual(self.engine.values['aac_dlc_cursor'], '0')
        self.assertEqual(self.publish()[0].identity, 'aac_dlc_'+saved)

    def test_partial_unknown_duplicate_empty_and_size_change(self):
        self.run_if('aac_dlc_begin')
        self.row(0)
        self.run_if('aac_dlc_prepare_row')
        self.run_if('aac_dlc_complete')
        self.assertNotEqual(self.engine.values['aac_dlc_ready'], 'yes')
        self.model.GetDlcs[1] = self.model.GetDlcs[0]
        self.row(1)
        self.run_if('aac_dlc_prepare_row')
        self.assertEqual(self.engine.values['aac_dlc_valid'], 'error')
        self.engine.values['aac_generation'] = 'ggg'
        self.model.GetDlcs = [SimpleNamespace(Self=object())]
        self.prepare()
        self.assertEqual(self.engine.values['aac_dlc_valid'], 'error')
        self.engine.values['aac_generation'] = 'gggg'
        self.model.GetDlcs = []
        self.prepare()
        self.assertEqual(self.engine.values['aac_dlc_count'], '0')
        self.assertNotEqual(self.engine.values['aac_dlc_ready'], 'yes')

    def test_change_invalidates_and_stale_callbacks_do_not_publish(self):
        self.prepare()
        self.press('home')
        self.model.GetDlcs.reverse()
        self.row(0)
        self.run_if('aac_dlc_changed')
        self.assertEqual(self.engine.values['aac_dlc_valid'], 'error')
        self.assertFalse(self.condition('aac_dlc_end'))
        self.assertEqual(self.publish(), [])
        self.engine.values['aac_generation'] = 'ggg'
        self.prepare()
        self.model.GetDlcs.pop()
        self.run_if('aac_dlc_size_changed')
        self.assertEqual(self.engine.values['aac_dlc_ready'], '')

    def test_missing_saved_row_falls_back_and_live_status_updates(self):
        self.prepare()
        self.press('end')
        self.model.GetDlcs.pop()
        self.engine.values['aac_generation'] = 'ggg'
        self.prepare()
        result = self.publish()[0]
        self.assertEqual(result.identity, 'aac_dlc_'+self.keys[0])
        self.assertIn('ya no está', result.description)
        self.model.GetDlcs[0].IsEnabled = True
        changed = self.publish()[0]
        self.assertEqual(changed.value, 'DLC_ENABLED_SHORT')
        self.assertGreater(changed.revision, result.revision)

    def test_count_outside_contract_and_old_generation_fail_closed(self):
        self.model.GetDlcs.append(self.model.GetDlcs[0])
        self.run_if('aac_dlc_begin')
        self.run_if('aac_dlc_size_changed')
        self.assertEqual(self.engine.values['aac_dlc_valid'], 'error')
        self.assertFalse(self.condition('aac_dlc_home'))
        self.model.GetDlcs.pop()
        self.engine.values['aac_generation'] = 'ggg'
        self.prepare()
        self.press('home')
        self.engine.values['aac_generation'] = 'gggg'
        self.assertEqual(self.publish(), [])
        self.assertFalse(self.condition('aac_dlc_page_down'))

    def test_one_receiver_per_key_no_store_and_modal_gate(self):
        root = self.blocks['dlc_list_overlay']
        model = next(b for b in root.descendants() if b.get('datamodel') == '[DlcCollection.GetDlcs]')
        item = next(b for b in model.children if b.kind == 'item')
        self.assertEqual(len(item.children), 1)
        self.assertFalse(item.properties)
        for key in ('up','down','home','end','page_up','page_down'):
            controls = [b for b in root.descendants() if b.get('shortcut') == '_'+key]
            self.assertEqual(len(controls), 1)
        self.prepare()
        self.engine.values['aac_visible_dlc_info'] = 'yes'
        self.assertFalse(self.condition('aac_dlc_down'))
        self.engine.values.pop('aac_visible_dlc_info')
        self.engine.environment['IsAltDown'] = True
        self.assertFalse(self.condition('aac_dlc_home'))
        self.assertNotIn('ShowInStore', '\n'.join(p.value for p in self.blocks['aac_dlc_down'].properties))

    def ironman_context(self):
        self.engine.values.pop('show_dlc_list')
        self.engine.values.update(aac_window='bookmarks', aac_bookmarks_focus='options', aac_options_focus='ironman')

    def test_ironman_native_toggle_observed_and_pending_gate(self):
        self.ironman_context()
        name = 'aac_semantic_bookmarks_ironman_confirm'
        self.assertTrue(self.condition(name))
        self.assertFalse(self.condition('aac_bookmarks_block_confirm'))
        self.engine.run(self.blocks[name], 'onclick')
        self.assertEqual(self.calls, [True])
        self.assertFalse(self.condition(name))
        self.engine.run(self.ironman_publisher)
        result = self.decoder.feed(('Running console command: '+self.engine.values['aac_bm_pending']).encode())[0]
        self.assertTrue(result.state.checked)
        self.assertIn('toggle', result.actions)
        self.assertTrue(self.condition(name))
        self.engine.run(self.blocks[name], 'onclick')
        self.assertEqual(self.calls, [True, False])
        self.engine.run(self.ironman_publisher)
        self.assertFalse(self.decoder.feed(('Running console command: '+self.engine.values['aac_bm_pending']).encode())[0].state.checked)

    def test_ironman_disabled_background_modifiers_and_native_contract(self):
        self.ironman_context()
        name = 'aac_semantic_bookmarks_ironman_confirm'
        self.engine.environment['HasGameStartedForTheFirstTime'] = True
        self.assertFalse(self.condition(name))
        self.assertTrue(self.condition('aac_bookmarks_block_confirm'))
        self.engine.environment['HasGameStartedForTheFirstTime'] = False
        self.engine.values['aac_visible_rules'] = 'yes'
        self.assertFalse(self.condition(name))
        self.engine.values.pop('aac_visible_rules')
        self.engine.environment['IsCtrlDown'] = True
        self.assertFalse(self.condition(name))
        original = (GAME/'game/gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig')
        self.assertIn("[SetIronmanEnabledStatus( '(bool)yes' )]", original)
        self.assertIn("[SetIronmanEnabledStatus( '(bool)no' )]", original)
        self.assertIn("[GetVariableSystem.Toggle( 'show_dlc_list' )]", original)
        self.assertIn('DlcItem.GetDlc', self.source)


if __name__ == '__main__':
    unittest.main()
