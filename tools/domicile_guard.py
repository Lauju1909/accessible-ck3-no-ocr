"""Evaluación por ámbitos para la mansión: la GUI crea los hijos solo con su objeto.

And y Select_CString no cortocircuitan. Los lectores globales usan únicamente
metadatos de navegación; modelos y objetos opcionales se consultan en widgets
anidados que reproducen las condiciones del panel original.
"""
from __future__ import annotations

from sheet_engine import Category, Custom, Rows, Scalar, Sheet
from gui_expr import YES, tick
from shortcut_diagnostics import get, set_value


def conditions(expression: str) -> tuple[str, ...]:
    """Descompone solo And de nivel superior, conservando orden y Or/Not intactos."""
    if expression == YES:
        return ()
    if not expression.startswith('And(') or not expression.endswith(')'):
        return (expression,)
    depth = 0
    quote = False
    for index, char in enumerate(expression[4:-1], 4):
        if char == "'":
            quote = not quote
        elif not quote:
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
            elif char == ',' and depth == 0:
                return conditions(expression[4:index].strip()) + conditions(expression[index + 1:-1].strip())
    raise ValueError(f'And no reconocido: {expression}')


def guarded(name: str, guards: tuple[str, ...], content: str, otherwise: str = '') -> str:
    """Cortocircuito estructural: cada predicado solo existe dentro del anterior."""
    # Un widget oculto ejecuta igualmente su ciclo al crearse (trigger_on_create) y evaluaría las consultas de la
    # selección antes de existir. El ciclo del contenido arranca solo cuando se cumple el primer predicado, que solo
    # lee variables de la GUI; _show reanuda el ciclo al mostrarse cada ámbito.
    result = content.replace('trigger_on_create = yes', f'trigger_when = "[{guards[0]}]"') if guards else content
    for index, guard in reversed(tuple(enumerate(guards))):
        result = f'''widget = {{ name = {name}_{index}_yes size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{guard}]" {result}
        }}'''
        if otherwise:
            result += f'''widget = {{ name = {name}_{index}_no size = {{ 1 1 }} alwaystransparent = yes
                visible = "[Not({guard})]" {otherwise}
            }}'''
    return result


class ScopedSheet(Sheet):
    """La hoja raíz no evalúa ninguna colección ni disponibilidad opcional."""

    def scope(self, category: Category) -> tuple[str, ...]:
        raise NotImplementedError

    def flag(self, segment) -> str:
        return self.v('present_' + segment.key)

    def present(self, segment) -> str:
        return f"GetVariableSystem.HasValue('{self.flag(segment)}', 'yes')"

    def last_entry(self, segment) -> str:
        if isinstance(segment, Rows):
            return get(self.v('last_' + segment.key))
        return super().last_entry(segment)

    def category_available(self, category: Category) -> str:
        return f"GetVariableSystem.HasValue('{self.available_var(category.key)}', 'yes')"

    def variables(self) -> tuple[str, ...]:
        return super().variables() + tuple(self.flag(s) for s in self.segments) + tuple(
            self.v('last_' + s.key) for s in self.segments if isinstance(s, Rows))

    def writer(self, key: str, statements: str) -> str:
        return f'''widget = {{ name = {self.p}scope_{key}_reader size = {{ 1 1 }} alwaystransparent = yes
            {tick(self.p + 'scope_' + key, statements)}
        }}'''

    def segment_widgets(self, session: str) -> str:
        output = ''
        for category in self.categories:
            outer = self.scope(category)
            active = self.writer('category_' + category.key, set_value(self.available_var(category.key), "'yes'"))
            inactive = self.writer('category_' + category.key + '_off', set_value(self.available_var(category.key), "''"))
            output += guarded(self.p + 'category_guard_' + category.key, outer, active, inactive)
            for segment in category.segments:
                guards = outer + conditions(segment.available)
                if isinstance(segment, Scalar):
                    present = "'yes'"
                    metadata = ''
                    body = self.scalar_widgets(session, segment)
                else:
                    model = segment.datamodel if isinstance(segment, Rows) else segment.model
                    present = f"Select_CString(GreaterThan_int32(GetDataModelSize({model}), '(int32)0'), 'yes', '')"
                    metadata = (set_value(self.v('last_' + segment.key), Sheet.last_entry(self, segment))
                                if isinstance(segment, Rows) else '')
                    body = self.row_widgets(session, segment) if isinstance(segment, Rows) else segment.widgets(self, session)
                on = self.writer(segment.key, set_value(self.flag(segment), present) + '\n' + metadata)
                off = self.writer(segment.key + '_off', set_value(self.flag(segment), "''"))
                output += guarded(self.p + 'metadata_guard_' + segment.key, guards, on, off)
                output += guarded(self.p + 'content_guard_' + segment.key, guards, body)
            output += guarded(self.p + 'guard_empty_' + category.key, outer, self.empty_widgets(session, category))
        return f'''widget = {{ name = {self.p}scopes size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{self.live}]" {output}
        }}'''