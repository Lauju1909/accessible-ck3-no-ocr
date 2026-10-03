"""Consulta de DLC sobre la colección nativa, con mapa local por generación."""
from __future__ import annotations

from gui_source import apply_edits, parse
from identity_gui import MAX_MATCHES_PER_EXPRESSION, _chunks, observer
from setup_identities import IdentityFamily
from shortcut_diagnostics import get, join, set_value
from tutorial import MODIFIERS
from window_navigation import active

MODEL = 'DlcCollection.GetDlcs'
INDEX = 'IntToString(PdxGuiWidget.GetIndexInDataModel)'
SLOT = f"Concatenate('aac_dlc_slot_', {INDEX})"
KEY = f'GetVariableSystem.Get({SLOT})'
STAMP = f"Concatenate('aac_dlc_stamp_', {INDEX})"
LAST = f"Subtract_int32(GetDataModelSize({MODEL}), '(int32)1')"


def ready() -> str:
    return (f"And(GetVariableSystem.HasValue('aac_dlc_ready', 'yes'), "
            f"And(EqualTo_string({get('aac_dlc_generation')}, {get('aac_generation')}), "
            f"EqualTo_string({get('aac_dlc_count')}, IntToString(GetDataModelSize({MODEL})))))")


def contracts(family: IdentityFamily) -> dict[str, dict[str, object]]:
    return {f'aac_dlc_{key}': dict(window='dlc', section='dlc', role='text', actions=[],
            source='game/gui/frontend_bookmarks.gui:4439') for key, _ in family.candidates}


def initialize(family: IdentityFamily) -> str:
    names = ('saved', 'ready', 'generation', 'count', 'valid', 'reason', 'nav', 'cursor')
    return ('\n'.join(set_value('aac_dlc_' + name, "''", 'on_start') for name in names)
            + '\n' + '\n'.join(set_value('aac_dlc_key_' + key, "'yes'", 'on_start')
                                for key, _ in family.candidates))


def focused() -> str:
    known = f"GetVariableSystem.HasValue(Concatenate('aac_dlc_key_', {KEY}), 'yes')"
    named = f"GetDlc(Select_CString({known}, {KEY}, 'dlc_001')).Self"
    return (f"And({active('dlc')}, And({ready()}, "
            f"And(GetVariableSystem.HasValue('aac_dlc_focus', 'rows'), "
            f"And(EqualTo_string({INDEX}, {get('aac_dlc_cursor')}), "
            f"And({known}, ObjectsEqual(DlcItem.GetDlc.Self, {named}))))))")


def inventory(family: IdentityFamily) -> str:
    generation = get('aac_generation')
    size = f'IntToString(GetDataModelSize({MODEL}))'
    owner = f"And({active('dlc')}, EqualTo_string({get('aac_dlc_generation')}, {generation}))"
    start = f"And({active('dlc')}, Not(EqualTo_string({get('aac_dlc_generation')}, {generation})))"
    preparing = f"And({owner}, GetVariableSystem.HasValue('aac_dlc_valid', 'prepare'))"
    row = f"And({preparing}, Not(EqualTo_string(GetVariableSystem.Get({STAMP}), {generation})))"

    def batch(items: tuple[tuple[str, str], ...], condition: str, flag: str) -> str:
        allowed = f"GetVariableSystem.HasValue('{flag}', 'yes')"
        return '\n'.join([set_value(flag, f"Select_CString({condition}, 'yes', '')"),
            *(set_value(name, f'Select_CString({allowed}, {expression}, {get(name)})')
              for name, expression in items)])

    begin = batch((('aac_dlc_ready', "''"), ('aac_dlc_valid', "'prepare'"),
        ('aac_dlc_reason', "''"), ('aac_dlc_generation', generation), ('aac_dlc_count', size),
        ('aac_dlc_cursor', "'0'"), ('aac_dlc_nav', "''"), ('aac_dlc_restored', "''"),
        ('aac_dlc_focus', f"Select_CString(EqualTo_string({get('aac_dlc_saved')}, ''), 'summary', 'rows')")),
        start, 'aac_dlc_begin_allowed')
    allowed = "GetVariableSystem.HasValue('aac_dlc_row_allowed', 'yes')"
    match = get('aac_dlc_match')
    statements = [set_value('aac_dlc_row_allowed', f"Select_CString({row}, 'yes', '')"),
                  set_value('aac_dlc_match', f"Select_CString({allowed}, '', {match})")]
    for chunk in _chunks(family):
        part = chunk.expression()
        merged = (f"Select_CString(EqualTo_string({part.status}, 'ambiguous'), 'ambiguous', "
                  f"Select_CString(EqualTo_string({part.status}, 'known'), "
                  f"Select_CString(EqualTo_string({match}, ''), {part.value}, 'ambiguous'), {match}))")
        statements.append(set_value('aac_dlc_match', f'Select_CString({allowed}, {merged}, {match})'))
    seen_name = f"Concatenate('aac_dlc_seen_', {match})"
    seen = f'GetVariableSystem.Get({seen_name})'
    known = f"And(Not(EqualTo_string({match}, '')), Not(EqualTo_string({match}, 'ambiguous')))"
    valid = f'And({known}, Not(EqualTo_string({seen}, {generation})))'
    statements += [
        set_value('aac_dlc_reason', f"Select_CString(And({allowed}, Not({valid})), 'Identidad DLC desconocida, ambigua o duplicada.', {get('aac_dlc_reason')})"),
        set_value('aac_dlc_valid', f"Select_CString(And({allowed}, Not({valid})), 'error', {get('aac_dlc_valid')})"),
        f'on_finish = "[GetVariableSystem.Set({SLOT}, Select_CString({allowed}, {match}, {KEY}))]"',
        f'on_finish = "[GetVariableSystem.Set({seen_name}, Select_CString({allowed}, {generation}, {seen}))]"',
        set_value('aac_dlc_cursor', f"Select_CString(And({allowed}, EqualTo_string({match}, {get('aac_dlc_saved')})), {INDEX}, {get('aac_dlc_cursor')})"),
        set_value('aac_dlc_restored', f"Select_CString(And({allowed}, EqualTo_string({match}, {get('aac_dlc_saved')})), 'yes', {get('aac_dlc_restored')})"),
        f'on_finish = "[GetVariableSystem.Set({STAMP}, Select_CString({allowed}, {generation}, GetVariableSystem.Get({STAMP})))]"']
    checks = []
    states = []
    for first in range(0, len(family.candidates), MAX_MATCHES_PER_EXPRESSION):
        terms = [f"Or(LessThanOrEqualTo_int32(GetDataModelSize({MODEL}), '(int32){i}'), EqualTo_string({get('aac_dlc_stamp_' + str(i))}, {generation}))"
                 for i in range(first, min(first + MAX_MATCHES_PER_EXPRESSION, len(family.candidates)))]
        check = terms[-1]
        for term in reversed(terms[:-1]):
            check = f'And({term}, {check})'
        flag = f'aac_dlc_checked_{first}'
        gate = f"And({preparing}, And(Not(EqualTo_string({get(flag)}, {generation})), {check}))"
        states.append(f'''state = {{ name = {flag} duration = 0.01 trigger_when = "[{gate}]"
            {batch(((flag, generation),), gate, flag + '_allowed')} }}''')
        checks.append(f'EqualTo_string({get(flag)}, {generation})')
    complete = f"LessThanOrEqualTo_int32(GetDataModelSize({MODEL}), '(int32){len(family.candidates)}')"
    for check in checks:
        complete = f'And({complete}, {check})'
    completion = f'And({preparing}, {complete})'
    finish = batch((('aac_dlc_valid', "'yes'"),
        ('aac_dlc_ready', f"Select_CString(EqualTo_string({size}, '0'), '', 'yes')"),
        ('aac_dlc_restored', f"Select_CString(EqualTo_string({get('aac_dlc_saved')}, ''), 'yes', {get('aac_dlc_restored')})"),
        ('aac_semantic_signature', "''")), completion, 'aac_dlc_complete_allowed')
    # Verificar todas las filas, incluso las que no están enfocadas, tras preparar.
    named = f"GetDlc(Select_CString(GetVariableSystem.HasValue(Concatenate('aac_dlc_key_', {KEY}), 'yes'), {KEY}, 'dlc_001')).Self"
    same = f'ObjectsEqual(DlcItem.GetDlc.Self, {named})'
    changed = f"And({owner}, And(GetVariableSystem.HasValue('aac_dlc_valid', 'yes'), Not({same})))"
    invalidate = batch((('aac_dlc_ready', "''"), ('aac_dlc_valid', "'error'"),
        ('aac_dlc_reason', "'La colección DLC cambió; cierra y vuelve a abrir.'"),
        ('aac_semantic_signature', "''")), changed, 'aac_dlc_changed_allowed')
    size_changed = f"And({owner}, Or(Not(EqualTo_string({get('aac_dlc_count')}, {size})), Not(LessThanOrEqualTo_int32(GetDataModelSize({MODEL}), '(int32){len(family.candidates)}'))))"
    size_error = batch((('aac_dlc_ready', "''"), ('aac_dlc_valid', "'error'"),
        ('aac_dlc_reason', "'El tamaño de la colección DLC cambió; cierra y vuelve a abrir.'")),
        size_changed, 'aac_dlc_size_allowed')
    return f'''widget = {{ name = aac_dlc_inventory size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_dlc_begin trigger_when = "[{start}]" duration = 0.01 {begin} }}
        {''.join(states)}
        state = {{ name = aac_dlc_complete trigger_when = "[{completion}]" duration = 0.01 {finish} }}
        state = {{ name = aac_dlc_size_changed trigger_when = "[{size_changed}]" duration = 0.01 {size_error} }}
        widget = {{ size = {{ 1 1 }} alwaystransparent = yes datamodel = "[{MODEL}]"
            item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                state = {{ name = aac_dlc_prepare_row trigger_when = "[{row}]" duration = 0.01 {chr(10).join(statements)} }}
                state = {{ name = aac_dlc_changed trigger_when = "[{changed}]" duration = 0.01 {invalidate} }}
            }} }}
        }}
    }}'''


def keyboard() -> str:
    gate = f"And({MODIFIERS}, And({active('dlc')}, EqualTo_string({get('aac_dlc_nav')}, '')))"
    result = ''
    for key in ('up', 'down', 'home', 'end', 'page_up', 'page_down'):
        is_row = f"And({ready()}, GetVariableSystem.HasValue('aac_dlc_focus', 'rows'))" if key in ('up', 'down', 'page_up', 'page_down') else "'(bool)no'"
        fast = key not in ('up', 'down')
        enabled = f'And({gate}, {ready()})' if fast else gate
        target = "'0'" if key == 'home' else f'IntToString({LAST})' if key == 'end' else f"Select_CString(GetVariableSystem.HasValue('aac_dlc_focus', 'summary'), '0', IntToString({LAST}))"
        focus = "'rows'" if fast else ("Select_CString(GetVariableSystem.HasValue('aac_dlc_focus', 'summary'), 'summary', Select_CString(GetVariableSystem.HasValue('aac_dlc_focus', 'rows'), 'summary', 'rows'))" if key == 'up' else "Select_CString(GetVariableSystem.HasValue('aac_dlc_focus', 'summary'), 'rows', 'close')")
        allowed = "GetVariableSystem.HasValue('aac_dlc_move_row', 'yes')"
        callbacks = [set_value('aac_dlc_move_row', f"Select_CString({is_row}, 'yes', '')", 'onclick')]
        for name, expression in (('aac_dlc_nav', f"Select_CString({allowed}, '{key}', '')"),
            ('aac_dlc_cursor', f"Select_CString({allowed}, {get('aac_dlc_cursor')}, {target})"),
            ('aac_dlc_focus', f"Select_CString({allowed}, 'rows', {focus})"),
            ('aac_dlc_saved', f"Select_CString({ready()}, GetVariableSystem.Get(Concatenate('aac_dlc_slot_', {get('aac_dlc_cursor')})), {get('aac_dlc_saved')})"),
            ('aac_bm_pending', "''"), ('aac_semantic_signature', "''"),
            ('aac_revision', f"Concatenate({get('aac_revision')}, 'r')")):
            callbacks.append(set_value(name, expression, 'onclick'))
        result += f'''button = {{ name = aac_dlc_{key} size = {{ 1 1 }} alpha = 0
            shortcut = _{key} enabled = "[{enabled}]" {chr(10).join(callbacks)} }}'''
    return result


def row_controls(session: str) -> str:
    focus = focused()
    result = ''
    for key, delta in (('up', -1), ('down', 1), ('page_up', -20), ('page_down', 20)):
        edge = (f"EqualTo_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)0')" if delta < 0 else
                f"EqualTo_int32(PdxGuiWidget.GetIndexInDataModel, {LAST})") if abs(delta) == 1 else "'(bool)no'"
        target = f"IntToString(Max_int32('(int32)0', Min_int32({LAST}, Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32){delta}'))))"
        gate = f"And({focus}, GetVariableSystem.HasValue('aac_dlc_nav', '{key}'))"
        allowed = "GetVariableSystem.HasValue('aac_dlc_nav_allowed', 'yes')"
        statements = [set_value('aac_dlc_nav_allowed', f"Select_CString({gate}, 'yes', '')")]
        for name, expression in (('aac_dlc_nav', "''"),
            ('aac_dlc_focus', f"Select_CString({edge}, '{'summary' if delta < 0 else 'close'}', 'rows')"),
            ('aac_dlc_cursor', target),
            ('aac_dlc_saved', f"GetVariableSystem.Get(Concatenate('aac_dlc_slot_', {get('aac_dlc_cursor')}))"),
            ('aac_semantic_signature', "''")):
            statements.append(set_value(name, f'Select_CString({allowed}, {expression}, {get(name)})'))
        result += f'''state = {{ name = aac_dlc_move_{key} trigger_when = "[{gate}]" duration = 0.01 {chr(10).join(statements)} }}'''
    description = join(["'DLC '", "IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1'))", "' de '",
                        f'IntToString(GetDataModelSize({MODEL}))', "'. '", 'DlcItem.GetDlc.GetDesc',
                        f"Select_CString(And(Not(EqualTo_string({get('aac_dlc_saved')}, '')), Not(GetVariableSystem.HasValue('aac_dlc_restored', 'yes'))), ' El DLC anterior ya no está en la lista. Se recupera el primero disponible.', '')"])
    content = join([f"Concatenate('aac_dlc_', {KEY})", "'|dlc|text|yes|yes|na|na|no||'",
                    'DlcItem.GetDlc.GetName', "'|AAC_VALUE|'",
                    "SelectLocalization(DlcItem.GetDlc.IsEnabled, 'DLC_ENABLED_SHORT', 'DLC_DISABLED_SHORT')",
                    "'|AAC_DESCRIPTION|'", description])
    signature = join([get('aac_generation'), get('aac_revision'), content])
    dirty = f"And({focus}, And(EqualTo_string({get('aac_bm_pending')}, ''), Not(EqualTo_string({signature}, {get('aac_semantic_signature')}))))"
    wire = join([f"'help help AAC5|{session}|dlc|'", get('aac_generation'), "'|'", get('aac_revision'), "'|'", content,
                 "'|AAC_END| " + 'x'*8192 + "'"])
    allowed = "GetVariableSystem.HasValue('aac_dlc_publish', 'yes')"
    statements = [set_value('aac_dlc_publish', f"Select_CString({dirty}, 'yes', '')")]
    for name, expression in (('aac_revision', f"Concatenate({get('aac_revision')}, 'r')"),
                             ('aac_bm_pending', wire), ('aac_dlc_saved', KEY), ('aac_dlc_restored', "'yes'"), ('aac_semantic_signature', signature)):
        statements.append(set_value(name, f'Select_CString({allowed}, {expression}, {get(name)})'))
    return result + f'''widget = {{ name = aac_dlc_row_publisher size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({focus}, GetVariableSystem.Exists('aac_bm_transport_pulse'))]"
        state = {{ name = _show duration = 0.01 {chr(10).join(statements)} }} }}'''


def adapt(source: str, family: IdentityFamily, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.descendants() if b.get('name') == 'dlc_list_overlay')
    model = next(b for b in root.descendants() if b.get('datamodel') == f'[{MODEL}]')
    item = next(b for b in model.children if b.kind == 'item')
    if len(item.children) != 1 or item.properties:
        raise ValueError('La fila DLC original no tiene un único contenedor.')
    entry = item.children[0]
    bookmark = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    show = next(b for b in bookmark.children if b.kind == 'state' and b.get('name') == '_show')
    return apply_edits(source, [(root.closing, root.closing, inventory(family) + keyboard() + observer(family, session)),
        (entry.closing, entry.closing, row_controls(session)), (show.closing, show.closing, initialize(family))])
