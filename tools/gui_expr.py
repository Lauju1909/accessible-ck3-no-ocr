"""Expresiones GUI comunes de la partida: modificadores, números, listas y ciclos.

Antes repetidas en sheet_engine, realm_sheet, suggestions_panel y campaign_summary
(docs/evaluacion-reutilizacion-2026-10-10.md). Solo construyen texto; no dependen
de ninguna hoja.
"""
from __future__ import annotations

from gui_text import t
from shortcut_diagnostics import join

ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
PLAIN = 'Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown)))'
ALT_ONLY = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
SHIFT_ONLY = 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))'
CTRL_ONLY = 'And(IsCtrlDown, Not(Or(IsAltDown, IsShiftDown)))'
YES = "'(bool)yes'"
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
ZERO = "'(int32)0'"
ONE = "'(int32)1'"
# El relleno fuerza el volcado de debug.log; se guarda una vez y no en cada productor.
PAD = "'" + 'x' * 8192 + "'"
ROLLOVER = "'" + 'r' * 4095 + "'"


def chain(options: list[tuple[str, str]], fallback: str) -> str:
    """Primera opción cuya condición se cumple; Select_CString no cortocircuita."""
    result = fallback
    for condition, value in reversed(options):
        result = f'Select_CString({condition}, {value}, {result})'
    return result


def any_of(options: list[str]) -> str:
    result = options[-1]
    for option in reversed(options[:-1]):
        result = f'Or({option}, {result})'
    return result


def tick(name: str, statements: str, duration: str = '0.05') -> str:
    # Los productores se muestran y ocultan con el cursor: _show reanuda el ciclo.
    return f'''state = {{ name = {name}_wait trigger_on_create = yes duration = {duration} next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = {name}_step duration = 0.01 next = {name}_wait {statements} }}'''


# --- números ---
def num(value: str) -> str:
    return f'IntToString({value})'


def fixed(value: str) -> str:
    return f'IntToString(FixedPointToInt({value}))'


def signed(value: str) -> str:
    return f"Select_CString(GreaterThan_int32({value}, '(int32)0'), Concatenate('+', IntToString({value})), IntToString({value}))"


def years(value: str) -> str:
    """Edad con «año» en singular (0.3.5: se oía «1 años» en F1 y en la ficha del lobby); en el idioma del juego (0.9.2)."""
    return f"Concatenate(IntToString({value}), Select_CString(EqualTo_int32({value}, {ONE}), {t('year')}, {t('years')}))"


def listing(parts: list[tuple[str, str]]) -> str:
    """Partes condicionales separadas por comas, sin coma inicial: [(condición, texto)]."""
    result = []
    for index, (condition, text) in enumerate(parts):
        before = [c for c, _ in parts[:index]]
        separator = f"Select_CString({any_of(before)}, ', ', '')" if before else "''"
        result.append(f"Select_CString({condition}, Concatenate({separator}, {text}), '')")
    return join(result)


def labelled(label: str, value: str) -> str:
    return join([f"'{label}: '", value])


def tenths(value: str) -> str:
    return f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)10'))"


def whole(value: str) -> str:
    """Entero redondeado como el formato nativo |0, sin «-0»."""
    tens = tenths(value)
    return join([f"Select_CString(LessThan_int32({tens}, '(int32)-4'), '-', '')",
                 f"IntToString(Divide_int32(Add_int32(Abs_int32({tens}), '(int32)5'), '(int32)10'))"])


def truncated(value: str) -> str:
    """Entero truncado hacia cero, como el formato nativo |0 de las cifras de la batalla (0.7.13).

    El juego mostraba 151 para un valor de 151,5 y 5 para 5,5 (muertes y bajas del resumen de batalla); `whole` daba 152 y 6.
    Se pasa por milésimas, que son exactas: el redondeo de FixedPointToInt no puede alterar el resultado.
    """
    thousandths = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)1000'))"
    return join([f"Select_CString(LessThan_int32({thousandths}, '(int32)-999'), '-', '')",
                 f"IntToString(Divide_int32(Abs_int32({thousandths}), '(int32)1000'))"])


def balance(value: str) -> str:
    """Balance mensual con signo y un decimal, como el formato nativo |=1 («+9,7»; «+9.7» en inglés, 0.9.2)."""
    tens = tenths(value)
    return join([f"Select_CString(LessThan_int32({tens}, '(int32)0'), '-', '+')",
                 f"IntToString(Divide_int32(Abs_int32({tens}), '(int32)10'))", t('decimal'),
                 f"IntToString(Modulo_int32(Abs_int32({tens}), '(int32)10'))"])


def decimal(value: str) -> str:
    """Un decimal redondeado, como el formato nativo |1 («2,7»; «2.7» en inglés, 0.9.2), sin «-0,0»."""
    hundredths = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    tens = f"Divide_int32(Add_int32(Abs_int32({hundredths}), '(int32)5'), '(int32)10')"
    return join([f"Select_CString(LessThan_int32({hundredths}, '(int32)-4'), '-', '')",
                 f"IntToString(Divide_int32({tens}, '(int32)10'))", t('decimal'),
                 f"IntToString(Modulo_int32({tens}, '(int32)10'))"])


# --- modelos ---
def size(model: str) -> str:
    return f'GetDataModelSize({model})'


def has_items(model: str) -> str:
    return f'GreaterThan_int32({size(model)}, {ZERO})'


def more(model: str, index: str = INDEX) -> str:
    """Hay otro elemento tras «index» en el modelo."""
    return f'GreaterThan_int32({size(model)}, Add_int32({index}, {ONE}))'


def plus(value: str = INDEX) -> str:
    return f'IntToString(Add_int32({value}, {ONE}))'


def minus(value: str = INDEX) -> str:
    return f'IntToString(Subtract_int32({value}, {ONE}))'


def q(text: str) -> str:
    return "'" + text + "'"
