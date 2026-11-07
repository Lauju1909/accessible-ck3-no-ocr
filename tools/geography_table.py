"""Filas del navegador geográfico en localización (0.7.12).

Hasta 0.7.11 cada uno de los 1.290 menús tenía su propio estado de carga con una
sentencia por dato: 146.698 sentencias y unos 4,2 GB de memoria de CK3 durante toda
la sesión (docs/memoria-vestibulo-0.7.12.md). Ahora los datos fijos de cada fila
(clave, tipo, hijo y origen) son claves de localización y un único cargador
genérico (`geography_gui.loaders`) los lee con `Localize` y calcula lo vivo.

Claves (valores técnicos, iguales en todos los idiomas):

- `aac_gs_<menú>`: sal del menú. Las claves del menú son `aac_g<sal>_<menú>_…`;
  la sal evita que alguna repita el hash de una clave del juego o del mod.
- `aac_g<sal>_<menú>_n`: número de filas candidatas.
- `aac_g<sal>_<menú>_<i>_k|t|c|o`: clave, tipo, menú hijo y ducado de origen de la
  fila i (desde 1). Sin hijo u origen, `-`: ningún valor está vacío.
- `aac_g_void_*`, `aac_g_vm_n`, `aac_gs_void`: respaldo válido. `Select_CString`
  no cortocircuita y `Localize` nunca recibe una clave inexistente.
- `aac_g_next_<k>`, `aac_g_up_<k>`, `aac_g_dn_<k>`, `aac_g_pu_<k>`, `aac_g_pd_<k>`:
  sucesor y saltos de una posición; VariableSystem guarda cadenas.
"""
from __future__ import annotations

from geography_inventory import Geography
from geography_projection import candidates
from province_navigation import murmur3

SALTS = 'abcdefghijklmnopqrstuvwxyz'
FIELDS = ('k', 't', 'c', 'o')
EMPTY = '-'
PAGE = 20


def fallback_county(geography: Geography) -> str:
    county = next((key for key in geography.titles if key.startswith('c_')), None)
    if county is None:
        raise ValueError('No hay títulos de condado para enlazar el contexto geográfico.')
    return county


def slots(geography: Geography) -> int:
    """Filas que el cargador desenrolla: las del menú más largo."""
    return max([len(candidates(geography, menu)) for menu in geography.menus.values()] + [1])


def _menu_keys(menu: str, salt: str, rows: int) -> list[str]:
    prefix = f'aac_g{salt}_{menu}_'
    return [prefix + 'n'] + [f'{prefix}{i}_{f}' for i in range(1, rows + 1) for f in FIELDS]


def entries(geography: Geography, taken: set[int]) -> dict[str, str]:
    """Clave → valor. Falla si una clave fija repite un hash; cada menú elige su sal."""
    county = fallback_county(geography)
    top = slots(geography)
    fixed = {'aac_g_void_k': county, 'aac_g_void_t': 'county', 'aac_g_void_c': EMPTY,
             'aac_g_void_o': EMPTY, 'aac_g_vm_n': '0', 'aac_gs_void': SALTS[0]}
    for k in range(top + 1):
        fixed.update({f'aac_g_next_{k}': str(k + 1), f'aac_g_up_{k}': str(max(1, k - 1)),
                      f'aac_g_dn_{k}': str(min(top, k + 1)), f'aac_g_pu_{k}': str(max(1, k - PAGE)),
                      f'aac_g_pd_{k}': str(min(top, k + PAGE))})
    fixed.update({f'aac_gs_{menu}': SALTS[0] for menu in geography.menus})
    used = set(taken)
    for key in fixed:
        if murmur3(key) in used:
            raise ValueError(f'Colisión de hash en una clave fija de la geografía: {key}')
        used.add(murmur3(key))
    result = dict(fixed)
    for menu in geography.menus.values():
        rows = candidates(geography, menu)
        for salt in SALTS:
            keys = _menu_keys(menu.key, salt, len(rows))
            hashes = [murmur3(key) for key in keys]
            if len(set(hashes)) == len(hashes) and not set(hashes) & used:
                break
        else:
            raise ValueError(f'Ninguna sal evita las colisiones de hash del menú {menu.key}')
        used.update(hashes)
        result[f'aac_gs_{menu.key}'] = salt
        prefix = f'aac_g{salt}_{menu.key}_'
        result[prefix + 'n'] = str(len(rows))
        for i, row in enumerate(rows, 1):
            for field, value in zip(FIELDS, (row.entry.key, row.entry.kind, row.entry.child, row.origin)):
                result[f'{prefix}{i}_{field}'] = value or EMPTY
    return result
