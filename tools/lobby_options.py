"""Reglas compartidas y dificultad nativa durante la elección inicial."""
from __future__ import annotations

from bookmark_tooltip import conjunction
from geography_gui import equals, lobby_active, lobby_unobstructed
from gui_source import apply_edits, parse
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import Target, callbacks, get, set_value
from tutorial import MODIFIERS

WINDOWS = ('lobby', 'geography', 'lobby_character')
LEVELS = ('very_easy_difficulty', 'easy_difficulty', 'normal_difficulty',
          'hard_difficulty', 'very_hard_difficulty')
SETTING = 'GuiGameRule.GetSetting.GetKey'
TARGETS = tuple(Target(f'{window}_{action}', 'lobby', f'aac_{window}_{action}')
               for window in WINDOWS for action in ('rules_open', 'difficulty_up', 'difficulty_down'))


def known() -> str:
    value = "'(bool)no'"
    for key in LEVELS:
        value = f"Or(EqualTo_string({SETTING}, '{key}'), {value})"
    return value


def destination(delta: int) -> str:
    value = "''"
    for index, key in reversed(tuple(enumerate(LEVELS))):
        target = LEVELS[max(0, min(len(LEVELS) - 1, index + delta))]
        value = f"Select_CString(EqualTo_string({SETTING}, '{key}'), '{target}', {value})"
    return value


def updates(items: tuple[tuple[str, str], ...], gate: str, event: str = 'on_finish') -> str:
    capture = 'aac_option_allowed'
    return '\n'.join((set_value(capture, f"Select_CString({gate}, 'yes', '')", event),
        *(set_value(name, f"Select_CString({equals(capture, 'yes')}, {value}, {get(name)})", event)
          for name, value in items)))


def build(source: str, session: str, window: str = 'lobby') -> tuple[str, dict[str, dict[str, object]]]:
    if window not in WINDOWS:
        raise ValueError('Origen de las opciones del lobby desconocido.')
    button = next(b for b in parse(source).descendants() if b.get('name') == 'game_rules_button')
    if [p.value for p in button.properties if p.key == 'onclick'] != ['[OpenGameRules]']:
        raise ValueError('La apertura nativa de Reglas cambió.')
    prefix = f'aac_{window}'
    # Los buscadores/diseñadores contienen campos de texto. Sus letras no son
    # ajustes. La GUI modal nativa conserva además su propia exclusión de entrada.
    context = conjunction(lobby_unobstructed(session), equals('aac_window', window),
        'Not(HasGameStartedForTheFirstTime)', 'Not(IsPauseMenuShown)',
        "Not(IsGameViewOpen('barbershop'))", "Not(IsGameViewOpen('ruler_designer'))",
        "Not(IsGameViewOpen('find_title'))", f"EqualTo_string({get('aac_window_pending')}, '')")
    idle = conjunction(context, lobby_active(session),
        f"EqualTo_string({get('aac_lc_request')}, '')", f"EqualTo_string({get('aac_geo_action')}, '')")
    alt = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
    open_gate = conjunction(idle, alt)
    target = next(t for t in TARGETS if t.identity == f'{window}_rules_open')
    opening = f'''button = {{ name = {prefix}_rules_open size = {{ 1 1 }} alpha = 0
        shortcut = _alt_r enabled = "[{open_gate}]"
        {callbacks(target, session)}
        {updates((('aac_difficulty_notice', "''"),), open_gate, 'onclick')}
        onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({equals('aac_option_allowed', 'yes')}, '{prefix}_open_rules_native', '{prefix}_options_noop'))]"
    }}
    state = {{ name = {prefix}_open_rules_native duration = 0.01 on_start = "[OpenGameRules]" }}
    state = {{ name = {prefix}_options_noop duration = 0.01 on_start = "[NOP]" }}'''

    buttons = []
    for action, shortcut, delta, direction in (('up', '_x', 1, 'next'), ('down', '_z', -1, 'prev')):
        gate = conjunction(idle, MODIFIERS, 'IsHost', known())
        diag = next(t for t in TARGETS if t.identity == f'{window}_difficulty_{action}')
        request = updates((('aac_difficulty_target', destination(delta)),
            ('aac_difficulty_generation', get('aac_generation')), ('aac_difficulty_window', f"'{window}'"),
            ('aac_difficulty_direction', f"'{direction}'"), ('aac_difficulty_reversed', "''"),
            ('aac_difficulty_before', "''"), ('aac_difficulty_steps', "''"),
            ('aac_difficulty_published', "''"), ('aac_difficulty_busy', "'yes'"),
            ('aac_difficulty_notice', "'yes'"), ('aac_bm_pending', "''"), ('aac_semantic_signature', "''"),
            ('aac_difficulty_result', f"Select_CString(EqualTo_string({SETTING}, {get('aac_difficulty_target')}), 'limit', '')"),
            ('aac_difficulty_phase', f"Select_CString(EqualTo_string({SETTING}, {get('aac_difficulty_target')}), 'announce', 'seek')")), gate, 'onclick')
        buttons.append(f'''button = {{ name = {prefix}_difficulty_{action} size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{gate}]" {callbacks(diag, session)} {request} }}''')

    same = conjunction(context, 'IsHost', equals('aac_difficulty_busy', 'yes'),
        equals('aac_difficulty_window', window),
        f"EqualTo_string({get('aac_generation')}, {get('aac_difficulty_generation')})")
    reached = f"EqualTo_string({SETTING}, {get('aac_difficulty_target')})"
    stalled = conjunction(f"Not(EqualTo_string({get('aac_difficulty_steps')}, ''))",
                          f"EqualTo_string({SETTING}, {get('aac_difficulty_before')})")
    # No presumir orden de dificultad ni comportamiento circular del motor.
    # Buscar el nivel solicitado con Prev/Next, sin aplicar niveles intermedios.
    # Si la lista tiene extremo, invertir una vez; como máximo diez pasos.
    failed = f"Or(Not({known()}), Or({equals('aac_difficulty_steps', 's' * 10)}, And({stalled}, {equals('aac_difficulty_reversed', 'yes')})))"
    reverse = conjunction(stalled, f"Not({equals('aac_difficulty_reversed', 'yes')})")
    direction = f"Select_CString({reverse}, Select_CString({equals('aac_difficulty_direction', 'next')}, 'prev', 'next'), {get('aac_difficulty_direction')})"
    action = f"Select_CString({failed}, 'fail', Select_CString({reached}, 'apply', {direction}))"
    action = f"Select_CString({equals('aac_difficulty_phase', 'verify')}, Select_CString({reached}, 'success', 'fail'), {action})"
    seek = conjunction(same, f"Or({equals('aac_difficulty_phase', 'seek')}, {equals('aac_difficulty_phase', 'verify')})")
    step = f"Or({equals('aac_difficulty_action', 'next')}, {equals('aac_difficulty_action', 'prev')})"
    finish = updates((('aac_difficulty_action', action),
        ('aac_difficulty_reversed', f"Select_CString(And({step}, {reverse}), 'yes', {get('aac_difficulty_reversed')})"),
        ('aac_difficulty_direction', f"Select_CString({step}, {get('aac_difficulty_action')}, {get('aac_difficulty_direction')})"),
        ('aac_difficulty_before', f"Select_CString({step}, {SETTING}, {get('aac_difficulty_before')})"),
        ('aac_difficulty_steps', f"Select_CString({step}, Concatenate({get('aac_difficulty_steps')}, 's'), {get('aac_difficulty_steps')})")), seek)
    finish += f'''\non_finish = "[PdxGuiWidget.AccessParent.TriggerAnimation(Select_CString({equals('aac_option_allowed', 'yes')}, Concatenate('{prefix}_difficulty_native_', {get('aac_difficulty_action')}), '{prefix}_options_noop'))]"'''
    native = f'''state = {{ name = {prefix}_difficulty_native_next duration = 0.01 on_start = "[GuiGameRule.Next]" }}
        state = {{ name = {prefix}_difficulty_native_prev duration = 0.01 on_start = "[GuiGameRule.Prev]" }}
        state = {{ name = {prefix}_difficulty_native_apply duration = 0.01
            {set_value('aac_difficulty_phase', "'verify'", 'on_start')}
            on_start = "[JominiGameRules.ApplySettings]" }}'''
    for result in ('success', 'fail'):
        # Un ajuste rápido sustituye la comprobación pendiente de esa regla.
        # No anunciar un falso desacuerdo con una aplicación anterior al reabrir.
        reset = ''
        if result == 'success':
            reset = '\n'.join(set_value(f'aac_rules_{field}_difficulty', "''", 'on_start')
                              for field in ('expected', 'request', 'before', 'edit'))
        native += f'''state = {{ name = {prefix}_difficulty_native_{result} duration = 0.01
            {set_value('aac_difficulty_result', f"'{result}'", 'on_start')}
            {set_value('aac_difficulty_phase', "'announce'", 'on_start')} {reset} }}'''
    worker = f'''widget = {{ name = {prefix}_difficulty_worker size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({seek}, GetVariableSystem.Exists('aac_bm_transport_pulse'))]"
        state = {{ name = _show duration = 0.01 {finish} }} }}'''
    message = (f"Select_CString({equals('aac_difficulty_result', 'fail')}, 'No se pudo confirmar el ajuste de dificultad. Abre Reglas para revisarlo.', "
               f"Select_CString({equals('aac_difficulty_result', 'limit')}, 'Ya está en el límite solicitado.', ''))")
    description = f"Concatenate({message}, Select_CString(GuiGameRule.GetSetting.HasFlag('blocks_achievements'), Concatenate(' ', Localize('GAME_RULE_BLOCKS_ACHIEVEMENTS')), ''))"
    control = SemanticControl(window, 'difficulty_adjustment', 'text', 'GuiGameRule.GetRule.GetName',
        'game/gui/game_rules.gui:270', value='GuiGameRule.GetSetting.GetName', description=description)
    announce = conjunction(same, equals('aac_difficulty_phase', 'announce'),
                           f"Not({equals('aac_difficulty_published', 'yes')})")
    voice = publisher(control, session, focus_expression=announce)
    state = next(b for b in parse(voice).descendants() if b.kind == 'state')
    voice = apply_edits(voice, [(state.closing, state.closing, '\n' + set_value('aac_difficulty_published',
        f"Select_CString(And({announce}, {equals('aac_semantic_dirty', 'yes')}), 'yes', {get('aac_difficulty_published')})"))])
    done = conjunction(same, equals('aac_difficulty_published', 'yes'), f"EqualTo_string({get('aac_bm_pending')}, '')")
    cancel = conjunction(equals('aac_difficulty_busy', 'yes'), equals('aac_difficulty_window', window), f'Not({same})')
    ending = ''
    for label, gate in (('done', done), ('cancel', cancel)):
        ending += f'''state = {{ name = {prefix}_difficulty_{label} trigger_when = "[{gate}]" duration = 0.01
            {updates((('aac_difficulty_busy', "''"), ('aac_difficulty_phase', "''")), gate)} }}'''
    return f'''widget = {{ name = {prefix}_options size = {{ 1 1 }} alwaystransparent = yes
        {opening}
        widget = {{ name = {prefix}_difficulty_context size = {{ 1 1 }} alwaystransparent = yes
            datacontext = "[AccessGameRules]"
            datacontext = "[JominiGameRules.AccessNamedGameRule('difficulty')]"
            {''.join(buttons)} {native} {worker} {voice} {ending}
            state = {{ name = {prefix}_options_noop duration = 0.01 on_start = "[NOP]" }}
        }}
    }}''', {control.identity: control.contract()}
