"""Entrada nativa a Nueva partida y protección de Intro en la pantalla destino."""
from gui_source import apply_edits, parse

BOOKMARKS = 'game/gui/frontend_bookmarks.gui'
BOOKMARKS_HASH = 'B10F7DF924B7FB3E319F4DADA17663D51F3C79744C8A41D6AFA9D5D6DDD7C80C'
# tab_14 ya está definido sin tecla en shortcuts.shortcuts de esta versión.
# Cambia el atajo del control real; no crea otro callback ni altera su enabled.
NEW_GAME_SHORTCUT = "[Select_CString(And(GetVariableSystem.Exists('aac_active'), GetVariableSystem.HasValue('aac_focus', 'new')), 'confirm', 'tab_14')]"


def protect_bookmarks(source: str) -> str:
    """Conserva acciones nativas; Intro nunca inicia una campaña en este alcance."""
    tree = parse(source)
    roots = [b for b in tree.children if b.get('name') == 'frontend_bookmarks']
    starts = [b for b in tree.descendants() if b.get('name') == 'start_button']
    if len(roots) != 1 or len(starts) != 1:
        raise ValueError('Contrato de raíz o botón Empezar incompatible.')
    shortcuts = [p for b in tree.descendants() for p in b.properties
                 if p.key == 'shortcut' and p.value in ('confirm', 'confirm_2')]
    if len(shortcuts) != 2 or any(p not in starts[0].properties for p in shortcuts):
        raise ValueError('Confirmaciones de Nueva partida incompatibles.')
    edits = [(p.start, p.end, '# Confirmación accesible pendiente en esta pantalla.') for p in shortcuts]
    guard = '''
    button = {
        name = aac_bookmarks_block_confirm
        size = { 1 1 }
        alpha = 0
        shortcut = confirm
        shortcut = confirm_2
        onclick = "[NOP]"
    }
'''
    edits.append((roots[0].closing, roots[0].closing, guard))
    return apply_edits(source, edits)