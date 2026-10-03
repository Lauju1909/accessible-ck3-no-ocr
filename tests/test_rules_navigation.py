"""Saltos sobre el conteo vivo: límites, identidad, arbitraje y ausencia de edición."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from gui_source import parse
from rules_accessibility import row_controls
from rules_navigation import fast_navigation
from semantic_gui import keyboard
from test_gui_diagnostics import GuiEvaluator


def integer(value):
    return value if type(value) is int else int(value.removeprefix('(int32)'))


def boolean(value):
    return False if value == '(bool)no' else bool(value)


class RulesNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = keyboard('rules') + fast_navigation() + row_controls('navigation-test', {
            'previous': ('[GuiGameRule.Prev]',), 'next': ('[GuiGameRule.Next]',)})
        cls.blocks = {b.get('name'): b for b in parse(cls.source).descendants() if b.get('name')}

    def setUp(self):
        self.engine = GuiEvaluator()
        self.objects = [object() for _ in range(81)]  # Conteo observado en la sesión 046c7454.
        self.named = {f'rule_{i}': obj for i, obj in enumerate(self.objects)}
        self.game = SimpleNamespace(GetVisibleSettings=self.objects, GetSelectedCategoryIndex=(0, 0),
            AccessNamedGameRule=lambda key: SimpleNamespace(GetRule=SimpleNamespace(Self=self.named.get(key))))
        self.engine.environment.update(JominiGameRules=self.game, IsHost=True,
            HasGameStartedForTheFirstTime=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            GetDataModelSize=len, IntToString=lambda v:str(integer(v)),
            GetString_CVector2i=lambda v:f'{v[0]},{v[1]}', ObjectsEqual=lambda a,b:a is b,
            Add_int32=lambda a,b:integer(a)+integer(b), Subtract_int32=lambda a,b:integer(a)-integer(b),
            Min_int32=lambda a,b:min(integer(a),integer(b)), Max_int32=lambda a,b:max(integer(a),integer(b)),
            EqualTo_int32=lambda a,b:integer(a)==integer(b),
            Select_CString=lambda c,a,b:a if boolean(c) else b,
            PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0))
        self.engine.values.update(aac_bookmarks_active='yes', aac_window='rules', aac_visible_rules='yes',
            aac_generation='gg', aac_revision='r', aac_rules_focus='rows', aac_rules_ready='yes',
            aac_identity_generation='gg', aac_identity_context='0,0', aac_identity_count='81',
            aac_rules_cursor='0', aac_rules_saved='rule_0', aac_rules_map_generation='gg')
        for i in range(81):
            self.engine.values.update({f'aac_rules_slot_{i}':f'rule_{i}', f'aac_rules_key_rule_{i}':'yes'})
        self.row(0)

    def row(self, index):
        self.engine.environment['PdxGuiWidget'].GetIndexInDataModel = index
        self.engine.environment['GuiGameRule'] = SimpleNamespace(
            GetRule=SimpleNamespace(Self=self.objects[index]), GetSetting=SimpleNamespace(GetKey='setting'))

    def enabled(self, name):
        return eval(self.blocks[name].get('enabled')[1:-1], {'__builtins__': {}}, self.engine.environment)

    def press(self, key):
        name = 'aac_semantic_rules_'+key
        self.assertTrue(self.enabled(name))
        previous = int(self.engine.values['aac_rules_cursor'])
        self.engine.run(self.blocks[name], 'onclick')
        if self.engine.values.get('aac_rules_nav'):
            self.row(previous)
            self.engine.run(self.blocks['aac_rules_move_'+key])
        cursor = int(self.engine.values['aac_rules_cursor'])
        self.row(cursor)
        return cursor

    def test_home_end_and_one_down_reaches_apply_without_applying(self):
        self.assertEqual(self.press('end'), 80)
        self.assertEqual(self.engine.values['aac_rules_saved'], 'rule_80')
        self.press('down')
        self.assertEqual(self.engine.values['aac_rules_focus'], 'apply')
        self.assertEqual(self.press('home'), 0)
        self.assertEqual(self.engine.values['aac_rules_focus'], 'rows')
        self.assertNotIn('aac_rules_apply_generation', self.engine.values)
        for key in ('home', 'end', 'page_up', 'page_down'):
            callbacks = [p.value for p in self.blocks['aac_semantic_rules_'+key].properties if p.key=='onclick']
            self.assertFalse(any('ApplySettings' in c or 'GuiGameRule.Next' in c or 'GuiGameRule.Prev' in c for c in callbacks))

    def test_pages_twenty_with_clamped_edges(self):
        self.assertEqual([self.press('page_down') for _ in range(5)], [20,40,60,80,80])
        self.assertEqual([self.press('page_up') for _ in range(5)], [60,40,20,0,0])
        self.assertEqual(self.engine.values['aac_rules_focus'], 'rows')

    def test_short_lists_and_partial_last_block(self):
        for count in (1, 19, 20, 21, 45):
            with self.subTest(count=count):
                self.game.GetVisibleSettings = self.objects[:count]
                self.engine.values['aac_identity_count'] = str(count)
                self.press('home')
                self.assertEqual(self.press('page_down'), min(20,count-1))
                self.assertEqual(self.press('end'), count-1)
                self.assertEqual(self.press('page_up'), max(0,count-21))

    def test_pages_from_help_and_final_actions(self):
        for key in ('page_up','page_down'):
            self.engine.values['aac_rules_focus'] = 'summary'
            self.assertEqual(self.press(key), 0)
            self.engine.values['aac_rules_focus'] = 'close'
            self.assertEqual(self.press(key), 80)

    def test_disabled_for_loading_empty_pending_edit_modifiers_and_modal(self):
        for variable, value in (('aac_rules_ready',''), ('aac_rules_nav','down'),
                                ('aac_rules_adjusting','rule_0'), ('aac_visible_rules_preset','yes'),
                                ('aac_window','bookmarks'), ('aac_identity_generation','g')):
            old = self.engine.values.get(variable,'')
            self.engine.values[variable] = value
            for key in ('home','end','page_up','page_down'):
                self.assertFalse(self.enabled('aac_semantic_rules_'+key), (variable,key))
            self.engine.values[variable] = old
        for modifier in ('IsAltDown','IsCtrlDown','IsShiftDown'):
            self.engine.environment[modifier] = True
            self.assertFalse(self.enabled('aac_semantic_rules_home'))
            self.engine.environment[modifier] = False
        self.game.GetVisibleSettings = []
        self.engine.values.update(aac_identity_count='0',aac_rules_ready='')
        self.assertFalse(self.enabled('aac_semantic_rules_end'))

    def test_pending_jump_cannot_cascade_or_use_changed_context(self):
        self.engine.run(self.blocks['aac_semantic_rules_page_down'], 'onclick')
        self.assertEqual(self.engine.values['aac_rules_cursor'], '0')
        self.assertFalse(self.enabled('aac_semantic_rules_page_down'))
        self.game.GetSelectedCategoryIndex = (0,1)
        self.engine.run(self.blocks['aac_rules_move_page_down'])
        self.assertEqual(self.engine.values['aac_rules_cursor'], '0')
        self.game.GetSelectedCategoryIndex = (0,0)
        self.engine.run(self.blocks['aac_rules_move_page_down'])
        self.assertEqual(self.engine.values['aac_rules_cursor'], '20')
        self.row(20)
        self.engine.run(self.blocks['aac_rules_move_page_down'])
        self.assertEqual(self.engine.values['aac_rules_cursor'], '20')

    def test_each_jump_has_one_fixed_receiver(self):
        for key in ('home','end','page_up','page_down'):
            receivers = [p for b in parse(self.source).descendants() for p in b.properties
                         if p.key=='shortcut' and p.value=='_'+key]
            self.assertEqual(len(receivers),1)


if __name__ == '__main__':
    unittest.main()
