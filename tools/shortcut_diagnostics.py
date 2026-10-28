"""Instrumentación de despacho GUI. No envía entrada ni sustituye acciones."""
from __future__ import annotations

from dataclasses import dataclass
from gui_source import apply_edits, parse


@dataclass(frozen=True)
class Target:
    identity: str
    surface: str
    selector: str
    override: bool = False


TARGETS = (
    Target('main_new', 'main', 'new_game_button'),
    Target('main_continue', 'main', 'continue_button'),
    Target('main_continue_enter', 'main', 'aac_confirm_continue'),
    Target('main_new_enter', 'main', 'aac_confirm_new'),
    Target('main_confirm_guard', 'main', 'aac_block_confirm'),
    Target('main_alt_guard', 'main', 'aac_block_alt_confirm'),
    Target('main_down', 'main', 'aac_key_down'),
    Target('main_tooltip', 'main', 'aac_key_tooltip'),
    Target('main_page_down', 'main', 'aac_key_page_down'),
    Target('tutorial_close', 'bookmarks', 'button_close', True),
    Target('bookmarks_back', 'bookmarks', 'back_button'),
    Target('bookmarks_confirm_guard', 'bookmarks', 'aac_bookmarks_block_confirm'),
    Target('bookmarks_alt_guard', 'bookmarks', 'aac_bookmarks_block_alt_confirm'),
    Target('bookmarks_escape_guard', 'bookmarks', 'aac_bookmarks_block_escape'),
    Target('tutorial_down', 'bookmarks', 'aac_tutorial_key_down'),
    Target('bookmarks_down', 'bookmarks', 'aac_bookmarks_key_down'),
)
COLLECTION_TARGETS = (
    *(Target('collection_' + direction, 'bookmarks', 'aac_collection_key_' + direction)
      for direction in ('left', 'right', 'up', 'down')),
    *(Target('collection_activate_' + section, 'bookmarks', 'aac_collection_activate_' + section)
      for section in ('groups', 'scenarios', 'characters')),
)
LIMIT = 256
EXPERIMENTS = ('baseline', 'escape-no-guard', 'escape-static', 'root-escape')
STATES = ('main_state', 'tutorial_state', 'bookmarks_state')


def get(name: str) -> str:
    return f"GetVariableSystem.Get('{name}')"


def set_value(name: str, value: str, event: str = 'on_finish') -> str:
    return f'{event} = "[GetVariableSystem.Set(\'{name}\', {value})]"'


def join(parts: list[str]) -> str:
    result = parts[-1]
    for part in reversed(parts[:-1]):
        result = f'Concatenate({part}, {result})'
    return result


def separated(parts: list[str], delimiter: str = '|') -> str:
    return join([part for i, value in enumerate(parts)
                 for part in ([f"'{delimiter}'", value] if i else [value])])


def boolean(expression: str) -> str:
    return f"Select_CString({expression}, '1', '0')"


def context(surface: str) -> list[str]:
    return [get('aac_'+key) for key in
            ('generation', 'revision', 'window', 'focus', 'tutorial_focus', 'bookmarks_focus')] + [
        boolean("GetVariableSystem.Exists('aac_active')"),
        boolean("GetVariableSystem.Exists('aac_bookmarks_active')"),
        boolean('GameSetup.ShouldShowTutorialPrompt') if surface == 'bookmarks' else "'unknown'",
    ]


def command(target: Target, session: str) -> str:
    identity = target.identity
    return join([
        f"'help help AACD1|{session}|{identity}|'",
        separated([get(f'aac_diag_count_{identity}'), get(f'aac_diag_overflow_{identity}'),
                   *context(target.surface)]),
        "'|AAC_NAME|'", get(f'aac_diag_name_{identity}'),
        "'|AAC_RAW|'", get(f'aac_diag_raw_{identity}'),
        "'|AAC_SHORTCUT|'", get(f'aac_diag_shortcut_{identity}'),
        "'|AAC_QUERY_CONTEXT|'", get(f'aac_diag_query_context_{identity}'),
        "'|AAC_CALLBACK|'", get(f'aac_diag_callback_{identity}'),
        "'|AAC_DEND| " + 'x'*8192 + "'",
    ])


def callbacks(target: Target, session: str) -> str:
    counter = f'aac_diag_count_{target.identity}'
    full = f"GetVariableSystem.HasValue('{counter}', '{'c'*LIMIT}')"
    # Se saturan, nunca vuelven a cero silenciosamente dentro de la sesión.
    return '\n'.join([
        set_value(f'aac_diag_overflow_{target.identity}',
                  f"Select_CString({full}, '1', {get(f'aac_diag_overflow_{target.identity}')})", 'onclick'),
        set_value(counter, f"Select_CString({full}, {get(counter)}, Concatenate({get(counter)}, 'c'))", 'onclick'),
        set_value(f'aac_diag_callback_{target.identity}', separated(context(target.surface), ';'), 'onclick'),
        # El botón puede desaparecer en la acción siguiente. Persistir antes de llamarla.
        set_value(f'aac_diag_out_{target.identity}', command(target, session), 'onclick'),
    ]) + '\n'


def observer(target: Target, session: str) -> str:
    pulse = 'aac_transport_pulse' if target.surface == 'main' else 'aac_bm_transport_pulse'
    identity = target.identity
    # AccessParent es el botón real: el observador es un hijo suyo.
    return f'''widget = {{
        name = aac_diag_observe_{identity}
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[GetVariableSystem.Exists('{pulse}')]"
        state = {{
            name = _show
            duration = 0.01
            {set_value(f'aac_diag_name_{identity}', 'PdxGuiWidget.AccessParent.GetName')}
            {set_value(f'aac_diag_raw_{identity}', 'PdxGuiWidget.AccessParent.GetRawShortcut')}
            {set_value(f'aac_diag_shortcut_{identity}', 'PdxGuiWidget.AccessParent.GetShortcut')}
            {set_value(f'aac_diag_query_context_{identity}', separated(context(target.surface), ';'))}
            {set_value(f'aac_diag_out_{identity}', command(target, session))}
        }}
    }}'''


def initialization(session: str, extra_targets: tuple[Target, ...] = ()) -> str:
    same = f"GetVariableSystem.HasValue('aac_diag_session', '{session}')"
    names = ['aac_diag_cursor', 'aac_diag_previous_kind']
    for target in (*TARGETS, *COLLECTION_TARGETS, *extra_targets):
        names.extend(f'aac_diag_{field}_{target.identity}' for field in
                     ('count', 'overflow', 'callback', 'out', 'sent', 'name', 'raw', 'shortcut', 'query_context'))
    names.extend(f'aac_diag_{field}_{identity}' for identity in STATES
                 for field in ('out', 'sent'))
    return '\n'.join(set_value(name, f"Select_CString({same}, {get(name)}, '')", 'on_start')
                     for name in names) + '\n' + set_value('aac_diag_session', f"'{session}'", 'on_start')


def state_observer(surface: str, session: str) -> str:
    """Estado del motor independiente de los callbacks y de los anuncios AAC2."""
    pulse = 'aac_transport_pulse' if surface == 'main' else 'aac_bm_transport_pulse'
    active = 'aac_active' if surface == 'main' else 'aac_bookmarks_active'
    result = ''
    for window in (('main',) if surface == 'main' else ('tutorial', 'bookmarks')):
        identity = window + '_state'
        condition = f"GetVariableSystem.Exists('{active}')"
        if window != 'main':
            modal = 'GameSetup.ShouldShowTutorialPrompt' if window == 'tutorial' else 'Not(GameSetup.ShouldShowTutorialPrompt)'
            condition = f'And({condition}, {modal})'
        value = join([f"'help help AACD1|{session}|{identity}|||'", separated(context(surface)),
                      f"'|AAC_NAME|{window}|AAC_RAW||AAC_SHORTCUT||AAC_QUERY_CONTEXT||AAC_CALLBACK||AAC_DEND| " + 'x'*8192 + "'"])
        result += f'''widget = {{
        name = aac_diag_engine_state_{window}
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[And({condition}, GetVariableSystem.Exists('{pulse}'))]"
        state = {{ name = _show duration = 0.01
            {set_value(f'aac_diag_out_{identity}', value)}
        }}
    }}'''
    return result


def instrument(source: str, surface: str, session: str, experiment: str = 'baseline', *,
               collections: bool = False, extra_targets: tuple[Target, ...] = ()) -> str:
    if experiment not in EXPERIMENTS:
        raise ValueError('Experimento de atajos desconocido.')
    tree = parse(source)
    root_name = 'mainmenu_panel_bottom' if surface == 'main' else 'frontend_bookmarks'
    root = next(b for b in tree.children if b.get('name') == root_name)
    edits: list[tuple[int, int, str]] = []
    for target in (*TARGETS, *(COLLECTION_TARGETS if collections else ()), *extra_targets):
        if target.surface != surface:
            continue
        if target.override:
            matches = [b for b in tree.descendants() if b.kind == '"button_close"'
                       and b.get('onclick') == '[GameSetup.OnSkipTutorial]']
        else:
            matches = [b for b in tree.descendants() if b.get('name') == target.selector]
        if len(matches) != 1:
            raise ValueError(f'Receptor de diagnóstico no único: {target.identity}')
        button = matches[0]
        first = next(p for p in button.properties if p.key == 'onclick')
        edits.append((first.start, first.start, callbacks(target, session)))
        edits.append((button.closing, button.closing, '\n'+observer(target, session)))
        if surface == 'bookmarks' and target.identity == 'bookmarks_escape_guard' and experiment != 'baseline':
            key = next(p for p in button.properties if p.key == 'shortcut')
            edits.append((key.start, key.end, 'shortcut = "tab_14"'))
        if target.identity == 'tutorial_close' and experiment in ('escape-static', 'root-escape'):
            header = button.parent
            assert header is not None
            tooltip = next(b for b in header.children if b.kind == '"button_close_tooltip"')
            key = next(p for p in tooltip.properties if p.key == 'shortcut')
            edits.append((key.start, key.end, 'shortcut = "close_window"' if experiment == 'escape-static'
                          else 'shortcut = "tab_14"'))
    if surface == 'main':
        init = next(b for b in root.children if b.get('name') == 'aac_initialize')
        edits.append((init.closing, init.closing, '\n'+initialization(session, extra_targets)))
    if surface == 'bookmarks' and experiment == 'root-escape':
        # Control inerte; reutiliza identidad del guard retirado, sin duplicar OnSkipTutorial.
        target = next(t for t in TARGETS if t.identity == 'bookmarks_escape_guard')
        guard = next(b for b in tree.descendants() if b.get('name') == target.selector)
        key = next(p for p in guard.properties if p.key == 'shortcut')
        edits = [e for e in edits if e[:2] != (key.start, key.end)]
        edits.append((key.start, key.end, 'shortcut = "close_window"'))
        # La variante estudia recepción en la raíz, incluso con modal. El guard
        # normal de 0.1.6 está deshabilitado ahí y no serviría como comparación.
        enabled = next(p for p in guard.properties if p.key == 'enabled')
        edits.append((enabled.start, enabled.end,
                      'enabled = "[GetVariableSystem.Exists(\'aac_bookmarks_active\')]"'))
    edits.append((root.closing, root.closing, state_observer(surface, session)))
    return apply_edits(source, edits)


def transport(*, collection_probe: bool = False, collections: bool = False, windows: bool = False,
              extra_targets: tuple[Target, ...] = ()) -> str:
    """Un único emisor por superficie, turnos justos y buzón persistente por receptor."""
    identities = [t.identity for t in (*TARGETS, *(COLLECTION_TARGETS if collections else ()), *extra_targets)] + list(STATES)
    def choose(field: str) -> str:
        return select_field(identities, field)
    cursor = get('aac_diag_cursor')
    advance = f"'{identities[0]}'"
    for i, identity in reversed(list(enumerate(identities))):
        advance = f"Select_CString(GetVariableSystem.HasValue('aac_diag_cursor', '{identity}'), '{identities[(i+1)%len(identities)]}', {advance})"
    diag_dirty = f"And(Not(EqualTo_string({choose('out')}, '')), Not(EqualTo_string({choose('out')}, {choose('sent')})))"
    voice_dirty = "And(Not(EqualTo_string(GetVariableSystem.Get('aac_pending'), '')), Not(EqualTo_string(GetVariableSystem.Get('aac_pending'), GetVariableSystem.Get('aac_dispatch'))))"
    diag_turn = f"And({diag_dirty}, Or(Not({voice_dirty}), Not(GetVariableSystem.HasValue('aac_diag_previous_kind', 'diag'))))"
    sends = '\n'.join(set_value(f'aac_diag_sent_{identity}',
        f"Select_CString(And(GetVariableSystem.HasValue('aac_transport_kind', 'diag'), GetVariableSystem.HasValue('aac_diag_cursor', '{identity}')), {get('aac_transport_wire')}, {get(f'aac_diag_sent_{identity}')})")
        for identity in identities)
    dirty = f"Or({voice_dirty}, {diag_dirty})"
    kind = f"Select_CString({diag_turn}, 'diag', 'voice')"
    wire = f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'diag'), {choose('out')}, {get('aac_pending')})"
    probe_prepare = ''
    probe_ack = ''
    if collection_probe or collections:
        channels = (('aac_probe_pending', 'aac_probe_initialized_pending', 'aac_probe_entry_pending')
                    if collection_probe else ('aac_collection_pending',))
        if windows:
            channels += ('aac_identity_pending',)
        channel = "''"
        for name in reversed(channels):
            channel = f"Select_CString(Not(EqualTo_string({get(name)}, '')), '{name}', {channel})"
        pending = f"Not(EqualTo_string({channel}, ''))"
        turn = f"And({pending}, Or(Not({dirty}), Not(GetVariableSystem.HasValue('aac_diag_previous_kind', 'probe'))))"
        dirty = f"Or({dirty}, {pending})"
        kind = f"Select_CString({turn}, 'probe', {kind})"
        probe_prepare = set_value('aac_probe_channel', channel)
        message = "''"
        for name in reversed(channels):
            message = f"Select_CString(GetVariableSystem.HasValue('aac_probe_channel', '{name}'), {get(name)}, {message})"
        wire = f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'probe'), {message}, {wire})"
        probe_ack = '\n'.join(set_value(name,
            f"Select_CString(And(GetVariableSystem.HasValue('aac_transport_kind', 'probe'), GetVariableSystem.HasValue('aac_probe_channel', '{name}')), '', {get(name)})")
            for name in channels)
    window_ack = ''
    if windows:
        pending = "Not(EqualTo_string(GetVariableSystem.Get('aac_window_pending'), ''))"
        dirty = f'Or({pending}, {dirty})'
        kind = f"Select_CString({pending}, 'window', {kind})"
        wire = f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'window'), {get('aac_window_pending')}, {wire})"
        window_ack = set_value('aac_window_pending',
            f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'window'), '', {get('aac_window_pending')})")
    return f'''widget = {{
        name = aac_transport size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_transport_off trigger_on_create = yes duration = 0.05 next = aac_transport_on
            on_finish = "[GetVariableSystem.Clear('aac_transport_pulse')]"
            on_finish = "[GetVariableSystem.Clear('aac_emitting')]"
            {set_value('aac_diag_cursor', f"Select_CString(GetVariableSystem.Exists('aac_active'), {advance}, {cursor})")}
        }}
        state = {{ name = aac_transport_on duration = 0.05 next = aac_transport_off
            on_finish = "[GetVariableSystem.Set('aac_transport_pulse', 'yes')]"
        }}
        widget = {{ name = aac_single_emitter size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And(Not(GetVariableSystem.Exists('aac_emitting')), And(GetVariableSystem.Exists('aac_transport_pulse'), And(GetVariableSystem.Exists('aac_active'), {dirty})))]"
            state = {{ name = _show duration = 0.01
                on_finish = "[GetVariableSystem.Set('aac_emitting', 'yes')]"
                {probe_prepare}
                {set_value('aac_transport_kind', kind)}
                {set_value('aac_transport_wire', wire)}
                {set_value('aac_dispatch', f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'voice'), {get('aac_transport_wire')}, {get('aac_dispatch')})")}
                {set_value('aac_pending', f"Select_CString(GetVariableSystem.HasValue('aac_transport_kind', 'voice'), '', {get('aac_pending')})")}
                {sends}
                {set_value('aac_diag_previous_kind', get('aac_transport_kind'))}
                on_finish = "[ExecuteConsoleCommand(GetVariableSystem.Get('aac_transport_wire'))]"
                {window_ack}
                {probe_ack}
            }}
        }}
    }}'''


def select_field(identities: list[str], field: str) -> str:
    value = "''"
    for identity in reversed(identities):
        value = f"Select_CString(GetVariableSystem.HasValue('aac_diag_cursor', '{identity}'), {get(f'aac_diag_{field}_{identity}')}, {value})"
    return value
