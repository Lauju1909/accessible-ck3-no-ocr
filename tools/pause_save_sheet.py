"""Guardar partida desde el menú de pausa (ventana save_game_window, 0.6.2).

Se abre con Intro sobre «Guardar partida» del menú (o con la tecla 1). El propio juego fija pause_submenu = 'save' al
terminar el _show de la ventana y lo borra al terminar su _hide: esa variable es la apertura de la hoja (campaign_sheets,
capa «pause», submenu='save'). Recorrido, el de la ventana: nombre propuesto, nombre no válido, sobrescritura, nube,
partidas existentes, «mostrar no válidos», cancelar y guardar.

**Edición del nombre** (primera prueba, 23 de octubre de 2026: con el campo enfocado nada más abrirse, Arriba y Abajo no
llegaban a la hoja). Como en el nombre de un hijo (event_names.py, 0.5.17): el campo nativo ya no toma el foco al abrirse
(se le quita focus_on_visible); Intro sobre el nombre muestra un segundo campo, copia del nativo, que sí lo toma al hacerse
visible y llama a UpdateSaveName. Intro, Escape o perder el foco terminan la edición (la hoja pone una bandera y un ciclo la
resuelve); mientras se edita la hoja aparta sus teclas (Sheet.typing) y la compañera dice cada letra escrita (el juego no
da el texto escrito: no hay lector, SaveGameWindow solo tiene GetDefaultSaveName). **Ctrl+Intro guarda** en toda la vista; el
Intro nativo del botón Guardar cede (ceded) y el campo ya no guarda con Intro.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import tick
from gui_source import apply_edits, parse
from save_games import optional, row, detail
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('pause_save')
SOURCE = 'game/gui/window_save_game.gui'
ROOT = 'save_game_window'
NOTICES = ('', 'category', 'nativekey')
W = 'SaveGameWindow'
CLOUD = 'CloudSaveData'
SAVING = 'aac_ps_saving'
EDIT = 'aac_ps_edit'
FIN = 'aac_ps_fin'
EDITING = f"GetVariableSystem.HasValue('{EDIT}', 'yes')"
SAVE_OK = f'And({W}.IsSaveNameOk, Not({W}.IsSaving))'
HINT = 'Escribe el nombre. Intro o Escape terminan. Control Intro guarda'
START = Act(f"GetVariableSystem.Set('{EDIT}', 'yes')", enabled=f'Not({EDITING})', reread=True,
            then=(f"GetVariableSystem.Set('{FIN}', '')",))
SAVE = Act(f'{W}.Save', enabled=SAVE_OK, reread=False,
           reason=f"Select_CString({W}.IsSaving, 'Ya está guardando', 'El nombre no es válido')")
SEGMENTS = (
    Scalar('name', f"Select_CString({EDITING}, '{HINT}', Concatenate('Nombre propuesto: ', {W}.GetDefaultSaveName))",
           detail="'Intro empieza a escribir un nombre nuevo. Esta lectura no repite el texto completo, solo cada letra.'",
           action=START),
    Scalar('invalid', "'Nombre de partida no válido'", f'Not({W}.IsSaveNameOk)'),
    Scalar('overwrite', "'Ya existe una partida con ese nombre: se sobrescribirá'", f'{W}.IsOverwrite'),
    Scalar('cloud', join(["Localize('SAVE_TO_CLOUD_LABEL')", "': '", f"Select_CString({CLOUD}.ShouldSaveToCloud, 'sí', 'no')"]),
           f'{W}.AccessCloudData.AreCloudSavesAvailable', detail=f'{CLOUD}.GetCloudSaveTooltip',
           context=f'{W}.AccessCloudData', lazy=True),
    Rows('saves', f'{W}.GetSaveGames', row(), detail()),
    Scalar('show_invalid', join(["'Mostrar no válidos: '", f"Select_CString({W}.IsShowInvalid, 'sí', 'no')"]),
           action=Act(f'{W}.ToggleShowInvalid')),
    Scalar('cancel', join(["Localize('CANCEL')", "', tecla Escape'", optional(f'{W}.IsSaving', "', no disponible'")]),
           action=Act(f'{W}.Cancel', enabled=f'Not({W}.IsSaving)', reread=False)),
    Scalar('save', join([
        f"Select_CString({W}.IsOverwrite, Localize('SAVE_WINDOW_OVERWRITE'), "
        f"Select_CString({W}.IsIronman, Localize('START_IRONMAN_SAVE'), Localize('SAVE')))",
        "', tecla Control Intro'", optional(f'Not({SAVE_OK})', "', no disponible'")]),
           detail=f"Select_CString({W}.IsSaving, 'Guardando la partida.', Select_CString({W}.IsSaveNameOk, "
                  f"'Control Intro guarda la partida con el nombre elegido.', 'El nombre escrito no es válido.'))"),
)
CATEGORIES = (Category('save_window', "Localize('SAVE_GAME')", SEGMENTS, empty="'Guardar partida vacío.'"),)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_pause_save_sheet', identity="'save'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(SAVE,), ceded=(f'[{W}.Save]',),
    typing=EDITING)
VARIABLES = SHEET.variables() + (SAVING, EDIT, FIN)
MARKERS = (f'onclick = "[{W}.Cancel]"', f'onclick = "[{W}.Save]"', f'datamodel = "[{W}.GetSaveGames]"',
           f'ontextedited = "[{W}.UpdateSaveName]"', f'onreturnpressed = "[{W}.Save]"', 'shortcut = "close_window"',
           f'onclick = "[{W}.ToggleShowInvalid]"', 'editbox_standard_with_label = {', 'focus_on_visible = yes',
           f'enabled = "[Not({W}.IsSaving)]"')
END = f"GetVariableSystem.Set('{FIN}', 'end')"


def span(source: str, head: str) -> tuple[int, int]:
    """Texto de un bloque (de su nombre a su llave de cierre) que aparece una sola vez."""
    if source.count(head) != 1:
        raise ValueError(f'Bloque nativo no único: {head}')
    start = source.index(head)
    depth = 0
    for index in range(source.index('{', start), len(source)):
        if source[index] == '{':
            depth += 1
        elif source[index] == '}':
            depth -= 1
            if depth == 0:
                return start, index + 1
    raise ValueError(f'Bloque nativo sin cierre: {head}')


def edit_field(source: str) -> list[tuple[int, int, str]]:
    """Campo nativo sin foco al abrir y segundo campo, copia suya, que lo toma al mostrarse (como event_names)."""
    start, end = span(source, 'editbox_standard_with_label = {')
    native = source[start:end]
    own = (native.replace('name = "save_name"', 'name = "aac_ps_field"')
           .replace(f'onreturnpressed = "[{W}.Save]"', f'onreturnpressed = "[{END}]"\n\t\t\t\t\t\toneditingfinished = "[{END}]"')
           .replace('editbox_standard_with_label = {', f'editbox_standard_with_label = {{\n\t\t\t\t\tvisible = "[{EDITING}]"', 1))
    plain = native.replace('focus_on_visible = yes', '').replace(
        'editbox_standard_with_label = {', f'editbox_standard_with_label = {{\n\t\t\t\t\tvisible = "[Not({EDITING})]"', 1)
    if own == native or plain == native:
        raise ValueError('Campo del nombre no reconocido.')
    return [(start, end, plain + '\n' + own)]


def hold_escape(source: str) -> list[tuple[int, int, str]]:
    """Mientras se escribe, Escape solo termina la edición: los dos botones nativos de cerrar se deshabilitan."""
    edits = []
    cancel = 'enabled = "[Not(SaveGameWindow.IsSaving)]"'
    index = source.index(cancel)
    edits.append((index, index + len(cancel), f'enabled = "[And(Not({W}.IsSaving), Not({EDITING}))]"'))
    start, end = span(source, 'blockoverride "button_close"')
    edits.append((end - 1, end - 1, f'enabled = "[Not({EDITING})]"\n\t\t\t\t'))
    return edits


def watchers(session: str) -> str:
    """Widgets propios dentro de la ventana (donde SaveGameWindow existe): fin de la edición y aviso del guardado."""
    said, sig = SHEET.v('said'), SHEET.v('sig')
    ending = f"And({EDITING}, GetVariableSystem.HasValue('{FIN}', 'end'))"
    finish = '\n'.join((
        set_value(said, f"Select_CString({ending}, 'Edición terminada', {get(said)})"),
        set_value(EDIT, f"Select_CString({ending}, '', {get(EDIT)})"),
        set_value(FIN, "''")))
    saving = '\n'.join((
        set_value(said, f"Select_CString(And({W}.IsSaving, Not(GetVariableSystem.HasValue('{SAVING}', 'yes'))), "
                        f"'Guardando partida', {get(said)})"),
        set_value(SAVING, f"Select_CString({W}.IsSaving, 'yes', '')")))
    return f'''widget = {{ name = aac_pause_save_watch size = {{ 1 1 }} alwaystransparent = yes
        {tick('aac_pause_save_watch', saving + chr(10) + finish)}
    }}
    button = {{ name = aac_pause_save_end size = {{ 1 1 }} alpha = 0
        shortcut = close_window enabled = "[And({SHEET.live}, {EDITING})]"
        {set_value(FIN, "'end'", 'onclick')}
    }}'''


def adapt_window(source: str, session: str) -> str:
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    SHEET.check_shortcuts(parse(source))
    widgets = SHEET.window_widgets(session) + '\n' + watchers(session)
    return apply_edits(source, [(block.closing, block.closing, '\n' + widgets), *edit_field(source), *hold_escape(source)])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'items': 'Arriba/Abajo', 'open': 'Intro (escribir el nombre, alternar, cancelar)',
                                              'confirm': 'Ctrl+Intro (guardar; el botón nativo cede Intro)',
                                              'close': 'Escape (nativo; termina la edición si se escribe)'})
