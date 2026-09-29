"""Sonda pasiva por generación de los modelos vivos de reglas y DLC."""
from __future__ import annotations

from setup_identities import IdentityFamily
from shortcut_diagnostics import get, set_value, join
from window_navigation import active

MAX_MATCHES_PER_EXPRESSION = 24


def _chunks(family: IdentityFamily) -> tuple[IdentityFamily, ...]:
    """Acota el tamaño y profundidad de las expresiones que evalúa Jomini."""
    candidates = family.candidates
    return tuple(
        IdentityFamily(family.name, family.window, family.model, family.subject,
                       candidates[start:start + MAX_MATCHES_PER_EXPRESSION], family.source)
        for start in range(0, len(candidates), MAX_MATCHES_PER_EXPRESSION)
    )


def observer(family: IdentityFamily, session: str) -> str:
    f = family
    generation = get('aac_identity_generation')
    owner = f"And({active(f.window)}, EqualTo_string({generation}, {get('aac_generation')}))"
    empty = f"EqualTo_string({get('aac_identity_pending')}, '')"
    size = f'IntToString(GetDataModelSize({f.model}))'
    # El índice de un dropdown es CVector2i, no int32. Conservar ambos ejes:
    # IntToString invalida también los guards que revalidan cada fila.
    context = "GetString_CVector2i(JominiGameRules.GetSelectedCategoryIndex)" if f.name == 'rules' else "'dlcs'"
    stable = f"And(EqualTo_string({size}, {get('aac_identity_count')}), EqualTo_string({context}, {get('aac_identity_context')}))"
    gate = f'And({owner}, {stable})'
    identity = f.expression()

    def message(kind: str) -> str:
        row = (join(["'|'", 'IntToString(PdxGuiWidget.GetIndexInDataModel)', "'|'", identity.value,
                     "'|'", identity.status]) if kind == 'row' else "'|||'")
        return join([f"'help help AACI1|{session}|{f.window}|'", generation, f"'|{f.name}|{kind}|'",
                     get('aac_identity_count'), row, "'|AAC_END| " + 'x'*8192 + "'"])

    start = f"And({active(f.window)}, Not(EqualTo_string({generation}, {get('aac_generation')})))"
    current = "Concatenate('row_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
    advance = "Concatenate('row_', IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1')))"
    row_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', {current})))"
    end_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', Concatenate('row_', {get('aac_identity_count')}))))"
    error_gate = f"And({owner}, And(Not({stable}), And({empty}, Not(GetVariableSystem.HasValue('aac_identity_phase', 'error')))))"

    def updates(items: tuple[tuple[str, str], ...], condition: str) -> str:
        # El guard se captura antes de cambiar la fase/generación usada por él.
        return '\n'.join([set_value('aac_identity_allowed', f"Select_CString({condition}, 'yes', '')"),
            *(set_value(name, f"Select_CString(GetVariableSystem.HasValue('aac_identity_allowed', 'yes'), {value}, {get(name)})")
              for name, value in items)])

    if len(f.candidates) > MAX_MATCHES_PER_EXPRESSION:
        chunks = _chunks(f)
        scratch = get('aac_identity_match')
        states: list[str] = []
        for index, chunk in enumerate(chunks):
            part = chunk.expression()
            phase = f"Concatenate({current}, '_match_{index}')"
            next_phase = (f"Concatenate({current}, '_match_{index + 1}')" if index + 1 < len(chunks)
                          else f"Concatenate({current}, '_emit')")
            chunk_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', {phase})))"
            merged = (f"Select_CString(EqualTo_string({part.status}, 'ambiguous'), 'ambiguous', "
                      f"Select_CString(EqualTo_string({part.status}, 'known'), "
                      f"Select_CString(EqualTo_string({scratch}, ''), {part.value}, 'ambiguous'), {scratch}))")
            states.append(f'''state = {{ name = aac_identity_match_{f.name}_{index}
                trigger_when = "[{chunk_gate}]" duration = 0.01
                {updates((('aac_identity_match', merged), ('aac_identity_phase', next_phase)), chunk_gate)}
            }}''')
        emit_phase = f"Concatenate({current}, '_emit')"
        emit_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', {emit_phase})))"
        emit_identity = f"Select_CString(EqualTo_string({scratch}, ''), 'unknown', Select_CString(EqualTo_string({scratch}, 'ambiguous'), 'unknown', {scratch}))"
        emit_status = f"Select_CString(EqualTo_string({scratch}, ''), 'unknown', Select_CString(EqualTo_string({scratch}, 'ambiguous'), 'ambiguous', 'known'))"

        def sharded_message() -> str:
            row = join(["'|'", 'IntToString(PdxGuiWidget.GetIndexInDataModel)', "'|'",
                        emit_identity, "'|'", emit_status])
            return join([f"'help help AACI1|{session}|{f.window}|'", generation,
                         f"'|{f.name}|row|'", get('aac_identity_count'), row,
                         "'|AAC_END| " + 'x'*8192 + "'"])

        states.append(f'''state = {{ name = aac_identity_emit_{f.name}
            trigger_when = "[{emit_gate}]" duration = 0.01
            {updates((('aac_identity_pending', sharded_message()), ('aac_identity_phase', advance)), emit_gate)}
        }}''')
        row_states = '\n'.join(states)
        row_start = f"Concatenate({current}, '_match_0')"
        row_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_identity_phase', {current})))"
        row_states = f'''state = {{ name = aac_identity_row_{f.name} trigger_when = "[{row_gate}]" duration = 0.01
                {updates((('aac_identity_match', "''"), ('aac_identity_phase', row_start)), row_gate)}
            }}
            {row_states}'''
    else:
        row_states = f'''state = {{ name = aac_identity_row_{f.name} trigger_when = "[{row_gate}]" duration = 0.01
                    {updates((('aac_identity_pending', message('row')), ('aac_identity_phase', advance)), row_gate)}
                }}'''

    return f'''widget = {{ name = aac_identity_{f.name} size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_identity_begin_{f.name} trigger_when = "[{start}]" duration = 0.01
            {updates((('aac_identity_generation', get('aac_generation')), ('aac_identity_count', size), ('aac_identity_context', context), ('aac_identity_phase', "'row_0'"), ('aac_identity_pending', message('begin'))), start)}
        }}
        state = {{ name = aac_identity_error_{f.name} trigger_when = "[{error_gate}]" duration = 0.01
            {updates((('aac_identity_pending', message('error')), ('aac_identity_phase', "'error'")), error_gate)}
        }}
        state = {{ name = aac_identity_end_{f.name} trigger_when = "[{end_gate}]" duration = 0.01
            {updates((('aac_identity_pending', message('end')), ('aac_identity_phase', "'sent'")), end_gate)}
        }}
        widget = {{ size = {{ 1 1 }} alwaystransparent = yes datamodel = "[{f.model}]"
            item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                {row_states}
            }} }}
        }}
    }}'''
