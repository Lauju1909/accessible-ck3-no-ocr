"""0.4.2: llamar a la guerra e intervenir en una guerra (AACCW1), una hoja para las dos ventanas."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
from gui_source import parse  # noqa: E402
from protocol import Decoder  # noqa: E402
from sheet_harness import Obj, SheetHarness  # noqa: E402
import war_choice_sheet as wc  # noqa: E402
from test_interaction_sheets import effects, option  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, candidate, environment  # noqa: E402
from test_war_sheets import Live  # noqa: E402

W = wc.W


class WarChoiceTests(unittest.TestCase):
    """Llamar a la guerra; intervenir comparte la hoja con otra variante (InterfereTests)."""
    WINDOW = wc.CALL_ALLY
    ITEM = 'CallAllyWarItem'
    SHEET = wc.CALL_ALLY_SHEET
    NAME = 'Llamar a la guerra'

    def setUp(self):
        self.log = log = []
        self.selected = None
        self.tab = 'accept'
        test = self
        self.me = candidate('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        self.other = candidate('Bjorn', 2, IsPlayer=False, GetShortUIName='Bjorn')

        def war(name, enabled=True, tooltip=''):
            item = Live(GetWar=Obj(GetName=name), IsEnabled=enabled, GetTooltip=tooltip,
                        live={'IsSelected': lambda: test.selected is item,
                              'OnClick': lambda: (log.append(('war', name)), setattr(test, 'selected', item))[0]})
            return item
        self.wars = [war('Guerra por Viken', tooltip='Bjorn puede unirse'),
                     war('Guerra de Escocia', enabled=False, tooltip='Bjorn ya está en esta guerra')]
        self.options = [option('Usar anzuelo', log)]
        self.window = Live(GetCallAllyDescription='Bjorn es tu aliado y puede unirse a tus guerras.',
                           GetWarItems=self.wars, GetSendOfferTooltip='Elige una guerra',
                           live={'HasWars': lambda: bool(test.wars), 'CanSendOffer': lambda: test.selected is not None,
                                 'Send': lambda: log.append(('send',))})
        self.base = Obj(GetSendName=self.NAME, GetPuppetOrActor=self.me, GetRecipient=self.other,
                        IsActorRecipientSame=False, HasInteractionDescription=True,
                        GetInteractionDescription='Pide a un aliado que se una a tu guerra.', GetInteractionTooltip='',
                        GetEffectsDescription=effects(self, self.me, self.other), GetOptionItems=self.options,
                        HasExclusiveOptions=False, HasOptions=True, ShouldShowAnswer=True, IsForcedToAccept=False,
                        GetAnswer='Aceptará', IsAiMaybe=False, GetAnswerScore=12, GetAnswerReason='Es tu aliado',
                        HasOnDeclineSummary=True, GetOnDeclineSummary='Romperá la alianza')
        contexts = {f'{self.WINDOW}.GetWarItems': self.ITEM, f'{W}.GetOptionItems': 'OptionItem',
                    f'{W}.GetEffectsDescription.GetDisplayedEffects.GetMainEffect.GetOtherEffects': 'InteractionOtherEffect'}
        decoder = {'sheets': {self.SHEET.window: campaign_sheets.manifest_entry(wc.SPEC, wc.contract())}}
        self.h = SheetHarness(self, self.SHEET, SESSION, contexts, {}, decoder=decoder,
                              environment={self.WINDOW: self.window, W: self.base, **environment((), [])})
        self.h.e.values.update(aac_cw_open='yes')

    def test_reading_order_choose_a_war_and_send(self):
        h = self.h
        h.e.values['aac_campaign_focus'] = 'interaction_menu'     # se abre desde el menú de interacciones
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'war_choice')
        self.assertEqual(h.speak(), 'Llamar a la guerra, a Bjorn.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Pide a un aliado que se una a tu guerra.')
        self.assertEqual(h.speak('_down'), 'Bjorn es tu aliado y puede unirse a tus guerras.')
        self.assertEqual(h.speak('_down'), 'Guerra por Viken.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Bjorn puede unirse')
        self.assertEqual(h.speak('_down'), 'Guerra de Escocia, no disponible.')
        # Una guerra no disponible dice el motivo del juego y no se elige.
        h.press('confirm')
        self.assertEqual(h.announce(), 'Bjorn ya está en esta guerra.')
        self.assertEqual(self.log, [])
        # Sin guerra elegida no se puede enviar: Ctrl+Intro dice el motivo.
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige una guerra.')
        # Intro elige como el clic y relee la guerra; el cursor se queda en ella.
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('war', 'Guerra por Viken')])
        h.settle()
        self.assertEqual(h.publish().speech, 'Guerra por Viken, elegida.')
        self.assertEqual(h.e.values['aac_cw_cursor'], 'wars/0')
        self.assertEqual(h.speak('_down'), 'Guerra de Escocia, no disponible.')
        self.assertEqual(h.speak('_down'), 'Efectos: INTERACTION_SHOW_ACCEPT_EFFECTS.')
        self.assertEqual(h.speak('_down'), 'Sobre ti: +10 de prestigio.')
        self.assertEqual(h.speak('_down'), 'Sobre Bjorn: +20 de opinión.')
        self.assertEqual(h.speak('_down'), 'Su esposa se enfada.')
        self.assertEqual(h.speak('_down'), 'Usar anzuelo, desactivada.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Activada: Usar anzuelo.')
        self.assertEqual(h.speak('_down'), 'Aceptará, puntuación +12.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Es tu aliado. Romperá la alianza')
        self.assertEqual(h.speak('_down'), 'Llamar a la guerra: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('send',))
        self.assertEqual(h.announce(), 'Enviando: Llamar a la guerra.')

    def test_send_is_not_available_until_a_war_is_chosen(self):
        h = self.h
        h.claim()
        h.publish()
        for _ in range(9):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Llamar a la guerra. No disponible: Elige una guerra.')

    def test_first_creation_run_does_not_move_the_cursor(self):
        """Lección de 0.4.1 (runs e1ac1d96 y ba389d0a): el ciclo de cada widget corre una vez al crearse."""
        import re
        h = self.h
        h.claim()
        h.speak()
        markers = re.compile(r'_(forward|back|next|first|last|firstk|lastk|skip)$')

        def outside_items(block):
            parent = block.parent
            while parent is not None:
                if parent.kind == 'item':
                    return False
                parent = parent.parent
            return True
        resolvers = [b for b in h.window.descendants() if b.kind == 'widget' and markers.search(b.get('name') or '')
                     and outside_items(b)]
        self.assertTrue(resolvers)
        for block in resolvers:
            h.step(block)
        self.assertEqual(h.e.values['aac_cw_cursor'], 'heading')
        self.assertIn(h.speak('_down'), ('Bjorn es tu aliado y puede unirse a tus guerras.',
                                         'Selecciona una de las guerras de Bjorn.'))

    def test_detail_is_evaluated_once_while_the_cursor_rests(self):
        """Run 34c20461: con Mayús+V sobre una interacción con un tooltip roto del juego, error.log
        recibió 27 líneas por segundo hasta mover el cursor: el productor del detalle latía siempre."""
        calls = []
        war = self.wars[0]
        war.__dict__['live']['GetTooltip'] = lambda: (calls.append(1), 'Bjorn puede unirse')[1]
        del war.__dict__['GetTooltip']
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Bjorn puede unirse')
        evaluated = len(calls)
        for _ in range(5):
            self.assertIsNone(h.publish())
        self.assertEqual(len(calls), evaluated)
        self.assertFalse([b for b, _ in h.live() if (b.get('name') or '').endswith('_publish')])
        # Moverse vuelve a publicar.
        self.assertEqual(h.speak('_down'), 'Guerra de Escocia, no disponible.')

    def test_without_wars(self):
        self.wars.clear()
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        self.assertEqual(h.speak('_down'), f'{self.EMPTY}.')

    EMPTY = 'CALL_ALLY_NO_WARS'


class InterfereTests(WarChoiceTests):
    """Intervenir en una guerra: la misma hoja con su contexto; sin opciones y la descripción rehecha."""
    WINDOW = wc.INTERFERE
    ITEM = 'InterfereInWarWarItem'
    SHEET = wc.INTERFERE_SHEET
    NAME = 'Ofrecer unirse a la guerra'
    EMPTY = 'INTERFERE_IN_WAR_NO_WARS'

    def test_reading_order_choose_a_war_and_send(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Ofrecer unirse a la guerra, a Bjorn.')
        # INTERFERE_IN_WAR_DESCRIPTION tiene el contexto del destinatario: se rehace con su nombre.
        self.assertEqual(h.speak('_down'), 'Selecciona una de las guerras de Bjorn.')
        self.assertEqual(h.speak('_down'), 'Guerra por Viken.')
        h.press('confirm')
        h.settle()
        self.assertEqual(h.publish().speech, 'Guerra por Viken, elegida.')
        h.speak('_down')
        for _ in range(4):
            h.speak('_down')
        # La ventana no muestra opciones: tras los efectos, la respuesta.
        self.assertEqual(h.speak('_down'), 'Aceptará, puntuación +12.')
        self.assertEqual(h.speak('_down'), 'Ofrecer unirse a la guerra: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('send',))
        self.assertEqual(h.announce(), 'Enviando: Ofrecer unirse a la guerra.')

    def test_send_is_not_available_until_a_war_is_chosen(self):
        h = self.h
        h.claim()
        h.publish()
        for _ in range(8):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Ofrecer unirse a la guerra. No disponible: Elige una guerra.')


class GenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hud, cls.windows = wc.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)

    def test_both_windows_beat_mark_and_cede_send(self):
        for relative, root_name, _, variant in wc.WINDOWS:
            with self.subTest(window=root_name):
                source = (GAME / relative).read_text(encoding='utf-8-sig')
                self.assertEqual(variant.audit(source, GUI, BINDINGS), [])
                tree = parse(self.windows[relative.removeprefix('game/')])
                root = next(b for b in tree.children if b.get('name') == root_name)
                self.assertTrue(any(b.get('name') == 'aac_cw_beat' for b in root.descendants()))
                states = {s.get('name'): s for s in root.children if s.kind == 'state'}
                self.assertIn("aac_cw_open', 'yes'", ''.join(p.value for p in states['_show'].properties))
                send = next(b for b in tree.descendants() if (b.get('name') or '').strip('"') == 'send_offer_button')
                self.assertIn('aac_campaign_focus', next(p.value for p in send.properties if p.key == 'enabled'))
        self.assertIn('name = aac_cw_watch', self.hud)

    def test_interfere_keeps_its_native_show_and_hide(self):
        tree = parse(self.windows['gui/interaction_interfere_in_war.gui'])
        root = next(b for b in tree.children if b.get('name') == 'interfere_in_war_interaction_window')
        states = {s.get('name'): ''.join(p.value for p in s.properties) for s in root.children if s.kind == 'state'}
        self.assertIn("Set( 'interaction_window_open', 'true' )", states['_show'])
        self.assertIn("Clear( 'interaction_window_open' )", states['_hide'])

    def test_variants_share_the_keys_of_the_sheet(self):
        self.assertEqual(wc.CALL_ALLY_SHEET.variables(), wc.INTERFERE_SHEET.variables())


class WatchTests(unittest.TestCase):
    """Run 34c20461: «Ventana del juego sin lectura todavía» con «Negociar alianza» abierta y sin
    ventana nueva. Un solo pulso sin latido borraba la apertura y la ventana se cedía a sí misma."""

    def pulse(self, e, fresh=False):
        import main_tab_sheet
        widget = next(b for b in parse(main_tab_sheet.watch(wc.SHEET, fresh)).descendants()
                      if b.get('name') == 'aac_cw_watch')
        e.run(next(b for b in widget.children if b.get('name') == 'aac_cw_watch_step'))

    def test_one_missed_beat_keeps_the_window_open_and_two_close_it(self):
        from test_gui_diagnostics import GuiEvaluator
        e = GuiEvaluator()
        e.values.update(aac_cw_open='yes', aac_cw_seen='yes', aac_cw_char='Llamar a la guerra/2')
        self.pulse(e, fresh=True)
        self.assertEqual(e.values['aac_cw_open'], 'yes')
        self.pulse(e, fresh=True)                       # un latido perdido
        self.assertEqual(e.values['aac_cw_open'], 'yes')
        e.values['aac_cw_seen'] = 'yes'                 # la ventana vuelve a latir
        self.pulse(e, fresh=True)
        self.pulse(e, fresh=True)
        self.assertEqual(e.values['aac_cw_open'], 'yes')
        self.pulse(e, fresh=True)                       # segundo pulso seguido sin latido: cerrada
        self.assertEqual(e.values['aac_cw_open'], '')
        self.assertEqual(e.values['aac_cw_char'], 'Llamar a la guerra/2')
        self.pulse(e, fresh=True)                       # con «fresh», la identidad se borra después
        self.assertEqual(e.values['aac_cw_char'], '')
        self.assertEqual(e.values['aac_cw_open'], '')

    def test_never_opened_stays_closed(self):
        from test_gui_diagnostics import GuiEvaluator
        e = GuiEvaluator()
        for _ in range(3):
            self.pulse(e)
            self.assertEqual(e.values.get('aac_cw_open'), '')


class RegistryTests(unittest.TestCase):
    def test_manifest_entry_is_decoded_without_companion_code(self):
        contract = wc.contract()
        entry = campaign_sheets.manifest_entry(wc.SPEC, contract)
        decoder = Decoder(SESSION, {}, sheets={wc.SHEET.window: entry})
        wire = (f'Running console command: help help AACCW1|{SESSION}|g|r|category|0|war_choice|scalar|-1|0'
                '|AAC_CATEGORY|Categoría|AAC_TAB||AAC_TEXT|Dato|AAC_END|').encode()
        item = decoder.feed(wire)[0]
        self.assertEqual(decoder.errors, [])
        self.assertEqual((item.surface, item.speech), (wc.SHEET.window, 'Categoría. Dato.'))
        for name in wc.VARIABLES:
            self.assertIn(name, campaign_sheets.variables())

    def test_declares_the_window_classes_and_gui_mode_from_the_start(self):
        """Decisión del jugador: en 0.4.1 se perdieron dos pruebas por la clase M y el modo de la interfaz."""
        self.assertEqual(wc.SPEC.classes, campaign_sheets.ALL_CLASSES)
        self.assertTrue(wc.SPEC.gui_mode)
        order = [s.focus for s in campaign_sheets.SHEETS]
        self.assertLess(order.index('war_choice'), order.index('war_overview'))

    def test_windows_are_new_installer_files(self):
        """No eran salidas de eventos: el instalador las añade a su inventario (lección del run 71ff5cda)."""
        events = set(json.loads((ROOT / 'tools/event_contract.json').read_text(encoding='utf-8'))['outputs'])
        common = (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8-sig')
        builder = (ROOT / 'tools/build_mod.py').read_text(encoding='utf-8')
        for name in ('interaction_call_ally.gui', 'interaction_interfere_in_war.gui'):
            self.assertNotIn(f'gui/{name}', events)
            self.assertIn(f"'gui/{name}'", common)
            self.assertIn(f"'{name}'", builder)


if __name__ == '__main__':
    unittest.main()
