"""Desgloses de valores (ValueBreakdown) que se despliegan con Intro en su dato (0.5.2).

El tooltip de un valor del juego (control, desarrollo, costes de un edificio…) es la lista de
`ValueBreakdown.GetSubValues` con un segundo nivel. Una hoja lo ofrece con un dato que dice «Intro: desplegar el
desglose» y una lista anidada que solo existe con el desglose desplegado (variable `<prefijo><clave>`).
"""
from __future__ import annotations

from sheet_engine import Act, NestedRows
from shortcut_diagnostics import join

TEXT = join(['ValueBreakdown.GetName', "Select_CString(ValueBreakdown.ShouldShowValue, "
                                       "Concatenate(': ', ValueBreakdown.GetValue), '')"])


class Breakdowns:
    """Los desgloses de una hoja: una variable por dato, con el prefijo propio de la hoja."""

    def __init__(self, prefix: str, keys: tuple[str, ...]) -> None:
        self.flags = {key: f'{prefix}{key}' for key in keys}

    @property
    def variables(self) -> tuple[str, ...]:
        return tuple(self.flags.values())

    def open(self, key: str) -> str:
        return f"GetVariableSystem.Exists('{self.flags[key]}')"

    def hint(self, key: str) -> str:
        """Final del texto de un dato con desglose: la acción de Intro según su estado."""
        return f"Select_CString({self.open(key)}, '. Intro: plegar el desglose', '. Intro: desplegar el desglose')"

    def act(self, key: str) -> Act:
        return Act(f"GetVariableSystem.Toggle('{self.flags[key]}')", reread=False,
                   said=f"Select_CString({self.open(key)}, 'Desglose plegado', 'Desglose desplegado')")

    def rows(self, key: str, source: str, available: str = "'(bool)yes'") -> NestedRows:
        """Lista anidada de `source` (un ValueBreakdown), visible con el desglose desplegado."""
        shown = self.open(key) if available == "'(bool)yes'" else f'And({available}, {self.open(key)})'
        return NestedRows(f'{key}_breakdown', f'{source}.GetSubValues', TEXT, 'ValueBreakdown.GetSubValues', TEXT,
                          available=shown, numbered=False)
