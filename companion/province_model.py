"""Provincias AACP1: condado enfocado y vecinas en Ctrl+Mayús+1…0."""
from __future__ import annotations

from dataclasses import dataclass
import re

DIRECTIONS = {'n': 'norte', 'ne': 'noreste', 'e': 'este', 'se': 'sureste',
              's': 'sur', 'so': 'suroeste', 'o': 'oeste', 'no': 'noroeste'}
KINDS = ('query', 'neighbor', 'select', 'view')
SOURCES = ('capital', 'view')
SLOTS = ('-', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0')
SECTIONS = ('AAC_NAME', 'AAC_CULTURE', 'AAC_FAITH', 'AAC_HOLDER', 'AAC_NEIGHBOR')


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

    @property
    def speech(self) -> str:
        if self.kind in ('neighbor', 'select'):
            if self.direction == 'none':
                return 'Sin vecina en esa posición.'
            if not self.neighbor_name:
                return 'No se pudo resolver la vecina. El error quedó registrado.'
            if self.kind == 'select':
                # La selección válida abre la vista y no publica: aquí solo llega lo no seleccionable.
                return f'{self.neighbor_name} no se puede seleccionar.'
            sea = ', por mar' if self.passage == 'mar' else ''
            return f'{self.neighbor_name}, {DIRECTIONS[self.direction]}{sea}.'
        holder = self.holder or 'sin gobernante'
        return f'{self.name}. Cultura: {self.culture}. Rito: {self.faith}. Gobernante: {holder}.'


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
    if (slot == '-') != (kind in ('query', 'view')):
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
    name, culture, faith, holder, neighbor_name = (_clean_description(t).strip() for t in texts)
    if not name or len(name) > 256 or any('|' in t for t in (name, culture, faith, holder, neighbor_name)):
        raise ValueError('Texto AACP1 inválido.')
    return ProvinceMessage(sid, len(gen), len(rev), kind, source, int(province), county, slot, neighbor,
                           barony, direction, passage, name, culture, faith, holder, neighbor_name)
