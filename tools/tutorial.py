"""Adaptación acotada del modal de bienvenida y retorno, dentro de la GUI nativa."""
from __future__ import annotations
from dataclasses import dataclass
from gui_source import apply_edits, parse

MODIFIERS = 'Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown)))'

@dataclass(frozen=True)
class Reading:
    window: str
    logical_id: str
    role: str
    name: str
    description: str = "''"

READINGS = (
    Reading('tutorial', 'title', 'text', "Localize('GAMESETUP_TUTORIAL_PROMPT_HEADER')",
            "'Usa las flechas arriba y abajo para leer este diálogo. Intro solo activa Cerrar cuando está enfocado.'"),
    Reading('tutorial', 'intro', 'text', "Localize('GAMESETUP_TUTORIAL_PROMPT_INTRO')"),
    Reading('tutorial', 'recommend', 'text', "Localize('GAMESETUP_TUTORIAL_PROMPT_RECOMMEND')"),
    Reading('tutorial', 'close', 'button', "Localize('CLOSE_LABEL')",
            "'Cierra la bienvenida y continúa en Nueva partida sin iniciar el tutorial.'"),
    Reading('bookmarks', 'summary', 'text', 'GameSetup.GetBookmarkName',
            "Concatenate(GameSetup.GetSelectedDate.GetStringLong, '. Nueva partida. La selección de personajes todavía no está adaptada. Pulsa abajo para enfocar Atrás e Intro para volver al menú inicial.')"),
    Reading('bookmarks', 'back', 'button', "Localize('BACK_LABEL')"),
)


def concatenate(parts: list[str]) -> str:
    result = parts[-1]
    for part in reversed(parts[:-1]):
        result = f'Concatenate({part}, {result})'
    return result


def contracts() -> list[dict[str, str]]:
    lines = {'title': 4067, 'intro': 4107, 'recommend': 4116, 'close': 4075, 'summary': 1519, 'back': 871}
    return [dict(window=r.window, logical_id=r.logical_id, identity=f'aac_{r.window}_{r.logical_id}',
                 section=r.window, role=r.role, source=f'game/gui/frontend_bookmarks.gui:{lines[r.logical_id]}') for r in READINGS]


def active(window: str) -> str:
    from window_navigation import observed
    modal = 'GameSetup.ShouldShowTutorialPrompt'
    condition = modal if window == 'tutorial' else f'Not({modal})'
    return (f"And(GetVariableSystem.Exists('aac_bookmarks_active'), And({condition}, "
            f"And({observed(window)}, And(EqualTo_string(GetVariableSystem.Get('aac_window_pending'), ''), "
            f"GetVariableSystem.HasValue('aac_window', '{window}')))))")


def focused(window: str, logical: str) -> str:
    return f"And({active(window)}, GetVariableSystem.HasValue('aac_{window}_focus', '{logical}'))"


def shortcut(condition: str, name: str) -> str:
    return f"[Select_CString(And({MODIFIERS}, {condition}), '{name}', 'tab_14')]"


def sequence(window: str) -> str:
    generation = "GetVariableSystem.Get('aac_generation')"
    revision = "GetVariableSystem.Get('aac_revision')"
    rollover = f"GetVariableSystem.HasValue('aac_revision', '{'r'*1024}')"
    new_generation = f"Select_CString({rollover}, Concatenate({generation}, 'g'), {generation})"
    new_revision = f"Select_CString({rollover}, 'r', Concatenate({revision}, 'r'))"
    return f'''on_finish = "[GetVariableSystem.Set('aac_generation', Select_CString({active(window)}, {new_generation}, {generation}))]"
    on_finish = "[GetVariableSystem.Set('aac_revision', Select_CString({active(window)}, {new_revision}, {revision}))]"'''



def publisher(reading: Reading, session: str, *, collections: bool = False) -> str:
    r = reading
    description = r.description
    if collections and r.window == 'bookmarks' and r.logical_id == 'summary':
        description = "Concatenate(GameSetup.GetSelectedDate.GetStringLong, '. Nueva partida. Izquierda y derecha recorren resumen, grupos, escenarios, personajes, Elegir otro personaje, opciones y Atrás. Arriba y abajo recorren elementos, también durante la carga. Intro selecciona el elemento enfocado. Elegir otro personaje abre el mapa; dentro, G explora las regiones. Opciones permite abrir Reglas, leer Ironman y abrir DLC. Desde el resumen, abajo enfoca Atrás e Intro vuelve al menú.')"
    command = concatenate([
        f"'help help AAC2|{session}|{r.window}|'", "GetVariableSystem.Get('aac_generation')", "'|'",
        "GetVariableSystem.Get('aac_revision')",
        f"'|{r.logical_id}|aac_{r.window}_{r.logical_id}|{r.window}|{r.role}|enabled|'",
        r.name, "'|AAC_DESCRIPTION|'", description, "'|AAC_END|'", "' " + 'x'*8192 + "'",
    ])
    condition = f"And({focused(r.window, r.logical_id)}, Not(GetVariableSystem.HasValue('aac_start_notice', 'yes')))"
    return f'''widget = {{
        name = aac_read_{r.window}_{r.logical_id}
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[And({condition}, GetVariableSystem.Exists('aac_bm_transport_pulse'))]"
        state = {{
            name = _show
            duration = 0.01
            on_finish = "[GetVariableSystem.Set('aac_bm_pending', Select_CString({condition}, {command}, GetVariableSystem.Get('aac_bm_pending')))]"
        }}
    }}'''


def window_controller(window: str) -> str:
    order = tuple(r.logical_id for r in READINGS if r.window == window)
    condition = 'GameSetup.ShouldShowTutorialPrompt'
    if window == 'bookmarks':
        condition = f'Not({condition})'
    result = f'''widget = {{
        name = aac_enter_{window}
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[And(GetVariableSystem.Exists('aac_bookmarks_active'), {condition})]"
        state = {{
            name = _show
            duration = 0.05
            on_finish = "[GetVariableSystem.Clear('aac_bm_pending')]"
            on_finish = "[GetVariableSystem.Clear('aac_bm_dispatch')]"
            on_finish = "[GetVariableSystem.Set('aac_generation', Concatenate(GetVariableSystem.Get('aac_generation'), 'g'))]"
            on_finish = "[GetVariableSystem.Set('aac_revision', 'r')]"
            on_finish = "[GetVariableSystem.Set('aac_{window}_focus', '{order[0]}')]"
            on_finish = "[GetVariableSystem.Set('aac_window', '{window}')]"
        }}
    }}'''
    for direction, delta in (('up', -1), ('down', 1)):
        value = f"GetVariableSystem.Get('aac_{window}_focus')"
        for index, logical in reversed(list(enumerate(order))):
            target = order[max(0, min(len(order)-1, index+delta))]
            value = f"Select_CString(GetVariableSystem.HasValue('aac_{window}_focus', '{logical}'), '{target}', {value})"
        # La mutación se revalida al terminar; una animación del modal cerrado no mueve el fondo.
        result += f'''state = {{
            name = aac_{window}_{direction}
            duration = 0.01
            {sequence(window)}
            on_finish = "[GetVariableSystem.Set('aac_{window}_focus', Select_CString({active(window)}, {value}, GetVariableSystem.Get('aac_{window}_focus')))]"
        }}
        button = {{
            name = aac_{window}_key_{direction}
            size = {{ 1 1 }}
            alpha = 0
            shortcut = "{shortcut(active(window), '_'+direction)}"
            onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_{window}_{direction}')]"
        }}'''
    return result


def adapt_tutorial(source: str, session: str, transport: str, *, collections: bool = False) -> str:
    """Añade lectura y cierre; no añade ninguna acción de inicio de campaña."""
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    headers = [b for b in tree.descendants() if b.kind == '"button_close"' and b.get('onclick') == '[GameSetup.OnSkipTutorial]']
    backs = [b for b in tree.descendants() if b.get('name') == 'back_button']
    if len(headers) != 1 or len(backs) != 1:
        raise ValueError('Cierre del tutorial o regreso de Nueva partida incompatible.')
    close, back = headers[0], backs[0]
    # El override hereda Escape de header_pattern; reemplazar el bloque de tooltip
    # permite acotarlo al modal. Intro se añade al botón original, no a una copia.
    header = close.parent
    assert header is not None
    edits = [(close.closing, close.closing,
              f'\nshortcut = "{shortcut(focused("tutorial", "close"), "confirm")}"\n')]
    edits.append((header.closing, header.closing, f'''
        blockoverride "button_close_tooltip" {{
            tooltip = "CLOSE_TOOLTIP"
            shortcut = "{shortcut(active('tutorial'), 'close_window')}"
        }}
    '''))
    back_key = next(p for p in back.properties if p.key == 'shortcut')
    # Escape no pasa al fondo tras cerrar el modal: requiere enfocar Atrás primero.
    edits.append((back_key.start, back_key.end,
                  f'shortcut = "{shortcut(focused("bookmarks", "back"), "close_window")}"'))
    edits.append((back.closing, back.closing,
                  f'\nshortcut = "{shortcut(focused("bookmarks", "back"), "confirm")}"\n'))
    callback = next(p for p in back.properties if p.key == 'onclick')
    edits.append((callback.start, callback.start,
                  'onclick = "[GetVariableSystem.Set(\'aac_return_main\', \'yes\')]"\n'
                  'onclick = "[GetVariableSystem.Clear(\'aac_bookmarks_active\')]"\n'))
    # En e4398166 los guards recibieron teclas aunque su shortcut condicional
    # debía ser tab_14. Ceder mediante enabled, como en el menú ya comprobado.
    # Mantener las asignaciones nativas: no duplicar ni redirigir sus callbacks.
    guard = next(b for b in tree.descendants() if b.get('name') == 'aac_bookmarks_block_confirm')
    alt_key = next(p for p in guard.properties if p.key == 'shortcut' and p.value == 'confirm_2')
    release = (f'Or({focused("tutorial", "close")}, Or({focused("bookmarks", "back")}, '
               "GetVariableSystem.HasValue('aac_col_activation_ready', 'yes')))")
    running = "GetVariableSystem.Exists('aac_bookmarks_active')"
    edits.append((guard.closing, guard.closing,
                  f'\nenabled = "[And({running}, And({MODIFIERS}, Not({release})))]"\n'))
    # Alt+C debe seguir protegido cuando el guard de Intro cede.
    edits.append((alt_key.start, alt_key.end, '# Alt+C tiene un bloqueador independiente.'))
    alt_guard = f'''button = {{
        name = aac_bookmarks_block_alt_confirm
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[{running}]"
        shortcut = confirm_2
        onclick = "[NOP]"
    }}'''
    # Escape cede al modal, o a Atrás cuando está enfocado; bloquea el fondo
    # mientras cambia la ventana y hasta que el jugador seleccione Atrás.
    escape_release = f'Or({active("tutorial")}, {focused("bookmarks", "back")})'
    escape_guard = f'''button = {{
        name = aac_bookmarks_block_escape
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And({running}, And({MODIFIERS}, Not({escape_release})))]"
        shortcut = close_window
        onclick = "[NOP]"
    }}'''
    for state in root.children:
        if state.kind == 'state' and state.get('name') == '_show':
            edits.append((state.closing, state.closing, '''
                on_start = "[GetVariableSystem.Clear('aac_bookmarks_active')]"
                on_start = "[GetVariableSystem.Clear('aac_window')]"
                on_start = "[GetVariableSystem.Clear('aac_bm_pending')]"
                on_start = "[GetVariableSystem.Clear('aac_bm_dispatch')]"
                on_finish = "[GetVariableSystem.Set('aac_bookmarks_active', 'yes')]"
            '''))
        if state.kind == 'state' and state.get('name') == '_hide':
            edits.append((state.closing, state.closing,
                          '\non_start = "[GetVariableSystem.Clear(\'aac_bookmarks_active\')]"\n'))
    # El transporte del menú no debe compartir pulsos ni mensajes con otra ventana.
    scoped = transport.replace('aac_transport', 'aac_bm_transport').replace('aac_single_emitter', 'aac_bm_emitter')
    for old, new in (('aac_pending','aac_bm_pending'), ('aac_dispatch','aac_bm_dispatch'),
                     ('aac_emitting','aac_bm_emitting'), ('aac_active','aac_bookmarks_active')):
        scoped = scoped.replace(old, new)
    additions = window_controller('tutorial') + window_controller('bookmarks')
    additions += ''.join(publisher(r, session, collections=collections) for r in READINGS)
    edits.append((root.closing, root.closing, additions + scoped + escape_guard + alt_guard))
    return apply_edits(source, edits)
