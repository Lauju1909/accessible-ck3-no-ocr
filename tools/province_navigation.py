"""Provincias (condados) en campaña: lectura viva, vecinas y apertura nativa.

La GUI de CK3 1.20.0.3 expone la provincia abierta en la vista de condado
(HoldingView, ventana nativa holding_view) y la capital del jugador, pero no sus
vecinas. La vecindad se calcula aquí a partir de los archivos del mapa del juego
(provinces.png, definition.csv, default.map, adjacencies.csv y landed_titles) y
se entrega a la GUI como localización personalizable de solo lectura. No usa
efectos de script ni modifica el estado de la partida.

La sonda de 0.2.6 comprobó tres incógnitas antes de generar las diez casillas:
1. Alt+X publica el condado enfocado (vista abierta o capital) con cultura,
   rito y gobernante.
2. Province.Custom devuelve la clave de la vecina y GetTitleByKey acepta esa
   cadena dinámica.
3. Ctrl+Mayús+1 dos veces, sin soltar Ctrl+Mayús, abre la vista nativa de la
   vecina con OpenGameViewData('holding_view', …) y la vista publica el nuevo condado.

Prueba 0.2.6 (run 6accfbbe): 1–3 confirmados con Alt+1 desde la capital, pero en
la vista de condado Alt+1…0 pertenecen a las casillas de edificio (sub_tab_N) y
ganaban al receptor del mod. El jugador eligió Ctrl+Mayús+números, sin uso en CK3.
Run 0eaa2311: Ctrl+Mayús+1 confirmado, también dentro de la vista. 0.2.7 genera
Ctrl+Mayús+1…9 y 0 con todas las vecinas en sentido horario desde el norte.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math
from pathlib import Path
import pickle
import re

import campaign_sheets
from gui_source import apply_edits, parse
from shortcut_diagnostics import boolean, get, join, set_value

OUTBOX = 'aac_province_outbox'
FOCUS_VAR = 'aac_province_focus'
LATCH_VAR = 'aac_province_latched'
ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
# Alt+1…0 y Alt+X solo existen en el foco Campaña; la vista de condado no lo cambia.
CAMPAIGN = "GetVariableSystem.HasValue('aac_campaign_focus', 'campaign')"
# 0.5.2: con la hoja de la vista de condado (county_sheet) el foco es «county»; las vecinas y Alt+X siguen
# disponibles dentro de la vista (navegación encadenada confirmada en 0.2.7). El anuncio de la vista nueva
# (view_widgets) sigue siendo solo de Campaña: con la hoja abierta la lee la hoja.
READING = f"Or({CAMPAIGN}, GetVariableSystem.HasValue('aac_campaign_focus', 'county'))"
ALT_ONLY = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'
GATE = f'And({ACTIVE}, And({READING}, And(Not(IsPauseMenuShown), {ALT_ONLY})))'
SLOT_GATE = f'And({ACTIVE}, And({READING}, And(Not(IsPauseMenuShown), {CTRL_SHIFT})))'
# Variable nativa de window_county_view.gui: _show la crea y _hide la borra.
VIEW_OPEN = "GetVariableSystem.Exists('county_view_open')"
CAPITAL = 'GetPlayer.GetCapitalLocation'
# 0.5.3: provincia enfocada de Alt+X y de las vecinas. La variable guarda la clave del título de la baronía
# elegida o vista (vacía = la capital). Persiste al cerrar la vista; Inicio la vacía. Select_CString no
# cortocircuita: la clave de respaldo es siempre válida (la de la capital) y la provincia sale de GetTitleByKey,
# como en el abridor.
FOCUS_KEY = (f"Select_CString(EqualTo_string(GetVariableSystem.Get('{FOCUS_VAR}'), ''), "
             f"{CAPITAL}.GetTitle.GetKey, GetVariableSystem.Get('{FOCUS_VAR}'))")
FOCUS = f'GetTitleByKey({FOCUS_KEY}).GetProvince'
# Visible siempre que haya jugador: los productores de lectura ya no dependen de la vista abierta.
ALWAYS = 'GetPlayer.IsValid'
VIEW = 'HoldingView.GetProvince'
CUSTOM_FILE = 'common/customizable_localization/aac_province_probe.txt'
LANGUAGES = ('english', 'french', 'german', 'japanese', 'korean', 'polish', 'russian', 'simp_chinese', 'spanish')
DIRECTIONS = ('n', 'ne', 'e', 'se', 's', 'so', 'o', 'no')
VARIABLES = ('aac_province_request', 'aac_province_armed', 'aac_province_armed_x', 'aac_province_slot', 'aac_province_target',
             'aac_province_open', 'aac_province_view_id', FOCUS_VAR, LATCH_VAR, OUTBOX)

MAP_HASHES = {
    'game/map_data/definition.csv': '28A6793B3560145770A2A93C75CEC8A7D7A82CF2BF7C9A877D076CA65FC65101',
    'game/map_data/provinces.png': 'F67B80DBC535D80925BF4601059529E4E8E7485FDC2DB46D71928E65897DEA10',
    'game/map_data/default.map': 'BD13123017E53EA9A1CB7E4D8FE3279DBE02B4415BA4CAFEE1730CC4D91CE2B1',
    'game/map_data/adjacencies.csv': '4CBD78E0B518384BC7DAC55F5C6F7329D606E43D38BB5EAEFD76D4FDEB13232E',
    'game/common/landed_titles/00_landed_titles.txt': '898418B5270583D226191764B2E4B872C0F017A99EAB5ED0655E377D708EEE53',
    'game/common/landed_titles/01_japan.txt': '770D6913716D44F2EF25F336A32C1616DF1EDE5F71946BD17EAE9C1CA104DB39',
    'game/common/landed_titles/02_china.txt': '6D31002969B3D12D0FCDF09A1E7EB163CBD9E6DCD4B660ACC588698581859BA1',
    'game/common/landed_titles/03_seasia.txt': '1715DEC12CF4835D2EFC328A7C7BA26E237DA80547EEC41CE9EDE63F0B66034C',
    'game/common/landed_titles/05_goryeo.txt': 'C6C1D46941B22F00E0DAEE33ABACD3E3ED3C5BFA85C07D809E0CA38D2FF74F57',
    'game/common/landed_titles/06_philippines.txt': '334AE828CCFD93F5D310F668C93995028021C5BEBD0CECD1683E8D1721E8B855',
}


@dataclass(frozen=True)
class Neighbor:
    kind: str          # 'land', 'strait' o 'sea'
    key: str           # clave del condado o de la zona marina
    barony: str        # baronía capital por defecto del condado; vacía en el mar
    direction: str     # rumbo de 45° desde el centroide del condado actual
    angle: float       # grados en sentido horario desde el norte

    @property
    def selectable(self) -> bool:
        return self.kind != 'sea'


@dataclass(frozen=True)
class ProvinceMap:
    counties: dict[str, str]                 # condado -> baronía capital por defecto
    neighbors: dict[str, tuple[Neighbor, ...]]
    # 0.4: centro de cada condado en píxeles de provinces.png (y crece hacia el sur). La
    # compañera calcula con él el rumbo de los vecinos del señorío (menú AACNB1).
    centers: dict[str, tuple[float, float]]
    # 0.7.5: centro de cada provincia (baronía o zona de mar) por su ID, con su condado (vacío en el mar). La
    # compañera orienta con él la ubicación de un personaje en F1 desde tu capital (AACLOC).
    provinces: dict[int, tuple[int, int, str]] = field(default_factory=dict)


def verify(game: Path) -> dict[str, str]:
    for relative, expected in MAP_HASHES.items():
        if hashlib.sha256((game / relative).read_bytes()).hexdigest().upper() != expected:
            raise ValueError(f'Contrato del mapa modificado: {relative}')
    return dict(MAP_HASHES)


def direction(angle: float) -> str:
    return DIRECTIONS[int(((angle + 22.5) % 360) // 45)]


def _titles(game: Path) -> tuple[dict[int, str], dict[str, str]]:
    """Provincia -> condado y condado -> primera baronía, en el orden de landed_titles."""
    province_county: dict[int, str] = {}
    capitals: dict[str, str] = {}
    for relative in MAP_HASHES:
        if '/landed_titles/' not in relative:
            continue
        text = (game / relative).read_text(encoding='utf-8-sig')
        text = re.sub(r'#[^\n]*', '', text)
        county = barony = None
        for match in re.finditer(r'\b([cb]_[\w-]+)\s*=\s*\{|\bprovince\s*=\s*(\d+)', text):
            if match.group(1):
                if match.group(1).startswith('c_'):
                    county, barony = match.group(1), None
                else:
                    barony = match.group(1)
            elif county and barony:
                province_county[int(match.group(2))] = county
                capitals.setdefault(county, barony)
    return province_county, capitals


def _seas(game: Path) -> set[int]:
    seas: set[int] = set()
    source = (game / 'game/map_data/default.map').read_text(encoding='latin-1')
    for kind, values in re.findall(r'^\s*sea_zones\s*=\s*(RANGE|LIST)\s*\{([^}]*)\}', source, re.MULTILINE):
        numbers = [int(v) for v in values.split()]
        seas.update(range(numbers[0], numbers[1] + 1) if kind == 'RANGE' else numbers)
    return seas


def _sea_keys(game: Path) -> dict[int, str]:
    keys: dict[int, str] = {}
    for line in (game / 'game/map_data/definition.csv').read_text(encoding='latin-1').splitlines():
        fields = line.split(';')
        if len(fields) > 4 and fields[0].isdigit():
            keys[int(fields[0])] = fields[4]
    return keys


CACHE = Path(__file__).resolve().parents[1] / 'out/cache'
# Cambiar al modificar el cálculo de vecinas o de hashes: invalida la caché en disco.
CACHE_VERSION = 'province-map-3'


def _cached(name: str, fingerprint: str, compute):
    """Caché en disco por huella de entradas; un archivo dañado se recalcula."""
    digest = hashlib.sha256(f'{CACHE_VERSION}|{fingerprint}'.encode()).hexdigest()[:16]
    path = CACHE / f'{name}-{digest}.pickle'
    try:
        return pickle.loads(path.read_bytes())
    except (OSError, pickle.PickleError, EOFError, AttributeError):
        pass
    value = compute()
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_bytes(pickle.dumps(value))
        temporary.replace(path)
    except OSError:
        pass
    return value


def load_map(game: Path) -> ProvinceMap:
    verify(game)
    return _cached('map', str(Path(game).resolve()) + '|' + '|'.join(MAP_HASHES.values()), lambda: _compute_map(game))


def _compute_map(game: Path) -> ProvinceMap:
    import numpy as np
    from PIL import Image

    verify(game)
    Image.MAX_IMAGE_PIXELS = None
    pixels = np.asarray(Image.open(game / 'game/map_data/provinces.png').convert('RGB')).astype(np.uint32)
    codes = (pixels[..., 0] << 16) | (pixels[..., 1] << 8) | pixels[..., 2]
    color_province: dict[int, int] = {}
    for line in (game / 'game/map_data/definition.csv').read_text(encoding='latin-1').splitlines():
        fields = line.split(';')
        if len(fields) > 4 and fields[0].isdigit() and fields[0] != '0':
            color_province[(int(fields[1]) << 16) | (int(fields[2]) << 8) | int(fields[3])] = int(fields[0])
    height, width = codes.shape
    colors, inverse = np.unique(codes.ravel(), return_inverse=True)
    count = np.bincount(inverse)
    rows, columns = np.divmod(np.arange(codes.size), width)
    sum_x, sum_y = np.bincount(inverse, weights=columns), np.bincount(inverse, weights=rows)
    centroid: dict[int, tuple[float, float, float]] = {}
    for index, color in enumerate(colors):
        province = color_province.get(int(color))
        if province is not None:
            centroid[province] = (sum_x[index], sum_y[index], float(count[index]))
    pairs: set[tuple[int, int]] = set()
    for a, b in ((codes[:, :-1], codes[:, 1:]), (codes[:-1, :], codes[1:, :])):
        differ = a != b
        left, right = a[differ], b[differ]
        for x, y in np.unique(np.stack([np.minimum(left, right), np.maximum(left, right)], 1), axis=0):
            p, q = color_province.get(int(x)), color_province.get(int(y))
            if p is not None and q is not None:
                pairs.add((p, q))
    province_county, capitals = _titles(game)
    seas = _seas(game)
    sea_keys = _sea_keys(game)
    links: dict[str, dict[str, str]] = {}

    def link(county: str, key: str, kind: str) -> None:
        # Tierra prevalece sobre estrecho si ambos existen.
        current = links.setdefault(county, {}).get(key)
        if current is None or (current == 'strait' and kind == 'land'):
            links[county][key] = kind

    for p, q in pairs:
        a, b = province_county.get(p), province_county.get(q)
        if a and b and a != b:
            link(a, b, 'land')
            link(b, a, 'land')
        for land, water in ((p, q), (q, p)):
            if water in seas and province_county.get(land):
                link(province_county[land], f'sea:{water}', 'sea')
    for line in (game / 'game/map_data/adjacencies.csv').read_text(encoding='latin-1').splitlines():
        fields = line.split(';')
        if len(fields) > 3 and fields[0].isdigit() and fields[1].isdigit():
            a, b = province_county.get(int(fields[0])), province_county.get(int(fields[1]))
            if a and b and a != b:
                kind = 'strait' if fields[2] == 'sea' else 'land'
                link(a, b, kind)
                link(b, a, kind)

    county_points: dict[str, list[tuple[float, float, float]]] = {}
    for province, county in province_county.items():
        if province in centroid:
            county_points.setdefault(county, []).append(centroid[province])

    def center(points: list[tuple[float, float, float]]) -> tuple[float, float]:
        weight = sum(p[2] for p in points)
        return sum(p[0] for p in points) / weight, sum(p[1] for p in points) / weight

    centers = {county: center(points) for county, points in county_points.items()}
    for sea in seas:
        if sea in centroid:
            x, y, n = centroid[sea]
            centers[f'sea:{sea}'] = (x / n, y / n)
    neighbors: dict[str, tuple[Neighbor, ...]] = {}
    for county, targets in links.items():
        if county not in centers or county not in capitals:
            continue
        x0, y0 = centers[county]
        result = []
        for key, kind in targets.items():
            if key not in centers:
                continue
            x, y = centers[key]
            # La imagen crece hacia el sur: el norte es y decreciente.
            angle = math.degrees(math.atan2(x - x0, y0 - y)) % 360
            name = sea_keys.get(int(key[4:]), key) if kind == 'sea' else key
            result.append(Neighbor(kind, name, '' if kind == 'sea' else capitals.get(key, ''), direction(angle), angle))
        neighbors[county] = tuple(sorted(result, key=lambda n: (n.angle, n.key)))
    provinces = {province: (round(x / n), round(y / n), province_county.get(province, ''))
                 for province, (x, y, n) in centroid.items() if province in province_county or province in seas}
    return ProvinceMap(dict(capitals), neighbors, {c: centers[c] for c in capitals if c in centers}, provinces)


def murmur3(key: str, seed: int = 0) -> int:
    """MurmurHash3 x86 de 32 bits con signo: el hash de las claves de localización.

    Identificado con las colisiones reales de la prueba 0.2.6 (pdx_localize.cpp:267).
    """
    data = key.encode('utf-8')
    c1, c2, mask = 0xcc9e2d51, 0x1b873593, 0xffffffff
    h = seed
    whole = len(data) // 4 * 4
    for i in range(0, whole, 4):
        k = (int.from_bytes(data[i:i + 4], 'little') * c1) & mask
        k = ((k << 15) | (k >> 17)) & mask
        h ^= (k * c2) & mask
        h = ((h << 13) | (h >> 19)) & mask
        h = (h * 5 + 0xe6546b64) & mask
    if len(data) > whole:
        k = (int.from_bytes(data[whole:], 'little') * c1) & mask
        k = ((k << 15) | (k >> 17)) & mask
        h ^= (k * c2) & mask
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85ebca6b) & mask
    h ^= h >> 13
    h = (h * 0xc2b2ae35) & mask
    h ^= h >> 16
    return h - (1 << 32) if h >> 31 else h


def game_localization_hashes(game: Path) -> set[int]:
    files = sorted((game / 'game/localization').rglob('*.yml'))
    fingerprint = '|'.join(f'{f.relative_to(game).as_posix()}:{f.stat().st_size}:{f.stat().st_mtime_ns}' for f in files)
    return _cached('lochash', fingerprint, lambda: _compute_localization_hashes(game))


def _compute_localization_hashes(game: Path) -> set[int]:
    keys: set[str] = set()
    pattern = re.compile(r'^[ \t]*([^\s:#"]+):\d*[ \t]*"', re.MULTILINE)
    for path in (game / 'game/localization').rglob('*.yml'):
        keys.update(pattern.findall(path.read_text(encoding='utf-8-sig', errors='replace')))
    return {murmur3(key) for key in keys}


SLOTS = tuple(range(1, 11))   # Ctrl+Mayús+1…9 y 0 (casilla 10)
FIELDS = ('target', 'barony', 'direction')


def slot_key(slot: int) -> str:
    return '0' if slot == 10 else str(slot)


def custom_name(field: str, slot: int) -> str:
    return f'AAC_PROVINCE_{field.upper()}_{slot}'


def slot_value(county: str, neighbor: Neighbor, field: str) -> str:
    """Valor técnico de una casilla. El mar no tiene baronía."""
    if field == 'target':
        return neighbor.key
    if field == 'barony':
        return neighbor.barony if neighbor.selectable and neighbor.barony else 'none'
    suffix = {'strait': ':mar', 'sea': ':sea'}.get(neighbor.kind, '')
    return neighbor.direction + suffix


def slot_neighbor(data: ProvinceMap, county: str, slot: int) -> Neighbor | None:
    neighbors = data.neighbors[county]
    return neighbors[slot - 1] if slot <= len(neighbors) else None


def values(data: ProvinceMap) -> set[str]:
    result = {'none'} | {d + s for d in DIRECTIONS for s in ('', ':mar', ':sea')}
    for county, neighbors in data.neighbors.items():
        result.add(county)
        for neighbor in neighbors[:len(SLOTS)]:
            result.update(slot_value(county, neighbor, f) for f in FIELDS)
    return result


def assign_keys(data: ProvinceMap, taken: set[int]) -> dict[str, str]:
    """Una clave por valor distinto, sin repetir el hash de otra del juego ni del mod."""
    used = set(taken)
    result: dict[str, str] = {}
    for value in sorted(values(data)):
        base = 'aac_pv_' + re.sub(r'[^\w]', '_', value)
        key, salt = base, 0
        while murmur3(key) in used:
            salt += 1
            key = f'{base}_{salt}'
        used.add(murmur3(key))
        result[value] = key
    return result


def customizable_localization(data: ProvinceMap, keys: dict[str, str]) -> str:
    """Una entrada por condado con vecina en la casilla; el último texto es el respaldo.

    Sin vecina en la casilla, el destino es el propio condado (clave válida para
    GetTitleByKey, que no cortocircuita) y la baronía 'none' impide abrir.
    """
    sections = []
    for slot in SLOTS:
        for field in FIELDS:
            entries = []
            for county in sorted(data.neighbors):
                neighbor = slot_neighbor(data, county, slot)
                if neighbor is None:
                    continue
                entries.append(f'\ttext = {{ trigger = {{ county = {{ this = title:{county} }} }} '
                               f'localization_key = {keys[slot_value(county, neighbor, field)]} }}')
            entries.append(f'\ttext = {{ localization_key = {keys["none"]} }}')
            sections.append(f'{custom_name(field, slot)} = {{\n\ttype = province\n\trandom_valid = no\n'
                            + '\n'.join(entries) + '\n}')
    return '\n\n'.join(sections) + '\n'


def localization(data: ProvinceMap, language: str, keys: dict[str, str]) -> str:
    # Valores técnicos independientes del idioma; la compañera traduce el rumbo.
    return '\n'.join([f'l_{language}:'] + [f' {key}:0 "{value}"' for value, key in sorted(keys.items())]) + '\n'


def localization_outputs() -> list[str]:
    return [f'localization/{language}/aac_province_l_{language}.yml' for language in LANGUAGES]


def write_data(game: Path, output: Path) -> ProvinceMap:
    import neighbors_sheet as neighbors
    import station_probe as station
    data = load_map(game)
    taken = game_localization_hashes(game)
    keys = assign_keys(data, taken)
    # 0.4: el menú de vecinos del señorío comparte archivos (sin cambiar el inventario del
    # instalador); sus claves tampoco pueden repetir el hash de otra del juego o del mod.
    # 0.4.4: también la lista de baronías de la sonda de acantonamiento.
    used = taken | {murmur3(k) for k in keys.values()}
    extra = [murmur3(k) for k in (*neighbors.TEXTS, *station.TEXTS)]
    if len(set(extra)) != len(extra) or set(extra) & used:
        raise ValueError('Colisión de hash en las claves de la sonda de vecinos o de acantonamiento.')
    # 0.7.12: las filas del navegador geográfico del vestíbulo (geography_table), en los mismos
    # archivos; antes eran 146.698 sentencias de interfaz y unos 4,2 GB de memoria de CK3.
    from geography_inventory import load_geography
    from geography_table import entries as geography_entries
    geography = geography_entries(load_geography(game), used | set(extra))
    geography_lines = [f' {key}:0 "{value}"' for key, value in geography.items()]
    target = output / CUSTOM_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(customizable_localization(data, keys) + '\n' + neighbors.customizable_localization() + '\n'
                      + station.customizable_localization(), encoding='utf-8-sig')
    for relative, language in zip(localization_outputs(), LANGUAGES):
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(localization(data, language, keys)
                        + '\n'.join([*neighbors.localization_lines(), *station.localization_lines(),
                                     *geography_lines]) + '\n',
                        encoding='utf-8-sig')
    return data


def custom(province: str, field: str, slot: int) -> str:
    return f"{province}.Custom('{custom_name(field, slot)}')"


def neighbor_fields(province: str, slot: int | None) -> tuple[str, str, str, str, str, str]:
    """Casilla, destino, baronía, rumbo, nombre y gobernante; sin casilla, campos vacíos."""
    if slot is None:
        return "'-'", "'none'", "'none'", "'none'", "''", "''"
    target, direction = custom(province, 'target', slot), custom(province, 'direction', slot)
    own = f'{province}.GetCounty.GetTitle.GetKey'
    sea = _any([f"EqualTo_string({direction}, '{d}:sea')" for d in DIRECTIONS])
    # Select_CString no cortocircuita: GetTitleByKey y Localize reciben siempre claves válidas.
    county = f"GetTitleByKey(Select_CString({sea}, {own}, Select_CString(EqualTo_string({target}, 'none'), {own}, {target})))"
    name = f"Select_CString({sea}, Localize({target}), Select_CString(EqualTo_string({direction}, 'none'), '', {county}.GetNameNoTooltip))"
    # 0.4: gobernante del condado vecino (como Alt+X). En el mar y sin vecina el título es el
    # propio condado (respaldo válido) y la compañera no lo dice.
    holder = f'{county}.GetHolder.GetUINameNoTooltip'
    return f"'{slot_key(slot)}'", target, custom(province, 'barony', slot), direction, name, holder


def _any(conditions: list[str]) -> str:
    result = conditions[-1]
    for condition in reversed(conditions[:-1]):
        result = f'Or({condition}, {result})'
    return result


def wire(session: str, source: str, province: str, slot: int | None = None) -> str:
    county = f'{province}.GetCounty'
    slot_text, target, barony, direction, name, holder = neighbor_fields(province, slot)
    return join([f"'help help AACP1|{session}|'", get('aac_province_generation'), "'|'",
        get('aac_province_revision'), "'|'", get('aac_province_request'), f"'|{source}|'",
        f'UIntToString({province}.GetID)', "'|'", f'{county}.GetTitle.GetKey', "'|'",
        slot_text, "'|'", target, "'|'", barony, "'|'", direction,
        "'|AAC_NAME|'", f'{county}.GetTitle.GetNameNoTooltip',
        "'|AAC_CULTURE|'", f'{county}.GetCulture.GetNameNoTooltip',
        "'|AAC_FAITH|'", f'{county}.GetFaith.GetNameNoTooltip',
        "'|AAC_HOLDER|'", f'{county}.GetTitle.GetHolder.GetUINameNoTooltip',
        "'|AAC_NEIGHBOR|'", name,
        "'|AAC_NEIGHBOR_HOLDER|'", holder,
        "'|AAC_END|'"])


def _stamp() -> str:
    gen, rev = get('aac_province_generation'), get('aac_province_revision')
    rollover = "GetVariableSystem.HasValue('aac_province_revision', '" + 'r' * 1024 + "')"
    return '\n'.join((
        set_value('aac_province_generation', f"Select_CString(EqualTo_string({gen}, ''), 'g', Select_CString({rollover}, Concatenate({gen}, 'g'), {gen}))"),
        set_value('aac_province_revision', f"Select_CString({rollover}, 'r', Concatenate({rev}, 'r'))")))


def producer(session: str, name: str, source: str, province: str, visible: str,
             requests: tuple[str, str] = ('query', 'view')) -> str:
    """Condado enfocado (Alt+X, Inicio o vista nueva); solo el emisor único llama a consola."""
    request = get('aac_province_request')
    statements = '\n'.join((_stamp(), set_value(OUTBOX, wire(session, source, province)),
                            set_value('aac_province_request', "''")))
    return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({visible}, Or(EqualTo_string({request}, '{requests[0]}'), EqualTo_string({request}, '{requests[1]}'))))]"
            state = {{ name = _show duration = 0.01
                {statements}
            }}
        }}'''


def slot_producer(session: str, name: str, source: str, province: str, visible: str, slot: int) -> str:
    """Primera pulsación anuncia; la segunda abre si hay baronía y, si no, lo anuncia."""
    request = get('aac_province_request')
    pending = f"And(GetVariableSystem.HasValue('aac_province_slot', '{slot_key(slot)}'), Or(EqualTo_string({request}, 'neighbor'), EqualTo_string({request}, 'select')))"
    barony = custom(province, 'barony', slot)
    selectable = f"Not(EqualTo_string({barony}, 'none'))"
    choose = f"And(GetVariableSystem.HasValue('aac_province_request', 'select'), {selectable})"
    publish = "GetVariableSystem.HasValue('aac_province_publish', 'yes')"
    statements = '\n'.join((
        set_value('aac_province_publish', f"Select_CString({choose}, '', 'yes')"),
        set_value('aac_province_target', f'Select_CString({choose}, {barony}, {get("aac_province_target")})'),
        set_value('aac_province_open', f"Select_CString({choose}, 'yes', {get('aac_province_open')})"),
        set_value('aac_province_generation', f"Select_CString({publish}, {_stamp_value('generation')}, {get('aac_province_generation')})"),
        set_value('aac_province_revision', f"Select_CString({publish}, {_stamp_value('revision')}, {get('aac_province_revision')})"),
        set_value(OUTBOX, f'Select_CString({publish}, {wire(session, source, province, slot)}, {get(OUTBOX)})'),
        set_value('aac_province_request', "''")))
    return f'''widget = {{ name = {name}_{slot_key(slot)} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({visible}, {pending}))]"
            state = {{ name = _show duration = 0.01
                {statements}
            }}
        }}'''


def _stamp_value(field: str) -> str:
    gen, rev = get('aac_province_generation'), get('aac_province_revision')
    rollover = "GetVariableSystem.HasValue('aac_province_revision', '" + 'r' * 1024 + "')"
    if field == 'generation':
        return f"Select_CString(EqualTo_string({gen}, ''), 'g', Select_CString({rollover}, Concatenate({gen}, 'g'), {gen}))"
    return f"Select_CString({rollover}, 'r', Concatenate({rev}, 'r'))"


def tick(name: str, statements: str) -> str:
    # _show reanuda el ciclo al volver a la partida (su visible propio se apaga en el menú).
    return f'''state = {{ name = {name}_wait trigger_on_create = yes duration = 0.05 next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = {name}_step duration = 0.01 next = {name}_wait {statements} }}'''


def slot_button(slot: int) -> str:
    key = slot_key(slot)
    armed = f"GetVariableSystem.HasValue('aac_province_armed', '{key}')"
    # Misma casilla armada: seleccionar. Otra casilla: anunciar y armar esa.
    actions = '\n'.join((
        set_value('aac_province_request', f"Select_CString({armed}, 'select', 'neighbor')", 'onclick'),
        set_value('aac_province_slot', f"'{key}'", 'onclick'),
        set_value('aac_province_armed', f"Select_CString({armed}, '', '{key}')", 'onclick')))
    return f'''button = {{ name = aac_province_slot_{key} size = {{ 1 1 }} alpha = 0
            shortcut = _ctrl_shift_{key} enabled = "[{SLOT_GATE}]" {actions}
        }}'''


def hud_widgets(session: str) -> str:
    target = get('aac_province_target')
    # 0.5.2: Alt+X otra vez sin soltar Alt, con la vista cerrada, abre la vista de la capital (la hoja de
    # condado la lee); con la vista abierta repite la lectura.
    again = f"And(GetVariableSystem.HasValue('aac_province_armed_x', 'yes'), Not({VIEW_OPEN}))"
    home = '\n'.join((
        # Inicio: la cámara va a la capital, el foco de Alt+X y de las vecinas vuelve a ella y se anuncia. La vista
        # abierta no se cierra. Se cede el atajo nativo go_to_capital (adapt_native_home).
        f'onclick = "[{CAPITAL}.PanCameraTo]"',
        set_value(FOCUS_VAR, "''", 'onclick'),
        set_value('aac_province_request', "'home'", 'onclick'),
        set_value('aac_province_armed', "''", 'onclick')))
    query = '\n'.join((
        set_value('aac_province_request', f"Select_CString({again}, 'open_capital', 'query')", 'onclick'),
        set_value('aac_province_armed_x', "'yes'", 'onclick'),
        set_value('aac_province_armed', "''", 'onclick')))
    # Soltar Ctrl o Mayús desarma la casilla; cerrar la vista permite volver a anunciarla.
    released = '\n'.join((
        set_value('aac_province_armed', f"Select_CString(And(IsCtrlDown, IsShiftDown), {get('aac_province_armed')}, '')"),
        set_value('aac_province_armed_x', f"Select_CString(IsAltDown, {get('aac_province_armed_x')}, '')"),
        set_value('aac_province_view_id', f"Select_CString({VIEW_OPEN}, {get('aac_province_view_id')}, '')"),
        set_value(LATCH_VAR, f"Select_CString({VIEW_OPEN}, {get(LATCH_VAR)}, '')")))
    capital_opener = f'''widget = {{ name = aac_province_capital_opener size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({READING}, GetVariableSystem.HasValue('aac_province_request', 'open_capital')))]"
            state = {{ name = _show duration = 0.01
                on_finish = "[OpenGameViewData('holding_view', {FOCUS}.Self)]"
                {set_value('aac_province_request', "''")}
            }}
        }}'''
    opener = f'''widget = {{ name = aac_province_opener size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({READING}, And(GetVariableSystem.HasValue('aac_province_open', 'yes'), Not(EqualTo_string({target}, '')))))]"
            state = {{ name = _show duration = 0.01
                on_finish = "[OpenGameViewData('holding_view', GetTitleByKey({target}).GetProvince.Self)]"
                on_finish = "[GetTitleByKey({target}).GetProvince.PanCameraTo]"
                {set_value(FOCUS_VAR, target)}
                {set_value('aac_province_open', "''")}
                {set_value('aac_province_target', "''")}
            }}
        }}'''
    # 0.7.5: Ctrl+Intro sobre la ubicación de F1 enfoca allí, cierra la ficha y pide «locate»: el anuncio espera al foco
    # Campaña para no perderse con la ficha cerrándose.
    focus_gate = f"And({READING}, And(Not(IsPauseMenuShown), Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown)))))"
    return f'''widget = {{ name = aac_province_navigation size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_province_modifiers', released)}
        button = {{ name = aac_province_query size = {{ 1 1 }} alpha = 0
            shortcut = _alt_x enabled = "[{GATE}]" {query}
        }}
        button = {{ name = aac_province_home size = {{ 1 1 }} alpha = 0
            shortcut = _home enabled = "[And({ACTIVE}, {focus_gate})]" {home}
        }}
        {''.join(slot_button(slot) for slot in SLOTS)}
        {producer(session, 'aac_province_focus', 'focus', FOCUS, ALWAYS, ('query', 'home'))}
        {producer(session, 'aac_province_locate', 'focus', FOCUS, CAMPAIGN, ('locate', 'locate'))}
        {''.join(slot_producer(session, 'aac_province_focus_slot', 'focus', FOCUS, ALWAYS, slot) for slot in SLOTS)}
        {opener}
        {capital_opener}
    }}'''


def view_widgets(session: str) -> str:
    current = f'UIntToString({VIEW}.GetID)'
    # 0.5.2: con la hoja de la vista de condado abierta (aac_co_open) la lee la hoja, no este anuncio.
    changed = (f"And({VIEW_OPEN}, And({CAMPAIGN}, And(Not(GetVariableSystem.HasValue('aac_co_open', 'yes')), "
               f"Not(EqualTo_string({current}, {get('aac_province_view_id')})))))")
    # 0.5.3: cuando la vista muestra otra provincia (selección, B/N nativos, Intro en F2…) el foco de Alt+X la sigue.
    # Solo al cambiar: Inicio vacía el foco sin que la vista abierta lo recupere. Las condiciones van dentro de las
    # sentencias porque el ciclo corre una vez al crearse el widget (0.4.1).
    shown = f"And({VIEW_OPEN}, Not(EqualTo_string({current}, {get(LATCH_VAR)})))"
    observe = '\n'.join((
        set_value(FOCUS_VAR, f"Select_CString({shown}, {VIEW}.GetTitle.GetKey, {get(FOCUS_VAR)})"),
        set_value(LATCH_VAR, f"Select_CString({VIEW_OPEN}, {current}, {get(LATCH_VAR)})"),
        set_value('aac_province_view_changed', f"Select_CString({changed}, 'yes', '')"),
        set_value('aac_province_request', f"Select_CString(And(GetVariableSystem.HasValue('aac_province_view_changed', 'yes'), EqualTo_string({get('aac_province_request')}, '')), 'view', {get('aac_province_request')})"),
        # 0.3.0: solo se da por anunciada con foco Campaña. Intro sobre una posesión
        # de Mi señorío (F2) abre la vista con el foco «realm»; al volver, se anuncia.
        set_value('aac_province_view_id', f"Select_CString(And({VIEW_OPEN}, {CAMPAIGN}), {current}, {get('aac_province_view_id')})")))
    return f'''widget = {{ name = aac_province_view size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_province_view', observe)}
        {producer(session, 'aac_province_view_publish', 'view', VIEW, VIEW_OPEN, ('view', 'view'))}
    }}'''


def adapt_hud(source: str, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'meta_info')
    # 0.5.3: Inicio lo recibe el mod en campaña (cámara, anuncio y foco de Alt+X); se cede el receptor nativo
    # go_to_capital (regla de cesión de atajos: se deshabilita el competidor con enabled).
    native = [b for b in tree.descendants() if any(p.key == 'shortcut' and p.value.strip('"') == 'go_to_capital' for p in b.properties)]
    if len(native) != 1 or native[0].get('enabled') is not None:
        raise ValueError('Receptor nativo de go_to_capital no reconocido.')
    ceded = [(p.start, p.start, f'enabled = "[Not(Or(And({ACTIVE}, {READING}), {campaign_sheets.filter_keys_gate()}))]"\n\t\t\t\t')
             for p in native[0].properties if p.key == 'shortcut']
    return apply_edits(source, ceded + [(root.closing, root.closing, '\n' + hud_widgets(session))])


def view_edits(source: str, session: str) -> list[tuple[int, int, str]]:
    """Ediciones de la lectura de provincias en la raíz holding_view (las aplica quien combina las adaptaciones)."""
    roots = [b for b in parse(source).children if b.kind == 'window' and b.get('name') == 'holding_view']
    if len(roots) != 1:
        raise ValueError('Ventana nativa holding_view no reconocida.')
    root = roots[0]
    show = [b for b in root.children if b.kind == 'state' and b.get('name') == '_show']
    if len(show) != 1 or "GetVariableSystem.Set( 'county_view_open', 'true' )" not in source[show[0].opening:show[0].closing]:
        raise ValueError('Marcador nativo county_view_open no reconocido.')
    return [(root.closing, root.closing, '\n' + view_widgets(session))]


def adapt_view(source: str, session: str) -> str:
    return apply_edits(source, view_edits(source, session))


def contract(data: ProvinceMap | None = None) -> dict[str, object]:
    result: dict[str, object] = dict(enabled=True, protocol='AACP1', level='county',
        shortcuts={'query': 'Alt+X', 'home': 'Inicio', 'slots': 'Ctrl+Mayús+1…9 y 0; dos veces sin soltar Ctrl+Mayús selecciona'},
        slots=len(SLOTS), focus='campaign', native_view='holding_view', fallback='GetPlayer.GetCapitalLocation',
        neighbors='generated-from-map-files', order='clockwise-from-north', seas='listed-not-selectable',
        script_effects=False, localization_hash='murmur3-x86-32', neighbor_holder=True,
        persistent_focus=True, camera_on_select=True)
    if data is not None:
        result.update(counties=len(data.neighbors),
                      beyond_slots=sum(len(n) > len(SLOTS) for n in data.neighbors.values()))
    return result
