"""Filtros y botones de habilidades de CharacterSelectionList, reutilizables (0.5.9).

SortBySkill y RevertSortOrder ordenan. Cada opción de filtro usa su propio
OnClick e IsSelected (contratos data_types), sin invocar el evento del desplegable.
"""
from __future__ import annotations

from sheet_engine import Act, NestedRows, Scalar
from shortcut_diagnostics import get, join


def sorting(model: str) -> tuple[Scalar, ...]:
    rows = [Scalar('sort_reverse', "'Invertir orden. Intro'", context=model,
                   action=Act('CharacterSelectionList.RevertSortOrder'))]
    for i, key in enumerate(('diplomacy', 'martial', 'stewardship', 'intrigue', 'learning')):
        rows.append(Scalar('sort_' + key,
                           join(["'Ordenar por '", f"Localize('game_concept_{key}')",
                                 f"Select_CString(CharacterSelectionList.IsSortingBySkill('(int32){i}'), ', activo', '')"]),
                           context=model, action=Act(f"CharacterSelectionList.SortBySkill('(int32){i}')")))
    return tuple(rows)


RESET = Act('CharacterSelectionList.OnResetFilters', said="'Filtros restablecidos.'")


def reset_filters(model: str) -> Scalar:
    return Scalar('reset_filters',
                  join(["Localize('CHARACTER_RESET_FILTERS')", "'. Restablecer filtros. Intro. También X'"]),
                  context=model, action=RESET)


def reset_key(model: str) -> tuple[str, Act]:
    """X restablece los filtros desde cualquier elemento de la categoría (0.6.10)."""
    return model, RESET


def open_variable(prefix: str) -> str:
    return f'{prefix}filter_open'


def filters(model: str, keys: tuple[str, ...], prefix: str) -> tuple[NestedRows, ...]:
    """Una fila por filtro con su valor («Cultura: francesa»); Intro despliega sus opciones (0.6.10).

    Solo hay un filtro desplegado a la vez (variable <prefix>filter_open). Al elegir una opción se pliega,
    el cursor vuelve a la fila del filtro y se anuncia «Cultura: francesa»: el valor del espejo del padre se
    actualiza un pulso después del callback nativo, por eso el aviso usa el nombre de la opción pulsada.
    """
    opened = open_variable(prefix)
    result = []
    for key in keys:
        row = f'filter_{key}/0'
        marked = f"GetVariableSystem.HasValue('{opened}', '{key}')"
        said = join(['CharacterListFilter.GetName', "': '", 'CharacterListFilterOption.GetName'])
        signature = join([get('aac_generation'), "'/'", f"'{row}'", "'/'", get(prefix + 'detail')])
        back = (f"GetVariableSystem.Set('{opened}', '')", f"GetVariableSystem.Set('{prefix}cursor', '{row}')",
                f"GetVariableSystem.Set('{prefix}sig', {signature})")
        result.append(NestedRows(
            'filter_' + key, "GetNullCharacterDataModel('(int32)1')",
            'CharacterListFilter.GetName', 'CharacterListFilter.GetOptions',
            join(['CharacterListFilterOption.GetName',
                  "Select_CString(CharacterListFilterOption.IsSelected, ', seleccionado', '')"]),
            context=(model, f"CharacterSelectionList.GetFilter('{key}')"),
            child_detail='CharacterListFilterOption.GetDescription',
            child_action=Act('CharacterListFilterOption.OnClick', enabled='Not(CharacterListFilterOption.IsSelected)',
                             reason="'Ya está seleccionado.'", said=said, then=back),
            numbered=False, expanded=marked,
            toggle=f"GetVariableSystem.Set('{opened}', Select_CString({marked}, '', '{key}'))",
            current=('CharacterListFilterOption.IsSelected', 'CharacterListFilterOption.GetName'),
        ))
    return tuple(result)
