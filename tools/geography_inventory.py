"""Jerarquía geográfica de los archivos locales; los nombres se evalúan en CK3.

Las regiones usan la tierra de iure original, como especifica el contrato del
juego. No se extraen gobernantes, culturas ni otros datos desde la historia.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import hashlib
import json
from pathlib import Path
import re

from gui_source import Block, TOKEN, parse

REGIONS = 'game/map_data/geographical_regions'
TITLES = 'game/common/landed_titles'
CONTRACT = Path(__file__).with_name('geography_contract.json')
TITLE_KEY = re.compile(r'[hekdcb]_[A-Za-z0-9_-]+')
EXCLUDED_PREFIXES = (
    'hunt_animal', 'custom_', 'seasonal_region', 'et_867', 'et_1066',
    'et_1178', 'tgp_', 'material_', 'graphical_', 'special',
    'ghw_region_', 'dlc_', 'heritage_', 'mpo_', 'cp4_',
    # CK3 1.21: ruinas, partidos (güelfos y gibelinos, comerciantes), Hansa y entrepots.
    'ruin_region_', 'gdp_', 'hanseatic_', 'entrepot_', 'granary_of_',
)
EXCLUDED_SUFFIXES = ('_nomad_area', '_river_region', '_earthquake_region', '_jure_region', '_bounty_region')
# CK3 1.21: regiones de mecánicas sin prefijo común. Las innovaciones nuevas y monkey_region declaran como subregiones
# a world_asia, world_steppe o world_tibet y las sacarían de la raíz; las de 11_bounty_regions.txt son recursos
# especiales. world_innovation_camels y world_innovation_elephants ya eran visibles en 1.20 y se conservan.
MECHANICAL_REGIONS = frozenset({
    'world_innovation_carpets', 'world_innovation_mead', 'world_innovation_rice_wine', 'monkey_region',
    'fertile_desert_mountains_region', 'cedars_of_lebanon_region', 'pearl_fishing_banks_region',
    'walrus_ivory_region', 'naphta_region', 'dodekapolis_region', 'mastic_of_chios_region',
    'kashi_lustreware_region', 'venetian_glass_region', 'toledo_bladesmiths_region',
    'samarkandi_paper_region', 'carrara_marble_region',
})
# CK3 1.20.0.3: sin localización en ninguno de sus nueve idiomas. Las demás
# claves world_* conservan sus nombres vivos (Britania, Germania, etc.).
TECHNICAL_WORLD_REGIONS = frozenset({
    'world_africa_north_east', 'world_africa_north_west',
    'world_asia_and_india', 'world_asia_khitan_steppe',
    'world_asia_north_east_and_korea', 'world_asia_shiwei_steppe',
    'world_asia_north_east_and_korea_weak_earthquake_region',
    'world_asia_southeast_islands_weak_earthquake_region',
    'world_atlantic', 'world_horse_buildings_in_hills_and_mountains',
    'world_africa_sahara_central', 'world_africa_sahara_west',   # CK3 1.21
})


def exclusion_reason(key: str) -> str | None:
    """Política de presentación por clave original, independiente del idioma."""
    if key in ('global_flood_region', 'paddy_fields_region', 'board_game_fidchell_region',
               'sea_mediterranean_sea', 'sea_atlantic_ocean', 'sea_north_atlantic'):
        return key
    if key in MECHANICAL_REGIONS:
        return 'mechanical_region'
    for prefix in EXCLUDED_PREFIXES:
        if key.startswith(prefix):
            return prefix + '*'
    for suffix in EXCLUDED_SUFFIXES:
        if key.endswith(suffix):
            return '*' + suffix
    if key in TECHNICAL_WORLD_REGIONS:
        return 'technical_world_name'
    return None


@dataclass(frozen=True)
class Title:
    key: str
    parent: str | None
    province: int | None


@dataclass(frozen=True)
class Region:
    key: str
    regions: tuple[str, ...]
    titles: tuple[str, ...]
    provinces: tuple[int, ...]


@dataclass(frozen=True)
class Entry:
    key: str
    kind: str
    child: str = ''

    @property
    def identity(self) -> str:
        return ('region_' if self.kind == 'region' else '') + self.key


@dataclass(frozen=True)
class Menu:
    key: str
    entries: tuple[Entry, ...]


@dataclass(frozen=True)
class Geography:
    regions: dict[str, Region]
    titles: dict[str, Title]
    menus: dict[str, Menu]
    county_members: dict[str, frozenset[str]]
    non_county_provinces: tuple[int, ...]
    excluded_regions: dict[str, str]


def verify_sources(game: Path) -> dict[str, str]:
    expected: dict[str, str] = json.loads(CONTRACT.read_text(encoding='utf-8'))
    actual = {p.relative_to(game).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest().upper()
              for directory in (REGIONS, TITLES) for p in sorted((game / directory).glob('*.txt'))}
    if actual != expected:
        changed = sorted(key for key in actual.keys() | expected.keys() if actual.get(key) != expected.get(key))
        raise ValueError(f'Contrato geográfico no reconocido: {changed}')
    return actual


def atoms(source: str, block: Block) -> tuple[str, ...]:
    if block.children or block.properties:
        raise ValueError(f'Lista geográfica con estructura no admitida: {block.kind}')
    return tuple(m.group().strip('"') for m in TOKEN.finditer(source[block.opening + 1:block.closing])
                 if not m.group().startswith('#'))


def read_definitions(game: Path) -> tuple[dict[str, Region], dict[str, Title]]:
    regions: dict[str, Region] = {}
    titles: dict[str, Title] = {}

    def add_title(block: Block, parent: str | None) -> None:
        provinces = {p.value for p in block.properties if p.key == 'province'}
        if len(provinces) > 1:
            raise ValueError(f'Provincias contradictorias: {block.kind}')
        # b_yalachi declara 5505 dos veces en el archivo 1.20.0.3 verificado.
        province = next(iter(provinces), None)
        title = Title(block.kind, parent, int(province) if province else None)
        if block.kind in titles and titles[block.kind] != title:
            raise ValueError(f'Título con jerarquía contradictoria: {block.kind}')
        titles[block.kind] = title
        for child in block.children:
            if TITLE_KEY.fullmatch(child.kind):
                add_title(child, block.kind)

    for file in sorted((game / TITLES).glob('*.txt')):
        for block in parse(file.read_text(encoding='utf-8-sig')).children:
            if TITLE_KEY.fullmatch(block.kind):
                add_title(block, None)
    for file in sorted((game / REGIONS).glob('*.txt')):
        source = file.read_text(encoding='utf-8-sig')
        for block in parse(source).children:
            if block.kind in regions:
                raise ValueError(f'Región duplicada: {block.kind}')
            lists = {child.kind: atoms(source, child) for child in block.children
                     if child.kind in ('regions', 'hegemonies', 'empires', 'kingdoms', 'duchies', 'counties', 'provinces')}
            if len(lists) != sum(child.kind in lists for child in block.children):
                raise ValueError(f'Lista geográfica repetida: {block.kind}')
            regions[block.kind] = Region(block.kind, lists.get('regions', ()),
                tuple(t for kind in ('hegemonies', 'empires', 'kingdoms', 'duchies', 'counties')
                      for t in lists.get(kind, ())), tuple(map(int, lists.get('provinces', ()))))
    return regions, titles


def build_geography(regions: dict[str, Region], titles: dict[str, Title]) -> Geography:
    children: dict[str, list[str]] = {key: [] for key in titles}
    province_county: dict[int, str] = {}
    for title in titles.values():
        if title.parent:
            children[title.parent].append(title.key)
        if title.province is not None:
            ancestor = title.parent
            while ancestor and not ancestor.startswith('c_'):
                ancestor = titles[ancestor].parent
            if ancestor:
                if title.province in province_county:
                    raise ValueError(f'Provincia asignada dos veces: {title.province}')
                province_county[title.province] = ancestor

    county_cache: dict[str, frozenset[str]] = {}

    def counties(key: str) -> frozenset[str]:
        if key not in titles:
            raise ValueError(f'Título de región desconocido: {key}')
        if key not in county_cache:
            county_cache[key] = (frozenset((key,)) if key.startswith('c_') else
                                 frozenset(c for child in children[key] for c in counties(child)))
        return county_cache[key]

    members: dict[str, frozenset[str]] = {}
    non_county: set[int] = set()

    def region_counties(key: str, ancestors: frozenset[str] = frozenset()) -> frozenset[str]:
        if key in ancestors:
            raise ValueError(f'Ciclo entre regiones: {key}')
        if key not in regions:
            raise ValueError(f'Subregión desconocida: {key}')
        if key not in members:
            region = regions[key]
            non_county.update(p for p in region.provinces if p not in province_county)
            direct = set(c for title in region.titles for c in counties(title))
            direct.update(province_county[p] for p in region.provinces if p in province_county)
            nested = set(c for child in region.regions for c in region_counties(child, ancestors | {key}))
            members[key] = frozenset(direct | nested)
        return members[key]

    for key in regions:
        region_counties(key)
    # Validar y conservar todas las definiciones, también las ocultas. El motor
    # sigue publicando el inventario completo para comprobar compatibilidad.
    excluded = {key: reason for key in regions if (reason := exclusion_reason(key)) is not None}
    excluded.update({key: 'no_navigable_territory' for key in regions
                     if key not in excluded and not members[key]})
    menus: dict[str, Menu] = {}

    @cache
    def visible_children(key: str) -> tuple[str, ...]:
        result: dict[str, None] = {}
        for child in regions[key].regions:
            for visible in visible_children(child) if child in excluded else (child,):
                result[visible] = None
        return tuple(result)

    def remember(entries: tuple[Entry, ...]) -> str:
        raw = json.dumps([(e.key, e.kind, e.child) for e in entries], separators=(',', ':'))
        key = 'm_' + hashlib.sha256(raw.encode()).hexdigest()[:24]
        menu = Menu(key, entries)
        if key in menus and menus[key] != menu:
            raise ValueError('Colisión de identidad de menú geográfico')
        menus[key] = menu
        return key

    def territory_entries(county_keys: frozenset[str], tier: str) -> tuple[Entry, ...]:
        groups: dict[str, set[str]] = {}
        for county in sorted(county_keys):
            ancestor = county
            while not ancestor.startswith(tier + '_') and titles[ancestor].parent:
                candidate = titles[ancestor].parent
                if candidate is None or candidate[0] not in ('k', 'd', 'c'):
                    break
                ancestor = candidate
            # Los condados/ducados sin un superior de ese rango siguen accesibles.
            if not ancestor.startswith(tier + '_'):
                ancestor = county
                if tier == 'k' and titles[county].parent and titles[county].parent.startswith('d_'):
                    ancestor = titles[county].parent
            groups.setdefault(ancestor, set()).add(county)
        result = []
        for key, group in sorted(groups.items()):
            child = '' if key.startswith('c_') else remember(territory_entries(frozenset(group), 'd' if key.startswith('k_') else 'c'))
            result.append(Entry(key, {'k': 'kingdom', 'd': 'duchy', 'c': 'county'}[key[0]], child))
        return tuple(result)

    def region_menu(key: str) -> str:
        menu_key = 'r_' + key
        if menu_key not in menus:
            subregions = sorted(visible_children(key), key=lambda child: -len(visible_children(child)))
            entries = tuple(Entry(child, 'region', region_menu(child)) for child in subregions)
            covered = frozenset(c for child in subregions for c in members[child])
            # Los condados de agrupaciones ocultas siguen en su región original;
            # los ya accesibles por una subregión visible no se duplican aquí.
            entries += territory_entries(members[key] - covered, 'k')
            menus[menu_key] = Menu(menu_key, entries)
        return menu_key

    retained = [key for key in regions if key not in excluded]
    nested = {child for key in retained for child in visible_children(key)}
    # Solo quitar de la raíz las relaciones nativas; el solapamiento territorial
    # no implica parentesco. sorted conserva el orden original en los empates.
    roots = sorted((key for key in retained if key not in nested),
                   key=lambda key: -len(visible_children(key)))
    root = tuple(Entry(key, 'region', region_menu(key)) for key in roots)
    menus['root'] = Menu('root', root)
    return Geography(regions, titles, menus, members, tuple(sorted(non_county)), excluded)


def load_geography(game: Path) -> Geography:
    verify_sources(game)
    return build_geography(*read_definitions(game))
