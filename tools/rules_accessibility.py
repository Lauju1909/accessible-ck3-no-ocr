"""Recorrido de reglas: leer, ajustar, aplicar y observar al reabrir."""
from __future__ import annotations

from pathlib import Path

from gui_source import apply_edits, parse
from rules_inventory import INDEX, KEY, MODEL, SETTING, assign, inventory, known_key, known_setting, named_rule, ready, value, variable
from setup_identities import IdentityFamily, rule_definitions
from shortcut_diagnostics import get, join, set_value
from tutorial import MODIFIERS
from window_navigation import active
from rules_navigation import PAGE_SIZE, fast_navigation, jump_target

EDITABLE = 'And(IsHost, Not(HasGameStartedForTheFirstTime))'


def contracts(game: Path, family: IdentityFamily) -> dict[str, dict]:
    rules = rule_definitions(game)
    result = {}
    for definition_source, rule in rules:
        settings = [b.kind for b in rule.children if b.kind not in ('categories',)]
        result[f'aac_rule_{rule.kind}'] = dict(window='rules', section='rules',
            role='adjustable', actions=['previous', 'next'],
            source='game/gui/game_rules.gui:133', definition_source=definition_source, settings=settings)
    if set(result) != {f'aac_rule_{key}' for key, _ in family.candidates}:
        raise ValueError('El contrato de ajustes no coincide con las reglas.')
    return result


def focused() -> str:
    # La clave de fallback solo evita evaluar AccessNamedGameRule con vacío.
    # Nunca habilita una fila desconocida: ready y la comparación de índice/objeto son obligatorios.
    named = named_rule()
    return (f"And({active('rules')}, And({ready()}, "
            f"And(GetVariableSystem.HasValue('aac_rules_focus', 'rows'), "
            f"And(EqualTo_string({INDEX}, {get('aac_rules_cursor')}), "
            f"And({known_key()}, ObjectsEqual(GuiGameRule.GetRule.Self, {named}))))))")


def row_controls(session: str, native: dict[str, tuple[str, ...]]) -> str:
    focus = focused()
    # No permitir otra acción hasta haber observado y enviado el resultado anterior.
    unlocked = f"And(EqualTo_string({get('aac_rules_nav')}, ''), And(EqualTo_string({get('aac_rules_adjusting')}, ''), EqualTo_string({get('aac_bm_pending')}, '')))"
    gate = f'And({MODIFIERS}, And({focus}, {unlocked}))'
    navigation_gate = f"And({focus}, EqualTo_string({get('aac_rules_adjusting')}, ''))"
    result = ''
    for direction, delta in (('up', -1), ('down', 1), ('page_up', -PAGE_SIZE), ('page_down', PAGE_SIZE)):
        edge = (f"EqualTo_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)0')" if delta < 0 else
                f"EqualTo_int32(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1'), GetDataModelSize({MODEL}))")
        target = f"IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32){delta}'))"
        if direction.startswith('page_'):
            edge = "'(bool)no'"
            target = jump_target(delta)
        target_key = f"GetVariableSystem.Get(Concatenate('aac_rules_slot_', {target}))"
        move_gate = f"And({navigation_gate}, GetVariableSystem.HasValue('aac_rules_nav', '{direction}'))"
        allowed_move = "GetVariableSystem.HasValue('aac_rules_move_allowed', 'yes')"
        statements = [set_value('aac_rules_move_allowed', f"Select_CString({move_gate}, 'yes', '')")]
        for name, expression in (
                ('aac_rules_nav', "''"), ('aac_bm_pending', "''"),
                ('aac_rules_saved', f'Select_CString({edge}, {KEY}, {target_key})'),
                ('aac_rules_focus', f"Select_CString({edge}, '{'summary' if delta < 0 else 'apply'}', 'rows')"),
                ('aac_rules_cursor', f'Select_CString({edge}, {INDEX}, {target})'),
                ('aac_semantic_signature', "''")):
            statements.append(set_value(name, f'Select_CString({allowed_move}, {expression}, {get(name)})'))
        result += f'''state = {{ name = aac_rules_move_{direction}
            trigger_when = "[{move_gate}]" duration = 0.01
            {chr(10).join(statements)}
        }}'''
    for direction, operation in (('left', 'previous'), ('right', 'next')):
        callbacks = '\n'.join((
            set_value('aac_rules_before', SETTING, 'onclick'),
            assign(variable('before'), SETTING, 'onclick'),
            assign(variable('expected'), "''", 'onclick'),
            set_value('aac_rules_request', f"Concatenate({get('aac_rules_request')}, 'r')", 'onclick'),
            assign(variable('request'), get('aac_rules_request'), 'onclick'),
            set_value('aac_rules_adjusting', KEY, 'onclick'),
            set_value('aac_rules_saved', KEY, 'onclick'),
            set_value('aac_semantic_signature', "''", 'onclick'),
            *(f'onclick = "{action}"' for action in native[operation])))
        result += button(f'row_{direction}', '_' + direction, f'And({gate}, And({EDITABLE}, {known_setting()}))', callbacks)

    expected = value('expected')
    checking = f"And(Not(EqualTo_string({expected}, '')), Not(EqualTo_string({get('aac_rules_apply_generation')}, {get('aac_generation')})))"
    checked = f"Select_CString(EqualTo_string({SETTING}, {expected}), 'match', 'mismatch')"
    changed = f"Select_CString(EqualTo_string({SETTING}, {value('before')}), 'unchanged', 'changed')"
    status = f"Select_CString({checking}, {checked}, Select_CString(Not(EqualTo_string({value('request')}, '')), {changed}, 'none'))"
    explanation = f"Select_CString({checking}, Select_CString(EqualTo_string({SETTING}, {expected}), ' Valor comprobado al reabrir: coincide con el aplicado.', ' El valor al reabrir no coincide con el aplicado.'), Select_CString(Not(EqualTo_string({value('request')}, '')), Select_CString(EqualTo_string({SETTING}, {value('before')}), ' El ajuste no cambió.', ' Ajuste modificado. Usa Aplicar para conservarlo.'), ''))"
    description = join(["'Regla '", 'IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, \'(int32)1\'))',
        "' de '", f'IntToString(GetDataModelSize({MODEL}))', "'. '", 'GuiGameRule.GetSetting.GetDescription',
        "Select_CString(GuiGameRule.GetSetting.HasFlag('blocks_achievements'), Concatenate(' ', Localize('GAME_RULE_BLOCKS_ACHIEVEMENTS')), '')",
        f"Select_CString({EDITABLE}, '', ' La interfaz original no permite editar reglas en este estado.')",
        explanation,
        f"Select_CString(And(Not(EqualTo_string({get('aac_rules_saved')}, '')), Not(GetVariableSystem.HasValue('aac_rules_restored', 'yes'))), ' La regla anterior ya no está visible. Se recupera la primera regla disponible.', '')"])
    content = join(["Concatenate('aac_rule_', " + KEY + ')', "'|rules|adjustable|yes|'",
        f"Select_CString({EDITABLE}, 'yes', 'no')", "'|na|na|no|'",
        f"Select_CString({EDITABLE}, 'previous,next', '')", "'|'", 'GuiGameRule.GetRule.GetName',
        "'|AAC_VALUE|'", 'GuiGameRule.GetSetting.GetName', "'|AAC_DESCRIPTION|'", description,
        "'|AAC_RULE|'", SETTING, "'|'", value('before'), "'|'", expected, "'|'", status, "'|'", value('request'),
        "'|'", get('aac_rules_apply_generation')])
    signature = join([get('aac_generation'), get('aac_rules_cursor'), content])
    dirty = f"And({focus}, And(EqualTo_string({get('aac_bm_pending')}, ''), Not(EqualTo_string({signature}, {get('aac_semantic_signature')}))))"
    wire = join([f"'help help AAC6|{session}|rules|'", get('aac_generation'), "'|'", get('aac_revision'),
                 "'|'", content, "'|AAC_END| " + 'x'*8192 + "'"])
    statements = [set_value('aac_rules_publish', f"Select_CString({dirty}, 'yes', '')")]
    allowed = "GetVariableSystem.HasValue('aac_rules_publish', 'yes')"
    # Leer el estado solo después del callback, al terminar un pulso posterior.
    for name, expression in (('aac_revision', f"Concatenate({get('aac_revision')}, 'r')"),
                             ('aac_bm_pending', wire),
                             ('aac_rules_saved', KEY)):
        statements.append(set_value(name, f'Select_CString({allowed}, {expression}, {get(name)})'))
    edited = f"And({allowed}, EqualTo_string({get('aac_rules_adjusting')}, {KEY}))"
    statements.append(assign(variable('edit'), f'Select_CString({edited}, {SETTING}, {value("edit")})'))
    statements.append(set_value('aac_rules_adjusting', f"Select_CString({edited}, '', {get('aac_rules_adjusting')})"))
    statements.append(set_value('aac_rules_restored', f"Select_CString({allowed}, 'yes', {get('aac_rules_restored')})"))
    statements.append(set_value('aac_semantic_signature', f'Select_CString({allowed}, {signature}, {get("aac_semantic_signature")})'))
    result += f'''widget = {{ name = aac_rules_row_publisher size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({focus}, GetVariableSystem.Exists('aac_bm_transport_pulse'))]"
        state = {{ name = _show duration = 0.01 {chr(10).join(statements)} }}
    }}'''
    mismatch = f"And({active('rules')}, And({ready()}, Or(Not({known_setting()}), Not(ObjectsEqual(GuiGameRule.GetRule.Self, {named_rule()})))))"
    result += f'''state = {{ name = aac_rules_stale_row trigger_when = "[{mismatch}]" duration = 0.01
        {set_value('aac_rules_invalid_reason', f"Select_CString({mismatch}, Concatenate('La regla ', Concatenate({KEY}, Concatenate(' cambió: ', Select_CString({known_setting()}, 'objeto diferente.', Concatenate('ajuste desconocido ', {SETTING}))))), {get('aac_rules_invalid_reason')})")}
        {set_value('aac_rules_valid', f"Select_CString({mismatch}, 'error', {get('aac_rules_valid')})")}
        {set_value('aac_rules_ready', f"Select_CString({mismatch}, '', {get('aac_rules_ready')})")}
    }}'''
    return result


def button(name: str, shortcut: str, gate: str, callbacks: str) -> str:
    return f'''button = {{ name = aac_semantic_rules_{name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut} enabled = "[{gate}]" {callbacks}
    }}'''


def adapt(source: str, original: str, session: str, family: IdentityFamily) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'game_rules')
    original_blocks = parse(original).descendants()
    native = {}
    for name, marker in (('previous', 'onclick_prev'), ('next', 'onclick_next')):
        block = next(b for b in original_blocks if b.kind == f'"{marker}"'
                     and b.parent is not None and b.parent.kind == 'button_select_arrow')
        native[name] = tuple(p.value for p in block.properties if p.key == 'onclick')
        parent = block.parent
        if parent is None or (parent.get('visible') or '').replace(' ', '') != '[' + EDITABLE.replace(' ', '') + ']':
            raise ValueError('Cambió la condición nativa de edición de reglas.')
    rows = f'''widget = {{ name = aac_rules_rows size = {{ 1 1 }} alwaystransparent = yes
        datamodel = "[{MODEL}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {row_controls(session, native)}
        }} }}
    }}'''
    edits = [(root.closing, root.closing, inventory(family, session) + rows + fast_navigation())]
    apply_button = next(b for b in tree.descendants() if b.get('name') == 'aac_semantic_rules_apply_confirm')
    first = next(p for p in apply_button.properties if p.key == 'onclick')
    capture = [set_value('aac_rules_apply_generation', get('aac_generation'), 'onclick')]
    for key, _ in family.candidates:
        capture.extend((set_value(f'aac_rules_expected_{key}', get(f'aac_rules_edit_{key}'), 'onclick'),
                        set_value(f'aac_rules_request_{key}', f"Select_CString(EqualTo_string({get(f'aac_rules_edit_{key}')}, ''), '', {get(f'aac_rules_request_{key}')})", 'onclick'),
                        set_value(f'aac_rules_edit_{key}', "''", 'onclick')))
    edits.append((first.start, first.start, '\n'.join(capture) + '\n'))
    enabled = next(p for p in apply_button.properties if p.key == 'enabled')
    edits.append((enabled.start, enabled.end,
        f'enabled = "[And({enabled.value[1:-1]}, And({ready()}, And(EqualTo_string({get("aac_rules_adjusting")}, \'\'), EqualTo_string({get("aac_bm_pending")}, \'\'))))]"'))
    return apply_edits(source, edits)
