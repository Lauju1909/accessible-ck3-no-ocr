"""Reloj de campana: lectura viva y aviso posterior a OnPause, sin mover foco."""
from __future__ import annotations

import campaign_sheets
from gui_source import apply_edits, parse
from shortcut_diagnostics import get, set_value, join, boolean

SOURCE = 'game/gui/hud.gui'
ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
MODIFIERS = 'And(IsShiftDown, Not(Or(IsAltDown, IsCtrlDown)))'
QUERY = f'And({ACTIVE}, And(Not(IsPauseMenuShown), {MODIFIERS}))'
ALT_ONLY = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
OUTBOX = 'aac_clock_outbox'


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACT1', shortcut='Shift+Z', pause_shortcut='Espacio',
                source=SOURCE, single_player_only=True, moves_focus=False,
                pause_result='observed-after-native-callback',
                speed_shortcuts={'down': 'Z', 'up': 'X'},
                speed_result='observed-after-native-callback')


def pending(kind: str, event: str = 'onclick') -> str:
    gate = QUERY if kind == 'query' else ACTIVE
    return set_value('aac_clock_pending',
        f"Select_CString({gate}, '{kind}', {get('aac_clock_pending')})", event)


SPEED = "'invalid'"
for _value in reversed(range(1, 6)):
    SPEED = f"Select_CString(EqualTo_int32(GetCurrentGameSpeed, '(int32){_value}'), '{_value}', {SPEED})"
# Unas 16 comprobaciones (~1 s) antes de publicar aunque el estado no cambie.
TIMEOUT = 'w' * 16
# Latido del reloj: TimelineWidget solo existe en el contexto de timeline_widget.
TIMELINE = 'aac_timeline_alive'


def capture() -> str:
    """Estado previo a la acción nativa; debe ejecutarse antes de ella."""
    return '\n'.join((set_value('aac_clock_before_speed', SPEED, 'onclick'),
                      set_value('aac_clock_before_paused', boolean('IsManuallyPaused'), 'onclick'),
                      set_value('aac_clock_wait', "''", 'onclick')))


def ready() -> str:
    """El motor aplica velocidad y pausa después del callback: esperar el cambio observado."""
    kind = get('aac_clock_pending')
    changed_speed = f"Not(EqualTo_string({SPEED}, {get('aac_clock_before_speed')}))"
    changed_pause = f"Not(EqualTo_string({boolean('IsManuallyPaused')}, {get('aac_clock_before_paused')}))"
    limit_up = "GetVariableSystem.HasValue('aac_clock_before_speed', '5')"
    limit_down = "GetVariableSystem.HasValue('aac_clock_before_speed', '1')"
    return (f"Or(EqualTo_string({kind}, 'query'), Or(GetVariableSystem.HasValue('aac_clock_wait', '{TIMEOUT}'), "
            f"Or(And(EqualTo_string({kind}, 'pause'), {changed_pause}), "
            f"Or(And(EqualTo_string({kind}, 'speed_up'), Or({changed_speed}, {limit_up})), "
            f"And(EqualTo_string({kind}, 'speed_down'), Or({changed_speed}, {limit_down}))))))")


def widgets(session: str) -> str:
    # Solo se transportan consultas solicitadas; no narrar cada tick de fecha.
    # El mensaje queda en un buzon: solo el emisor unico de la partida llama a
    # consola. En 0.2.3 el marcador de tecla y AACT1 colisionaban y CK3 los rechazaba.
    # En 0.2.4 una espera fija de 0,05 s leia el estado anterior (velocidad 3 tras
    # subir a 4); ahora se publica cuando el estado observado cambia o al agotar la espera.
    gen, rev = get('aac_clock_generation'), get('aac_clock_revision')
    rollover = "GetVariableSystem.HasValue('aac_clock_revision', '" + 'r'*1024 + "')"
    generation = f"Select_CString(EqualTo_string({gen}, ''), 'g', Select_CString({rollover}, Concatenate({gen}, 'g'), {gen}))"
    revision = f"Select_CString({rollover}, 'r', Concatenate({rev}, 'r'))"
    wire = join([f"'help help AACT1|{session}|'", gen, "'|'", rev, "'|'",
        get('aac_clock_pending'), "'|'", 'GetCurrentDate.GetStringLong', "'|'",
        SPEED, "'|'", boolean('IsManuallyPaused'), "'|'",
        boolean('IsPausedByEvent'), "'|'", boolean('IsPausedBySuccession'),
        "'|AAC_REASON|'", 'GetPausedByEventReason', "'|AAC_END|'"])
    publish = "GetVariableSystem.HasValue('aac_clock_ready', 'yes')"
    def when(name: str, value: str) -> str:
        return set_value(name, f'Select_CString({publish}, {value}, {get(name)})')
    updates = '\n'.join((
        set_value('aac_clock_ready', f"Select_CString(And(Not(EqualTo_string({get('aac_clock_pending')}, '')), {ready()}), 'yes', '')"),
        set_value('aac_clock_wait', f"Select_CString({publish}, '', Concatenate({get('aac_clock_wait')}, 'w'))"),
        when('aac_clock_generation', generation), when('aac_clock_revision', revision),
        when('aac_clock_wire', wire), when(OUTBOX, get('aac_clock_wire')),
        when('aac_clock_pending', "''")))
    heartbeat = set_value(TIMELINE, f"Select_CString(TimelineWidget.ShouldBeVisible, 'yes', {get(TIMELINE)})")
    return f'''widget = {{ name = aac_campaign_clock size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        state = {{ name = aac_timeline_wait trigger_on_create = yes duration = 0.05 next = aac_timeline_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = aac_timeline_step on_finish = "[NOP]" }}
        state = {{ name = aac_timeline_step duration = 0.01 next = aac_timeline_wait {heartbeat} }}
        button = {{ name = aac_clock_query size = {{ 1 1 }} alpha = 0
            shortcut = _shift_z enabled = "[{QUERY}]" {capture()} {pending('query')}
        }}
        widget = {{ name = aac_clock_publish size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, Not(EqualTo_string({get('aac_clock_pending')}, '')))]"
            state = {{ name = _show duration = 0.05 next = aac_clock_check on_finish = "[NOP]" }}
            state = {{ name = aac_clock_check duration = 0.01 next = aac_clock_again {updates} }}
            state = {{ name = aac_clock_again duration = 0.05 next = aac_clock_check on_finish = "[NOP]" }}
        }}
    }}'''


def adapt(source: str, shortcuts: str, session: str) -> str:
    # Auditar receptores del juego antes de generar el payload corresponde al generador.
    if '_shift_z = "shift+z"' not in shortcuts:
        raise ValueError('Definicion nativa Shift+Z no reconocida.')
    tree = parse(source)
    edits: list[tuple[int, int, str]] = []
    pause = [b for b in tree.descendants() if any(p.key == 'shortcut' and p.value == 'pause' for p in b.properties)]
    if len(pause) != 1 or [p.value for p in pause[0].properties if p.key == 'onclick'] != ['[OnPause]']:
        raise ValueError('Receptor nativo de Espacio no reconocido.')
    native_pause = next(p for p in pause[0].properties if p.key == 'onclick')
    edits.append((native_pause.start, native_pause.start, capture() + '\n'))
    edits.append((pause[0].closing, pause[0].closing, '\n' + pending('pause') + '\n'))
    # Separar Z/X de +/- permite anunciar solo las teclas solicitadas;
    # los otros atajos conservan sus acciones y sonidos originales.
    for shortcut_name, action, marker, kind in (
            ('decrease_speed_2', 'OnDecreaseGameSpeed', 'decrease_z', 'speed_down'),
            ('increase_speed_2', 'OnIncreaseGameSpeed', 'increase_x', 'speed_up')):
        receivers = [b for b in tree.descendants() if any(p.key == 'shortcut' and p.value == shortcut_name for p in b.properties)]
        if len(receivers) != 2:
            raise ValueError(f'Receptores nativos {shortcut_name} no reconocidos.')
        for index, block in enumerate(receivers):
            if [p.value for p in block.properties if p.key == 'onclick'] != [f'[{action}]']:
                raise ValueError(f'Accion nativa {shortcut_name} modificada.')
            shortcut = next(p for p in block.properties if p.key == 'shortcut' and p.value == shortcut_name)
            edits.append((shortcut.start, shortcut.end, ''))
            sounds = '\n'.join(f'{p.key} = "{p.value}"' for p in block.properties
                               if p.key in ('oversound', 'clicksound'))
            # Mayús+Z es la consulta del reloj y Alt+Z el resumen de campaña: Z nativa cede.
            # 0.6.10: X es de la hoja (restablecer filtros) mientras una de ordenar y filtrar está visible.
            enabled = (f'Not(And({ACTIVE}, Or({MODIFIERS}, {ALT_ONLY})))' if kind == 'speed_down'
                       else f'Not({campaign_sheets.filter_keys_gate()})')
            edits.append((block.closing + 1, block.closing + 1, f'''
                {block.kind} = {{ name = aac_native_{marker}_{index} size = {{ 0 0 }}
                    shortcut = {shortcut_name} enabled = "[{enabled}]"
                    {capture()} onclick = "[{action}]" {pending(kind)} {sounds}
                }}'''))
    timeline = next(b for b in tree.children if b.get('name') == 'timeline_widget')
    edits.append((timeline.closing, timeline.closing, '\n' + widgets(session)))
    return apply_edits(source, edits)
