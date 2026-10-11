"""Arbitraje GUI de Nueva partida y modales observados en sus ciclos de vida."""
from __future__ import annotations

import campaign_sheets
from gui_source import apply_edits, parse


# Las hojas de campaña (F1, F2, Pistas…) salen de su registro.
PARENTS = {'main': [''], 'bookmarks': [''], 'tutorial': ['bookmarks'],
           'rules': ['bookmarks', 'lobby', 'geography', 'lobby_character'], 'rules_preset': ['rules'],
           'dlc': ['bookmarks'], 'dlc_info': ['bookmarks', 'dlc'],
           'character': ['bookmarks'], 'lobby': [''], 'geography': ['lobby'], 'lobby_character': ['geography'], 'campaign': [''], 'event': ['campaign'],
           **campaign_sheets.parents()}
MODALS = ('rules', 'rules_preset', 'dlc_info')
SHEET_WINDOWS = frozenset(campaign_sheets.parents())


def get(name: str) -> str:
    return f"GetVariableSystem.Get('{name}')"


def exists(name: str) -> str:
    return f"GetVariableSystem.HasValue('{name}', 'yes')"


def desired() -> str:
    value = "Select_CString(GameSetup.ShouldShowTutorialPrompt, 'tutorial', 'bookmarks')"
    value = f"Select_CString(And({exists('aac_character_open')}, Not(GameSetup.ShouldShowTutorialPrompt)), 'character', {value})"
    for window, condition in (
        ('dlc', "GetVariableSystem.Exists('show_dlc_list')"),
        ('rules', exists('aac_visible_rules')),
        ('dlc_info', exists('aac_visible_dlc_info')),
        ('rules_preset', f"And({exists('aac_visible_rules')}, {exists('aac_visible_rules_preset')})"),
    ):
        value = f"Select_CString({condition}, '{window}', {value})"
    return value


def observed(window: str) -> str:
    return f"EqualTo_string({desired()}, '{window}')"


def active(window: str) -> str:
    modal = "Select_CString(GetVariableSystem.Exists('show_dlc_list'), 'dlc', '')"
    for name in ('rules', 'dlc_info', 'rules_preset'):
        condition = exists('aac_visible_' + name)
        if name == 'rules_preset':
            condition = f"And({exists('aac_visible_rules')}, {condition})"
        modal = f"Select_CString({condition}, '{name}', {modal})"
    condition = observed(window) if window in ('bookmarks', 'tutorial', 'character') else f"EqualTo_string({modal}, '{window}')"
    owner = "And(GetVariableSystem.Exists('aac_bookmarks_active'), Not(GetVariableSystem.HasValue('aac_lobby_active', 'yes')))"
    if window in ('rules', 'rules_preset'):
        owner = f"Or({owner}, And(Not(GameIsMultiplayer), And({exists('aac_lobby_active')}, Not(GetVariableSystem.Exists('aac_bookmarks_active')))))"
    return (f"And({owner}, And({condition}, "
            f"And(GetVariableSystem.HasValue('aac_window', '{window}'), "
            f"EqualTo_string({get('aac_window_pending')}, ''))))")


def path(window: str) -> str:
    if window == 'bookmarks':
        return "'bookmarks'"
    if window == 'rules_preset':
        return "'bookmarks>rules>rules_preset'"
    if window == 'dlc_info':
        return "Select_CString(GetVariableSystem.Exists('show_dlc_list'), 'bookmarks>dlc>dlc_info', 'bookmarks>dlc_info')"
    return f"'bookmarks>{window}'"


def controller(session: str) -> str:
    result = ''
    for window in PARENTS:
        # Las hojas de campaña nunca son la ventana deseada del menú (desired): sus
        # observadores eran inertes y se evaluaban en cada fotograma (0.3.5: nueve hojas).
        if window in ('main', 'lobby', 'geography', 'lobby_character', 'campaign', 'event') or window in SHEET_WINDOWS:
            continue
        gate = f"And(GetVariableSystem.Exists('aac_bookmarks_active'), {observed(window)})"
        allowed = f'aac_transition_allowed_{window}'
        initialize = f"And({gate}, Not(GetVariableSystem.HasValue('aac_window', '{window}')))"
        apply_gate = f"And({gate}, {exists(allowed)})"
        changes = (
            ('aac_inspect_mode', "''"), ('aac_inspect_status', "''"),
            ('aac_bm_pending', "''"), ('aac_bm_dispatch', "''"),
            ('aac_collection_pending', "''"), ('aac_col_generation', "''"),
            ('aac_identity_pending', "''"), ('aac_identity_generation', "''"),
            ('aac_col_activation_ready', "''"), ('aac_col_journal', "''"),
            ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"),
            ('aac_revision', "'r'"), ('aac_window', f"'{window}'"),
            ('aac_stack', path(window)),
        )
        statements = f'on_finish = "[GetVariableSystem.Set(\'{allowed}\', Select_CString({initialize}, \'yes\', \'\'))]"\n'
        statements += '\n'.join(
            f'on_finish = "[GetVariableSystem.Set(\'{name}\', Select_CString({apply_gate}, {value}, {get(name)}))]"'
            for name, value in changes)
        # No restablecer foco al volver de un hijo; solo inicializar la primera entrada.
        initial = {'bookmarks': 'summary', 'tutorial': 'title'}.get(window, 'summary')
        focus = f'aac_{window}_focus'
        statements += f'''\non_finish = "[GetVariableSystem.Set('{focus}', Select_CString(And({apply_gate}, EqualTo_string({get(focus)}, '')), '{initial}', {get(focus)}))]"'''
        command = (f"Concatenate('help help AACW1|{session}|', Concatenate({get('aac_generation')}, "
                   f"Concatenate('|r|', Concatenate({get('aac_stack')}, '|AAC_END| {'x'*8192}'))))")
        statements += f'''\non_finish = "[GetVariableSystem.Set('aac_window_pending', Select_CString({apply_gate}, {command}, {get('aac_window_pending')}))]"'''
        name = f'aac_enter_{window}' if window in ('tutorial', 'bookmarks') else f'aac_window_observer_{window}'
        result += f'''widget = {{ name = {name}
            size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{gate}]"
            state = {{ name = _show duration = 0.01 {statements} }}
            state = {{ name = aac_initialize_{window} trigger_on_create = yes duration = 0.01 {statements} }}
        }}'''
    return result


def lifecycle(source: str, root_name: str, window: str) -> str:
    """Los indicadores cambian al mostrar/ocultar la GUI, nunca al pedir abrirla."""
    tree = parse(source)
    roots = [b for b in tree.descendants() if b.get('name') == root_name]
    if len(roots) != 1:
        raise ValueError(f'Raíz modal no única: {root_name}')
    root = roots[0]
    edits = []
    for event, value in (('_show', 'yes'), ('_hide', '')):
        statement = f'''on_start = "[GetVariableSystem.Set('aac_visible_{window}', '{value}')]"'''
        if window == 'rules' and event == '_show':
            statement += "\non_start = \"[GetVariableSystem.Clear('aac_rules_ready')]\""
            statement += "\non_start = \"[GetVariableSystem.Clear('aac_rules_map_generation')]\""
            statement += "\non_start = \"[GetVariableSystem.Clear('aac_rules_valid')]\""
        if window == 'rules' and event == '_hide':
            statement += "\non_start = \"[GetVariableSystem.Clear('aac_visible_rules_preset')]\""
        states = [b for b in root.children if b.kind == 'state' and b.get('name') == event]
        if len(states) > 1:
            raise ValueError(f'Ciclo modal ambiguo: {root_name}/{event}')
        if states:
            edits.append((states[0].closing, states[0].closing, '\n' + statement))
        else:
            edits.append((root.closing, root.closing, f'\nstate = {{ name = {event} duration = 0.01 {statement} }}'))
    return apply_edits(source, edits)
