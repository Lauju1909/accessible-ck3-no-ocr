"""Lector del transporte de desarrollo. No envía teclas al juego.

0.4.4: la sonda de acantonamiento (station_model) puede hacer un clic de mapa verificado,
excepción a la regla del ratón autorizada por el jugador.
"""
from __future__ import annotations
import argparse
import ctypes
from ctypes import wintypes
from dataclasses import asdict, replace
import json
from pathlib import Path
import threading
import time
from protocol import Decoder, Focus, Item, ClockState, NotificationMessage, SummaryState, announcement
from province_model import LocationMap, ProvinceMessage, location_text, neighbor_text
from character_sheet_model import CAMPAIGN_NOTICES, CharacterSheetMessage, SheetOpenWatch, follows_confirmation
import character_sheet_model as sheet_icons
from speech import Speech
from keyboard_trace import KeyboardTrace
from gui_diagnostics import DiagnosticDecoder, CharacterProbeFeedback, LoadWatch
from collection_model import CollectionMessage, CollectionStore, CollectionView
from control_model import ControlSnapshot
from window_state import WindowStack, WindowTransition
from identity_model import IdentityObservation, IdentityStore
from station_model import Mouse, StationProbe
import voice_text


def is_typing(item: Item) -> bool:
    """0.6.2: el nombre de la partida se escribe en la fila de la hoja de guardar que dice «Escribe el nombre».

    0.9.3 (sesión f8130438): la hoja llega convertida en Item y el texto de la fila va en `name`; se leía un `text` que
    Item no tiene y el eco de las letras nunca se activaba. La regla `typing_row` reconoce la fila en los dos idiomas."""
    return item.window == 'pause_save_sheet' and bool(voice_text.rule('typing_row').match(item.name))


def collection_item(view: CollectionView) -> Item:
    message = view.message
    return Item(message.session, message.window, message.generation, message.revision,
                view.identity, view.identity, message.collection, True,
                view.name, view.description, 'text', source=view.source)

class GameProcess:
    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.user.GetForegroundWindow.argtypes = []
        self.user.GetForegroundWindow.restype = wintypes.HWND
        self.user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.user.GetWindowThreadProcessId.restype = wintypes.DWORD
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.kernel.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        self.handle = self.kernel.OpenProcess(0x00100000, False, pid)
        if not self.handle:
            raise OSError(ctypes.get_last_error(), 'No se puede observar el proceso de CK3')

    def alive(self) -> bool:
        return self.kernel.WaitForSingleObject(self.handle, 0) == 258

    def foreground(self) -> bool:
        pid = wintypes.DWORD()
        self.user.GetWindowThreadProcessId(self.user.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value == self.pid

    def close(self) -> None:
        self.kernel.CloseHandle(self.handle)

class Recorder:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.file = path.open('a', encoding='utf-8', buffering=1)
        self.lock = threading.Lock()

    def write(self, record: dict[str, object]) -> None:
        # 0.5.15: 'perf' (perf_counter, submilisegundo) para medir latencias; monotonic
        # solo distingue 15,6 ms en Windows. tools/latency_report.py los cruza.
        record = {'monotonic': time.monotonic(), 'perf': round(time.perf_counter(), 6),
                  'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **record}
        with self.lock:
            self.file.write(json.dumps(record, ensure_ascii=False)+'\n')

    def close(self) -> None:
        self.file.close()


from event_model import EventActivationWatch, EventMessage, EventReader, is_editing


def run(log: Path, manifest_file: Path, pid: int, diagnostic: bool, audit: Path) -> None:
    manifest = json.loads(manifest_file.read_text(encoding='utf-8-sig'))
    identities = {c['identity']: (c['logical_id'], c['section']) for c in manifest['controls']}
    readings = {c['identity']: (c['window'], c['logical_id'], c['section'], c['role'])
                for c in manifest.get('reading_controls', [])}
    window_contract = manifest.get('windows', {})
    sheet_contract = manifest.get('character_sheet', {})
    sheet_categories = sheet_contract.get('categories', {}) if sheet_contract.get('enabled') else {}
    realm_contract = manifest.get('realm_sheet', {})
    realm_categories = realm_contract.get('categories', {}) if realm_contract.get('enabled') else {}
    suggestions_contract = manifest.get('suggestions_panel', {})
    suggestion_categories = suggestions_contract.get('categories', {}) if suggestions_contract.get('enabled') else {}
    summary_contract = manifest.get('campaign_summary', {})
    summary_entries = summary_contract.get('entries', []) if summary_contract.get('enabled') else []
    stack = WindowStack(manifest['session'], window_contract)
    identities_observed = IdentityStore(manifest['session'], manifest.get('identity_families', {}))
    decoder = Decoder(manifest['session'], identities, readings,
                      controls=manifest.get('semantic_controls', {}), windows=window_contract,
                      collections=manifest.get('collections', {}),
                      identity_families=manifest.get('identity_families', {}),
                      campaign_clock=manifest.get('campaign_clock', {}).get('enabled', False),
                      event_surfaces=manifest.get('event_accessibility', {}).get('surfaces', []),
                      province=manifest.get('province_navigation', {}).get('enabled', False),
                      character_sheet=sheet_categories,
                      campaign_summary=summary_entries,
                      realm_sheet=realm_categories,
                      suggestions=suggestion_categories,
                      sheets=manifest.get('sheets', {}),
                      notifications=manifest.get('notifications', {}).get('enabled', False))
    # Procedencia de cada hoja en reader.jsonl (registro campaign_sheets desde 0.3.4).
    sheet_sources = {'character_sheet': 'native-character-window/', 'realm_sheet': 'native-my-realm-window/',
                     'suggestions': 'native-suggestions-panel/',
                     **{surface: entry['source'] for surface, entry in manifest.get('sheets', {}).items()}}
    gui_config = manifest.get('gui_diagnostics', {})
    gui_decoder = DiagnosticDecoder(manifest['session'], gui_config.get('targets', []))
    probe_feedback = CharacterProbeFeedback(manifest['session'], manifest.get('character_probe', {}))
    probe_notice: str | None = None
    loads = LoadWatch()
    focus = Focus()
    events = EventReader()
    activation = EventActivationWatch()
    event_read_error = False
    collections = CollectionStore(manifest['session'], manifest.get('collections', {}))
    recorder = Recorder(audit)
    process = GameProcess(pid)
    speech = None if diagnostic else Speech(Path(__file__).resolve().parents[1]/'mod', recorder.write)
    offset = log.stat().st_size if log.exists() else 0
    def event_stamp() -> tuple[int, int]:
        latest = events.latest
        return max(stack.stamp, (latest.generation, latest.revision) if latest else (0, 0))

    def keyboard_context() -> dict[str, object] | None:
        if activation.released:
            return None
        item = focus.latest
        if item is None:
            if stack.path == ('campaign', 'event'):
                return {'session': manifest['session'], 'window': 'event', 'focus': '',
                        'generation': stack.stamp[0], 'revision': stack.stamp[1],
                        'expanded': False, 'can_activate': False}
            return None
        return {'session': item.session, 'window': item.window, 'focus': item.logical_id,
                'generation': item.generation, 'revision': item.revision,
                'expanded': bool(events.latest and events.latest.expanded),
                'editing': is_editing(events.latest),
                'typing': is_typing(item),
                'name_row': getattr(item, 'kind', '') == 'name',
                'can_activate': not event_read_error and 'activate' in item.actions}

    keyboard = KeyboardTrace(pid, keyboard_context, character_probe=probe_feedback.enabled,
                             character_details=manifest.get('character_details', {}).get('enabled', False),
                             geography=manifest.get('geography', {}).get('enabled', False),
                             event_navigation=manifest.get('event_accessibility', {}).get('enabled', False),
                             province=manifest.get('province_navigation', {}).get('enabled', False),
                             summary=bool(summary_entries))
    active = False
    last_item: Item | None = None
    clock_stamp = (0, 0)
    province_stamp = (0, 0)
    sheet_stamp = (0, 0)
    # 0.9.0: último mensaje de hoja aceptado y el salto que se dice detrás de una confirmación.
    last_sheet_notice: tuple[str, str, float] | None = None
    queued_item: Item | None = None
    summary_stamp = (0, 0)
    notice_stamp = (0, 0)
    # 0.4: centros de los condados para el rumbo del menú de vecinos del señorío (Ctrl+Mayús+G).
    neighbor_centers = manifest.get('neighbors_map', {}).get('centers', {})
    # 0.7.5: provincias y vecindad para el rumbo y los condados de distancia de la ubicación en F1 (AACLOC).
    location_map = LocationMap.from_manifest(manifest.get('neighbors_map', {}))
    # 0.7.5 (run 1e2b6fb0): Ctrl+Intro sobre la ubicación de F1 publica «Cámara en …» y, medio segundo después, el
    # cierre de la ficha dice «Campaña.», que lo cortaba. El anuncio se repite en cola si el mensaje siguiente es «Campaña.».
    located: str | None = None
    requeued: str | None = None  # se dice en cola tras el anuncio del foco, al final del ciclo
    # Último aviso del juego por tipo (toast, feed): el emisor reenvía una vez el último mensaje.
    notifications: dict[str, NotificationMessage] = {}
    sheet_watch = SheetOpenWatch()
    # 0.4.4: sonda de acantonamiento (AACSP1): voz del estado y clic de mapa verificado.
    station = StationProbe(manifest['session'], Mouse(pid)) if manifest.get('station_probe', {}).get('enabled') else None
    dialog_surfaces = {surface for surface, entry in manifest.get('sheets', {}).items() if entry.get('layer') == 'dialog'}
    reported_icons: set[str] = set()
    last_spoken: tuple[object, ...] | None = None
    spoken_section: str | None = None  # sección del último elemento del menú principal dicho (0.6.22)
    keyboard_error_reported = False
    recorder.write({'event': 'start', 'pid': pid, 'session': manifest['session'], 'diagnostic': diagnostic, 'offset': offset})
    # 0.9.2: la voz sigue al idioma del juego. Hasta la primera marca de un mensaje (AACLANG), el de pdx_settings.txt
    # del perfil (padre de logs/); sin él, el inglés con el que arranca voice_text.
    profile_language = voice_text.settings_language(log.parent.parent)
    if profile_language:
        voice_text.set_language(profile_language)
    recorder.write({'event': 'language', 'source': 'settings' if profile_language else 'default',
                    'game_language': voice_text.game_language(), 'language': voice_text.language()})
    language_marks = voice_text.LanguageMarks()
    if gui_config:
        recorder.write({'event': 'gui_diagnostic_started', **gui_config})
    try:
        while process.alive():
            for event in keyboard.drain():
                recorder.write(event)
                latest = focus.latest
                announced = loads.key(event, time.monotonic(), latest is None or latest.enabled)
                if announced is not None:
                    recorder.write({'event': 'game_loading', 'text': announced, 'source': 'enter', 'foreground': process.foreground()})
                    if speech and process.foreground():
                        speech.say(announced)
                    last_item = None
                if event.get('event') == 'typed_key' and speech and process.foreground():
                    speech.say(event['text'])
                snapshot = event.get('last_snapshot') or {}
                if (event.get('event') == 'key_input' and event.get('key') == 'enter' and event.get('phase') == 'down'
                        and not event.get('repeat') and not any((event.get('modifiers') or {}).values())
                        and snapshot.get('window') == 'event' and snapshot.get('can_activate')):
                    activation.activate(event_stamp(), time.monotonic())
                if event.get('event') == 'keyboard_trace_error' and keyboard.event_navigation and not keyboard_error_reported:
                    keyboard_error_reported = True
                    if speech and process.foreground():
                        speech.say(voice_text.t('event_keyboard_error'))
            not_loaded = loads.expired(time.monotonic())
            if not_loaded is not None:
                recorder.write({'event': 'game_load_missing', 'text': not_loaded, 'foreground': process.foreground()})
                if speech and process.foreground():
                    speech.say(not_loaded)
            current_active = process.foreground()
            if active and not current_active:
                if speech:
                    speech.silence()
                recorder.write({'event': 'foreground_lost'})
            if not active and current_active:
                recorder.write({'event': 'foreground_gained'})
                # Se espera una nueva instantánea; no se repite información anterior a un modal.
                last_item = None
                last_spoken = None
            active = current_active
            if log.exists():
                if log.stat().st_size < offset:
                    offset = 0
                    decoder.pending = b''
                    gui_decoder.reset()
                    loads.reset()
                    focus = Focus()
                    events = EventReader()
                    activation = EventActivationWatch()
                    event_read_error = False
                    clock_stamp = (0, 0)
                    province_stamp = (0, 0)
                    sheet_stamp = (0, 0)
                    summary_stamp = (0, 0)
                    notice_stamp = (0, 0)
                    notifications = {}
                    sheet_watch = SheetOpenWatch()
                    stack = WindowStack(manifest['session'], window_contract)
                    identities_observed.reset()
                    collections = CollectionStore(manifest['session'], manifest.get('collections', {}))
                    last_item = None
                    recorder.write({'event': 'log_restarted'})
                    if speech and active:
                        speech.say(voice_text.t('menu_reconnected'))
                with log.open('rb') as stream:
                    stream.seek(offset)
                    chunk = stream.read(1024*1024)
                    offset += len(chunk)
                read_perf = time.perf_counter()
                # Antes de decodificar: los mensajes de este mismo bloque ya se dicen en el idioma que publican.
                published = language_marks.feed(chunk)
                if published is not None and voice_text.set_language(published):
                    recorder.write({'event': 'language', 'source': 'game', 'game_language': voice_text.game_language(),
                                    'language': voice_text.language()})
                # Conservar todos los receptores sin mover el foco. Solo la sonda
                # optativa puede producir un aviso, después de procesar ventanas.
                if station is not None:
                    for record, text in station.feed(chunk, time.monotonic()):
                        recorder.write({**record, 'text': text, 'foreground': active})
                        if text and speech and active:
                            speech.say(text)
                gui_records = gui_decoder.feed(chunk)
                for record in gui_records:
                    recorder.write(record)
                loading, load_confirmed = loads.feed(chunk, time.monotonic())
                if sheet_categories and sheet_watch.feed(chunk, time.monotonic()):
                    recorder.write({'event': 'character_window_opened', 'marker': 'character_window.cpp:1040'})
                if load_confirmed:
                    recorder.write({'event': 'game_load_confirmed', 'marker': "Setting idler 'Load Save'"})
                if loading is not None:
                    recorder.write({'event': 'game_loading', 'text': loading, 'source': 'engine', 'foreground': active})
                    if speech and active:
                        speech.say(loading)
                    last_item = None
                for error in gui_decoder.errors:
                    recorder.write({'event': 'gui_diagnostic_error', 'error': error})
                gui_decoder.errors.clear()
                decoded = decoder.feed(chunk)
                if decoded:
                    # 0.5.15: llegada de los mensajes del bloque; con la pulsación (input_perf) da
                    # la latencia del juego y con tolk_output, la de la compañera.
                    recorder.write({'event': 'log_chunk', 'read_perf': round(read_perf, 6), 'bytes': len(chunk),
                                    'messages': len(decoded),
                                    'decode_ms': round((time.perf_counter() - read_perf) * 1000, 3)})
                for item in decoded:
                    # Solo el mensaje inmediatamente posterior al anuncio «locate» puede repetirlo.
                    after_locate, located = located, None
                    if isinstance(item, EventMessage):
                        if (item.generation, item.revision) < stack.stamp:
                            recorder.write({'event': 'event_background_rejected', 'message': asdict(item)})
                            continue
                        text = events.accept(item)
                        if text is None:
                            recorder.write({'event': 'event_stale_rejected', 'message': asdict(item)})
                            continue
                        event_read_error = False
                        transition = WindowTransition(item.session, item.generation, item.revision, item.path)
                        changed_instance = focus.latest is None or focus.latest.generation != item.generation
                        if stack.apply(transition):
                            probe_notice = None
                            cancelled = identities_observed.cancel('Inventario interrumpido por un evento.')
                            if cancelled is not None:
                                recorder.write(cancelled)
                            collections.observe(item.session, item.path[-1], item.generation, item.revision)
                        if changed_instance:
                            focus.latest = None
                        recorder.write({'event': 'event_focus', 'message': asdict(item), 'foreground': active})
                        # Item no guarda el tipo del mensaje de evento (run cf26df54: AttributeError cerraba la compañera).
                        to_campaign = item.kind == 'campaign'
                        item = Item(item.session, item.path[-1], item.generation, item.revision,
                            item.kind, item.identity, 'event', item.enabled, item.name, item.description,
                            role='button' if item.kind in ('option', 'name', 'suggest') else 'text',
                            actions=('activate',) if item.kind in ('option', 'name', 'suggest', 'person') and item.enabled else (),
                            source='native-event-window/' + item.surface, speech_override=text)
                        if focus.accept(item):
                            stack.remember(item.identity, item.generation, item.revision)
                            last_item = item
                        if to_campaign and after_locate:
                            recorder.write({'event': 'province_locate_requeued', 'text': after_locate, 'foreground': active})
                            requeued = after_locate
                        continue
                    if isinstance(item, ClockState):
                        stamp = (item.generation, item.revision)
                        if stamp <= clock_stamp:
                            recorder.write({'event': 'clock_stale_rejected', 'state': asdict(item)})
                            continue
                        clock_stamp = stamp
                        recorder.write({'event': 'campaign_clock', 'state': asdict(item), 'foreground': active})
                        if active and speech:
                            speech.say(item.speech)
                        continue
                    if isinstance(item, SummaryState):
                        # Capa del foco Campaña: no cambia la pila de ventanas ni el foco.
                        stamp = (item.generation, item.revision)
                        if stamp <= summary_stamp:
                            recorder.write({'event': 'summary_stale_rejected', 'state': asdict(item)})
                            continue
                        summary_stamp = stamp
                        recorder.write({'event': 'campaign_summary', 'state': asdict(item), 'text': item.speech,
                                        'foreground': active})
                        if active and speech:
                            speech.say(item.speech)
                        continue
                    if isinstance(item, ProvinceMessage):
                        stamp = (item.generation, item.revision)
                        if stamp <= province_stamp:
                            recorder.write({'event': 'province_stale_rejected', 'message': asdict(item)})
                            continue
                        province_stamp = stamp
                        recorder.write({'event': 'province', 'message': asdict(item), 'text': item.speech,
                                        'foreground': active})
                        if active and speech:
                            speech.say(item.speech)
                        located = item.speech if item.kind == 'locate' else None
                        continue
                    if isinstance(item, CharacterSheetMessage) and item.text.startswith('AACNB~'):
                        # 0.4: nodo del menú de vecinos: datos técnicos que la compañera convierte en voz
                        # (rumbo desde la capital del personaje con los centros de los condados).
                        node = neighbor_text(item.text, neighbor_centers)
                        # Al abrir se dice la categoría («Vecinos por tierra») para orientarse.
                        item = replace(item, text=f'{item.category_label}. {node}' if item.notice == 'open' and item.category_label else node)
                    if isinstance(item, CharacterSheetMessage) and item.text.startswith('AACLOC~'):
                        item = replace(item, text=location_text(item.text, location_map))
                    if isinstance(item, NotificationMessage):
                        # Toast o entrada del feed: no cambia la pila ni el foco y no interrumpe lo que
                        # se está diciendo (decisión del jugador del 12 de octubre de 2026).
                        if notifications.get(item.kind) == item:
                            recorder.write({'event': 'notification_duplicate_rejected', 'message': asdict(item)})
                            continue
                        notifications[item.kind] = item
                        recorder.write({'event': 'notification', 'message': asdict(item), 'text': item.speech,
                                        'foreground': active})
                        if active and speech:
                            speech.say(item.speech, interrupt=False)
                        continue
                    if isinstance(item, CharacterSheetMessage) and item.notice in CAMPAIGN_NOTICES:
                        # «Nueva pista» / «Nueva alerta»: aviso de Campaña, sin cambiar la pila ni el foco.
                        stamp = (item.generation, item.revision)
                        if stamp <= notice_stamp:
                            recorder.write({'event': 'suggestions_notice_stale_rejected', 'message': asdict(item)})
                            continue
                        notice_stamp = stamp
                        recorder.write({'event': 'suggestions_notice', 'message': asdict(item), 'text': item.speech,
                                        'foreground': active})
                        if active and speech:
                            speech.say(item.speech)
                        continue
                    if isinstance(item, CharacterSheetMessage):
                        stamp = (item.generation, item.revision)
                        if stamp < stack.stamp:
                            recorder.write({'event': f'{item.surface}_background_rejected', 'message': asdict(item)})
                            continue
                        if stamp <= sheet_stamp:
                            recorder.write({'event': f'{item.surface}_stale_rejected', 'message': asdict(item)})
                            continue
                        sheet_stamp = stamp
                        now = time.monotonic()
                        after_confirmation = follows_confirmation(last_sheet_notice, item, now)
                        last_sheet_notice = (item.surface, item.notice, now)
                        # Run 7cfbfa4b (0.3.7): una pista abre F1 y una interacción encima; la
                        # interacción (capa de diálogos) tapa la ficha y es ella la que se lee.
                        if item.surface == 'character_sheet' or item.surface in dialog_surfaces:
                            sheet_watch.confirm()
                        transition = WindowTransition(item.session, item.generation, item.revision, item.path)
                        if stack.apply(transition):
                            cancelled = identities_observed.cancel('Inventario interrumpido por una hoja de campaña.')
                            if cancelled is not None:
                                recorder.write(cancelled)
                            collections.observe(item.session, item.path[-1], item.generation, item.revision)
                        recorder.write({'event': item.surface, 'message': asdict(item), 'text': item.speech,
                                        'foreground': active})
                        if active and speech and item.count > 1 and item.index in (0, item.count - 1):
                            speech.boundary_tone('start' if item.index == 0 else 'end')
                        native = sheet_sources[item.surface]
                        item = Item(item.session, item.surface, item.generation, item.revision,
                            item.identity, item.identity, item.category, True, item.text, '', role='text',
                            source=native + item.category, speech_override=item.speech)
                        if after_confirmation:
                            queued_item = item
                        if focus.accept(item):
                            stack.remember(item.identity, item.generation, item.revision)
                            last_item = item
                        continue
                    if isinstance(item, WindowTransition):
                        if stack.apply(item):
                            if item.path[-1] in ('campaign', 'event'):
                                focus.latest = None
                            if item.path[-1] != 'bookmarks':
                                probe_notice = None
                            last_item = None
                            cancelled = identities_observed.cancel('Inventario interrumpido por cambio de ventana.')
                            if cancelled is not None:
                                recorder.write(cancelled)
                            if speech and active:
                                speech.silence()
                            collections.observe(item.session, item.path[-1], item.generation, item.revision)
                            recorder.write({'event': 'window_transition', 'transition': asdict(item)})
                        continue
                    if isinstance(item, IdentityObservation):
                        if stack.accepts(item.session, item.window, item.generation, stack.stamp[1]):
                            recorder.write({'event': 'identity_observation', 'observation': asdict(item)})
                            validation = identities_observed.accept(item)
                            if validation is not None:
                                recorder.write(validation)
                        continue
                    if window_contract:
                        # El menú anterior conserva AAC1 y su generación de retorno.
                        if item.window == 'main' and item.generation > stack.stamp[0]:
                            stack.apply(WindowTransition(item.session, item.generation, item.revision, ('main',)))
                        if not stack.accepts(item.session, item.window, item.generation, item.revision):
                            recorder.write({'event': 'background_snapshot_rejected', 'window': item.window,
                                            'generation': item.generation, 'revision': item.revision})
                            continue
                    if isinstance(item, ControlSnapshot):
                        recorder.write({'event': 'control_state', 'control': asdict(item)})
                        if not item.state.visible:
                            continue
                        item = Item(item.session, item.window, item.generation, item.revision,
                            item.identity, item.identity, item.section, item.state.enabled, item.name,
                            item.description, item.role, item.value, item.state.checked, item.state.selected,
                            item.state.busy, item.actions, item.source)
                    if isinstance(item, CollectionMessage):
                        recorder.write({'event': 'collection_message', 'message': asdict(item)})
                        view = collections.accept(item)
                        if view is None:
                            continue
                        recorder.write({'event': 'collection_view', 'view': asdict(view)})
                        item = collection_item(view)
                    if focus.accept(item):
                        stack.remember(item.identity, item.generation, item.revision)
                        collections.observe(item.session, item.window, item.generation, item.revision)
                        last_item = item
                        recorder.write({'event': 'snapshot', 'item': asdict(item), 'foreground': active})
                for error in decoder.errors:
                    recorder.write({'event': 'protocol_error', 'error': error})
                if sheet_icons.unknown_icons - reported_icons:
                    recorder.write({'event': 'character_sheet_unknown_icons',
                                    'icons': sorted(sheet_icons.unknown_icons - reported_icons)})
                    reported_icons |= sheet_icons.unknown_icons
                if decoder.errors and stack.path == ('bookmarks', 'character') and last_item is None:
                    notice = voice_text.t('character_field_error')
                    recorder.write({'event': 'character_field_error', 'text': notice})
                    if speech and active:
                        speech.say(notice)
                if active and speech and any(error.startswith('AACT1:') for error in decoder.errors):
                    speech.say(voice_text.t('clock_error'))
                if active and speech and any(error.startswith('AACF1:') for error in decoder.errors):
                    speech.say(voice_text.t('sheet_data_error'))
                if active and speech and any(error.startswith('AACR1:') for error in decoder.errors):
                    speech.say(voice_text.t('data_error'))
                if active and speech and any(error.startswith('AACA1:') for error in decoder.errors):
                    speech.say(voice_text.t('hint_error'))
                if active and speech and any(error.startswith('AACNT1:') for error in decoder.errors):
                    speech.say(voice_text.t('notice_error'),
                               interrupt=False)
                if active and speech and any(error.startswith('AACP1:') for error in decoder.errors):
                    speech.say(voice_text.t('province_error'))
                if any(error.startswith('AACE1:') for error in decoder.errors):
                    event_read_error = True
                    last_item = None
                    if active and speech:
                        speech.say(voice_text.t('event_item_error'))
                decoder.errors.clear()
                for error in collections.errors:
                    recorder.write({'event': 'collection_error', 'error': error})
                collections.errors.clear()
                # Los logs pueden agrupar entrada/salida del tutorial y el primer
                # diagnóstico en un bloque. Decidir la voz con la ventana final.
                if stack.path == ('bookmarks',):
                    for record in gui_records:
                        notice = probe_feedback.accept(record, current_generation=stack.stamp[0])
                        if notice is not None:
                            recorder.write({'event': 'character_probe_observed', 'session': manifest['session'],
                                            'marker': probe_feedback.marker, 'count': record['callback_count'], 'text': notice})
                            probe_notice = notice
            if station is not None:
                for record, text in station.poll(time.monotonic()):
                    recorder.write({**record, 'text': text, 'foreground': active})
                    if text and speech and active:
                        speech.say(text)
            # Tras Intro en una opción debe llegar otro evento o «Campaña».
            activation.observe(event_stamp())
            # Con un diálogo leído encima (interacción, matrimonio) la ficha está tapada, no muda.
            if sheet_watch.expire(time.monotonic()) and not (stack.path and stack.path[-1] in dialog_surfaces):
                notice = voice_text.t('character_sheet_silent')
                recorder.write({'event': 'character_sheet_unconfirmed', 'text': notice})
                if speech and active:
                    speech.say(notice)
            if activation.expire(time.monotonic()):
                notice = voice_text.t('campaign_unconfirmed')
                recorder.write({'event': 'event_activation_unconfirmed', 'stamp': list(activation.stamp), 'text': notice})
                if speech and active:
                    speech.say(notice)
            expired = collections.expire()
            identity_expired = identities_observed.expire()
            if identity_expired is not None:
                recorder.write(identity_expired)
            if expired is not None:
                recorder.write({'event': 'collection_view', 'view': asdict(expired)})
                item = collection_item(expired)
                if focus.accept(item):
                    last_item = item
            if probe_notice is not None and active and speech:
                speech.say(probe_notice)
                recorder.write({'event': 'character_probe_notice', 'text': probe_notice})
                probe_notice = None
                last_item = None
            if last_item is not None:
                # El último control recibido reemplaza los intermedios del mismo bloque del log.
                key = (last_item.window, last_item.generation, last_item.revision, last_item.identity,
                       last_item.name, last_item.enabled, last_item.description, last_item.value,
                       last_item.checked, last_item.selected, last_item.busy, last_item.actions)
                if active and speech and key != last_spoken:
                    speech.say(announcement(last_item, spoken_section), interrupt=last_item is not queued_item)
                    last_spoken = key
                    spoken_section = last_item.section if last_item.window == 'main' else None
                last_item = None
                queued_item = None
            if requeued is not None:
                if active and speech:
                    speech.say(requeued, interrupt=False)
                requeued = None
            time.sleep(0.025)
        recorder.write({'event': 'game_disconnected'})
    finally:
        if gui_config:
            recorder.write(gui_decoder.coverage())
        keyboard.close()
        for event in keyboard.drain():
            recorder.write(event)
        if speech:
            speech.close(voice_text.t('game_closed') if active and not process.alive() else '')
        process.close()
        recorder.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--diagnostic', action='store_true')
    args = parser.parse_args()
    run(args.log, args.manifest, args.pid, args.diagnostic, args.audit)
