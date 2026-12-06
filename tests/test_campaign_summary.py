"""Resumen de campaña (0.2.10): Alt+Z, Arriba/Abajo, Alt+V, Mayús+V, cierre y AACS1."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import campaign_summary as summary
from campaign_clock import adapt as adapt_clock
from event_accessibility import OUTBOXES, campaign_emitter, frontend
from gui_source import parse
from keyboard_trace import KeyEdges
from protocol import Decoder, SummaryState
from test_gui_diagnostics import GuiEvaluator
from translation import game_localize

SESSION = 'summary-test'
ENTRIES = [e.key for e in summary.ENTRIES]
# 0.9.2: los nombres de los recursos y de sus niveles son los del juego (game_concept_*).
CONCEPTS = tuple(f'game_concept_{k}' for k in ('gold', 'treasury', 'barter_goods', 'prestige', 'prestige_level', 'piety',
                 'piety_level', 'provisions', 'influence', 'influence_level', 'dynasty_prestige', 'dynasty_prestige_level',
                 'herd', 'soldiers', 'domain_limit'))


def number(value):
    if isinstance(value, str):
        return int(value.split(')')[-1])
    return value


def item(value, balance, level='', progress='', maximum='', bar=''):
    return SimpleNamespace(GetBalance=balance, GetCurrentLevelName=level, HasNextLevel=bool(progress),
                           GetProgressTowardNextLevelLabel=progress, GetProgressTooltip=bar,
                           HasNonStandardLevel=lambda c: bool(maximum), GetMaxLevel=lambda c: maximum)


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.player = SimpleNamespace(
            GetGold=378.4, HasTreasury=False, GetTreasury=0, HasBarterGoods=False, GetCurrency=lambda key: 0,
            GetPrestige=1200, GetPiety=200.2, GetInfluence=0, GetDomainSize=6, GetDomainLimit=6,
            GetDynasty=SimpleNamespace(GetPrestige=475, GetPrestigeBreakdown='Renombre mensual: +1,2'),
            GetGoldTooltipWithBalance='Oro: 378\nIngresos: +11,2', GetPrestigeTooltipWithBalance='Prestigio: 1200',
            GetPietyTooltipWithBalance='Piedad: 200', GetDomainLimitTooltip='',
            GetGovernment=SimpleNamespace(HasMechanic=lambda key: False),
            GetDomicile=SimpleNamespace(GetProvisions=0, GetProvisionsMax='0', IsProvisionsLow=False,
                                        IsProvisionsCritical=False, GetHerd=0, IsAboveHerdLimit=False))
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsAltDown=True, IsCtrlDown=False, IsShiftDown=False, GetPlayer=self.player,
            InGameTopbar=SimpleNamespace(GetGoldBalance=9.7, GetTreasuryBalance=0, GetBarterGoodsBalance=0,
                                         GetCurrentTroopsCount=3140,
                                         GetPrestigeItem=item(1200, 4.7, 'Distinguido', 'Progreso a: Ilustre',
                                                              bar='Progreso: 600/1000 para el siguiente nivel de fama'),
                                         GetMilitaryTooltip='Levas: 3000',
                                         GetPietyItem=item(200, 1.5, 'Devoto', '', 'Nivel máximo: 3'),
                                         GetInfluenceItem=item(0, 0), GetDynastyPrestigeItem=item(475, 1.2, 'Ilustre')),
            GetPlayerArmyComposition=SimpleNamespace(GetMaxNumberOfSoldiers=3200, GetArmyQualityName='Buena',
                                                     CalcQualityLevel=2),
            IsLandlessAdventurer=lambda c: False, IsNomad=lambda c: False, Localize=game_localize('spanish', CONCEPTS),
            GetCurrentDate=SimpleNamespace(GetStringLong='15º de septiembre de 1066 d. C.'), GetCurrentGameSpeed=3,
            IsManuallyPaused=True, IsPausedByEvent=False, IsPausedBySuccession=False, GetPausedByEventReason='',
            FixedPointToInt=lambda v: int(v), Multiply_CFixedPoint=lambda a, b: a * number(b),
            IntToString=lambda v: str(v), Abs_int32=abs, Add_int32=lambda a, b: number(a) + number(b),
            Divide_int32=lambda a, b: number(a) // number(b), Modulo_int32=lambda a, b: number(a) % number(b),
            LessThan_int32=lambda a, b: number(a) < number(b), GreaterThan_int32=lambda a, b: number(a) > number(b),
            NotEqualTo_int32=lambda a, b: number(a) != number(b), EqualTo_int32=lambda a, b: number(a) == number(b))
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.top = {b.get('name'): b for b in parse(summary.topbar_widgets(SESSION)).descendants() if b.get('name')}
        self.meta = {b.get('name'): b for b in parse(summary.meta_widgets()).descendants() if b.get('name')}
        self.decoder = Decoder(SESSION, {}, campaign_summary=ENTRIES)

    def press(self, name, *, alt=False):
        self.e.environment['IsAltDown'] = alt
        button = self.top[name]
        enabled = button.get('enabled')
        if not eval(enabled[1:-1], {'__builtins__': {}}, self.e.environment):
            return None
        self.e.run(button, 'onclick')
        return self.publish()

    def publish(self):
        if self.e.values.get('aac_summary_request', '') == '':
            return None
        # Solo trabaja el productor visible: el del valor enfocado (o el de cierre).
        visible = [b for name, b in self.top.items() if name.startswith('aac_summary_publish_')
                   and eval(b.get('visible')[1:-1], {'__builtins__': {}}, self.e.environment)]
        self.assertEqual(len(visible), 1)
        self.e.run(next(b for b in visible[0].children if b.get('name') == '_show'))
        self.assertEqual(self.e.commands, [])
        self.assertEqual(self.e.values['aac_summary_request'], '')
        return self.decoder.feed(('Running console command: ' + self.e.values[summary.OUTBOX]).encode())[0]

    def test_alt_z_opens_on_gold_and_reads_the_native_values(self):
        state = self.press('aac_summary_toggle', alt=True)
        self.assertIsInstance(state, SummaryState)
        self.assertEqual((state.kind, state.entry), ('open', 'gold'))
        self.assertEqual(state.speech, 'Oro: 378, +9,7 al mes.')
        self.assertEqual(self.e.values['aac_summary_open'], 'yes')
        # Tesoro y bienes de trueque no se muestran en este gobierno: se saltan.
        self.assertEqual(self.press('aac_summary_down').speech,
                         'Prestigio: 1200, +4,7 al mes. Nivel de fama: Distinguido.')
        self.assertEqual(self.press('aac_summary_down').speech,
                         'Piedad: 200, +1,5 al mes. Nivel de devoción: Devoto.')
        self.assertEqual(self.press('aac_summary_down').speech,
                         'Renombre: 475, +1,2 al mes. Nivel de esplendor: Ilustre.')
        self.assertEqual(self.press('aac_summary_down').speech,
                         'Soldados: 3140 de 3200. Calidad del ejército: Buena, nivel 2.')
        self.assertEqual(self.press('aac_summary_down').speech, 'Límite de dominio: 6 de 6.')
        self.assertEqual(self.press('aac_summary_down').speech, 'Fecha: 15º de septiembre de 1066 d. C.')
        self.assertEqual(self.press('aac_summary_down').speech, 'Velocidad 3.')
        self.assertEqual(self.press('aac_summary_down').speech, 'En pausa.')
        # En el borde se queda y repite; cada pulsación es una revisión nueva.
        repeated = self.press('aac_summary_down')
        self.assertEqual((repeated.entry, repeated.speech), ('pause', 'En pausa.'))
        self.assertEqual(repeated.revision, 10)
        self.assertEqual(self.press('aac_summary_up').entry, 'speed')

    def test_up_at_the_top_repeats_and_optional_values_appear(self):
        self.player.HasTreasury = True
        self.player.GetTreasury = 50
        self.press('aac_summary_toggle', alt=True)
        self.assertEqual(self.press('aac_summary_up').entry, 'gold')
        self.assertEqual(self.press('aac_summary_down').speech, 'Tesoro: 50, +0,0 al mes.')

    def test_rounding_and_negative_values(self):
        self.player.GetGold = -0.3
        self.e.environment['InGameTopbar'].GetGoldBalance = -1.25
        self.assertEqual(self.press('aac_summary_toggle', alt=True).speech, 'Oro: 0, -1,2 al mes.')
        self.player.GetGold = -12.6
        self.assertEqual(self.press('aac_summary_up').speech, 'Oro: -13, -1,2 al mes.')
        self.player.GetGold = 378.6
        self.assertEqual(self.press('aac_summary_up').speech, 'Oro: 379, -1,2 al mes.')

    def test_only_the_focused_value_is_evaluated(self):
        """GetDomicile no existe fuera de nómadas y aventureros: no se evalúa con el oro enfocado."""
        class Player(SimpleNamespace):
            @property
            def GetDomicile(self):
                raise AssertionError('Se evaluó un valor no enfocado.')
        self.e.environment['GetPlayer'] = Player(**{k: v for k, v in vars(self.player).items() if k != 'GetDomicile'})
        self.assertEqual(self.press('aac_summary_toggle', alt=True).entry, 'gold')
        self.assertEqual(self.press('aac_summary_down').entry, 'prestige')

    def press_shift(self, name):
        self.e.environment['IsShiftDown'] = True
        try:
            return self.press(name)
        finally:
            self.e.environment['IsShiftDown'] = False

    def test_shift_v_reads_the_native_tooltip_of_the_focused_value(self):
        self.press('aac_summary_toggle', alt=True)
        detail = self.press_shift('aac_summary_detail')
        self.assertEqual((detail.kind, detail.entry, detail.speech), ('detail', 'gold', 'Oro: 378\nIngresos: +11,2'))
        self.assertEqual(self.press_shift('aac_summary_detail').revision, 3)
        self.assertEqual(self.press('aac_summary_down').speech, 'Prestigio: 1200, +4,7 al mes. Nivel de fama: Distinguido.')
        # 0.7.9: el nivel siguiente y la cifra de la barra de progreso (su tooltip).
        self.assertEqual(self.press_shift('aac_summary_detail').speech,
                         'Prestigio: 1200. Progreso a: Ilustre. Progreso: 600/1000 para el siguiente nivel de fama')
        self.assertEqual(self.press('aac_summary_down').entry, 'piety')
        self.assertEqual(self.press_shift('aac_summary_detail').speech, 'Piedad: 200. Nivel máximo: 3')
        self.press('aac_summary_down')
        self.assertEqual(self.press_shift('aac_summary_detail').speech, 'Renombre mensual: +1,2')
        self.press('aac_summary_down')
        self.assertEqual(self.press_shift('aac_summary_detail').speech, 'Levas: 3000')
        # Tooltip vacío o valor sin tooltip (reloj).
        self.press('aac_summary_down')
        self.assertEqual(self.press_shift('aac_summary_detail').speech, 'Sin información adicional.')
        self.press('aac_summary_down')
        self.assertEqual(self.press_shift('aac_summary_detail').speech, 'Sin información adicional.')

    def test_alt_v_repeats_and_detail_needs_the_summary_open(self):
        self.assertIsNone(self.press_shift('aac_summary_detail'))
        self.press('aac_summary_toggle', alt=True)
        self.press('aac_summary_down')
        repeated = self.press('aac_summary_repeat', alt=True)
        self.assertEqual((repeated.kind, repeated.entry), ('move', 'prestige'))
        self.assertIsNone(self.press('aac_summary_detail'))

    def test_pause_causes_follow_the_clock(self):
        self.press('aac_summary_toggle', alt=True)
        self.e.values['aac_summary_cursor'] = 'pause'
        self.e.environment.update(IsManuallyPaused=False)
        self.assertEqual(self.press('aac_summary_up').entry, 'speed')
        self.assertEqual(self.press('aac_summary_down').speech, 'Corriendo.')
        self.e.environment.update(IsPausedByEvent=True, GetPausedByEventReason='Consejo')
        self.assertEqual(self.press('aac_summary_down').speech, 'En pausa por evento. Consejo.')

    def test_alt_z_again_and_escape_close(self):
        self.press('aac_summary_toggle', alt=True)
        self.press('aac_summary_down')
        closed = self.press('aac_summary_toggle', alt=True)
        self.assertEqual((closed.kind, closed.speech), ('close', 'Resumen cerrado.'))
        self.assertEqual(self.e.values['aac_summary_open'], '')
        self.assertIsNone(self.press('aac_summary_down'))
        # Reabrir empieza de nuevo en el oro.
        self.assertEqual(self.press('aac_summary_toggle', alt=True).entry, 'gold')
        self.assertEqual(self.press('aac_summary_close').speech, 'Resumen cerrado.')
        self.assertIsNone(self.press('aac_summary_close'))

    def test_keys_need_campaign_focus_and_exact_modifiers(self):
        self.e.values['aac_campaign_focus'] = 'character'
        self.assertIsNone(self.press('aac_summary_toggle', alt=True))
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.environment['IsCtrlDown'] = True
        self.assertIsNone(self.press('aac_summary_toggle', alt=True))
        self.e.environment['IsCtrlDown'] = False
        self.press('aac_summary_toggle', alt=True)
        self.assertIsNone(self.press('aac_summary_down', alt=True))

    def watch(self):
        self.e.run(next(b for b in self.meta['aac_campaign_summary_watch'].children
                        if b.get('name') == 'aac_summary_watch_step'))

    def beat(self):
        self.e.run(next(b for b in self.top['aac_campaign_summary'].children if b.get('name') == 'aac_summary_step'))

    def test_watch_closes_silently_when_focus_changes_or_bar_stops(self):
        self.press('aac_summary_toggle', alt=True)
        for _ in range(3):
            self.beat()
            self.watch()
        self.assertEqual(self.e.values['aac_summary_open'], 'yes')
        self.e.values['aac_campaign_focus'] = 'event'
        self.watch()
        self.assertEqual(self.e.values['aac_summary_open'], '')
        self.assertEqual(self.e.values.get('aac_summary_request', ''), '')
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.press('aac_summary_toggle', alt=True)
        self.beat()
        self.watch()
        self.watch()
        self.assertEqual(self.e.values['aac_summary_open'], 'yes')
        self.watch()
        self.assertEqual(self.e.values['aac_summary_open'], '')

    def test_level_relay_writes_progress_only_while_f1_is_open(self):
        """0.7.9: la barra deja el progreso de fama y devoción en variables para F1, solo con F1 abierta."""
        relay = self.top['aac_level_relay']
        visible = lambda: eval(relay.get('visible')[1:-1], {'__builtins__': {}}, self.e.environment)
        self.assertFalse(visible())
        self.e.values['aac_cs_open'] = 'yes'
        self.assertTrue(visible())
        self.e.run(self.top['aac_level_relay_step'])
        self.assertEqual(self.e.values['aac_level_prestige'],
                         '. Progreso a: Ilustre. Progreso: 600/1000 para el siguiente nivel de fama')
        self.assertEqual(self.e.values['aac_level_piety'], '. Nivel máximo: 3')
        self.assertNotIn('ExecuteConsoleCommand', summary.relay_widgets())

    def test_single_emitter_owns_summary_outbox_and_menu_clears_state(self):
        self.assertIn(('summary', summary.OUTBOX), OUTBOXES)
        self.assertNotIn('ExecuteConsoleCommand', summary.topbar_widgets(SESSION) + summary.meta_widgets())
        self.assertIn(summary.OUTBOX, campaign_emitter())
        menu = frontend((GAME / 'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
        for variable in summary.VARIABLES:
            self.assertIn(f"GetVariableSystem.Clear('{variable}')", menu)


class SummaryHudTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native = (GAME / 'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        shortcuts = (GAME / 'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        cls.native = native
        cls.clock = adapt_clock(native, shortcuts, SESSION)
        cls.adapted = summary.adapt_hud(cls.clock, SESSION)

    def test_widgets_live_in_the_topbar_root_and_watch_in_meta_info(self):
        roots = {b.get('name'): b for b in parse(self.adapted).children if b.get('name')}
        names = lambda root: {b.get('name') for b in roots[root].descendants()}
        self.assertIn('aac_summary_toggle', names('ingame_topbar'))
        self.assertIn('aac_summary_publish_gold', names('ingame_topbar'))
        # 0.5.15: el relleno solo lo añade el emisor; el resumen no guarda ninguno.
        self.assertEqual(self.adapted.count('x' * 8192), self.clock.count('x' * 8192))
        self.assertIn('aac_campaign_summary_watch', names('meta_info'))
        self.assertNotIn('aac_summary_toggle', names('meta_info'))

    def test_native_receivers_are_kept(self):
        relevant = {'onclick', 'shortcut', 'enabled'}
        def own(block):
            while block is not None:
                if (block.get('name') or '').startswith('aac_'):
                    return True
                block = block.parent
            return False
        before = [(p.key, p.value) for b in parse(self.clock).descendants() if not own(b)
                  for p in b.properties if p.key in relevant]
        after = [(p.key, p.value) for b in parse(self.adapted).descendants() if not own(b)
                 for p in b.properties if p.key in relevant]
        self.assertEqual(after, before)

    def test_native_z_yields_to_alt_z(self):
        receivers = [b for b in parse(self.clock).descendants()
                     if any(p.key == 'shortcut' and p.value == 'decrease_speed_2' for p in b.properties)]
        self.assertEqual(len(receivers), 2)
        for block in receivers:
            self.assertIn('IsAltDown, Not(Or(IsCtrlDown, IsShiftDown))', block.get('enabled'))

    def test_alt_z_is_free_in_the_game_gui(self):
        for gui in (GAME / 'game/gui').rglob('*.gui'):
            self.assertNotIn('_alt_z', gui.read_text(encoding='utf-8-sig'), gui)


class SummaryCompanionTests(unittest.TestCase):
    def wire(self, header, text):
        return f'Running console command: help help AACS1|{header}|AAC_TEXT|{text}|AAC_END| xxx'.encode()

    def test_rejects_foreign_values_and_cleans_native_format(self):
        decoder = Decoder(SESSION, {}, campaign_summary=ENTRIES)
        state = decoder.feed(self.wire(f'{SESSION}|g|r|move|soldiers', 'Calidad: \x15high Buena\x15!'))[0]
        self.assertEqual(state.speech, 'Calidad: Buena.')
        self.assertEqual(decoder.feed(self.wire(f'{SESSION}|g|r|move|secret', 'x')), [])
        self.assertEqual(decoder.feed(self.wire(f'{SESSION}|g|r|jump|gold', 'x')), [])
        self.assertEqual(decoder.feed(self.wire(f'{SESSION}|g|r|move|gold', '')), [])
        self.assertEqual(decoder.feed(self.wire(f'otra|g|r|move|gold', 'Oro')), [])
        self.assertEqual(len(decoder.errors), 3)
        closed = decoder.feed(self.wire(f'{SESSION}|g|rr|close|gold', ''))[0]
        self.assertEqual(closed.speech, 'Resumen cerrado.')
        self.assertEqual(Decoder(SESSION, {}).feed(self.wire(f'{SESSION}|g|r|move|gold', 'Oro')), [])

    def test_level_icons_are_silent_and_long_tooltips_fit(self):
        import character_sheet_model as csm
        csm.unknown_icons.clear()
        decoder = Decoder(SESSION, {}, campaign_summary=ENTRIES)
        state = decoder.feed(self.wire(f'{SESSION}|g|r|move|renown', 'Nivel de renombre: @dynasty_prestige_icon_0! Desconocido'))[0]
        self.assertEqual(state.speech, 'Nivel de renombre: Desconocido.')
        decoder.feed(self.wire(f'{SESSION}|g|rr|move|soldiers', 'Calidad: @army_quality_icon_2! Calidad decente'))
        self.assertEqual(csm.unknown_icons, set())
        long = 'Ingresos: +1\n' * 2000
        detail = decoder.feed(self.wire(f'{SESSION}|g|rrr|detail|gold', long))[0]
        self.assertEqual(detail.kind, 'detail')
        self.assertEqual(decoder.errors, [])

    def test_tooltip_links_without_arguments_are_removed(self):
        """Run d29b1d49: el tooltip de dominio dejaba «:DOMAIN_LIMIT_GRACE_PERIOD_SINGULAR_LIST»."""
        raw = ('Castillo: 6\n\x15weak \x15TOOLTIP:DOMAIN_LIMIT_GRACE_PERIOD_SINGULAR_LIST \x15L 1 posesión '
               'recién adquirida\x15!\x15! no cuenta para el límite aún\x15!')
        state = Decoder(SESSION, {}, campaign_summary=ENTRIES).feed(self.wire(f'{SESSION}|g|r|detail|domain', raw))[0]
        self.assertNotIn('DOMAIN_LIMIT', state.speech)
        self.assertIn('1 posesión recién adquirida no cuenta para el límite aún', state.speech)

    def test_keyboard_trace_records_alt_z(self):
        edges = KeyEdges(summary=True, geography=True)
        down = edges.observe(0x5A, 0x104, True, alt=True)
        up = edges.observe(0x5A, 0x101, True)
        self.assertEqual((down['key'], down['phase'], up['key'], up['phase']), ('alt_z', 'down', 'alt_z', 'up'))
        self.assertEqual(KeyEdges(geography=True).observe(0x5A, 0x100, True)['key'], 'z')


if __name__ == '__main__':
    unittest.main()
