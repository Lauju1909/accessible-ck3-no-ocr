"""Provincias AACP1: condado enfocado y vecinas en Ctrl+Mayús+1…0."""
from __future__ import annotations

from dataclasses import dataclass
import re

from voice_text import t

# Rumbos del mapa (0.9.2): el código viaja en AACP1; se dicen con t('dir_<código>'), en el idioma del juego.
DIRECTIONS = ('n', 'ne', 'e', 'se', 's', 'so', 'o', 'no')
KINDS = ('query', 'neighbor', 'select', 'view', 'home', 'locate')
SOURCES = ('capital', 'view', 'focus')
SLOTS = ('-', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0')
SECTIONS = ('AAC_NAME', 'AAC_CULTURE', 'AAC_FAITH', 'AAC_HOLDER', 'AAC_NEIGHBOR', 'AAC_NEIGHBOR_HOLDER')


@dataclass(frozen=True)
class ProvinceMessage:
    session: str
    generation: int
    revision: int
    kind: str
    source: str
    province_id: int
    county_key: str
    slot: str
    neighbor_key: str
    neighbor_barony: str
    direction: str
    passage: str          # '', 'mar' (estrecho) o 'sea' (zona marina)
    name: str
    culture: str
    faith: str
    holder: str
    neighbor_name: str
    neighbor_holder: str = ''   # 0.4: gobernante del condado vecino

    @property
    def speech(self) -> str:
        if self.kind in ('neighbor', 'select'):
            if self.direction == 'none':
                return t('no_neighbor_here')
            if not self.neighbor_name:
                return t('neighbor_error')
            if self.kind == 'select':
                # La selección válida abre la vista y no publica: aquí solo llega lo no seleccionable.
                return t('cannot_select_named', self.neighbor_name)
            sea = t('comma_by_sea') if self.passage == 'mar' else ''
            # 0.4: el gobernante de la vecina, como en Alt+X («tú» si es tuya).
            holder = t('ruler_sentence', self.neighbor_holder) if self.neighbor_holder else ''
            return f"{self.neighbor_name}, {t('dir_' + self.direction)}{sea}.{holder}"
        holder = self.holder or t('no_ruler')
        info = t('county_info', self.name, self.culture, self.faith, holder)
        if self.kind == 'home':
            return t('camera_home', info)
        if self.kind == 'locate':
            # 0.7.5: Ctrl+Intro sobre la ubicación de un personaje en F1.
            return t('camera_on', info)
        return info


def parse_province(payload: bytes, session: str) -> ProvinceMessage | None:
    from collection_model import _clean_description
    text = payload.decode('utf-8', errors='strict')
    pattern = r'\|'.join(['(.*?)'] + [f'{s}\\|(.*?)' for s in SECTIONS])
    match = re.fullmatch(pattern, text, re.DOTALL)
    if match is None:
        raise ValueError('Encuadre AACP1 inválido.')
    header, *texts = match.groups()
    values = header.split('|')
    if len(values) != 11:
        raise ValueError('Campos AACP1 inválidos.')
    sid, gen, rev, kind, source, province, county, slot, neighbor, barony, direction = values
    if sid != session:
        return None
    if not re.fullmatch('g{1,256}', gen) or not re.fullmatch('r{1,1024}', rev):
        raise ValueError('Secuencia AACP1 inválida.')
    if kind not in KINDS or source not in SOURCES or not province.isdigit() or slot not in SLOTS:
        raise ValueError('Solicitud, origen o casilla AACP1 inválidos.')
    if (slot == '-') != (kind in ('query', 'view', 'home', 'locate')):
        raise ValueError('Casilla AACP1 incoherente con la solicitud.')
    if not re.fullmatch(r'c_[\w-]+', county):
        raise ValueError('Condado AACP1 inválido.')
    direction, _, passage = direction.partition(':')
    if direction != 'none':
        if direction not in DIRECTIONS or passage not in ('', 'mar', 'sea'):
            raise ValueError('Rumbo AACP1 inválido.')
        if passage == 'sea':
            valid = re.fullmatch(r'[\w-]+', neighbor) and barony == 'none'
        else:
            valid = re.fullmatch(r'c_[\w-]+', neighbor) and re.fullmatch(r'b_[\w-]+', barony)
        if not valid:
            raise ValueError('Vecina AACP1 inválida.')
    name, culture, faith, holder, neighbor_name, neighbor_holder = (_clean_description(t).strip() for t in texts)
    if not name or len(name) > 256 or any('|' in t for t in (name, culture, faith, holder, neighbor_name, neighbor_holder)):
        raise ValueError('Texto AACP1 inválido.')
    # El mar y la casilla vacía llevan el gobernante del propio condado (respaldo de la GUI).
    if direction == 'none' or passage == 'sea':
        neighbor_holder = ''
    return ProvinceMessage(sid, len(gen), len(rev), kind, source, int(province), county, slot, neighbor,
                           barony, direction, passage, name, culture, faith, holder, neighbor_name, neighbor_holder)


# --- 0.4: vecinos del señorío (menú AACNB1, Ctrl+Mayús+G en F1) ---------------------------
import math


def bearing(centers: dict[str, list[float]], origin: str, target: str) -> str:
    """Rumbo de 45° entre los centros de dos condados (la imagen crece hacia el sur)."""
    if origin not in centers or target not in centers or origin == target:
        return ''
    (x0, y0), (x, y) = centers[origin], centers[target]
    angle = math.degrees(math.atan2(x - x0, y0 - y)) % 360
    return t('dir_' + DIRECTIONS[int(((angle + 22.5) % 360) // 45)])


def _count(value: str, one: str, many: str) -> str:
    if value.endswith('+'):
        return t('more_than', value[:-1], t(many))
    return f'{value} {t(one) if value == "1" else t(many)}'


def neighbor_text(text: str, centers: dict[str, list[float]]) -> str:
    """Nodo del menú de vecinos: «AACNB~capital~nivel~tipo~estado~vasallos~condados~título~gobernante~capital~paso~soldados~guerra».

    Persona: «Rey Malcolm III de Escocia, norte. soldados 905, en guerra. 3 vasallos y 2
    condados propios, plegado.» Condado propio: «Condado de Gowrie, norte, por mar.» (sin
    soldados ni guerra: son de su gobernante). El rumbo va de la capital del personaje de la
    ficha a la capital del nodo (o al condado). Un texto que no encaja se devuelve sin la
    cabecera técnica.
    """
    fields = text.split('~')
    if len(fields) >= 8 and fields[7] in ('-', ''):
        return t('no_neighbor_data')
    if len(fields) != 13 or fields[0] != 'AACNB':
        return text.removeprefix('AACNB~')
    _, origin, _, kind, state, vassals, counties, title, ruler, capital, passage, soldiers, war = fields
    if title == '-' or not title:
        return t('no_neighbor_data')
    parts = [title if kind == 'c' else ruler]
    direction = bearing(centers, origin, capital)
    if direction:
        parts.append(direction)
    if passage == 'mar':
        parts.append(t('by_sea'))
    elif passage == 'senor' and kind != 'c':
        parts.append(t('their_liege'))
    sentences = [', '.join(parts) + '.']
    might = [t('soldiers_count', soldiers) if soldiers not in ('', '-') else '', t('at_war') if war == 'guerra' else '']
    if any(might):
        sentences.append(', '.join(m for m in might if m) + '.')
    if state in ('des', 'ple'):
        found = [_count(vassals, 'vassal', 'vassals') if vassals not in ('0', '-') else '',
                 _count(counties, 'own_county', 'own_counties') if counties not in ('0', '-') else '']
        found = [f for f in found if f]
        tail = [t('list_and').join(found)] if found else []
        tail.append(t('expanded') if state == 'des' else t('collapsed'))
        sentences.append(', '.join(tail) + '.')
    return ' '.join(sentences)


# --- 0.7.5: ubicación de un personaje en F1 (AACLOC) ---------------------------------------
from collections import deque


@dataclass(frozen=True)
class LocationMap:
    """Mapa del manifiesto (neighbors_map): provincia -> (x, y, condado) y vecindad por tierra o estrecho."""
    provinces: dict[str, list]
    links: dict[str, list[str]]

    @classmethod
    def from_manifest(cls, entry: dict) -> 'LocationMap':
        return cls(entry.get('provinces', {}), entry.get('links', {}))

    def hops(self, origin: str, target: str, limit: int = 200) -> int | None:
        """Condados de distancia por tierra o estrecho (búsqueda en anchura); None sin camino."""
        if origin == target:
            return 0
        seen, queue = {origin: 0}, deque([origin])
        while queue:
            county = queue.popleft()
            if seen[county] >= limit:
                break
            for neighbor in self.links.get(county, ()):
                if neighbor not in seen:
                    if neighbor == target:
                        return seen[county] + 1
                    seen[neighbor] = seen[county] + 1
                    queue.append(neighbor)
        return None


# Umbrales del juego en píxeles del mapa (common/script_values/00_distance_values.txt: squared_distance_small, _medium,
# _large); el juego no nombra estas bandas ante el jugador. Solo se usan sin camino por tierra ni estrecho (el canal de la
# Mancha no tiene estrecho: de Irlanda a Francia solo se va por mar).
BANDS = ((150, 'band_near'), (250, 'band_medium'), (650, 'band_far'))


def band(origin: list, target: list) -> str:
    distance = math.hypot(target[0] - origin[0], target[1] - origin[1])
    return t(next((name for limit, name in BANDS if distance <= limit), 'band_very_far'))


def _direction(origin: list, target: list) -> str:
    angle = math.degrees(math.atan2(target[0] - origin[0], origin[1] - target[1])) % 360
    return t('dir_' + DIRECTIONS[int(((angle + 22.5) % 360) // 45)])


def location_text(text: str, data: LocationMap) -> str:
    """Fila de ubicación de F1: «AACLOC~c|u~provincia origen~provincia~texto del juego~ayuda».

    «Ubicación: Ailech. Oeste, condado vecino de tu capital. Intro para ver la propiedad, …». El origen es tu
    capital (c) o, si no tienes, tu ubicación (u). Sin datos del mapa queda el texto del juego con la ayuda.
    """
    fields = text.split('~')
    if len(fields) != 6 or fields[0] != 'AACLOC':
        return text.removeprefix('AACLOC~')
    _, kind, origin_id, target_id, game, hint = fields
    mine = t('your_capital') if kind == 'c' else t('your_location')
    origin, target = data.provinces.get(origin_id), data.provinces.get(target_id)
    where = ''
    if origin and target:
        if origin_id == target_id:
            where = t('in_place', mine)
        else:
            direction = _direction(origin, target)
            if not target[2]:
                where = t('at_sea_from', direction, mine)
            elif not origin[2]:
                where = t('direction_of', direction, mine)
            elif origin[2] == target[2]:
                where = t('in_county_of', direction, mine)
            else:
                hops = data.hops(origin[2], target[2])
                if hops is None:
                    where = t('by_sea_from', direction, mine, band(origin, target))
                elif hops == 1:
                    where = t('next_county_of', direction, mine)
                else:
                    where = t('counties_from', direction, hops, mine)
    parts = [game.rstrip('.'), where[:1].upper() + where[1:], hint]
    return '. '.join(part for part in parts if part)
