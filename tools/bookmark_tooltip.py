"""Tooltip del destacado enfocado, sin modificar la selección nativa."""
from __future__ import annotations

from bookmark_accessibility import CollectionSpec, valid
from gui_source import parse
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import get, join, set_value
from window_navigation import active


def build(session: str, spec: CollectionSpec) -> tuple[str, SemanticControl]:
    checks = [active('bookmarks'), valid(spec),
              f"GetVariableSystem.HasValue('aac_character_session', '{session}')",
              "GetVariableSystem.HasValue('aac_col_activation_ready', 'yes')",
              spec.visible, spec.identity.known,
              f"EqualTo_string({spec.identity.value}, {get('aac_col_focus_identity')})",
              'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))']
    gate = checks[-1]
    for check in reversed(checks[:-1]):
        gate = f'And({check}, {gate})'
    control = SemanticControl('bookmarks', 'character_tooltip', 'text', "'Información del personaje'",
                              'game/gui/frontend_bookmarks.gui:4070', value='BookmarkCharacter.GetTooltip')
    identity = join(["'aac_character_tooltip/'", spec.identity.value])
    # Reutilizar exactamente la serialización AAC5, pero evaluar y capturar
    # dentro del callback autorizado, sin una petición diferida susceptible
    # de ejecutarse sobre otra fila tras mover el cursor.
    tree = parse(publisher(control, session, identity_expression=identity, focus_expression=gate))
    state = next(block for block in tree.descendants() if block.kind == 'state')
    callbacks = '\n'.join(f'onclick = "{prop.value}"' for prop in state.properties if prop.key == 'on_finish')
    reset = set_value('aac_semantic_signature', f"Select_CString({gate}, '', {get('aac_semantic_signature')})", 'onclick')
    return f'''widget = {{ name = aac_bookmark_tooltip_model size = {{ 1 1 }} alwaystransparent = yes
        datamodel = "[{spec.model}]"
        item = {{ button = {{ name = aac_bookmark_tooltip_key size = {{ 1 1 }} alpha = 0
            shortcut = _shift_v enabled = "[{gate}]"
            {reset}
            {callbacks}
        }} }}
    }}''', control
