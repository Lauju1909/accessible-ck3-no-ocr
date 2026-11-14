"""Configuración (jomini_settings_window) desde el menú de pausa (0.6.24, docs/configuracion-0.6.24.md).

Retoma el trabajo de la rama retirada trabajo/menu-pausa-0.3.3 (tools/pause_settings.py) sobre el motor de hojas actual.
Lo que las sondas 0.3.2 fijaron (docs/sonda-menu-pausa-0.3.2.md y docs/evaluacion-configuracion-2026-11-06.md):

- La ventana se crea oculta en el menú principal: **ningún ciclo wait/step corre dentro de ella**. Los productores que
  cuelgan de los tipos de ajuste solo usan estados ``trigger_when`` (flanco de subida) y el único ciclo vive en
  ``meta_info`` (el conductor de la ronda de recogida).
- Todo texto de Configuración es ``CUTF8String``: pasa por ``GetString_CUTF8String`` o la expresión se descarta sin error.
- **Un atajo puesto en un control nativo de Configuración se queda la tecla en el menú principal** aunque ``enabled`` sea
  falso (regresión de 0.3.3 con Intro: Continuar y Nueva partida dejaron de responder). Por eso los únicos atajos sobre
  controles nativos son **Ctrl+Espacio** (casilla y botón de acción), que ni el juego ni el mod usan en ningún contexto. El
  resto de teclas (flechas, Re Pág/Av Pág, Inicio/Fin, Alt+V, Mayús+V, Ctrl+Intro) son receptores propios de la raíz de la
  ventana, que sí ceden con ``enabled``; Izquierda/Derecha solo dejan una petición (``aac_cfg_step``) que ejecutan, con
  ``trigger_when``, los widgets de la lista enfocada.
- Un deslizador no se mueve con atajos (su barra solo responde al ratón) y no existe función de script que fije un valor:
  se lee y Izquierda/Derecha lo dicen. Experimento heredado de 0.3.3 sin probar: en «Velocidad de desplazamiento» la barra
  muestra el valor ±5 enlazando su ``value`` a una variable.

**Cursor**: una ronda de recogida (al abrir y al cambiar de página) numera los ajustes visibles con ordinales unarios
(``'i'``, ``'ii'``…): ``aac_cfg_t<n>`` es el título y ``aac_cfg_p<n>`` el ajuste anterior; cada categoría llega *después* de sus
ajustes y anota su inicio (``aac_cfg_k<n>``). El ajuste enfocado se reconoce por su título (``aac_cfg_title``; límite
conocido: el contrato pide no identificar por texto, pero las sondas no dieron otra identidad, ``AccessSettingsOrder`` no es
legible). Los productores publican con la firma de las hojas (generación, cursor y detalle) en el buzón de la hoja
``pause_settings`` y los avisos cortos (valor nuevo, «Sin más opciones») salen por el ``said`` del motor.
"""
from __future__ import annotations

import re
from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import ACTIVE, ALT_ONLY, CTRL_ONLY, PLAIN, ROLLOVER, SHIFT_ONLY, YES, any_of, chain
from gui_source import Block, apply_edits, parse
from sheet_engine import Category, Custom, Sheet, sheet_options
from shortcut_diagnostics import boolean, get, join, set_value

SPEC = campaign_sheets.spec('pause_settings')
SOURCE = 'game/gui/settings/setting_types.gui'
NOTICES = ('', 'open', 'category', 'tab', 'nativekey')
POPUP = 'HasOpenResetReactiveTutorialPopup'
# Ordinales que se limpian al empezar cada ronda: la página más larga (Gráficos) tiene 42 ajustes.
MAX_ORDINAL = 64
SETTING = 'PdxSetting.GetSetting'
TITLE = 'GetString_CUTF8String(PdxSetting.GetTitle)'
TOOLTIP = 'GetString_CUTF8String(PdxSetting.GetTooltip)'
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
POSITION = 'GetY_CVector2i(GetEnumIndex(PdxSetting.GetSetting))'
SEGMENTED = 'ShouldShowSegmentedControlForSetting(PdxSetting.GetSetting)'
RESTART = "Select_CString(PdxSetting.GetSettingPromoted.RequireRestart, ', requiere reiniciar', '')"
NO_DETAIL = "'Sin información adicional.'"
BUTTON_HINT = "'botón, tecla Control Espacio'"
# Claves de opción de los desplegables cuyo orden se conoce (ck3.exe; show_event_shortcuts confirmado en el run 6548ff7e).
# Antes de elegir se comprueba que la opción actual coincide con la esperada en esa posición.
DROPDOWN_OPTIONS = {
    'SETTING_SHOW_EVENT_SHORTCUTS': ('ONLY_TOOLTIPS', 'OPTIONS_AND_TOOLTIPS', 'NOWHERE'),
    'SETTING_AUTOSAVE': ('MONTHLY', 'HALFYEAR', 'YEARLY', 'FIVE_YEAR', 'NO_AUTOSAVE'),
    'SETTING_TOOLTIP_MODE': ('SETTING_TOOLTIP_MODE_LOCK_ON_TIMER', 'SETTING_TOOLTIP_MODE_LOCK_ON_ACTION',
                             'SETTING_TOOLTIP_MODE_MOUSE_TENDENCY'),
    'SETTING_MAP_OVERLORD_HIGHLIGHT': ('OPTION_ALWAYS', 'OPTION_TRIBUTARY_ONLY', 'OPTION_DISABLED'),
    'SETTING_HIDE_COAST_BORDER_ON_ZOOM': ('BASED_ON_ZOOM_LEVEL', 'ALWAYS_HIDE', 'ALWAYS_SHOW'),
}
# Mover un deslizador enlazando el valor de su barra a una variable (experimento de 0.3.3, **confirmado en 0.6.24** con
# «Velocidad de desplazamiento»: 50% → 45% → 40% y pdx_settings.txt guardó 40). Paso por ajuste, en las unidades de la barra
# (la velocidad de desplazamiento va de 0 a 100; los volúmenes se guardan de 0 a 1 y se muestran en %; los retardos, en segundos).
# Escala de GUI y de renderizado no se tocan: su unidad no se conoce.
NUDGE_STEPS = {'SETTING_SCROLL_SPEED': '5', 'SETTING_Master': '0.05', 'SETTING_Music': '0.05', 'SETTING_UI': '0.05',
               'SETTING_Sound_Effects': '0.05', 'SETTING_Ambience': '0.05', 'SETTING_TOOLTIP_DELAY': '0.05',
               'SETTING_TOOLTIP_LOCK_TIME': '0.05', 'SETTING_TOOLTIP_UNLOCK_TIME': '0.05',
               'SETTING_TOOLTIP_OPEN_TIME_WHEN_ANOTHER_LOCKED': '0.05'}
NUDGE_TITLE = 'SETTING_SCROLL_SPEED'
OUTBOX = SPEC.outbox
# Variable del aviso de la hoja del menú de pausa: «Configuración guardada» se antepone a la relectura de su fila.
SAVED = 'aac_cfg_saved'


def has(name: str, value: str) -> str:
    return f"GetVariableSystem.HasValue('{name}', '{value}')"


def empty(name: str) -> str:
    return f"EqualTo_string({get(name)}, '')"


def slot(table: str, ordinal: str) -> str:
    """Nombre de la variable de una tabla indexada por ordinal unario."""
    return f"Concatenate('aac_cfg_{table}', {ordinal})"


def lookup(table: str, ordinal: str) -> str:
    return f'GetVariableSystem.Get({slot(table, ordinal)})'


def filled(table: str, ordinal: str) -> str:
    return f"Not(EqualTo_string({lookup(table, ordinal)}, ''))"


def store(table: str, ordinal: str, value: str, event: str = 'on_finish') -> str:
    return f'{event} = "[GetVariableSystem.Set({slot(table, ordinal)}, {value})]"'


CFG_OPEN = has('aac_cfg_open', 'yes')
# 0.8.1: Configuración abierta desde el menú principal. La marca la pone el propio botón del menú (su Intro, la tecla 0 o
# el clic) y la borra el _hide de la ventana; en la partida nunca existe.
FRONT_FLAG = 'aac_cfg_front'
FRONT = has(FRONT_FLAG, 'yes')
# La ventana llegó a abrirse desde el menú principal (pause_submenu = 'settings', que fija el propio juego): cuando esa
# variable nativa desaparece, el menú recupera su cursor (front_widgets).
FRONT_SEEN = 'aac_cfg_seen'
# Configuración abierta desde el menú de pausa o desde el menú principal; en cualquier otro contexto todo queda nativo.
CFG_BASE = f'And(Or(And({ACTIVE}, IsPauseMenuShown), {FRONT}), {CFG_OPEN})'
FRONT_BASE = f'And({FRONT}, {CFG_OPEN})'
CFG_LIVE = f'And({CFG_BASE}, Not({POPUP}))'
CFG_NAV = f"And({CFG_LIVE}, {has('aac_cfg_ready', 'yes')})"
FOCUSED = f"EqualTo_string({TITLE}, {get('aac_cfg_title')})"
SETTING_LIVE = f'And({CFG_NAV}, {FOCUSED})'
COLLECT = has('aac_cfg_collect', 'yes')
STEPPING = f"Not({empty('aac_cfg_step')})"
DETAIL_ON = has('aac_cfg_detail', 'yes')
SIGNATURE = join([get('aac_generation'), "'/'", get('aac_cfg_n'), "'/'", get('aac_cfg_detail')])
PENDING = f"Not(EqualTo_string({get('aac_cfg_sig')}, {SIGNATURE}))"
CTRL_SPACE_LIVE = f'And({SETTING_LIVE}, {CTRL_ONLY})'

OWN_VARIABLES = (
    'page', 'due', 'ready', 'after', 'collect', 'count', 'lastend', 'klast', 'kstart', 'n', 'kcur', 'target', 'title',
    'request', 'value', 'step', 'restart', 'popup', 'otitle', 'opened', 'nudge', 'nudge_from', 'choice', 'refusal',
    'rollover')


class SettingList(Custom):
    """Segmento único de la hoja: la lista de ajustes, cuyo recorrido es propio (ver el módulo)."""
    key = 'list'

    def present(self, sheet: Sheet) -> str:
        return YES

    def first_entry(self, sheet: Sheet) -> str:
        return "'list'"

    def last_entry(self, sheet: Sheet) -> str:
        return "'list'"

    def widgets(self, sheet: Sheet, session: str) -> str:
        return ''

    def variables(self, sheet: Sheet) -> tuple[str, ...]:
        return tuple(f'aac_cfg_{name}' for name in OWN_VARIABLES)


class SettingsSheet(Sheet):
    """Hoja de Configuración: toda la navegación y las lecturas son de este módulo, no del recorrido por categorías."""

    @property
    def announces(self) -> bool:
        return True

    def signature(self) -> str:
        return SIGNATURE

    def window_widgets(self, session: str) -> str:
        return receivers()


CATEGORIES = (Category('settings', "'Configuración'", (SettingList(),), empty="'Configuración vacía.'"),)
SHEET = SettingsSheet(
    **sheet_options(SPEC), root='JominiSettingsWindow', root_widget='aac_pause_settings_sheet', identity="'settings'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (SAVED,)


# --- Widgets de reacción ------------------------------------------------------------------

def reacting(name: str, condition: str, statements: str, duration: str = '0.01') -> str:
    """Widget que actúa una vez en cada flanco de subida de la condición (sin ciclos propios)."""
    return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = {name}_when trigger_when = "[{condition}]" duration = {duration}
            {statements}
        }}
    }}'''


def button(name: str, shortcut: str, enabled: str, statements: list[str]) -> str:
    actions = '\n'.join(statements)
    return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{enabled}]"
            {actions}
        }}'''


def assign(variable: str, value: str) -> str:
    return set_value(variable, value, 'onclick')


def say(text: str) -> str:
    """Aviso corto por el anunciador de la hoja (espera a que el buzón esté libre)."""
    return set_value('aac_cfg_said', text)


def wire(session: str, text: str) -> str:
    return join([f"'help help {SPEC.protocol}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'), "'|'",
                 get('aac_cfg_notice'), "'|'", boolean(DETAIL_ON), "'|settings|scalar|-1|0|AAC_CATEGORY|'",
                 get('aac_cfg_cat_label'), "'|AAC_TAB|'", get('aac_cfg_tab_label'), "'|AAC_TEXT|'", text, "'|AAC_END|'"])


def producer(session: str, name: str, condition: str, text: str, value: str | None = None) -> str:
    """Publica el ajuste enfocado cuando cambia la firma (generación, cursor, detalle); como Sheet.producer sin ciclos.

    «value» es la lectura de referencia del vigilante de cambios de valor.
    """
    publish = has('aac_cfg_publish', 'yes')
    rollover = f"EqualTo_string({get('aac_revision')}, {get('aac_cfg_rollover')})"
    hold = f"Not({has('aac_cfg_said_hold', 'yes')})"
    statements = [
        set_value('aac_cfg_publish', f"Select_CString(And({condition}, And({hold}, {PENDING})), 'yes', '')"),
        set_value('aac_generation', f"Select_CString(And({publish}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        set_value('aac_revision', f"Select_CString({publish}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
        set_value('aac_cfg_sig', f"Select_CString({publish}, {SIGNATURE}, {get('aac_cfg_sig')})"),
        set_value(OUTBOX, f"Select_CString({publish}, {wire(session, text)}, {get(OUTBOX)})"),
        set_value('aac_cfg_notice', f"Select_CString({publish}, '', {get('aac_cfg_notice')})")]
    if value is not None:
        statements.append(set_value('aac_cfg_value', f"Select_CString({publish}, {value}, {get('aac_cfg_value')})"))
    return reacting(name, f'And({condition}, {PENDING})', '\n'.join(statements))


def readers(session: str, name: str, value: str, condition: str = YES, *, text: str | None = None) -> str:
    """Lectura del ajuste enfocado y aviso de cada cambio de su valor."""
    live = f'And({SETTING_LIVE}, {condition})'
    shown = text or join([TITLE, "', '", value, RESTART])
    changed = (f"And({live}, And(Not({PENDING}), And(Not({empty('aac_cfg_value')}), "
               f"Not(EqualTo_string({value}, {get('aac_cfg_value')})))))")
    # El cambio observado también cierra un deslizador movido (si no, a los 0,6 s se avisaría «sin cambio» aunque cambió).
    watch = '\n'.join((say(value), set_value('aac_cfg_value', value), set_value('aac_cfg_nudge', "''")))
    return '\n'.join((producer(session, f'aac_cfg_read_{name}', f'And({live}, Not({DETAIL_ON}))', shown, value),
                      reacting(f'aac_cfg_watch_{name}', changed, watch)))


def detail(session: str) -> str:
    """Mayús+V: el tooltip del ajuste enfocado (producer separado: Select_CString no cortocircuita)."""
    text = f"Select_CString(EqualTo_string({TOOLTIP}, ''), {NO_DETAIL}, {TOOLTIP})"
    return producer(session, 'aac_cfg_read_detail', f'And({SETTING_LIVE}, {DETAIL_ON})', text)


def refusal(name: str, text: str, condition: str = YES) -> str:
    """Izquierda/Derecha en un ajuste que no cambia con ellas."""
    return reacting(f'aac_cfg_refuse_{name}', f'And({SETTING_LIVE}, And({STEPPING}, {condition}))',
                    say(text) + '\n' + set_value('aac_cfg_step', "''"))


# --- Ronda de recogida ----------------------------------------------------------------------

def register() -> str:
    """Numera el ajuste visible en la ronda: ordinal, título y enlace con el anterior."""
    count = get('aac_cfg_count')
    following = f"Concatenate({count}, 'i')"
    statements = '\n'.join((store('p', following, count), store('t', following, TITLE),
                            set_value('aac_cfg_count', following)))
    return reacting('aac_cfg_register', f'And({COLLECT}, JominiGUISetting.ShouldShow)', statements)


def register_category() -> str:
    """La categoría llega tras sus ajustes: su inicio es el ajuste siguiente al final de la anterior."""
    count, lastend, klast = get('aac_cfg_count'), get('aac_cfg_lastend'), get('aac_cfg_klast')
    new = f'Not(EqualTo_string({count}, {lastend}))'
    start = get('aac_cfg_kstart')
    statements = '\n'.join((
        set_value('aac_cfg_kstart', f"Concatenate({lastend}, 'i')"),
        store('k', start, f"Select_CString({new}, GetString_CUTF8String(SettingCategory.GetName), {lookup('k', start)})"),
        store('kp', start, f"Select_CString({new}, {klast}, {lookup('kp', start)})"),
        store('kn', klast, f"Select_CString({new}, {start}, {lookup('kn', klast)})"),
        set_value('aac_cfg_klast', f'Select_CString({new}, {start}, {klast})'),
        set_value('aac_cfg_lastend', count)))
    return reacting('aac_cfg_register_category', COLLECT, statements)


def round_request(after: str, event: str) -> list[str]:
    """Pide una ronda de recogida; la lectura (apertura o página) se publica al terminarla."""
    return [set_value(name, value, event) for name, value in (
        ('aac_cfg_due', "'yes'"), ('aac_cfg_ready', "''"), ('aac_cfg_after', f"'{after}'"),
        ('aac_cfg_step', "''"), ('aac_cfg_otitle', "''"), ('aac_cfg_nudge', "''"),
        ('aac_cfg_choice', "''"), ('aac_cfg_refusal', "''"))]


def settings_driver(session: str, base: str = CFG_BASE) -> str:
    """Rondas de recogida, cierre y ventana emergente (meta_info: la ventana no tiene ciclos propios).

    0.8.1: «base» es el contexto del conductor: el de meta_info en la partida y FRONT_BASE en el del menú principal.
    """
    clears = '\n'.join(set_value(f'aac_cfg_{table}' + 'i' * ordinal, "''")
                       for table in ('k', 'kn') for ordinal in range(1, MAX_ORDINAL + 1))
    start = '\n'.join((clears, *(set_value(name, "''") for name in ('aac_cfg_count', 'aac_cfg_lastend', 'aac_cfg_klast', 'aac_cfg_due')),
                       set_value('aac_cfg_collect', "'yes'")))
    found = f"Not({empty('aac_cfg_count')})"
    opening = has('aac_cfg_after', 'open')
    first_category = lookup('k', "'i'")
    gen, rev = get('aac_generation'), get('aac_revision')
    finish = '\n'.join((
        set_value('aac_cfg_collect', "''"),
        set_value('aac_cfg_n', "'i'"), set_value('aac_cfg_kcur', "'i'"),
        set_value('aac_cfg_title', lookup('t', "'i'")),
        set_value('aac_cfg_value', "''"),
        set_value('aac_cfg_detail', "''"),
        # Una ventana nueva sube la generación (la compañera la apila); un cambio de página no.
        set_value('aac_generation', f"Select_CString(And({opening}, {found}), Concatenate({gen}, 'g'), {gen})"),
        set_value('aac_revision', f"Select_CString(And({opening}, {found}), 'r', {rev})"),
        set_value('aac_cfg_notice', f"Select_CString({found}, Select_CString({opening}, 'open', 'tab'), '')"),
        set_value('aac_cfg_tab_label', get('aac_cfg_page')),
        set_value('aac_cfg_cat_label', f"Select_CString({opening}, Concatenate(Localize('SETTINGS'), Concatenate('. ', "
                                       f"Concatenate({get('aac_cfg_page')}, Concatenate('. ', {first_category})))), {first_category})"),
        set_value('aac_cfg_sig', "''"),
        set_value('aac_cfg_ready', f"Select_CString({found}, 'yes', '')"),
        say(f"Select_CString({found}, '', 'No se pudo leer esta página.')"),
        set_value('aac_cfg_after', "''")))
    popup_text = "Concatenate(Localize('RESET_REACTIVE_ADVICE_CONFIRMATION_TEXT'), ' Intro acepta y Escape cancela.')"
    widgets = [
        reacting('aac_cfg_round_start', f"And({base}, {has('aac_cfg_due', 'yes')})", start, duration='0.3'),
        # Las notas de los ajustes actúan 0,01 s después del flanco; la ronda dura 0,2 s.
        reacting('aac_cfg_round_end', COLLECT, finish, duration='0.2'),
        reacting('aac_cfg_popup_read', f'And({base}, {POPUP})', say(popup_text) + '\n' + set_value('aac_cfg_popup', "'yes'")),
        reacting('aac_cfg_popup_back', f"And({base}, And(Not({POPUP}), {has('aac_cfg_popup', 'yes')}))",
                 '\n'.join((set_value('aac_cfg_popup', "''"), set_value('aac_cfg_sig', "''")))),
        reacting('aac_cfg_opened_read', f"And({base}, {has('aac_cfg_opened', 'yes')})",
                 say("'Lista abierta.'") + '\n' + set_value('aac_cfg_opened', "''")),
        # El aviso de «guardada» solo dura lo que tarda el menú de pausa en releer su fila.
        reacting('aac_cfg_saved_clear', f"Not({empty(SAVED)})", set_value(SAVED, "''"), duration='1.5'),
        reacting('aac_cfg_step_watchdog', f'And({base}, {STEPPING})', set_value('aac_cfg_step', "''"), duration='0.5'),
    ]
    return '\n'.join(widgets)


# --- Navegación (receptores de la raíz de la ventana) ---------------------------------------

N = get('aac_cfg_n')
K = get('aac_cfg_kcur')


def moved(target: str, kcur: str, notice: str, label: str) -> list[str]:
    """Orden importa: el aviso y la categoría se calculan con el ordinal anterior."""
    return [assign('aac_cfg_cat_label', label), assign('aac_cfg_notice', notice), assign('aac_cfg_target', target),
            assign('aac_cfg_kcur', kcur), assign('aac_cfg_n', get('aac_cfg_target')), assign('aac_cfg_title', lookup('t', N)),
            assign('aac_cfg_step', "''"), assign('aac_cfg_detail', "''"), assign('aac_cfg_sig', "''")]


def navigation() -> dict[str, list[str]]:
    following = f"Concatenate({N}, 'i')"
    # Las entradas aac_cfg_t de una página anterior más larga siguen ahí: el límite es aac_cfg_count.
    has_next = f"And(Not(EqualTo_string({N}, {get('aac_cfg_count')})), {filled('t', following)})"
    enters = f"And({has_next}, {filled('k', following)})"
    previous = lookup('p', N)
    has_previous = f"Not(EqualTo_string({previous}, ''))"
    leaves = f"And({has_previous}, {filled('k', N)})"
    next_category = lookup('kn', K)
    has_next_category = f"Not(EqualTo_string({next_category}, ''))"
    previous_category = lookup('kp', K)
    has_previous_category = f"Not(EqualTo_string({previous_category}, ''))"
    last = get('aac_cfg_klast')
    label = get('aac_cfg_cat_label')
    category = "'category'"
    return {
        'down': moved(f'Select_CString({has_next}, {following}, {N})', f'Select_CString({enters}, {following}, {K})',
                      f"Select_CString({enters}, {category}, '')", f'Select_CString({enters}, {lookup("k", following)}, {label})'),
        'up': moved(f'Select_CString({has_previous}, {previous}, {N})', f'Select_CString({leaves}, {previous_category}, {K})',
                    f"Select_CString({leaves}, {category}, '')", f'Select_CString({leaves}, {lookup("k", previous_category)}, {label})'),
        'page_down': moved(f'Select_CString({has_next_category}, {next_category}, {N})',
                           f'Select_CString({has_next_category}, {next_category}, {K})', category,
                           lookup('k', f'Select_CString({has_next_category}, {next_category}, {K})')),
        'page_up': moved(f'Select_CString({has_previous_category}, {previous_category}, {K})',
                         f'Select_CString({has_previous_category}, {previous_category}, {K})', category,
                         lookup('k', f'Select_CString({has_previous_category}, {previous_category}, {K})')),
        'home': moved("'i'", "'i'", category, lookup('k', "'i'")),
        'end': moved(get('aac_cfg_count'), last, f"Select_CString(EqualTo_string({last}, {K}), '', {category})", lookup('k', last)),
    }


# Re Pág y Av Pág son zoom_out y zoom_in, como en las demás hojas.
KEYS = {'up': '_up', 'down': '_down', 'page_up': 'zoom_out', 'page_down': 'zoom_in', 'home': '_home', 'end': '_end'}


def receivers() -> str:
    """Receptores propios de la raíz de la ventana: ceden con enabled fuera de la partida (sondas B y C1 de 0.3.2)."""
    nav = f'And({CFG_NAV}, {PLAIN})'
    moves = navigation()
    idle = f"And({empty('aac_cfg_step')}, {empty('aac_cfg_nudge')})"
    result = [button(f'aac_cfg_{name}', shortcut, nav, moves[name]) for name, shortcut in KEYS.items()]
    result += [
        # Segunda prueba (6 de noviembre): mantener la flecha sonaba muchas veces y el valor solo cambiaba un paso. Mientras un
        # cambio está en curso (petición de paso o deslizador pendiente) los receptores se deshabilitan: las repeticiones del
        # teclado no hacen sonar el botón ni pisan el cambio.
        button('aac_cfg_left', '_left', f"And({nav}, {idle})", [assign('aac_cfg_step', "'prev'")]),
        button('aac_cfg_right', '_right', f"And({nav}, {idle})", [assign('aac_cfg_step', "'next'")]),
        button('aac_cfg_repeat', '_alt_v', f'And({CFG_NAV}, {ALT_ONLY})',
               [assign('aac_cfg_detail', "''"), assign('aac_cfg_notice', "''"), assign('aac_cfg_sig', "''")]),
        button('aac_cfg_detail', '_shift_v', f'And({CFG_NAV}, {SHIFT_ONLY})',
               [assign('aac_cfg_detail', "'yes'"), assign('aac_cfg_notice', "''"), assign('aac_cfg_sig', "''")]),
        # Guardar y cerrar (lo que hacen Escape, la X y «Vale»): «Vale» cede Intro a la hoja, así que se ofrece aquí.
        button('aac_cfg_save', '_ctrl_return', f'And({CFG_LIVE}, {CTRL_ONLY})', ['onclick = "[JominiSettingsWindow.SaveAndClose]"']),
    ]
    return '\n'.join(result)


# --- Controles nativos --------------------------------------------------------------------

def keyboard() -> str:
    """Ctrl+Espacio solo en el control nativo enfocado dentro de la partida (ver el módulo: nunca Intro)."""
    return f'''shortcut = _ctrl_space
        enabled = "[{CTRL_SPACE_LIVE}]"'''


def dropdown_key(step: int) -> tuple[str, str]:
    """Clave de la opción vecina y estado: 'yes' conocida, 'no' opción actual inesperada, '' sin tabla."""
    harvested_name = f"Concatenate('aac_cfg_o', IntToString(Add_int32({POSITION}, '(int32){step}')))"
    harvested = f"EqualTo_string({get('aac_cfg_otitle')}, {TITLE})"
    options, known = [], []
    for title, keys in DROPDOWN_OPTIONS.items():
        is_title = f"EqualTo_string({TITLE}, Localize('{title}'))"
        for index, key in enumerate(keys):
            here = f"And({is_title}, EqualTo_int32({POSITION}, '(int32){index}'))"
            verified = f"EqualTo_string(EnumSettingEntry.GetEnumString, '{key}')"
            known.append((here, f"Select_CString({verified}, 'yes', 'no')"))
            if 0 <= index + step < len(keys):
                options.append((f'And({here}, {verified})', f"'{keys[index + step]}'"))
    key = f'Select_CString({harvested}, GetVariableSystem.Get({harvested_name}), {chain(options, "''")})'
    status = f"Select_CString({harvested}, 'yes', {chain(known, "''")})"
    return key, status


def dropdown_actors() -> str:
    """La cadena de claves solo se evalúa al pulsar: las condiciones de cada fotograma son baratas."""
    dropdown = f'Not({SEGMENTED})'
    widgets = []
    for step, direction in ((1, 'next'), (-1, 'prev')):
        key, status = dropdown_key(step)
        refused = f"Select_CString(EqualTo_string({key}, ''), Select_CString(EqualTo_string({status}, ''), 'unknown', {status}), '')"
        statements = '\n'.join((set_value('aac_cfg_choice', key), set_value('aac_cfg_refusal', refused),
                                set_value('aac_cfg_step', "''")))
        widgets.append(reacting(f'aac_cfg_list_{direction}',
                                f"And({SETTING_LIVE}, And({dropdown}, {has('aac_cfg_step', direction)}))", statements))
    choose = '\n'.join(('on_finish = "[SelectEnumWithString(GetVariableSystem.Get(\'aac_cfg_choice\'), EnumSettingEntry.AccessSetting)]"',
                        set_value('aac_cfg_choice', "''")))
    widgets.append(reacting('aac_cfg_list_choose', f"And({SETTING_LIVE}, Not({empty('aac_cfg_choice')}))", choose))
    text = chain([(has('aac_cfg_refusal', 'yes'), "'Sin más opciones.'"),
                  (has('aac_cfg_refusal', 'no'), "'No se reconoce la opción actual; esta lista no se puede cambiar.'")],
                 "'Esta lista aún no se puede cambiar con el teclado.'")
    widgets.append(reacting('aac_cfg_list_refuse', f"And({SETTING_LIVE}, Not({empty('aac_cfg_refusal')}))",
                            say(text) + '\n' + set_value('aac_cfg_refusal', "''")))
    return '\n'.join(widgets)


def segmented_actors() -> str:
    widgets = []
    for step, direction in ((1, 'Add_int32'), (-1, 'Subtract_int32')):
        name = 'next' if step > 0 else 'prev'
        wanted = f"EqualTo_int32({INDEX}, {direction}({POSITION}, '(int32)1'))"
        condition = f"And({SETTING_LIVE}, And({SEGMENTED}, And({has('aac_cfg_step', name)}, {wanted})))"
        statements = '\n'.join(('on_finish = "[SelectEnumWithString(EnumSettingEntry.GetEnumString, EnumSettingEntry.AccessSetting)]"',
                                set_value('aac_cfg_step', "''")))
        widgets.append(reacting(f'aac_cfg_segment_{name}', condition, statements))
    return '\n'.join(widgets)


def segmented_edge() -> str:
    """Si ninguna opción vecina actuó en 0,25 s, se está en el borde."""
    statements = '\n'.join((say("'Sin más opciones.'"), set_value('aac_cfg_step', "''")))
    return reacting('aac_cfg_segment_edge', f'And({SETTING_LIVE}, And({SEGMENTED}, {STEPPING}))', statements, duration='0.25')


def harvest() -> str:
    """Si un desplegable llega a abrirse, sus opciones dan las claves de Izquierda/Derecha."""
    name = f"Concatenate('aac_cfg_o', IntToString({INDEX}))"
    statements = '\n'.join((
        f'on_finish = "[GetVariableSystem.Set({name}, Select_CString({FOCUSED}, EnumSettingEntry.GetEnumString, GetVariableSystem.Get({name})))]"',
        set_value('aac_cfg_otitle', f"Select_CString({FOCUSED}, {TITLE}, {get('aac_cfg_otitle')})"),
        set_value('aac_cfg_opened', f"Select_CString(And({CFG_BASE}, {FOCUSED}), 'yes', {get('aac_cfg_opened')})")))
    return f'''widget = {{ name = aac_cfg_harvest size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_cfg_harvest_once trigger_on_create = yes duration = 0.01 {statements} }}
    }}'''


def slider_nudge() -> tuple[str, str]:
    """Mueve un deslizador: la barra muestra el valor vecino y el código lo aplica al ajuste.

    Si el valor no cambia en 0,6 s (límite del deslizador) se avisa. Los deslizadores fuera de NUDGE_STEPS solo se leen.
    """
    formatted = f'PdxValueSetting.GetFormatedValue({SETTING})'
    is_target = any_of([f"EqualTo_string({TITLE}, Localize('{key}'))" for key in NUDGE_STEPS])
    step = "'(float)0'"
    for key, size in reversed(NUDGE_STEPS.items()):
        step = f"Select_float(EqualTo_string({TITLE}, Localize('{key}')), '(float){size}', {step})"
    base = f'PdxValueSetting.GetValue({SETTING})'
    pending = f"And({FOCUSED}, And({is_target}, EqualTo_string({formatted}, {get('aac_cfg_nudge_from')})))"
    value = (f"[Select_float(And({pending}, {has('aac_cfg_nudge', 'next')}), Add_float({base}, {step}), "
             f"Select_float(And({pending}, {has('aac_cfg_nudge', 'prev')}), Subtract_float({base}, {step}), {base}))]")
    start = "\n".join((set_value('aac_cfg_nudge_from', formatted), set_value('aac_cfg_nudge', get('aac_cfg_step')),
                       set_value('aac_cfg_step', "''")))
    nudging = f"Not({empty('aac_cfg_nudge')})"
    expire = "\n".join((say(f"Select_CString({nudging}, 'Sin cambio: límite del deslizador.', '')"),
                        set_value('aac_cfg_nudge', "''")))
    widgets = "\n".join((
        reacting('aac_cfg_nudge_start', f'And({SETTING_LIVE}, And({STEPPING}, {is_target}))', start),
        reacting('aac_cfg_nudge_expire', f'And({SETTING_LIVE}, {nudging})', expire, duration='0.6'),
        refusal('slider', "'Este deslizador aún no se puede cambiar con el teclado.'", f'Not({is_target})')))
    return value, widgets


# --- Edición de setting_types.gui --------------------------------------------------------------

def typed(tree: Block, source: str, name: str) -> Block:
    found = [b for b in tree.descendants()
             if re.search(r'\btype\s+' + re.escape(name) + r'\s*=\s*\w+\s*$', source[max(0, b.opening - 120):b.opening])]
    if len(found) != 1:
        raise ValueError(f'Tipo de Configuración no reconocido: {name}')
    return found[0]


def state_edits(root: Block, show: list[str], hide: list[str]) -> list[tuple[int, int, str]]:
    edits = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            lines = show if state.get('name') == '_show' else hide
            edits.append((state.closing, state.closing, '\n' + '\n'.join(lines) + '\n'))
    if len(edits) != 2:
        raise ValueError(f'Ciclo de vida no reconocido: {root.get("name")}')
    return edits


def settings_window_edits(tree: Block, source: str) -> list[tuple[int, int, str]]:
    root = typed(tree, source, 'jomini_settings_window')
    tabs = [b for b in root.descendants() if b.kind == 'button_tab' and b.get('onclick') == '[SettingsPage.OnClick]']
    if len(tabs) != 1 or 'datamodel = "[JominiSettingsWindow.AccessPages]"' not in source:
        raise ValueError('Pestañas nativas de Configuración no reconocidas.')
    vale = [b for b in root.descendants() if b.kind == 'button_primary' and b.get('onclick') == '[JominiSettingsWindow.SaveAndClose]']
    if len(vale) != 1 or vale[0].get('shortcut') != 'close_window' or vale[0].get('enabled') != '[Not( HasOpenResetReactiveTutorialPopup )]':
        raise ValueError('Botón «Vale» nativo no reconocido.')
    closers = [b for b in root.descendants() if b.kind == '"button_close"' and b.get('onclick') == '[JominiSettingsWindow.SaveAndClose]']
    if len(closers) != 1:
        raise ValueError('Cierre nativo de Configuración no reconocido.')
    page = [set_value('aac_cfg_page', 'GetString_CUTF8String(SettingsPage.GetName)', 'onclick'), *round_request('page', 'onclick')]
    saved = join(["Localize('SETTINGS')", "' guardada. '",
                  "Select_CString(JominiSettingsWindow.RequireRestart, Concatenate(Localize('REQUIRE_RESTART_DESCRIPTION'), ' '), '')"])
    pause_cursor = f"{campaign_sheets.spec('pause_menu').prefix}cursor"
    show = [set_value('aac_cfg_open', "'yes'", 'on_start'), set_value('aac_cfg_cat', "'settings'", 'on_start'),
            set_value(pause_cursor, "'settings'", 'on_start'),
            set_value('aac_cfg_page', 'GetString_CUTF8String(JominiSettingsWindow.AccessActivePage.GetName)', 'on_start'),
            set_value('aac_cfg_rollover', ROLLOVER, 'on_start'), set_value('aac_cfg_popup', "''", 'on_start'),
            set_value(SAVED, "''", 'on_start'), set_value('aac_cfg_collect', "''", 'on_start'),
            *round_request('open', 'on_start')]
    # 0.8.1: la marca del menú principal (FRONT_FLAG) no se borra aquí: la borra el menú al recuperar su cursor.
    hide = [set_value(SAVED, saved, 'on_start'),
            *(set_value(name, "''", 'on_start') for name in ('aac_cfg_open', 'aac_cfg_ready', 'aac_cfg_due', 'aac_cfg_step',
                                                             'aac_cfg_title', 'aac_cfg_nudge', 'aac_cfg_detail'))]
    # «Vale» lleva confirm (Intro) por su tipo: se cede a la hoja mientras está abierta desde el menú de pausa.
    # Escape y la X siguen guardando y cerrando (la X lleva el mismo close_window).
    enabled = next(p for p in vale[0].properties if p.key == 'enabled')
    edits = [*state_edits(root, show, hide),
             (tabs[0].closing, tabs[0].closing, '\n' + '\n'.join(page) + '\n'),
             (enabled.start, enabled.end, f'enabled = "[And(Not( HasOpenResetReactiveTutorialPopup ), Not({CFG_BASE}))]"'),
             (root.closing, root.closing, '\n' + SHEET.window_widgets('') + '\n')]
    return edits


def adapt_setting_types(source: str, session: str) -> str:
    tree = parse(source)
    edits = settings_window_edits(tree, source)

    def add(block: Block, text: str) -> None:
        edits.append((block.closing, block.closing, '\n' + text + '\n'))

    add(typed(tree, source, 'jomini_settings_grouping'), register_category())
    boolean_type = typed(tree, source, 'jomini_setting_bool')
    checks = [b for b in boolean_type.descendants() if b.get('name') == 'setting_bool_cb']
    if len(checks) != 1 or checks[0].get('enabled') is not None or checks[0].get('shortcut') is not None:
        raise ValueError('Casilla nativa de Configuración no reconocida.')
    add(checks[0], keyboard())
    checked = f"Select_CString(GetIsChecked({SETTING}), 'activado', 'desactivado')"
    add(boolean_type, '\n'.join((register(), readers(session, 'bool', checked), detail(session),
                                 refusal('bool', "'Control Espacio cambia la casilla.'"))))

    value = typed(tree, source, 'jomini_setting_value_scrollbar')
    bars = [b for b in value.descendants() if b.kind == 'scrollbar' and b.get('name') == 'setting_value_scrollbar']
    if len(bars) != 1 or bars[0].get('value') != '[PdxValueSetting.GetValue(PdxSetting.GetSetting)]':
        raise ValueError('Barra nativa del deslizador no reconocida.')
    bound, nudge_widgets = slider_nudge()
    bar_value = next(p for p in bars[0].properties if p.key == 'value')
    edits.append((bar_value.start, bar_value.end, f'value = "{bound}"'))
    formatted = f'PdxValueSetting.GetFormatedValue({SETTING})'
    add(value, '\n'.join((register(), readers(session, 'value', formatted), detail(session), nudge_widgets)))

    callback = typed(tree, source, 'jomini_setting_callback')
    buttons = [b for b in callback.descendants() if b.get('name') == 'setting_callback_button']
    if len(buttons) != 1 or buttons[0].get('shortcut') is not None or buttons[0].get('enabled') is not None:
        raise ValueError('Botón de acción nativo de Configuración no reconocido.')
    add(buttons[0], keyboard())
    add(callback, '\n'.join((register(), readers(session, 'callback', BUTTON_HINT), detail(session),
                             refusal('callback', "'Control Espacio activa el botón.'"))))

    string = typed(tree, source, 'jomini_setting_string')
    add(string, '\n'.join((register(), readers(session, 'string', f'GetStringSettingText({SETTING})'), detail(session),
                           refusal('string', "'Este campo de texto aún no se puede cambiar con el teclado.'"))))

    enum = typed(tree, source, 'jomini_setting_enum')
    dropdowns = [b for b in enum.descendants() if b.kind == 'dropdown_menu_standard' and b.get('name') == 'setting_enum_dropdown']
    items = [b for b in enum.descendants() if b.kind == '"dropdown_item_properties"']
    actives = [b for b in enum.descendants() if b.kind == '"dropdown_active_item_properties"']
    grids = [b for b in enum.descendants() if b.get('name') == 'segmented_control']
    if len(dropdowns) != 1 or len(items) != 1 or len(actives) != 1 or len(grids) != 1:
        raise ValueError('Lista nativa de Configuración no reconocida.')
    containers = [b for b in grids[0].descendants() if b.kind == 'container']
    if len(containers) != 1:
        raise ValueError('Control segmentado nativo no reconocido.')
    # Run a195a279: un atajo en el propio dropDown se quedaba con Intro en el menú principal aunque su enabled fuera
    # falso (no es un botón). No se pone ningún atajo en el desplegable.
    option = 'GetString_CUTF8String(EnumSettingEntry.GetGUIName)'
    add(actives[0], '\n'.join((readers(session, 'dropdown', option, f'Not({SEGMENTED})'), dropdown_actors())))
    add(items[0], harvest())
    add(containers[0], '\n'.join((readers(session, 'segment', option, f'And({SEGMENTED}, EnumSettingEntry.IsSelected)'),
                                  segmented_actors())))
    add(enum, '\n'.join((register(), detail(session), segmented_edge())))
    return apply_edits(source, edits)


def adapt_hud(hud: str, session: str) -> str:
    """Conductor de Configuración en meta_info, viva con el menú de pausa y con la ventana."""
    root = next((b for b in parse(hud).children if b.get('name') == 'meta_info'), None)
    if root is None:
        raise ValueError('Raíz nativa meta_info no reconocida.')
    widget = f'''widget = {{ name = aac_pause_settings size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {settings_driver(session)}
    }}'''
    return apply_edits(hud, [(root.closing, root.closing, '\n' + widget + '\n')])


def front_widgets(session: str) -> str:
    """Configuración desde el menú principal (0.8.1): conductor, aviso y emisor en la raíz del menú, que sigue viva debajo.

    La ventana es una capa de confirmación a pantalla completa sobre el menú; fuera de la partida no existe meta_info ni el
    emisor de campaña. El menú principal ya suspendió su cursor (aac_active) al abrirla, así que su emisor calla y el de
    esta hoja (front_sheet.transport) es el único que llama a la consola. Al cerrarse, el menú espera 0,25 s (el
    enfriamiento del emisor), sube la generación y recupera su cursor: la fila «Configuración» se relee con «guardada».

    Sesión 45e62499 (primera prueba): la ventana se leyó, pero al cerrarla el menú quedó mudo. La vuelta dependía de una
    variable escrita en el _hide de la ventana y de un `trigger_when` en un widget siempre visible del menú, y nunca corrió.
    Ahora la vigila un ciclo dentro de un widget visible con la marca (como el reloj del emisor, que sí funcionó) y se
    guía por `pause_submenu`, que el propio juego fija al abrir la ventana y borra al cerrarla; el trabajo lo hace el
    `_show` de un hijo (el método del emisor). No depende de ninguna edición de la ventana.
    """
    import front_sheet
    from gui_expr import tick
    opened = "GetVariableSystem.HasValue('pause_submenu', 'settings')"
    closed = f"And({has(FRONT_SEEN, 'yes')}, Not(GetVariableSystem.Exists('pause_submenu')))"
    back = '\n'.join((
        set_value('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), set_value('aac_revision', "'r'"),
        set_value('aac_pending', "''"), set_value('aac_dispatch', "''"), set_value('aac_tip', "''"), set_value('aac_nav', "''"),
        set_value(OUTBOX, "''"), set_value('aac_active', "'yes'"),
        *(set_value(name, "''") for name in (FRONT_SEEN, 'aac_cfg_open', 'aac_cfg_ready', 'aac_cfg_due', 'aac_cfg_collect',
                                             FRONT_FLAG))))
    watch = f'''widget = {{ name = aac_front_settings_watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{FRONT}]"
        {tick('aac_front_settings_watch', set_value(FRONT_SEEN, f"Select_CString({opened}, 'yes', {get(FRONT_SEEN)})"), '0.1')}
        widget = {{ name = aac_front_settings_back size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{closed}]"
            state = {{ name = _show duration = 0.25
                {back}
            }}
        }}
    }}'''
    announcer = SHEET.announcer(session).replace(f'visible = "[{ACTIVE}]"', f'visible = "[{FRONT}]"')
    return f'''widget = {{ name = aac_front_settings size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{FRONT}]"
        {settings_driver(session, FRONT_BASE)}
    }}
    {announcer}
    {front_sheet.transport('aac_cfgf_', FRONT, OUTBOX)}
    {watch}'''


def verify_localization(text: str) -> None:
    keys = ('SETTINGS', 'REQUIRE_RESTART_DESCRIPTION', 'RESET_REACTIVE_ADVICE_CONFIRMATION_TEXT', *NUDGE_STEPS, *DROPDOWN_OPTIONS,
            *(key for keys in DROPDOWN_OPTIONS.values() for key in keys))
    for key in keys:
        if not re.search(r'^\s*' + re.escape(key) + r':\d*\s*"', text, re.MULTILINE):
            raise ValueError(f'Localización española no encontrada: {key}')


def verify_layout(text: str) -> None:
    """Ninguna página puede superar los ordinales que limpia cada ronda."""
    text = re.sub(r'#[^\n]*', '', text)
    pages = re.split(r'\bpage\s*=\s*\{', text)[1:]
    if len(pages) != 3:
        raise ValueError('settings_layout.txt no tiene las tres páginas esperadas.')
    for page in pages:
        settings = re.findall(r'"([^"]+)"', ''.join(re.findall(r'order\s*=\s*\{([^}]*)\}', page)))
        if not settings or len(settings) > MAX_ORDINAL:
            raise ValueError('Página de Configuración fuera de los límites del cursor.')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    verify_localization(''.join(path.read_text(encoding='utf-8-sig') for root in ('game', 'jomini', 'clausewitz')
                                for path in sorted((game / root / 'localization').rglob('*l_spanish*.yml'))))
    verify_layout((game / 'game/settings_layout.txt').read_text(encoding='utf-8-sig'))
    source = (game / SOURCE).read_text(encoding='utf-8-sig')
    hud = main_tab_sheet.adapt_hud(hud, SHEET, session)
    return adapt_hud(hud, session), {SOURCE.removeprefix('game/'): adapt_setting_types(source, session)}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(
        SPEC, SHEET, tab_source=None, dropdown_tables=sorted(DROPDOWN_OPTIONS), nudge=sorted(NUDGE_STEPS),
        shortcuts={'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'edges': 'Inicio/Fin', 'values': 'Izquierda/Derecha',
                   'toggle': 'Ctrl+Espacio (casilla y botón de acción)', 'save': 'Ctrl+Intro (guardar y cerrar)',
                   'pages': '1/2/3 (nativas)', 'close': 'Escape (nativo, guarda y cierra)'})
