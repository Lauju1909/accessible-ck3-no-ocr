"""Filtros y botones de habilidades de CharacterSelectionList, reutilizables (0.5.9).

SortBySkill y RevertSortOrder ordenan. Cada opción de filtro usa su propio
OnClick e IsSelected (contratos data_types), sin invocar el evento del desplegable.
"""
from __future__ import annotations

from sheet_engine import Act, NestedRows, Scalar
from shortcut_diagnostics import join


def sorting(model: str) -> tuple[Scalar, ...]:
    rows = [Scalar('sort_reverse', "'Invertir orden. Intro'", context=model,
                   action=Act('CharacterSelectionList.RevertSortOrder'))]
    for i, key in enumerate(('diplomacy', 'martial', 'stewardship', 'intrigue', 'learning')):
        rows.append(Scalar('sort_' + key,
                           join(["'Ordenar por '", f"Localize('game_concept_{key}')",
                                 f"Select_CString(CharacterSelectionList.IsSortingBySkill('(int32){i}'), ', activo', '')"]),
                           context=model, action=Act(f"CharacterSelectionList.SortBySkill('(int32){i}')")))
    return tuple(rows)


def reset_filters(model: str) -> Scalar:
    return Scalar('reset_filters',
                  join(["Localize('CHARACTER_RESET_FILTERS')", "'. Restablecer filtros. Intro'"]),
                  context=model, action=Act('CharacterSelectionList.OnResetFilters',
                                            said="'Restableciendo filtros.'"))


def filters(model: str, keys: tuple[str, ...]) -> tuple[NestedRows, ...]:
    # El filtro es contexto del PADRE de las opciones, como en filter_item nativo.
    # Evita reenlazarlo dentro de cada opción y mezclar el índice del filtro con el de la opción.
    # Una fila por filtro; las opciones se recorren debajo, en su propio datamodel.
    return tuple(NestedRows(
        'filter_' + key, "GetNullCharacterDataModel('(int32)1')",
        'CharacterListFilter.GetName', 'CharacterListFilter.GetOptions',
        join(['CharacterListFilterOption.GetName',
              "Select_CString(CharacterListFilterOption.IsSelected, ', seleccionado', '')"]),
        context=(model, f"CharacterSelectionList.GetFilter('{key}')"),
        child_detail='CharacterListFilterOption.GetDescription',
        child_action=Act('CharacterListFilterOption.OnClick', enabled='Not(CharacterListFilterOption.IsSelected)',
                         reason="'Ya está seleccionado.'",
                         said=join(["'Seleccionado: '", 'CharacterListFilterOption.GetName'])),
        numbered=False,
    ) for key in keys)
