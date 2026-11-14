"""Cargar partida desde el menú de pausa (ventana ingame_load_ingame, 0.6.2).

Se abre con Intro sobre «Cargar partida» del menú (o con la tecla 2). Apertura: pause_submenu = 'load', que el propio
juego fija al terminar el _show de la ventana (campaign_sheets, capa «pause», submenu='load'). Recorrido, el de la
ventana: las partidas (Intro elige como el clic y no carga), «mostrar no válidas» (Intro alterna), volver, borrar todo (solo
se lee), la partida elegida con sus datos, borrar la partida (solo se lee) y cargar.

**Cargar es Ctrl+Intro** (decisión del jugador del 11 de octubre de 2026: lo irreversible va con Ctrl+Intro). El botón nativo
«Cargar» es un botón primario con Intro y Alt+C: un Intro sin hoja cargaría la partida elegida y sacaría al jugador de la
partida actual, así que la hoja le cede el atajo (ceded) y solo actúa con una partida elegida que se pueda cargar. Borrar no
tiene tecla en esta entrega: borra archivos del disco.

La ventana vive en frontend_ingame_menu.gui, el mismo archivo que el menú de pausa: pause_menu_sheet compone ambas ediciones.
La vista compartida con el menú principal (widget_load_game) no se toca: allí el contexto es FrontEndLoadView.
"""
from __future__ import annotations

import campaign_sheets
import main_tab_sheet
from gui_expr import tick
from gui_source import apply_edits, parse
from save_games import detail, optional, row
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('pause_load')
SOURCE = 'game/gui/frontend_ingame_menu.gui'
ROOT = 'ingame_load_ingame'
NOTICES = ('', 'category', 'native', 'nativekey')
W = 'LoadIngameWindow'
ITEM = 'SaveGameItem'
CHOSEN = f'{W}.GetSelectedSavegame'
READY = 'aac_pl_ready'
HAS_READY = f"GetVariableSystem.HasValue('{READY}', 'yes')"
REFUSAL = f"Select_CString({W}.HasSelectedSavegame, 'No se puede cargar esta partida', 'Elige primero una partida')"


def segments(window: str, on_load: str, ready: str) -> tuple[tuple, Act]:
    """Recorrido de la vista de cargar (widget_load_game) y su Ctrl+Intro, para una ventana y su acción de cargar.

    0.8.1: la misma vista se usa en el menú principal con FrontEndLoadView (front_load_sheet).
    """
    chosen = f'{window}.GetSelectedSavegame'
    has_ready = f"GetVariableSystem.HasValue('{ready}', 'yes')"
    refusal = f"Select_CString({window}.HasSelectedSavegame, 'No se puede cargar esta partida', 'Elige primero una partida')"
    select = Act(f'{ITEM}.Select', then=("PdxGuiTriggerAllAnimations('loadsave_refresh')",))
    load = Act(on_load, enabled=has_ready, said="'Cargando partida'", reason=refusal)
    return (
        Rows('saves', f'{window}.GetSaveGames', row(selected=True), detail(), action=select),
        Scalar('show_invalid', join(["'Mostrar partidas no válidas: '", f"Select_CString({window}.ShouldShowInvalidSavegames, 'sí', 'no')"]),
               action=Act(f'{window}.OnShowInvalidSavegames')),
        Scalar('back', "'Volver, tecla Escape'"),
        Scalar('delete_all', "'Borrar todas las partidas, solo con el ratón'",
               detail="'Borra todos los archivos de partida. Esta lectura no lo ejecuta.'"),
        Scalar('chosen', join(["'Partida elegida: '", row()]), f'{window}.HasSelectedSavegame', detail=detail(),
               context=chosen, lazy=True),
        Scalar('delete', "'Borrar partida, solo con el ratón'", f'{window}.HasSelectedSavegame',
               detail="'Borra el archivo de la partida elegida. Esta lectura no lo ejecuta.'"),
        Scalar('load', join(["Localize('LOAD')", "', tecla Control Intro'", optional(f'Not({has_ready})', "', no disponible'")]),
               detail=refusal),
    ), load


SEGMENTS, LOAD = segments(W, f'{W}.OnLoad', READY)
CATEGORIES = (Category('load_window', "Localize('LOAD_GAME')", SEGMENTS, empty="'Cargar partida vacío.'"),)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_pause_load_sheet', identity="'load'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(LOAD,), ceded=(f'[{W}.OnLoad]',))
VARIABLES = SHEET.variables() + (READY,)
MARKERS = (f'datamodel = "[{W}.GetSaveGames]"', f'onclick = "[{W}.OnBack]"', f'onclick = "[{W}.OnLoad]"',
           f'onclick = "[{W}.OnDelete]"', f'onclick = "[{W}.OnDeleteAll]"', f'onclick = "[{W}.OnShowInvalidSavegames]"',
           f'datacontext = "[{CHOSEN}]"')


def ready_widgets(window: str = W, ready: str = READY, name: str = 'aac_pause_load', live: str | None = None) -> str:
    """READY: hay una partida elegida y se puede cargar (el botón nativo: Not(SaveGameItem.HasMissingDLCs)).

    SaveGameItem solo existe con una partida elegida y And no cortocircuita: se calcula en un widget con el contexto
    de la elegida, visible solo entonces, y otro lo borra cuando no hay ninguna. Con «live» (0.8.1, menú principal) los dos
    solo se ven con la hoja viva: su ciclo se reanuda con el _show de cada apertura.
    """
    on = set_value(ready, "Select_CString(Not(SaveGameItem.HasMissingDLCs), 'yes', '')")
    off = set_value(ready, "''")
    chosen, none = f'{window}.HasSelectedSavegame', f'Not({window}.HasSelectedSavegame)'
    if live:
        chosen, none = f'And({live}, {chosen})', f'And({live}, {none})'
    return f'''widget = {{ name = {name}_ready size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{chosen}]" datacontext = "[{window}.GetSelectedSavegame]"
        {tick(name + '_ready', on)}
    }}
    widget = {{ name = {name}_unready size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{none}]"
        {tick(name + '_unready', off)}
    }}'''


def adapt_window(source: str, session: str, check: bool = True) -> str:
    """Hoja al final de la raíz de la ventana de cargar de la partida (no de la vista compartida)."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    if check:
        SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing, '\n' + SHEET.window_widgets(session) + '\n' + ready_widgets())])


def keep_native_enabled(text: str) -> str:
    """Cargar conserva su condición nativa (Not(SaveGameItem.HasMissingDLCs)) junto a la cesión del Intro.

    El botón la tiene en el tipo button_primary del bloque «button_load_save», y el enabled de la cesión, insertado
    en ese bloque, la sustituiría: se vuelve a añadir en el contexto de la partida elegida, que es donde existe.
    """
    marker = '\nonclick = "[' + W + '.OnLoad]"'
    end = text.index(marker)
    start = text.rindex('enabled = "[', 0, end)
    guard = text[start + len('enabled = "['):end].rstrip().removesuffix(']"')
    return text[:start] + f'enabled = "[And({guard}, Not({ITEM}.HasMissingDLCs))]"' + text[end:]


def build(game, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Solo el HUD: la ventana comparte archivo con el menú y la compone pause_menu_sheet."""
    return main_tab_sheet.adapt_hud(hud, SHEET, session), {}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'items': 'Arriba/Abajo', 'open': 'Intro (elegir partida, alternar no válidas)',
                                              'confirm': 'Ctrl+Intro (cargar; el botón nativo cede Intro)',
                                              'close': 'Escape (nativo)'})
