"""Consulta del titular enfocado: selección nativa, comprobación y ficha modal."""
from __future__ import annotations

from dataclasses import replace
import lobby_traits

from bookmark_tooltip import conjunction, selection_timeout
from geography_inventory import Geography
from geography_gui import equals, get, geography_active, lobby_active, ready, table
from gui_source import parse
from lobby_character_fields import FIELDS, SOURCE, TOOLTIP_SOURCE, destination, tooltip
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import Target, callbacks, join, set_value
from tutorial import MODIFIERS

TARGETS = tuple(Target('lobby_character_' + key, 'lobby', 'aac_lc_' + key) for key in
                ('open', 'describe', 'up', 'down', 'previous', 'next', 'repeat', 'tooltip', 'close'))


def active(session: str) -> str:
    return conjunction(lobby_active(session), equals('aac_lc_open', 'yes'), equals('aac_window', 'lobby_character'),
                       f"EqualTo_string({get('aac_window_pending')}, '')")


def bound(fallback: str) -> str:
    title = f"GetTitleByKey(Select_CString(EqualTo_string({get('aac_lc_title')}, ''), '{fallback}', {get('aac_lc_title')}))"
    return conjunction('Character.IsValid',
        f"EqualTo_string(UIntToString(Character.GetID), {get('aac_lc_person')})",
        'LobbyView.HasSelectedPlayable',
        f"EqualTo_string(UIntToString(LobbyView.GetSelectedPlayable.GetCharacter.GetID), {get('aac_lc_person')})",
        f"{title}.HasHolder",
        f"EqualTo_string(UIntToString({title}.GetHolder.GetID), {get('aac_lc_person')})")


def character_identity(field: str) -> str:
    return join(["'aac_lobby_character/'", get('aac_lc_title'), f"'/{field}/'", 'UIntToString(Character.GetID)'])


def build(geography: Geography, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    county = next(key for key in geography.titles if key.startswith('c_'))
    key = f"Select_CString(And({ready(session)}, Not(EqualTo_string({table('kind')}, 'region'))), {table('key')}, '{county}')"
    title_gate = conjunction(ready(session),
        f"EqualTo_int32(GetDataModelSize(GetAllGeographicalRegions), '(int32){len(geography.regions)}')",
        f"Not(EqualTo_string({table('kind')}, 'region'))", 'Title.IsValid', 'Title.HasHolder')
    row_gate = conjunction(title_gate, 'Character.IsValid')
    requests = []
    for mode, shortcut, modifier in (
        ('open', '_alt_v', 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'),
        ('describe', '_shift_v', 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))'),
    ):
        gate = conjunction(row_gate, modifier, f"EqualTo_string({get('aac_lc_request')}, '')")
        allowed = equals('aac_lc_allowed', 'yes')
        statements = callbacks(next(t for t in TARGETS if t.identity == 'lobby_character_' + mode), session)
        statements += '\n' + set_value('aac_lc_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')
        changes = [('aac_lc_request', f"'{mode}'"), ('aac_lc_title', table('key')),
                   ('aac_lc_person', 'UIntToString(Character.GetID)'), ('aac_lc_menu', get('aac_geo_menu')),
                   ('aac_lc_cursor', get('aac_geo_cursor')), ('aac_lc_generation', get('aac_generation')),
                   ('aac_bm_pending', "''"), ('aac_difficulty_notice', "''"), ('aac_lc_status', "''"), ('aac_lc_described', "''"), ('aac_lc_elapsed', "''")]
        statements += '\n' + '\n'.join(set_value(k, f"Select_CString({allowed}, {v}, {get(k)})", 'onclick') for k,v in changes)
        statements += f'''\nonclick = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({allowed}, 'aac_lc_select', 'aac_lc_noop'))]"'''
        requests.append(f'button = {{ name = aac_lc_{mode} size = {{ 1 1 }} alpha = 0 shortcut = {shortcut} enabled = "[{gate}]" {statements} }}')
    same = conjunction(row_gate,
        f"EqualTo_string({get('aac_lc_menu')}, {get('aac_geo_menu')})",
        f"EqualTo_string({get('aac_lc_cursor')}, {get('aac_geo_cursor')})",
        f"EqualTo_string({get('aac_lc_generation')}, {get('aac_generation')})", bound(county))
    request_live = conjunction(geography_active(session), f"Not(EqualTo_string({get('aac_lc_request')}, ''))")
    confirmed = conjunction(request_live, same, f"Or({equals('aac_lc_request', 'open')}, Or({lobby_traits.ready()}, {lobby_traits.failed()}))")
    description = SemanticControl('geography', 'holder_tooltip', 'text', "'Información del personaje'", TOOLTIP_SOURCE, value=tooltip())
    tooltip_gate = conjunction(confirmed, equals('aac_lc_request', 'describe'))
    tip_tree = parse(publisher(description, session, identity_expression=character_identity('tooltip'), focus_expression=tooltip_gate))
    tip_state = next(b for b in tip_tree.descendants() if b.kind == 'state')
    finish = set_value('aac_lc_confirmed', f"Select_CString({confirmed}, 'yes', '')")
    finish += '\n' + set_value('aac_semantic_signature', f"Select_CString({confirmed}, '', {get('aac_semantic_signature')})")
    finish += '\n' + '\n'.join(f'on_finish = "{p.value}"' for p in tip_state.properties if p.key == 'on_finish')
    finish += '\n' + set_value('aac_lc_described', f"Select_CString({tooltip_gate}, 'yes', {get('aac_lc_described')})")
    for name, value in (('aac_lc_focus', "'name'"), ('aac_lc_category_notice', "'yes'"), ('aac_lc_open', "'yes'")):
        finish += '\n' + set_value(name, f"Select_CString(And({equals('aac_lc_confirmed', 'yes')}, {equals('aac_lc_request', 'open')}), {value}, {get(name)})")
    finish += '\n' + set_value('aac_lc_request', f"Select_CString({equals('aac_lc_confirmed', 'yes')}, '', {get('aac_lc_request')})")
    selection = f'''widget = {{ name = aac_lc_title_context size = {{ 1 1 }} alwaystransparent = yes datacontext = "[GetTitleByKey({key})]"
        widget = {{ name = aac_lc_holder_context size = {{ 1 1 }} alwaystransparent = yes visible = "[{title_gate}]" datacontext = "[Title.GetHolder]"
            {''.join(requests)}
            state = {{ name = aac_lc_noop duration = 0.01 }}
            state = {{ name = aac_lc_select duration = 0.01 on_start = "[DefaultOnCharacterClick(Character.GetID)]" }}
            state = {{ name = aac_lc_confirm trigger_when = "[{confirmed}]" duration = 0.01 {finish} }}
        }}
    }}'''
    selection += f'''widget = {{ name = aac_lc_request_timeout size = {{ 1 1 }} alwaystransparent = yes
        {selection_timeout('aac_lc', request_live, 'aac_lc_request')}
    }}'''
    fail = SemanticControl('geography', 'character_selection_failed', 'text', "'Personaje'", SOURCE,
                           value="'No se ha confirmado la selección del titular enfocado. Vuelve a pulsar Alt+V o Shift+V.'")
    selection += publisher(fail, session, focus_expression=conjunction(geography_active(session), equals('aac_lc_status', 'failed')))
    contracts = {fail.identity: fail.contract()}
    for title in geography.titles:
        if title.startswith(('k_', 'd_', 'c_')):
            contracts[f'aac_lobby_character/{title}/tooltip'] = dict(description.contract(), dynamic_character_id=True)
    body = ''
    card_gate = conjunction(active(session), bound(county))
    for field in FIELDS:
        focus = conjunction(card_gate, equals('aac_lc_focus', field.key))
        name = f"Select_CString({equals('aac_lc_category_notice', 'yes')}, '{field.category}. {field.label}', '{field.label}')"
        value = f"Select_CString(EqualTo_string({field.value}, ''), 'Sin información en esta ficha.', {field.value})"
        control = SemanticControl('lobby_character', field.key, 'text', name, field.source, value=value)
        for title in geography.titles:
            if title.startswith(('k_', 'd_', 'c_')):
                contracts[f'aac_lobby_character/{title}/{field.key}'] = dict(control.contract(), dynamic_character_id=True)
        if field.available:
            missing = replace(control, key=field.key + '_missing', value=f"'{field.unavailable}'")
            body += publisher(missing, session, identity_expression=character_identity(field.key), focus_expression=conjunction(focus, f'Not({field.available})'))
            focus = conjunction(focus, field.available)
        body += publisher(control, session, identity_expression=character_identity(field.key), focus_expression=focus)
    card_tip = replace(description, window='lobby_character')
    for title in geography.titles:
        if title.startswith(('k_', 'd_', 'c_')):
            contracts[f'aac_lobby_character/{title}/card_tooltip'] = dict(card_tip.contract(), dynamic_character_id=True)
    body += publisher(card_tip, session, identity_expression=character_identity('card_tooltip'), focus_expression=conjunction(card_gate, equals('aac_lc_focus', 'tooltip')))
    keys = {'up': '_up', 'down': '_down', 'previous': 'zoom_out', 'next': 'zoom_in', 'repeat': '_alt_v', 'tooltip': '_shift_v', 'close': 'close_window'}
    for direction, shortcut in keys.items():
        modifier = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))' if direction == 'repeat' else 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))' if direction == 'tooltip' else MODIFIERS
        gate = conjunction(active(session) if direction == 'close' else card_gate, modifier)
        allowed = equals('aac_lc_key_allowed', 'yes')
        statements = set_value('aac_lc_key_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')
        statements += '\n' + callbacks(next(t for t in TARGETS if t.identity == 'lobby_character_' + direction), session)
        if direction == 'close':
            statements += f'''\nonclick = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({allowed}, 'aac_lc_close_deferred', 'aac_lc_noop'))]"'''
        else:
            value = f"Select_CString(Or({equals('aac_lc_focus', 'traits')}, {equals('aac_lc_focus', 'trait_descriptions')}), 'trait_descriptions', 'tooltip')" if direction == 'tooltip' else "'name'"
            if direction != 'tooltip':
                for field in reversed(FIELDS):
                    value = f"Select_CString({equals('aac_lc_focus', field.key)}, '{destination(field.key, direction)}', {value})"
            for name, expression in (('aac_lc_focus', value), ('aac_semantic_signature', "''"), ('aac_bm_pending', "''"), ('aac_difficulty_notice', "''"),
                                     ('aac_lc_category_notice', "'yes'" if direction in ('previous', 'next') else "''")):
                statements += '\n' + set_value(name, f"Select_CString({allowed}, {expression}, {get(name)})", 'onclick')
        body += f'button = {{ name = aac_lc_{direction} size = {{ 1 1 }} alpha = 0 shortcut = {shortcut} enabled = "[{gate}]" {statements} }}'
    body += f'''state = {{ name = aac_lc_noop duration = 0.01 }}
        state = {{ name = aac_lc_close_deferred duration = 0.01
            {set_value('aac_lc_open', f"Select_CString({active(session)}, '', {get('aac_lc_open')})")}
        }}'''
    for shortcut in ('confirm', 'confirm_2', '_left', '_right', '_g', '_home', '_end', '_backspace'):
        body += f'button = {{ name = aac_lc_guard_{shortcut} size = {{ 1 1 }} alpha = 0 shortcut = {shortcut} enabled = "[{active(session)}]" onclick = "[NOP]" }}'
    stale = SemanticControl('lobby_character', 'unavailable', 'text', "'Ficha del personaje'", SOURCE,
        value="'La selección o el titular ha cambiado. Escape vuelve al territorio para consultarlo de nuevo.'")
    body += publisher(stale, session, focus_expression=conjunction(active(session), f'Not({bound(county)})'))
    contracts[stale.identity] = stale.contract()
    selection += f'''widget = {{ name = aac_lc_card_context size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{equals('aac_lc_open', 'yes')}]"
        datacontext = "[LobbyView.GetSelectedPlayable.GetCharacter]" {body}
    }}'''
    selection += f'''widget = {{ name = aac_lc_traits_context size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({lobby_active(session)}, LobbyView.HasSelectedPlayable)]"
        datacontext = "[LobbyView.GetSelectedPlayable.GetCharacter]"
        {lobby_traits.observer(conjunction(lobby_active(session), bound(county)))}
    }}'''
    return selection, contracts
