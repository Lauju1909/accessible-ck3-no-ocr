"""Índices transitorios de navegación sobre identidades vivas verificadas."""
from __future__ import annotations

from rules_fast_inventory import inventory
from setup_identities import IdentityFamily
from shortcut_diagnostics import get, set_value

MODEL = 'JominiGameRules.GetVisibleSettings'
CATEGORY = 'GetString_CVector2i(JominiGameRules.GetSelectedCategoryIndex)'
INDEX = 'IntToString(PdxGuiWidget.GetIndexInDataModel)'
SLOT = f"Concatenate('aac_rules_slot_', {INDEX})"
KEY = f'GetVariableSystem.Get({SLOT})'
SETTING = 'GuiGameRule.GetSetting.GetKey'


def variable(prefix: str, key: str = KEY) -> str:
    return f"Concatenate('aac_rules_{prefix}_', {key})"


def value(prefix: str, key: str = KEY) -> str:
    return f'GetVariableSystem.Get({variable(prefix, key)})'


def known_setting() -> str:
    return f"GetVariableSystem.HasValue(Concatenate('aac_rules_setting_', Concatenate({KEY}, Concatenate('_', {SETTING}))), 'yes')"


def known_key() -> str:
    return f"GetVariableSystem.HasValue(Concatenate('aac_rules_key_', {KEY}), 'yes')"


def named_rule() -> str:
    return f"JominiGameRules.AccessNamedGameRule(Select_CString({known_key()}, {KEY}, 'difficulty')).GetRule.Self"


def assign(name: str, expression: str, event: str = 'on_finish') -> str:
    return f'{event} = "[GetVariableSystem.Set({name}, {expression})]"'


def ready() -> str:
    return (f"And(And(GetVariableSystem.HasValue('aac_rules_ready', 'yes'), EqualTo_string({get('aac_rules_map_generation')}, {get('aac_generation')})), "
            f"And(EqualTo_string({get('aac_identity_generation')}, {get('aac_generation')}), "
            f"And(EqualTo_string({CATEGORY}, {get('aac_identity_context')}), "
            f"EqualTo_string(IntToString(GetDataModelSize({MODEL})), {get('aac_identity_count')}))))")


def initialization(family: IdentityFamily) -> str:
    """Se ejecuta al entrar en Nueva partida, nunca al reabrir Reglas."""
    names = ['aac_rules_saved', 'aac_rules_ready', 'aac_rules_apply_generation',
             'aac_rules_adjusting', 'aac_rules_request', 'aac_rules_before', 'aac_rules_valid', 'aac_rules_nav',
             'aac_rules_map_generation', 'aac_rules_invalid_reason', 'aac_rules_invalid_row', 'aac_rules_timed_out']
    names += [f'aac_rules_{kind}_{key}' for key, _ in family.candidates
              for kind in ('edit', 'expected', 'before', 'request')]
    return ('\n'.join(set_value(name, "''", 'on_start') for name in names) + '\n' +
            '\n'.join(set_value(f'aac_rules_key_{key}', "'yes'", 'on_start') for key, _ in family.candidates))
