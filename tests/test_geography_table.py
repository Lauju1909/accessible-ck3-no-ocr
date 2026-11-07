"""0.7.12: filas geográficas en localización y un solo cargador; equivalencia con 0.7.11."""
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
from geography_reference import compiled, execute, menu_data, open_lobby, public
from geography_table import entries, slots
from province_navigation import game_localization_hashes, murmur3
from test_gui_diagnostics import GuiEvaluator

SESSION = 'geography-table-test'


class GeographyTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = load_geography(GAME)
        cls.taken = game_localization_hashes(GAME)
        cls.table = entries(cls.geo, cls.taken)
        cls.loader_text = loaders(cls.geo, SESSION)
        cls.loader = compiled(cls.loader_text)

    def evaluator(self, vacant) -> GuiEvaluator:
        e = GuiEvaluator()
        # Una clave inexistente es un error: el cargador solo pide claves generadas.
        e.environment['Localize'] = self.table.__getitem__
        e.environment['GetTitleByKey'] = lambda key: SimpleNamespace(
            IsValid=key not in vacant.get('invalid', ()), HasHolder=key not in vacant.get('vacant', ()))
        return e

    def scenarios(self):
        duchies = {e.key for m in self.geo.menus.values() for e in m.entries if e.kind == 'duchy'}
        # Mitad de los ducados vacantes por hash, y algunos títulos no disponibles en la fecha.
        alternate = {key for key in duchies if murmur3(key) % 2}
        invalid = {key for key in duchies if murmur3(key) % 7 == 0}
        return (('todos con titular', {}), ('todos vacantes', {'vacant': duchies}),
                ('alternos y no disponibles', {'vacant': alternate, 'invalid': invalid}))

    def test_new_loader_writes_the_same_variables_as_0_7_11_in_every_menu(self):
        for label, vacant in self.scenarios():
            with self.subTest(escenario=label):
                new = self.evaluator(vacant)
                differences = []
                for menu in self.geo.menus.values():
                    old = self.evaluator(vacant)
                    execute(old, compiled(menu_data(self.geo, menu)))
                    open_lobby(new, SESSION, menu.key)
                    execute(new, self.loader)
                    self.assertEqual(new.values['aac_geo_loaded'], menu.key)
                    self.assertEqual(new.values['aac_geo_loading'], '')
                    expected, actual = public(old.values, self.geo, menu), public(new.values, self.geo, menu)
                    if any(e.kind == 'duchy' for e in menu.entries):
                        for row in candidates(self.geo, menu):
                            name = f'aac_geo_{menu.key}_{row.entry.identity}_present'
                            expected[name], actual[name] = old.values[name], new.values.get(name)
                    if expected != actual:
                        differences.append((menu.key, {k: (v, actual[k]) for k, v in expected.items() if actual[k] != v}))
                self.assertEqual(differences[:3], [])

    def test_reload_after_vacancy_change_rebuilds_rows(self):
        # Volver al mismo menú con otra fecha no deja filas ni casillas de la carga anterior.
        menu = next(m for m in self.geo.menus.values() if any(e.kind == 'duchy' for e in m.entries)
                    and len(candidates(self.geo, m)) > 10)
        duchies = {e.key for e in menu.entries if e.kind == 'duchy'}
        vacant = {'vacant': set(duchies)}
        e = self.evaluator(vacant)
        open_lobby(e, SESSION, menu.key)
        execute(e, self.loader)
        vacant['vacant'].clear()
        open_lobby(e, SESSION, menu.key)
        execute(e, self.loader)
        old = self.evaluator({})
        execute(old, compiled(menu_data(self.geo, menu)))
        self.assertEqual(public(e.values, self.geo, menu), public(old.values, self.geo, menu))

    def test_stale_or_foreign_load_writes_nothing_of_the_menu(self):
        e = self.evaluator({})
        open_lobby(e, SESSION, 'root')
        e.values['aac_geo_menu'] = next(iter(k for k in self.geo.menus if k != 'root'))
        execute(e, self.loader)
        self.assertFalse([k for k in e.values if k.startswith('aac_geo_root_')])
        self.assertEqual(e.values['aac_geo_loaded'], '')
        self.assertEqual(e.values['aac_geo_loading'], 'root')

    def test_keys_avoid_every_game_hash_and_each_other(self):
        hashes = [murmur3(key) for key in self.table]
        self.assertEqual(len(hashes), len(set(hashes)))
        self.assertFalse(set(hashes) & self.taken)
        self.assertTrue(all(value for value in self.table.values()))
        # Algunos menús necesitan otra sal en CK3 1.20.0.3.
        self.assertGreater(sum(1 for key, value in self.table.items() if key.startswith('aac_gs_') and value != 'a'), 0)

    def test_single_loader_stays_small(self):
        # 0.7.11: 1.290 estados y 146.698 sentencias (unos 4,2 GB en CK3).
        self.assertEqual(self.loader_text.count('state = {'), 1)
        self.assertEqual(slots(self.geo), 62)
        self.assertLess(len(self.loader), 2000)


if __name__ == '__main__':
    unittest.main()
