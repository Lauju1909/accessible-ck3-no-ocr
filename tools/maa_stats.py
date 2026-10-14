"""Estadísticas de un tipo de hombres de armas para Mayús+V (0.4.4).

Las de la vista nativa (vbox_maa_stats_numbers_base): MenAtArmsType.GetStat(personaje,
provincia, título, estadística) con los nombres del juego (Daño, Dureza, Persecución,
Pantalla; el asedio solo si lo tiene). En la vista de tipos la provincia y el título son
nulos (GetNullProvince, GetNullLandedTitle); en la de un regimiento, su acantonamiento y su
título (vbox_maa_active_regiment_stats_numbers).
"""
from __future__ import annotations

from gui_expr import decimal, whole
from shortcut_diagnostics import join

LABELS = (('damage', 'Daño'), ('toughness', 'Dureza'), ('pursuit', 'Persecución'), ('screen', 'Pantalla'))


def stats(maa: str, province: str, title: str) -> str:
    """«Tipo: Infantería pesada. Daño 40, Dureza 27, …. Contrarresta: …. Tamaño regimiento: 100. Mantenimiento sin reclutar: …»."""
    stat = lambda key: f"{maa}.GetStat(GetPlayer, {province}, {title}, '{key}')"
    parts = ["'Tipo: '", f'{maa}.GetBaseTypeName', "'. '"]
    for index, (key, label) in enumerate(LABELS):
        parts += [f"'{label} '" if index == 0 else f"', {label} '", whole(stat(key))]
    siege = stat('siege_value')
    parts += [f"Select_CString(GreaterThan_CFixedPoint({siege}, '(CFixedPoint)0'), Concatenate(', Asedio ', {decimal(siege)}), '')",
              "'. Contrarresta: '", f'{maa}.GetCountersString',
              # Run 88c65d4c: las dos cadenas del juego traen su nombre («Tamaño regimiento: 100»,
              # «Mantenimiento sin reclutar: …»); con el nuestro delante se oía repetido.
              "'. '", f'{maa}.GetStackSizeString',
              "'. '", f'{maa}.GetFullStrengthMaintenanceCostForPlayerString', "'. '", f'{maa}.GetFlavorString']
    return join(parts)
