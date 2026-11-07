"""Proyección viva: ducados con titular y condados de ducados vacantes al final."""
from __future__ import annotations

from dataclasses import dataclass

from geography_inventory import Entry, Geography, Menu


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

