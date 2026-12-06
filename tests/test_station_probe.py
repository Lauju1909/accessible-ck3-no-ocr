"""0.4.4: sonda de acantonamiento (AACSP1): lista de baronías, fases 1 y 2 y clic verificado."""
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import campaign_sheets
from generation_cache import generate
from gui_source import parse
import station_model as cp
import station_probe as sp
from test_gui_diagnostics import GuiEvaluator

SESSION = 'station-test'


def source(relative: str) -> str:
    return (GAME / 'game' / relative).read_text(encoding='utf-8-sig')


def named(text: str, name: str):
    return next(b for b in parse(text).descendants() if b.get('name') == name)


class GeneratorTests(unittest.TestCase):
    def test_native_controls_are_kept(self):
        for relative, adapt in (('gui/window_select_men_at_arms_origin.gui', lambda t: sp.adapt_origin(t, SESSION)),
                                ('gui/window_menatarms.gui', lambda t: sp.adapt_maa(t, SESSION)),
                                ('gui/map_icon_layer.gui', sp.adapt_icons)):
            original, adapted = source(relative), adapt(source(relative))
            keep = lambda text: [(p.key, p.value) for b in parse(text).descendants() if not (b.get('name') or '').startswith('aac_')
                                 and not any((a.get('name') or '').startswith('aac_') for a in self.ancestors(b))
                                 for p in b.properties if p.key in ('onclick', 'shortcut', 'enabled')]
            self.assertEqual(keep(adapted), keep(original), relative)

    @staticmethod
    def ancestors(block):
        while block.parent is not None:
            block = block.parent
            yield block

    def test_keys_live_only_in_their_windows(self):
        origin = sp.adapt_origin(source('gui/window_select_men_at_arms_origin.gui'), SESSION)
        keys = {b.get('shortcut') for b in parse(origin).descendants() if (b.get('name') or '').startswith('aac_sp_')}
        # Run f6cb41d3: la fase 1 (Ctrl+Mayús+E, clic del escudo) cancelaba el modo y se retiró.
        self.assertEqual(keys - {None}, {'_up', '_down', 'confirm'})
        # Vista definitiva: teclas sin modificadores, fuera de los eventos.
        self.assertIn(campaign_sheets.FREE_FOCUS, named(origin, 'aac_sp_click').get('enabled'))   # run 95116d0d
        self.assertIn(sp.PLAIN if hasattr(sp, 'PLAIN') else 'IsAltDown', named(origin, 'aac_sp_up').get('enabled'))
        # Run c7324dfe: Ctrl+Mayús+Intro solo pide el clic en una baronía válida; en las demás publica el motivo.
        click, refuse = named(origin, 'aac_sp_click'), named(origin, 'aac_sp_refuse')
        self.assertIn(sp.VALID, click.get('enabled'))
        self.assertIn(f'Not({sp.VALID})', refuse.get('enabled'))
        self.assertIn('IsLeasedOut', sp.IN_DOMAIN)
        self.assertFalse(any('PanCameraTo' in p.value for p in refuse.properties))
        self.assertTrue(named(origin, 'aac_sp_click').properties[-1].value.endswith('.GetProvince.PanCameraTo]'))
        maa = sp.adapt_maa(source('gui/window_menatarms.gui'), SESSION)
        self.assertIn('[MenAtArmsView.OpenOriginProvinceSelect]', [p.value for p in named(maa, 'aac_sp_station').properties])
        self.assertIn('Not(MenAtArmsView.CanChangeOriginProvince)', named(maa, 'aac_sp_station_refused').get('enabled'))

    def test_station_mode_keeps_the_emitter_alive(self):
        # Si el modo sacara la interfaz del modo normal, meta_info (emisor) seguiría visible.
        self.assertIn(campaign_sheets.STATION_PROBE_MODE, campaign_sheets.MODE_WINDOWS)
        self.assertIn(('station_probe', sp.OUTBOX), __import__('event_accessibility').OUTBOXES)
        self.assertTrue(set(sp.VARIABLES) <= set(campaign_sheets.variables()))

    def test_customizable_localization_lists_held_baronies(self):
        text = sp.customizable_localization()
        self.assertEqual(text.count('ordered_held_title = { limit = { tier = tier_barony }'), sp.SLOTS + 1)
        self.assertIn('if = { limit = { is_leased_out = no } add = 1000 }', text)   # válidas primero
        self.assertIn('AAC_SP_K1 = {\n\ttype = character', text)
        self.assertIn('min = 0 max = 1 check_range_bounds = no', text)
        self.assertIn('any_held_title = { tier = tier_barony count >= 21 }', text)
        self.assertIn(' aac_sp_key:0 "[aac_sp.GetKey]"', sp.localization_lines())


class Env(GuiEvaluator):
    def __init__(self, slots):
        super().__init__()
        self.hovered = set()
        title = lambda key: SimpleNamespace(
            IsHovered=False, GetProvince=SimpleNamespace(GetID=int(key[1:]) if key[1:].isdigit() else 0,
                                                         GetHolding=SimpleNamespace(IsHovered=key in self.hovered,
                                                                                    IsHoldingOrNonCapitalHoldingHovered=key in self.hovered),
                                                         GetCounty=SimpleNamespace(GetTitle=SimpleNamespace(IsHovered=False))))
        capital = SimpleNamespace(GetTitle=SimpleNamespace(GetKey='b0'))
        self.environment.update(GetPlayer=SimpleNamespace(Custom=lambda key: self.custom(slots, key), GetCapitalLocation=capital),
                                GetTitleByKey=title, UIntToString=str,
                                HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False,
                                IsGameViewOpen=lambda view: False, IsDefaultGUIMode=False)

    @staticmethod
    def custom(slots, key):
        if key == 'AAC_SP_N':
            return str(len(slots))
        n = int(key[len('AAC_SP_K'):])
        return slots[n - 1] if n <= len(slots) else '-'


class CursorTests(unittest.TestCase):
    def test_up_and_down_stop_at_the_ends(self):
        origin = parse(sp.origin_widgets(SESSION))
        down, up = (next(b for b in origin.descendants() if b.get('name') == f'aac_sp_{k}') for k in ('down', 'up'))
        e = Env(['b_london', 'b_dover', 'b_york'])
        e.values['aac_sp_i'] = '1'
        seen = []
        for _ in range(3):
            e.run(down, 'onclick')
            seen.append((e.values['aac_sp_i'], e.values['aac_sp_key'], e.values['aac_sp_req']))
        self.assertEqual(seen, [('2', 'b_dover', 'target'), ('3', 'b_york', 'target'), ('3', 'b_york', 'target')])
        for _ in range(3):
            e.run(up, 'onclick')
        self.assertEqual((e.values['aac_sp_i'], e.values['aac_sp_key']), ('1', 'b_london'))

    def test_beat_and_watch(self):
        origin = parse(sp.origin_widgets(SESSION))
        beat = next(b for b in origin.descendants() if b.get('name') == 'aac_sp_origin_step')
        watch = next(b for b in parse(sp.hud_widgets(SESSION)).descendants() if b.get('name') == 'aac_sp_watch_step')
        e = Env([])
        e.run(beat)
        self.assertEqual((e.values[sp.MODE_FLAG], e.values['aac_sp_req'], e.values['aac_sp_i']), ('yes', 'mode', '1'))
        e.values['aac_sp_req'] = ''
        e.run(beat)
        self.assertEqual(e.values['aac_sp_req'], '')          # el modo se anuncia una sola vez
        e.run(watch)
        e.run(watch)
        self.assertEqual(e.values[sp.MODE_FLAG], 'yes')
        e.values['aac_sp_req'] = 'click'
        e.run(watch)
        # Fin del modo: se anuncia a la compañera («end») y se descartan las peticiones pendientes.
        self.assertEqual((e.values[sp.MODE_FLAG], e.values['aac_sp_announced'], e.values['aac_sp_ended'],
                          e.values['aac_sp_req']), ('', '', 'yes', ''))
        end = next(b for b in parse(sp.hud_widgets(SESSION)).descendants() if b.get('name') == 'aac_sp_pub_end')
        e.run(next(c for c in end.children if c.get('name') == '_show'))
        self.assertTrue(e.values[sp.OUTBOX].startswith(f'help help AACSP1|{SESSION}|end|'))
        self.assertEqual(e.values['aac_sp_ended'], '')


class FakeMouse:
    def __init__(self, foreground=True):
        self.foreground = foreground
        self.log = []
        self.position = (0, 0)

    def window(self):
        return 99 if self.foreground else None

    def center(self, hwnd):
        return 960, 540

    def cursor(self):
        return self.position

    def move_cursor(self, x, y):
        self.log.append(('cursor', x, y))
        self.position = (x, y)
        return True

    def button(self, down):
        self.log.append(('button', down))
        return True


def wire(kind, token, *fields):
    return ('Running console command: help help AACSP1|' + '|'.join((SESSION, kind, token, *fields)) + '|AAC_END| xxx\n').encode()


MODE = ('Lanceros', '', '3', 'F3=0', '1', '3', 'b_london', '1', 'Baronía de Londres', 'Condado de Middlesex',
        '0,0', '0,0', '0,0', '0,0', '0,0', '', '0')


class CompanionTests(unittest.TestCase):
    def test_target_text(self):
        fields = ('2', '6', 'b_dover', '7', 'Baronía de Dover', 'Condado de Kent', '1,0', '0,5', '0,0', '0,0', '0,1', 'Arqueros', '0',
                  'Castillo', '0', '1', '1', '1', '1')
        # Run fc08a29a: la posición en la lista va al final.
        self.assertEqual(cp.target_text(fields), 'Baronía de Dover (Castillo), Condado de Kent. Daño +1,0, dureza +0,5, '
                                                 'persecución +0,0, pantalla +0,0, asedio +0,1. Ya hay acantonado: Arqueros; '
                                                 'el juego pedirá sustituirlo. 2 de 6.')
        # Run c7324dfe: templo cedido a la Iglesia (fe con tradición clerical teocrática).
        leased = ('3', '6', 'b_christchurch', '9', 'Christchurch', 'Earldom de Hampshire', '4,0', '2,6', '0,0', '0,0', '0,0', '', '0',
                  'Templo', '1', '1', '0', '0', '1')
        self.assertEqual(cp.target_text(leased), 'Christchurch (Templo), Earldom de Hampshire. No está en tu dominio: '
                                                 'la posesión está cedida. No se puede acantonar aquí. 3 de 6.')

    def test_pointer_is_parked_for_the_whole_mode(self):
        # Run f6cb41d3: con el cursor en la esquina, el desplazamiento por el borde movía el mapa.
        mouse = FakeMouse()
        probe = cp.StationProbe(SESSION, mouse)
        probe.feed(wire('mode', 'a', *MODE), 0.0)
        self.assertEqual(mouse.log, [('cursor', 960, 540)])
        probe.feed(wire('mode', 'b', *MODE), 1.0)               # volver a entrar no pierde la posición guardada
        probe.feed(wire('end', 'c', 'F3=0'), 2.0)
        self.assertEqual(mouse.log[-1], ('cursor', 0, 0))

    def test_one_click_at_the_center_and_the_result_is_checked(self):
        # Decisión del jugador tras el run c7324dfe: comprobar después del clic.
        mouse = FakeMouse()
        probe = cp.StationProbe(SESSION, mouse)
        probe.feed(wire('mode', 'a', *MODE), 0.0)
        out = probe.feed(wire('click', 'b', '7~Dover', '7~0000', 'F3=0'), 1.0)
        self.assertEqual(out[-1][1], 'Acantonando en Dover.')
        # Repetición del emisor: el mismo testigo no vuelve a actuar.
        self.assertEqual(probe.feed(wire('click', 'b', '7~Dover', '', 'F3=0'), 1.1), [])
        probe.poll(1.0 + cp.SETTLE)
        self.assertEqual(mouse.log[-1], ('button', True))
        probe.poll(1.0 + cp.SETTLE + cp.UP_DELAY)
        self.assertEqual(mouse.log[-1], ('button', False))
        self.assertEqual([entry for entry in mouse.log if entry[0] == 'button'], [('button', True), ('button', False)])
        probe.feed(wire('end', 'c', ''), 1.6)
        self.assertEqual(mouse.log[-1], ('cursor', 0, 0))
        # Run 08f148ef: la vista vuelve primero sin acantonamiento y después con el nuevo.
        self.assertEqual(probe.feed(wire('maa', 'd', 'Lanceros~', '1', '', '0', ''), 1.7)[-1][1], '')
        out = probe.feed(wire('maa', 'e', 'Lanceros~Dover', '1', '', '0', ''), 1.8)
        self.assertEqual(out[-1][1], 'Lanceros: acantonado en Dover.')
        self.assertTrue(out[-1][0]['stationed'])

    def test_click_without_result(self):
        mouse = FakeMouse()
        probe = cp.StationProbe(SESSION, mouse)
        probe.feed(wire('click', 'a', '7~Dover', '', ''), 0.0)
        probe.poll(cp.SETTLE)
        probe.poll(cp.SETTLE + cp.UP_DELAY)
        probe.feed(wire('maa', 'b', 'Lanceros~', '1', '', '0', ''), 1.0)
        out = probe.poll(cp.SETTLE + cp.UP_DELAY + cp.RESULT_WAIT)
        self.assertEqual(out[-1][1], 'No se confirmó el acantonamiento en Dover. Sigue sin acantonar. '
                                     'Si el juego pidió confirmar, responde en su ventana.')

    def test_refusals_and_background(self):
        probe = cp.StationProbe(SESSION, FakeMouse())
        out = probe.feed(wire('refuse', 'a', '9~Christchurch', 'leased'), 0.0)
        self.assertEqual(out[-1][1], 'No se puede acantonar en Christchurch: no está en tu dominio: la posesión está cedida.')
        out = probe.feed(wire('refuse', 'b', '7~Dover', 'current'), 0.1)
        self.assertEqual(out[-1][1], 'No se puede acantonar en Dover: ya está acantonado allí.')
        mouse = FakeMouse(foreground=False)
        out = cp.StationProbe(SESSION, mouse).feed(wire('click', 'a', '7~Dover', '', ''), 0.0)
        self.assertEqual(out[-1][1], 'No se hizo clic: Crusader Kings no está en primer plano.')
        self.assertEqual(mouse.log, [])

    def test_messages_split_across_lines_and_chunks(self):
        # Run 08f148ef: el motivo del botón traía un salto de línea y el mensaje se perdía.
        probe = cp.StationProbe(SESSION, FakeMouse())
        data = wire('maa', 'a', 'Lanceros~Carisbrooke', '1', 'Cambiar\nHaz clic secundario', '0', '')
        cut = data.index(b'Haz')
        self.assertEqual(probe.feed(data[:cut], 0.0), [])
        probe.click = dict(id='5', name='Carisbrooke', phase='result', deadline=9.0, started=0.0, origin=None)
        out = probe.feed(data[cut:], 0.1)
        self.assertEqual(out[-1][1], 'Lanceros: acantonado en Carisbrooke.')

    def test_regiment_texts(self):
        # 0.4.4: la vista del regimiento la lee regiment_sheet; el aviso de la sonda queda mudo.
        probe = cp.StationProbe(SESSION, FakeMouse())
        self.assertEqual(probe.feed(wire('maa', 'a', 'Lanceros~', '1', '', '0', 'F3=1'), 0.0)[-1][1], '')
        out = probe.feed(wire('mode', 'c', *MODE), 0.2)
        self.assertTrue(out[0][1].startswith('Modo acantonar: Lanceros, sin acantonar. Baronías del dominio: 3.'))
        self.assertTrue(out[0][1].endswith('Baronía de Londres, Condado de Middlesex. Daño +0,0, dureza +0,0, '
                                           'persecución +0,0, pantalla +0,0, asedio +0,0. 1 de 3.'))


class GenerationTests(unittest.TestCase):
    def test_payload_contains_the_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            manifest = generate(GAME, output, str(uuid.uuid4()), False)
            self.assertTrue(manifest['station_probe']['enabled'])
            self.assertEqual(manifest['version'], '0.10.0-experimental')
            for relative in ('gui/window_select_men_at_arms_origin.gui', 'gui/window_menatarms.gui'):
                self.assertIn('aac_sp_', (output / relative).read_text(encoding='utf-8-sig'), relative)
            # Run 08f148ef: el icono del mapa no sirve para verificar; la sonda no lo cambia. 0.7.16: solo lleva los iconos de
            # lugar del planificador de actividades.
            # 0.9.4: con el paso final de la traducción, que cambia el «sí» del diagnóstico por su Localize.
            import activity_planner_sheet
            import gui_text
            self.assertEqual((output / 'gui/map_icon_layer.gui').read_text(encoding='utf-8-sig'),
                             gui_text.localize_phrases(activity_planner_sheet.adapt_icons(
                                 (GAME / 'game/gui/map_icon_layer.gui').read_text(encoding='utf-8-sig'))))
            self.assertIn('aac_sp_watch', (output / 'gui/hud.gui').read_text(encoding='utf-8-sig'))
            custom = (output / 'common/customizable_localization/aac_province_probe.txt').read_text(encoding='utf-8-sig')
            self.assertIn('AAC_SP_N = {', custom)
            # La pasada de eventos se aplica encima de la ventana del modo (su Volver cede ante un evento).
            origin = (output / 'gui/window_select_men_at_arms_origin.gui').read_text(encoding='utf-8-sig')
            self.assertIn("HasValue('aac_campaign_focus', 'event')", origin)


if __name__ == '__main__':
    unittest.main()
