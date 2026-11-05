"""Menú de pausa (Escape en la partida, ingame_pausemenu) con el motor de hojas (0.6.1).

Alcance pedido por el jugador (23 de octubre de 2026): Arriba y Abajo recorren todo lo que
muestra el menú, en el orden de la ventana; lo que está bloqueado se anuncia «no disponible»; las
teclas del juego (1, 2, 3, 0 y Escape) se dicen en cada elemento y, al pulsarlas, se anuncia lo que
hacen. Intro abre guardar, cargar, salir (0.6.2, 0.6.3) y Configuración (0.6.24).

Todo lo que no es un botón (el estado de Ironman y de los logros, la versión) es una fila más del
recorrido. Los textos salen de las claves de la propia ventana. El bloque de multijugador no se
lee: con varios jugadores el emisor de campaña está apagado (event_accessibility.campaign_emitter).

Sonda 0.3.2 (rama trabajo/menu-pausa-0.3.3, docs/sonda-menu-pausa-0.3.2.md): el emisor sigue vivo con
el menú abierto y con IsDefaultGUIMode; los atajos 1, 2 y 3 abrían guardar, cargar y el cambio de
personaje sin aviso. La hoja es de capa «pause» (campaign_sheets): su apertura es IsPauseMenuShown,
no toma el foco de campaña y cede mientras haya una ventana encima (pause_submenu).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, NativeKey, Scalar, Sheet, sheet_options
from settings_sheet import SAVED
from shortcut_diagnostics import get, join

SPEC = campaign_sheets.spec('pause_menu')
SOURCE = 'game/gui/frontend_ingame_menu.gui'
ROOT = 'ingame_pausemenu'
NOTICES = ('', 'category', 'nativekey')
P = 'PauseMenu'
IRONMAN = 'IsIronmanEnabled'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def labelled(key: str, *, hotkey: str | None = None, blocked: str | None = None) -> str:
    """«Guardar partida, tecla 1», «Cargar partida, tecla 2, no disponible»."""
    parts = [f"Localize('{key}')"]
    if hotkey:
        parts.append(f"', tecla {hotkey}'")
    if blocked:
        parts.append(optional(blocked, "', no disponible'"))
    return join(parts)


CAN_LOAD = f'{P}.CanLoadIngame'
LOBBY_BLOCKED = f'Or(Or(Or({P}.IsLobbyOpen, {IRONMAN}), GameIsMultiplayer), Not(CanOpenLobby))'
LOGIN_ONLY = f'Not(Or(Or(Or({P}.IsLobbyOpen, {IRONMAN}), GameIsMultiplayer), CanOpenLobby))'
SWITCH_SHOWN = f'Not(Or(Or({P}.IsLobbyOpen, {IRONMAN}), GameHasMultiplePlayers))'
# Orden de la ventana: continuar, Ironman, guardar, cargar, multijugador (dos variantes según la sesión
# de Paradox), cambiar personaje, salir; la fila de abajo (cuenta, configuración, logros, reglas) con
# sus iconos de estado; la versión.
SEGMENTS = (
    Scalar('resume', labelled('RESUME', hotkey='Escape')),
    Scalar('ironman', join([f"Localize('IRONMAN_ENABLED')", "'. '", "Localize('IRONMAN_PAUSE_MENU_EXPLANATION')"]),
           IRONMAN),
    # 0.6.2: Intro abre la ventana de guardar o de cargar (hojas propias: pause_save_sheet, pause_load_sheet), con las
    # condiciones de los botones nativos; la ventana se anuncia ella sola.
    Scalar('save', labelled('SAVE_GAME', hotkey='1'), f'Not({IRONMAN})', action=Act(f'{P}.Save', reread=False)),
    Scalar('load', labelled('LOAD_GAME', hotkey='2', blocked=f'Not({CAN_LOAD})'), 'Not(GameHasMultiplePlayers)',
           detail=f'{P}.LoadIngameTooltip',
           action=Act(f'{P}.LoadIngame', enabled=CAN_LOAD, reason=f'{P}.LoadIngameTooltip', reread=False)),
    Scalar('lobby', labelled('OPEN_LOBBY'), f'Not({LOBBY_BLOCKED})', detail='GetOpenLobbyTooltip'),
    # Sin sesión de Paradox el botón sigue habilitado y abre la ventana de inicio de sesión: no está bloqueado.
    Scalar('lobby_login', labelled('OPEN_LOBBY'), LOGIN_ONLY, detail='GetOpenLobbyTooltip'),
    Scalar('switch', labelled('FRONTEND_SWITCH_CHARACTER', hotkey='3'), SWITCH_SHOWN,
           detail="Localize('INGAME_MENU_SWITCH_CHARACTER')"),
    # 0.6.3: Intro abre la confirmación de salir (pause_exit_sheet); salir se hace allí con Ctrl+Intro.
    Scalar('exit', f'{P}.GetExitName', action=Act(f"{P}.ExitGame( '(bool)yes' )", reread=False)),
    Scalar('account', labelled('ACCOUNT')),
    # 0.6.24: Intro abre Configuración (hoja propia, settings_sheet). Al cerrarla, la relectura de esta fila antepone
    # «Configuración guardada» (la ventana guarda siempre al cerrarse); el aviso lo borra la propia hoja a los 1,5 s.
    Scalar('settings', join([get(SAVED), labelled('SETTINGS', hotkey='0')]), action=Act(f'{P}.OpenSettings', reread=False)),
    Scalar('achievements', labelled('ACHIEVEMENTS_LABEL', blocked='Not(AreAchievementsAvailable)'),
           detail='GetAchievementsAvailableString'),
    Scalar('rules', labelled('GAME_RULES')),
    # Los dos iconos de estado de la fila de reglas: Ironman y logros.
    Scalar('state', join([f"Select_CString({IRONMAN}, Localize('IRONMAN_ENABLED'), Localize('IRONMAN_DISBLED'))", "'. '",
                          "Select_CString(CanGetAchievements, 'Logros disponibles', 'Logros no disponibles')"]),
           detail="Select_CString(CanGetAchievements, Localize('ACHIEVEMENTS_ENABLED'), Localize('ACHIEVEMENTS_DISABLED'))"),
    Scalar('version', "Localize('VERSION_SHORT')"),
)
CATEGORIES = (Category('menu', "'Menú de pausa'", SEGMENTS, empty="'Menú de pausa vacío.'"),)
# Teclas del juego que actúan en el menú: se dejan actuar y se anuncian. Guardar (1), cargar (2) y Configuración (0, 0.6.24)
# abren ventanas con hoja propia que se anuncian ellas solas, y Escape o Continuar cierran el menú.
NATIVE_KEYS = (
    NativeKey('resume', 'close_window', f'[{P}.Resume]', "'Menú de pausa cerrado'"),
    NativeKey('switch', 'menu_switch', f'[{P}.SwitchCharacter]', "Localize('FRONTEND_SWITCH_CHARACTER')"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=P, root_widget='aac_pause_menu_sheet', identity="'pause'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, native_keys=NATIVE_KEYS)
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "[{P}.Resume]"', f'onclick = "[{P}.Save]"', f'onclick = "[{P}.LoadIngame]"',
           f'onclick = "[{P}.SwitchCharacter]"', f'onclick = "[{P}.OpenSettings]"', f'onclick = "[{P}.ExitGame( \'(bool)yes\' )]"',
           'text = "[PauseMenu.GetExitName]"', 'shortcut = "close_window"')


def adapt_window(source: str, session: str) -> str:
    """Hoja al final de la raíz de la ventana; su apertura la observa el HUD (IsPauseMenuShown)."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing, '\n' + SHEET.window_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Menú de pausa y ventana de cargar partida: comparten archivo, así que se componen aquí (0.6.2)."""
    import pause_load_sheet
    source = (game / SOURCE).read_text(encoding='utf-8-sig')
    gui = game / 'game/gui'
    for sheet in (SHEET, pause_load_sheet.SHEET):
        problems = sheet.audit(source, gui, bindings)
        if problems:
            raise ValueError(f'Atajos nativos sin declarar en {SOURCE} ({sheet.window}): {problems}')
    pause_load_sheet.SHEET.check_shortcuts(parse(source))
    text = pause_load_sheet.adapt_window(adapt_window(source, session), session, check=False)
    for sheet in (SHEET, pause_load_sheet.SHEET):
        text = sheet.announce_native(text, gui, bindings)
    text = pause_load_sheet.keep_native_enabled(text)
    return main_tab_sheet.adapt_hud(hud, SHEET, session), {SOURCE.removeprefix('game/'): text}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'items': 'Arriba/Abajo', 'open': 'Intro (abre guardar, cargar, salir o Configuración)',
                                              'close': 'Escape (nativo)',
                                              'keys': '1 guardar, 2 cargar, 3 cambiar personaje, 0 configuración (nativas)'})
