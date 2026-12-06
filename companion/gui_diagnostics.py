"""AACD1: diagnóstico propio del motor, separado del foco y de la voz."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re

import voice_text

PREFIX = b'Running console command: help help AACD1|'
END = b'|AAC_DEND|'
MAX_MESSAGE = 32768
WINDOW_IDS = frozenset(('', 'main', 'tutorial', 'bookmarks', 'rules', 'rules_preset', 'dlc', 'dlc_info', 'character', 'lobby', 'geography', 'lobby_character', 'campaign', 'event'))


@dataclass(frozen=True)
class EngineContext:
    generation: int
    revision: int
    window: str
    main_focus: str
    tutorial_focus: str
    bookmarks_focus: str
    main_active: bool
    bookmarks_active: bool
    tutorial_prompt: bool | None


def parse_context(fields: list[str]) -> EngineContext:
    if len(fields) != 9:
        raise ValueError('Contexto AACD1 incompleto.')
    generation, revision, window, main, tutorial, bookmarks, main_active, bm_active, modal = fields
    if not re.fullmatch('g{0,4096}', generation) or not re.fullmatch('r{0,4096}', revision):
        raise ValueError('Generación o revisión AACD1 inválida.')
    if window not in WINDOW_IDS:
        raise ValueError('Ventana AACD1 inválida.')
    for focus in (main, tutorial, bookmarks):
        if not re.fullmatch('[a-z_]{0,64}', focus):
            raise ValueError('Foco AACD1 inválido.')
    if main_active not in ('0', '1') or bm_active not in ('0', '1') or modal not in ('0', '1', 'unknown'):
        raise ValueError('Estado del motor AACD1 inválido.')
    return EngineContext(len(generation), len(revision), window, main, tutorial, bookmarks,
                         main_active == '1', bm_active == '1', None if modal == 'unknown' else modal == '1')


@dataclass(frozen=True)
class GuiDiagnostic:
    session: str
    target: str
    callback_count: int
    counter_overflow: bool
    context: EngineContext
    widget_name: str
    raw_shortcut: str
    shortcut: str
    shortcut_context: EngineContext | None
    last_callback: EngineContext | None

    def record(self, delta: int) -> dict[str, object]:
        return {'event': 'gui_diagnostic', **asdict(self), 'callback_delta': delta,
                'callbacks_coalesced': delta > 1,
                # Las consultas todavía requieren contraste vivo con un atajo conocido.
                'shortcut_query_status': 'unvalidated' if self.shortcut_context else 'not_observed',
                'shortcut_contains_expression': any(c in self.raw_shortcut + self.shortcut for c in '[]$'),
                'timing': 'received; context sampled in engine; callback context captured before action'}


# Avisos de carga: claves de voice_text (0.9.2), en el idioma del juego.
CONTINUE_NOTICE = 'continuing_game'
LOADING_NOTICE = 'loading_game'
LOAD_MARKER = b"Setting idler 'Load Save'"
ENTER_WINDOW = 60.0
# 0.9.0 (run f3092a33): un Intro un segundo después de traer CK3 al frente se anunció y el juego no lo recibió; el
# jugador esperó 27 s en el menú. La marca llega 4-9 s después de un Intro que carga (run 061f3ec8): sin ella a los
# 15 s se avisa, y si la carga llega después se dice «Cargando partida».
LOAD_TIMEOUT = 15.0
NOT_LOADED_NOTICE = 'game_not_loading'


class LoadWatch:
    """Aviso de carga: al pulsar Intro sobre Continuar habilitado y confirmación del motor.

    Run 061f3ec8: la marca «Setting idler 'Load Save'» la escribe el motor ~3 s tras Intro,
    pero debug.log no se vuelca hasta que llegan más mensajes: el aviso salía 7-9 s tarde.
    Por eso se anuncia al pulsar Intro (solo con Continuar habilitado, el foco que el
    jugador oyó) y la marca solo lo confirma. Sin Intro reciente, la marca anuncia
    «Cargando partida» (carga desde Cargar).
    """
    def __init__(self) -> None:
        self.tail = b''
        self.enter: float | None = None
        self.warned = False

    def reset(self) -> None:
        self.tail = b''

    def key(self, event: dict[str, object], now: float, enabled: bool = True) -> str | None:
        snapshot = event.get('last_snapshot') or {}
        if (enabled and event.get('event') == 'key_input' and event.get('key') == 'enter'
                and event.get('phase') == 'down' and not event.get('repeat')
                and not any((event.get('modifiers') or {}).values())
                and isinstance(snapshot, dict) and snapshot.get('window') == 'main'
                and snapshot.get('focus') == 'continue'):
            self.enter = now
            self.warned = False
            return voice_text.t(CONTINUE_NOTICE)
        return None

    def expired(self, now: float) -> str | None:
        """Aviso, una sola vez, si tras el Intro anunciado no llega la marca de carga en LOAD_TIMEOUT."""
        if self.enter is None or self.warned or now - self.enter < LOAD_TIMEOUT:
            return None
        self.warned = True
        return voice_text.t(NOT_LOADED_NOTICE)

    def feed(self, chunk: bytes, now: float) -> tuple[str | None, bool]:
        """Devuelve (aviso pendiente, marca de carga confirmada tras un Intro anunciado)."""
        data = self.tail + chunk
        self.tail = data[-(len(LOAD_MARKER) - 1):]
        if LOAD_MARKER not in data:
            return None, False
        recent = self.enter is not None and now - self.enter <= ENTER_WINDOW
        warned, self.enter, self.warned = self.warned, None, False
        if recent and warned:
            return voice_text.t(LOADING_NOTICE), True     # se avisó de que no cargaba: la carga llegó tarde y se dice
        return (None, True) if recent else (voice_text.t(LOADING_NOTICE), False)


class CharacterProbeFeedback:
    """Avisos optativos, solo tras recibir la marca emitida por CK3 en AACD1."""
    def __init__(self, session: str, config: dict[str, object]) -> None:
        self.session = session
        self.enabled = config.get('enabled') is True
        self.marker = f'character-callback-probe-1:{session}'
        self.enabled = self.enabled and config.get('marker') == self.marker
        self.last_count: int | None = None
        self.overflow_reported = False

    def accept(self, record: dict[str, object], *, current_generation: int | None = None) -> str | None:
        context = record.get('context')
        if (not self.enabled or record.get('session') != self.session
                or record.get('target') != 'character_probe_key'
                or record.get('widget_name') != self.marker
                or not isinstance(context, dict) or context.get('window') != 'bookmarks'
                or context.get('bookmarks_active') is not True
                or context.get('tutorial_prompt') is not False):
            return None
        if current_generation is not None and context.get('generation') != current_generation:
            return None
        count = record.get('callback_count')
        if type(count) is not int or not 0 <= count <= 256:
            return None
        overflow = record.get('counter_overflow') is True
        if self.last_count is not None and (count < self.last_count or
                (count == self.last_count and (not overflow or self.overflow_reported))):
            return None
        first = self.last_count is None
        self.last_count = count
        if overflow:
            self.overflow_reported = True
            return 'Sonda Alt D: contador saturado; el recuento posterior no es válido.'
        prefix = f'Sonda de carga {self.session[:8]} recibida desde CK3. ' if first else ''
        suffix = ' Pulsa y suelta Alt D una vez; espera el anuncio.' if count == 0 else ''
        return f'{prefix}Contador de Alt D: {count}.{suffix}'


class DiagnosticDecoder:
    def __init__(self, session: str, targets: list[str]) -> None:
        self.session = session
        self.targets = frozenset(targets)
        self.pending = b''
        self.errors: list[str] = []
        self.latest: dict[str, GuiDiagnostic] = {}

    def reset(self) -> None:
        self.pending = b''
        self.latest.clear()
        self.errors.clear()

    def feed(self, chunk: bytes) -> list[dict[str, object]]:
        self.pending += chunk
        result: list[dict[str, object]] = []
        while True:
            start = self.pending.find(PREFIX)
            if start < 0:
                self.pending = self.pending[-len(PREFIX):]
                return result
            self.pending = self.pending[start:]
            end = self.pending.find(END, len(PREFIX))
            nested = self.pending.find(PREFIX, len(PREFIX))
            if nested >= 0 and (end < 0 or nested < end):
                self.errors.append('AACD1 incompleto; resincronización.')
                self.pending = self.pending[nested:]
                continue
            if end < 0:
                if len(self.pending) > MAX_MESSAGE:
                    self.errors.append('AACD1 excede el límite de tamaño.')
                    self.pending = self.pending[-len(PREFIX):]
                return result
            payload = self.pending[len(PREFIX):end]
            self.pending = self.pending[end+len(END):]
            try:
                item = self.parse(payload)
                if item is None:
                    continue
                previous = self.latest.get(item.target)
                if item == previous:
                    continue
                delta = item.callback_count - (previous.callback_count if previous else 0)
                if delta < 0:
                    raise ValueError('Contador AACD1 retrocedió dentro de la sesión.')
                self.latest[item.target] = item
                result.append(item.record(delta))
                if item.counter_overflow and (previous is None or not previous.counter_overflow):
                    self.errors.append(f'Contador saturado: {item.target}; recuento posterior incompleto.')
            except (ValueError, UnicodeDecodeError) as error:
                self.errors.append(str(error))

    def parse(self, payload: bytes) -> GuiDiagnostic | None:
        if len(payload) > MAX_MESSAGE:
            raise ValueError('AACD1 excede el límite de tamaño.')
        text = payload.decode('utf-8', errors='strict')
        sections: list[str] = []
        for marker in ('|AAC_NAME|', '|AAC_RAW|', '|AAC_SHORTCUT|', '|AAC_QUERY_CONTEXT|', '|AAC_CALLBACK|'):
            if text.count(marker) != 1:
                raise ValueError('Encuadre AACD1 inválido.')
            part, text = text.split(marker, 1)
            sections.append(part)
        header, name, raw, shortcut, query_context = sections
        fields = header.split('|')
        if len(fields) != 13:
            raise ValueError('Campos AACD1 inválidos.')
        session, target, counter, overflow, *context_fields = fields
        if session != self.session:
            return None
        if target not in self.targets:
            raise ValueError('Receptor AACD1 ajeno al manifiesto.')
        if not re.fullmatch('c{0,256}', counter) or overflow not in ('', '1'):
            raise ValueError('Contador AACD1 inválido.')
        if overflow and len(counter) != 256:
            raise ValueError('Saturación AACD1 incoherente.')
        context = parse_context(context_fields)
        sampled = parse_context(query_context.split(';')) if query_context else None
        callback = parse_context(text.split(';')) if text else None
        if bool(counter) != (callback is not None):
            raise ValueError('Callback AACD1 sin contexto o sin contador.')
        return GuiDiagnostic(session, target, len(counter), overflow == '1', context,
                             name, raw, shortcut, sampled, callback)

    def coverage(self) -> dict[str, object]:
        return {'event': 'gui_diagnostic_coverage', 'observed': sorted(self.latest),
                'not_observed': sorted(self.targets - self.latest.keys()),
                'note': 'Ausencia de observación no prueba ausencia del control ni de callbacks.'}
