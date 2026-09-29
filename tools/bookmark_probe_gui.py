"""Generacion de estados GUI serializados para la sonda de colecciones."""
from __future__ import annotations

from dataclasses import dataclass

from bookmark_inventory import BookmarkInventory, IdentityExpression


def _concatenate(parts: list[str]) -> str:
    if not parts:
        return "''"
    result = parts[-1]
    for part in reversed(parts[:-1]):
        result = f"Concatenate({part}, {result})"
    return result


@dataclass(frozen=True)
class RowProbe:
    collection: str
    identity: IdentityExpression
    name: str
    visible: str
    selected: str


def _transport(parts: list[str]) -> str:
    return _concatenate([
        *parts,
        "'|AAC_COLLECTION_END|'",
        "' " + "x" * 8192 + "'",
    ])


def _row_message(session: str, row: RowProbe) -> str:
    return _transport([
        f"'help help AAC_COLLECTION1|{session}|'",
        "GetVariableSystem.Get('aac_probe_generation')",
        f"'|row|{row.collection}|identity='",
        "GetVariableSystem.Get('aac_probe_identity')",
        "'|identity_status='",
        "GetVariableSystem.Get('aac_probe_identity_status')",
        "'|activation='",
        "GetVariableSystem.Get('aac_probe_activation')",
        "'|index='",
        "IntToString(PdxGuiWidget.GetIndexInDataModel)",
        "'|visible='",
        f"Select_CString({row.visible}, 'yes', 'no')",
        "'|selected='",
        f"Select_CString({row.selected}, 'yes', 'no')",
        "'|name='",
        f"Select_CString({row.visible}, {row.name}, '')",
    ])


def _event_message(session: str, event: str) -> str:
    return _transport([
        f"'help help AAC_COLLECTION1|{session}|'",
        "GetVariableSystem.Get('aac_probe_generation')",
        f"'|event|{event}'",
    ])


def _trace_message(session: str, stage: str) -> str:
    return _transport([
        f"'help help AAC_COLLECTION_TRACE1|{session}|{stage}|phase='",
        "GetVariableSystem.Get('aac_probe_phase')",
        "'|window='", "GetVariableSystem.Get('aac_window')",
        "'|active='", "Select_CString(GetVariableSystem.Exists('aac_bookmarks_active'), 'yes', 'no')",
        "'|modal='", "Select_CString(GameSetup.ShouldShowTutorialPrompt, 'yes', 'no')",
        "'|scenario_count='", "IntToString(GetDataModelSize(GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup)))",
        "'|character_count='", "IntToString(GetDataModelSize(GameSetup.GetSelectedBookmarkCharacters))",
    ])


def row_scan_states(session: str, row: RowProbe, phase: str) -> str:
    message = _row_message(session, row)
    current = f"Concatenate('{phase}_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
    following = (
        f"Concatenate('{phase}_', IntToString(Add_int32("
        "PdxGuiWidget.GetIndexInDataModel, '(int32)1')))"
    )
    return f'''
        state = {{
            name = aac_probe_scan_{phase}
            trigger_when = "[And(GetVariableSystem.HasValue('aac_probe_phase', {current}), EqualTo_string(GetVariableSystem.Get('aac_probe_pending'), ''))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_identity', {row.identity.value})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_identity_status', {row.identity.status})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_activation', Select_CString(And({row.visible}, GetVariableSystem.HasValue('aac_probe_identity_status', 'known')), 'enabled', 'disabled'))]"
            on_finish = "[GetVariableSystem.Set('aac_probe_invalid', Select_CString(And({row.visible}, Not(GetVariableSystem.HasValue('aac_probe_identity_status', 'known'))), 'yes', GetVariableSystem.Get('aac_probe_invalid')))]"
            on_finish = "[GetVariableSystem.Set('aac_probe_pending', {message})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', {following})]"
        }}
'''


def _completion_states(prefix: str, size_expression: str, maximum: int,
                       next_phase: str) -> str:
    states: list[str] = []
    for size in range(maximum + 1):
        states.append(f'''
        state = {{
            name = aac_probe_complete_{prefix}_{size}
            trigger_when = "[And(EqualTo_string(GetVariableSystem.Get('aac_probe_pending'), ''), And(GetVariableSystem.HasValue('aac_probe_phase', '{prefix}_{size}'), EqualTo_int32({size_expression}, '(int32){size}')))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', '{next_phase}')]"
        }}
''')
    return "".join(states)


def collection_observer(session: str, row: RowProbe, model: str,
                        phases: tuple[str, ...]) -> str:
    """Observa filas del modelo vivo sin depender de controles visuales ocultos."""
    states = "".join(row_scan_states(session, row, phase) for phase in phases)
    if row.collection == "scenarios":
        states += f'''
        state = {{
            name = aac_probe_switch_hidden
            trigger_when = "[And(GetVariableSystem.HasValue('aac_probe_phase', Concatenate('switch_', IntToString(PdxGuiWidget.GetIndexInDataModel))), Not({row.visible}))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', Concatenate('switch_', IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1'))))]"
        }}
'''
    return f'''
    widget = {{
        name = aac_probe_observer_{row.collection}
        size = {{ 1 1 }}
        alwaystransparent = yes
        datamodel = "[{model}]"
        item = {{
            widget = {{
                size = {{ 1 1 }}
                alwaystransparent = yes
                {states}
            }}
        }}
    }}
'''


def switch_states(scenario: RowProbe, callbacks: list[str]) -> str:
    current = "Concatenate('switch_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
    following = (
        "Concatenate('switch_', IntToString(Add_int32("
        "PdxGuiWidget.GetIndexInDataModel, '(int32)1')))"
    )
    at_index = f"GetVariableSystem.HasValue('aac_probe_phase', {current})"
    target = f"And({scenario.visible}, And({scenario.identity.known}, Not({scenario.selected})))"
    callback_lines = "\n".join(f'            on_finish = "{callback}"' for callback in callbacks)
    return f'''
        state = {{
            name = aac_probe_switch_use
            trigger_when = "[And({at_index}, {target})]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'switching')]"
            on_finish = "[GetVariableSystem.Set('aac_probe_generation', Concatenate(GetVariableSystem.Get('aac_probe_generation'), 'g'))]"
{callback_lines}
        }}
        state = {{
            name = aac_probe_switch_skip
            trigger_when = "[And({at_index}, And({scenario.visible}, Not({target})))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', {following})]"
        }}
'''


def controller(session: str, inventory: BookmarkInventory,
               ready_expression: str) -> str:
    group_size = "GetDataModelSize(GameSetup.AccessBookmarkGroups)"
    scenario_size = "GetDataModelSize(GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup))"
    character_size = "GetDataModelSize(GameSetup.GetSelectedBookmarkCharacters)"
    error_message = _event_message(session, "identity_error_activation_disabled")
    no_target_message = _event_message(session, "no_safe_scenario_target")
    complete_message = _event_message(session, "collection_rebuilt_after_scenario_change")
    return f'''
    widget = {{
        name = aac_probe_entry_trace
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[GetVariableSystem.Exists('aac_bookmarks_active')]"
        state = {{
            name = _show
            duration = 2
            on_finish = "[GetVariableSystem.Set('aac_probe_entry_pending', {_trace_message(session, 'entry')})]"
        }}
    }}
    widget = {{
        name = aac_probe_collection_controller
        size = {{ 1 1 }}
        alwaystransparent = yes
        state = {{
            name = aac_probe_collection_initialize
            trigger_when = "[And({ready_expression}, And(Not(GameSetup.ShouldShowTutorialPrompt), Not(GetVariableSystem.Exists('aac_probe_started'))))]"
            duration = 0.5
            on_finish = "[GetVariableSystem.Set('aac_probe_started', 'yes')]"
            on_finish = "[GetVariableSystem.Set('aac_probe_generation', 'g')]"
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'group_0')]"
            on_finish = "[GetVariableSystem.Set('aac_probe_initialized_pending', {_trace_message(session, 'initialized')})]"
        }}
{_completion_states('group', group_size, len(inventory.groups), 'scenario_0')}
{_completion_states('scenario', scenario_size, inventory.maximum_grouped_bookmarks, 'character_0')}
{_completion_states('character', character_size, inventory.maximum_characters, 'switch_ready')}
        state = {{
            name = aac_probe_identity_failure
            trigger_when = "[And(GetVariableSystem.HasValue('aac_probe_phase', 'switch_ready'), GetVariableSystem.HasValue('aac_probe_invalid', 'yes'))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_pending', {error_message})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'done')]"
        }}
        state = {{
            name = aac_probe_begin_switch
            trigger_when = "[And(GetVariableSystem.HasValue('aac_probe_phase', 'switch_ready'), Not(GetVariableSystem.HasValue('aac_probe_invalid', 'yes')))]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'switch_0')]"
        }}
        state = {{
            name = aac_probe_no_switch_target
            trigger_when = "[GetVariableSystem.HasValue('aac_probe_phase', 'switch_{inventory.maximum_grouped_bookmarks}')]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_pending', {no_target_message})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'done')]"
        }}
        state = {{
            name = aac_probe_wait_for_rebuild
            trigger_when = "[GetVariableSystem.HasValue('aac_probe_phase', 'switching')]"
            delay = 1.5
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'post_scenario_0')]"
        }}
{_completion_states('post_scenario', scenario_size, inventory.maximum_grouped_bookmarks, 'post_character_0')}
{_completion_states('post_character', character_size, inventory.maximum_characters, 'complete')}
        state = {{
            name = aac_probe_collection_complete
            trigger_when = "[GetVariableSystem.HasValue('aac_probe_phase', 'complete')]"
            duration = 0.05
            on_finish = "[GetVariableSystem.Set('aac_probe_pending', {complete_message})]"
            on_finish = "[GetVariableSystem.Set('aac_probe_phase', 'done')]"
        }}
    }}
'''
