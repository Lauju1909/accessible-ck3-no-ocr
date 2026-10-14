"""Lista de guerras del jugador (0.4.1): menú propio con Ctrl+Mayús+W (AACWL1).

Decisión del jugador (14 de octubre de 2026): la forma más completa de llegar a Ver guerra.
Alt+W (war_view) es del juego y está en cada estandarte de guerra del HUD
(button_war_banner): con varias guerras abre una sola. Ctrl+Mayús+W, con Campaña,
abre la lista de esos estandartes (InGameBottomBar.GetWarItems), con el nombre de cada
guerra, si es la de tu señor (estandarte war_icon_liege) y si puedes imponer tus
exigencias (el brillo animation_sonar). Mayús+V: el tooltip del estandarte. Intro hace
lo que su clic (WarItem.OnClick): abre Ver guerra encima; al cerrarla se vuelve a la
lista. Escape o Ctrl+Mayús+W devuelven el foco a Campaña.

El contexto InGameBottomBar solo existe en la raíz bottom_bar de hud.gui (las raíces de
hud.gui se instancian con su propio contexto, como los avisos de 0.3.10): la tecla, el
latido y la hoja van al final de esa raíz; el vigilante y la toma del foco, en meta_info.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from campaign_sheets import FREE_FOCUS
from gui_expr import ACTIVE, tick
from gui_source import apply_edits, parse
from interaction_parts import optional
from sheet_engine import Act, Category, Rows, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('wars')
P = SPEC.prefix                       # 'aac_wl_'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'
ON = f'{P}on'                         # lista pedida (Ctrl+Mayús+W); el latido de bottom_bar la mantiene abierta
EPOCH = f'{P}epoch'                   # cambia en cada apertura: hoja nueva
ROOT = 'bottom_bar'
ITEM = 'WarItem'
TEXT = join([f'{ITEM}.GetWar.GetName', optional(f'Not({ITEM}.IsPlayerParticipant)', "', guerra de tu señor'"),
             optional(f'{ITEM}.CanEnforceVictory', "', puedes imponer tus exigencias'")])
CATEGORIES = (
    Category('wars', "Localize('game_concept_wars')", (
        Rows('war_rows', 'InGameBottomBar.GetWarItems', TEXT, f'{ITEM}.GetTooltip',
             action=Act(f'{ITEM}.OnClick', reread=False)),
    ), empty="'No estás en ninguna guerra.'"),
)
REQUESTED = f"GetVariableSystem.HasValue('{ON}', 'yes')"


class WarsSheet(Sheet):
    def extra_keys(self) -> str:
        # Escape y Ctrl+Mayús+W cierran la lista y devuelven el foco a Campaña.
        close = [(ON, "''"), (self.v('open'), "''")]
        return (self.button(f'{P}close', 'close_window', self.live, close) +
                self.button(f'{P}toggle', '_ctrl_shift_w', f'And({self.live}, {CTRL_SHIFT})', close))


# bottom_bar tiene un botón primario (Intro y Alt+C): patrocinar una inspiración. Cede mientras la
# lista, otra hoja o un evento tienen el foco.
SPONSOR = "[Character.OpenPlayerInteraction( 'fund_inspiration_interaction' )]"
SHEET = WarsSheet(
    **sheet_options(SPEC), root='InGameBottomBar', root_widget='aac_wars_sheet', identity=get(EPOCH),
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, valid=REQUESTED, ceded=(SPONSOR,))
SEEN = main_tab_sheet.seen(SHEET)
VARIABLES = SHEET.variables() + (SEEN, ON, EPOCH)
MARKERS = ('name = "regular_wars"', 'datamodel = "[InGameBottomBar.GetWarItems]"', 'button_war_banner = {}',
           'type button_war_banner = button_normal {', 'onclick = "[WarItem.OnClick]"', 'shortcut = war_view')


def window_widgets(session: str) -> str:
    """Al final de bottom_bar: tecla de apertura con Campaña, latido mientras está pedida y la hoja."""
    rolled = f"Select_CString(EqualTo_string({get(EPOCH)}, '{'e' * 64}'), 'e', Concatenate({get(EPOCH)}, 'e'))"
    opening = '\n'.join((set_value(EPOCH, rolled, 'onclick'), set_value(ON, "'yes'", 'onclick')))
    # Run 81c11cf2: al cargar cada partida la lista tomó el foco un instante («foco=wars»): el latido
    # corre una vez al crearse bottom_bar aunque no sea visible. Solo marca con la lista pedida.
    requested = f"Select_CString({REQUESTED}, 'yes', '')"
    beat = set_value(SHEET.v('open'), requested) + '\n' + set_value(SEEN, requested)
    return f'''widget = {{ name = aac_wars_menu size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        button = {{ name = {P}open_key size = {{ 1 1 }} alpha = 0
            shortcut = _ctrl_shift_w enabled = "[And({ACTIVE}, And(Not(IsPauseMenuShown), And({CTRL_SHIFT}, And({FREE_FOCUS}, Not({REQUESTED})))))]"
            {opening}
        }}
        widget = {{ name = {P}beat size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{REQUESTED}]"
            {tick(P + 'beat', beat)}
        }}
    }}
    {SHEET.window_widgets(session)}'''


def adapt_hud(source: str, session: str) -> str:
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de hud.gui no reconocida: {marker}')
    tree = parse(source)
    if any(p.key == 'shortcut' and p.value.strip('"') == '_ctrl_shift_w' for b in tree.descendants() for p in b.properties):
        raise ValueError('Ctrl+Mayús+W ya tiene un receptor en hud.gui.')
    meta = next(b for b in tree.children if b.get('name') == 'meta_info')
    bar = [b for b in tree.children if b.get('name') == ROOT]
    if len(bar) != 1:
        raise ValueError('Raíz bottom_bar de hud.gui no reconocida.')
    return apply_edits(source, [
        (meta.closing, meta.closing, '\n' + main_tab_sheet.watch(SHEET, fresh=True) + '\n' + SHEET.hud_widgets(session)),
        (bar[0].closing, bar[0].closing, '\n' + window_widgets(session))])


def audit(hud: str, game: Path, bindings: dict[str, str]) -> list[str]:
    """Receptores nativos de bottom_bar que comparten tecla con la lista (como window_output en una ventana)."""
    bar = next(b for b in parse(hud).children if b.get('name') == ROOT)
    return SHEET.audit(hud[bar.opening:bar.closing + 1], game / 'game/gui', bindings)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """La ventana es la raíz bottom_bar del HUD: aquí solo se adapta hud.gui, auditado y con lo cedido."""
    problems = audit(hud, game, bindings)
    if problems:
        raise ValueError(f'Atajos nativos sin declarar en bottom_bar: {problems}')
    return SHEET.announce_native(adapt_hud(hud, session), game / 'game/gui', bindings), {}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Mayús+W con Campaña', 'activate': 'Intro (abre Ver guerra, como el clic del estandarte)',
        'close': 'Escape o Ctrl+Mayús+W'})
