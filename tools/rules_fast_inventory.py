"""Mapa local por generación; la transmisión del diagnóstico no retrasa el foco."""
from __future__ import annotations

from identity_gui import MAX_MATCHES_PER_EXPRESSION, _chunks
from setup_identities import IdentityFamily
from shortcut_diagnostics import get, set_value, join
from window_navigation import active

MODEL = 'JominiGameRules.GetVisibleSettings'
CATEGORY = 'GetString_CVector2i(JominiGameRules.GetSelectedCategoryIndex)'
INDEX = 'IntToString(PdxGuiWidget.GetIndexInDataModel)'
SLOT = f"Concatenate('aac_rules_slot_', {INDEX})"
KEY = f'GetVariableSystem.Get({SLOT})'


def inventory(family: IdentityFamily, session: str) -> str:
    generation = get('aac_generation')
    size = f'GetDataModelSize({MODEL})'
    owner = (f"And({active('rules')}, And(EqualTo_string({generation}, {get('aac_identity_generation')}), "
             f"And(EqualTo_string(IntToString({size}), {get('aac_identity_count')}), "
             f"EqualTo_string({CATEGORY}, {get('aac_identity_context')}))))")
    start = f"And({active('rules')}, Not(EqualTo_string({generation}, {get('aac_identity_generation')})))"
    stamp = f"Concatenate('aac_rules_row_generation_', {INDEX})"
    preparing = "GetVariableSystem.HasValue('aac_identity_phase', 'prepare')"
    prepare = f"And({owner}, And({preparing}, Not(EqualTo_string(GetVariableSystem.Get({stamp}), {generation}))))"
    match = get('aac_rules_scan_match')
    known = f"And(Not(EqualTo_string({match}, '')), Not(EqualTo_string({match}, 'ambiguous')))"

    def updates(items: tuple[tuple[str, str], ...], condition: str, capture: str) -> str:
        allowed = f"GetVariableSystem.HasValue('{capture}', 'yes')"
        return '\n'.join([set_value(capture, f"Select_CString({condition}, 'yes', '')"),
            *(set_value(name, f'Select_CString({allowed}, {expression}, {get(name)})')
              for name, expression in items)])

    def assign(name: str, expression: str) -> str:
        return f'on_finish = "[GetVariableSystem.Set({name}, {expression})]"'

    def wire(kind: str, row: bool = False) -> str:
        fields = (["'|'", INDEX, "'|'", KEY, "'|known'"] if row else ["'|||'"])
        return join([f"'help help AACI1|{session}|rules|'", get('aac_identity_generation'),
                     f"'|rules|{kind}|'", get('aac_identity_count'), *fields,
                     "'|AAC_END| " + 'x'*8192 + "'"])

    begin = updates((('aac_rules_ready', "''"), ('aac_rules_valid', "'yes'"),
        ('aac_rules_map_generation', "''"), ('aac_rules_invalid_reason', "''"),
        ('aac_rules_timed_out', "''"), ('aac_rules_invalid_row', "''"),
        ('aac_rules_cursor', "'0'"), ('aac_rules_restored', "''"),
        ('aac_rules_focus', f"Select_CString(EqualTo_string({get('aac_rules_saved')}, ''), 'summary', 'rows')"),
        ('aac_rules_adjusting', "''"), ('aac_rules_nav', "''"),
        ('aac_identity_generation', generation), ('aac_identity_count', f'IntToString({size})'),
        ('aac_identity_context', CATEGORY), ('aac_identity_phase', "'prepare'"),
        ('aac_identity_pending', wire('begin'))), start, 'aac_rules_begin_allowed')
    allowed = "GetVariableSystem.HasValue('aac_rules_prepare_allowed', 'yes')"
    statements = [set_value('aac_rules_prepare_allowed', f"Select_CString({prepare}, 'yes', '')"),
                  set_value('aac_rules_scan_match', f"Select_CString({allowed}, '', {match})")]
    for chunk in _chunks(family):
        part = chunk.expression()
        merged = (f"Select_CString(EqualTo_string({part.status}, 'ambiguous'), 'ambiguous', "
                  f"Select_CString(EqualTo_string({part.status}, 'known'), "
                  f"Select_CString(EqualTo_string({match}, ''), {part.value}, 'ambiguous'), {match}))")
        statements.append(set_value('aac_rules_scan_match', f'Select_CString({allowed}, {merged}, {match})'))
    seen_name = f"Concatenate('aac_rules_seen_', {match})"
    seen = f'GetVariableSystem.Get({seen_name})'
    valid = f'And({known}, Not(EqualTo_string({seen}, {generation})))'
    statements += [
        set_value('aac_rules_invalid_reason', f"Select_CString(And({allowed}, Not({valid})), Select_CString({known}, 'Identidad de regla duplicada.', 'Identidad de regla desconocida o ambigua.'), {get('aac_rules_invalid_reason')})"),
        set_value('aac_rules_valid', f"Select_CString(And({allowed}, Not({valid})), 'error', {get('aac_rules_valid')})"),
        assign(SLOT, f'Select_CString({allowed}, {match}, {KEY})'),
        assign(seen_name, f'Select_CString({allowed}, {generation}, {seen})'),
        set_value('aac_rules_cursor', f"Select_CString(And({allowed}, EqualTo_string({match}, {get('aac_rules_saved')})), {INDEX}, {get('aac_rules_cursor')})"),
        set_value('aac_rules_restored', f"Select_CString(And({allowed}, EqualTo_string({match}, {get('aac_rules_saved')})), 'yes', {get('aac_rules_restored')})"),
        assign(stamp, f'Select_CString({allowed}, {generation}, GetVariableSystem.Get({stamp}))')]
    chunks: list[str] = []
    flags: list[str] = []
    for first in range(0, len(family.candidates), MAX_MATCHES_PER_EXPRESSION):
        checks = [f"Or(LessThanOrEqualTo_int32({size}, '(int32){index}'), EqualTo_string({get('aac_rules_row_generation_' + str(index))}, {generation}))"
                  for index in range(first, min(first + MAX_MATCHES_PER_EXPRESSION, len(family.candidates)))]
        check = checks[-1]
        for item in reversed(checks[:-1]):
            check = f'And({item}, {check})'
        flag = f'aac_rules_checked_{first}'
        chunk_gate = f"And({owner}, And({preparing}, And(Not(EqualTo_string({get(flag)}, {generation})), {check})))"
        chunks.append(f'''state = {{ name = {flag} trigger_when = "[{chunk_gate}]" duration = 0.01
            {updates(((flag, generation),), chunk_gate, flag + '_allowed')} }}''')
        flags.append(f'EqualTo_string({get(flag)}, {generation})')
    checked = f"LessThanOrEqualTo_int32({size}, '(int32){len(family.candidates)}')"
    for flag in flags:
        checked = f'And({flag}, {checked})'
    complete_gate = f"And({owner}, And({preparing}, {checked}))"
    complete = updates((('aac_rules_map_generation', generation),
        ('aac_rules_ready', f"Select_CString(And(GetVariableSystem.HasValue('aac_rules_valid', 'yes'), Not(EqualTo_int32({size}, '(int32)0'))), 'yes', '')"),
        ('aac_rules_focus', f"Select_CString(EqualTo_int32({size}, '(int32)0'), 'rows', {get('aac_rules_focus')})"),
        ('aac_identity_phase', "'row_0'"), ('aac_semantic_signature', "''")), complete_gate, 'aac_rules_complete_allowed')
    empty = f"EqualTo_string({get('aac_identity_pending')}, '')"
    current = f"Concatenate('row_', {INDEX})"
    audit_gate = f"And({owner}, And({empty}, And(GetVariableSystem.HasValue('aac_rules_valid', 'yes'), GetVariableSystem.HasValue('aac_identity_phase', {current}))))"
    audit = updates((('aac_identity_pending', wire('row', True)),
        ('aac_identity_phase', "Concatenate('row_', IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1')))")), audit_gate, 'aac_rules_audit_allowed')
    end_gate = f"And({owner}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', Concatenate('row_', {get('aac_identity_count')}))))"
    end = updates((('aac_identity_pending', wire('end')), ('aac_identity_phase', "'sent'")), end_gate, 'aac_rules_end_allowed')
    error_gate = f"And({active('rules')}, And(EqualTo_string({generation}, {get('aac_identity_generation')}), And({empty}, And(Not(GetVariableSystem.HasValue('aac_identity_phase', 'error')), Or(Not({owner}), GetVariableSystem.HasValue('aac_rules_valid', 'error'))))))"
    error = updates((('aac_rules_invalid_reason', f"Select_CString(Not({owner}), 'El tamaño o categoría de reglas cambió.', {get('aac_rules_invalid_reason')})"), ('aac_rules_ready', "''"), ('aac_rules_valid', "'error'"),
        ('aac_identity_pending', wire('error')), ('aac_identity_phase', "'error'")), error_gate, 'aac_rules_error_allowed')
    return f'''widget = {{ name = aac_identity_rules size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_identity_begin_rules trigger_when = "[{start}]" duration = 0.01 {begin} }}
        {''.join(chunks)}
        state = {{ name = aac_rules_local_complete trigger_when = "[{complete_gate}]" duration = 0.01 {complete} }}
        state = {{ name = aac_identity_end_rules trigger_when = "[{end_gate}]" duration = 0.01 {end} }}
        state = {{ name = aac_identity_error_rules trigger_when = "[{error_gate}]" duration = 0.01 {error} }}
        widget = {{ size = {{ 1 1 }} alwaystransparent = yes datamodel = "[{MODEL}]"
            item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                state = {{ name = aac_rules_prepare_row trigger_when = "[{prepare}]" duration = 0.01 {chr(10).join(statements)} }}
                state = {{ name = aac_identity_emit_rules trigger_when = "[{audit_gate}]" duration = 0.01 {audit} }}
            }} }}
        }}
    }}'''
