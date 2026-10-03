"""Saltos de foco acotados al modal de reglas; nunca modifican ajustes."""
from __future__ import annotations

from rules_inventory import MODEL, ready
from shortcut_diagnostics import get, set_value
from tutorial import MODIFIERS
from window_navigation import active

PAGE_SIZE = 20
LAST = f"Subtract_int32(GetDataModelSize({MODEL}), '(int32)1')"


def jump_target(delta: int) -> str:
    return (f"IntToString(Max_int32('(int32)0', Min_int32({LAST}, "
            f"Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32){delta}'))))")


def fast_navigation() -> str:
    gate = (f"And({MODIFIERS}, And({active('rules')}, And({ready()}, "
            f"And(EqualTo_string({get('aac_rules_nav')}, ''), "
            f"EqualTo_string({get('aac_rules_adjusting')}, '')))))")
    result = ''
    for key in ('home', 'end', 'page_up', 'page_down'):
        # Fuera de las filas: desde la ayuda se entra en la primera; desde las
        # acciones finales se vuelve a la última. Nunca se pulsa Aplicar.
        target = ("'0'" if key == 'home' else f'IntToString({LAST})' if key == 'end' else
                  f"Select_CString(GetVariableSystem.HasValue('aac_rules_focus', 'summary'), '0', IntToString({LAST}))")
        row_jump = (f"GetVariableSystem.HasValue('aac_rules_focus', 'rows')"
                    if key.startswith('page_') else "'(bool)no'")
        callbacks = [set_value('aac_rules_fast_row', f"Select_CString({row_jump}, 'yes', '')", 'onclick'),
                     set_value('aac_bm_pending', "''", 'onclick')]
        in_row = "GetVariableSystem.HasValue('aac_rules_fast_row', 'yes')"
        for name, expression in (
                ('aac_rules_nav', f"Select_CString({in_row}, '{key}', '')"),
                ('aac_rules_cursor', f'Select_CString({in_row}, {get("aac_rules_cursor")}, {target})'),
                ('aac_rules_saved', f"GetVariableSystem.Get(Concatenate('aac_rules_slot_', {get('aac_rules_cursor')}))"),
                ('aac_rules_focus', "'rows'"), ('aac_semantic_signature', "''")):
            callbacks.append(set_value(name, expression, 'onclick'))
        result += f'''button = {{ name = aac_semantic_rules_{key} size = {{ 1 1 }} alpha = 0
            shortcut = _{key} enabled = "[{gate}]"
            {chr(10).join(callbacks)}
        }}'''
    return result
