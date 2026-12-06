"""Menú principal (frontend_main.gui): secciones, Mayús+V y lo que no eran sus once opciones (0.6.22).

Pedido del jugador (28 de octubre de 2026): leer todo lo que muestra la pantalla de inicio, dividido en
secciones que se alternan con Re Pág y Av Pág, con los tooltips en Mayús+V, en el orden y con el texto
de la imagen. Orden de la pantalla, de izquierda a derecha y de arriba abajo:

1. **Menú** (panel izquierdo): las once opciones de 0.1.x y, al final, el botón de suscripción.
2. **Personaje de la semana** (panel derecho): nombre y edad, fecha, escudo, cultura, rito, gobierno, señorío,
   dificultad, logros, historia, Empezar y Reglas de juego. Se leen por columnas, como el orden del archivo
   (cultura y rito; gobierno y señorío); para leer por filas basta cambiar `WEEK` aquí.
3. **Redes sociales**: YouTube y Discord.
4. **DLC**: una fila por DLC, en el orden de la barra.
5. **Versión**: versión del juego y suma de verificación.

Arriba y Abajo recorren la sección sin cambiar de ella (se paran en los extremos); Re Pág y Av Pág saltan al
primer elemento de la sección anterior o siguiente que exista; Mayús+V repite el elemento con el texto de su
tooltip (el propio tooltip del juego, con los iconos de la partida guardada en Continuar).

Mismo mecanismo que las once opciones: el cursor es la variable `aac_focus`, cada elemento publica su mensaje
AAC1 desde un hijo del widget original (hereda su visibilidad y su contexto de datos) y el emisor único del menú
(`shortcut_diagnostics.transport`) lo lleva a la consola. Las listas (logros y DLC) no pueden calcular su último
elemento desde la raíz: el widget de cada fila escribe el recuento y mueve su propio cursor
(`aac_<lista>_i`), como las filas de la lista de DLC de Nueva partida.
"""
from __future__ import annotations

from dataclasses import dataclass

from gui_expr import SHIFT_ONLY, YES, any_of, chain
from gui_source import Block
from gui_text import language_pad
from shortcut_diagnostics import get, join, set_value

ORDER = ('continue', 'new', 'load', 'host', 'join', 'exit', 'achievements', 'encyclopedia', 'credits', 'account', 'settings')
PAD = "' " + 'x' * 8192 + "'"
HIGHLIGHT = '{ 1 0.8 0.1 0.25 }'
ROLLOVER = 'r' * 1024
ACTIVE = "GetVariableSystem.Exists('aac_active')"
# 0.8.1: opciones cuyo Intro abre su superficie (new_game.confirm_receiver); en las demás Intro sigue bloqueado.
CONFIRMABLE = ('new', 'continue')
OPENABLE = (*CONFIRMABLE, 'load', 'settings')
# Vista hija de la que se vuelve con el cursor en su opción (front_load_sheet: «Volver» deja aquí 'load').
RETURN_SUB = 'aac_return_sub'
# «Configuración guardada» (settings_sheet.SAVED): la fila Configuración lo antepone al cerrarse la ventana.
SAVED = 'aac_cfg_saved'
TIP = "GetVariableSystem.HasValue('aac_tip', 'yes')"
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
HOLD = 'FrontEndMainView.ShouldHoldForCharacters'
WEEK_PRESENT = f'And(FrontEndMainView.ShouldShowChallengeCharacter, Not({HOLD}))'
GROUPS = ('menu', 'week', 'socials', 'dlc', 'version')
# Secciones con encabezado al entrar en ellas: la compañera dice su nombre en el idioma del juego (protocol.HEADINGS,
# catálogo de voz desde 0.9.2).
HEADINGS = ('single', 'multi', 'week', 'socials', 'dlc')


def has_count(name: str) -> str:
    return f"And(Not(EqualTo_string({get(name)}, '')), Not(EqualTo_string({get(name)}, '0')))"


@dataclass(frozen=True)
class Item:
    """Elemento nuevo del menú: su cursor, su texto y el widget del juego del que cuelga."""
    key: str
    section: str                 # sección de AAC1 (manifiesto)
    group: str                   # sección de navegación (GROUPS)
    label: str                   # expresión del nombre, evaluada en el contexto del widget anfitrión
    tooltip: str = "''"
    present: str = YES           # existencia, con funciones globales (nunca objetos de la partida o del personaje)
    listed: str | None = None    # lista de filas: 'ach' o 'dlc'
    description: str = "''"      # leída al moverse (solo si no está disponible, como las opciones originales)

    @property
    def identity(self) -> str:
        return f'aac_main_{self.key}'


def localized(key: str) -> str:
    return f"Localize('{key}')"


# Panel «Personaje de la semana»: sus datacontext (ChallengeCharacter y BookmarkCharacter) los hereda cada hijo.
# Lección de la primera prueba (0.6.22): `Localize()` de una clave con funciones de datos ([BookmarkCharacter…],
# [SaveGameItem…], [DlcItem…]) no usa el contexto del widget: dice «Data error in loc string» en error.log y sale vacío.
# Los textos se arman con las mismas funciones que usa la clave; solo se usa Localize con claves sin datos.
BM = 'BookmarkCharacter'


def cut(expression: str) -> str:
    """Los textos de SaveGameItem y GUIAchievement son CUTF8String: Concatenate los descarta en silencio (0.6.4)."""
    return f'GetString_CUTF8String({expression})'


def labelled(label: str, value: str) -> str:
    return join([f"'{label}: '", value])


COA_PRESENT = f'Or({BM}.HasDynastyTemplate, {BM}.HasDynastyHouse)'
# Tooltip del escudo (coat_of_arms.gui:2037): casa, si la hay; si no, dinastía; sin ninguna, el señorío.
COA_TOOLTIP = ("Select_CString(" + f"{BM}.HasDynastyHouse, "
               + join(["'Casa '", f'{BM}.GetDynastyHouseTemplate.GetName', "'. '", f'{BM}.GetDynastyHouseTemplate.GetMotto']) + ", "
               + "Select_CString(" + f"{BM}.HasDynastyTemplate, "
               + join(["'Dinastía '", f'{BM}.GetDynastyTemplate.GetName', "'. '", f'{BM}.GetDynastyTemplate.GetMotto']) + ", "
               + labelled('Señorío', f'{BM}.GetTitleName') + "))")
REALM = labelled('Señorío', f'{BM}.GetTitleName')
UNLOCKED = 'GUIAchievement.GetAchievement.IsUnlocked'
# Panel «Personaje de la semana»: sus datacontext (ChallengeCharacter y BookmarkCharacter) los hereda cada hijo.
WEEK = (
    Item('week_name', 'week', 'week', join([f'{BM}.GetName', "', '", 'IntToString(ChallengeCharacter.GetAge)']),
         present=WEEK_PRESENT),
    Item('week_date', 'week', 'week', 'ChallengeCharacter.GetStartDate.GetStringLong', present=WEEK_PRESENT),
    Item('week_coa', 'week', 'week', f"Select_CString({COA_PRESENT}, 'Escudo de la dinastía', 'Escudo del señorío')",
         COA_TOOLTIP, present=WEEK_PRESENT),
    Item('week_culture', 'week', 'week', labelled('Cultura', f'{BM}.GetCultureName'), present=WEEK_PRESENT),
    Item('week_rite', 'week', 'week', labelled('Rito', f'{BM}.GetReligionName'), present=WEEK_PRESENT),
    Item('week_government', 'week', 'week', f'{BM}.GetGovernmentType.GetName', present=WEEK_PRESENT),
    Item('week_realm', 'week', 'week', REALM, REALM, present=WEEK_PRESENT),
    Item('week_difficulty', 'week', 'week', labelled('Dificultad', f'{BM}.GetDifficulty'), present=WEEK_PRESENT),
    Item('week_ach', 'week', 'week',
         join(["'Logro: '", cut('GUIAchievement.GetName'), f"Select_CString({UNLOCKED}, ', desbloqueado', ', bloqueado')"]),
         join([f"Select_CString({UNLOCKED}, 'Logro desbloqueado. ', 'Logro bloqueado. ')", cut('GUIAchievement.GetName'), "'. '",
               cut('GUIAchievement.GetDescription')]),
         present=f'And({WEEK_PRESENT}, {has_count("aac_ach_n")})', listed='ach'),
    Item('week_description', 'week', 'week', f'{BM}.GetDescription', present=WEEK_PRESENT),
    Item('week_start', 'week', 'week', localized('START'), present=WEEK_PRESENT),
    # El icono de logros de este botón es el único con tooltip: Mayús+V lo lee.
    Item('week_rules', 'week', 'week', localized('GAME_RULES'),
         "Select_CString(CanGetAchievements, Localize('ACHIEVEMENTS_ENABLED'), Localize('ACHIEVEMENTS_DISABLED'))",
         present=WEEK_PRESENT),
)
SOCIALS = (
    Item('social_youtube', 'socials', 'socials', "'YouTube'", localized('youtube_tooltip'), present=f'Not({HOLD})'),
    Item('social_discord', 'socials', 'socials', "'Discord'", localized('discord_tooltip'), present=f'Not({HOLD})'),
)
DLC = (
    Item('dlc', 'dlc', 'dlc', join(['Dlc.GetName', "Select_CString(Dlc.IsEnabled, '', ', no habilitado')"]),
         join(['Dlc.GetName', "'. '", 'Dlc.GetDesc', "'. '",
               "SelectLocalization(Dlc.IsEnabled, 'DLC_ENABLED', 'DLC_NOT_ENABLED')", "'. Haz clic para visitar la tienda'"]),
         present=f'And(Not({HOLD}), {has_count("aac_dlc_n")})', listed='dlc'),
)
VERSION = (
    Item('version', 'version', 'version', localized('TOP_BAR_VERSION'), 'GetBuildVersionDescriptionWithClickToCopy'),
)
# 0.9.0: CK3 1.21 solo muestra el botón con la suscripción activa y con un texto fijo.
SUBSCRIPTION = Item('subscription', 'subscription', 'menu', localized('subscription_active'),
                    present='FrontEndMainView.IsSteamSubscriptionActive')
NEW_ITEMS = (*WEEK, *SOCIALS, *DLC, *VERSION)
FIRST = {'menu': 'continue', 'week': 'week_name', 'socials': 'social_youtube', 'dlc': 'dlc', 'version': 'version'}
GROUP_PRESENT = {'menu': YES, 'week': WEEK_PRESENT, 'socials': f'Not({HOLD})',
                 'dlc': f'And(Not({HOLD}), {has_count("aac_dlc_n")})', 'version': YES}
LISTS = {'week_ach': 'ach', 'dlc': 'dlc'}


def group_keys() -> dict[str, tuple[str, ...]]:
    result = {'menu': (*ORDER, SUBSCRIPTION.key)}
    for item in (*WEEK, *SOCIALS, *DLC, *VERSION):
        result[item.group] = (*result.get(item.group, ()), item.key)
    return result


def presence() -> dict[str, str]:
    result = {key: YES for key in ORDER}
    result.update({item.key: item.present for item in (SUBSCRIPTION, *NEW_ITEMS)})
    return result


KEYS = group_keys()
PRESENT = presence()
ALL_KEYS = tuple(key for group in GROUPS for key in KEYS[group])
GROUP_OF = {key: group for group in GROUPS for key in KEYS[group]}


def focus_is(key: str) -> str:
    return f"GetVariableSystem.HasValue('aac_focus', '{key}')"


def neighbours(key: str, direction: int) -> list[str]:
    """Claves de su sección hacia delante (direction 1) o hacia atrás, en el orden en que se recorren."""
    keys = KEYS[GROUP_OF[key]]
    index = keys.index(key)
    return list(keys[index + 1:]) if direction > 0 else list(reversed(keys[:index]))


def step_target(key: str, direction: int) -> str:
    """Siguiente elemento presente de la misma sección; sin él, el mismo (no da la vuelta)."""
    return chain([(PRESENT[other], f"'{other}'") for other in neighbours(key, direction)], f"'{key}'")


def focus_expression(direction: int) -> str:
    # Los elementos de lista no cambian de elemento desde la raíz: lo hace el widget de su fila.
    value = get('aac_focus')
    for key in reversed(ALL_KEYS):
        target = f"'{key}'" if key in LISTS else step_target(key, direction)
        value = f"Select_CString({focus_is(key)}, {target}, {value})"
    return value


def page_expression(direction: int) -> str:
    """Primer elemento de la sección anterior o siguiente que exista; sin ella, el foco actual."""
    value = get('aac_focus')
    for index in reversed(range(len(GROUPS))):
        group = GROUPS[index]
        options = [(GROUP_PRESENT[other], f"'{FIRST[other]}'")
                   for other in (GROUPS[index + 1:] if direction > 0 else reversed(GROUPS[:index]))]
        inside = any_of([focus_is(key) for key in KEYS[group]])
        value = f"Select_CString({inside}, {chain(options, get('aac_focus'))}, {value})"
    return value


def bump(guard: str | None = None) -> str:
    """Avanza la revisión (y la generación al desbordarse), como el recorrido original."""
    rollover = f"GetVariableSystem.HasValue('aac_revision', '{ROLLOVER}')"
    generation = f"Select_CString({rollover}, Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"
    revision = f"Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r'))"
    if guard:
        generation = f'Select_CString({guard}, {generation}, {get("aac_generation")})'
        revision = f'Select_CString({guard}, {revision}, {get("aac_revision")})'
    return '\n'.join((set_value('aac_generation', generation), set_value('aac_revision', revision)))


def entering(key: str) -> str:
    """El movimiento acaba de entrar en la lista de «key» desde fuera (aac_target ya lleva el destino)."""
    return f"And(EqualTo_string({get('aac_target')}, '{key}'), Not({focus_is(key)}))"


def move_states() -> str:
    result = ''
    in_list = any_of([focus_is(key) for key in LISTS])
    for direction, delta in (('up', -1), ('down', 1)):
        arrival = "'last'" if delta < 0 else "'0'"
        result += f'''
    state = {{
        name = aac_move_{direction}
        duration = 0.01
        {bump(f'Not({in_list})')}
        {set_value('aac_tip', f"Select_CString({in_list}, {get('aac_tip')}, '')")}
        {set_value('aac_nav', f"Select_CString({in_list}, '{direction}', '')")}
        {set_value(SAVED, "''")}
        {set_value('aac_target', focus_expression(delta))}
        {set_value('aac_ach_i', f"Select_CString({entering('week_ach')}, {arrival}, {get('aac_ach_i')})")}
        {set_value('aac_focus', get('aac_target'))}
    }}
    button = {{
        name = aac_key_{direction}
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And({ACTIVE}, GetVariableSystem.Exists('aac_focus'))]"
        shortcut = _{direction}
        onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_move_{direction}')]"
    }}
'''
    for direction, shortcut, delta in (('up', 'zoom_out', -1), ('down', 'zoom_in', 1)):
        result += f'''
    state = {{
        name = aac_page_{direction}
        duration = 0.01
        {bump()}
        {set_value('aac_tip', "''")}
        {set_value('aac_nav', "''")}
        {set_value(SAVED, "''")}
        {set_value('aac_ach_i', "'0'")}
        {set_value('aac_dlc_i', "'0'")}
        {set_value('aac_focus', page_expression(delta))}
    }}
    button = {{
        name = aac_key_page_{direction}
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And({ACTIVE}, GetVariableSystem.Exists('aac_focus'))]"
        shortcut = {shortcut}
        onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_page_{direction}')]"
    }}
'''
    # Mayús+V: la misma fila con el texto de su tooltip (el mensaje lo arma cada publicador con aac_tip).
    result += f'''
    state = {{
        name = aac_tooltip
        duration = 0.01
        {bump()}
        {set_value('aac_tip', "'yes'")}
    }}
    button = {{
        name = aac_key_tooltip
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And({ACTIVE}, And(GetVariableSystem.Exists('aac_focus'), {SHIFT_ONLY}))]"
        shortcut = _shift_v
        onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_tooltip')]"
    }}
'''
    return result


def navigation(test: bool, confirmable: tuple[str, ...] = CONFIRMABLE) -> str:
    # En la versión verificada, las mutaciones en on_start avanzaban dos veces.
    # on_finish con duración explícita se verifica mediante el recorrido vivo.
    unblocked = "'(bool)yes'"
    for key in confirmable:
        # Sesión 45e62499: aquí no cabe ninguna condición del juego. FrontEndLoadView no existe en la raíz del menú y
        # `And(foco, FrontEndLoadView.CanDoContinue)` valía falso: el bloqueo se quedó el Intro de «Cargar».
        unblocked = f"And(Not(GetVariableSystem.HasValue('aac_focus', '{key}')), {unblocked})"
    content = '''
    state = {
        name = aac_initialize
        on_start = "[GetVariableSystem.Clear('aac_focus')]"
        on_start = "[GetVariableSystem.Clear('aac_active')]"
        on_start = "[GetVariableSystem.Clear('aac_pending')]"
        on_start = "[GetVariableSystem.Clear('aac_dispatch')]"
        on_start = "[GetVariableSystem.Clear('aac_tip')]"
        on_start = "[GetVariableSystem.Clear('aac_nav')]"
        trigger_on_create = yes
        duration = 1
        on_finish = "[GetVariableSystem.Set('aac_generation', Concatenate(GetVariableSystem.Get('aac_generation'), 'g'))]"
        on_finish = "[GetVariableSystem.Set('aac_revision', 'r')]"
        on_finish = "[GetVariableSystem.Set('aac_ach_i', '0')]"
        on_finish = "[GetVariableSystem.Set('aac_dlc_i', '0')]"
        on_finish = "[GetVariableSystem.Set('aac_focus', Select_CString(GetVariableSystem.Exists('aac_return_main'), 'new', Select_CString(GetVariableSystem.HasValue('aac_return_sub', 'load'), 'load', 'continue')))]"
        on_finish = "[GetVariableSystem.Set('aac_active', 'yes')]"
        on_finish = "[GetVariableSystem.Clear('aac_return_main')]"
        on_finish = "[GetVariableSystem.Clear('aac_return_sub')]"
    }
'''
    content += move_states()
    content += f'''
    button = {{
        name = aac_block_confirm
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And(GetVariableSystem.Exists('aac_active'), {unblocked})]"
        shortcut = confirm
        onclick = "[NOP]"
    }}'''
    content += '''
    button = {
        name = aac_block_alt_confirm
        size = { 1 1 }
        alpha = 0
        enabled = "[GetVariableSystem.Exists('aac_active')]"
        shortcut = confirm_2
        onclick = "[NOP]"
    }
'''
    if test:
        content = content.replace('name = aac_initialize', 'name = aac_initialize\n        next = aac_test_1')
        for i in range(1, 24):
            direction = 'down' if 2 <= i <= 12 else 'up'
            next_state = f'next = aac_test_{i+1}' if i < 23 else ''
            content += f'''
    state = {{
        name = aac_test_{i}
        {next_state}
        duration = {3 if i == 1 else 1}
        on_finish = "[PdxGuiWidget.TriggerAnimation('aac_move_{direction}')]"
    }}
'''
    return content


def block_receiver(logical: str) -> str:
    """Intro inerte hijo de un botón sin acción (Cargar sin partidas guardadas): hereda su visibilidad y, como los
    receptores de new_game, solo recibe la tecla con su opción enfocada. Así Intro no llega a ningún otro receptor."""
    return f'''
    button = {{
        name = aac_block_{logical}
        size = {{ 1 1 }}
        alpha = 0
        enabled = "[And(GetVariableSystem.Exists('aac_active'), GetVariableSystem.HasValue('aac_focus', '{logical}'))]"
        shortcut = confirm
        onclick = "[NOP]"
    }}
'''


def return_watch() -> str:
    """Vuelta de una vista hija (cargar) sin que el menú se haya ocultado ni creado de nuevo (0.8.1).

    Lo normal es que el _show del menú (o su creación) vea la marca RETURN_SUB, suba la generación y reactive el cursor.
    Si el juego dejara el menú a la vista debajo de la vista hija, ninguno de los dos correría y el menú se quedaría
    mudo: pasados 0,6 s con la marca aún puesta, este vigilante hace lo mismo. Si para entonces ya la consumieron, no hace
    nada (despacho de estados, como event_accessibility.struggle): ni sube la generación otra vez ni reactiva un cursor
    que el jugador haya suspendido entretanto al abrir otra superficie.
    """
    pending = f"GetVariableSystem.Exists('{RETURN_SUB}')"
    apply = '\n            '.join((
        set_value('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), set_value('aac_revision', "'r'"),
        set_value('aac_pending', "''"), set_value('aac_dispatch', "''"),
        'on_finish = "[GetVariableSystem.Clear(\'aac_tip\')]"', 'on_finish = "[GetVariableSystem.Clear(\'aac_nav\')]"',
        'on_finish = "[GetVariableSystem.Set(\'aac_active\', \'yes\')]"',
        f'on_finish = "[GetVariableSystem.Clear(\'{RETURN_SUB}\')]"'))
    dispatch = f"Select_CString({pending}, 'aac_return_apply', 'aac_return_skip')"
    return f'''
    widget = {{ name = aac_return_watch size = {{ 1 1 }} alwaystransparent = yes
        state = {{ name = aac_return_watch_when trigger_when = "[{pending}]" duration = 0.6
            on_finish = "[PdxGuiWidget.TriggerAnimation({dispatch})]"
        }}
        state = {{ name = aac_return_apply duration = 0.01
            {apply}
        }}
        state = {{ name = aac_return_skip duration = 0.01 on_finish = "[NOP]" }}
    }}
'''


# --- publicación -----------------------------------------------------------------------------------------

def message(session: str, logical: str, identity: str, section: str, available: str, label: str,
            description: str, tooltip: str) -> str:
    """Mensaje AAC1. Con Mayús+V (aac_tip) el estado es «tooltip» y la descripción el texto del tooltip."""
    # Con Mayús+V el estado sigue diciendo si el elemento está disponible (la compañera no debe tomarlo por activable).
    state = (f"Select_CString({TIP}, Select_CString({available}, 'tooltip', 'tooltip_disabled'), "
             f"Select_CString({available}, 'enabled', 'disabled'))")
    detail = f"Select_CString({TIP}, {tooltip}, Select_CString({available}, '', {description}))"
    return join([f"'help help AAC1|{session}|main|'", get('aac_generation'), "'|'", get('aac_revision'),
                 f"'|{logical}|{identity}|{section}|'", state, "'|'", label, "'|'", detail, "'|AAC_END|'", language_pad(PAD)])


def focused(key: str, listed: str | None = None) -> str:
    condition = f'And({ACTIVE}, {focus_is(key)})'
    if listed:
        condition = f"And({condition}, EqualTo_string(IntToString({INDEX}), {get(f'aac_{listed}_i')}))"
    return condition


def annotation(session: str, key: str, identity: str, section: str, available: str, label: str, description: str,
               tooltip: str, *, listed: str | None = None, size: str = '{ 100% 100% }', legacy: bool = False) -> str:
    """Resaltado y publicador del elemento, hijos del widget del juego (heredan su contexto de datos).

    Solo el elemento enfocado construye su mensaje (Select_CString no cortocircuita, cada mensaje lleva 8 KB y las
    claves con errores de datos llenaban error.log en cada pulso de las once opciones). En las originales (legacy) el
    publicador cuelga del resaltado, como en 0.1.x; en los nuevos es su hermano: así `PdxGuiWidget.GetIndexInDataModel`
    de las filas de una lista se evalúa a la misma profundidad que en la lista de DLC de Nueva partida.
    """
    focus = focused(key, listed)
    pending = message(session, key, identity, section, available, label, description, tooltip)
    pulse = "GetVariableSystem.Exists('aac_transport_pulse')"
    publisher = f'''widget = {{
            name = "aac_publish_{identity}"
            size = {{ 1 1 }}
            alwaystransparent = yes
            visible = "[And({pulse}, {focus})]"
            state = {{
                name = _show
                duration = 0.01
                on_finish = "[GetVariableSystem.Set('aac_pending', Select_CString({focus}, {pending}, GetVariableSystem.Get('aac_pending')))]"
            }}
        }}'''
    highlight = f'''name = "aac_focus_{identity}"
        size = {size}
        alwaystransparent = yes
        visible = "[{focus}]"
        background = {{ color = {HIGHLIGHT} }}'''
    if legacy:
        return f'''
    widget = {{
        {highlight}
        {publisher}
    }}
'''
    return f'''
    widget = {{
        {highlight}
    }}
    {publisher}
'''


def list_handlers(item: Item, model: str) -> str:
    """Recuento y cursor de una lista (logros, DLC): lo escribe y mueve el widget de cada fila."""
    name = item.listed
    assert name
    var, count, allowed = f'aac_{name}_i', f'aac_{name}_n', f'aac_{name}_allowed'
    keys = KEYS[item.group]
    index = keys.index(item.key)
    up_exit = next((k for k in reversed(keys[:index]) if k not in LISTS), None)
    down_exit = next((k for k in keys[index + 1:] if k not in LISTS), None)
    last = f"Subtract_int32(GetDataModelSize({model}), '(int32)1')"
    here = f"EqualTo_string(IntToString({INDEX}), {get(var)})"
    base = f'And({ACTIVE}, {focus_is(item.key)})'
    ok = f"GetVariableSystem.HasValue('{allowed}', 'yes')"
    result = f'''
    widget = {{
        name = aac_{name}_rows
        size = {{ 1 1 }}
        alwaystransparent = yes
        state = {{
            name = aac_{name}_count
            trigger_on_create = yes
            duration = 0.01
            {set_value(count, f'IntToString(GetDataModelSize({model}))')}
        }}
        state = {{
            name = aac_{name}_sync
            trigger_when = "[Not(EqualTo_string({get(count)}, IntToString(GetDataModelSize({model}))))]"
            duration = 0.01
            {set_value(count, f'IntToString(GetDataModelSize({model}))')}
        }}
        state = {{
            name = aac_{name}_resolve
            trigger_when = "[And({base}, And(GetVariableSystem.HasValue('{var}', 'last'), EqualTo_int32({INDEX}, {last})))]"
            duration = 0.01
            {set_value(var, f"Select_CString(And({base}, And(GetVariableSystem.HasValue('{var}', 'last'), EqualTo_int32({INDEX}, {last}))), IntToString({INDEX}), {get(var)})")}
        }}'''
    for direction, edge, step, exit_key in (
            ('down', f'Not(LessThan_int32({INDEX}, {last}))', f"Add_int32({INDEX}, '(int32)1')", down_exit),
            ('up', f"Not(GreaterThan_int32({INDEX}, '(int32)0'))", f"Subtract_int32({INDEX}, '(int32)1')", up_exit)):
        gate = f"And({base}, And({here}, GetVariableSystem.HasValue('aac_nav', '{direction}')))"
        statements = [set_value(allowed, f"Select_CString({gate}, 'yes', '')"), bump(ok),
                      set_value('aac_tip', f"Select_CString({ok}, '', {get('aac_tip')})"),
                      set_value(var, f"Select_CString(And({ok}, Not({edge})), IntToString({step}), {get(var)})")]
        if exit_key:
            statements.append(set_value('aac_focus', f"Select_CString(And({ok}, {edge}), '{exit_key}', {get('aac_focus')})"))
        statements.append(set_value('aac_nav', f"Select_CString({ok}, '', {get('aac_nav')})"))
        result += f'''
        state = {{
            name = aac_{name}_move_{direction}
            trigger_when = "[{gate}]"
            duration = 0.01
            {chr(10).join(statements)}
        }}'''
    return result + '\n    }\n'


# --- anclajes en frontend_main.gui ------------------------------------------------------------------------

def find(root: Block, kind: str | None = None, **properties: str) -> Block:
    """Único bloque descendiente de ese tipo con esas propiedades (una propiedad puede repetirse, como onclick)."""
    matches = [block for block in root.descendants()
               if (kind is None or block.kind == kind)
               and all(value in [p.value for p in block.properties if p.key == key] for key, value in properties.items())]
    if len(matches) != 1:
        raise ValueError(f'Ancla del menú principal no única: {kind} {properties} ({len(matches)})')
    return matches[0]


def anchors(tree: Block) -> dict[str, Block]:
    """Widget del juego del que cuelga cada elemento nuevo."""
    panel = find(tree, name='challenge_character')
    result = {
        'week_name': find(panel, 'text_single', text='CHALLENGE_CHARACTER_INFO'),
        'week_date': find(panel, 'text_single', text='[ChallengeCharacter.GetStartDate.GetStringLong]'),
        'week_coa': find(panel, 'coa_dynasty_bookmark'),
        'week_culture': find(panel, 'text_single', text='BOOKMARK_CHARACTER_CULTURE'),
        'week_rite': find(panel, 'text_single', text='BOOKMARK_CHARACTER_RELIGION'),
        'week_government': find(panel, 'text_single', text='BOOKMARK_CHARACTER_GOVERNMENT'),
        'week_realm': find(panel, 'text_single', text='BOOKMARK_CHARACTER_REALM'),
        'week_difficulty': find(panel, 'text_single', text='BOOKMARK_CHARACTER_DIFFICULTY'),
        'week_description': find(panel, 'text_multi', name='character_text'),
        'week_start': find(panel, 'button_standard', onclick='[FrontEndMainView.StartGameWithChallengeCharacter]'),
        'week_rules': find(panel, name='game_rules_button'),
        'social_youtube': find(tree, 'button_standard', onclick='[FrontEndMainView.OnOpenYoutubeUrl]'),
        'social_discord': find(tree, 'button_standard', onclick='[FrontEndMainView.OnOpenDiscordUrl]'),
        'version': find(tree, 'clickable_version_number'),
        'subscription': find(tree, 'button_normal', onclick='[FrontEndMainView.OnSubscription]'),
    }
    result['week_ach'] = rows(find(panel, datamodel='[FrontEndMainView.AccessChallengeAchievements]'), 'container')
    result['dlc'] = rows(find(tree, datamodel='[FrontEndMainView.GetDlcCollection.GetDlcs]'), 'dlc_button')
    return result


def rows(model: Block, kind: str) -> Block:
    items = [child for child in model.children if child.kind == 'item']
    if len(items) != 1 or len(items[0].children) != 1 or items[0].children[0].kind != kind:
        raise ValueError(f'Fila de lista del menú principal no reconocida: {kind}')
    return items[0].children[0]


MODELS = {'ach': 'FrontEndMainView.AccessChallengeAchievements', 'dlc': 'FrontEndMainView.GetDlcCollection.GetDlcs'}


def edits(tree: Block, session: str) -> list[tuple[int, int, str]]:
    """Ediciones de los elementos nuevos: un publicador al final de cada widget anfitrión."""
    hosts = anchors(tree)
    result: list[tuple[int, int, str]] = []
    for item in (SUBSCRIPTION, *NEW_ITEMS):
        host = hosts[item.key]
        size = '{ 64 64 }' if item.key == 'week_ach' else '{ 100% 100% }'
        text = annotation(session, item.key, item.identity, item.section, YES, item.label, item.description,
                          item.tooltip, listed=item.listed, size=size)
        if item.listed:
            text += list_handlers(item, MODELS[item.listed])
        result.append((host.closing, host.closing, text))
    return result


def controls() -> list[dict[str, str]]:
    """Entradas del manifiesto para la compañera (identidad, lógica y sección)."""
    return [{'logical_id': item.key, 'identity': item.identity, 'section': item.section,
             'source': 'game/gui/frontend_main.gui'} for item in (SUBSCRIPTION, *NEW_ITEMS)]


# Tooltip de Continuar: el de la partida guardada y los de los iconos que muestra el botón, en su orden.
def continue_tooltip() -> str:
    """Tooltip de Continuar con las funciones de FRONTEND_CONTINUE_TT y el de cada icono del botón, en su orden."""
    return join([
        "'Continuar partida guardada. «'", cut('SaveGameItem.GetName'), "'». '", cut('SaveGameItem.GetPlayerName'), "'. '",
        cut('SaveGameItem.GetTitleName'), "'. '", 'SaveGameItem.GetDate.GetString',
        "Select_CString(SaveGameItem.IsCloudSave, '. Partida en la nube', '')",
        f"Select_CString(SaveGameItem.IsIronmanSave, Concatenate('. ', {localized('LOAD_IRONMAN_TOOLTIP')}), '')",
        "Select_CString(SaveGameItem.HasMissingDLCs, Concatenate('. ', SaveGameItem.GetMissingDLCInfo), '')",
        "Select_CString(SaveGameItem.HasAchievementBlockingGameRules, "
        "Concatenate('. ', SaveGameItem.GetAchievementBlockingGameRulesInfo), '')",
        "Select_CString(And(Not(SaveGameItem.HasAchievementBlockingGameRules), Not(SaveGameItem.CanGetAchievements)), "
        f"Concatenate('. ', {localized('ACHIEVEMENTS_DISABLED_SAVEGAME')}), '')"])
