"""Barra lateral (outliner, hud_outliner.gui) con el motor de hojas (0.3.8).

El juego la muestra siempre (Q la oculta o la muestra) salvo con una ventana
derecha abierta (F2…F8). Decisiones del jugador (12 de octubre de 2026):
**Ctrl+Mayús+Q** la enfoca y, si está oculta, primero la muestra; Mayús+Q (ducados
de iure), Ctrl+Q (gobiernos) y Alt+Q (fijar) siguen siendo del juego; textos
fieles («Jugadores fijados», aunque son personajes). Escape o Ctrl+Mayús+Q
devuelven el foco a Campaña sin ocultarla.

Cada grupo nativo es una categoría (Re Pág/Av Pág) que empieza por su cabecera
(«Ejércitos (3)»; Intro amplía o contrae, como el clic: Outliner.ToggleCategory);
con el grupo ampliado, sus filas. Intro hace lo que el clic de la fila: ficha F1
del personaje, seleccionar el ejército, vista de la posesión, ventana del título;
Mayús+Intro sobre un personaje abre su menú de interacciones y Ctrl+Intro lo quita
de la barra. Los grupos de posesiones y títulos fijados solo aparecen con algo
fijado; el de la residencia, con residencia; el de jugadores, solo en multijugador
(el mod no actúa en multijugador).

Sonda de la sesión 438c4dd5: la barra no activa ninguna clase de ventana; los
_show/_hide de su raíz siguen Q (la marca del contenido no se fija al cargar);
Ctrl+1…4 en F1 no pliegan sus grupos.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from campaign_sheets import FREE_FOCUS, OUTLINER_DRAWN
from gui_expr import ACTIVE, balance, num, signed, tick, years
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options, window_output
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('outliner')
SOURCE = 'game/gui/hud_outliner.gui'
ROOT = 'outliner_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
OPEN = 'aac_ol_open'
SHOWN_FLAG = 'aac_ol_shown'
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def shown(category: str) -> str:
    return f"Outliner.IsCategoryShown('{category}')"


def header(key: str, category: str, label: str) -> Scalar:
    """«Ejércitos (3)» o «Ejércitos (3), contraído»; Intro amplía o contrae el grupo, como su cabecera."""
    text = join([label, "' ('", num(f"Outliner.GetCategoryItemsCount('{category}')"), "')'",
                 optional(f'Not({shown(category)})', "', contraído'")])
    return Scalar(f'{key}_header', text, action=f"Outliner.ToggleCategory('{category}')")


# --- personajes fijados ---
UNPIN = Act('Character.ToggleCharacterPinned', said=join(["'Quitado de la barra lateral: '", 'Character.GetUINameNoTooltip']))
PINNED_TEXT = join([
    'Character.GetUINameNoTooltip', "', '", years('Character.GetAge'),
    optional('Character.IsDeadAndValid', "Select_CString(Character.IsFemale, ', muerta', ', muerto')"),
    optional('Character.IsAlive', join(["', opinión '", signed('Character.GetOpinionOf(GetPlayer)')])),
    optional('Character.IsAtWar', "', en guerra'"),
    optional("Not(EqualTo_string(Character.GetRelationToString(GetPlayer), ''))",
             join(["', '", 'Character.GetRelationToString(GetPlayer)'])),
    optional('Character.HasLandedTitles', join(["', fuerza militar '", 'Character.GetMilitaryStrengthText']))])
# --- ejércitos ---
COMMANDER = 'Army.GetCommander'
ARMY_TEXT = join([
    'Army.GetNameNoTooltip', "', soldados: '", 'Army.GetSoldierCountString',
    f"Select_CString({COMMANDER}.IsValid, Concatenate(', comandante: ', {COMMANDER}.GetUINameNoTooltip), ', sin comandante')",
    optional('Army.IsArmySufferingFromAttrition', "', sufre desgaste'"),
    optional("Not(EqualTo_string(UnitItem.GetStatusDescription, ''))", join(["'. '", 'UnitItem.GetStatusDescription'])),
    optional("Not(EqualTo_string(UnitItem.GetOutlinerWarning, ''))", join(["'. '", 'UnitItem.GetOutlinerWarning']))])
SELECT_ARMY = Act('UnitItem.SelectAndPanUnit', said="'Ejército seleccionado. Su ventana aún no se lee.'")
# --- posesiones (OutlinerHoldingItem, como el contexto de su fila nativa) ---
PROVINCE = 'OutlinerHoldingItem.GetTitle.GetProvince'
HOLDING = f'{PROVINCE}.GetHolding'
HOLDING_TEXT = join([
    f'{PROVINCE}.GetNameNoTooltip',
    optional(f'{PROVINCE}.HasSiege', "', asediada'"),
    optional(f'{PROVINCE}.HasActiveRaid', "', saqueada'"),
    optional(f'{HOLDING}.IsConstructionInProgress', "', en construcción'"),
    # HOLDING_TAX_VALUE y HOLDING_LEVY_SIZE, sin construcción y sin ser nómada (como la fila nativa).
    optional(f'And(Not({HOLDING}.IsConstructionInProgress), Not(IsNomad(GetPlayer)))',
             join(["', impuestos '", balance(f'{HOLDING}.GetIncome'), "', levas '", num(f'{HOLDING}.GetMaxLevySize')]))])
# El edificio en construcción no se nombra: sin construcción, GetConstructionBuilding no es
# válido y Select_CString no cortocircuita (errores de script al pulsar Mayús+V).
HOLDING_DETAIL = 'OutlinerHoldingItem.GetTitle.GetNameNoTooltip'
OPEN_HOLDING = Act('OutlinerHoldingItem.OnClick', reread=False)
# --- residencia ---
DOMICILE = 'GetPlayer.GetDomicile'
# --- títulos fijados ---
TITLE_TEXT = join(['Title.GetNameNoTierNoTooltip',
                   optional('Title.HasHolder', join(["', titular: '", 'Title.GetHolder.GetUINameNoTooltip']))])
OPEN_TITLE = Act('DefaultOnCoatOfArmsClick(Title.GetID)', reread=False)


def has(category: str) -> str:
    return f"GreaterThan_int32(Outliner.GetCategoryItemsCount('{category}'), '(int32)0')"


CATEGORIES = (
    Category('pinned', "Localize('OUTLINER_PINNED_CHARACTERS')", (
        header('pinned', 'pinned_character', "Localize('OUTLINER_PINNED_CHARACTERS')"),
        Scalar('pinned_none', "Localize('OUTLINER_NO_PINNED_CHARACTERS')",
               f"And({shown('pinned_character')}, IsDataModelEmpty(Outliner.GetPinnedCharacters))"),
        Rows('pinned_rows', 'Outliner.GetPinnedCharacters', PINNED_TEXT, 'Character.GetRelationToStringExtended(GetPlayer)',
             person=True, available=shown('pinned_character'), ctrl=(UNPIN,)),
    )),
    Category('armies', "Localize('OUTLINER_ARMIES')", (
        header('armies', 'unit', "Localize('OUTLINER_ARMIES')"),
        Scalar('armies_none', "Localize('OUTLINER_NO_ARMIES')", f"And({shown('unit')}, IsDataModelEmpty(Outliner.GetUnitItems))"),
        Rows('army_rows', 'Outliner.GetUnitItems', ARMY_TEXT, 'Army.GetArmyStatusTooltip', 'UnitItem.GetArmy',
             action=SELECT_ARMY, available=shown('unit')),
    )),
    Category('holdings', "Localize('OUTLINER_HOLDINGS')", (
        header('holdings', 'holding', "Localize('OUTLINER_HOLDINGS')"),
        Rows('holding_rows', 'Outliner.GetHoldingItems', HOLDING_TEXT, HOLDING_DETAIL, action=OPEN_HOLDING,
             available=shown('holding')),
    )),
    # La etiqueta de la categoría se evalúa al cambiar de categoría aunque no haya residencia
    # (And y Select_CString no cortocircuitan): fija. El nombre del tipo va en la cabecera,
    # que solo se evalúa con el cursor encima.
    Category('domicile', "'Residencia'", (
        header('domicile', 'domicile', f'{DOMICILE}.GetType.GetNameNoTooltip'),
        Scalar('domicile_level', join([f'{DOMICILE}.GetMainLevelText',
                                       optional(f'{DOMICILE}.IsConstructing',
                                                join(["'. '", f'{DOMICILE}.GetConstructionStatusText']))]),
               shown('domicile'), action=Act(f"ToggleGameViewData('domicile', {DOMICILE}.Self)", reread=False)),
    ), available=f'{DOMICILE}.IsValid'),
    Category('pinned_holdings', "Localize('OUTLINER_PINNED_HOLDINGS')", (
        header('pinned_holdings', 'pinned_holdings', "Localize('OUTLINER_PINNED_HOLDINGS')"),
        Rows('pinned_holding_rows', 'Outliner.GetPinnedProvinces', HOLDING_TEXT, HOLDING_DETAIL, action=OPEN_HOLDING,
             available=shown('pinned_holdings')),
    ), available=has('pinned_holdings')),
    Category('pinned_titles', "Localize('OUTLINER_PINNED_TITLES')", (
        header('pinned_titles', 'pinned_titles', "Localize('OUTLINER_PINNED_TITLES')"),
        Rows('pinned_title_rows', 'Outliner.GetPinnedTitles', TITLE_TEXT, action=OPEN_TITLE, available=shown('pinned_titles')),
    ), available=has('pinned_titles')),
)


class OutlinerSheet(Sheet):
    def extra_keys(self) -> str:
        # Escape y Ctrl+Mayús+Q devuelven el foco a Campaña; la barra sigue visible.
        close = [(OPEN, "''")]
        return (self.button(f'{self.p}close', 'close_window', self.live, close) +
                self.button(f'{self.p}close_q', '_ctrl_shift_q', f'And({self.live}, {CTRL_SHIFT})', close))


SHEET = OutlinerSheet(
    **sheet_options(SPEC), root='Outliner', root_widget='aac_outliner_sheet', identity="'outliner'",
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES)
VARIABLES = SHEET.variables() + (SHOWN_FLAG,)
MARKERS = ("onclick = \"[Outliner.ToggleCategory('pinned_character')]\"", 'datamodel = "[Outliner.GetPinnedCharacters]"',
           'datamodel = "[Outliner.GetUnitItems]"', 'onclick = "[UnitItem.SelectAndPanUnit]"',
           'datamodel = "[Outliner.GetHoldingItems]"', 'onclick = "[OutlinerHoldingItem.OnClick]"',
           'datamodel = "[Outliner.GetPinnedProvinces]"', 'datamodel = "[Outliner.GetPinnedTitles]"',
           'onclick = "[DefaultOnCoatOfArmsClick(Title.GetID)]"', 'onclick = "[Character.ToggleCharacterPinned]"',
           "onclick = \"[ToggleGameViewData( 'domicile', Domicile.Self )]\"", 'text = "[Domicile.GetMainLevelText]"')


def adapt_window(source: str, session: str) -> str:
    """Marca de los _show/_hide de la raíz (aac_ol_shown) y hoja al final de la raíz."""
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session,
                                     main_tab_sheet.lifecycle(source, ROOT, SHOWN_FLAG))


def opener() -> str:
    """En el HUD: Ctrl+Mayús+Q con Campaña enfoca la barra (la muestra antes si Q la ocultó).

    Con la barra oculta por Q, ToggleGameView la muestra y la apertura espera («wait») a
    que se dibuje. Con una ventana derecha (F2…F8) no se dibuja: no hace nada. Si deja de
    dibujarse (Q, una ventana derecha), el vigilante cierra la hoja.
    """
    keys = f'And({ACTIVE}, And({CTRL_SHIFT}, {FREE_FOCUS}))'
    hidden = f"And(Not(GetVariableSystem.HasValue('{SHOWN_FLAG}', 'yes')), Not(IsRightWindowOpen))"
    state = get(OPEN)
    watch = set_value(OPEN, f"Select_CString(And(GetVariableSystem.HasValue('{OPEN}', 'wait'), {OUTLINER_DRAWN}), 'yes', "
                            f"Select_CString(And(GetVariableSystem.HasValue('{OPEN}', 'yes'), Not({OUTLINER_DRAWN})), '', {state}))")
    return f'''button = {{ name = aac_ol_focus size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_q enabled = "[And({keys}, {OUTLINER_DRAWN})]"
        {set_value(OPEN, "'yes'", 'onclick')}
    }}
    button = {{ name = aac_ol_show size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_q enabled = "[And({keys}, {hidden})]"
        {set_value(OPEN, "'wait'", 'onclick')}
        onclick = "[ToggleGameView('outliner')]"
    }}
    widget = {{ name = aac_ol_drawn size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_ol_drawn', watch, '0.15')}
    }}'''


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + SHEET.hud_widgets(session) + '\n' + opener())])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Ctrl+Mayús+Q (la muestra si estaba oculta)',
                                              'activate': 'Intro (cabecera: ampliar o contraer; fila: como el clic)',
                                              'menu': 'Mayús+Intro sobre un personaje (menú de interacciones)',
                                              'unpin': 'Ctrl+Intro sobre un personaje fijado',
                                              'close': 'Escape o Ctrl+Mayús+Q (vuelve a Campaña)'})
