"""Cargar partida desde el menú principal (vista mainmenu_load de frontend_load.gui, 0.8.1).

Pedido del jugador (14 de noviembre de 2026): «Cargar» y «Configuración» ya eran accesibles desde el menú de pausa, pero
en el menú principal su Intro estaba bloqueado. Esta es la misma hoja que pause_load_sheet (mismo recorrido, mismos textos
y el mismo protocolo AACPL1) sobre el contexto del menú principal, FrontEndLoadView:

- Intro elige la partida como el clic (no carga), alterna «mostrar no válidas»; **Ctrl+Intro carga** la elegida; Escape
  vuelve al menú principal (nativo). Borrar sigue sin tecla.
- El botón nativo «Cargar» es primario (Intro): se le cede con `enabled` mientras la hoja está viva. Su condición está en
  el tipo compartido widget_load_game; en la partida la sustituye el bloque de frontend_ingame_menu.gui, que no cambia.

Fuera de la partida no hay meta_info ni emisor de campaña (front_sheet): la raíz de la vista lleva la marca de apertura,
el aviso de acciones y su propio emisor. La marca se fija de tres maneras porque no se sabe si el juego crea la vista en
cada uso o la muestra y oculta: un estado al crearse, el `_show` (que la apaga y la vuelve a encender al terminar, para
que los ciclos de la hoja se reanuden con su propio `_show`) y el `_hide`.

Al volver, el menú principal sube la generación (la compañera cambia de ventana) y conserva el cursor en «Cargar»: el
botón Volver deja `aac_return_sub = 'load'` antes de su acción nativa.
"""
from __future__ import annotations

import campaign_sheets
from front_sheet import FrontSheet, transport
from gui_source import apply_edits, parse
import pause_load_sheet
from sheet_engine import Category
from shortcut_diagnostics import set_value

SPEC = campaign_sheets.spec('pause_load')
SOURCE = 'game/gui/frontend_load.gui'
OUTPUT = 'gui/frontend_load.gui'
ROOT = 'mainmenu_load'
W = 'FrontEndLoadView'
P = 'aac_fl_'
OPEN = P + 'open'
LIVE = f"GetVariableSystem.HasValue('{OPEN}', 'yes')"
READY = P + 'ready'
OUTBOX = 'aac_front_load_outbox'
ON_LOAD = f'{W}.OnLoadSavedGameButton'
ON_BACK = f'[{W}.OnBack]'
RETURN = 'aac_return_sub'
NATIVE_ENABLED = '[Not( SaveGameItem.HasMissingDLCs )]'
SEGMENTS, LOAD = pause_load_sheet.segments(W, ON_LOAD, READY)
CATEGORIES = (Category('load_window', "Localize('LOAD_GAME')", SEGMENTS, empty="'Cargar partida vacío.'"),)
SHEET = FrontSheet(
    shown=LIVE, prefix=P, root=W, focus='front_load', window=SPEC.window, protocol=SPEC.protocol, outbox=OUTBOX,
    root_widget='aac_front_load_sheet', identity="'load'", opened=LIVE, categories=CATEGORIES, tabs=(), fixed_count=1,
    notices=pause_load_sheet.NOTICES, confirm=(LOAD,), ceded=(f'[{ON_LOAD}]',))
MARKERS = (f'datamodel = "[{W}.GetSaveGames]"', f'onclick = "{ON_BACK}"', f'onclick = "[{ON_LOAD}]"',
           f'onclick = "[{W}.OnShowInvalidSavegames]"', f'datacontext = "[{W}.GetSelectedSavegame]"',
           f'enabled = "{NATIVE_ENABLED}"')


def lifecycle(root) -> list[tuple[int, int, str]]:
    """Marca de apertura en la creación, el _show y el _hide de la raíz; cada apertura empieza de nuevo."""
    reset = '\n'.join([*SHEET.reset(), set_value(READY, "''", 'on_start')])
    edits = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') == '_show':
            edits.append((state.closing, state.closing, '\n' + reset + '\n' + set_value(OPEN, "''", 'on_start') + '\n' +
                          set_value(OPEN, "'yes'") + '\n'))
        if state.kind == 'state' and state.get('name') == '_hide':
            edits.append((state.closing, state.closing, '\n' + set_value(OPEN, "''", 'on_start') + '\n'))
    if len(edits) != 2:
        raise ValueError(f'Ciclo de vida de {ROOT} no reconocido.')
    created = f'''
    state = {{ name = {P}create trigger_on_create = yes duration = 0.01
        {reset}
        {set_value(OPEN, "'yes'")}
    }}'''
    return [*edits, (root.closing, root.closing, created)]


def adapt(source: str, session: str) -> str:
    """Hoja, aviso, emisor y marcas en la raíz de la vista; cesión del Intro de «Cargar» y marca de retorno en «Volver»."""
    for marker in MARKERS:
        if source.count(marker) != 1:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    tree = parse(source)
    roots = [b for b in tree.children if b.get('name') == ROOT]
    if len(roots) != 1:
        raise ValueError(f'Vista nativa {ROOT} no reconocida.')
    root = roots[0]
    SHEET.check_shortcuts(tree)
    load = [b for b in tree.descendants() if b.get('name') == 'load_button' and b.kind == 'button_primary']
    back = [b for b in tree.descendants() if [p.value for p in b.properties if p.key == 'onclick'] == [ON_BACK]]
    if len(load) != 1 or load[0].get('enabled') != NATIVE_ENABLED or len(back) != 1:
        raise ValueError('Botones nativos de cargar o volver no reconocidos.')
    enabled = next(p for p in load[0].properties if p.key == 'enabled')
    click = next(p for p in back[0].properties if p.key == 'onclick')
    widgets = '\n'.join((SHEET.window_widgets(session), SHEET.hud_widgets(session),
                         pause_load_sheet.ready_widgets(W, READY, 'aac_front_load', LIVE), transport(P, LIVE, OUTBOX)))
    return apply_edits(source, [
        *lifecycle(root), (root.closing, root.closing, '\n' + widgets + '\n'),
        (enabled.start, enabled.end, f'enabled = "[And(Not( SaveGameItem.HasMissingDLCs ), {SHEET.ceded_guard()})]"'),
        (click.start, click.start, set_value(RETURN, "'load'", 'onclick') + '\n')])


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol=SPEC.protocol, surface=SPEC.window, source=SOURCE, root=ROOT, open='Intro en Cargar (o la tecla 2)',
                shortcuts={'items': 'Arriba/Abajo', 'open': 'Intro (elegir partida, alternar no válidas)',
                           'confirm': 'Ctrl+Intro (cargar; el botón nativo cede Intro)', 'close': 'Escape (nativo, vuelve al menú)'})
