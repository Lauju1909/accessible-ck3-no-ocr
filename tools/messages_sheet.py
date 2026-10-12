"""Configuración de mensajes (tecla M, window_message_settings.gui) con el motor de hojas (0.3.10).

Evaluación en docs/evaluacion-notificaciones-2026-10-12.md. Decisión del jugador (12 de
octubre de 2026): para releer los avisos del juego (toasts y feed) se hace accesible la
ventana de la tecla M, cuya pestaña «Registro de mensajes» guarda los últimos 75
(MESSAGE_HISTORY_LOG_MAX_MESSAGES).

Pestañas nativas (Ctrl+1…2, variables 'settings' y 'log'): Configuración («Lectura
pendiente») y Registro de mensajes. Cada mensaje del registro se lee como en pantalla:
«Título, fecha. Descripción»; Mayús+V: su tooltip. Run 70cfe571: el modelo va del más
reciente al más antiguo y la hoja lo recorre en ese orden (con el orden invertido se oyó
primero el del 7 de octubre y después el del 10). Escape cierra (nativo).

Apertura: latido en la raíz más la marca de sus _show/_hide, como las propuestas. El
juego no consulta IsGameViewOpen('message_settings') en ninguna parte (run 40fddfa9:
una consulta inventada coincidió con un fallo de CK3).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Category, Rows, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('messages')
SOURCE = 'game/gui/window_message_settings.gui'
ROOT = 'window_message_settings'
NOTICES = ('', 'category', 'tab', 'native')
M = 'MessageSettingsWindow'
MESSAGE = 'PlayerMessageItem'
TABS = (
    Tab('settings', "GetVariableSystem.Exists('settings')", "Localize('message_settings_tab_settings')"),
    Tab('log', "GetVariableSystem.Exists('log')", "Localize('message_settings_tab_log')"),
)
# Fila del registro, en el orden en que se ve: título, fecha a la derecha y descripción debajo.
ENTRY = join([f'{MESSAGE}.GetTitle', "', '", f'{MESSAGE}.GetArrivalDate.GetStringShort',
              f"Select_CString(EqualTo_string({MESSAGE}.GetDescription, ''), '', Concatenate('. ', {MESSAGE}.GetDescription))"])
CATEGORIES = (
    pending(TABS[0]),
    Category('log', TABS[1].label, (
        Rows('messages', f'{M}.GetMessageLogHistoryItems', ENTRY, f'{MESSAGE}.GetTooltip',
             context='MessageLogHistoryItem.GetMessage'),
    ), empty="'Sin mensajes.'", tab='log'),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_messages_sheet', identity="'messages'",
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = ("GetVariableSystem.Exists( 'settings' )", "GetVariableSystem.Exists( 'log' )",
           'shortcut = "tab_1"', 'shortcut = "tab_2"', 'text = "message_settings_tab_log"',
           f'datamodel = "[{M}.GetMessageLogHistoryItems]"', 'flipdirection = yes',
           'datacontext = "[MessageLogHistoryItem.GetMessage]"', f'text = "[{MESSAGE}.GetTitle]"',
           f'text = "[{MESSAGE}.GetDescription]"', f'text = "[{MESSAGE}.GetArrivalDate.GetStringShort]"',
           f'onclick = "[{M}.CloseWithConfirmation]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source="GetVariableSystem 'settings'/'log'",
                                   shortcuts={'open': 'M (nativo)', 'tabs': 'Ctrl+1…2 (nativo)'})
