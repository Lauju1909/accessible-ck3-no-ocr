"""Selecciona el destacado enfocado y comprueba la selección antes de leer."""
from __future__ import annotations

from bookmark_accessibility import CollectionSpec, valid
from gui_source import parse
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import get, join, set_value
from window_navigation import active


def conjunction(*checks: str) -> str:
    result = checks[-1]
    for check in reversed(checks[:-1]):
        result = f'And({check}, {result})'
    return result


def build(session: str, spec: CollectionSpec, actions: tuple[str, ...]) -> tuple[str, SemanticControl]:
    scope = conjunction(active('bookmarks'),
        f"GetVariableSystem.HasValue('aac_character_session', '{session}')",
        spec.visible, spec.identity.known)
    focused = conjunction(scope, valid(spec),
        "GetVariableSystem.HasValue('aac_col_activation_ready', 'yes')",
        f"EqualTo_string({spec.identity.value}, {get('aac_col_focus_identity')})")
    same_request = conjunction(scope,
        f"EqualTo_string({get('aac_inspect_identity')}, {spec.identity.value})",
        f"EqualTo_string({get('aac_inspect_generation')}, {get('aac_generation')})",
        f"EqualTo_string({get('aac_inspect_context')}, {spec.context})")
    complete = conjunction(same_request, focused, spec.selected,
        f"EqualTo_string({get('aac_collection_pending')}, '')",
        f"Not(EqualTo_string({get('aac_inspect_mode')}, ''))")
    # dispatch conserva el último anuncio enviado para deduplicar. Esperar a
    # que esté vacío bloquea la ficha después del primer anuncio de la pantalla.
    control = SemanticControl('bookmarks', 'character_tooltip', 'text', "'Información del personaje'",
                              'game/gui/frontend_bookmarks.gui:4070', value='BookmarkCharacter.GetTooltip')
    identity = join(["'aac_character_tooltip/'", spec.identity.value])
    buttons = []
    for mode, name, shortcut, modifier in (
        ('open', 'aac_character_open_key', '_alt_v', 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'),
        ('tooltip', 'aac_bookmark_tooltip_key', '_shift_v', 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))'),
    ):
        gate = conjunction(focused, modifier, f"EqualTo_string({get('aac_inspect_mode')}, '')")
        changes = [('aac_inspect_mode', f"'{mode}'"), ('aac_inspect_identity', spec.identity.value),
                   ('aac_inspect_generation', get('aac_generation')), ('aac_inspect_context', spec.context),
                   ('aac_saved_focus_characters', spec.identity.value), ('aac_bm_pending', "''"),
                   ('aac_inspect_status', "''"), ('aac_inspect_elapsed', "''")]
        statements = set_value('aac_inspect_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')
        allowed = "GetVariableSystem.HasValue('aac_inspect_allowed', 'yes')"
        statements += '\n' + '\n'.join(set_value(k, f"Select_CString({allowed}, {v}, {get(k)})", 'onclick') for k, v in changes)
        # on_start se ejecuta en el despacho autorizado; no se difiere la
        # llamada nativa hasta después de reconstruir la lista de personajes.
        statements += f'''\nonclick = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({allowed}, 'aac_inspect_select', 'aac_inspect_noop'))]"'''
        buttons.append(f'button = {{ name = {name} size = {{ 1 1 }} alpha = 0 shortcut = {shortcut} enabled = "[{gate}]" {statements} }}')
    native = '\n'.join(f'on_start = "{action}"' for action in actions)
    native += '\n' + '\n'.join(set_value(k, "''", 'on_start') for k in
                               ('aac_col_generation', 'aac_col_activation_ready', 'aac_collection_pending', 'aac_col_phase', 'aac_col_journal'))
    tooltip_gate = conjunction(complete, "GetVariableSystem.HasValue('aac_inspect_mode', 'tooltip')")
    tree = parse(publisher(control, session, identity_expression=identity, focus_expression=tooltip_gate))
    state = next(block for block in tree.descendants() if block.kind == 'state')
    tooltip = '\n'.join(f'on_finish = "{prop.value}"' for prop in state.properties if prop.key == 'on_finish')
    opened = conjunction(complete, "GetVariableSystem.HasValue('aac_inspect_mode', 'open')")
    finish = set_value('aac_inspect_completed', f"Select_CString({complete}, 'yes', '')")
    finish += '\n' + set_value('aac_inspect_open_allowed', f"Select_CString({opened}, 'yes', '')")
    finish += '\n' + set_value('aac_semantic_signature', f"Select_CString({complete}, '', {get('aac_semantic_signature')})")
    finish += '\n' + tooltip
    allowed = "GetVariableSystem.HasValue('aac_inspect_open_allowed', 'yes')"
    finish += '\n' + '\n'.join(set_value(k, f"Select_CString({allowed}, {v}, {get(k)})") for k,v in (
        ('aac_character_focus', "'name'"), ('aac_character_open', "'yes'"), ('aac_related_owner', "''"),
        ('aac_character_tooltip', "''")))
    finish += '\n' + set_value('aac_inspect_mode', f"Select_CString(GetVariableSystem.HasValue('aac_inspect_completed', 'yes'), '', {get('aac_inspect_mode')})")
    pending = conjunction(active('bookmarks'),
        f"GetVariableSystem.HasValue('aac_character_session', '{session}')",
        f"Not(EqualTo_string({get('aac_inspect_mode')}, ''))")
    return f'''widget = {{ name = aac_bookmark_inspect_model size = {{ 1 1 }} alwaystransparent = yes
        datamodel = "[{spec.model}]"
        item = {{ widget = {{ name = aac_bookmark_inspect_row size = {{ 1 1 }} alwaystransparent = yes
            {''.join(buttons)}
            state = {{ name = aac_inspect_noop duration = 0.01 }}
            state = {{ name = aac_inspect_select duration = 0.01 {native} }}
            state = {{ name = aac_inspect_complete trigger_when = "[{complete}]" duration = 0.01 {finish} }}
        }} }}
        {selection_timeout('aac_inspect', pending, 'aac_inspect_mode')}
    }}''', control


def selection_timeout(prefix: str, pending: str, request: str) -> str:
    """Reloj de solicitud sin finales antiguos capaces de caducar una nueva.

    El receptor pone elapsed a vacío en cada solicitud. Los intervalos solo
    cuentan mientras esa superficie espera; no quedan temporizadores de
    cinco segundos asociados a solicitudes canceladas.
    """
    elapsed = get(prefix + '_elapsed')
    expired = conjunction(pending, f"EqualTo_string({elapsed}, '{'t' * 20}')")
    return f'''state = {{ name = {prefix}_clock trigger_on_create = yes duration = 0.25 next = {prefix}_timeout
            on_finish = "[NOP]"
        }}
        state = {{ name = {prefix}_timeout duration = 0.01 next = {prefix}_clock
            {set_value(prefix + '_elapsed', f"Select_CString({pending}, Concatenate({elapsed}, 't'), '')")}
            {set_value(prefix + '_expired', f"Select_CString({expired}, 'yes', '')")}
            {set_value(prefix + '_status', f"Select_CString(GetVariableSystem.HasValue('{prefix}_expired', 'yes'), 'failed', {get(prefix + '_status')})")}
            {set_value(request, f"Select_CString(GetVariableSystem.HasValue('{prefix}_expired', 'yes'), '', {get(request)})")}
        }}'''
