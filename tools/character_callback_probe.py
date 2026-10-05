"""Sonda optativa de carga y Alt+D; no consulta ni selecciona personajes."""
from __future__ import annotations

from gui_source import apply_edits, parse
from shortcut_diagnostics import LIMIT, Target, command, context, get, separated, set_value
from window_navigation import active

VERSION = '0.1.24-character-callback-probe.1'
TARGET = Target('character_probe_key', 'bookmarks', 'aac_character_probe_key')


def contract(session: str) -> dict[str, object]:
    return dict(enabled=True, protocol='AACD1', target=TARGET.identity,
                marker=f'character-callback-probe-1:{session}',
                mode='installed-keyboard-entry', starts_campaign=False,
                reads_character_fields=False, automatic_input=False,
                shortcut='Alt+D', base_version='0.1.24-experimental')


def enabled() -> str:
    return f'And({active("bookmarks")}, Not(Or(IsCtrlDown, IsShiftDown)))'


def additions(session: str) -> tuple[str, str]:
    marker = str(contract(session)['marker'])
    same = f"GetVariableSystem.HasValue('aac_character_probe_session', '{session}')"
    fields = ('count', 'overflow', 'callback', 'out', 'sent', 'raw', 'shortcut', 'query_context')
    init = '\n'.join(set_value(f'aac_diag_{field}_{TARGET.identity}',
        f"Select_CString({same}, {get(f'aac_diag_{field}_{TARGET.identity}')}, '')", 'on_start')
        for field in fields)
    init += '\n' + set_value(f'aac_diag_name_{TARGET.identity}', f"'{marker}'", 'on_start')
    init += '\n' + set_value('aac_character_probe_session', f"'{session}'", 'on_start')

    count = f'aac_diag_count_{TARGET.identity}'
    overflow = f'aac_diag_overflow_{TARGET.identity}'
    callback = f'aac_diag_callback_{TARGET.identity}'
    full = f"GetVariableSystem.HasValue('{count}', '{'c' * LIMIT}')"
    gate = f'And({enabled()}, And(IsAltDown, {same}))'
    allowed = "GetVariableSystem.HasValue('aac_character_probe_allowed', 'yes')"
    statements = [set_value('aac_character_probe_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')]
    for name, value in (
        (overflow, f"Select_CString({full}, '1', {get(overflow)})"),
        (count, f"Select_CString({full}, {get(count)}, Concatenate({get(count)}, 'c'))"),
        (callback, separated(context('bookmarks'), ';')),
    ):
        statements.append(set_value(name, f'Select_CString({allowed}, {value}, {get(name)})', 'onclick'))
    # El observador lee el contador por separado: el callback no emite mensajes.
    observer_gate = f"And({active('bookmarks')}, GetVariableSystem.Exists('aac_bm_transport_pulse'))"
    widgets = f'''button = {{ name = {TARGET.selector} size = {{ 1 1 }} alpha = 0
        shortcut = _alt_d enabled = "[{enabled()}]"
        {chr(10).join(statements)}
    }}
    widget = {{ name = aac_character_probe_observer size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{observer_gate}]"
        state = {{ name = _show duration = 0.01
            {set_value(f'aac_diag_out_{TARGET.identity}', command(TARGET, session))}
        }}
    }}'''
    return init, widgets


def adapt(source: str, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    # El contrato actual no tiene receptores Alt+D en esta pantalla. Si aparecen,
    # detener la generación hasta diseñar la cesión mediante enabled.
    aliases = {'_alt_d', 'domicile', 'faith_details', 'holy_site_inventory', 'mass_directives'}
    for block in tree.descendants():
        for prop in block.properties:
            if prop.key == 'shortcut' and any(alias in prop.value for alias in aliases):
                raise ValueError('Receptor Alt+D competidor en Nueva partida; revisar enabled antes de probar.')
    show = next(b for b in root.children if b.kind == 'state' and b.get('name') == '_show')
    init, widgets = additions(session)
    return apply_edits(source, [(show.closing, show.closing, '\n' + init),
                               (root.closing, root.closing, '\n' + widgets)])
