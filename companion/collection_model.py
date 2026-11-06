"""Colecciones vivas transaccionales con foco separado de la selección del juego."""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Mapping
import re
import time


LABELS = {'groups': 'Grupos de fechas', 'scenarios': 'Escenarios', 'characters': 'Personajes destacados'}

# Iconos presentes directa o indirectamente en las descripciones de 867/1066/1178.
DESCRIPTION_ICONS = {
    # game_concept_*_i, localización original de habilidades.
    'skill_diplomacy_icon': 'Diplomacia',
    'skill_martial_icon': 'Marcial',
    'skill_stewardship_icon': 'Administración',
    'skill_intrigue_icon': 'Intriga',
    'skill_learning_icon': 'Aprendizaje',
    'skill_prowess_icon': 'Destreza',
    # Efectos y posturas presentes en GetFullDescription de rasgos.
    'stress_gain_icon': 'Ganancia de estrés',
    'stress_loss_icon': 'Pérdida de estrés',
    # «Malos augurios de Oriel» (0.7.6.1, sesión af1283c7): «Ganas 20 [stress_critical_icon] de Estrés (crítico)».
    'stress_critical_icon': 'Estrés crítico',
    'dread_icon': 'Temor',
    'command_modifier_icon': 'Modificador de mando',
    'advantage_icon': 'Ventaja',
    'sin_icon': 'Pecaminoso',
    'virtue_icon': 'Virtuoso',
    'gold_icon': 'Oro',
    'spiritual_fulfillment_icon': 'Realización espiritual',
    # 0.6.23 (duelo, sesión 2fc5d921): tras «Pierdes 12 de realización espiritual» se rechazaba la opción entera.
    'spiritual_fulfillment_gain_icon': 'Ganancia de realización espiritual',
    'spiritual_fulfillment_loss_icon': 'Pérdida de realización espiritual',
    # «Celebrar corte: Conclusión» (0.6.23, sesión 192156a9); game_concept_legitimacy.
    'legitimacy_icon': 'Legitimidad',
    'influence_icon': 'Influencia',
    'time_icon': 'Tiempo',
    'piety_icon': 'Piedad',
    # Carta de un dogma adoptado (0.7.8.1, sesión bf8e3ebc): «el fervor [fervor_i] anual»; game_concept_fervor_i.
    'fervor_icon': 'Fervor',
    'prestige_icon': 'Prestigio',
    'scheme_success_icon': 'Probabilidad de éxito',
    'scheme_secrecy_icon': 'Secretismo',
    'scheme_phase_duration_icon': 'Duración de la fase de la conjura',
    'travel_speed_icon': 'Velocidad de viaje',
    'travel_safety_icon': 'Seguridad de viaje',
    'epidemic_icon': 'Resistencia a la peste',
    'parochial_icon': 'Provinciano',
    'glory_hound_icon': 'Cazador de gloria',
    'courtly_icon': 'Refinado',
    'zealot_icon': 'Fervoroso',
    'minority_icon': 'Minoritario',
    'belligerent_icon': 'Beligerante',
    'barons_and_minor_landholders_icon': 'Terrateniente menor',
    'story_content_icon': 'Contenido especial de historia',
    'legends_of_ck_icon': 'Leyendas de Crusader Kings III',
    'diplomacy_lifestyle_icon': 'Estilo de vida: diplomacia',
    'learning_lifestyle_icon': 'Estilo de vida: aprendizaje',
    'intrigue_lifestyle_icon': 'Estilo de vida: intriga',
    'stewardship_lifestyle_icon': 'Estilo de vida: administración',
    'martial_lifestyle_icon': 'Estilo de vida: marcial',
    'warning_icon': 'Advertencia',
    # 0.7.8.1 (sesión bf8e3ebc, carta de un dogma adoptado): el resto de iconos de los conceptos game_concept_*_i de CK3 1.20,
    # con el nombre de su concepto (a mano los que solo tienen icono); un icono desconocido rechaza la fila entera.
    'activity_coronation': 'Coronación',
    'activity_hike': 'Caminata',
    'activity_inspection': 'Inspección',
    'activity_monument_expedition': 'Expedición monumental',
    'alert_icon': 'Alerta',
    'alliance_icon': 'Aliado',
    'artifact_icon': 'Artefacto',
    'attrition_icon': 'Desgaste',
    'barter_goods_icon': 'Bienes de trueque',
    'barter_icon': 'Trueque',
    'builder_icon': 'Constructor',
    'cautious_icon': 'Cauteloso',
    'celestial_military_administration': 'Carrera profesional militar',
    'celestial_standard_administration': 'Carrera profesional civil',
    'conqueror_icon': 'Conquistador',
    'control_icon': 'Control',
    'council_icon': 'Consejo',
    'county_fertility_icon': 'Fertilidad de condado',
    'court_position_icon': 'Puesto en la corte',
    'crime_icon': 'Delito',
    'cs_weak_hook_icon': 'Anzuelo',
    'cultural_acceptance_icon': 'Aceptación cultural',
    'culture_icon': 'Cultura',
    'development_icon': 'Desarrollo',
    'disobedience_icon': 'Desobediencia',
    'divergence_icon': 'Divergencia',
    'domain_icon': 'Dominio',
    'dynasty_house_unity': 'Unidad de la casa',
    'dynasty_prestige_icon': 'Renombre',
    'election_icon': 'Elector',
    'embarked_icon': 'Embarcado',
    'fort_icon': 'Nivel de fortaleza',
    'governor_efficiency': 'Eficiencia de gobernador',
    'great_project_icon': 'Gran proyecto',
    'harrying_widget': 'Tormento del Norte',
    'herd_icon': 'Rebaño',
    'implicit_claim': 'Derecho implícito',
    'intimidated_icon': 'Intimidado',
    'knight_icon': 'Caballero',
    'law_icon': 'Ley',
    'legend_icon': 'Leyenda',
    'loot_icon': 'Botín',
    'merit_icon': 'Mérito',
    'movement_power_icon': 'Poder del movimiento',
    'obedience_icon': 'Obediencia',
    'opinion_icon': 'Opinión',
    'personality_icon': 'Personalidad',
    'pious_builder_icon': 'Constructor piadoso',
    'pressed_claim': 'Derecho',
    'provisions_icon': 'Provisiones',
    'raid_icon': 'Asalto',
    'scheme_agent_icon': 'Agente',
    'scheme_opportunity_icon': 'Ventaja de la conjura',
    'scheme_success_growth_icon': 'Crecimiento de la probabilidad de éxito',
    'scheme_success_max_icon': 'Probabilidad de éxito máxima',
    'silk_road_icon': 'Ruta de la Seda',
    'soldier_icon': 'Soldado',
    'stress_icon': 'Estrés',
    'task_contract_icon': 'Contratos',
    'task_contract_tier_icon': 'Nivel de contrato',
    'tax_collector_icon': 'Contribuyente',
    'terrified_icon': 'Aterrorizado',
    'titles_icon': 'Título',
    'travel_danger_icon': 'Peligro',
    'treasury_icon': 'Tesoro',
    'tutorial_education_trait_icon': 'Rasgo de educación',
    'unpredictable_icon': 'Impredecible',
    'unpressed_claim': 'Derecho no reivindicado',
    'unspent_strong_hook_icon': 'Anzuelo fuerte',
    'warlike_icon': 'Belicoso',
    # Iconos de *_government_with_icon en la localización de CK3 1.20.0.3.
    'government_type_feudal': 'Gobierno feudal',
    'government_type_clan': 'Gobierno de clan',
    'government_type_republic': 'Gobierno republicano',
    'government_type_tribal': 'Gobierno tribal',
    'government_type_theocracy': 'Gobierno teocrático',
    'government_type_holy_order': 'Orden militar',
    'government_type_monastic_holy_order': 'Orden militar monástica',
    'government_type_ecclesiastical': 'Gobierno eclesiástico',
    'government_type_mercenary': 'Gobierno mercenario',
    'government_type_administrative': 'Gobierno administrativo',
    'government_type_adventurer': 'Aventurero sin tierras',
    'government_type_nomad': 'Gobierno nómada',
    'government_type_herder': 'Gobierno de pastores',
    'government_type_mandala': 'Gobierno mandala',
    'government_type_wanua': 'Gobierno wanua',
    'government_type_meritocratic': 'Gobierno meritocrático',
    'government_type_steppe_admin': 'Gobierno administrativo de la estepa',
    'government_type_ritsuryo': 'Gobierno ritsuryō',
    'government_type_soryo': 'Gobierno sōryō',
    'government_type_celestial': 'Gobierno celestial',
}


def _describe_icon(match: re.Match[str], icons: Mapping[str, str] | None = None) -> str:
    meanings = DESCRIPTION_ICONS if icons is None else icons
    icon = match.group(1)
    if icon not in meanings:
        raise ValueError(f'Icono de descripción no reconocido: {icon}.')
    meaning = meanings[icon]
    label = re.escape(meaning)
    before, after = match.string[:match.start()], match.string[match.end():]
    # Los efectos de estrés de los eventos escriben el concepto tras el icono («Ganas 20 [icono] de Estrés (crítico)»);
    # leer el icono daba «Pierdes 8 Ganancia de estrés. de estrés» (0.7.6.1, sesión af1283c7).
    if icon.startswith('stress_') and re.match(r'[ \t\xa0]*(?:\x15![ \t\xa0]*)*de[ \t\xa0]+estr[eé]s(?!\w)', after, re.IGNORECASE):
        return ' '
    # El efecto nativo inserta el terreno entre «Ventaja» y su valor.
    if icon == 'advantage_icon' and re.search(
            r'(?<!\w)' + label + r' en [^:\r\n.!?]+:[ \t\xa0]*\Z', before, re.IGNORECASE):
        return ' '
    # Comparar solo etiquetas completas contiguas, sin cruzar líneas ni
    # quitar repeticiones que pertenezcan al texto original del juego.
    if (re.search(r'(?<!\w)' + label + r'[ \t\xa0]*:?[ \t\xa0]*\Z', before, re.IGNORECASE)
            or re.match(r'[ \t\xa0]*' + label + r'(?!\w)', after, re.IGNORECASE)):
        return ' '
    rest = after.lstrip(' \t\xa0')
    # Una lista de iconos («A, B y C») sigue sin punto: la conjunción continúa la frase (0.6.15, posturas vasallas).
    ending = ' ' if rest.startswith((':', ',', ';', '.', '!', '?')) or re.match(r'(?:y|e|o|u)[ \t\xa0]', rest) else '. '
    return ' ' + meaning + ending


@dataclass(frozen=True)
class CollectionRow:
    identity: str
    index: int
    visible: bool
    selected: bool
    enabled: bool
    status: str
    name: str
    description: str = ''


@dataclass(frozen=True)
class CollectionMessage:
    session: str
    window: str
    generation: int
    revision: int
    collection: str
    context: str
    kind: str
    intent: str
    count: int
    row: CollectionRow | None = None
    focus_identity: str = ''


# Formatos de texto del juego 1.20 (gui/preload/textformatting.gui y jomini/basetextformatting.gui) que no están en la
# lista histórica de _clean_description. Los más largos primero, para que «G» no corte «G_light».
GAME_TEXT_FORMATS = '|'.join(sorted('''
    B BER BOL D DIE1 DIE2 DIE3 ENC G G_light I M POE R SUCGLOW TS TUT TUT_KW UND XB Xlight Y Z alert_bold
    aptitude_average aptitude_excellent aptitude_good aptitude_poor aptitude_terrible attacker_color charioteer_blue
    clickable color_black color_blue_gray color_dark_blue color_dark_gray color_dark_green color_goldy_yellow
    color_gray color_green color_light_blue color_light_red color_porple color_red color_white color_yellow
    credits_entries credits_header credits_subheader credits_title date debug default_glow defender_color
    difficulty_very_hard editor_formatting emphasis explanation_link explanation_link_light_background flatulence
    flavor game_link help help_light_background highlight instruction light_background light_background_underline
    medium medium_glow mixed_value no_glow positive_value_toast same scheme_odds_abysmal scheme_odds_excellent
    scheme_odds_high scheme_odds_low scheme_odds_medium strong_glow tooltip_heading tooltip_heading_small
    tooltip_subheading trigger_inactive true_white value variable warning weak_glow zero_value
'''.split(), key=len, reverse=True))


def _clean_description(value: str, icons: Mapping[str, str] | None = None) -> str:
    if any(c in value for c in '[]$'):
        raise ValueError('Descripción de colección sin resolver.')
    # Enlaces ya evaluados: conservar la etiqueta, retirar solo metadatos.
    # GetUINameNoTooltip conserva el enlace del apodo: clave y personaje
    # son metadatos; el texto localizado aparece después y debe leerse.
    value = re.sub(r'\x15TOOLTIP:NICKNAME,[A-Za-z0-9_]+,[0-9]+[ \t]+', '', value)
    # 0.7.2 (run 258d1d40, «Una conjura en la corte»): \x15TOOLTIP:SCHEME,16777772 dejó la opción sin leer y, como la
    # compañera no deja elegir a ciegas, Intro no elegía y el juego quedó bloqueado. Se añaden la conjura y otros objetos
    # con id que pueden salir en un evento (artefacto, actividad, guerra). Un tipo desconocido o un id 0 o no numérico
    # siguen siendo un error (test_lobby_text). 0.7.6.1 («Malos augurios de Oriel», sesión ea6554ef): el enlace a la
    # epidemia (\x15ONCLICK:EPIDEMIC,3) dejó sin leer toda la descripción del evento.
    value = re.sub(r'\x15(?:ONCLICK|TOOLTIP):(?:CHARACTER|CULTURE|TITLE|LANDED_TITLE|PROVINCE|RITE|SCHEME|ARTIFACT|ACTIVITY|WAR|EPIDEMIC),'
                   r'[1-9][0-9]*[ \t]+', '', value)
    # 0.7.8.1 (sesión bf8e3ebc, carta de un dogma adoptado): ritos y fes son índices de la base de datos y el primero es 0
    # («\x15ONCLICK:RITE,0 \x15TOOLTIP:RITE,0 L; rito romano»); la fe enlaza también con su clave
    # («\x15ONCLICK:FAITH,12 \x15TOOLTIP:FAITH,christian_faith L; calcedonio»). El 0 sigue siendo un error en los demás tipos.
    value = re.sub(r'\x15(?:ONCLICK|TOOLTIP):(?:RITE|FAITH),(?:0|[1-9][0-9]*)[ \t]+', '', value)
    value = re.sub(r'\x15(?:ONCLICK|TOOLTIP):FAITH,[A-Za-z_][A-Za-z0-9_]*[ \t]+', '', value)
    # GAME_TRAIT sin propietario usa el centinela uint32 observado del motor.
    # Con propietario (tooltip de efecto de un evento, 0.6.9) lleva su id de personaje.
    value = re.sub(r'\x15TOOLTIP:GAME_TRAIT,[A-Za-z0-9_]+,([1-9][0-9]{0,9})[ \t]+',
                   lambda match: '' if int(match.group(1)) <= 4294967295 else match.group(0), value)
    value = re.sub(r'\x15(?:ONCLICK|TOOLTIP):TENET,[A-Za-z0-9_]+[ \t]+', '', value)
    # 0.6.23 (duelo, sesión 2fc5d921): «\x15L;V; » encadena dos formatos y dejaba «V;» suelto («rasgo V; Herido»).
    # Evento de corte «Un sitio en la corte» (0.6.23, sesión 65b4fee5): TOOLTIP:COURT_POSITION_TYPE rechazaba las opciones.
    # Los tipos desconocidos siguen siendo un error (test_lobby_text, test_geography_text).
    value = re.sub(r'\x15(?:(?:[ELTFV];)+|TOOLTIP:(?:GAME_CONCEPT|GOVERNMENT_TYPE|SCHEME_TYPE|RELIGION|VASSAL_STANCE|STATIC_MODIFIER|COURT_POSITION_TYPE),[A-Za-z0-9_]+|font:TitleFont|size:[0-9]+)[ \t]*', '', value)
    # CK3 serializa las marcas tipográficas con U+0015 en el log vivo.
    # Quitar solo formatos conocidos, sin consumir los saltos de párrafo.
    value = re.sub(r'(?:#|\x15)(?:!|(?:difficulty_(?:easy|medium|hard)|indent_newline:[0-9]+|alert_trial|positive_value|negative_value|bold|italic|weak|P|N|V|EMP|low|high|T|F|L|E|S|X)(?=[ \t\r\n]|$)[ \t]*)',
                   '', value, flags=re.IGNORECASE)
    # 0.6.23 (duelo, sesión 45aa58b1): \x15BOL no estaba en la lista y se rechazó cada opción. El resto de formatos de
    # textformatting.gui, solo tras U+0015; un nombre desconocido sigue rechazándose.
    value = re.sub(rf'\x15(?:{GAME_TEXT_FORMATS})(?=[ \t\r\n]|$)[ \t]*', '', value)
    # Las etiquetas pueden estar dentro de enlaces y estilos: expandir los
    # iconos después de retirar esos metadatos permite detectar duplicados.
    # «Un sitio en la corte» (0.6.23, sesión 91a14fd2): «es \x16aptitude:3:inherit_color!media». El icono de aptitud lleva
    # el nivel como parámetro y el juego escribe el nombre después: se retira el icono.
    value = re.sub(r'\x16aptitude:[0-9]+(?::[A-Za-z_]+)*!', '', value)
    value = re.sub(r'(?:\x16|@)([A-Za-z0-9_]+)!', lambda match: _describe_icon(match, icons), value)
    # Run 70cfe571 (0.3.10): la fecha corta del juego acaba en espacio duro y se oía «1066 .».
    value = re.sub(r'[ \t\xa0]+([:;,]|\.(?!\.))', r'\1', value)
    if any(ord(c) < 32 and c not in '\r\n\t' for c in value):
        raise ValueError('Descripción de colección con caracteres de control.')
    paragraphs = [re.sub(r'[ \t]+', ' ', paragraph).strip()
                  for paragraph in re.split(r'(?:\r?\n){2,}', value)]
    return '\n\n'.join(paragraph for paragraph in paragraphs if paragraph)


def parse_collection(payload: bytes, session: str, *, version: int = 3,
                     contracts: dict[str, dict] | None = None) -> CollectionMessage | None:
    if version not in (3, 4):
        raise ValueError('Versión de colección inválida.')
    parts = payload.decode('utf-8', errors='strict').split('|', 15)
    if len(parts) != 16:
        raise ValueError(f'Campos AAC{version} inválidos.')
    if version == 4:
        sid, window, gen, rev, collection, context, kind, intent, count, identity, index, visible, selected, enabled, status, text = parts
        if text.count('|AAC_DESCRIPTION|') != 1:
            raise ValueError('Encuadre de texto AAC4 inválido.')
        name, description = text.split('|AAC_DESCRIPTION|')
    else:
        sid, window, gen, rev, collection, context, kind, intent, count, identity, index, visible, selected, enabled, status, name = parts
        description = ''
    if sid != session:
        return None
    contract = (contracts or {}).get(collection)
    if not ((window == 'bookmarks' and collection in LABELS) or
            (version == 4 and contract is not None and window == contract.get('window'))):
        raise ValueError('Ventana o colección AAC3 inválida.')
    if not re.fullmatch('g{1,4096}', gen) or not re.fullmatch('r{1,4096}', rev):
        raise ValueError('Secuencia AAC3 inválida.')
    if kind not in ('begin', 'row', 'end', 'error', 'navigate') or not (
        bool(re.fullmatch('[UD]{1,4096}', intent)) if kind == 'navigate' else intent in ('stay', 'up', 'down')
    ):
        raise ValueError('Operación AAC3 inválida.')
    if not count.isdecimal() or not 0 <= int(count) <= 256:
        raise ValueError('Tamaño AAC3 fuera de contrato.')
    if not re.fullmatch(r'[A-Za-z0-9_:.-]+', context):
        raise ValueError('Contexto AAC3 inválido.')
    row = None
    focus_identity = ''
    if version == 4 and kind in ('end', 'navigate') and contract and contract.get('focus') == 'engine':
        if identity and (not re.fullmatch(r'[A-Za-z0-9_:.-]+', identity) or identity not in contract['identities']):
            raise ValueError('Foco de colección ajeno al contrato.')
        focus_identity, identity = identity, ''
    if kind == 'row':
        if not index.isdecimal() or not 0 <= int(index) < int(count):
            raise ValueError('Índice AAC3 fuera de la colección.')
        if any(value not in ('yes', 'no') for value in (visible, selected, enabled)):
            raise ValueError('Estados AAC3 inválidos.')
        if not re.fullmatch(r'[A-Za-z0-9_:.-]+', identity):
            raise ValueError('Identidad AAC3 inválida.')
        if any(c in name for c in '[]$') or any(ord(c) < 32 for c in name):
            raise ValueError('Nombre AAC3 sin resolver o con caracteres de control.')
        description = _clean_description(description)
        if visible == 'no' and (name or description or enabled == 'yes'):
            raise ValueError('Una fila oculta no debe revelar texto ni disponibilidad.')
        if visible == 'yes' and not name.strip():
            raise ValueError('Fila visible sin nombre.')
        row = CollectionRow(identity, int(index), visible == 'yes', selected == 'yes', enabled == 'yes', status, name, description)
    elif any((identity, index, visible, selected, enabled, status, name, description)):
        raise ValueError('Metadatos inesperados en límite AAC3.')
    return CollectionMessage(sid, window, len(gen), len(rev), collection, context, kind, intent, int(count), row, focus_identity)


@dataclass(frozen=True)
class CollectionView:
    message: CollectionMessage
    identity: str
    name: str
    description: str
    state: str
    source: str


@dataclass
class Transaction:
    begin: CollectionMessage
    rows: dict[int, CollectionRow] = field(default_factory=dict)
    invalid: str = ''
    started: float = field(default_factory=time.monotonic)


class CollectionStore:
    def __init__(self, session: str, contract: dict[str, dict[str, object]]) -> None:
        self.session = session
        self.contract = contract
        self.transaction: Transaction | None = None
        self.watermark = (0, 0)
        self.window = ''
        self.positions: dict[tuple[str, str], tuple[str, int]] = {}
        self.collections: dict[tuple[str, str], tuple[CollectionRow, ...]] = {}
        self.selections: dict[str, str] = {}
        self.errors: list[str] = []
        self.navigation_key: tuple[int, str, str] | None = None
        self.navigation_count = 0

    def observe(self, session: str, window: str, generation: int, revision: int) -> None:
        if session != self.session or (generation, revision) < self.watermark:
            return
        if generation > self.watermark[0] or window != self.window:
            self.transaction = None
            self.collections.clear()
            self.navigation_key = None
        # La ventana suspendida conserva identidad; los datos se reconstruyen
        # en otra generación antes de restaurar una posición.
        if window == 'main':
            self.positions.clear()
            self.selections.clear()
        self.window = window
        self.watermark = (generation, revision)
        if self.transaction and (generation, revision) > (self.transaction.begin.generation, self.transaction.begin.revision):
            self.transaction = None

    def _view(self, m: CollectionMessage, name: str, description: str, state: str,
              identity: str = '') -> CollectionView:
        source = str(self.contract[m.collection]['source'])
        return CollectionView(m, identity or 'aac_collection_' + m.collection, name, description, state, source)

    def _label(self, collection: str) -> str:
        return str(self.contract[collection].get('label', LABELS.get(collection, collection)))

    def accept(self, m: CollectionMessage) -> CollectionView | None:
        if m.session != self.session or m.collection not in self.contract:
            return None
        stamp = (m.generation, m.revision)
        if stamp < self.watermark or (self.window not in ('', m.window) and m.generation <= self.watermark[0]):
            return None
        spec = self.contract[m.collection]
        if m.window != spec.get('window', 'bookmarks'):
            return None
        if m.context not in spec['contexts']:
            if m.kind == 'begin' and stamp > self.watermark:
                self.observe(m.session, m.window, *stamp)
                self.errors.append('Contexto de colección ajeno al contrato.')
                return self._view(m, self._label(m.collection), 'Contexto no reconocido. Colección no disponible.', 'error')
            return None
        if m.kind == 'begin':
            if stamp <= self.watermark:
                return None
            self.observe(m.session, m.window, *stamp)
            self.transaction = Transaction(m)
            self.navigation_key = None
            return self._view(m, self._label(m.collection), 'Cargando colección. Puedes cambiar de sección con izquierda o derecha.', 'loading')
        if m.kind == 'navigate':
            key = (m.collection, m.context)
            if (stamp <= self.watermark or self.transaction is not None
                    or self.navigation_key != (m.generation, *key) or m.count != self.navigation_count):
                return None
            self.observe(m.session, m.window, *stamp)
            rows = self.collections.get(key, ())
            if not rows:
                return self._view(m, self._label(m.collection), 'Colección vacía. No hay elementos visibles.', 'empty')
            if spec.get('focus') == 'engine':
                return self._engine_focus(m, rows)
            position = self.positions[key][1]
            for step in m.intent:
                position = max(0, min(len(rows) - 1, position + (1 if step == 'D' else -1)))
            return self._focused(m, rows, position)
        tx = self.transaction
        if tx is None:
            return None
        b = tx.begin
        if (m.generation, m.revision, m.collection, m.context, m.intent, m.count) != (b.generation, b.revision, b.collection, b.context, b.intent, b.count):
            return None
        if m.kind == 'row':
            assert m.row is not None
            row = m.row
            if row.index in tx.rows:
                tx.invalid = 'Índice duplicado.'
            if row.visible and (row.status != 'known' or row.identity not in spec['identities']):
                tx.invalid = 'Identidad desconocida o ambigua.'
            if row.visible and m.collection == 'characters' and not row.identity.startswith(m.context + ':'):
                tx.invalid = 'Personaje de otro escenario.'
            members = spec.get('members', {})
            if row.visible and members and row.identity not in members.get(m.context, []):
                tx.invalid = 'Escenario de otro grupo.'
            if row.visible and any(r.visible and r.identity == row.identity for r in tx.rows.values()):
                tx.invalid = 'Identidad duplicada.'
            tx.rows[row.index] = row
            return None
        self.transaction = None
        key = (m.collection, m.context)
        if m.kind == 'error' or tx.invalid or set(tx.rows) != set(range(m.count)):
            reason = tx.invalid or 'Colección incompleta o no disponible.'
            self.errors.append(reason)
            self.collections.pop(key, None)
            return self._view(m, self._label(m.collection), reason + ' Cambia de sección para reintentar.', 'error')
        rows = tuple(tx.rows[i] for i in range(m.count) if tx.rows[i].visible)
        selected = tuple(row.identity for row in rows if row.selected)
        if m.collection in ('groups', 'scenarios') and rows and len(selected) != 1:
            reason = 'Selección nativa ausente o ambigua.'
            self.errors.append(reason)
            self.collections.pop(key, None)
            return self._view(m, self._label(m.collection), reason + ' Colección no disponible.', 'error')
        if selected:
            previous = self.selections.get(m.collection, '')
            if previous and previous != selected[0]:
                dependent = {'groups': {'scenarios', 'characters'},
                             'scenarios': {'characters'}}.get(m.collection, set())
                self.positions = {position_key: value for position_key, value in self.positions.items()
                                  if position_key[0] not in dependent}
            self.selections[m.collection] = selected[0]
        self.collections[key] = rows
        self.navigation_key = (m.generation, *key)
        self.navigation_count = m.count
        if not rows:
            self.positions.pop(key, None)
            return self._view(m, self._label(m.collection), 'Colección vacía. No hay elementos visibles.', 'empty')
        if spec.get('focus') == 'engine':
            return self._engine_focus(m, rows)
        old_id, old_index = self.positions.get(key, ('', 0))
        position = next((i for i, row in enumerate(rows) if row.identity == old_id), None)
        changed = bool(old_id) and position is None
        if position is None:
            position = 0
        elif m.intent != 'stay':
            position = max(0, min(len(rows) - 1, position + (1 if m.intent == 'down' else -1)))
        notice = 'El elemento anterior desapareció; foco trasladado. ' if changed else ''
        return self._focused(m, rows, position, notice)

    def _engine_focus(self, m: CollectionMessage, rows: tuple[CollectionRow, ...]) -> CollectionView:
        position = next((i for i, row in enumerate(rows) if row.identity == m.focus_identity), None)
        if position is None:
            self.errors.append('Foco del motor ausente de la colección visible.')
            return self._view(m, self._label(m.collection), 'Foco no disponible. Cambia de sección para reintentar.', 'error')
        return self._focused(m, rows, position)

    def _focused(self, m: CollectionMessage, rows: tuple[CollectionRow, ...], position: int,
                 notice: str = '') -> CollectionView:
        row = rows[position]
        self.positions[(m.collection, m.context)] = (row.identity, position)
        state = 'Seleccionado' if row.selected else 'No seleccionado'
        availability = 'Disponible' if row.enabled else 'No disponible'
        action = (str(self.contract[m.collection].get('instruction', 'Pulsa Intro para seleccionar.'))
                  if row.enabled else 'No se puede seleccionar.')
        metadata = f'{notice}{position + 1} de {len(rows)}. {state}. {availability}. {action}'
        description = f'{metadata}\n\n{row.description}' if row.description else metadata
        return self._view(m, row.name, description, 'complete', row.identity)

    def expire(self, now: float | None = None) -> CollectionView | None:
        tx = self.transaction
        if tx is None or (time.monotonic() if now is None else now) - tx.started < 12:
            return None
        self.transaction = None
        self.collections.pop((tx.begin.collection, tx.begin.context), None)
        self.errors.append('Tiempo de espera agotado al recibir la colección.')
        return self._view(tx.begin, self._label(tx.begin.collection),
                          'Lectura incompleta: se agotó el tiempo de espera. Cambia de sección para reintentar.', 'error')
