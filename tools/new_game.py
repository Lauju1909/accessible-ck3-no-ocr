"""Entrada nativa a Nueva partida y protección de Intro en la pantalla destino."""
from gui_source import apply_edits, parse

BOOKMARKS = 'game/gui/frontend_bookmarks.gui'
BOOKMARKS_HASH = '921B6E34DB65E235E6159294F16664B98228065D50B26DBE203BC01F5BD699DD'
# Intro en el menú principal: receptores fijos hijos del botón original.
# Run f52579ef (0.2.8) demostró que un `shortcut` dinámico no se reevalúa: tras pasar
# el foco por Nueva partida, `confirm` quedó registrado allí y Intro con foco en
# Continuar inició Nueva partida. La competencia se gobierna solo con `enabled`.
# Como hijos heredan visibilidad, habilitación y contexto de datos del botón original
# (partida con DLC ausente, sin partidas guardadas).
# 0.8.1: Cargar y Configuración, que ya tenían hoja en el menú de pausa (front_load_sheet, settings_sheet.front_widgets).
CONFIRM_ACTIONS = {'new': '[FrontEndMainView.OnNewGame]', 'continue': '[FrontEndLoadView.OnContinue]',
                   'load': '[FrontEndMainView.OnLoad]', 'settings': '[FrontEndMainView.OnSettings]'}


def confirm_receiver(logical: str, before: tuple[str, ...] = ()) -> str:
    """Receptor de Intro hijo del botón original.

    «before» son onclick previos a la acción nativa, los mismos que se insertan en el botón (p. ej. la marca de
    Configuración abierta desde el menú principal).
    """
    sound = ('        clicksound = "event:/SFX/UI/Generic/sfx_ui_generic_start_game"\n'
             if logical == 'continue' else '')
    extra = ''.join(f'        {line}\n' for line in before)
    return f'''
    button = {{
        name = aac_confirm_{logical}
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And(GetVariableSystem.Exists('aac_active'), GetVariableSystem.HasValue('aac_focus', '{logical}'))]"
        shortcut = confirm
{sound}        onclick = "[GetVariableSystem.Clear('aac_active')]"
{extra}        onclick = "{CONFIRM_ACTIONS[logical]}"
    }}
'''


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