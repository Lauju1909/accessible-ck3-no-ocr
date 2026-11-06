"""Provincias 0.2.7: condado enfocado, diez vecinas desde el norte y apertura nativa (0.4: con su gobernante)."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from event_accessibility import OUTBOXES, campaign_emitter
from gui_source import parse
from keyboard_trace import KeyEdges
from protocol import Decoder
from province_model import LocationMap, ProvinceMessage, location_text
import province_navigation as provinces
from test_gui_diagnostics import GuiEvaluator

SESSION = 'province-test'
NAMES = {'c_mainz': 'Condado de Maguncia', 'c_frankfurt': 'Condado de Fráncfort',
         'c_kaiserslautern': 'Condado de Kaiserslautern'}
LOCALIZED = {'sea_dover': 'Estrecho de Dover'}
HOLDERS = {'c_mainz': 'Arzobispo Siegfried de Maguncia', 'c_frankfurt': 'Conde Ludwig', 'c_kaiserslautern': 'tú'}


PANNED = []


class Located(SimpleNamespace):
    """Provincia de prueba: leer PanCameraTo (una función de la GUI, sin paréntesis) registra el desplazamiento."""
    @property
    def PanCameraTo(self):
        PANNED.append(self.Self)


def province(identifier, county, name, culture, faith, holder, slots=()):
    """slots: lista de (destino, baronía, rumbo) por casilla desde la 1."""
    title = SimpleNamespace(GetKey=county, GetNameNoTooltip=name,
                            GetHolder=SimpleNamespace(GetUINameNoTooltip=holder))
    custom = {}
    for slot in provinces.SLOTS:
        target, barony, direction = slots[slot - 1] if slot <= len(slots) else ('none', 'none', 'none')
        custom[provinces.custom_name('target', slot)] = target
        custom[provinces.custom_name('barony', slot)] = barony
        custom[provinces.custom_name('direction', slot)] = direction
    barony = 'b_' + county[2:]
    return Located(GetID=identifier, Custom=custom.__getitem__, Self=f'provincia {barony}',
        GetTitle=SimpleNamespace(GetKey=barony),
        GetCounty=SimpleNamespace(GetTitle=title, GetCulture=SimpleNamespace(GetNameNoTooltip=culture),
                                  GetFaith=SimpleNamespace(GetNameNoTooltip=faith)))


class ProvinceGuiTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.opened = []
        PANNED.clear()
        self.capital = province(2729, 'c_kaiserslautern', 'Condado de Kaiserslautern', 'franconia',
            'catolicismo', 'tú', [('c_mainz', 'b_mainz', 'n'), ('sea_dover', 'none', 'ne:sea'),
                                  ('c_frankfurt', 'b_frankfurt', 'e:mar')])

        def title(key):
            self.assertNotIn(key, ('none', 'sea_dover'), 'GetTitleByKey recibió una clave no válida.')
            return SimpleNamespace(GetNameNoTooltip=NAMES.get(key, ''),
                                   GetHolder=SimpleNamespace(GetUINameNoTooltip=HOLDERS.get(key, '')),
                                   GetProvince=self.provinces.get(key) or Located(Self=f'provincia {key}'))
        self.provinces = {'b_kaiserslautern': self.capital}
        self.e.environment.update(HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False,
            IsPauseMenuShown=False, IsAltDown=False, IsCtrlDown=True, IsShiftDown=True,
            GetPlayer=SimpleNamespace(GetCapitalLocation=self.capital, IsValid=True), UIntToString=str,
            GetTitleByKey=title, Localize=lambda key: LOCALIZED.get(key, key),
            OpenGameViewData=lambda view, target: self.opened.append((view, target)),
            HoldingView=SimpleNamespace(GetProvince=self.capital))
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.hud = {b.get('name'): b for b in parse(provinces.hud_widgets(SESSION)).descendants() if b.get('name')}
        self.view = {b.get('name'): b for b in parse(provinces.view_widgets(SESSION)).descendants() if b.get('name')}
        self.decoder = Decoder(SESSION, {}, province=True)

    def state(self, blocks, widget, name):
        return next(b for b in blocks[widget].children if b.kind == 'state' and b.get('name') == name)

    def visible(self, blocks, widget):
        return eval(blocks[widget].get('visible')[1:-1], {'__builtins__': {}}, self.e.environment)

    def enabled(self, button):
        return eval(self.hud[button].get('enabled')[1:-1], {'__builtins__': {}}, self.e.environment)

    def press(self, button):
        query = button == 'aac_province_query'
        saved = {k: self.e.environment[k] for k in ('IsAltDown', 'IsCtrlDown', 'IsShiftDown')}
        if query:
            self.e.environment.update(IsAltDown=True, IsCtrlDown=False, IsShiftDown=False)
        self.assertTrue(self.enabled(button))
        self.e.run(self.hud[button], 'onclick')
        self.e.environment.update(saved)

    def run_producers(self, blocks=None, prefix='aac_province_focus'):
        """Ejecuta el único productor visible; devuelve el mensaje publicado o None."""
        blocks = blocks or self.hud
        live = [n for n in blocks if n.startswith(prefix) and blocks[n].kind == 'widget'
                and n not in ('aac_province_view', 'aac_province_navigation') and self.visible(blocks, n)]
        self.assertLessEqual(len(live), 1, live)
        if not live:
            return None
        before = self.e.values.get(provinces.OUTBOX)
        self.e.run(self.state(blocks, live[0], '_show'))
        self.assertFalse(self.visible(blocks, live[0]))
        self.assertEqual(self.e.commands, [])
        wire = self.e.values.get(provinces.OUTBOX)
        if not wire or wire == before:
            return None
        items = self.decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(self.decoder.errors, [])
        return items[0]

    def open(self):
        if not self.visible(self.hud, 'aac_province_opener'):
            return False
        self.e.run(self.state(self.hud, 'aac_province_opener', '_show'))
        return True

    def test_alt_x_reads_capital_county_and_keeps_tu(self):
        self.press('aac_province_query')
        item = self.run_producers()
        self.assertIsInstance(item, ProvinceMessage)
        self.assertEqual((item.kind, item.source, item.slot, item.county_key),
                         ('query', 'focus', '-', 'c_kaiserslautern'))
        self.assertEqual(item.speech, 'Condado de Kaiserslautern. Cultura: franconia. Rito: catolicismo. Gobernante: tú.')

    def test_second_alt_x_opens_the_capital_view_and_releasing_alt_disarms(self):
        """0.5.2 (run 9dd87e2f): con Alt mantenido, la segunda pulsación abre la vista de la capital."""
        self.capital.Self = 'capital'
        self.press('aac_province_query')
        self.assertEqual(self.e.values['aac_province_request'], 'query')
        self.assertEqual(self.run_producers().kind, 'query')
        self.press('aac_province_query')
        self.assertEqual(self.e.values['aac_province_request'], 'open_capital')
        # El abridor de la capital es un widget aparte de los productores de lectura (ninguno publica).
        self.assertIsNone(self.run_producers())
        self.e.run(self.state(self.hud, 'aac_province_capital_opener', '_show'))
        self.assertEqual(self.opened, [('holding_view', 'capital')])
        self.assertEqual(self.e.values['aac_province_request'], '')
        # Soltar Alt desarma: la siguiente pulsación vuelve a leer.
        self.e.environment.update(IsAltDown=False)
        self.e.run(self.state(self.hud, 'aac_province_navigation', 'aac_province_modifiers_step'))
        self.press('aac_province_query')
        self.assertEqual(self.e.values['aac_province_request'], 'query')

    def test_second_alt_x_with_the_view_open_only_repeats_the_reading(self):
        self.e.values['county_view_open'] = 'true'
        self.press('aac_province_query')
        self.press('aac_province_query')
        self.assertEqual(self.e.values['aac_province_request'], 'query')

    def test_ten_ctrl_shift_receivers_only_in_campaign_without_alt(self):
        names = [f'aac_province_slot_{k}' for k in '1234567890']
        self.assertEqual([n for n in names if n in self.hud], names)
        self.assertEqual(self.hud['aac_province_slot_0'].get('shortcut'), '_ctrl_shift_0')
        for focus in ('event', ''):
            self.e.values['aac_campaign_focus'] = focus
            self.assertFalse(self.enabled('aac_province_slot_5'))
        self.e.values['aac_campaign_focus'] = 'campaign'
        # Alt+1…0 pertenecen a los edificios en la vista de condado.
        self.e.environment.update(IsAltDown=True)
        self.assertFalse(self.enabled('aac_province_slot_1'))
        self.e.environment.update(IsAltDown=False, IsPauseMenuShown=True)
        self.assertFalse(self.enabled('aac_province_slot_1'))

    def test_first_press_announces_name_and_direction_second_opens_native_view(self):
        self.press('aac_province_slot_1')
        item = self.run_producers()
        self.assertEqual((item.kind, item.slot, item.speech), ('neighbor', '1', 'Condado de Maguncia, norte. Gobernante: Arzobispo Siegfried de Maguncia.'))
        self.assertFalse(self.open())
        self.press('aac_province_slot_1')
        # La selección válida no publica: la vista nueva se anunciará sola.
        self.assertIsNone(self.run_producers())
        self.assertTrue(self.open())
        self.assertEqual(self.opened, [('holding_view', 'provincia b_mainz')])
        self.assertEqual(self.e.values['aac_province_armed'], '')

    def test_strait_is_selectable_and_announced_by_sea(self):
        self.press('aac_province_slot_3')
        self.assertEqual(self.run_producers().speech, 'Condado de Fráncfort, este, por mar. Gobernante: Conde Ludwig.')
        self.press('aac_province_slot_3')
        self.run_producers()
        self.assertTrue(self.open())
        self.assertEqual(self.opened, [('holding_view', 'provincia b_frankfurt')])

    def test_sea_is_announced_and_never_opened(self):
        self.press('aac_province_slot_2')
        self.assertEqual(self.run_producers().speech, 'Estrecho de Dover, noreste.')
        self.press('aac_province_slot_2')
        self.assertEqual(self.run_producers().speech, 'Estrecho de Dover no se puede seleccionar.')
        self.assertFalse(self.open())

    def test_empty_slot_and_switching_slot_rearm(self):
        self.press('aac_province_slot_0')
        self.assertEqual(self.run_producers().speech, 'Sin vecina en esa posición.')
        self.press('aac_province_slot_1')
        self.assertEqual(self.run_producers().kind, 'neighbor')
        self.assertEqual(self.e.values['aac_province_armed'], '1')
        self.press('aac_province_slot_0')
        self.assertEqual(self.run_producers().kind, 'neighbor')
        self.assertFalse(self.open())

    def test_releasing_modifiers_disarms(self):
        self.press('aac_province_slot_1')
        self.run_producers()
        self.e.environment['IsShiftDown'] = False
        self.e.run(self.state(self.hud, 'aac_province_navigation', 'aac_province_modifiers_step'))
        self.e.environment['IsShiftDown'] = True
        self.press('aac_province_slot_1')
        self.assertEqual(self.run_producers().kind, 'neighbor')
        self.assertFalse(self.open())

    def test_quick_double_press_before_publication_still_opens(self):
        self.press('aac_province_slot_1')
        self.press('aac_province_slot_1')
        self.assertIsNone(self.run_producers())
        self.assertTrue(self.open())

    def mainz(self):
        mainz = province(2084, 'c_mainz', 'Condado de Maguncia', 'franconia', 'catolicismo', 'Arzobispo',
                         [('c_frankfurt', 'b_frankfurt', 'e')])
        self.provinces['b_mainz'] = mainz
        return mainz

    def view_step(self):
        self.e.run(self.state(self.view, 'aac_province_view', 'aac_province_view_step'))

    def test_open_view_announces_changed_county_once_and_slots_follow_the_focus(self):
        self.e.values['county_view_open'] = 'true'
        self.e.environment['HoldingView'] = SimpleNamespace(GetProvince=self.mainz())
        self.view_step()
        self.assertIsNone(self.run_producers())
        item = self.run_producers(self.view, 'aac_province_view')
        self.assertEqual((item.kind, item.source, item.county_key), ('view', 'view', 'c_mainz'))
        # El foco sigue a la vista: las vecinas se calculan desde Maguncia con un solo productor.
        self.assertEqual(self.e.values['aac_province_focus'], 'b_mainz')
        self.press('aac_province_slot_1')
        self.assertEqual(self.run_producers().speech, 'Condado de Fráncfort, este. Gobernante: Conde Ludwig.')
        self.view_step()
        self.assertEqual(self.e.values['aac_province_request'], '')

    def test_selecting_a_neighbor_pans_the_camera_and_sets_the_focus(self):
        self.mainz()
        self.press('aac_province_slot_1')
        self.run_producers()
        self.press('aac_province_slot_1')
        self.assertIsNone(self.run_producers())
        self.assertTrue(self.open())
        self.assertEqual(self.opened, [('holding_view', 'provincia b_mainz')])
        self.assertEqual(PANNED, ['provincia b_mainz'])
        self.assertEqual(self.e.values['aac_province_focus'], 'b_mainz')
        self.assertEqual(self.e.values['aac_province_target'], '')

    def test_alt_x_stays_on_the_selected_county_after_the_view_closes(self):
        self.mainz()
        self.press('aac_province_slot_1')
        self.run_producers()
        self.press('aac_province_slot_1')
        self.run_producers()
        self.open()
        # La vista se abre, se latcha, se cierra con Escape y Alt+X sigue en Maguncia.
        self.e.values['county_view_open'] = 'true'
        self.e.environment['HoldingView'] = SimpleNamespace(GetProvince=self.provinces['b_mainz'])
        self.view_step()
        self.assertEqual(self.e.values['aac_province_latched'], '2084')
        del self.e.values['county_view_open']
        self.e.run(self.state(self.hud, 'aac_province_navigation', 'aac_province_modifiers_step'))
        self.assertEqual(self.e.values['aac_province_latched'], '')
        self.press('aac_province_query')
        item = self.run_producers()
        self.assertEqual((item.kind, item.source, item.county_key), ('query', 'focus', 'c_mainz'))
        # Con la vista cerrada, la segunda pulsación abre la vista del condado enfocado.
        self.press('aac_province_query')
        self.run_producers()
        self.e.run(self.state(self.hud, 'aac_province_capital_opener', '_show'))
        self.assertEqual(self.opened[-1], ('holding_view', 'provincia b_mainz'))

    def test_home_pans_to_the_capital_resets_the_focus_and_announces_without_closing_the_view(self):
        self.capital.Self = 'capital'
        self.e.values['aac_province_focus'] = 'b_mainz'
        self.e.values['county_view_open'] = 'true'
        self.e.environment['HoldingView'] = SimpleNamespace(GetProvince=self.mainz())
        self.e.values['aac_province_latched'] = '2084'
        self.e.environment.update(IsCtrlDown=False, IsShiftDown=False)
        self.press('aac_province_home')
        self.assertEqual(PANNED, ['capital'])
        self.assertEqual(self.e.values['aac_province_focus'], '')
        item = self.run_producers()
        self.assertEqual((item.kind, item.county_key), ('home', 'c_kaiserslautern'))
        self.assertEqual(item.speech, 'Cámara en tu capital. Condado de Kaiserslautern. Cultura: franconia. Rito: catolicismo. Gobernante: tú.')
        # La vista sigue abierta en Maguncia y no recupera el foco mientras no cambie de provincia.
        self.view_step()
        self.assertEqual(self.e.values['aac_province_focus'], '')
        self.assertIn('county_view_open', self.e.values)
        self.press('aac_province_query')
        self.assertEqual(self.run_producers().county_key, 'c_kaiserslautern')

    def test_locate_from_the_character_sheet_waits_for_campaign_focus(self):
        """0.7.5: Ctrl+Intro sobre la ubicación de F1 deja el foco en la baronía y pide «locate»; se anuncia en Campaña."""
        self.mainz()
        self.e.values['aac_province_focus'] = 'b_mainz'
        self.e.values['aac_province_request'] = 'locate'
        self.e.values['aac_campaign_focus'] = 'character'
        self.assertIsNone(self.run_producers(prefix='aac_province_locate'))
        self.assertIsNone(self.run_producers())
        self.e.values['aac_campaign_focus'] = 'campaign'
        item = self.run_producers(prefix='aac_province_locate')
        self.assertEqual((item.kind, item.county_key), ('locate', 'c_mainz'))
        self.assertTrue(item.speech.startswith('Cámara en Condado de Maguncia.'), item.speech)
        self.assertEqual(self.e.values['aac_province_request'], '')

    def test_home_only_with_campaign_or_county_focus_and_no_modifiers(self):
        self.e.environment.update(IsCtrlDown=False, IsShiftDown=False)
        self.assertEqual(self.hud['aac_province_home'].get('shortcut'), '_home')
        self.assertTrue(self.enabled('aac_province_home'))
        self.e.values['aac_campaign_focus'] = 'county'
        self.assertTrue(self.enabled('aac_province_home'))
        for focus in ('event', 'realm', ''):
            self.e.values['aac_campaign_focus'] = focus
            self.assertFalse(self.enabled('aac_province_home'))
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.environment.update(IsShiftDown=True)
        self.assertFalse(self.enabled('aac_province_home'))

    def test_native_go_to_capital_is_ceded_only_while_the_mod_listens(self):
        source = (GAME / 'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        adapted = provinces.adapt_hud(source, SESSION)
        block = next(b for b in parse(adapted).descendants()
                     if any(p.key == 'shortcut' and p.value.strip('"') == 'go_to_capital' for p in b.properties))
        self.assertIn('aac_campaign_focus', block.get('enabled'))
        self.assertEqual(adapted.count('shortcut = _home'), 1)

    def test_native_go_to_capital_is_also_ceded_in_filter_views(self):
        """0.6.10: Inicio salta al primer elemento de ordenar y filtrar, no a la capital."""
        import campaign_sheets
        source = (GAME / 'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        block = next(b for b in parse(provinces.adapt_hud(source, SESSION)).descendants()
                     if any(p.key == 'shortcut' and p.value.strip('"') == 'go_to_capital' for p in b.properties))
        for focus, category in campaign_sheets.FILTER_VIEWS:
            self.e.values.update(aac_campaign_focus=focus)
            self.e.values[campaign_sheets.spec(focus).prefix + 'cat'] = category
            self.assertFalse(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, self.e.environment), focus)
        self.e.values['aac_campaign_focus'] = 'marriage'
        self.e.values['aac_mg_cat'] = 'marriage'
        self.assertTrue(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, self.e.environment))

    def test_view_opened_from_another_focus_is_announced_on_return(self):
        # Intro sobre una posesión de Mi señorío abre la vista con el foco «realm».
        self.e.values['county_view_open'] = 'true'
        self.e.values['aac_campaign_focus'] = 'realm'
        mainz = province(2084, 'c_mainz', 'Condado de Maguncia', 'franconia', 'catolicismo', 'Arzobispo', [])
        self.e.environment['HoldingView'] = SimpleNamespace(GetProvince=mainz)
        step = self.state(self.view, 'aac_province_view', 'aac_province_view_step')
        self.e.run(step)
        self.assertIsNone(self.run_producers(self.view, 'aac_province_view'))
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.run(step)
        self.assertEqual(self.run_producers(self.view, 'aac_province_view').county_key, 'c_mainz')

    def test_single_campaign_emitter_owns_province_outbox(self):
        self.assertIn(('province', provinces.OUTBOX), OUTBOXES)
        self.assertNotIn('ExecuteConsoleCommand', provinces.hud_widgets(SESSION) + provinces.view_widgets(SESSION))
        self.assertIn(provinces.OUTBOX, campaign_emitter())


class ProvinceProtocolTests(unittest.TestCase):
    def wire(self, header, texts=('Kent', 'anglosajona', 'catolicismo', 'Conde', 'Calais', '')):
        sections = ''.join(f'|{name}|{text}' for name, text in zip(
            ('AAC_NAME', 'AAC_CULTURE', 'AAC_FAITH', 'AAC_HOLDER', 'AAC_NEIGHBOR', 'AAC_NEIGHBOR_HOLDER'), texts))
        return f'Running console command: help help AACP1|{header}{sections}|AAC_END| xxx'.encode()

    def test_strait_sea_and_invalid_fields(self):
        decoder = Decoder(SESSION, {}, province=True)
        item = decoder.feed(self.wire(f'{SESSION}|g|r|neighbor|view|1|c_kent|4|c_calais|b_calais|se:mar'))[0]
        self.assertEqual(item.speech, 'Calais, sureste, por mar.')
        item = decoder.feed(self.wire(f'{SESSION}|g|rr|neighbor|view|1|c_kent|2|sea_dover|none|se:sea',
                                      ('Kent', 'anglosajona', 'catolicismo', 'Conde', 'Dover', 'Conde de Kent')))[0]
        self.assertEqual(item.passage, 'sea')
        # En el mar el gobernante es el del propio condado (respaldo de la GUI): no se dice.
        self.assertEqual(item.speech, 'Dover, sureste.')
        item = decoder.feed(self.wire(f'{SESSION}|g|rrr|neighbor|view|1|c_kent|4|c_calais|b_calais|se:mar',
                                      ('Kent', 'anglosajona', 'catolicismo', 'Conde', 'Calais', 'Conde Balduino')))[0]
        self.assertEqual(item.speech, 'Calais, sureste, por mar. Gobernante: Conde Balduino.')
        item = decoder.feed(self.wire(f'{SESSION}|g|rrrr|home|focus|1|c_kent|-|none|none|none'))[0]
        self.assertEqual((item.kind, item.source), ('home', 'focus'))
        self.assertTrue(item.speech.startswith('Cámara en tu capital. Kent.'))
        decoder.feed(self.wire(f'{SESSION}|g|r|neighbor|view|1|c_kent|1|c_calais|b_calais|arriba'))
        decoder.feed(self.wire(f'{SESSION}|g|r|query|map|1|c_kent|-|none|none|none'))
        decoder.feed(self.wire(f'{SESSION}|g|r|query|view|1|c_kent|3|none|none|none'))
        decoder.feed(self.wire(f'{SESSION}|g|r|neighbor|view|1|c_kent|2|sea_dover|b_dover|se:sea'))
        self.assertEqual(len(decoder.errors), 4)
        self.assertTrue(all(e.startswith('AACP1: ') for e in decoder.errors))
        self.assertEqual(Decoder(SESSION, {}).feed(self.wire(f'{SESSION}|g|r|query|view|1|c_kent|-|none|none|none')), [])


class ProvinceMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = provinces.load_map(GAME)
        cls.keys = provinces.assign_keys(cls.data, provinces.game_localization_hashes(GAME))

    def test_real_neighbors_are_clockwise_from_north_and_exclude_commented_counties(self):
        kaiserslautern = self.data.neighbors['c_kaiserslautern']
        self.assertEqual([(n.key, n.direction) for n in kaiserslautern],
            [('c_mainz', 'n'), ('c_frankfurt', 'ne'), ('c_worms', 'e'), ('c_speyer', 'se'),
             ('c_saarbrucken', 'so'), ('c_koblenz', 'no')])
        self.assertNotIn('c_weissenburg', self.data.counties)
        self.assertLessEqual(max(len(n) for n in self.data.neighbors.values()), len(provinces.SLOTS))

    def test_seas_are_listed_but_not_selectable(self):
        kent = self.data.neighbors['c_kent']
        seas = [n for n in kent if n.kind == 'sea']
        self.assertEqual({n.key for n in seas}, {'sea_thames_estuary', 'sea_dover'})
        self.assertTrue(all(provinces.slot_value('c_kent', n, 'barony') == 'none' for n in seas))
        self.assertTrue(all(provinces.slot_value('c_kent', n, 'direction').endswith(':sea') for n in seas))

    def test_character_location_bearing_and_counties_away(self):
        """0.7.5: ubicación de F1 desde la capital (Úlster, provincia 13) con el mapa real."""
        data = LocationMap({str(k): list(v) for k, v in self.data.provinces.items()},
                           {c: [n.key for n in ns if n.kind != 'sea'] for c, ns in self.data.neighbors.items()})
        self.assertEqual(self.data.provinces[13][2], 'c_ulster')
        self.assertEqual(self.data.provinces[9][2], 'c_ailech')

        def say(target, kind='c', origin=13):
            return location_text(f'AACLOC~{kind}~{origin}~{target}~Ubicación: X~Intro para ver la propiedad', data)
        self.assertEqual(say(9), 'Ubicación: X. Oeste, condado vecino de tu capital. Intro para ver la propiedad')
        self.assertEqual(say(13), 'Ubicación: X. En tu capital. Intro para ver la propiedad')
        self.assertEqual(say(13, 'u'), 'Ubicación: X. En tu ubicación. Intro para ver la propiedad')
        self.assertEqual(say(14), 'Ubicación: X. Sureste, en el condado de tu capital. Intro para ver la propiedad')
        london = min(p for p, v in self.data.provinces.items() if v[2] == 'c_middlesex')
        self.assertRegex(say(london), r'^Ubicación: X\. Sureste, a \d+ condados de tu capital\.')
        # El canal de la Mancha no tiene estrecho: al continente solo se llega por mar (banda de distancia del juego).
        aachen = min(p for p, v in self.data.provinces.items() if v[2] == 'c_aachen')
        self.assertEqual(say(aachen), 'Ubicación: X. Sureste de tu capital, por mar, muy lejos. Intro para ver la propiedad')
        sea = min(p for p, v in self.data.provinces.items() if not v[2])
        self.assertTrue(say(sea).startswith('Ubicación: X. En el mar, '))
        # Sin datos del mapa (manifiesto viejo) o con un texto ajeno queda el texto del juego.
        self.assertEqual(location_text('AACLOC~c~13~999999~Ubicación: X~Intro', data), 'Ubicación: X. Intro')
        self.assertEqual(location_text('AACLOC~roto', data), 'roto')

    def test_generated_custom_localization_per_slot_is_read_only(self):
        custom = provinces.customizable_localization(self.data, self.keys)
        loc = provinces.localization(self.data, 'spanish', self.keys)
        for slot in provinces.SLOTS:
            for field in provinces.FIELDS:
                self.assertIn(f'{provinces.custom_name(field, slot)} = {{\n\ttype = province', custom)
        kaiserslautern = 'trigger = { county = { this = title:c_kaiserslautern } } '
        self.assertIn(f'{kaiserslautern}localization_key = {self.keys["c_mainz"]} }}', custom)
        self.assertIn(f' {self.keys["c_mainz"]}:0 "c_mainz"', loc)
        self.assertIn(f' {self.keys["n"]}:0 "n"', loc)
        for effect in ('set_variable', 'add_to_list', 'effect ='):
            self.assertNotIn(effect, custom)


class LocalizationHashTests(unittest.TestCase):
    def test_murmur3_matches_real_collisions_and_keys_avoid_game_hashes(self):
        # pdx_localize.cpp:267 en la prueba 0.2.6 (run 6accfbbe).
        self.assertEqual(provinces.murmur3('aac_pp_county_c_dakkar'), -1158571378)
        self.assertEqual(provinces.murmur3('aac_pp_direction_c_mora'), -1158571378)
        self.assertEqual(provinces.murmur3('study_faith_outcome.1500.toast'), 1149176777)
        self.assertEqual(provinces.murmur3('aac_pp_county_c_taghaza'), 1149176777)
        taken = provinces.game_localization_hashes(GAME)
        self.assertIn(1149176777, taken)
        keys = provinces.assign_keys(provinces.load_map(GAME), taken)
        hashes = [provinces.murmur3(k) for k in keys.values()]
        self.assertEqual(len(hashes), len(set(hashes)))
        self.assertFalse(set(hashes) & taken)


class ProvinceKeyboardTests(unittest.TestCase):
    def test_ctrl_shift_digits_and_alt_x_are_traced_including_release(self):
        edges = KeyEdges(province=True, geography=True)
        self.assertEqual(edges.observe(0x31, 0x100, True, ctrl=True, shift=True)['key'], 'ctrl_shift_1')
        self.assertEqual(edges.observe(0x31, 0x101, True)['phase'], 'up')
        self.assertEqual(edges.observe(0x30, 0x100, True, ctrl=True, shift=True)['key'], 'ctrl_shift_0')
        self.assertIsNone(edges.observe(0x32, 0x104, True, alt=True))
        self.assertEqual(edges.observe(0x58, 0x104, True, alt=True)['key'], 'alt_x')
        self.assertEqual(edges.observe(0x58, 0x101, True)['key'], 'alt_x')
        self.assertEqual(edges.observe(0x58, 0x100, True)['key'], 'x')
        self.assertIsNone(KeyEdges().observe(0x31, 0x100, True, ctrl=True, shift=True))


if __name__ == '__main__':
    unittest.main()
