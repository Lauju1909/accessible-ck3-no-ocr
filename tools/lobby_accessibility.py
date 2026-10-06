"""Entrada nativa a Elegir otro personaje y superficie geográfica del lobby."""
from __future__ import annotations

from geography_inventory import Geography
from geography_gui import TARGETS as GEO_TARGETS, build, equals, lobby_active, lobby_present, lobby_unobstructed
from lobby_options import TARGETS as OPTION_TARGETS, build as build_options
from lobby_character import TARGETS as CHARACTER_TARGETS
from gui_source import apply_edits, parse
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import Target, callbacks, get, join, set_value, transport
from tutorial import MODIFIERS
from window_navigation import active

SOURCE = 'game/gui/multiplayer_lobby.gui'
TYPES = 'game/gui/multiplayer_types.gui'
CHOOSE = Target('choose_other', 'bookmarks', 'aac_choose_other_enter')
TARGETS = (CHOOSE, *GEO_TARGETS, *CHARACTER_TARGETS, *OPTION_TARGETS)


def adapt_bookmarks(source: str, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    button = next(b for b in root.descendants() if b.get('name') == 'pick_any_character_button')
    native = [p for p in button.properties if p.key == 'onclick']
    expected = [f"[PdxGuiTriggerAllAnimations('{name}')]" for name in
                ('bookmarks_game_start', 'bookmarks_hide_selected_character', 'bookmarks_game_start_any_character')]
    if [p.value for p in native] != expected or button.get('enabled') != '[GameSetup.IsCurrentBookmarkPlayable]':
        raise ValueError('La acción nativa de Elegir otro personaje ha cambiado.')
    focus = f"And({active('bookmarks')}, {equals('aac_bookmarks_focus', 'other')})"
    gate = f"And({MODIFIERS}, And({active('bookmarks')}, And(GameSetup.IsCurrentBookmarkPlayable, Not({equals('aac_choose_busy', 'yes')}))))"
    request = '\n'.join((
        set_value('aac_choose_pending', f"Select_CString({gate}, 'yes', '')", 'onclick'),
        set_value('aac_choose_generation', get('aac_generation'), 'onclick'),
    ))
    edits = [(p.start, p.end, '') for p in native]
    edits.append((button.closing, button.closing, '\n' + callbacks(CHOOSE, session) + request))
    enabled = next(p for p in button.properties if p.key == 'enabled')
    edits.append((enabled.start, enabled.end, f'enabled = "[{gate}]"'))
    guard = next(b for b in root.descendants() if b.get('name') == 'aac_bookmarks_block_confirm')
    enabled = next(p for p in guard.properties if p.key == 'enabled')
    edits.append((enabled.start, enabled.end, f'enabled = "[And({enabled.value[1:-1]}, Not({focus}))]"'))
    control = SemanticControl('bookmarks', 'other', 'button', "'Elegir otro personaje'",
                              'game/gui/frontend_bookmarks.gui:1008', value='GameSetup.GetSelectedDate.GetStringLong',
                              description="'Intro abre el mapa de elección. Dentro, G abre las regiones y Retroceso vuelve por los niveles.'",
                              enabled='GameSetup.IsCurrentBookmarkPlayable', actions=('activate',))
    execute = f"And({gate}, And({equals('aac_choose_pending', 'yes')}, EqualTo_string({get('aac_choose_generation')}, {get('aac_generation')})))"
    allowed = equals('aac_choose_allowed', 'yes')
    mutations = '\n'.join(set_value(name, f"Select_CString({allowed}, {value}, {get(name)})")
        for name, value in (('aac_choose_pending', "''"), ('aac_choose_busy', "'yes'"),
                            ('aac_lobby_requested', f"'{session}'"), ('aac_lobby_active', "'yes'"), ('aac_bm_pending', "''"),
                            ('aac_collection_pending', "''")))
    # Este indicador usa Exists, por lo que Set('', ...) no lo desactiva.
    mutations += f'''\non_finish = "[GetVariableSystem.Clear(Select_CString({allowed}, 'aac_bookmarks_active', 'aac_choose_unused'))]"'''
    native_dispatch = '\n'.join(
        f'on_finish = "[PdxGuiTriggerAllAnimations(Select_CString({allowed}, \'{name}\', \'aac_choose_noop\'))]"'
        for name in ('bookmarks_game_start', 'bookmarks_hide_selected_character', 'bookmarks_game_start_any_character'))
    worker = f'''widget = {{ name = aac_choose_other_dispatch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{execute}]" state = {{ name = _show duration = 0.01
            {set_value('aac_choose_allowed', f"Select_CString({execute}, 'yes', '')")}
            {mutations} {native_dispatch}
        }} }}'''
    enter = f'''button = {{ name = aac_choose_other_enter size = {{ 1 1 }} alpha = 0
        shortcut = confirm enabled = "[And({gate}, {focus})]" {request} }}'''
    show = next(b for b in root.children if b.kind == 'state' and b.get('name') == '_show')
    edits.append((show.closing, show.closing, '\n' + '\n'.join(set_value(name, "''", 'on_start')
        for name in ('aac_choose_pending', 'aac_choose_busy', 'aac_lobby_active', 'aac_lobby_requested', 'aac_geo_open'))))
    edits.append((root.closing, root.closing, 'state = { name = aac_choose_noop duration = 0.01 }'
                  + worker + enter + publisher(control, session, focus_expression=focus)))
    return apply_edits(source, edits), {control.identity: control.contract()}


def observers(session: str) -> str:
    result = []
    for window in ('lobby', 'geography', 'lobby_character', 'rules', 'rules_preset'):
        condition = equals('aac_geo_open', 'yes')
        if window == 'lobby':
            condition = f'Not({condition})'
        elif window == 'geography':
            condition = f"And({condition}, Not({equals('aac_lc_open', 'yes')}))"
        else:
            condition = f"And({condition}, {equals('aac_lc_open', 'yes')})"
        gate = f'And({lobby_unobstructed(session)}, {condition})'
        path = 'lobby>geography' if window == 'geography' else 'lobby'
        if window == 'lobby_character':
            path = 'lobby>geography>lobby_character'
        path_expression = f"'{path}'"
        if window in ('rules', 'rules_preset'):
            modal = equals('aac_visible_rules_preset', 'yes')
            if window == 'rules':
                modal = f'Not({modal})'
            gate = f"And({lobby_present(session)}, And({equals('aac_visible_rules', 'yes')}, {modal}))"
            origin = f"Select_CString({equals('aac_geo_open', 'yes')}, Select_CString({equals('aac_lc_open', 'yes')}, 'lobby>geography>lobby_character', 'lobby>geography'), 'lobby')"
            suffix = '>rules>rules_preset' if window == 'rules_preset' else '>rules'
            path_expression = f"Concatenate({origin}, '{suffix}')"
        initialize = f"And({gate}, Not({equals('aac_window', window)}))"
        allowed = equals('aac_lobby_observer_allowed', 'yes')
        statements = set_value('aac_lobby_observer_allowed', f"Select_CString({initialize}, 'yes', '')")
        statements += '\n' + '\n'.join(set_value(name, f"Select_CString({allowed}, {value}, {get(name)})") for name, value in (
            ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"),
            ('aac_revision', "'r'"), ('aac_window', f"'{window}'"), ('aac_stack', path_expression),
            ('aac_bm_pending', "''"), ('aac_bm_dispatch', "''"), ('aac_semantic_signature', "''"),
            ('aac_geo_action', "''"), ('aac_geo_loading', "''"),
            ('aac_identity_pending', "''"), ('aac_collection_pending', "''"),
            ('aac_difficulty_notice', "''"), ('aac_difficulty_busy', "''"),
            ('aac_rules_focus', f"Select_CString(EqualTo_string({get('aac_rules_focus')}, ''), 'summary', {get('aac_rules_focus')})"),
            ('aac_rules_preset_focus', f"Select_CString(EqualTo_string({get('aac_rules_preset_focus')}, ''), 'summary', {get('aac_rules_preset_focus')})"),
        ))
        message = join([f"'help help AACW1|{session}|'", get('aac_generation'), "'|r|'", get('aac_stack'), "'|AAC_END| " + 'x'*8192 + "'"])
        statements += '\n' + set_value('aac_window_pending', f"Select_CString({allowed}, {message}, {get('aac_window_pending')})")
        result.append(f'''widget = {{ name = aac_lobby_observer_{window} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{gate}]" state = {{ name = _show duration = 0.01 {statements} }}
            state = {{ name = aac_lobby_observe_{window} trigger_on_create = yes duration = 0.01 {statements} }} }}''')
    return '\n'.join(result)


def load_marker(session: str, phase: str) -> str:
    return join([f"'help help AAC_LOBBY1|{session}|{phase}|'",
        get('aac_lobby_requested'), "'|'", get('aac_lobby_session'), "'|'",
        get('aac_lobby_active'), "'|'", get('aac_generation'), "'|'",
        f"Select_CString(GameIsMultiplayer, 'multi', 'single')", "'|AAC_END| " + 'x' * 8192 + "'"])


def adapt_lobby(source: str, geography: Geography, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    tree = parse(source)
    root = next(b for b in tree.children if b.kind == 'JominiMultiplayerLobby')
    edits = []
    # Inicialización local a la superficie que realmente está presente.
    # No depender de una marca escrita antes de cargar el mapa.
    initialization = [('aac_lobby_session', f"'{session}'"),
                      ('aac_lobby_active', "Select_CString(Not(GameIsMultiplayer), 'yes', '')")]
    initialization += [(name, "''") for name in ('aac_geo_open', 'aac_geo_action', 'aac_geo_menu', 'aac_geo_cursor',
        'aac_geo_loaded', 'aac_geo_loading', 'aac_bm_pending', 'aac_bm_dispatch',
        'aac_collection_pending', 'aac_identity_pending', 'aac_window_pending', 'aac_geo_leaf',
        'aac_lc_open', 'aac_lc_request', 'aac_lc_title', 'aac_lc_person', 'aac_lc_status', 'aac_lc_described',
        'aac_difficulty_busy', 'aac_difficulty_notice', 'aac_difficulty_phase',
        'aac_start_busy', 'aac_start_held', 'aac_start_notice', 'aac_start_message')]
    # En a6ceeec0 oncreate ocurrió, pero _show no se ejecutó al nacer
    # el widget visible. Preparar después de construir sus hijos, mediante
    # un estado automático explícito. El retraso deja a los observadores
    # inicialmente inactivos y provoca una transición real a visible.
    init_gate = f"And({equals('aac_lobby_live', 'yes')}, And(Not(GameIsMultiplayer), Not({lobby_present(session)})))"
    allowed = equals('aac_lobby_init_allowed', 'yes')
    initialize = set_value('aac_lobby_init_allowed', f"Select_CString({init_gate}, 'yes', '')")
    initialize += '\n' + '\n'.join(set_value(k, f"Select_CString({allowed}, {v}, {get(k)})")
                                     for k, v in initialization)
    for name in ('aac_bookmarks_active', 'aac_active'):
        initialize += f'\non_finish = "[GetVariableSystem.Clear(Select_CString({allowed}, \'{name}\', \'aac_lobby_unused\'))]"'
    cleanup = '\n'.join(set_value(k, "''", 'on_start') for k in
        ('aac_lobby_live', 'aac_lobby_active', 'aac_lobby_requested', 'aac_geo_open', 'aac_geo_action', 'aac_bm_pending', 'aac_window_pending', 'aac_lc_open', 'aac_lc_request', 'aac_difficulty_busy', 'aac_difficulty_notice'))
    # El override original vuelve al menú principal; no sustituirlo por GoBack.
    back = next(b for b in root.children if b.kind == '"lobby_view_back_onclick"')
    if back.get('onclick') != '[ReturnToMenu]':
        raise ValueError('Acción de retorno del lobby no reconocida.')
    callback = next(p for p in back.properties if p.key == 'onclick')
    edits.append((callback.start, callback.start, set_value('aac_return_main', "'yes'", 'onclick') + '\n'))
    panel, contracts = build(geography, session)
    options, option_contracts = build_options(source, session)
    contracts.update(option_contracts)
    map_options = ''
    for window in ('geography', 'lobby_character'):
        widget, option_contracts = build_options(source, session, window)
        map_options += widget
        contracts.update(option_contracts)
    controller = next(b for b in parse(panel).descendants() if b.get('name') == 'aac_geography_controller')
    panel = apply_edits(panel, [(controller.closing, controller.closing, map_options)])
    summary = SemanticControl('lobby', 'summary', 'text', "'Elegir otro personaje'", SOURCE,
        value="'G abre todas las regiones. Usa Arriba y Abajo para recorrer, Intro para entrar y Retroceso para volver. X aumenta la dificultad y Z la reduce. Alt+R abre Reglas. Ctrl+Intro empieza con el personaje seleccionado. Escape sale al menú principal.'")
    contracts[summary.identity] = summary.contract()
    base_gate = f"And({lobby_active(session)}, And({equals('aac_window', 'lobby')}, And(Not({equals('aac_geo_open', 'yes')}), EqualTo_string({get('aac_window_pending')}, ''))))"
    open_gate = f'And({MODIFIERS}, {base_gate})'
    changes = [('aac_geo_allowed', f"Select_CString({open_gate}, 'yes', '')")]
    open_statements = set_value(*changes[0], 'onclick')
    for name, value in (('aac_geo_menu', "'root'"), ('aac_geo_cursor', "''"), ('aac_geo_loaded', "''"),
                        ('aac_geo_loading', "''"), ('aac_geo_leaf', "''"), ('aac_geo_open', "'yes'"), ('aac_difficulty_notice', "''")):
        open_statements += '\n' + set_value(name, f"Select_CString({equals('aac_geo_allowed', 'yes')}, {value}, {get(name)})", 'onclick')
    open_button = f'''button = {{ name = aac_geo_open size = {{ 1 1 }} alpha = 0 shortcut = _g
        enabled = "[{open_gate}]" {callbacks(GEO_TARGETS[0], session)} {open_statements} }}'''
    # Transporte ya probado, con emisor propio de esta superficie efectiva.
    wire = transport(collections=True, windows=True, extra_targets=TARGETS).replace('aac_transport', 'aac_bm_transport').replace('aac_single_emitter', 'aac_lobby_emitter')
    for old, new in (('aac_pending', 'aac_bm_pending'), ('aac_dispatch', 'aac_bm_dispatch'),
                     ('aac_emitting', 'aac_bm_emitting'), ('aac_active', 'aac_lobby_active')):
        wire = wire.replace(old, new)
    wire = wire.replace("GetVariableSystem.Exists('aac_lobby_active')", equals('aac_lobby_active', 'yes'))
    guard = f'''button = {{ name = aac_lobby_confirm_guard size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[{base_gate}]" onclick = "[NOP]" }}'''
    # La instancia de un tipo recibe su contenido mediante un bloque explícito
    # de la plantilla. El ciclo de vida pertenece al widget insertado.
    content = observers(session) + publisher(summary, session, focus_expression=base_gate) + open_button + guard + panel + options + wire
    bridge = f'''blockoverride "aac_lobby_accessibility" {{
        widget = {{ name = aac_lobby_bridge size = {{ 100% 100% }} alwaystransparent = yes
            visible = "[Not(GameIsMultiplayer)]"
            oncreate = "[ExecuteConsoleCommand({load_marker(session, 'created')})]"
            {set_value('aac_lobby_live', "'yes'", 'oncreate')}
            {set_value('aac_lobby_session', "''", 'oncreate')}
            {set_value('aac_lobby_active', "''", 'oncreate')}
            state = {{ name = aac_lobby_initialize trigger_on_create = yes duration = 0.05
                {initialize}
                on_finish = "[ExecuteConsoleCommand(Select_CString({allowed}, {load_marker(session, 'initialized')}, {load_marker(session, 'initialization_skipped')}))]"
            }}
            state = {{ name = _show duration = 0.01
                {set_value('aac_lobby_live', "'yes'", 'on_start')}
                on_finish = "[PdxGuiWidget.TriggerAnimation('aac_lobby_initialize')]"
            }}
            state = {{ name = _hide duration = 0.01 {cleanup} }}
            {content}
        }}
    }}'''
    edits.append((root.closing, root.closing, bridge))
    return apply_edits(source, edits), contracts


def adapt_types(source: str) -> str:
    tree = parse(source)
    edits = []
    root = next(b for b in tree.descendants()
                if source[max(0, b.opening - 60):b.opening].strip().endswith('type JominiMultiplayerLobby = widget'))
    edits.append((root.closing, root.closing, '\nblock "aac_lobby_accessibility" {}\n'))
    back = next(b for b in tree.descendants()
                if source[max(0, b.opening - 60):b.opening].strip().endswith('type JominiLobbyViewBack = vbox'))
    button = next(b for b in back.descendants() if b.kind == 'button_standard_back')
    prop = next(p for p in button.properties if p.key == 'enabled')
    blocked = f"Or({equals('aac_geo_open', 'yes')}, Or({equals('aac_visible_rules', 'yes')}, Or({equals('aac_visible_rules_preset', 'yes')}, {equals('aac_difficulty_busy', 'yes')})))"
    settled = f"Or(Not({equals('aac_lobby_active', 'yes')}), And({equals('aac_window', 'lobby')}, EqualTo_string({get('aac_window_pending')}, '')))"
    edits.append((prop.start, prop.end, f'enabled = "[And({prop.value[1:-1]}, And(Not({blocked}), {settled}))]"'))
    starts = [
        b for b in tree.descendants() if any(p.key == 'onclick' and p.value in ('[LobbyView.Start]', '[LobbyView.Ready]') for p in b.properties)]
    if len(starts) != 2:
        raise ValueError('Botones de inicio del lobby no reconocidos.')
    for button in starts:
        prop = next(p for p in button.properties if p.key == 'enabled')
        edits.append((prop.start, prop.end, f'enabled = "[And({prop.value[1:-1]}, GameIsMultiplayer)]"'))
    return apply_edits(source, edits)
