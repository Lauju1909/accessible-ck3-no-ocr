"""0.3.10: anuncio de los avisos del juego (toasts y feed, AACNT1) y Registro de mensajes (tecla M, AACMS1)."""
from contextlib import nullcontext
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import event_accessibility  # noqa: E402
from gui_source import parse  # noqa: E402
import messages_sheet as ms  # noqa: E402
import notifications as nt  # noqa: E402
from protocol import Decoder, NotificationMessage  # noqa: E402
from sheet_harness import Obj, base_environment  # noqa: E402
import speech  # noqa: E402
from test_gui_diagnostics import GuiEvaluator  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, environment, harness  # noqa: E402

LINK = '\x15ONCLICK:CHARACTER,123 '


def message(title: str, desc: str, date: str = '11 de octubre de 1066', count: int = 0) -> Obj:
    return Obj(GetTitle=title, GetDescription=desc, GetArrivalDate=Obj(GetString=date), GetConsolidationCount=count)


class Gui:
    """Productores de avisos generados, ejecutados con el evaluador de expresiones."""

    def __init__(self) -> None:
        self.e = GuiEvaluator()
        self.e.environment.update(base_environment())
        self.toast = parse(nt.toast_widgets(SESSION)).children[0]
        self.feed = parse(nt.feed_widgets(SESSION)).children[0]
        self.warm = parse(nt.warm_widget()).children[0]
        self.item = next(b for b in self.feed.descendants() if b.get('name') == 'aac_nt_feed_item')

    def state(self, block, suffix: str):
        return next(b for b in block.children if (b.get('name') or '').endswith(suffix))

    def run(self, block, **context) -> None:
        saved = dict(self.e.environment)
        self.e.environment.update(context)
        try:
            self.e.run(block)
        finally:
            self.e.environment.clear()
            self.e.environment.update(saved)

    def show_toast(self, item: Obj) -> None:
        self.run(self.state(self.toast, '_step'), PlayerMessageItem=item)

    def tick_feed(self, items: list[Obj]) -> None:
        for item in items:
            self.run(self.state(self.item, '_step'), PlayerMessageItem=item)

    def reset(self) -> None:
        self.run(self.state(self.warm, '_reset'))

    def warmed(self) -> None:
        self.run(self.state(self.warm, '_wait'))

    def take(self) -> NotificationMessage | None:
        """Lo que el emisor envía del buzón (y lo vacía), decodificado por la compañera."""
        wire = self.e.values.get(nt.OUTBOX, '')
        if not wire:
            return None
        self.e.values[nt.OUTBOX] = ''
        decoder = Decoder(SESSION, {}, notifications=True)
        items = decoder.feed(('Running console command: ' + wire).encode())
        assert decoder.errors == [], decoder.errors
        return items[0]


class ToastTests(unittest.TestCase):
    def test_a_toast_is_announced_once_with_title_and_description(self):
        g = Gui()
        toast = message('Grandeza de la corte aumentada', '• Tu corte real ahora tiene el nivel de grandeza de la corte 3')
        g.show_toast(toast)
        item = g.take()
        self.assertEqual(item.kind, 'toast')
        self.assertEqual(item.speech, 'Grandeza de la corte aumentada. • Tu corte real ahora tiene el nivel de grandeza de la corte 3.')
        # Sigue en pantalla 11 s: no se repite.
        g.show_toast(toast)
        self.assertIsNone(g.take())

    def test_a_toast_waits_for_a_free_outbox(self):
        g = Gui()
        g.e.values[nt.OUTBOX] = 'otro aviso'
        g.show_toast(message('Nuevo rasgo', 'Eres Valiente'))
        self.assertEqual(g.e.values[nt.OUTBOX], 'otro aviso')
        g.e.values[nt.OUTBOX] = ''
        g.show_toast(message('Nuevo rasgo', 'Eres Valiente'))
        self.assertEqual(g.take().title, 'Nuevo rasgo')

    def test_a_toast_leaving_the_screen_is_not_published(self):
        """Run 70cfe571: en la animación de salida el toast no tenía texto y se publicaba vacío."""
        g = Gui()
        g.show_toast(message('Grandeza de la corte aumentada', 'Nivel 3'))
        g.take()
        g.show_toast(message('', ''))
        self.assertIsNone(g.take())
        self.assertIn('ToastMessageHandler.HasMessage', g.toast.get('visible'))

    def test_consecutive_toasts_advance_the_sequence(self):
        g = Gui()
        g.show_toast(message('Primero', 'uno'))
        first = g.take()
        g.show_toast(message('Segundo', 'dos'))
        second = g.take()
        self.assertEqual((first.sequence, second.sequence), (1, 2))


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.g = Gui()
        self.g.reset()
        self.old = message('Orden militar católica fundada', f'{LINK}Los Orden del Temple ha sido fundada en Soana', '10 de octubre de 1066')

    def test_dynamic_names_are_checked_at_the_start(self):
        self.assertEqual(self.g.e.values['aac_nt_dyn_ok'], 'yes')
        self.assertEqual(self.g.e.values['aac_nt_epoch'], 'e')

    def test_entries_present_while_warming_are_not_announced(self):
        g = self.g
        g.tick_feed([self.old])
        self.assertIsNone(g.take())
        g.warmed()
        g.tick_feed([self.old])
        self.assertIsNone(g.take())

    def test_a_new_entry_is_announced_once(self):
        g = self.g
        g.warmed()
        g.tick_feed([self.old])
        item = g.take()
        self.assertEqual(item.kind, 'feed')
        self.assertEqual(item.speech, 'Orden militar católica fundada. Los Orden del Temple ha sido fundada en Soana.')
        g.tick_feed([self.old])
        self.assertIsNone(g.take())

    def test_two_new_entries_take_turns_in_the_outbox(self):
        g = self.g
        g.warmed()
        other = message('Nuevo cortesano', 'Ha llegado a tu corte')
        g.tick_feed([self.old, other])
        self.assertEqual(g.take().title, 'Orden militar católica fundada')
        g.tick_feed([self.old, other])
        self.assertEqual(g.take().title, 'Nuevo cortesano')
        g.tick_feed([self.old, other])
        self.assertIsNone(g.take())

    def test_a_grouped_message_that_grows_is_announced_again(self):
        g = self.g
        g.warmed()
        g.tick_feed([message('Cortesanos', 'Se unen a tu corte', count=2)])
        g.take()
        g.tick_feed([message('Cortesanos', 'Se unen a tu corte', count=3)])
        self.assertEqual(g.take().title, 'Cortesanos')

    def test_after_reloading_the_same_message_is_announced_again(self):
        g = self.g
        g.warmed()
        g.tick_feed([self.old])
        g.take()
        # Recarga (o cierre del menú de pausa): nueva época y calentamiento con el feed vacío.
        g.reset()
        g.warmed()
        g.tick_feed([self.old])
        self.assertEqual(g.take().title, 'Orden militar católica fundada')

    def test_feed_is_silent_without_dynamic_names(self):
        visible = self.g.feed.get('visible')
        self.assertIn("HasValue('aac_nt_dyn_ok', 'yes')", visible)


class GenerationTests(unittest.TestCase):
    def test_producers_live_inside_their_native_roots(self):
        hud = nt.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION)
        tree = parse(hud)
        roots = {b.kind: b for b in tree.children if b.kind in ('notifications_toasts', 'notifications_message_feed')}
        names = lambda block: {b.get('name') for b in block.descendants()}
        self.assertIn('aac_nt_toast', names(roots['notifications_toasts']))
        self.assertIn('aac_nt_feed', names(roots['notifications_message_feed']))
        meta = next(b for b in tree.children if b.get('name') == 'meta_info')
        self.assertIn('aac_nt_warm', names(meta))

    def test_notifications_go_after_events_and_are_cleared_at_the_menu(self):
        kinds = [name for name, _ in event_accessibility.OUTBOXES]
        self.assertEqual(kinds[-3:], ['event', 'notification', 'window_probe'])
        frontend = event_accessibility.frontend((GUI / 'frontend_main.gui').read_text(encoding='utf-8-sig'))
        for name in nt.VARIABLES:
            self.assertIn(f"Clear('{name}')", frontend)
        # Las claves de las partidas anteriores siguen existiendo: la época no se reinicia.
        self.assertNotIn(f"Clear('{nt.EPOCH}')", frontend)


class CompanionTests(unittest.TestCase):
    def test_protocol_requires_the_contract_and_rejects_bad_kinds(self):
        wire = f'Running console command: help help AACNT1|{SESSION}|toast|n|AAC_TITLE|Título|AAC_TEXT|Texto|AAC_END| x'.encode()
        decoder = Decoder(SESSION, {})
        self.assertEqual(decoder.feed(wire), [])
        self.assertTrue(decoder.errors[0].startswith('AACNT1:'))
        decoder = Decoder(SESSION, {}, notifications=True)
        self.assertEqual(decoder.feed(wire.replace(b'|toast|', b'|popup|')), [])
        self.assertTrue(decoder.errors[0].startswith('AACNT1:'))

    def test_a_notification_without_description_says_the_title(self):
        wire = f'Running console command: help help AACNT1|{SESSION}|feed|nn|AAC_TITLE|Heredero cambiado|AAC_TEXT||AAC_END| x'.encode()
        item = Decoder(SESSION, {}, notifications=True).feed(wire)[0]
        self.assertEqual((item.speech, item.sequence), ('Heredero cambiado.', 2))

    def test_queued_announcements_follow_the_last_navigation(self):
        queued = speech.Queued
        self.assertEqual(speech.pending_outputs(['a', queued('aviso'), 'b', queued('otro')]), ['b', queued('otro')])
        self.assertEqual(speech.pending_outputs([queued('uno'), queued('dos')]), [queued('uno'), queued('dos')])

    def test_queued_announcement_does_not_interrupt(self):
        records, spoken, ready = [], threading.Event(), threading.Event()
        dll = Mock()
        dll.Tolk_DetectScreenReader.return_value = 'NVDA'
        dll.Tolk_Output.return_value = True

        def report(record):
            records.append(record)
            if record['event'] == 'reader':
                ready.set()
            if record['event'] == 'tolk_output':
                spoken.set()
        with patch('speech.os.add_dll_directory', return_value=nullcontext()), patch('speech.ctypes.WinDLL', return_value=Mock()), \
                patch('speech.ctypes.CDLL', return_value=dll):
            voice = speech.Speech(Path('C:/fake'), report)
            try:
                self.assertTrue(ready.wait(2))
                voice.say('Grandeza de la corte aumentada.', interrupt=False)
                self.assertTrue(spoken.wait(2))
            finally:
                voice.close()
        dll.Tolk_Output.assert_called_once_with('Grandeza de la corte aumentada.', False)
        self.assertFalse(next(r for r in records if r['event'] == 'tolk_output')['interrupt'])


class LogEntry(Obj):
    pass


class MessagesSheetTests(unittest.TestCase):
    CONTEXTS = {'MessageSettingsWindow.GetMessageLogHistoryItems': 'MessageLogHistoryItem'}
    DATACONTEXTS = {'MessageLogHistoryItem.GetMessage': 'PlayerMessageItem'}

    def setUp(self):
        def entry(title, desc, date, tooltip=''):
            return LogEntry(GetMessage=Obj(GetTitle=title, GetDescription=desc, GetTooltip=tooltip,
                                           GetArrivalDate=Obj(GetStringShort=date)))
        # Run 70cfe571: el modelo va del más reciente al más antiguo; la fecha corta acaba en espacio duro.
        self.entries = [entry('Orden militar católica fundada', 'Los Orden del Temple ha sido fundada', '10 oct 1066 '),
                        entry('Grandeza de la corte aumentada', 'Tu corte real ahora tiene el nivel 3', '7 oct 1066 ',
                              'Tu corte real ahora tiene el nivel 3')]
        test = self

        class Window(Obj):
            @property
            def GetMessageLogHistoryItems(self):
                return test.entries
        loc = {'message_settings_tab_log': 'Registro de mensajes', 'message_settings_tab_settings': 'Configuración'}
        env = environment((), [])
        env['Localize'] = lambda key: loc.get(key, key)
        self.h = harness(self, ms, self.CONTEXTS, self.DATACONTEXTS, MessageSettingsWindow=Window(), **env)
        self.h.e.values.update(aac_ms_open='yes', log='true')

    def test_the_log_is_read_most_recent_first(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'messages')
        self.assertEqual(h.speak(), 'Pestaña Registro de mensajes. Orden militar católica fundada, 10 oct 1066. '
                                    'Los Orden del Temple ha sido fundada. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Grandeza de la corte aumentada, 7 oct 1066. Tu corte real ahora tiene el nivel 3.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tu corte real ahora tiene el nivel 3')
        # En el borde se queda y repite, como las demás hojas.
        self.assertEqual(h.speak('_down'), 'Grandeza de la corte aumentada, 7 oct 1066. Tu corte real ahora tiene el nivel 3.')
        self.assertEqual(h.speak('_up'), 'Orden militar católica fundada, 10 oct 1066. Los Orden del Temple ha sido fundada.')

    def test_empty_log(self):
        self.entries = []
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Registro de mensajes. Sin mensajes.')

    def test_settings_tab_is_pending(self):
        h = self.h
        del h.e.values['log']
        h.e.values['settings'] = 'true'
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Configuración. Lectura pendiente.')

    def test_generated_window_beats_and_marks_its_lifecycle(self):
        new_hud, windows = ms.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertIn('name = aac_ms_watch', new_hud)
        root = next(b for b in parse(windows['gui/window_message_settings.gui']).children if b.get('name') == ms.ROOT)
        self.assertTrue(any(b.get('name') == 'aac_ms_beat' for b in root.descendants()))
        shows = [b for b in root.children if b.kind == 'state' and b.get('name') in ('_show', '_hide')]
        self.assertTrue(all(any("'aac_ms_open'" in p.value for p in s.properties) for s in shows))

    def test_registered_as_the_last_dialog(self):
        spec = ms.SPEC
        # 0.4: el menú de vecinos (sin ventana del juego) va detrás: los mensajes ganan si se abren encima.
        # 0.4.1: declarar guerra y Ver guerra, después (los mensajes también ganan sobre ellas).
        # 0.4.2: llamar a la guerra e intervenir, entre las dos. 0.4.3: el estilo de vida y el enfoque de
        # educación, tras los mensajes.
        # 0.6.9: la lección del tutorial es la última (las demás ganan si se abren encima).
        # 0.7.13: el resumen de batalla vuelve al registro tras Ver guerra.
        self.assertEqual(campaign_sheets.layer('dialog')[-9:-1], (spec, *(campaign_sheets.spec(f) for f in
                                                                       ('lifestyle', 'education_focus', 'neighbors',
                                                                        'declare_war', 'war_choice', 'war_overview',
                                                                        'battle_summary'))))
        entry = campaign_sheets.manifest_entry(spec, ms.contract())
        self.assertEqual(entry['protocol'], 'AACMS1')
        for name in ms.VARIABLES:
            self.assertIn(name, campaign_sheets.variables())


if __name__ == '__main__':
    unittest.main()
