"""Proyección viva: ducados con titular y condados de ducados vacantes al final."""
from __future__ import annotations

from dataclasses import dataclass

from geography_inventory import Entry, Geography, Menu
from shortcut_diagnostics import get, set_value


@dataclass(frozen=True)
class Candidate:
    entry: Entry
    origin: str = ''
    condition: str = "'(bool)yes'"


def candidates(geography: Geography, menu: Menu) -> tuple[Candidate, ...]:
    rows: list[Candidate] = []
    counties: list[Candidate] = []
    for entry in menu.entries:
        if entry.kind != 'duchy':
            rows.append(Candidate(entry))
            continue
        vacant = f"And(GetTitleByKey('{entry.key}').IsValid, Not(GetTitleByKey('{entry.key}').HasHolder))"
        # Un título no disponible no equivale a un ducado vacante conocido.
        rows.append(Candidate(entry, condition=f'Not({vacant})'))
        for county in geography.menus[entry.child].entries:
            if county.kind != 'county':
                raise ValueError(f'Subdivisión de ducado inesperada: {entry.key}/{county.key}')
            counties.append(Candidate(county, entry.key, vacant))
    return tuple(rows + counties)


def load_rows(geography: Geography, menu: Menu) -> list[str]:
    """Construye enlaces/posiciones de una lista completa antes de publicarla.

    VariableSystem almacena cadenas: las tablas de sucesores evitan conversiones
    de texto a entero no documentadas. Los índices solo sirven para paginación.
    """
    rows = candidates(geography, menu)
    prefix = f'aac_geo_{menu.key}_'
    count, first, last = (prefix + name for name in ('count', 'first', 'last'))
    statements = [set_value(count, "'0'"), set_value(first, "''"), set_value(last, "''")]
    for index in range(len(rows) + 1):
        statements.extend((set_value(prefix + f'slot_{index}', "''"),
                           set_value(prefix + f'next_{index}', f"'{index + 1}'")))
        for name, delta in (('up', -1), ('down', 1), ('page_up', -20), ('page_down', 20)):
            statements.append(set_value(prefix + f'{name}_{index}', f"'{max(1, min(len(rows), index + delta))}'"))
    for row in rows:
        key = row.entry.identity
        present = get(prefix + key + '_present')
        statements.append(set_value(prefix + key + '_present', f"Select_CString({row.condition}, 'yes', '')"))
        allowed = f"EqualTo_string({present}, 'yes')"
        statements.append(set_value(count, f"Select_CString({allowed}, GetVariableSystem.Get(Concatenate('{prefix}next_', {get(count)})), {get(count)})"))
        slot = f"Concatenate('{prefix}slot_', {get(count)})"
        statements.append(f'on_finish = "[GetVariableSystem.Set({slot}, Select_CString({allowed}, \'{key}\', GetVariableSystem.Get({slot})))]"')
        statements.append(set_value(first, f"Select_CString(And({allowed}, EqualTo_string({get(first)}, '')), '{key}', {get(first)})"))
        statements.append(set_value(last, f"Select_CString({allowed}, '{key}', {get(last)})"))
        for field, value in dict(key=row.entry.key, kind=row.entry.kind, child=row.entry.child, origin=row.origin).items():
            statements.append(set_value(prefix + key + '_' + field, f"'{value}'"))
        statements.append(set_value(prefix + key + '_position', f"Select_CString({allowed}, {get(count)}, '')"))
    for row in rows:
        key = row.entry.identity
        for name in ('up', 'down', 'page_up', 'page_down'):
            position = get(prefix + key + '_position')
            target = f"GetVariableSystem.Get(Concatenate('{prefix}{name}_', {position}))"
            slot = f"GetVariableSystem.Get(Concatenate('{prefix}slot_', {target}))"
            statements.append(set_value(prefix + key + '_' + name, f"Select_CString(EqualTo_string({slot}, ''), {get(last)}, {slot})"))
    return statements
