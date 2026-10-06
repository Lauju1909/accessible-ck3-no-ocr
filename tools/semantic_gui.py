"""Productores AAC5 y receptores con atajos fijos para controles nativos."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from shortcut_diagnostics import get, set_value, join
from tutorial import MODIFIERS
from window_navigation import active
from rules_inventory import ready as rules_ready
from dlc_accessibility import ready as dlc_ready


@dataclass(frozen=True)
class SemanticControl:
    window: str
    key: str
    role: Literal['text', 'button', 'checkbox', 'adjustable', 'edit', 'choice']
    name: str
    source: str
    description: str = "''"
    value: str = "''"
    checked: str = "'na'"
    enabled: str = "'(bool)yes'"
    actions: tuple[str, ...] = ()
    callbacks: tuple[str, ...] = ()
    condition: str = "'(bool)yes'"

    @property
    def identity(self) -> str:
        return f'aac_control_{self.window}_{self.key}'

    @property
    def focus_variable(self) -> str:
        return 'aac_options_focus' if self.window == 'bookmarks' else f'aac_{self.window}_focus'

    def focused(self) -> str:
        gate = f"And({active(self.window)}, GetVariableSystem.HasValue('{self.focus_variable}', '{self.key}'))"
        if self.window == 'bookmarks':
            gate = f"And({gate}, GetVariableSystem.HasValue('aac_bookmarks_focus', 'options'))"
        return f'And({gate}, {self.condition})'

    def contract(self) -> dict[str, object]:
        return dict(window=self.window, section='options' if self.window == 'bookmarks' else self.window,
                    role=self.role, actions=list(self.actions), source=self.source)


BOOKMARKS = 'game/gui/frontend_bookmarks.gui'
RULES = 'game/gui/game_rules.gui'
CONTROLS = (
    SemanticControl('bookmarks', 'rules', 'button', "Localize('GAME_RULES')", BOOKMARKS + ':895',
        actions=('activate',), callbacks=('OpenGameRules',)),
    SemanticControl('bookmarks', 'ironman', 'checkbox', "Localize('IRONMAN_LABEL')", BOOKMARKS + ':919',
        checked="Select_CString(IsIronmanEnabled, 'yes', 'no')",
        enabled='Not(HasGameStartedForTheFirstTime)', actions=('toggle',),
        description="Concatenate(Localize('IRONMAN_PAUSE_MENU_TOOLTIP'), ' Intro cambia el modo Ironman antes de empezar la partida.')",
        callbacks=('SetIronmanEnabledStatus(Not(IsIronmanEnabled))',)),
    SemanticControl('bookmarks', 'dlc', 'button', "Localize('DLC_LIST_HEADER')", BOOKMARKS + ':4371',
        actions=('activate',), callbacks=("GetVariableSystem.Toggle('show_dlc_list')",)),
    SemanticControl('rules', 'summary', 'text', "Localize('GAME_RULES_HEADER')", RULES + ':67',
        description="'Arriba y abajo recorren reglas. Inicio va a la primera; Fin va a la última y Abajo llega a Aplicar. Re Pág y Av Pág saltan veinte reglas. Izquierda y derecha cambian el ajuste enfocado. Reabre Reglas tras Aplicar para comprobar los valores. Categorías y preajustes todavía no están adaptados.'"),
    SemanticControl('rules', 'rows', 'text', "Localize('GAME_RULES_HEADER')", RULES + ':133',
        description="Select_CString(GetVariableSystem.HasValue('aac_rules_valid', 'error'), Concatenate('Inventario de reglas no disponible. ', Concatenate(GetVariableSystem.Get('aac_rules_invalid_reason'), ' No se permite editar. Abajo enfoca Aplicar y después Cerrar.')), Select_CString(GetVariableSystem.HasValue('aac_identity_count', '0'), 'No hay reglas visibles. Abajo enfoca Aplicar y después Cerrar.', 'Cargando reglas. Espera la lectura de la primera regla. Abajo enfoca Aplicar y después Cerrar.'))",
        condition="Not(GetVariableSystem.HasValue('aac_rules_ready', 'yes'))"),
    SemanticControl('rules', 'apply', 'button', "Localize('APPLY')", RULES + ':206',
        description="'Aplica los ajustes y cierra. Reabre Reglas para comprobar los valores.'",
        enabled=f"And(And(IsHost, Not(HasGameStartedForTheFirstTime)), {rules_ready()})",
        actions=('apply',), callbacks=('JominiGameRules.ApplySettings', 'JominiGameRules.Hide')),
    SemanticControl('rules', 'close', 'button', "Localize('CLOSE_LABEL')", RULES + ':72',
        actions=('close',), callbacks=('JominiGameRules.Hide',)),
    SemanticControl('rules_preset', 'summary', 'edit', "Localize('SAVE_PRESET_HEADER')", RULES + ':545',
        value='JominiGameRules.GetPresetSaveName',
        description="'Lectura del nombre. La edición y el guardado todavía no están adaptados. Abajo enfoca Cerrar.'"),
    SemanticControl('rules_preset', 'close', 'button', "Localize('CLOSE_LABEL')", RULES + ':550',
        actions=('close',), callbacks=('JominiGameRules.HidePresetWindow',)),
    SemanticControl('dlc', 'summary', 'text', "Localize('DLC_LIST_HEADER')", BOOKMARKS + ':4324',
        description="'Arriba y abajo recorren los DLC y Cerrar. Inicio y Fin van al primero y al último; Re Pág y Av Pág saltan veinte filas. Cada DLC anuncia su estado y descripción. Esta lista consulta el contenido.'"),
    SemanticControl('dlc', 'rows', 'text', "Localize('DLC_LIST_HEADER')", BOOKMARKS + ':4382',
        description="Select_CString(GetVariableSystem.HasValue('aac_dlc_valid', 'error'), Concatenate('Lista DLC no disponible. ', GetVariableSystem.Get('aac_dlc_reason')), Select_CString(GetVariableSystem.HasValue('aac_dlc_count', '0'), 'No hay DLC en la lista.', 'Cargando lista DLC.'))",
        condition=f'Not({dlc_ready()})'),
    SemanticControl('dlc', 'close', 'button', "Localize('CLOSE_LABEL')", BOOKMARKS + ':4364',
        actions=('close',), callbacks=("GetVariableSystem.Clear('show_dlc_list')",)),
    SemanticControl('dlc_info', 'summary', 'text', 'DlcInfoGui.GetDlc.GetName', 'game/gui/window_dlc_info.gui:71',
        description='DlcInfoGui.GetDlc.GetDesc'),
    SemanticControl('dlc_info', 'close', 'button', "Localize('CLOSE_LABEL')", 'game/gui/window_dlc_info.gui:76',
        actions=('close',), callbacks=('DlcInfoGui.Hide',)),
)


def publisher(control: SemanticControl, session: str, *, identity_expression: str | None = None,
              focus_expression: str | None = None) -> str:
    c = control
    focused = focus_expression or c.focused()
    if c.key != 'start_status':
        focused = f"And({focused}, Not(GetVariableSystem.HasValue('aac_start_notice', 'yes')))"
    if c.window in ('lobby', 'geography', 'lobby_character') and c.key != 'difficulty_adjustment':
        focused = f"And({focused}, Not(GetVariableSystem.HasValue('aac_difficulty_notice', 'yes')))"
    section = 'options' if c.window == 'bookmarks' else c.window
    state = f"Select_CString({c.enabled}, 'yes', 'no')"
    actions = f"Select_CString({c.enabled}, '{','.join(c.actions)}', '')"
    identity = identity_expression or f"'{c.identity}'"
    content = join([identity, f"'|{section}|{c.role}|yes|'", state, "'|'", c.checked,
                    "'|na|no|'", actions, "'|'", c.name, "'|AAC_VALUE|'", c.value,
                    "'|AAC_DESCRIPTION|'", c.description])
    signature = join([get('aac_generation'), get('aac_revision'), content])
    gate = f"And({focused}, Not(EqualTo_string({signature}, {get('aac_semantic_signature')})))"
    command = join([f"'help help AAC5|{session}|{c.window}|'", get('aac_generation'), "'|'",
                    get('aac_revision'), "'|'", content, "'|AAC_END| " + 'x'*8192 + "'"])
    updates = (
        ('aac_generation', f"Select_CString(GetVariableSystem.HasValue('aac_revision', '{'r'*1024}'), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        ('aac_revision', f"Select_CString(GetVariableSystem.HasValue('aac_revision', '{'r'*1024}'), 'r', Concatenate({get('aac_revision')}, 'r'))"),
        ('aac_bm_pending', command), ('aac_semantic_signature', signature),
    )
    # Capturar dirty una sola vez; modificar revisión/firma no cancela el resto del lote.
    statements = set_value('aac_semantic_dirty', f"Select_CString({gate}, 'yes', '')")
    for name, value in updates:
        statements += '\n' + set_value(name, f"Select_CString(GetVariableSystem.HasValue('aac_semantic_dirty', 'yes'), {value}, {get(name)})")
    if c.key == 'ironman':
        statements += '\n' + set_value('aac_ironman_pending', f"Select_CString(GetVariableSystem.HasValue('aac_semantic_dirty', 'yes'), '', {get('aac_ironman_pending')})")
    return f'''widget = {{ name = {c.identity}_publisher size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({focused}, GetVariableSystem.Exists('aac_bm_transport_pulse'))]"
        state = {{ name = _show duration = 0.01 {statements} }}
    }}'''


def keyboard(window: str) -> str:
    controls = tuple(c for c in CONTROLS if c.window == window)
    variable = controls[0].focus_variable
    gate = f'And({MODIFIERS}, {active(window)})'
    if window == 'bookmarks':
        gate = f"And({gate}, GetVariableSystem.HasValue('aac_bookmarks_focus', 'options'))"
    if window == 'rules':
        gate = f"And({gate}, And(EqualTo_string({get('aac_rules_nav')}, ''), EqualTo_string({get('aac_rules_adjusting')}, '')))"
    result = ''
    for direction, delta in (('up', -1), ('down', 1)):
        if window == 'dlc':
            continue  # El recorrido de filas y acciones tiene un único receptor.
        value = get(variable)
        for index, c in reversed(tuple(enumerate(controls))):
            target = controls[max(0, min(len(controls) - 1, index + delta))].key
            value = f"Select_CString(GetVariableSystem.HasValue('{variable}', '{c.key}'), '{target}', {value})"
        prepare = ''
        if window == 'rules':
            row_mode = f"And(GetVariableSystem.HasValue('aac_rules_focus', 'rows'), {rules_ready()})"
            prepare = set_value('aac_rules_move_is_row', f"Select_CString({row_mode}, 'yes', '')", 'onclick')
            prepare += '\n' + set_value('aac_rules_nav', f"Select_CString(GetVariableSystem.HasValue('aac_rules_move_is_row', 'yes'), '{direction}', '')", 'onclick')
            value = f"Select_CString(GetVariableSystem.HasValue('aac_rules_move_is_row', 'yes'), {get(variable)}, {value})"
        result += f'''button = {{ name = aac_semantic_{window}_{direction} size = {{ 1 1 }} alpha = 0
            shortcut = _{direction} enabled = "[{gate}]"
            {prepare}
            {set_value(variable, value, 'onclick')}
            {set_value('aac_revision', f"Concatenate({get('aac_revision')}, 'r')", 'onclick')}
        }}'''
    for c in controls:
        if not c.callbacks:
            continue
        action_gate = f"And({MODIFIERS}, And({c.focused()}, {c.enabled}))"
        callbacks = '\n'.join(f'onclick = "[{action}]"' for action in c.callbacks)
        if c.key == 'ironman':
            action_gate = f"And({action_gate}, EqualTo_string({get('aac_ironman_pending')}, ''))"
            callbacks = (set_value('aac_ironman_pending', "'yes'", 'onclick') + '\n' +
                         set_value('aac_semantic_signature', "''", 'onclick') + '\n' + callbacks)
        # Cerrar solo responde con el foco en Cerrar: una tecla que cierre el
        # hijo no encuentra otro Cerrar enfocado en su padre restaurado.
        for key in (('confirm', 'close_window') if c.key == 'close' else ('confirm',)):
            result += f'''button = {{ name = aac_semantic_{window}_{c.key}_{key} size = {{ 1 1 }} alpha = 0
                shortcut = {key} enabled = "[{action_gate}]"
                {set_value('aac_last_control_callback', f"'{c.identity}'", 'onclick')}
                {set_value('aac_bm_pending', "''", 'onclick')}
                {callbacks}
            }}'''
    return result


def additions(window: str, session: str) -> str:
    return keyboard(window) + ''.join(publisher(c, session) for c in CONTROLS if c.window == window)
