"""Reloj de campana: lectura viva y aviso posterior a OnPause, sin mover foco."""
from __future__ import annotations

from gui_source import apply_edits, parse
from shortcut_diagnostics import get, set_value, join, boolean

SOURCE = 'game/gui/hud.gui'
ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
MODIFIERS = 'And(IsShiftDown, Not(Or(IsAltDown, IsCtrlDown)))'
QUERY = f'And({ACTIVE}, And(Not(IsPauseMenuShown), {MODIFIERS}))'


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


def input_marker(session: str, kind: str) -> str:
    return f'onclick = "[ExecuteConsoleCommand(\'help help AAC_CLOCK_INPUT1|{session}|{kind}|AAC_END|\')]"'


def widgets(session: str) -> str:
    # Una animacion posterior al callback nativo da tiempo a actualizar pausa.
    # Solo se transportan consultas solicitadas; no narrar cada tick de fecha.
    gen, rev = get('aac_clock_generation'), get('aac_clock_revision')
    rollover = "GetVariableSystem.HasValue('aac_clock_revision', '" + 'r'*1024 + "')"
    generation = f"Select_CString(EqualTo_string({gen}, ''), 'g', Select_CString({rollover}, Concatenate({gen}, 'g'), {gen}))"
    revision = f"Select_CString({rollover}, 'r', Concatenate({rev}, 'r'))"
    speed = "'invalid'"
    for value in reversed(range(1, 6)):
        speed = f"Select_CString(EqualTo_int32(GetCurrentGameSpeed, '(int32){value}'), '{value}', {speed})"
    wire = join([f"'help help AACT1|{session}|'", gen, "'|'", rev, "'|'",
        get('aac_clock_pending'), "'|'", 'GetCurrentDate.GetStringLong', "'|'",
        speed, "'|'", boolean('IsManuallyPaused'), "'|'",
        boolean('IsPausedByEvent'), "'|'", boolean('IsPausedBySuccession'),
        "'|AAC_REASON|'", 'GetPausedByEventReason', "'|AAC_END| " + 'x'*8192 + "'"])
    updates = '\n'.join((set_value('aac_clock_generation', generation),
        set_value('aac_clock_revision', revision), set_value('aac_clock_wire', wire),
        set_value('aac_clock_pending', "''"),
        'on_finish = "[ExecuteConsoleCommand(GetVariableSystem.Get(\'aac_clock_wire\'))]"'))
    return f'''widget = {{ name = aac_campaign_clock size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        button = {{ name = aac_clock_query size = {{ 1 1 }} alpha = 0
            shortcut = _shift_z enabled = "[{QUERY}]" {pending('query')} {input_marker(session, 'query')}
        }}
        widget = {{ name = aac_clock_publish size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, Not(EqualTo_string({get('aac_clock_pending')}, '')))]"
            state = {{ name = _show duration = 0.05 {updates} }}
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
    edits.append((pause[0].closing, pause[0].closing, '\n' + pending('pause') + '\n' + input_marker(session, 'pause') + '\n'))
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
            enabled = f'Not(And({ACTIVE}, {MODIFIERS}))' if kind == 'speed_down' else "'(bool)yes'"
            edits.append((block.closing + 1, block.closing + 1, f'''
                {block.kind} = {{ name = aac_native_{marker}_{index} size = {{ 0 0 }}
                    shortcut = {shortcut_name} enabled = "[{enabled}]"
                    onclick = "[{action}]" {pending(kind)} {input_marker(session, marker)} {sounds}
                }}'''))
    timeline = next(b for b in tree.children if b.get('name') == 'timeline_widget')
    edits.append((timeline.closing, timeline.closing, '\n' + widgets(session)))
    return apply_edits(source, edits)
