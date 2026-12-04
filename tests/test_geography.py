"""Jerarquía original, retornos GUI y mensajes; no acredita pulsaciones físicas."""
from __future__ import annotations

import ast
import re
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from control_model import parse_control
from geography_inventory import (TECHNICAL_WORLD_REGIONS, Region, Title, build_geography,
                                 exclusion_reason, load_geography)
from geography_gui import build
from geography_table import entries
from gui_source import parse
from keyboard_trace import KeyEdges
from lobby_accessibility import adapt_bookmarks, adapt_lobby, adapt_types, observers
from new_game import BOOKMARKS, protect_bookmarks
from setup_windows import adapt_bookmarks as adapt_windows
from test_gui_diagnostics import GuiEvaluator
from tutorial import adapt_tutorial
from window_navigation import PARENTS
from window_state import parse_transition

SESSION = 'geography-test'


def fixture():
    titles = {key: Title(key, parent, province) for key, parent, province in (
        ('k_one', None, None), ('d_one', 'k_one', None), ('c_one', 'd_one', None),
        ('b_one', 'c_one', 1), ('c_two', 'd_one', None), ('b_two', 'c_two', 2))}
    regions = {key: Region(key, subregions, members, provinces) for key, subregions, members, provinces in (
        ('yellow_river_region', (), (), (999,)),
        ('world', ('island', 'custom_fixture'), (), ()), ('island', (), (), (1,)),
        ('custom_fixture', (), ('c_two',), ()),
        ('overlap', ('island',), (), ()), ('sea', (), ('c_two',), (999,)))}
    return build_geography(regions, titles)


class InventoryTests(unittest.TestCase):
    def test_sort_counts_immediate_visible_subregions_and_preserves_ties(self):
        base = fixture()
        definitions = (
            ('leaf', ()), ('one', ('leaf',)), ('two', ('leaf', 'one')),
            ('custom_bridge', ('two',)),
            ('parent', ('leaf', 'one', 'custom_bridge')),
            ('tie', ('leaf', 'one', 'two')),
            ('independent', ()),
        )
        regions = {key: Region(key, children, ('c_one',), ()) for key, children in definitions}
        geo = build_geography(regions, base.titles)
        self.assertEqual([e.key for e in geo.menus['root'].entries], ['parent', 'tie', 'independent'])
        for key in ('parent', 'tie'):
            self.assertEqual([e.key for e in geo.menus['r_' + key].entries], ['two', 'one', 'leaf'])
        self.assertEqual([e.key for e in geo.menus['r_two'].entries], ['one', 'leaf'])
        # La misma tierra sin relación nativa no se elimina por solapamiento.
        self.assertEqual(geo.county_members['independent'], geo.county_members['parent'])

    def test_partial_kingdom_keeps_only_region_counties(self):
        geo = fixture()
        row = geo.menus['r_island'].entries[0]
        self.assertEqual(row.key, 'k_one')
        duchy = geo.menus[row.child].entries[0]
        self.assertEqual(duchy.key, 'd_one')
        self.assertEqual([e.key for e in geo.menus[duchy.child].entries], ['c_one'])
        self.assertEqual(geo.county_members['world'], {'c_one', 'c_two'})
        direct = geo.menus['r_world'].entries[1]
        self.assertEqual(geo.menus[geo.menus[direct.child].entries[0].child].entries[0].key, 'c_two')

    def test_empty_sea_is_hidden_without_assigning_fictitious_county(self):
        base = fixture()
        geo = build_geography({'sea': Region('sea', (), (), (999,))}, base.titles)
        self.assertFalse(geo.menus['root'].entries)
        self.assertNotIn('r_sea', geo.menus)
        self.assertEqual(geo.excluded_regions['sea'], 'no_navigable_territory')
        self.assertEqual(geo.non_county_provinces, (999,))

    def test_cycle_and_missing_reference_fail_closed(self):
        for regions in ({'a': Region('a', ('a',), (), ())}, {'a': Region('a', ('missing',), (), ())}):
            with self.assertRaises(ValueError):
                build_geography(regions, {})

    def test_all_actual_regions_and_counties_are_reachable_without_leaking_neighbors(self):
        geo = load_geography(GAME)
        self.assertEqual(len(geo.regions), 778)   # CK3 1.21.1 (1.20: 700)
        roots = {r.key for r in geo.menus['root'].entries}
        visible = {e.key for m in geo.menus.values() for e in m.entries if e.kind == 'region'}
        self.assertEqual(len(roots), 21)
        self.assertEqual(len(visible), 73)
        self.assertEqual(len(geo.excluded_regions), 705)
        self.assertIn('world_asia', roots)
        self.assertNotIn('world_asia_east', roots)
        self.assertNotIn('world_europe_west_britannia', roots)
        self.assertNotIn('world_europe_west_germania', roots)
        self.assertEqual(sum(key.endswith('_earthquake_region') for key in visible), 0)
        self.assertTrue({'world_asia', 'world_europe_west_britannia',
                         'world_europe_west_germania', 'world_europe_west'} <= visible)
        self.assertFalse({'world_asia_shiwei_steppe', 'world_africa_north_east',
                          'great_yuan_de_jure_region', 'paddy_fields_region',
                          'sea_baltic_sea', 'sea_english_channel', 'sea_irish_sea'} & visible)
        self.assertTrue(all(geo.county_members[key] for key in visible))
        self.assertEqual(visible, set(geo.regions) - geo.excluded_regions.keys())
        self.assertFalse(any(e.key in geo.excluded_regions for m in geo.menus.values()
                             for e in m.entries if e.kind == 'region'))
        self.assertFalse(any('r_' + key in geo.menus for key in geo.excluded_regions))
        cache = {}

        def reachable(key):
            if key not in cache:
                cache[key] = frozenset(c for entry in geo.menus[key].entries
                    for c in (reachable(entry.child) if entry.child else (entry.key,)))
            return cache[key]

        for key in visible:
            self.assertEqual(reachable('r_' + key), geo.county_members[key], key)
        self.assertEqual(reachable('root'), frozenset(c for key in visible for c in geo.county_members[key]))
        visited = set()
        def visit(key):
            if key in visited:
                return
            visited.add(key)
            for entry in geo.menus[key].entries:
                if entry.child:
                    visit(entry.child)
        visit('root')
        self.assertEqual(visited, set(geo.menus))

    def test_requested_patterns_and_unrelated_keys(self):
        excluded = ('hunt_animal_bear', 'custom_aragonese', 'seasonal_region_winter',
                    'arab_nomad_area', 'et_867_toledo_region', 'et_1066_toledo_region',
                    'et_1178_toledo_region', 'tgp_ba_region', 'global_flood_region',
                    'material_test', 'graphical_east_asia', 'yellow_river_region',
                    'yangtze_river_region', 'pearl_river_region', 'amur_river_region',
                    'special_mongol_empire_start_region', 'ghw_region_finland_&_estonia',
                    'dlc_tgp_mainland_southeast_asia_region', 'heritage_test', 'mpo_test', 'cp4_test',
                    'world_asia_shiwei_steppe', 'world_africa_north_east',
                    'world_asia_southeast_islands_weak_earthquake_region',
                    'himalaya_earthquake_region', 'great_yuan_de_jure_region',
                    'togskol_khanatede_jure_region', 'paddy_fields_region',
                    'board_game_fidchell_region', 'sea_mediterranean_sea',
                    'sea_atlantic_ocean', 'sea_north_atlantic')
        for key in excluded:
            with self.subTest(key=key):
                self.assertIsNotNone(exclusion_reason(key))
        for key in ('world_asia', 'world_europe_west_britannia', 'world_europe_west_germania',
                    'world_europe_west',
                    'asia', 'sea_black_sea', 'sea_red_sea', 'israel_region', 'my_world_land',
                    'global_flood_region_extra', 'river_valley', 'arab_nomad_area_extra',
                    'himalaya_earthquake_region_extra', 'paddy_fields_region_extra'):
            with self.subTest(key=key):
                self.assertIsNone(exclusion_reason(key))

    def test_hidden_nested_groups_preserve_territory_and_visible_descendants(self):
        base = fixture()
        regions = dict(base.regions)
        regions['world'] = Region('world', ('custom_outer', 'island'), (), ())
        regions['custom_outer'] = Region('custom_outer', ('special_inner',), ('c_two',), ())
        regions['special_inner'] = Region('special_inner', ('island',), ('c_two',), ())
        geo = build_geography(regions, base.titles)
        self.assertEqual([e.key for e in geo.menus['r_world'].entries], ['island', 'k_one'])
        self.assertEqual(geo.county_members['world'], {'c_one', 'c_two'})
        kingdom = geo.menus['r_world'].entries[1]
        duchy = geo.menus[kingdom.child].entries[0]
        self.assertEqual([e.key for e in geo.menus[duchy.child].entries], ['c_two'])
        self.assertEqual([e.key for e in geo.menus['root'].entries], ['world', 'overlap', 'sea'])

    def test_empty_chains_are_hidden_and_indirect_territories_remain(self):
        base = fixture()
        regions = dict(base.regions)
        regions.update({
            'empty_sea': Region('empty_sea', (), (), (999,)),
            'empty_parent': Region('empty_parent', ('empty_sea',), (), ()),
            'empty_grandparent': Region('empty_grandparent', ('empty_parent',), (), ()),
            'mixed': Region('mixed', ('empty_parent', 'custom_fixture'), (), ()),
        })
        geo = build_geography(regions, base.titles)
        for key in ('empty_sea', 'empty_parent', 'empty_grandparent'):
            self.assertEqual(geo.excluded_regions[key], 'no_navigable_territory')
            self.assertNotIn('r_' + key, geo.menus)
        self.assertEqual([e.key for e in geo.menus['r_mixed'].entries], ['k_one'])
        self.assertEqual(geo.county_members['mixed'], {'c_two'})
        self.assertIn('sea', [e.key for e in geo.menus['root'].entries])

    def test_hidden_definitions_still_validate_cycles_and_missing_references(self):
        for child in ('custom_loop', 'missing'):
            with self.subTest(child=child), self.assertRaises(ValueError):
                build_geography({'custom_loop': Region('custom_loop', (child,), (), ())}, {})

    def test_technical_world_keys_are_unlocalized_in_all_nine_game_languages(self):
        geo = load_geography(GAME)
        world_keys = {key for key in geo.regions if key.startswith('world_')}
        pattern = re.compile(r'^\s*(world_[A-Za-z0-9_]+):', re.MULTILINE)
        for language in ('english', 'french', 'german', 'japanese', 'korean',
                         'polish', 'russian', 'simp_chinese', 'spanish'):
            with self.subTest(language=language):
                directory = GAME / 'game/localization' / language
                files = tuple(directory.rglob('*.yml'))
                self.assertTrue(files)
                localized = {key for file in files
                             for key in pattern.findall(file.read_text(encoding='utf-8-sig'))}
                self.assertEqual(world_keys - localized, TECHNICAL_WORLD_REGIONS)
                for key in ('world_europe_west_britannia', 'world_europe_west_germania',
                            'world_europe_west'):
                    self.assertIn(key, localized)
                    self.assertIsNone(exclusion_reason(key))


class GeographyGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = fixture()
        source, cls.contracts = build(cls.geo, SESSION)
        cls.tree = parse(source)
        cls.blocks = {b.get('name'): b for b in cls.tree.descendants() if b.get('name')}

    def setUp(self):
        self.e = GuiEvaluator()
        self.animations = []
        self.e.environment.update(GameIsMultiplayer=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            GetTitleByKey=lambda key: SimpleNamespace(IsValid=True, HasHolder=True, GetNameNoTooltip=key),
            GetAllGeographicalRegions=list(self.geo.regions), GetDataModelSize=len,
            EqualTo_int32=lambda a, b: a == int(b.removeprefix('(int32)')),
            PdxGuiWidget=SimpleNamespace(AccessParent=SimpleNamespace(TriggerAnimation=self.animations.append)), NOP=None,
            # 0.7.12: filas en localización; una clave inexistente falla.
            Localize=entries(self.geo, set()).__getitem__)
        self.e.values.update(aac_lobby_session=SESSION, aac_lobby_active='yes', aac_geo_open='yes',
            aac_window='geography', aac_generation='gg', aac_revision='r', aac_geo_menu='root')
        self.load()

    def evaluate(self, expression):
        return eval(expression[1:-1], {'__builtins__': {}}, self.e.environment)

    def state(self, name):
        block = self.blocks[name]
        return block if block.kind == 'state' else next(c for c in block.children if c.get('name') == '_show')

    def load(self):
        self.e.run(self.state('aac_geo_request_menu'))
        self.e.run(self.blocks[self.animations.pop()])

    def key(self, key):
        button = self.blocks['aac_geo_' + key]
        self.assertTrue(self.evaluate(button.get('enabled')), key)
        self.e.run(button, 'onclick')
        if key in ('enter', 'back', 'escape'):
            self.e.run(self.state('aac_geo_deferred_' + key))
        if self.e.values['aac_geo_open'] == 'yes' and self.e.values.get('aac_geo_loaded') != self.e.values['aac_geo_menu']:
            self.load()

    def test_enter_all_tiers_and_back_restore_exact_identities(self):
        route = []
        for _ in range(4):
            route.append((self.e.values['aac_geo_menu'], self.e.values['aac_geo_cursor']))
            self.key('enter')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'c_one')
        self.assertEqual(self.e.values['aac_geo_leaf'], '')
        self.key('enter')
        self.assertEqual(self.e.values['aac_geo_leaf'], 'yes')
        for expected in reversed(route):
            self.key('back')
            self.assertEqual((self.e.values['aac_geo_menu'], self.e.values['aac_geo_cursor']), expected)
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_open'], '')

    def test_shared_subregion_returns_to_the_route_used(self):
        self.key('down')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_overlap')
        self.key('enter')
        self.key('enter')
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_menu'], 'r_overlap')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_island')
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_overlap')

    def test_last_region_and_root_reset_allow_return(self):
        self.key('end')
        self.key('enter')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'k_one')
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_sea')
        self.key('root')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_world')

    def test_return_during_load_ignores_stale_loader_and_loads_parent(self):
        self.e.run(self.blocks['aac_geo_enter'], 'onclick')
        self.e.run(self.state('aac_geo_deferred_enter'))
        self.e.run(self.state('aac_geo_request_menu'))
        stale = self.animations.pop()
        self.e.run(self.blocks['aac_geo_back'], 'onclick')
        self.e.run(self.state('aac_geo_deferred_back'))
        self.assertEqual(self.e.values['aac_geo_loading'], '')
        self.e.run(self.blocks[stale])
        self.assertEqual(self.e.values['aac_geo_loaded'], '')
        self.load()
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_world')

    def test_stale_generation_callback_cannot_enter(self):
        self.e.run(self.blocks['aac_geo_enter'], 'onclick')
        self.e.values['aac_generation'] += 'g'
        self.e.run(self.state('aac_geo_deferred_enter'))
        self.assertEqual(self.e.values['aac_geo_menu'], 'root')

    def test_session_modal_and_multiplayer_disable_shortcuts_and_mutations(self):
        for name, value in (('aac_lobby_session', 'old'), ('aac_window', 'rules'), ('aac_geo_open', '')):
            saved = self.e.values[name]
            self.e.values[name] = value
            self.assertFalse(self.evaluate(self.blocks['aac_geo_down'].get('enabled')))
            self.e.run(self.blocks['aac_geo_down'], 'onclick')
            self.assertEqual(self.e.values['aac_geo_cursor'], 'region_world')
            self.e.values[name] = saved
        self.e.environment['GameIsMultiplayer'] = True
        self.assertFalse(self.evaluate(self.blocks['aac_geo_down'].get('enabled')))

    def test_incompatible_world_blocks_navigation_but_not_back(self):
        self.e.environment['GetAllGeographicalRegions'] = []
        self.assertFalse(self.evaluate(self.blocks['aac_geo_enter'].get('enabled')))
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_open'], '')

    def test_filtered_size_is_not_used_as_engine_compatibility_count(self):
        self.assertEqual(len(self.geo.regions), 6)
        self.assertEqual(self.e.values['aac_geo_root_count'], '3')
        self.assertTrue(self.evaluate(self.blocks['aac_geo_enter'].get('enabled')))
        self.e.environment['GetAllGeographicalRegions'] = ['world', 'island', 'overlap', 'sea']
        self.assertFalse(self.evaluate(self.blocks['aac_geo_enter'].get('enabled')))
        self.assertFalse(any('region_yellow_river_region' in key or 'region_custom_fixture' in key
                             for key in self.contracts))

    def test_localized_names_do_not_change_filtered_navigation(self):
        for label in ('Mundo', 'World', 'Welt', '世界'):
            with self.subTest(label=label):
                self.key('home')
                self.e.environment['GeographicalRegion'] = SimpleNamespace(GetNameNoTooltip=label)
                self.e.run(self.state('aac_control_geography_region_publisher'))
                message = self.e.values['aac_bm_pending'].split('AAC5|', 1)[1].split('|AAC_END|', 1)[0]
                item = parse_control(message.encode(), SESSION, self.contracts)
                self.assertEqual(item.name, 'Región. ' + label)
                self.assertEqual(item.value, '1 de 3')
                self.assertEqual(item.identity, 'aac_geography/root/region_world')
                self.key('down')
                self.assertEqual(self.e.values['aac_geo_cursor'], 'region_overlap')

    def test_all_regions_filtered_announces_empty_and_allows_back(self):
        self.geo = build_geography({'yellow_river_region': self.geo.regions['yellow_river_region']},
                                   self.geo.titles)
        source, self.contracts = build(self.geo, SESSION)
        self.blocks = {b.get('name'): b for b in parse(source).descendants() if b.get('name')}
        self.setUp()
        self.assertEqual(self.e.values['aac_geo_root_count'], '0')
        self.assertEqual(self.e.values['aac_geo_cursor'], '')
        producer = self.blocks['aac_control_geography_empty_publisher']
        self.e.values['aac_bm_transport_pulse'] = 'yes'
        self.assertTrue(self.evaluate(producer.get('visible')))
        self.e.run(self.state('aac_control_geography_empty_publisher'))
        message = self.e.values['aac_bm_pending'].split('AAC5|', 1)[1].split('|AAC_END|', 1)[0]
        item = parse_control(message.encode(), SESSION, self.contracts)
        self.assertIn('no contiene', item.value)
        self.key('back')
        self.assertEqual(self.e.values['aac_geo_open'], '')

    def test_page_and_edges_do_not_wrap(self):
        self.key('page_down')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_sea')
        self.key('down')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_sea')
        self.key('page_up')
        self.key('up')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'region_world')

    def test_live_region_and_holder_messages_match_protocol_contract(self):
        self.e.environment['GeographicalRegion'] = SimpleNamespace(GetNameNoTooltip='Mundo')
        self.e.run(self.state('aac_control_geography_region_publisher'))
        message = self.e.values['aac_bm_pending'].split('AAC5|', 1)[1].split('|AAC_END|', 1)[0]
        item = parse_control(message.encode(), SESSION, self.contracts)
        self.assertEqual(item.name, 'Región. Mundo')
        self.assertEqual(item.value, '1 de 3')
        self.key('enter')
        self.key('enter')
        self.e.environment['Title'] = SimpleNamespace(IsValid=True, HasHolder=True,
            GetNameNoTooltip='Reino vivo', GetHolder=SimpleNamespace(GetUINameNoTooltip='Titular vivo'))
        self.e.run(self.state('aac_control_geography_holder_publisher'))
        message = self.e.values['aac_bm_pending'].split('AAC5|', 1)[1].split('|AAC_END|', 1)[0]
        item = parse_control(message.encode(), SESSION, self.contracts)
        self.assertEqual(item.name, 'Reino. Reino vivo')
        self.assertIn('Titular vivo', item.value)
        self.e.environment['Title'] = SimpleNamespace(IsValid=False)
        self.e.run(self.state('aac_control_geography_unavailable_publisher'))
        message = self.e.values['aac_bm_pending'].split('AAC5|', 1)[1].split('|AAC_END|', 1)[0]
        item = parse_control(message.encode(), SESSION, self.contracts)
        self.assertIn('no disponible', item.value)
        self.assertEqual(item.actions, ('activate',))
        self.key('enter')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'd_one')

    def test_expressions_compile_and_navigation_has_no_campaign_action(self):
        for block in self.tree.descendants():
            for prop in block.properties:
                if prop.value.startswith('['):
                    ast.parse(prop.value[1:-1], mode='eval')
                    self.assertNotIn('LobbyView.Start', prop.value)
                    self.assertNotIn('LobbyView.Ready', prop.value)


class LobbyGuiTests(unittest.TestCase):
    def test_native_lobby_lifecycle_g_and_window_transport(self):
        source, _ = adapt_lobby((GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig'), fixture(), SESSION)
        tree = parse(source)
        root = tree.children[0]
        e = GuiEvaluator()
        e.environment.update(GameIsMultiplayer=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)
        e.values.update(aac_generation='gg')
        root = next(b for b in tree.descendants() if b.get('name') == 'aac_lobby_bridge')
        e.run(root, 'oncreate')
        initialize = next(b for b in root.children if b.get('name') == 'aac_lobby_initialize')
        self.assertEqual(initialize.get('trigger_on_create'), 'yes')
        self.assertEqual(e.values['aac_lobby_active'], '')
        e.run(initialize)
        self.assertEqual(e.values['aac_lobby_active'], 'yes')
        self.assertNotIn('aac_bookmarks_active', e.values)
        self.assertNotIn('aac_active', e.values)
        blocks = {b.get('name'): b for b in tree.descendants() if b.get('name')}
        def run(name):
            e.run(next(b for b in blocks[name].children if b.get('name') == '_show'))
        run('aac_lobby_observer_lobby')
        run('aac_lobby_emitter')
        self.assertIn('|r|lobby|AAC_END|', e.commands[-1])
        self.assertEqual(e.values['aac_window_pending'], '')
        self.assertTrue(eval(blocks['aac_geo_open'].get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        e.run(blocks['aac_geo_open'], 'onclick')
        self.assertEqual(e.values['aac_geo_open'], 'yes')
        run('aac_lobby_observer_geography')
        run('aac_lobby_emitter')
        self.assertIn('|r|lobby>geography|AAC_END|', e.commands[-1])
        e.run(next(b for b in root.children if b.get('name') == '_hide'), 'on_start')
        self.assertEqual(e.values['aac_lobby_active'], '')
        self.assertEqual(e.values['aac_lobby_requested'], '')
        self.assertEqual(e.values['aac_geo_open'], '')
        e.environment['PdxGuiWidget'] = SimpleNamespace(TriggerAnimation=lambda _: e.run(initialize))
        shown = next(b for b in root.children if b.get('name') == '_show')
        e.run(shown, 'on_start')
        e.run(shown)
        self.assertEqual(e.values['aac_lobby_active'], 'yes')

    def test_bridge_uses_template_slot_and_independent_load_marker(self):
        source, _ = adapt_lobby((GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig'), fixture(), SESSION)
        tree = parse(source)
        bridge = next(b for b in tree.descendants() if b.get('name') == 'aac_lobby_bridge')
        self.assertEqual(bridge.parent.kind, '"aac_lobby_accessibility"')
        template = parse(adapt_types((GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig')))
        self.assertEqual(sum(b.kind == '"aac_lobby_accessibility"' for b in template.descendants()), 1)
        self.assertTrue(any('AAC_LOBBY1' in p.value for p in bridge.properties if p.key == 'oncreate'))
        e = GuiEvaluator()
        e.environment['GameIsMultiplayer'] = True
        self.assertFalse(eval(bridge.get('visible')[1:-1], {'__builtins__': {}}, e.environment))
        e.run(bridge, 'oncreate')
        e.run(next(b for b in bridge.children if b.get('name') == 'aac_lobby_initialize'))
        self.assertEqual(e.values['aac_lobby_active'], '')
        self.assertIn('created', e.commands[0])
        self.assertIn('initialization_skipped', e.commands[-1])

    def test_initialization_does_not_run_twice_or_after_hide(self):
        source, _ = adapt_lobby((GAME / 'game/gui/multiplayer_lobby.gui').read_text(encoding='utf-8-sig'), fixture(), SESSION)
        bridge = next(b for b in parse(source).descendants() if b.get('name') == 'aac_lobby_bridge')
        initialize = next(b for b in bridge.children if b.get('name') == 'aac_lobby_initialize')
        hidden = next(b for b in bridge.children if b.get('name') == '_hide')
        e = GuiEvaluator()
        e.environment['GameIsMultiplayer'] = False
        e.run(bridge, 'oncreate')
        e.run(initialize)
        e.values['aac_geo_open'] = 'yes'
        e.run(initialize)
        self.assertEqual(e.values['aac_geo_open'], 'yes')
        self.assertIn('initialization_skipped', e.commands[-1])
        e.run(hidden, 'on_start')
        e.run(initialize)
        self.assertEqual(e.values['aac_lobby_active'], '')
        self.assertEqual(e.values['aac_geo_open'], '')

    def test_other_label_uses_live_date_without_nested_localize(self):
        source = adapt_windows(adapt_tutorial(protect_bookmarks((GAME / BOOKMARKS).read_text(encoding='utf-8-sig')),
                                               SESSION, '', collections=True), SESSION)
        source, _ = adapt_bookmarks(source, SESSION)
        tree = parse(source)
        producer = next(b for b in tree.descendants() if b.get('name') == 'aac_control_bookmarks_other_publisher')
        expressions = '\n'.join(p.value for b in producer.descendants() for p in b.properties)
        self.assertNotIn("Localize('PICK_ANY_CHARACTER')", expressions)
        self.assertIn('GameSetup.GetSelectedDate.GetStringLong', expressions)
        self.assertIn('Elegir otro personaje', expressions)

    def test_key_trace_records_g_and_backspace_only_when_enabled_and_foreground(self):
        self.assertIsNone(KeyEdges().observe(0x47, 0x100, True))
        trace = KeyEdges(geography=True)
        self.assertIsNone(trace.observe(0x47, 0x100, False))
        self.assertEqual(trace.observe(0x47, 0x100, True)['key'], 'g')
        self.assertTrue(trace.observe(0x47, 0x100, True)['repeat'])
        self.assertEqual(trace.observe(0x08, 0x100, True)['key'], 'backspace')

    def test_start_controls_are_disabled_only_for_accessible_lobby(self):
        source = adapt_types((GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig'))
        tree = parse(source)
        starts = [b for b in tree.descendants() if any(p.value in ('[LobbyView.Start]', '[LobbyView.Ready]') for p in b.properties)]
        self.assertEqual(len(starts), 2)
        for block in starts:
            self.assertIn("GameIsMultiplayer", block.get('enabled'))
            e = GuiEvaluator()
            e.environment.update(GameIsMultiplayer=False, LobbyView=SimpleNamespace(CanStart=True, CanControl=lambda _: True),
                                 Character=SimpleNamespace(GetPlayable='ruler', IsRuler=True))
            self.assertFalse(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, e.environment))
        back = next(b for b in tree.descendants() if b.kind == 'button_standard_back' and 'aac_geo_open' in (b.get('enabled') or ''))
        self.assertIn('LobbyView.CanGoBack', back.get('enabled'))
        self.assertEqual(back.get('shortcut'), 'close_window')

    def test_window_transition_and_stale_observer(self):
        tree = parse(observers(SESSION))
        geo = next(b for b in tree.children if b.get('name') == 'aac_lobby_observer_geography')
        state = next(b for b in geo.children if b.get('name') == '_show')
        e = GuiEvaluator()
        e.environment['GameIsMultiplayer'] = False
        e.values.update(aac_lobby_session=SESSION, aac_lobby_active='yes', aac_geo_open='yes', aac_generation='gg')
        e.run(state)
        message = e.values['aac_window_pending'].split('AACW1|')[1].split('|AAC_END|')[0]
        self.assertEqual(parse_transition(message.encode(), SESSION, PARENTS).path, ('lobby', 'geography'))
        e.values['aac_geo_open'] = ''
        saved = e.values['aac_generation']
        e.run(state)
        self.assertEqual(e.values['aac_generation'], saved)

    def test_choose_dispatch_preserves_native_order_and_revalidates_generation(self):
        source = adapt_windows(adapt_tutorial(protect_bookmarks((GAME / BOOKMARKS).read_text(encoding='utf-8-sig')),
                                               SESSION, '', collections=True), SESSION)
        source, _ = adapt_bookmarks(source, SESSION)
        block = next(b for b in parse(source).descendants() if b.get('name') == 'aac_choose_other_dispatch')
        state = next(b for b in block.children if b.get('name') == '_show')
        e = GuiEvaluator()
        called = []
        e.environment.update(IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            GameSetup=SimpleNamespace(ShouldShowTutorialPrompt=False, IsCurrentBookmarkPlayable=True),
            PdxGuiTriggerAllAnimations=called.append)
        e.values.update(aac_bookmarks_active='yes', aac_bookmarks_focus='other', aac_window='bookmarks',
            aac_generation='gg', aac_choose_generation='g', aac_choose_pending='yes')
        e.run(state)
        self.assertEqual(called, ['aac_choose_noop'] * 3)
        called.clear()
        e.values['aac_choose_generation'] = 'gg'
        e.run(state)
        self.assertEqual(called, ['bookmarks_game_start', 'bookmarks_hide_selected_character', 'bookmarks_game_start_any_character'])
        self.assertEqual(e.values['aac_lobby_requested'], SESSION)
        self.assertEqual(e.values['aac_lobby_active'], 'yes')
        self.assertNotIn('aac_bookmarks_active', e.values)


if __name__ == '__main__':
    unittest.main()
