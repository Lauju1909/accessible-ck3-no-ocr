"""Navegación territorial en la GUI del lobby, con foco y retorno por identidad."""
from __future__ import annotations

from dataclasses import replace

from geography_inventory import Geography
from geography_projection import candidates
from geography_table import EMPTY, FIELDS, fallback_county, slots
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import Target, callbacks, get, join, set_value
from tutorial import MODIFIERS

SOURCE = 'game/map_data/geographical_regions'
TARGETS = tuple(Target('geography_' + name, 'lobby', 'aac_geo_' + name)
                for name in ('open', 'root', 'up', 'down', 'home', 'end', 'page_up', 'page_down', 'enter', 'back', 'escape'))


def equals(name: str, value: str) -> str:
    return f"GetVariableSystem.HasValue('{name}', '{value}')"


def lobby_present(session: str) -> str:
    return f"And(Not(GetVariableSystem.Exists('aac_bookmarks_active')), And({equals('aac_lobby_session', session)}, And({equals('aac_lobby_active', 'yes')}, Not(GameIsMultiplayer))))"


def lobby_unobstructed(session: str) -> str:
    return f"And({lobby_present(session)}, Not(Or({equals('aac_visible_rules', 'yes')}, {equals('aac_visible_rules_preset', 'yes')})))"


def lobby_active(session: str) -> str:
    return f"And({lobby_unobstructed(session)}, Not({equals('aac_difficulty_busy', 'yes')}))"


def geography_active(session: str) -> str:
    return f"And(Not({equals('aac_lc_open', 'yes')}), And({lobby_active(session)}, And({equals('aac_geo_open', 'yes')}, And({equals('aac_window', 'geography')}, EqualTo_string({get('aac_window_pending')}, '')))))"


def table(field: str, row: str | None = None) -> str:
    """Cada tabla pertenece a un menú. Cargar otro menú no invalida sus filas."""
    return f"GetVariableSystem.Get({join(["'aac_geo_'", get('aac_geo_menu'), "'_'", row or get('aac_geo_cursor'), f"'_{field}'"])})"


def meta(field: str) -> str:
    return f"GetVariableSystem.Get(Concatenate(Concatenate('aac_geo_', {get('aac_geo_menu')}), '_{field}'))"


def guarded(name: str, value: str, event: str = 'on_finish') -> str:
    return set_value(name, f"Select_CString({equals('aac_geo_allowed', 'yes')}, {value}, {get(name)})", event)


def clear_reading(event: str = 'onclick') -> str:
    return '\n'.join(guarded(name, value, event) for name, value in (
        ('aac_bm_pending', "''"), ('aac_semantic_signature', "''"), ('aac_difficulty_notice', "''"),
        ('aac_geo_leaf', "''"), ('aac_lc_request', "''"), ('aac_lc_status', "''"), ('aac_lc_described', "''")))


def _set_at(key: str, value: str) -> str:
    """Escritura con nombre calculado: el cargador redirige a aac_geo_void_* lo que no debe tocar."""
    return f'on_finish = "[GetVariableSystem.Set({key}, {value})]"'


def loaders(geography: Geography, session: str) -> str:
    """Un único cargador para todos los menús (0.7.12; docs/memoria-vestibulo-0.7.12.md).

    Lee las filas del menú pedido de la localización (geography_table) y escribe las
    mismas variables aac_geo_<menú>_* que los 1.290 estados anteriores: recuento,
    primera y última fila, y por fila clave, tipo, hijo, origen, presencia, posición y
    saltos. Los ducados con titular se listan; los condados de un ducado vacante van
    al final (geography_projection.candidates). Todo nombre de variable o clave de
    localización tiene un respaldo válido: Select_CString no cortocircuita.
    """
    top, county = slots(geography), fallback_county(geography)
    menu = get('aac_geo_loading')
    gate = (f"And({geography_active(session)}, And(Not(EqualTo_string({menu}, '')), "
            f"EqualTo_string({get('aac_geo_menu')}, {menu})))")
    allowed = equals('aac_geo_allowed', 'yes')
    salt = f"Localize(Select_CString({allowed}, Concatenate('aac_gs_', {menu}), 'aac_gs_void'))"
    count, first, last = get('aac_geo_cnt'), get('aac_geo_fst'), get('aac_geo_lst')
    out = get('aac_geo_mp')
    statements = [
        set_value('aac_geo_allowed', f"Select_CString({gate}, 'yes', '')"),
        set_value('aac_geo_lp', f"Select_CString({allowed}, {join(["'aac_g'", salt, "'_'", menu, "'_'"])}, 'aac_g_vm_')"),
        set_value('aac_geo_mp', f"Select_CString({allowed}, {join(["'aac_geo_'", menu, "'_'"])}, 'aac_geo_void_')"),
        set_value('aac_geo_ln', f"Localize(Concatenate({get('aac_geo_lp')}, 'n'))"),
        set_value('aac_geo_alive', f"Select_CString(And({allowed}, Not(EqualTo_string({get('aac_geo_ln')}, '0'))), 'yes', '')"),
        set_value('aac_geo_cnt', "'0'"), set_value('aac_geo_fst', "''"), set_value('aac_geo_lst', "''"),
    ]
    # Ninguna casilla conserva una fila de una carga anterior del mismo menú.
    statements += [_set_at(join([out, f"'slot_{k}'"]), "''") for k in range(1, top + 1)]
    row_field = {field: f"Localize(Concatenate({get('aac_geo_r')}, '{field}'))" for field in FIELDS}
    key, kind, child, origin = (get('aac_geo_r' + field) for field in FIELDS)
    title = f"Select_CString(EqualTo_string({kind}, 'duchy'), {key}, Select_CString(EqualTo_string({origin}, '{EMPTY}'), '{county}', {origin}))"
    vacant = f'And(GetTitleByKey({title}).IsValid, Not(GetTitleByKey({title}).HasHolder))'
    presence = (f"Select_CString(EqualTo_string({kind}, 'duchy'), Select_CString({vacant}, '', 'yes'), "
                f"Select_CString(EqualTo_string({origin}, '{EMPTY}'), 'yes', Select_CString({vacant}, 'yes', '')))")
    identity = get('aac_geo_id')
    for i in range(1, top + 1):
        alive = equals('aac_geo_alive', 'yes')
        here = equals(f'aac_geo_p{i}', 'yes')
        row = get(f'aac_geo_w{i}')
        statements += [set_value('aac_geo_r', f"Select_CString({alive}, Concatenate({get('aac_geo_lp')}, '{i}_'), 'aac_g_void_')")]
        statements += [set_value('aac_geo_r' + field, value) for field, value in row_field.items()]
        statements += [
            set_value('aac_geo_id', f"Select_CString(EqualTo_string({kind}, 'region'), Concatenate('region_', {key}), {key})"),
            set_value(f'aac_geo_w{i}', f"Select_CString({alive}, {join([out, identity, "'_'"])}, 'aac_geo_void_')"),
            set_value(f'aac_geo_p{i}', f"Select_CString({alive}, {presence}, '')"),
            _set_at(f"Concatenate({row}, 'present')", get(f'aac_geo_p{i}')),
            set_value('aac_geo_cnt', f"Select_CString({here}, Localize(Concatenate('aac_g_next_', {count})), {count})"),
            _set_at(f"Select_CString({here}, {join([out, "'slot_'", count])}, 'aac_geo_void_slot')", identity),
            set_value('aac_geo_fst', f"Select_CString(And({here}, EqualTo_string({first}, '')), {identity}, {first})"),
            set_value('aac_geo_lst', f"Select_CString({here}, {identity}, {last})"),
            _set_at(f"Concatenate({row}, 'key')", key),
            _set_at(f"Concatenate({row}, 'kind')", kind),
            _set_at(f"Concatenate({row}, 'child')", f"Select_CString(EqualTo_string({child}, '{EMPTY}'), '', {child})"),
            _set_at(f"Concatenate({row}, 'origin')", f"Select_CString(EqualTo_string({origin}, '{EMPTY}'), '', {origin})"),
            set_value(f'aac_geo_q{i}', f"Select_CString({here}, {count}, '')"),
            _set_at(f"Concatenate({row}, 'position')", get(f'aac_geo_q{i}')),
            set_value('aac_geo_alive', f"Select_CString(EqualTo_string({get('aac_geo_ln')}, '{i}'), '', {get('aac_geo_alive')})"),
        ]
    statements += [_set_at(f"Concatenate({out}, '{name}')", value)
                   for name, value in (('count', count), ('first', first), ('last', last))]
    # Saltos: la casilla destino o, si está vacía o la fila no está, la última fila.
    for i in range(1, top + 1):
        here = equals(f'aac_geo_p{i}', 'yes')
        for name, short in (('up', 'up'), ('down', 'dn'), ('page_up', 'pu'), ('page_down', 'pd')):
            target = f"Localize(Concatenate('aac_g_{short}_', Select_CString({here}, {get(f'aac_geo_q{i}')}, '1')))"
            slot = f'GetVariableSystem.Get({join([out, "'slot_'", target])})'
            statements.append(_set_at(f"Concatenate({get(f'aac_geo_w{i}')}, '{name}')",
                                      f"Select_CString(Or(Not({here}), EqualTo_string({slot}, '')), {last}, {slot})"))
    statements += [guarded('aac_geo_cursor', f"Select_CString(Or(EqualTo_string({get('aac_geo_cursor')}, ''), EqualTo_string({table('position')}, '')), {meta('first')}, {get('aac_geo_cursor')})"),
                   guarded('aac_geo_loaded', menu), guarded('aac_geo_loading', "''")]
    return f"state = {{ name = aac_geo_load duration = 0.01 {' '.join(statements)} }}"


def ready(session: str) -> str:
    return (f"And({geography_active(session)}, And(Not(EqualTo_string({get('aac_geo_loaded')}, '')), "
            f"And(EqualTo_string({get('aac_geo_loaded')}, {get('aac_geo_menu')}), EqualTo_string({get('aac_geo_action')}, ''))))")


def keyboard(session: str, region_count: int) -> str:
    valid_regions = f"EqualTo_int32(GetDataModelSize(GetAllGeographicalRegions), '(int32){region_count}')"
    gate = f"And({MODIFIERS}, And({ready(session)}, {valid_regions}))"
    result = []
    keys = {'root': '_g', 'up': '_up', 'down': '_down', 'home': '_home', 'end': '_end',
            'page_up': 'zoom_out', 'page_down': 'zoom_in', 'enter': 'confirm',
            'back': '_backspace', 'escape': 'close_window'}
    for action, shortcut in keys.items():
        action_gate = gate
        if action in ('back', 'escape', 'root'):
            # Siempre se puede salir, incluso de una lista vacía o no disponible.
            action_gate = f"And({MODIFIERS}, And({geography_active(session)}, EqualTo_string({get('aac_geo_action')}, '')))"
        changes: list[tuple[str, str]] = []
        if action in ('up', 'down', 'page_up', 'page_down'):
            changes.append(('aac_geo_cursor', table(action)))
        elif action in ('home', 'end'):
            changes.append(('aac_geo_cursor', meta('first' if action == 'home' else 'last')))
        elif action == 'root':
            changes += [('aac_geo_menu', "'root'"), ('aac_geo_cursor', "''"), ('aac_geo_loaded', "''"),
                        ('aac_geo_loading', "''")]
        else:
            changes += [('aac_geo_action', f"'{action}'"), ('aac_geo_action_menu', get('aac_geo_menu')),
                        ('aac_geo_action_cursor', get('aac_geo_cursor')),
                        ('aac_geo_action_generation', get('aac_generation'))]
        statements = set_value('aac_geo_allowed', f"Select_CString({action_gate}, 'yes', '')", 'onclick')
        statements += '\n' + callbacks(next(t for t in TARGETS if t.identity == 'geography_' + action), session)
        statements += '\n' + clear_reading()
        statements += '\n' + '\n'.join(guarded(name, value, 'onclick') for name, value in changes)
        result.append(f'''button = {{ name = aac_geo_{action} size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{action_gate}]" {statements} }}''')
    # No dejar pasar las combinaciones que confirmarían el inicio de campaña.
    result.append(f'''button = {{ name = aac_geo_alt_confirm_guard size = {{ 1 1 }} alpha = 0
        shortcut = confirm_2 enabled = "[{geography_active(session)}]" onclick = "[NOP]" }}''')
    return '\n'.join(result)


def actions(session: str) -> str:
    valid = (f"And({geography_active(session)}, And(EqualTo_string({get('aac_geo_action_menu')}, {get('aac_geo_menu')}), "
             f"And(EqualTo_string({get('aac_geo_action_cursor')}, {get('aac_geo_cursor')}), EqualTo_string({get('aac_geo_action_generation')}, {get('aac_generation')}))))")
    result = []
    # Las mutaciones se realizan tras el despacho de la tecla, en un solo receptor.
    for action in ('enter', 'back', 'escape'):
        gate = f"And({valid}, {equals('aac_geo_action', action)})"
        statements = [set_value('aac_geo_allowed', f"Select_CString({gate}, 'yes', '')")]
        if action == 'enter':
            child = table('child')
            statements += [guarded('aac_geo_destination', child),
                           guarded('aac_geo_leaf', f"Select_CString(EqualTo_string({child}, ''), 'yes', '')")]
            # La vuelta se guarda por ruta de menú y elemento, nunca por índice.
            for field, value in (('parent_menu', get('aac_geo_menu')), ('parent_cursor', get('aac_geo_cursor'))):
                key = join(["'aac_geo_'", get('aac_geo_destination'), f"'_{field}'"])
                statements.append(f'''on_finish = "[GetVariableSystem.Set({key}, Select_CString(And({equals('aac_geo_allowed', 'yes')}, Not(EqualTo_string({get('aac_geo_destination')}, ''))), {value}, GetVariableSystem.Get({key})))]"''')
            statements += [guarded('aac_geo_menu', f"Select_CString({equals('aac_geo_leaf', 'yes')}, {get('aac_geo_menu')}, {get('aac_geo_destination')})"),
                           guarded('aac_geo_cursor', f"Select_CString({equals('aac_geo_leaf', 'yes')}, {get('aac_geo_cursor')}, '')"),
                           guarded('aac_geo_loaded', f"Select_CString({equals('aac_geo_leaf', 'yes')}, {get('aac_geo_loaded')}, '')")]
        else:
            statements += [guarded('aac_geo_destination', meta('parent_menu')),
                           guarded('aac_geo_restore', meta('parent_cursor')),
                           guarded('aac_geo_open', f"Select_CString({equals('aac_geo_menu', 'root')}, '', 'yes')"),
                           guarded('aac_geo_menu', get('aac_geo_destination')),
                           guarded('aac_geo_cursor', get('aac_geo_restore')),
                           guarded('aac_geo_loaded', "''"), guarded('aac_geo_loading', "''")]
        statements += [set_value('aac_geo_action', "''"), set_value('aac_semantic_signature', "''")]
        result.append(f'''widget = {{ name = aac_geo_deferred_{action} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{gate}]" state = {{ name = _show duration = 0.01 {' '.join(statements)} }} }}''')
    return '\n'.join(result)


def publications(geography: Geography, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    base = SemanticControl('geography', 'row', 'text', "''", SOURCE, actions=('activate',))
    identity = join(["'aac_geography/'", get('aac_geo_menu'), "'/'", get('aac_geo_cursor')])
    contracts = {f'aac_geography/{menu.key}/{row.entry.identity}': base.contract()
                 for menu in geography.menus.values() for row in candidates(geography, menu)}
    position = join([table('position'), "' de '", meta('count')])
    notice = f"Select_CString({equals('aac_geo_leaf', 'yes')}, 'Último nivel. ', '')"
    title_kind = f"Select_CString(EqualTo_string({table('kind')}, 'kingdom'), 'Reino. ', Select_CString(EqualTo_string({table('kind')}, 'duchy'), 'Ducado. ', 'Condado. '))"
    widgets = []
    counts_ok = f"EqualTo_int32(GetDataModelSize(GetAllGeographicalRegions), '(int32){len(geography.regions)}')"
    normal = f"And(And({ready(session)}, {counts_ok}), Not(Or({equals('aac_lc_described', 'yes')}, {equals('aac_lc_status', 'failed')})))"
    is_region = f"EqualTo_string({table('kind')}, 'region')"
    # Las promociones pueden evaluarse incluso ocultas. Mantener un contexto
    # válido de su propio tipo; solo la fila enfocada y preparada puede emitir.
    region_key = f"Select_CString(And({normal}, {is_region}), {table('key')}, '{next(iter(geography.regions))}')"
    county = next((key for key in geography.titles if key.startswith('c_')), None)
    if county is None:
        raise ValueError('No hay títulos de condado para enlazar el contexto geográfico.')
    title_key = f"Select_CString(And({normal}, And(Not({is_region}), Not(EqualTo_string({table('key')}, '')))), {table('key')}, '{county}')"
    origin_key = f"Select_CString(EqualTo_string({table('origin')}, ''), '{county}', {table('origin')})"
    origin_text = join(["' ('", f'GetTitleByKey({origin_key}).GetNameNoTooltip', "').'"])
    origin = f"Select_CString(EqualTo_string({table('origin')}, ''), '', {origin_text})"
    for kind, context, label in (
        ('region', f'GetGeographicalRegion({region_key})', 'GeographicalRegion.GetNameNoTooltip'),
        ('title', f'GetTitleByKey({title_key})', 'Title.GetNameNoTooltip'),
    ):
        condition = f"EqualTo_string({table('kind')}, 'region')"
        if kind == 'title':
            condition = f"And(Not({condition}), Not(EqualTo_string({get('aac_geo_cursor')}, '')))"
        row_gate = f'And({normal}, {condition})'
        region_label = f"Select_CString({equals('aac_geo_menu', 'root')}, 'Región. ', 'Subregión. ')"
        names = join([region_label if kind == 'region' else title_kind, label])
        control = replace(base, key=kind, name=names, value=position, description=notice)
        content = ''
        if kind == 'region':
            content = publisher(control, session, identity_expression=identity, focus_expression=row_gate)
        else:
            for suffix, available, value in (
                ('holder', 'And(Title.IsValid, Title.HasHolder)', join(["'Titular: '", 'Title.GetHolder.GetUINameNoTooltip', "'.'", origin, "' '", position])),
                ('vacant', 'And(Title.IsValid, Not(Title.HasHolder))', join(["'Sin titular.'", origin, "' '", position])),
                ('unavailable', 'Not(Title.IsValid)', "'Título no disponible en esta fecha.'"),
            ):
                # Es una entrada del navegador: se puede entrar en sus
                # subdivisiones aunque este título no exista en la fecha.
                item = replace(control, key=suffix, value=value,
                               name=names if suffix != 'unavailable' else join([title_kind, table('key')]))
                content += publisher(item, session, identity_expression=identity, focus_expression=f'And({row_gate}, {available})')
        widgets.append(f'''widget = {{ name = aac_geo_{kind}_context size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{row_gate}]" datacontext = "[{context}]" {content} }}''')
    for key, message, condition in (
        ('loading', 'Cargando la lista de regiones y territorios.', f"And({counts_ok}, Not(EqualTo_string({get('aac_geo_loaded')}, {get('aac_geo_menu')})))"),
        ('empty', 'Esta región no contiene subregiones ni reinos, ducados o condados terrestres. Retroceso vuelve a la lista anterior.', f"And({normal}, EqualTo_string({meta('count')}, '0'))"),
        ('incompatible', 'Las regiones del juego no coinciden con el contrato instalado. Retroceso permite volver.', f'Not({counts_ok})'),
    ):
        control = replace(base, key=key, name="'Exploración geográfica'", value=f"'{message}'", actions=())
        contracts[control.identity] = control.contract()
        widgets.append(publisher(control, session, focus_expression=f'And({geography_active(session)}, {condition})'))
    return '\n'.join(widgets), contracts


def build(geography: Geography, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    from lobby_character import build as build_character
    widgets, contracts = publications(geography, session)
    character_widgets, character_contracts = build_character(geography, session)
    contracts.update(character_contracts)
    needs_load = f"And({geography_active(session)}, And(Not(EqualTo_string({get('aac_geo_menu')}, {get('aac_geo_loaded')})), EqualTo_string({get('aac_geo_loading')}, '')))"
    requester = f'''widget = {{ name = aac_geo_request_menu size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{needs_load}]" state = {{ name = _show duration = 0.01
            {set_value('aac_geo_allowed', f"Select_CString({needs_load}, 'yes', '')")}
            {guarded('aac_geo_loading', get('aac_geo_menu'))}
            on_finish = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({equals('aac_geo_allowed', 'yes')}, 'aac_geo_load', 'aac_geo_noop'))]"
        }} }}'''
    panel = f'''window = {{ name = aac_geography_window size = {{ 620 160 }} parentanchor = top|hcenter
        position = {{ 0 80 }} layer = windows_layer modal = yes modality = all
        visible = "[And({equals('aac_geo_open', 'yes')}, Not(Or({equals('aac_visible_rules', 'yes')}, {equals('aac_visible_rules_preset', 'yes')})))]" using = Window_Background
        text_multi = {{ position = {{ 20 20 }} size = {{ 580 120 }}
            raw_text = "[Select_CString({equals('aac_lc_open', 'yes')}, 'Ficha del gobernante. Arriba y Abajo recorren campos; Re Pág y Av Pág cambian de categoría. Alt+V repite; Shift+V lee su información. Ctrl+Intro empieza con el personaje seleccionado. Escape vuelve al territorio.', 'Exploración geográfica. Arriba y Abajo recorren. Intro entra. Retroceso vuelve. Alt+V selecciona al titular y abre su ficha; Shift+V selecciona y lee su información. Ctrl+Intro empieza con el personaje seleccionado. Escape vuelve.')]" }}
        widget = {{ name = aac_geography_controller size = {{ 1 1 }} alwaystransparent = yes
            state = {{ name = aac_geo_noop duration = 0.01 }}
            {keyboard(session, len(geography.regions))} {actions(session)} {widgets} {requester} {loaders(geography, session)} {character_widgets}
        }}
    }}'''
    return panel, contracts
