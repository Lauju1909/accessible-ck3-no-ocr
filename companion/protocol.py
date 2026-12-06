"""Protocolo de instantáneas propias. No infiere datos de logs ordinarios."""
from __future__ import annotations
from dataclasses import dataclass
from collections import deque
import re
from collection_model import CollectionMessage, parse_collection
from control_model import ControlSnapshot, parse_control, parse_rule_control
from window_state import WindowTransition, parse_transition
from identity_model import IdentityObservation, parse_identity
from event_model import EventMessage, parse_event
from province_model import ProvinceMessage, parse_province
from character_sheet_model import CharacterSheetMessage, clean_sheet_text, parse_sheet
from voice_text import t

PREFIX = b'Running console command: help help AAC1|'
PREFIX2 = b'Running console command: help help AAC2|'
PREFIX3 = b'Running console command: help help AAC3|'
PREFIX4 = b'Running console command: help help AAC4|'
PREFIX5 = b'Running console command: help help AAC5|'
PREFIX6 = b'Running console command: help help AAC6|'
PREFIX_WINDOW = b'Running console command: help help AACW1|'
PREFIX_IDENTITY = b'Running console command: help help AACI1|'
PREFIX_CLOCK = b'Running console command: help help AACT1|'
PREFIX_EVENT = b'Running console command: help help AACE1|'
PREFIX_PROVINCE = b'Running console command: help help AACP1|'
PREFIX_SHEET = b'Running console command: help help AACF1|'
PREFIX_SUMMARY = b'Running console command: help help AACS1|'
PREFIX_REALM = b'Running console command: help help AACR1|'
PREFIX_SUGGESTIONS = b'Running console command: help help AACA1|'
PREFIX_NOTIFICATION = b'Running console command: help help AACNT1|'
PREFIXES = (PREFIX_EVENT, PREFIX_CLOCK, PREFIX_PROVINCE, PREFIX_SHEET, PREFIX_REALM, PREFIX_SUGGESTIONS, PREFIX_SUMMARY,
            PREFIX_NOTIFICATION, PREFIX, PREFIX2, PREFIX3, PREFIX4, PREFIX5, PREFIX6, PREFIX_WINDOW, PREFIX_IDENTITY)
END = b'|AAC_END|'
MAX_MESSAGE = 16384
SHEET_LIMIT = 131072
# Hojas de campaña conocidas antes del registro (campaign_sheets); las nuevas llegan por el manifiesto.
SHEET_PROTOCOLS = {'AACF1': 'character_sheet', 'AACR1': 'realm_sheet', 'AACA1': 'suggestions'}


def sheet_prefix(protocol: str) -> bytes:
    # 0.3.8: con la barra lateral se acabaron las letras libres; se admiten dos (AACBL1).
    if not re.fullmatch('AAC[A-Z]{1,2}1', protocol):
        raise ValueError(f'Protocolo de hoja inválido: {protocol}')
    return f'Running console command: help help {protocol}|'.encode()

@dataclass(frozen=True)
class Item:
    session: str
    window: str
    generation: int
    revision: int
    logical_id: str
    identity: str
    section: str
    enabled: bool
    name: str
    description: str
    role: str = 'button'
    value: str = ''
    checked: bool | None = None
    selected: bool | None = None
    busy: bool = False
    actions: tuple[str, ...] = ()
    source: str = ''
    speech_override: str = ''
    tooltip: bool = False  # Mayús+V en el menú principal: el mensaje lleva el texto del tooltip

    @property
    def speech(self) -> str:
        if self.speech_override:
            return self.speech_override
        if self.role in ('checkbox', 'adjustable', 'choice', 'edit') or self.value:
            details = [self.name]
            if self.checked is not None:
                details.append(t('checked') if self.checked else t('unchecked'))
            if self.value:
                details.append(self.value)
            if self.selected is not None:
                details.append(t('selected') if self.selected else t('not_selected'))
            if not self.enabled:
                details.append(t('unavailable'))
            if self.busy:
                details.append(t('loading'))
            if self.description:
                details.append(self.description)
            return '. '.join(details)
        if self.enabled:
            return f'{self.name}. {self.description}'.strip() if self.window != 'main' and self.description else self.name
        return f"{self.name}. {t('unavailable')}. {self.description}".strip()

# Menú principal (0.6.22): lo que se dice al entrar en una sección distinta (tools/main_menu.HEADINGS); clave del
# catálogo de voz (0.9.2).
HEADINGS = {'single': 'section_single', 'multi': 'section_multi', 'week': 'section_week',
            'socials': 'section_socials', 'dlc': 'section_dlc'}


# Estilos encadenados («#high;bold»): la limpieza de las hojas solo retira el primero y dejaría «bold» en la voz.
STYLES = re.compile(r'(?:#|\x15)(?:high|medium|low|bold|italic|weak)(?:;(?:high|medium|low|bold|italic|weak))*[ \t]?')


def clean_menu_text(text: str) -> str:
    return flatten(clean_sheet_text(STYLES.sub('', text)))


def flatten(text: str) -> str:
    """Una línea por párrafo del juego: el menú lee los textos de varias líneas sin saltos."""
    result = ''
    for line in (line.strip() for line in re.split(r'\n+', text)):
        if line:
            result = line if not result else result + (' ' if result[-1] in '.!?:;,…' else '. ') + line
    return result


def announcement(item: 'Item', previous_section: str | None) -> str:
    """Lo que se dice de un elemento del menú: con su sección delante si cambia respecto a lo último dicho."""
    heading = HEADINGS.get(item.section)
    if item.window != 'main' or item.tooltip or previous_section is None or item.section == previous_section or not heading:
        return item.speech
    return f'{t(heading)}. {item.speech}'


@dataclass(frozen=True)
class ClockState:
    session: str
    generation: int
    revision: int
    kind: str
    date: str
    speed: int
    manual: bool
    event: bool
    succession: bool
    reason: str

    @property
    def paused(self) -> bool:
        return self.manual or self.event or self.succession

    @property
    def speech(self) -> str:
        if self.kind in ('speed_down', 'speed_up'):
            return t('speed', speed=self.speed)
        state = t('paused') if self.paused else t('running')
        if self.succession:
            state += t('by_succession')
        elif self.event:
            state += t('by_event')
        if self.paused and self.reason:
            state += '. ' + self.reason
        separator = ' ' if self.date.endswith(('.', '!', '?')) else '. '
        return f"{self.date}{separator}{t('speed', speed=self.speed)} {state}." if self.kind == 'query' else state + '.'


def parse_clock(payload: bytes, session: str) -> ClockState | None:
    from collection_model import _clean_description
    fields = payload.decode('utf-8', errors='strict').split('|AAC_REASON|')
    if len(fields) != 2:
        raise ValueError('Encuadre AACT1 invalido.')
    values = fields[0].split('|')
    if len(values) != 9:
        raise ValueError('Campos AACT1 invalidos.')
    sid, gen, rev, kind, date, speed, manual, event, succession = values
    if sid != session:
        return None
    if not re.fullmatch('g{1,256}', gen) or not re.fullmatch('r{1,1024}', rev):
        raise ValueError('Secuencia AACT1 invalida.')
    if kind not in ('query', 'pause', 'speed_down', 'speed_up') or speed not in ('1', '2', '3', '4', '5'):
        raise ValueError('Consulta o velocidad AACT1 invalida.')
    if any(value not in ('0', '1') for value in (manual, event, succession)):
        raise ValueError('Estado de pausa AACT1 invalido.')
    date = _clean_description(date)
    reason = _clean_description(fields[1])
    if not date.strip() or len(date) > 256 or len(reason) > 4096 or '|' in reason:
        raise ValueError('Texto AACT1 invalido.')
    return ClockState(sid, len(gen), len(rev), kind, date, int(speed),
                      manual == '1', event == '1', succession == '1', reason)


SUMMARY_KINDS = ('open', 'move', 'detail', 'close')


@dataclass(frozen=True)
class SummaryState:
    """Resumen de campaña (Alt+Z): un valor de la barra superior o del reloj."""
    session: str
    generation: int
    revision: int
    kind: str
    entry: str
    text: str

    @property
    def speech(self) -> str:
        if self.kind == 'close':
            return t('summary_closed')
        if self.kind == 'detail':
            return self.text
        return self.text.rstrip('.') + '.'


def parse_summary(payload: bytes, session: str, entries: list[str]) -> SummaryState | None:
    from character_sheet_model import clean_sheet_text
    fields = payload.decode('utf-8', errors='strict').split('|AAC_TEXT|')
    if len(fields) != 2:
        raise ValueError('Encuadre AACS1 invalido.')
    values = fields[0].split('|')
    if len(values) != 5:
        raise ValueError('Campos AACS1 invalidos.')
    sid, gen, rev, kind, entry = values
    if sid != session:
        return None
    if not re.fullmatch('g{1,256}', gen) or not re.fullmatch('r{1,1024}', rev):
        raise ValueError('Secuencia AACS1 invalida.')
    if kind not in SUMMARY_KINDS or entry not in entries:
        raise ValueError('Solicitud o valor AACS1 ajeno al contrato.')
    # Los nombres de nivel y de calidad pueden traer formato o iconos nativos.
    # 0.9.2 (sesión 4f86e4ee): el nivel del renombre trae el icono del renombre delante de su nombre y se oía
    # «Nivel de esplendor: Renombre. Insignificante»; se omite, como los iconos numerados de nivel.
    body = re.sub(r'[\x16@]dynasty_prestige_icon!', '', fields[1]) if entry == 'renown' else fields[1]
    text = clean_sheet_text(body).strip()
    # Mayús+V trae tooltips nativos con desgloses largos.
    if (kind != 'close' and not text) or len(text) > 65536 or '|' in text:
        raise ValueError('Texto AACS1 invalido.')
    return SummaryState(sid, len(gen), len(rev), kind, entry, text)


NOTIFICATION_KINDS = ('toast', 'feed')


@dataclass(frozen=True)
class NotificationMessage:
    """Aviso del juego (0.3.10): un toast o una entrada nueva del feed de mensajes.

    No es una ventana: no cambia la pila ni el foco. Se lee título y descripción, sin
    interrumpir lo que se está diciendo (decisión del jugador del 12 de octubre de 2026).
    """
    session: str
    kind: str
    sequence: int
    title: str
    text: str

    @property
    def speech(self) -> str:
        return '. '.join(part.rstrip('.') for part in (self.title, self.text) if part) + '.'


def parse_notification(payload: bytes, session: str) -> NotificationMessage | None:
    from character_sheet_model import clean_sheet_text
    match = re.fullmatch(r'(.*?)\|AAC_TITLE\|(.*?)\|AAC_TEXT\|(.*)', payload.decode('utf-8', errors='strict'), re.DOTALL)
    if match is None:
        raise ValueError('Encuadre AACNT1 inválido.')
    values = match.group(1).split('|')
    if len(values) != 3:
        raise ValueError('Campos AACNT1 inválidos.')
    sid, kind, sequence = values
    if sid != session:
        return None
    if kind not in NOTIFICATION_KINDS or not re.fullmatch('n{1,64}', sequence):
        raise ValueError('Tipo o secuencia AACNT1 inválidos.')
    # Los avisos traen enlaces evaluados, formato e iconos («Los Orden del Temple», «Papa Alexander II»).
    title, text = (' '.join(clean_sheet_text(value).split()) for value in match.group(2, 3))
    if not (title or text) or len(title) + len(text) > 65536:
        raise ValueError('Texto AACNT1 inválido.')
    return NotificationMessage(sid, kind, len(sequence), title, text)


class Decoder:
    def __init__(self, session: str, identities: dict[str, tuple[str, str]],
                 readings: dict[str, tuple[str, str, str, str]] | None = None, *,
                 controls: dict[str, dict] | None = None,
                 windows: dict[str, list[str]] | None = None,
                 collections: dict[str, dict] | None = None,
                 identity_families: dict[str, dict] | None = None,
                 campaign_clock: bool = False,
                 event_surfaces: list[str] | None = None,
                 province: bool = False,
                 character_sheet: dict[str, str] | None = None,
                 campaign_summary: list[str] | None = None,
                 realm_sheet: dict[str, str] | None = None,
                 suggestions: dict[str, str] | None = None,
                 sheets: dict[str, dict] | None = None,
                 notifications: bool = False) -> None:
        self.session = session
        self.identities = identities
        self.readings = readings or {}
        self.controls = controls or {}
        self.windows = windows or {}
        self.collections = collections or {}
        self.identity_families = identity_families or {}
        self.clock_enabled = campaign_clock
        self.event_surfaces = event_surfaces or []
        self.province_enabled = province
        self.summary_entries = campaign_summary or []
        self.notifications_enabled = notifications
        # Hojas de campaña: prefijo → (protocolo, superficie, categorías, avisos). Las tres
        # primeras se conservan como parámetros; el manifiesto «sheets» las amplía.
        self.sheets: dict[bytes, tuple[str, str, dict[str, str], tuple[str, ...] | None]] = {}
        for protocol, categories in (('AACF1', character_sheet), ('AACR1', realm_sheet), ('AACA1', suggestions)):
            self.sheets[sheet_prefix(protocol)] = (protocol, SHEET_PROTOCOLS[protocol], categories or {}, None)
        for surface, entry in (sheets or {}).items():
            notices = tuple(entry.get('notices') or ()) or None
            self.sheets[sheet_prefix(entry['protocol'])] = (entry['protocol'], surface, entry.get('categories') or {}, notices)
        self.prefixes = PREFIXES + tuple(p for p in self.sheets if p not in PREFIXES)
        self.pending = b''
        self.errors: list[str] = []

    def label(self, prefix: bytes) -> str:
        if prefix in self.sheets:
            return self.sheets[prefix][0] + ': '
        return {PREFIX_EVENT: 'AACE1: ', PREFIX_CLOCK: 'AACT1: ', PREFIX_PROVINCE: 'AACP1: ',
                PREFIX_SUMMARY: 'AACS1: ', PREFIX_NOTIFICATION: 'AACNT1: '}.get(prefix, '')

    def feed(self, chunk: bytes) -> list[Item | CollectionMessage | ControlSnapshot | WindowTransition | IdentityObservation | ClockState | SummaryState | EventMessage | ProvinceMessage | CharacterSheetMessage]:
        self.pending += chunk
        result: list[Item | CollectionMessage | ControlSnapshot | WindowTransition | IdentityObservation | ClockState | SummaryState | EventMessage | ProvinceMessage | CharacterSheetMessage] = []
        while True:
            candidates = [(self.pending.find(p), p) for p in self.prefixes if p in self.pending]
            if not candidates:
                self.pending = self.pending[-max(map(len, self.prefixes)):]
                return result
            start, prefix = min(candidates)
            self.pending = self.pending[start:]
            limit = SHEET_LIMIT if prefix in (PREFIX_EVENT, PREFIX_SUMMARY, PREFIX_NOTIFICATION, *self.sheets) else MAX_MESSAGE
            end = self.pending.find(END, len(prefix))
            nested_positions = [self.pending.find(p, len(prefix)) for p in self.prefixes]
            nested = min((n for n in nested_positions if n >= 0), default=-1)
            if nested >= 0 and (end < 0 or nested < end):
                self.errors.append('Mensaje anterior incompleto; se descarta.')
                self.pending = self.pending[nested:]
                continue
            if end < 0:
                if len(self.pending) > limit:
                    label = self.label(prefix) if prefix in (PREFIX_EVENT, PREFIX_NOTIFICATION, *self.sheets) else ''
                    self.errors.append(label + 'Mensaje demasiado largo.')
                    self.pending = self.pending[-max(map(len, self.prefixes)):]
                return result
            payload = self.pending[len(prefix):end]
            self.pending = self.pending[end+len(END):]
            try:
                if len(payload) > limit:
                    raise ValueError('Mensaje demasiado largo.')
                if prefix == PREFIX_EVENT:
                    if not self.event_surfaces:
                        raise ValueError('Eventos fuera del contrato instalado.')
                    item = parse_event(payload, self.session, self.event_surfaces)
                elif prefix == PREFIX_CLOCK:
                    if not self.clock_enabled:
                        raise ValueError('AACT1 fuera del contrato instalado.')
                    item = parse_clock(payload, self.session)
                elif prefix == PREFIX_PROVINCE:
                    if not self.province_enabled:
                        raise ValueError('AACP1 fuera del contrato instalado.')
                    item = parse_province(payload, self.session)
                elif prefix in self.sheets:
                    protocol, surface, categories, notices = self.sheets[prefix]
                    if not categories:
                        raise ValueError(f'{protocol} fuera del contrato instalado.')
                    item = parse_sheet(payload, self.session, categories, surface, protocol, notices)
                elif prefix == PREFIX_NOTIFICATION:
                    if not self.notifications_enabled:
                        raise ValueError('AACNT1 fuera del contrato instalado.')
                    item = parse_notification(payload, self.session)
                elif prefix == PREFIX_SUMMARY:
                    if not self.summary_entries:
                        raise ValueError('AACS1 fuera del contrato instalado.')
                    item = parse_summary(payload, self.session, self.summary_entries)
                elif prefix == PREFIX_IDENTITY:
                    item = parse_identity(payload, self.session, self.identity_families)
                elif prefix == PREFIX_WINDOW:
                    item = parse_transition(payload, self.session, self.windows)
                elif prefix == PREFIX6:
                    item = parse_rule_control(payload, self.session, self.controls)
                elif prefix == PREFIX5:
                    item = parse_control(payload, self.session, self.controls)
                elif prefix in (PREFIX3, PREFIX4):
                    item = parse_collection(payload, self.session, version=4 if prefix == PREFIX4 else 3,
                                            contracts=self.collections)
                else:
                    item = self.parse(payload, version=2 if prefix == PREFIX2 else 1)
                if item is not None:
                    result.append(item)
            except (ValueError, UnicodeDecodeError) as error:
                self.errors.append(f'{self.label(prefix)}{error}')

    def parse(self, payload: bytes, version: int = 1) -> Item | None:
        if len(payload) > MAX_MESSAGE:
            raise ValueError('Mensaje demasiado largo.')
        if version == 2:
            return self.parse_reading(payload)
        # La descripción es el último campo: un «|» en un tooltip del juego no rompe el mensaje (en el nombre, sí).
        fields = payload.decode('utf-8', errors='strict').split('|', 9)
        if len(fields) != 10:
            raise ValueError('Campos de protocolo inválidos.')
        session, window, generation, revision, logical, identity, section, state, name, description = fields
        if session != self.session:
            return None
        if window != 'main' or not re.fullmatch('g{1,4096}', generation) or not re.fullmatch('r{1,4096}', revision):
            raise ValueError('Ventana, generación o revisión inválida.')
        if self.identities.get(identity) != (logical, section):
            raise ValueError('Identidad ajena al contrato verificado.')
        if state not in ('enabled', 'disabled', 'tooltip', 'tooltip_disabled') or not name.strip():
            raise ValueError('Estado o etiqueta inválida.')
        # Los textos del juego traen marcas tipográficas, iconos y saltos de línea: se limpian como en las hojas.
        name, description = clean_menu_text(name), clean_menu_text(description)
        if not name or any(ord(c) < 32 for c in name):
            raise ValueError('Etiqueta sin resolver o con caracteres de control.')
        if state.startswith('tooltip'):
            return Item(session, window, len(generation), len(revision), logical, identity, section,
                        state == 'tooltip', name, description, tooltip=True,
                        speech_override=description or t('no_tooltip'))
        return Item(session, window, len(generation), len(revision), logical, identity, section,
                    state == 'enabled', name, description)


    def parse_reading(self, payload: bytes) -> Item | None:
        fields = payload.decode('utf-8', errors='strict').split('|', 9)
        if len(fields) != 10:
            raise ValueError('Campos AAC2 inválidos.')
        session, window, generation, revision, logical, identity, section, role, state, text = fields
        if session != self.session:
            return None
        if self.readings.get(identity) != (window, logical, section, role):
            raise ValueError('Identidad, ventana o rol AAC2 ajenos al contrato.')
        if not re.fullmatch('g{1,4096}', generation) or not re.fullmatch('r{1,4096}', revision):
            raise ValueError('Generación o revisión AAC2 inválida.')
        if role not in ('text', 'button') or state not in ('enabled', 'disabled'):
            raise ValueError('Rol o estado AAC2 inválido.')
        if text.count('|AAC_DESCRIPTION|') != 1:
            raise ValueError('Encuadre de texto AAC2 inválido.')
        name, description = text.split('|AAC_DESCRIPTION|')
        for value in (name, description):
            if any(c in value for c in '[]$'):
                raise ValueError('Texto AAC2 sin resolver.')
            if any(ord(c) < 32 and c not in '\r\n\t' for c in value):
                raise ValueError('Texto AAC2 con caracteres de control.')
        if not name.strip():
            raise ValueError('Texto AAC2 vacío.')
        return Item(session, window, len(generation), len(revision), logical, identity, section,
                    state == 'enabled', name, description, role)

class Focus:
    def __init__(self) -> None:
        self.latest: Item | None = None
        self.history: deque[Item] = deque(maxlen=128)

    def accept(self, item: Item) -> bool:
        previous = self.latest
        if previous is not None:
            if item.session != previous.session:
                return False
            if (item.generation, item.revision) < (previous.generation, previous.revision):
                return False
            if item.window != previous.window and item.generation <= previous.generation:
                return False
            if item == previous:
                return False
        self.latest = item
        self.history.append(item)
        return True
