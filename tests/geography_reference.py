"""Cargadores geográficos de 0.7.11 (un estado por menú), solo como referencia de pruebas.

0.7.12 los sustituyó por un cargador genérico que lee la localización
(geography_gui.loaders, geography_table). test_geography_table comprueba que el nuevo
escribe las mismas variables que estos en todos los menús reales.
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from geography_inventory import Geography, Menu
from geography_projection import candidates
from gui_source import parse
from shortcut_diagnostics import get, set_value
from test_gui_diagnostics import GuiEvaluator, literal


def load_rows(geography: Geography, menu: Menu) -> list[str]:
    """geography_projection.load_rows de 0.7.11, sin cambios."""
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


def menu_data(geography: Geography, menu: Menu) -> list[str]:
    """Sentencias de datos del estado aac_geo_load_<menú> de 0.7.11 (sin la cola de cursor)."""
    if any(entry.kind == 'duchy' for entry in menu.entries):
        return load_rows(geography, menu)
    statements = [set_value(f'aac_geo_{menu.key}_count', f"'{len(menu.entries)}'"),
                  set_value(f'aac_geo_{menu.key}_first', f"'{menu.entries[0].identity if menu.entries else ''}'"),
                  set_value(f'aac_geo_{menu.key}_last', f"'{menu.entries[-1].identity if menu.entries else ''}'")]
    for index, entry in enumerate(menu.entries):
        fields = {'key': entry.key, 'kind': entry.kind, 'child': entry.child, 'position': str(index + 1), 'origin': ''}
        fields.update({name: menu.entries[max(0, min(len(menu.entries) - 1, index + delta))].identity
                       for name, delta in (('up', -1), ('down', 1), ('page_up', -20), ('page_down', 20))})
        statements.extend(set_value(f'aac_geo_{menu.key}_{entry.identity}_{name}', f"'{value}'")
                          for name, value in fields.items())
    return statements


def compiled(statements: str | list[str]):
    """Compila una vez las sentencias on_finish de un estado para ejecutarlas muchas veces."""
    text = statements if isinstance(statements, str) else 'state = {' + '\n'.join(statements) + '}'
    state = next(b for b in parse(text).descendants() if b.kind == 'state')
    return [compile(literal(p.value[1:-1]), '<gui>', 'eval') for p in state.properties if p.key == 'on_finish']


def execute(evaluator: GuiEvaluator, code) -> None:
    for item in code:
        eval(item, {'__builtins__': {}}, evaluator.environment)


def open_lobby(evaluator: GuiEvaluator, session: str, menu: str) -> None:
    """Variables con las que el cargador genérico acepta cargar el menú."""
    evaluator.environment.setdefault('GameIsMultiplayer', False)
    evaluator.values.update(aac_lobby_session=session, aac_lobby_active='yes', aac_geo_open='yes',
                            aac_window='geography', aac_geo_menu=menu, aac_geo_loading=menu)


PUBLIC = ('key', 'kind', 'child', 'origin', 'position', 'up', 'down', 'page_up', 'page_down')


def public(values: dict[str, str], geography: Geography, menu: Menu) -> dict[str, str]:
    """Las variables que leen el teclado, las acciones y las publicaciones."""
    prefix = f'aac_geo_{menu.key}_'
    names = [prefix + name for name in ('count', 'first', 'last')]
    names += [prefix + row.entry.identity + '_' + field for row in candidates(geography, menu) for field in PUBLIC]
    return {name: values.get(name, '<sin escribir>') for name in names}
