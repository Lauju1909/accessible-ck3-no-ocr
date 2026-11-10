"""Ventana de un ejército (army_window, window_army.gui) con el motor de hojas (0.8.0, AACAR1).

Se abre al seleccionar un ejército que no está en batalla (Intro en la barra lateral, Ctrl+Mayús+Q). Fase 2 de
docs/diseno-vista-ejercito-2026-11-10.md: **solo lectura**. Orden de la ventana: cabecera, botín, desgaste, suministros,
comandante, soldados y calidad, tropas contratadas y especiales, tropas, caballeros aclamados, estado, ejército automático
y ejército seguido. Mayús+V lee el tooltip del elemento.

Sonda de la fase 1 (docs/sonda-ejercito-2026-11-10.md, sesión e75ce1fe): la ventana no cambia el modo de la interfaz, no
activa ninguna clase de ventana y un Escape la cierra. Se abre con IsGameViewOpen('army').

Teclas nativas (decisión del jugador, 10 de noviembre de 2026): J (disolver) se cede mientras la hoja tiene el foco, porque la
hoja aún no tiene acciones; G, F, Alt+F y Alt+R actúan y se anuncian; B y N cambian de ejército y la hoja lee la cabecera
nueva. H (detener) sigue nativa: su botón de la fila de estado se anuncia, el de varias selecciones no (dos controles con
el mismo onclick).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num, truncated, whole
from sheet_engine import Category, NativeKey, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('army')
SOURCE = 'game/gui/window_army.gui'
ROOT = 'army_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'ArmyWindow'
A = 'Army'
COMPOSITION = f'{A}.GetComposition'
NAME = f'{A}.GetNameNoTooltip'
# Con el comandante nulo los getters del personaje salen vacíos (Select_CString no cortocircuita), pero ninguna acción
# se llama sobre él: la hoja solo lo lee con su datacontext y «lazy».
COMMANDER = f'{A}.GetCommander'
STATUS = f'{W}.GetUnitItem.GetStatusDescription'
AUTOMATIC = f'{A}.IsControlledByCompanionAI'
LOOT_CAP = f'{A}.GetLootCap'

TITLE = join(["'Ejército. '", NAME, "'. '", f'{COMPOSITION}.GetSoldierCountString', "' soldados. '", STATUS])
# Revisión de 0.8.0: el |0 del juego trunca (lección de 0.7.13) y el desgaste es una fracción (|%0: 0,05 se ve 5%).
RAID_LOOT = join(["'Botín: '", truncated(f'{A}.GetRaidLoot'), "' de '", truncated(LOOT_CAP)])
BARTER_LOOT = join(["'Botín de trueque: '", truncated(f'{A}.GetBarterLoot'), "' de '", truncated(LOOT_CAP)])
ATTRITION_RATE = f'{A}.GetArmyAttritionPercentage'
ATTRITION_PERCENT = join([whole(f"Multiply_CFixedPoint({ATTRITION_RATE}, '(CFixedPoint)100')"), "'%'"])
ATTRITION = join(["'Desgaste: '", ATTRITION_PERCENT])
# ARMY_ATTRITION_TT lleva contexto: se monta con sus mismos getters.
ATTRITION_DETAIL = join(["'Desgaste mensual: '", ATTRITION_PERCENT, "', soldados al mes: '", num(f'{A}.GetArmyAttrition'),
                         "'. '", f'{A}.GetArmyAttritionBreakdownPercentage',
                         f"Select_CString(EqualTo_CFixedPoint({ATTRITION_RATE}, '(CFixedPoint)0'), 'Sin desgaste', '')"])
# El icono de tendencia no dice el sentido: lo da el cambio de suministros (sin subida, se ve bajando).
SUPPLY_TREND = (f"Select_CString({W}.ShowSupplyTrend, Select_CString(GreaterThan_int32({A}.GetTruncatedSupplyChange, "
                f"'(int32)0'), ', subiendo', ', bajando'), '')")
SUPPLY = join(["'Suministros: '", num(f'{W}.GetCurrentSupply'), "' de '", num(f'{W}.GetFullSupplyCapacity'), SUPPLY_TREND])
# GetArmyQualityName ya dice «Calidad decente». El máximo solo se ve con el ejército incompleto (soldiers_max de la ventana).
INCOMPLETE = f'NotEqualTo_int32({W}.GetCurrentNumberOfSoldiers, {W}.GetMaxNumberOfSoldiers)'
SOLDIERS = join(["'Soldados: '", f'{COMPOSITION}.GetSoldierCountString', "', '",
                 f'{COMPOSITION}.GetArmyQualityName',
                 f"Select_CString({INCOMPLETE}, Concatenate(', de ', {num(f'{W}.GetMaxNumberOfSoldiers')}), '')"])
SPECIAL = f"Select_CString({A}.HasEventTroops, 'Tropas especiales', '')"
ACCLAIMED = join(["'Caballeros aclamados: '", num(f'{A}.GetNumAcclaimedKnights')])
# El ejército seguido puede faltar: se lee solo dentro de su datacontext (donde «Army» es él) y con «lazy».
FOLLOWED = f'{W}.GetAttachedToArmy'
ATTACHED = join(["'Siguiendo a '", 'Army.GetNameNoTooltip'])
ORDER = join(["'Ejércitos automáticos: no puedes dar órdenes. '", f'{A}.GetAIOrderDesc'])
COMMANDER_TEXT = join([
    "'Comandante: '", 'Character.GetNameNoTooltip',
    "Select_CString(ObjectsEqual(Character.Self, GetPlayer), ' (tú)', '')",
    "', ventaja '", num('Character.GetCommanderAdvantage'),
    f"Select_CString({A}.CommanderIsOwner, ', comandado por el gobernante', '')"])
# Sesión b46f2571: el nombre de la fila de caballeros es «Campeones: TOTAL»; se lee el plural de su cultura.
TROOP_NAME = f"Select_CString(TroopItem.IsKnight, {A}.GetOwner.Custom('KnightCulturePluralNoTooltip'), TroopItem.GetName)"
TROOP = join([TROOP_NAME, "': '", num('TroopItem.GetCount')])

CATEGORIES = (
    Category('army', NAME, (
        Scalar('title', TITLE, detail=f'{A}.GetMovementInfoForTooltip'),
        Scalar('raid_loot', RAID_LOOT, f'{A}.IsRaidArmy'),
        Scalar('barter_loot', BARTER_LOOT, f'{A}.IsBarterArmy'),
        Scalar('attrition', ATTRITION, detail=ATTRITION_DETAIL),
        Scalar('supply', SUPPLY, detail=f'{A}.GetSupplyStateTooltip'),
        Scalar('commander', COMMANDER_TEXT, f'{COMMANDER}.IsValid', detail='Character.GetCommanderAdvantageDesc',
               person=COMMANDER, lazy=True, context=COMMANDER),
        Scalar('no_commander', "'Sin comandante'", f'Not({COMMANDER}.IsValid)'),
        Scalar('soldiers', SOLDIERS, detail=f'{W}.GetArmyCompositionString'),
        Scalar('special', SPECIAL, f'{A}.HasEventTroops', detail=f'{W}.BuildEventTroopList'),
        # ARMY_VIEW_TROOP_TT: su función, con el ejército de la raíz.
        Rows('troops', f'{W}.GetTroopItems', TROOP, f'TroopItem.BuildTroopItemTooltip( {A}.Self )', context='TroopItem'),
        Scalar('acclaimed', ACCLAIMED, f'{A}.HasAcclaimedKnights', detail=f'{A}.BuildAcclaimedKnightsBreakdown'),
        Scalar('status', STATUS, detail=f'{A}.GetMovementInfoForTooltip'),
        Scalar('automatic', ORDER, AUTOMATIC),
        Scalar('attached', ATTACHED, f'{W}.IsAttachedToAnyUnit', detail=f'{W}.BuildDetachFromUnitTooltip',
               lazy=True, context=FOLLOWED),
    )),
)
# Intro y Alt+C solo chocan en attach_to_army_window (select_button, button_primary); es otra ventana del archivo.
NATIVE_KEYS = (
    NativeKey('merge', 'army_merge', f'[{W}.MergeSelected]', "'Fusionar ejércitos'"),
    NativeKey('split_half', 'army_split_half', f'[{W}.SplitHalfSelected]', "'Dividir el ejército por la mitad'"),
    NativeKey('create', 'army_create_new', f'[{W}.ToggleSplitArmyWindow]', "'Crear un ejército nuevo'"),
    NativeKey('split_siege', 'army_split_for_siege', f'[{W}.SplitSelectedForSiege]', "'Separar tropas para el asedio'"),
    NativeKey('halt', 'army_halt', '[PostCommand( Army.GetOrders.GetHalt )]', "'Detener el ejército'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_army_sheet', identity=NAME,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, native_keys=NATIVE_KEYS,
    foreign_roots=('army_reorganization_window', 'attach_to_army_window'),
    ceded=(f'[{W}.DisbandSelected]',))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = [{W}.DisbandSelected]', f'onclick = "[{W}.MergeSelected]"',
           'onclick = "[ArmyWindow.GoToPreviousArmy]"', 'onclick = "[ArmyWindow.GoToNextArmy]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'previous_next': 'B y N (nativas): ejército anterior y siguiente',
                                              'disband': 'J cedida: la hoja aún no tiene acciones'})
