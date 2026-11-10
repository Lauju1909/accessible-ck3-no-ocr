"""Ventana de un combate (combat_window, window_combat.gui) con el motor de hojas (0.8.0, AACBT1).

Se abre al seleccionar un ejército que está luchando (barra lateral, Ctrl+Mayús+Q). Fase 2 de
docs/diseno-vista-ejercito-2026-11-10.md: **solo lectura**, con «Ir allí» y «Cerrar» con Intro. Orden de la captura:
cabecera, bando izquierdo, bando derecho, tiradas y ventaja, persecución, terreno, hombres de armas y campeones.

Sonda de la fase 1 (docs/sonda-ejercito-2026-11-10.md, sesión e75ce1fe): la vista se llama `combat`, no cambia el modo de la
interfaz, no activa clases de ventana y un Escape la cierra. Al terminar la batalla CK3 la sustituye por la del ejército.
La raíz no tiene datacontext: cada dato cuelga de CombatWindow y los del comandante solo se leen con su datacontext y «lazy».

Pendiente (decisión del jugador, combate en vivo): anunciar solo los cambios de fase y el final. Esta primera entrega no
anuncia nada por su cuenta: el resto se lee al recorrer la hoja.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import fixed, num, truncated
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('combat')
SOURCE = 'game/gui/window_combat.gui'
ROOT = 'combat_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'CombatWindow'
LEFT, RIGHT = f'{W}.GetLeftCombatSide', f'{W}.GetRightCombatSide'
NAME = f'{W}.GetName'
PURSUIT = f'{W}.IsCombatInPursuitPhase'


def side_label(side: str, left: bool) -> str:
    """«atacante» o «defensor» del bando; en el izquierdo lo da IsAttackerOnLeftSide."""
    attacker = f'{W}.IsAttackerOnLeftSide' if left else f'Not({W}.IsAttackerOnLeftSide)'
    return f"Select_CString({attacker}, 'atacante', 'defensor')"


def side_scalars(name: str, side: str, commander: str, knights: str, count: str, left: bool) -> tuple[Scalar, ...]:
    who = f'{W}.Get{side}SideCommander'
    tip = f'{W}.Get{side}SideCommanderTooltip'
    combat_side = f'{W}.Get{side}CombatSide'
    # «tuyo(s)», «del aliado», «del enemigo» o «su(s)», como en los tooltips de soldados de la ventana (COW_TT_SOLDIERS_*).
    relation = f'{W}.Get{side}SideRelation'
    # En la persecución, el bando que huye solo muestra su total de soldados (fled_icon).
    fled = f'And({PURSUIT}, Not({combat_side}.IsStillFighting))'
    # Sesión b46f2571: el bando que lucha muestra solo sus soldados en combate (el total de la composición no coincide:
    # «3064 soldados, 3102 luchando») y «Persiguiendo»/«En retirada» solo existen en la persecución (fuera de ella los dos
    # bandos decían «Persiguiendo»).
    fighting = join([truncated(f'{combat_side}.GetCurrentFightingMen'), "' luchando, '",
                     truncated(f'{combat_side}.GetSoftCasualties'), "' en desbandada'"])
    total = join([f'{combat_side}.GetComposition.GetSoldierCountString', "' soldados'"])
    chase = f"Select_CString({PURSUIT}, Concatenate('. ', {combat_side}.GetPursuingRetreatingLabel), '')"
    return (
        Scalar(f'{name}_commander', join([f"'{commander} '", relation, "', '", side_label(combat_side, left), "'. Comandante: '",
                                          'Character.GetNameNoTooltip',
                                          "Select_CString(ObjectsEqual(Character.Self, GetPlayer), ' (tú)', '')",
                                          "', ventaja '", num('Character.GetCommanderAdvantage')]),
               f'{who}.IsValid', detail=tip, person=who, lazy=True, context=who),
        Scalar(f'{name}_no_commander', join([f"'{commander} '", relation, "', '", side_label(combat_side, left),
                                             "'. Sin comandante'"]),
               f'Not({who}.IsValid)', detail=tip),
        Scalar(f'{name}_banner', join(["'Estandarte: '", f'{W}.Get{side}SideMainParticipant.GetNameNoTooltip']),
               detail=f'{W}.Get{side}SideRealmFlagTooltip'),
        Scalar(f'{name}_men', join([f"'{commander}: '", f"Select_CString({fled}, {total}, {fighting})", chase]),
               detail=f'{combat_side}.GetComposition.GetArmyCompositionTooltip'),
        Scalar(f'{name}_knights', join([f"'{commander}, campeones: '", num(count)]),
               f'GreaterThan_int32({count}, \'(int32)0\')', detail=knights),
        Scalar(f'{name}_no_knights', join([f"'{commander}: sin campeones'"]), f'Not(GreaterThan_int32({count}, \'(int32)0\'))'),
    )


def maa_text(item: str = 'CombatMaaItem') -> str:
    stat = lambda key: truncated(f"{item}.GetStat( '{key}' )")
    return join([f'{item}.GetMenAtArmsType.GetNameNoTooltip', "': '", num(f'{item}.GetCurrentStrength'), "' de '",
                 num(f'{item}.GetMaxStrength'), "', regimientos '", num(f'{item}.GetRegimentCount'),
                 "', daño '", stat('damage'), "', dureza '", stat('toughness'), "', persecución '", stat('pursuit'),
                 "', pantalla '", stat('screen')])


# El resultado solo se ve en la persecución (combat_result): fuera de ella la etiqueta no se lee.
RESULT = f"Select_CString({PURSUIT}, Concatenate({W}.GetWonLostLabel, '. '), '')"
TITLE = join([RESULT, NAME, f"Select_CString({PURSUIT}, '. Fase: persecución', '. Fase: batalla')"])
ADVANTAGE = join(["'Ventaja: '", fixed(f'{W}.GetAdvantage'), "'. Tiradas: '", num(f'{W}.GetLeftRoll'), "' contra '",
                  num(f'{W}.GetRightRoll')])
TERRAIN = join(["'Terreno: '", f'{W}.GetCombat.GetProvince.GetTerrain.GetName'])

CATEGORIES = (
    Category('combat', NAME, (
        Scalar('title', TITLE, detail=f'{W}.GetCurrentPhaseTooltip'),
        *side_scalars('left', 'Left', 'Bando izquierdo', f'{W}.GetLeftKnightBreakdown', f'{W}.GetLeftKnightCount', True),
        *side_scalars('right', 'Right', 'Bando derecho', f'{W}.GetRightKnightBreakdown', f'{W}.GetRightKnightCount', False),
        Scalar('advantage', ADVANTAGE, f'Not({PURSUIT})', detail=f'{W}.GetAdvantageDescription'),
        Scalar('terrain', TERRAIN),
        Rows('left_maa', f'{W}.GetLeftSideMaaTypes', join(["'Hombres de armas del bando izquierdo, '", maa_text()]),
             context=LEFT),
        Rows('right_maa', f'{W}.GetRightSideMaaTypes', join(["'Hombres de armas del bando derecho, '", maa_text()]),
             context=RIGHT),
        Scalar('goto', "'Ir allí'", action=Act(f'{W}.GoToProvince', said="'Mapa en el combate'", reread=False)),
        Scalar('close', "'Cerrar: Escape'", action=Act(f'{W}.CloseAndDeselect', reread=False)),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_combat_sheet', identity=NAME,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "[{W}.GoToProvince]"', f'onclick = "[{W}.CloseAndDeselect]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'goto': 'Intro sobre «Ir allí»', 'close': 'Escape (nativo) o Intro sobre «Cerrar»'})
