"""Integra la base modal. No habilita todavía edición de listas ni campañas."""
from __future__ import annotations

from gui_source import apply_edits, parse
from semantic_gui import CONTROLS, additions
from tutorial import MODIFIERS, focused
from window_navigation import controller, desired, observed, lifecycle


def native_fallback(button, shortcut: str, name: str) -> str:
    callbacks = '\n'.join(f'onclick = "{p.value}"' for p in button.properties if p.key == 'onclick')
    if not callbacks:
        raise ValueError(f'Receptor nativo sin callback: {name}')
    owner = "GetVariableSystem.Exists('aac_bookmarks_active')"
    if name.startswith('rules_'):
        owner = f"Or({owner}, GetVariableSystem.HasValue('aac_lobby_active', 'yes'))"
    return f'''button = {{ name = aac_native_fallback_{name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut}
        enabled = "[Not({owner})]"
        {callbacks}
    }}'''


def adapt_bookmarks(source: str, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    edits = []
    for b in tree.descendants():
        name = b.get('name') or ''
        is_close = b.kind == '"button_close"' and any(p.key == 'onclick' and p.value == '[GameSetup.OnSkipTutorial]' for p in b.properties)
        if name == 'back_button' or is_close:
            window, key = ('tutorial', 'close') if is_close else ('bookmarks', 'back')
            for p in b.properties:
                if p.key == 'shortcut':
                    edits.append((p.start, p.end, ''))
            old_enabled = b.get('enabled')
            gate = f'And({MODIFIERS}, {focused(window, key)})'
            if old_enabled:
                gate = f'And({old_enabled[1:-1]}, {gate})'
                p = next(p for p in b.properties if p.key == 'enabled')
                edits.append((p.start, p.end, f'enabled = "[{gate}]"'))
            else:
                edits.append((b.closing, b.closing, f'\nenabled = "[{gate}]"'))
            edits.append((b.closing, b.closing, '\nshortcut = confirm\nshortcut = close_window\n'))
        if b.kind == '"button_close_tooltip"' and b.get('tooltip') == 'CLOSE_TOOLTIP':
            for p in b.properties:
                if p.key == 'shortcut':
                    edits.append((p.start, p.end, '# Escape pertenece al receptor Cerrar.'))
        if name in ('aac_enter_bookmarks', 'aac_enter_tutorial'):
            # Retirar el widget completo (el parser sitúa opening en la llave).
            start = source.rfind('widget', 0, b.opening)
            edits.append((start, b.closing + 1, ''))
        if name in ('aac_bookmarks_block_confirm', 'aac_bookmarks_block_escape'):
            enabled = next(p for p in b.properties if p.key == 'enabled')
            original = enabled.value[1:-1]
            base = f'Or({observed("bookmarks")}, {observed("tutorial")})'
            if name.endswith('confirm'):
                focused_action = "And(GetVariableSystem.HasValue('aac_bookmarks_focus', 'options'), Or(GetVariableSystem.HasValue('aac_options_focus', 'rules'), Or(GetVariableSystem.HasValue('aac_options_focus', 'dlc'), And(GetVariableSystem.HasValue('aac_options_focus', 'ironman'), And(Not(HasGameStartedForTheFirstTime), EqualTo_string(GetVariableSystem.Get('aac_ironman_pending'), ''))))))"
                base = f'And({base}, Not({focused_action}))'
            edits.append((enabled.start, enabled.end, f'enabled = "[And({base}, {original})]"'))
    # Abrir desde código no modifica estos indicadores; solo inicializa el foco
    # de una sesión de Nueva partida que está empezando realmente.
    show = next(b for b in root.children if b.kind == 'state' and b.get('name') == '_show')
    init = ["on_start = \"[GetVariableSystem.Set('aac_options_focus', 'rules')]\""]
    init.append("on_start = \"[GetVariableSystem.Clear('aac_ironman_pending')]\"")
    for name in ('bookmarks', 'tutorial', 'rules', 'rules_preset', 'dlc', 'dlc_info'):
        init.append(f"on_start = \"[GetVariableSystem.Clear('aac_{name}_focus')]\"")
    for name in ('aac_stack', 'aac_window_pending', 'aac_semantic_signature',
                 'aac_saved_focus_groups', 'aac_saved_focus_scenarios', 'aac_saved_focus_characters'):
        init.append(f"on_start = \"[GetVariableSystem.Clear('{name}')]\"")
    edits.append((show.closing, show.closing, '\n' + '\n'.join(init)))
    # Tras activar Nueva partida, inicializar explícitamente la ventana efectiva.
    # Un observador que nace visible puede no recibir _show; no depender de él.
    edits.append((show.closing, show.closing,
                  f'\non_finish = "[PdxGuiTriggerAllAnimations(Concatenate(\'aac_initialize_\', {desired()}))]"'))
    edits.append((root.closing, root.closing, controller(session) + additions('bookmarks', session)))
    # La lista DLC hereda DlcCollection del control nativo.
    dlc = next(b for b in tree.descendants() if b.get('name') == 'dlc_list_overlay')
    edits.append((dlc.closing, dlc.closing, additions('dlc', session)))
    for header in (b for b in dlc.descendants() if b.kind == 'header_pattern'):
        edits.append((header.closing, header.closing,
                      '\nblockoverride "button_close_tooltip" { tooltip = "CLOSE_TOOLTIP" }'))
        button = next(b for b in header.children if b.kind == '"button_close"')
        edits.append((button.closing, button.closing, native_fallback(button, 'close_window', 'dlc')))
    return apply_edits(source, edits)


def adapt_modal(source: str, root_name: str, window: str, session: str) -> str:
    source = lifecycle(source, root_name, window)
    tree = parse(source)
    root = next(b for b in tree.descendants() if b.get('name') == root_name)
    edits = [(root.closing, root.closing, additions(window, session))]
    # Los receptores originales de Escape compiten entre Cerrar/Aplicar. Se
    # conserva cada callback; el teclado usa receptores separados con enabled.
    for b in [root, *root.descendants()]:
        # No tocar las plantillas de otros subdiálogos al adaptar el padre.
        if b is not root and any(p.key == 'name' and p.value == 'game_rules_preset' for p in b.properties):
            continue
        for p in b.properties:
            if p.key == 'shortcut' and p.value in ('close_window', 'confirm', 'confirm_2'):
                edits.append((p.start, p.end, native_fallback(b, p.value, f'{window}_{p.start}')))
        if b.kind == 'header_pattern':
            edits.append((b.closing, b.closing, '\nblockoverride "button_close_tooltip" { tooltip = "CLOSE_TOOLTIP" }'))
    return apply_edits(source, edits)
