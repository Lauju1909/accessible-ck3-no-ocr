"""Hojas de campaña: ficha AACF1 (F1), Mi señorío AACR1 (F2) y Pistas AACA1 (Tab).

Comparten formato: elemento enfocado y avisos de categoría o pestaña.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from collection_model import _clean_description
import voice_text

NOTICES = ('', 'open', 'category', 'tab', 'nohistory', 'dismiss', 'reset', 'readall', 'activate', 'native', 'newtip', 'newalert',
           'newdiplo', 'nativekey')
# Avisos de Campaña del panel de Pistas: no mueven el foco ni la pila de ventanas.
CAMPAIGN_NOTICES = ('newtip', 'newalert', 'newdiplo')
# 0.9.0: tras construir o poner en cola, el juego cambia de vista y la hoja salta de categoría 0,2–0,4 s después de
# confirmar; dicho con interrupción, el salto cortaba la confirmación. Un salto de la misma hoja dentro de este margen
# se dice detrás de ella.
CONFIRMATION_GRACE = 1.5


def follows_confirmation(previous: tuple[str, str, float] | None, item: 'CharacterSheetMessage', now: float) -> bool:
    """previous: (superficie, aviso, instante) del último mensaje de hoja aceptado."""
    return (previous is not None and item.notice == 'category' and previous[0] == item.surface
            and previous[1] == 'nativekey' and now - previous[2] < CONFIRMATION_GRACE)
KINDS = ('scalar', 'row', 'empty')
PERSON_CATEGORIES = ('persons', 'court', 'subjects', 'subordinates')
SECTIONS = ('AAC_CATEGORY', 'AAC_TAB', 'AAC_TEXT')
# Enlaces evaluados de cualquier tipo: se conserva la etiqueta y se retiran sus metadatos.
# Run d29b1d49: también hay enlaces sin argumentos (#TOOLTIP:DOMAIN_LIMIT_GRACE_PERIOD_SINGULAR_LIST).
LINK = re.compile(r'\x15(?:ONCLICK|TOOLTIP):[A-Z_]+(?:,[^\s\x15]*)?[ \t]+')


# Run 7ee7ae27: salud y diplomacia traen códigos de formato no catalogados
# (\x15Z, \x15I, \x15attacker_color, \x15zero_value, \x15indent_newline:6…).
# En la ficha se retira cualquier código de formato; el texto se conserva.
# 0.7.1 (run cc6994f8): «\x15V;L; 50%» (TITLE_VIEW_COUNTIES, $PERCENTAGE|0%VL$) encadena formatos y dejaba «L;» suelto,
# como en eventos en 0.6.23 (collection_model).
FORMAT = re.compile(r'\x15(?:(?:[A-Z];){2,}[ \t]?|(?!!)[A-Za-z_][A-Za-z0-9_]*(?::[0-9]+)?;?[ \t]?)')


# Run d3e9cc6f: los tooltips de rasgos, recursos y derechos usan iconos con variantes por fe y nivel. La tabla común
# más SHEET_ICONS de voice_text_<idioma>.py, en el idioma del juego (0.9.2).
SHEET_ICONS = voice_text.Localized('ICONS', 'SHEET_ICONS')
# Variantes de piedad y prestigio por fe y nivel: se dicen con el nombre del icono base.
ICON_PATTERNS = ((re.compile(r'piety_icon\w*'), 'piety_icon'), (re.compile(r'prestige_icon\w*'), 'prestige_icon'))
# Run dd93601f (0.3.6): la aptitud de un candidato trae parámetros («aptitude:4:inherit_color!»);
# sin ellos el \x16 quedaba suelto y la compañera rechazaba el mensaje (caracteres de control).
ICON = re.compile(r'[\x16@]([A-Za-z0-9_]+)(?::[A-Za-z0-9_:]*)?!')
# Run b08952f1 (resumen Alt+Z): iconos de nivel que preceden a su nombre
# («Desconocido», «Calidad decente»); se omiten sin registrarlos como desconocidos.
# La aptitud va seguida de su nombre («Buena»): su icono no se dice.
# Run de las 0.3.6 (15:00): la relación «Tu Médico personal» trae el icono del puesto.
# 0.7.9 (sesión 57eedcc7): los iconos de nivel de fama y devoción también preceden a su nombre; dichos como «Nivel de
# fama» daban «Progreso a: Nivel de fama. Distinguido» y «Tu nivel de fama es Nivel de fama. Ilustre (3)».
# 0.9.3 (sesión f8130438): los avisos de Tab abren con un icono que su texto ya dice («[médico] No tienes médico
# personal», «[condado] Eres el primero en la línea…»).
# 0.9.4 (sesión 649b589e): las categorías de bienes comerciales van seguidas de su nombre («[tejidos] Fabric»).
SILENT_ICONS = re.compile(r'(?:dynasty_prestige_icon|army_quality_icon|piety_level|prestige_level)_\d+\w*|aptitude'
                          r'|\w+_court_position_icon|court_physician_icon|hostage|child_icon|county_icon|cs_knight_icon'
                          r'|trade_category_\w+')
# Iconos sin significado conocido; se omiten (suelen acompañar a su etiqueta) y se registran.
unknown_icons: set[str] = set()


def icon_meaning(icon: str) -> str | None:
    if icon in SHEET_ICONS:
        return SHEET_ICONS[icon]
    return next((SHEET_ICONS[base] for pattern, base in ICON_PATTERNS if pattern.fullmatch(icon)), None)


# 0.6: la línea de cada batalla del tooltip de la puntuación bélica (BATTLE_RESULT_POSTFIX) trae bajas y soldados del
# atacante, un icono de guerra y los soldados y bajas del defensor, todo con iconos y sin etiquetas.
GAP = r'(?:\s|\x15!)*'
BATTLE = re.compile(r'(-?[0-9][0-9.,]*)' + GAP + r'[\x16@]soldier_icon!' + GAP + r'([0-9][0-9.,]*)' + GAP + r'[\x16@]war_icon!' + GAP +
                    r'([0-9][0-9.,]*)' + GAP + r'[\x16@]soldier_icon!' + GAP + r'(-?[0-9][0-9.,]*)')


def clean_sheet_text(value: str) -> str:
    value = BATTLE.sub(lambda match: voice_text.t('battle', *match.groups()), FORMAT.sub('', LINK.sub('', value)))
    icons: dict[str, str] = {}
    for icon in set(ICON.findall(value)):
        meaning = icon_meaning(icon)
        if meaning is None:
            if not SILENT_ICONS.fullmatch(icon):
                unknown_icons.add(icon)
        else:
            icons[icon] = meaning
    value = ICON.sub(lambda match: match.group(0) if match.group(1) in icons else ' ', value)
    # Run dd93601f: los salarios terminan en «icono!/mes» y se oía «0.16 Oro. /mes» (voice_text_<idioma>.RULES).
    return voice_text.rule('per_month').sub(voice_text.t('per_month'), _clean_description(value, {**SHEET_ICONS, **icons}))


# Decisión del jugador (docs/plan-pistas.md): los tooltips del panel dicen la tecla, no el clic
# (voice_text_<idioma>.RULES 'click' y 'secondary_click', 0.9.2).


DOUBLE_STOP = re.compile(r'(?<![.])[.][.](?![.])')
# 0.7.1 (run cc6994f8): la carta de una propuesta acabada en «!» seguida de «. Firmado» se oía «Lodbrok!. Firmado».
# 0.7.4: tampoco tras dos puntos («Modificadores afectados:», la etiqueta de la ficha de una peste).
MARK_STOP = re.compile(r'([!?:])[.](?![.])')


def tidy_stops(text: str) -> str:
    """Quita el punto que sobra tras otro punto, una exclamación, una interrogación o dos puntos."""
    return MARK_STOP.sub(r'\1', DOUBLE_STOP.sub('.', text))


# Un tooltip que acaba en salto seguido de «. Quedan 5 días» no deja «. .».
LINES = re.compile(r'[ \t]*(?:\r?\n[ \t]*)+(?:\.[ \t]*)?')


def keys_for_clicks(text: str) -> str:
    text = voice_text.rule('secondary_click').sub(voice_text.t('key_delete'), text)
    return voice_text.rule('click').sub(voice_text.t('key_enter'), text)


def capitalized(label: str) -> str:
    return label[:1].upper() + label[1:]


@dataclass(frozen=True)
class CharacterSheetMessage:
    session: str
    generation: int
    revision: int
    notice: str
    detail: bool
    category: str
    kind: str
    index: int
    count: int
    category_label: str
    tab_label: str
    text: str
    surface: str = 'character_sheet'

    @property
    def path(self) -> tuple[str, ...]:
        return ('campaign', self.surface)

    @property
    def identity(self) -> str:
        return f'{self.session}/{self.surface}/{self.generation}/{self.category}/{self.kind}/{self.index}'

    @property
    def speech(self) -> str:
        if self.surface == 'suggestions':
            return self.suggestion_speech
        if self.notice == 'nohistory':
            return voice_text.t('no_previous_sheet')
        # Motor de hojas 0.3.4: avisos comunes a cualquier hoja nueva.
        if self.notice == 'nativekey':
            # Tecla del juego que actuó en la ventana (decisión del jugador: se anuncia).
            return self.text.rstrip('.') + '.'
        if self.notice == 'native':
            return voice_text.t('native_sheet')
        if self.notice == 'activate':
            return voice_text.t('activated')
        if self.detail:
            if self.category in PERSON_CATEGORIES or self.category.startswith(('fam_', 'rel_')):
                # La relación detallada llega una por línea: «heredero jugable, hijo, Administrador, Caballero».
                # 0.3.5: sobre uno mismo la línea ya trae punto («Eres tú.») y se oía «Eres tú..».
                # 0.8.2: sin relación ni opinión (un muerto sin parentesco), el tooltip de un icono de estado llega con su
                # separador delante («. Miembro de tu dinastía»).
                return tidy_stops(', '.join(line.strip() for line in self.text.splitlines() if line.strip()).lstrip('. ').rstrip('.') + '.')
            # Run dd93601f: tooltips que acaban en punto seguidos de «. Efecto…» sonaban «señor..».
            return tidy_stops(self.text)
        parts: list[str] = []
        # Al abrir basta el nombre con la edad; «Ficha de personaje. Identidad» sobraba (run d3e9cc6f).
        if self.notice == 'tab' and self.tab_label:
            parts.append(voice_text.t('tab_named', capitalized(self.tab_label)))
        # Poca verbosidad: la categoría que se llama como su pestaña («Dominio») no se repite.
        # 0.4.3 (run fbd78cb3): la categoría que se llama como su primer elemento (el título de una
        # confirmación o del enfoque de educación) se oía dos veces: «Elegir enfoque de educación.
        # Elegir enfoque de educación».
        same = self.category_label.rstrip('.').casefold() == self.text.rstrip('.').casefold()
        if self.notice in ('category', 'tab') and self.category_label and not same and not (
                self.notice == 'tab' and self.category_label.casefold() == self.tab_label.casefold()):
            parts.append(capitalized(self.category_label))
        parts.append(self.text)
        if self.kind == 'row' and self.notice in ('open', 'category', 'tab'):
            parts.append(voice_text.t('n_of_m', self.index + 1, self.count))
        # Run fbd78cb3: una descripción del juego acabada en punto y seguida de otra («…guerras..
        # Gracias a tu educación…»).
        return tidy_stops('. '.join(part.rstrip('.') for part in parts if part) + '.')


    @property
    def suggestion_speech(self) -> str:
        if self.notice in CAMPAIGN_NOTICES:
            return self.text.rstrip('.') + '.'
        if self.notice == 'readall':
            return voice_text.t('all_read')
        if self.notice == 'native':
            # Run 2b0c6604: el Intro siguiente lo recibía esa ventana mientras se oía el panel.
            return voice_text.t('native_panel')
        if self.notice == 'activate':
            # Intro ejecuta la acción nativa; la ventana que abre puede no ser accesible aún.
            return voice_text.t('activated')
        if self.detail:
            return keys_for_clicks(self.text)
        parts = {'open': [self.category_label], 'category': [self.category_label],
                 'dismiss': [voice_text.t('dismissed')], 'reset': [voice_text.t('reset_done')]}.get(self.notice, [])
        # Run 143a6d8b: una etiqueta que acaba en punto más «. Nueva» sonaba «de 11.. Nueva».
        # 0.7.10: una oferta diplomática trae líneas («Título», «Remitente: …»): se leen como frases.
        parts.append(tidy_stops(LINES.sub('. ', self.text.strip())))
        return '. '.join(part.rstrip('.') for part in parts if part) + '.'


def parse_sheet(payload: bytes, session: str, categories: dict[str, str], surface: str = 'character_sheet',
                protocol: str = 'AACF1', notices: tuple[str, ...] | None = None) -> CharacterSheetMessage | None:
    text = payload.decode('utf-8', errors='strict')
    pattern = r'\|'.join(['(.*?)'] + [f'{s}\\|(.*?)' for s in SECTIONS])
    match = re.fullmatch(pattern, text, re.DOTALL)
    if match is None:
        raise ValueError(f'Encuadre {protocol} inválido.')
    header, category_label, tab_label, body = match.groups()
    values = header.split('|')
    if len(values) != 9:
        raise ValueError(f'Campos {protocol} inválidos.')
    sid, gen, rev, notice, detail, category, kind, index, count = values
    if sid != session:
        return None
    if not re.fullmatch('g{1,4096}', gen) or not re.fullmatch('r{1,4096}', rev):
        raise ValueError(f'Secuencia {protocol} inválida.')
    # Con el manifiesto de 0.3.4 cada hoja declara sus avisos; sin él, la lista común.
    if notice not in (NOTICES if notices is None else notices) or detail not in ('0', '1') or kind not in KINDS:
        raise ValueError(f'Aviso, detalle o tipo {protocol} inválido.')
    if category not in categories:
        raise ValueError(f'Categoría {protocol} ajena al contrato.')
    if not re.fullmatch(r'-1|0|[1-9][0-9]{0,4}', index) or not re.fullmatch(r'0|[1-9][0-9]{0,4}', count):
        raise ValueError(f'Ordinal o tamaño {protocol} inválido.')
    ordinal, size = int(index), int(count)
    if kind == 'row' and not 0 <= ordinal < size:
        raise ValueError(f'Fila {protocol} fuera del modelo.')
    if kind != 'row' and (ordinal, size) != (-1, 0):
        raise ValueError(f'Dato {protocol} con ordinal de fila.')
    category_label, tab_label, body = (clean_sheet_text(v) for v in (category_label, tab_label, body))
    if not body.strip():
        body = voice_text.t('no_text')
    if any('|' in v for v in (category_label, tab_label)) or len(body) > 65536:
        raise ValueError(f'Texto {protocol} inválido.')
    return CharacterSheetMessage(sid, len(gen), len(rev), notice, detail == '1', category, kind, ordinal, size,
                                 category_label, tab_label, body, surface)


class SheetOpenWatch:
    """Avisa si el motor abre la ficha (debug.log) y no llega ningún AACF1.

    Run 0e2b8be8: F1 abrió la ficha dos veces sin foco ni mensajes y el jugador
    no oyó nada. La marca nativa es solo diagnóstico; nunca abre ni lee la ficha.
    """
    MARKER = b"character_window.cpp:1040]: Open character"

    def __init__(self, timeout: float = 3.0) -> None:
        self.timeout = timeout
        self.started: float | None = None
        self.tail = b''

    def feed(self, chunk: bytes, now: float) -> bool:
        data = self.tail + chunk
        self.tail = data[-(len(self.MARKER) - 1):]
        if self.MARKER in data:
            self.started = now
            return True
        return False

    def confirm(self) -> None:
        self.started = None

    def expire(self, now: float) -> bool:
        if self.started is None or now - self.started < self.timeout:
            return False
        self.started = None
        return True
