"""Lectura de una lista de la GUI como un solo texto (0.5.12).

La GUI no tiene una función para unir los elementos de un modelo: solo se pueden recorrer con un
widget por elemento. Este módulo generaliza la técnica de `lobby_traits.py` (rasgos de personalidad
en el lobby, comprobada en el juego): un recorrido secuencial que concatena el texto de cada
elemento en variables, con un propietario que lo invalida al cambiar de objeto, un estado
(`loading`, `ready`, `error`) y un tiempo máximo.

Cada lector tiene un prefijo propio de variables. El recorrido solo corre con su `gate`: los
lectores de una hoja cuelgan del elemento enfocado (padre desplegado de una lista anidada), de modo
que no hay uno por candidato. Primer uso: rasgos y alianzas de los candidatos de matrimonio.

Restricciones (ver CLAUDE.md): los widgets corren su ciclo al crearse aunque no sean visibles, por
eso todo estado comprueba su propia condición dentro de las sentencias; la condición de
`row` y de `reset` no puede usar el índice del padre (dentro de cada elemento el índice es el del
elemento), y el propietario se escribe con tipos que el elemento no oculte.
"""
from __future__ import annotations

from dataclasses import dataclass

from gui_expr import YES
from shortcut_diagnostics import get, join, set_value

TIMEOUT_TICKS = 12


@dataclass(frozen=True)
class Column:
    """Un texto que se acumula: `text` se evalúa en el contexto de cada elemento."""
    name: str
    text: str
    separator: str = "', '"


def names(prefix: str, columns: tuple[Column, ...]) -> tuple[str, ...]:
    return tuple(f'{prefix}_{n}' for n in ('owner', 'index', 'state', 'elapsed', 'row_allowed', 'reset_allowed')) + \
        tuple(f'{prefix}_{c.name}' for c in columns)


def _state(prefix: str, value: str) -> str:
    return f"GetVariableSystem.HasValue('{prefix}_state', '{value}')"


def ready(prefix: str, owner: str) -> str:
    return f"And(EqualTo_string({get(prefix + '_owner')}, {owner}), {_state(prefix, 'ready')})"


def failed(prefix: str, owner: str) -> str:
    return f"And(EqualTo_string({get(prefix + '_owner')}, {owner}), {_state(prefix, 'error')})"


def settled(prefix: str, owner: str) -> str:
    """El lector terminó, bien o mal: ya se puede publicar lo que se acumuló."""
    return f'Or({ready(prefix, owner)}, {failed(prefix, owner)})'


def value(prefix: str, owner: str, column: str, empty: str, error: str) -> str:
    text = get(f'{prefix}_{column}')
    return (f"Select_CString({ready(prefix, owner)}, Select_CString(EqualTo_string({text}, ''), {empty}, {text}), "
            f"Select_CString({failed(prefix, owner)}, {error}, 'Cargando.'))")


def reader(prefix: str, model: str, owner: str, gate: str, columns: tuple[Column, ...], include: str = YES,
           item_context: str | None = None) -> str:
    """Widgets del lector: reinicio, un productor por elemento, cierre y reloj de tiempo máximo.

    `owner` identifica el objeto de la lista (texto); `gate` es cuándo debe leerse. `include` filtra
    elementos y `item_context` es un datacontext opcional por elemento (GetTraitForIndex…).
    """
    v = lambda n: f'{prefix}_{n}'  # noqa: E731
    same = f"EqualTo_string({get(v('owner'))}, {owner})"
    loading = f"And({gate}, And({same}, {_state(prefix, 'loading')}))"
    reset = f"And({gate}, Not({same}))"
    allowed = f"GetVariableSystem.HasValue('{v('reset_allowed')}', 'yes')"
    # El hijo puede nacer visible: _show no garantiza inicialización. Se captura la autorización antes
    # de escribir el propietario y se revalida en cada sentencia.
    init = set_value(v('reset_allowed'), f"Select_CString({reset}, 'yes', '')")
    resets = ((v('owner'), owner), *((v(c.name), "''") for c in columns), (v('index'), "'0'"), (v('state'), "'loading'"),
              (v('elapsed'), "''"))
    init += '\n' + '\n'.join(set_value(k, f"Select_CString({allowed}, {val}, {get(k)})") for k, val in resets)
    index = 'PdxGuiWidget.GetIndexInDataModel'
    row = f"And({loading}, EqualTo_string({get(v('index'))}, IntToString({index})))"
    row_allowed = f"GetVariableSystem.HasValue('{v('row_allowed')}', 'yes')"
    included = f'And({row_allowed}, {include})'
    statements = set_value(v('row_allowed'), f"Select_CString({row}, 'yes', '')")
    for column in columns:
        current = get(v(column.name))
        added = join([f"Select_CString(EqualTo_string({current}, ''), '', {column.separator})", column.text])
        statements += '\n' + set_value(v(column.name), f'Select_CString({included}, Concatenate({current}, {added}), {current})')
    statements += '\n' + set_value(v('index'), f"Select_CString({row_allowed}, IntToString(Add_int32({index}, '(int32)1')), {get(v('index'))})")
    complete = f"And({loading}, EqualTo_string({get(v('index'))}, IntToString(GetDataModelSize({model}))))"
    bound = f' datacontext = "[{item_context}]"' if item_context else ''
    return f'''state = {{ name = {prefix}_reset trigger_on_create = yes
        trigger_when = "[{reset}]" duration = 0.01 {init}
    }}
    widget = {{ name = {prefix}_rows size = {{ 1 1 }} alwaystransparent = yes datamodel = "[{model}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes{bound}
            state = {{ name = {prefix}_row trigger_when = "[{row}]" duration = 0.01 {statements} }}
        }} }}
    }}
    state = {{ name = {prefix}_complete trigger_when = "[{complete}]" duration = 0.01
        {set_value(v('state'), f"Select_CString({complete}, 'ready', {get(v('state'))})")}
    }}
    state = {{ name = {prefix}_clock trigger_on_create = yes duration = 0.25 next = {prefix}_timeout
        on_finish = "[NOP]"
    }}
    state = {{ name = {prefix}_timeout duration = 0.01 next = {prefix}_clock
        {set_value(v('elapsed'), f"Select_CString({loading}, Concatenate({get(v('elapsed'))}, 't'), '')")}
        {set_value(v('state'), f"Select_CString(And({loading}, EqualTo_string({get(v('elapsed'))}, '{'t' * TIMEOUT_TICKS}')), 'error', {get(v('state'))})")}
    }}'''
