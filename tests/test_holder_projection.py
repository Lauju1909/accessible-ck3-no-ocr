"""Orden vivo contra Inglaterra 1066 observada y relaciones originales de CK3."""
from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from geography_gui import loaders
from geography_inventory import load_geography
from geography_projection import candidates
from geography_reference import compiled, execute, open_lobby
from geography_table import entries
from test_gui_diagnostics import GuiEvaluator

SESSION = 'holder-projection-test'


class HolderProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = load_geography(GAME)
        england = next(e for e in cls.geo.menus['r_world_europe_west_britannia'].entries if e.key == 'k_england')
        cls.menu = cls.geo.menus[england.child]
        # 0.7.12: el cargador genérico lee las filas de la localización.
        cls.table = entries(cls.geo, set())
        cls.loader = compiled(loaders(cls.geo, SESSION))

    def setUp(self):
        self.vacant = {'d_cornwall', 'd_gloucester', 'd_somerset'}
        self.e = GuiEvaluator()
        self.e.environment['GetTitleByKey'] = lambda key: SimpleNamespace(IsValid=True, HasHolder=key not in self.vacant)
        self.e.environment['Localize'] = self.table.__getitem__
        self.prefix = 'aac_geo_' + self.menu.key + '_'

    def load(self):
        open_lobby(self.e, SESSION, self.menu.key)
        execute(self.e, self.loader)

    def value(self, suffix):
        return self.e.values[self.prefix + suffix]

    def test_england_is_seven_held_duchies_then_ten_counties(self):
        self.load()
        expected = ['d_bedford', 'd_canterbury', 'd_hereford', 'd_lancaster', 'd_norfolk', 'd_northumberland', 'd_york',
                    'c_cornwall', 'c_devon', 'c_berkshire', 'c_gloucestershire', 'c_oxfordshire', 'c_wiltshire',
                    'c_dorset', 'c_hampton', 'c_isle_of_wight', 'c_somerset']
        self.assertEqual(self.value('count'), '17')
        row = self.value('first')
        actual = []
        for index in range(17):
            actual.append(row)
            self.assertEqual(self.value(row + '_position'), str(index + 1))
            self.assertEqual(self.value(row + '_up'), expected[max(0, index - 1)])
            self.assertEqual(self.value(row + '_page_up'), expected[0])
            self.assertEqual(self.value(row + '_page_down'), expected[-1])
            row = self.value(row + '_down')
        self.assertEqual(actual, expected)
        self.assertEqual(row, expected[-1])
        self.assertEqual(self.value('c_berkshire_origin'), 'd_gloucester')
        self.assertEqual(self.value('c_cornwall_child'), '')
        reached = set()
        for row in actual:
            child = self.value(row + '_child')
            reached.update(e.key for e in self.geo.menus[child].entries) if child else reached.add(row)
        self.assertEqual(len(reached), 40)
        expected_counties = {e.key for d in self.menu.entries for e in self.geo.menus[d.child].entries}
        self.assertEqual(reached, expected_counties)

    def test_reopen_rebuilds_both_directions_without_old_slots(self):
        self.load()
        self.vacant.clear()
        self.load()
        self.assertEqual(self.value('count'), '10')
        self.assertEqual(self.value('d_cornwall_position'), '3')
        self.assertEqual(self.value('c_cornwall_position'), '')
        self.assertEqual(self.value('slot_17'), '')
        self.vacant.update(e.key for e in self.menu.entries)
        self.load()
        self.assertEqual(self.value('count'), '40')
        first = self.value('first')
        self.assertEqual(self.value(first + '_page_down'), self.value('slot_21'))
        last = self.value('last')
        self.assertEqual(self.value(last + '_page_up'), self.value('slot_20'))

    def test_unavailable_duchy_is_preserved_and_partial_regions_do_not_leak(self):
        self.e.environment['GetTitleByKey'] = lambda key: SimpleNamespace(IsValid=False, HasHolder=False)
        self.load()
        self.assertEqual(self.value('count'), '10')
        # Toda promoción procede exclusivamente de los hijos del menú filtrado.
        for menu in self.geo.menus.values():
            for row in candidates(self.geo, menu):
                if row.origin:
                    parent = next(e for e in menu.entries if e.key == row.origin)
                    self.assertIn(row.entry, self.geo.menus[parent.child].entries)


if __name__ == '__main__':
    unittest.main()
