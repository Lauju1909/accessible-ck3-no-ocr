"""Ejército (F3, military_view) navegable con el motor común de hojas (0.3.5, solo lectura).

Zona fija «Resumen»: soldados, levas, caballeros, hombres de armas,
mantenimiento y refuerzo (tarjetas y pie nativos) y la fila «Reclutar ejércitos».
0.4.4 (decisión del jugador del 15 de octubre de 2026): reclutar va con Ctrl+Intro
sobre esa fila y el botón primario nativo (RAISE_ALL, PlayerRaiseAllRegiments, que
hereda Intro y Alt+C) cede sus teclas mientras la hoja tiene el foco; hasta 0.4.3
era una NativeKey y ninguna fila tenía Intro. Intro sobre un regimiento de hombres
de armas abre su vista (Regiment.ToggleMaaView), la puerta de la sonda de
acantonamiento (station_probe).

Pestañas (Ctrl+1…3; la de mercenarios es Ctrl+2 sin gobierno administrativo):
Tus tropas (hombres de armas, tropas especiales, mercenarios y órdenes
contratados), ejércitos provinciales («Lectura pendiente») y Mercenarios, cuyas
subpestañas nativas (Alt+1…3, variable military_view_mercenaries que el _show
fija en «mercenaries») son pestañas de la hoja. Los puntos de reunión no se
leen (dependen del mapa).
"""
from __future__ import annotations

from pathlib import Path

import army_automation_sheet as automation
import campaign_sheets
import main_tab_sheet
from gui_expr import any_of, decimal, has_items, listing, num
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('military')
SOURCE = 'game/gui/window_military.gui'
ROOT = 'military_view'
NOTICES = ('', 'open', 'category', 'tab', 'native', 'nativekey')
M = 'MilitaryView'
C = f'{M}.GetComposition'
SUBTAB = "GetVariableSystem.HasValue('military_view_mercenaries', '{}')"
MERCENARY_TAB = f"{M}.IsTabActive('mercenary')"
TABS = (
    Tab('troops', f"{M}.IsTabActive('owned_armies')", "Localize('BANNER_TROOPS_TAB')"),
    Tab('title_troops', f"{M}.IsTabActive('title_troops')", "GetPlayer.Custom('GetProvincialArmiesConceptNoTooltip')"),
    Tab('mercenaries', f"And({MERCENARY_TAB}, Or({SUBTAB.format('mercenaries')}, Not(GetVariableSystem.Exists('military_view_mercenaries'))))",
        "Localize('MV_MERCENARIES_SELECTION_MERCENARIES')"),
    Tab('rulers', f"And({MERCENARY_TAB}, {SUBTAB.format('hireable_rulers')})", "Localize('MV_MERCENARIES_SELECTION_HIREABLE_RULERS')"),
    Tab('holy_orders', f"And({MERCENARY_TAB}, {SUBTAB.format('holy_orders')})", "Localize('MV_HOLY_ORDERS')"),
)
RAISE_CLICK = '[PlayerRaiseAllRegiments]'
RAISE = Act('PlayerRaiseAllRegiments', enabled='PlayerCanRaiseAnyRallyPoint', reason='GetPlayerRaiseAllTooltip',
            said="Localize('RAISE_ALL')")


# --- Resumen ---
RESOURCES = (('de oro', 'Gold'), ('del tesoro', 'Treasury'), ('de prestigio', 'Prestige'), ('de piedad', 'Piety'),
             ('de bienes de trueque', 'BarterGoods'))


def amount(breakdown: str, label: str) -> str:
    return f"Concatenate({decimal(breakdown + '.GetFixedPointValue')}, ' {label}')"


EXPENSES = [(f"NotZero_CFixedPoint({M}.Get{key}MilitaryExpenses.GetFixedPointValue)", amount(f'{M}.Get{key}MilitaryExpenses', label))
            for label, key in RESOURCES]
# Pie nativo: cada gasto distinto de cero o COST_RESULT_NOTHING; después el máximo con todo reclutado.
NOTHING = f"Not({any_of([condition for condition, _ in EXPENSES])})"
MAXIMUM = listing([(f'{M}.HasAllRaised{key}MilitaryExpenses', amount(f'{M}.GetAllRaised{key}MilitaryExpenses', label))
                   for label, key in RESOURCES])
MAXIMUM_TEXT = join(["'. '", "Localize('MONTHLY_MAX_MAINTENANCE_LABEL')", "' '", MAXIMUM])
MAINTENANCE = join([
    "Localize('MONTHLY_MAINTENANCE_LABEL')", "' '",
    f"Select_CString({NOTHING}, Localize('COST_RESULT_NOTHING'), {listing(EXPENSES)})",
    f"Select_CString({M}.HasAnyRaisedMilitaryExpenses, {MAXIMUM_TEXT}, '')"])
LEVY_COST = (f"Select_CString({M}.UsesTreasuryForLevies, Concatenate({decimal(f'{M}.GetLevyTreasuryExpense')}, ' del tesoro'), "
             f"Select_CString({M}.UsesBarterGoodsForLevies, Concatenate({decimal(f'{M}.GetLevyBarterGoodsExpense')}, ' de bienes de trueque'), "
             f"Concatenate({decimal(f'{M}.GetLevyGoldExpense')}, ' de oro')))")
UNRAISED_TEXT = join(["'. '", "Localize('MV_UNRAISED_SOLDIERS')", "': '", num(f'{C}.GetUnraisedNumberOfSoldiers')])
UNRAISED = (f"Select_CString(And({C}.HasRaisedSoldiers, GreaterThan_int32({C}.GetUnraisedNumberOfSoldiers, '(int32)0')), "
            f"{UNRAISED_TEXT}, '')")
LANDED = "Not(Or(Or(IsLandlessAdventurer(GetPlayer), GetPlayer.IsLandlessRuler), IsNomad(GetPlayer)))"
REFILL = "GetPlayer.GetGovernment.HasRule('conditional_maa_refill')"
# 0.5: con los ejércitos automáticos activados el juego no deja reclutar y lo dice en el tooltip
# (RP_ARMY_AUTOMATION_RAISES_INSTEAD); la fila lo dice con ese texto en vez de «no disponible ahora».
UNAVAILABLE = (f"Select_CString(GetPlayer.HasActiveCompanionAISetting('raise_armies'), "
               f"Concatenate(': ', Localize('RP_ARMY_AUTOMATION_RAISES_INSTEAD')), ': no disponible ahora')")
SUMMARY = Category('summary', "'Resumen'", (
    Scalar('soldiers', join(["Localize('MV_TOTAL_SOLDIERS')", "': '", f'{C}.GetSoldierCountString', UNRAISED]),
           detail=f'{C}.GetArmyCompositionTooltip'),
    Scalar('levies', join(["Localize('LEVIES_LABEL')", "': '", f'{C}.GetLeviesCountString', "'. Mantenimiento: '", LEVY_COST]),
           LANDED, action=Act(f'{M}.ShowLevies', reread=False)),   # 0.4.4: abre las levas (levy_sheet)
    Scalar('knights', join(["Localize('MV_KNIGHTS')", "': '", num('GetKnightCount(GetPlayer.Self)'), "' de '",
                            num('GetKnightLimit(GetPlayer.Self)')]),
           # 0.4.4: Intro abre la ventana de caballeros (knights_sheet).
           action=Act(f'{M}.ShowKnights', reread=False)),
    Scalar('maa', join(["Localize('game_concept_men_at_arms')", "': '", f'{M}.GetMAACountAndCapString']),
           detail=f'{M}.GetMAACountAndCapTooltip'),
    Scalar('maintenance', MAINTENANCE),
    Scalar('reinforcement', join(["Localize('MONTHLY_REINFORCEMENT_COST_LABEL')",
                                  f"Select_CString({M}.IsMilitaryReinforcementsEnabled, ': activado', ': desactivado')"]),
           f'Not({REFILL})', f'{M}.GetMilitaryReinforcementCostTooltip',
           # 0.4.4: Intro activa o desactiva el refuerzo (la casilla nativa).
           # Run 4e372a52: releer tras el clic decía el estado anterior (el juego aplica el cambio
           # después del onclick); se anuncia el estado al que pasa.
           action=Act(f'{M}.OnMilitaryReinforcementClick',
                      said=join(["Localize('MONTHLY_REINFORCEMENT_COST_LABEL')",
                                 f"Select_CString({M}.IsMilitaryReinforcementsEnabled, ': desactivado', ': activado')"]))),
    # 0.5: ejércitos automáticos (la casilla y el botón de ajustes de la cabecera nativa).
    Scalar('automation', automation.STATUS, detail=automation.STATUS_DETAIL, action=automation.TOGGLE),
    Scalar('automation_options', "Concatenate(Localize('AOV_HEADING'), '. Intro: abrir')", detail="Localize('MV_AUTOMATION_SETTINGS_TT')",
           action=Act(f'{M}.ShowArmyAutomationOptions', reread=False)),
    Scalar('refill', "Localize('ADVENTURER_MAINTENANCE_INFO')", REFILL),
    # Ctrl+Intro hace el clic del botón nativo; sin rally point disponible dice el motivo del juego.
    Scalar('raise', join(["Localize('RAISE_ALL')",
                          f"Select_CString(PlayerCanRaiseAnyRallyPoint, ': Ctrl+Intro', {UNAVAILABLE})"]),
           detail='GetPlayerRaiseAllTooltip', ctrl=(RAISE,)),
    # 0.4.4: botones de la cabecera de hombres de armas y «Disolver todos».
    Scalar('raise_maa', join(["Localize('RAISE_ALL_MEN_AT_ARMS')",
                              f"Select_CString(PlayerCanRaiseAnyMenAtArmsRallyPoint, ': Ctrl+Intro', {UNAVAILABLE})"]),
           f'Not(IsDataModelEmpty({M}.GetMilitaryItem.GetOwnedMaa))', 'GetPlayerRaiseAllMenAtArmsTooltip',
           ctrl=(Act('PlayerRaiseAllMenAtArmsRegiments', enabled='PlayerCanRaiseAnyMenAtArmsRallyPoint',
                     reason='GetPlayerRaiseAllMenAtArmsTooltip', said="Localize('RAISE_ALL_MEN_AT_ARMS')"),)),
    Scalar('disband', join(["Localize('DISBAND_ALL')", "Select_CString(PlayerCanDisbandAll, ': Ctrl+Intro', ': no disponible ahora')"]),
           detail='GetDisbandAllTooltip',
           ctrl=(Act('PlayerDisbandAll', enabled='PlayerCanDisbandAll', reason='GetDisbandAllTooltip',
                     said="Localize('DISBAND_ALL')"),)),
))


# --- Tus tropas ---
R = 'Regiment'
# container_maa_item: tipo, regimientos, tamaño o «No reclutados», «Desacantonado» y coste.
MAA_SIZE = join(["', tamaño '", num(f'{R}.GetMAAChunkCount'), "' de '", num(f'{R}.CalcMaxMAAChunkCount')])
MAA = join([f'{R}.GetMAAType.GetNameNoTooltip', "': '", f'{R}.BuildCurrentRegimentCountString',
            f"Select_CString(And(Not({R}.IsRaised), GetPlayer.IsAtWar), Concatenate(', ', Localize('MAA_UNRAISED')), {MAA_SIZE})",
            f"Select_CString(And(Not({R}.GetOriginProvince.IsValid), GetPlayer.HasDomainProvincesForMAAOrigin), "
            f"Concatenate(', ', Localize('MAA_UNSTATIONED')), '')",
            # 0.4.4 (run 08f148ef): acantonado, la fila no decía dónde. Con el regimiento sin acantonar el
            # nombre de una provincia nula se evalúa igual (Select_CString no cortocircuita) y sale vacío.
            f"Select_CString({R}.GetOriginProvince.IsValid, Concatenate(', ', Concatenate(Localize('game_concept_stationed'), "
            f"Concatenate(' en ', {R}.GetOriginProvince.GetBaronyNameExplicitlyNoTooltip))), '')",
            # Run 2f0b0095: el coste trae su icono («2.04 Oro.») y en medio se oía «Oro. al mes».
            "'. Coste mensual: '", f'{R}.GetTotalCostString'])
EVENT = 'MilitaryViewEventTroop'
SPECIAL = join([f'{EVENT}.GetName', "': '", f'{EVENT}.GetComposition.GetSoldierCountString', "'. '",
                f"Select_CString({EVENT}.IsInheritable, Localize('MILITARY_VIEW_EVENT_TROOPS_INHERITABLE'), "
                f"Localize('MILITARY_VIEW_EVENT_TROOPS_NOT_INHERITABLE'))"])
H = 'HiredTroopItem'
STATUS = (f"Select_CString({H}.IsHiredByPlayer, Localize('MV_MERCENARIES_STATUS_COMMANDED'), "
          f"Select_CString({H}.IsHired, Localize('HIRED_TROOPS_VIEW_NOT_AVAILABLE'), Localize('MV_MERCENARIES_STATUS_AVAILABLE')))")


def hired(extra: tuple[str, ...] = ()) -> str:
    """Fila de compañía, gobernante contratable u orden: nombre, soldados y estado (iconos de estado nativos)."""
    return join([f'{H}.GetNameNoTooltip', "', '", num(f'{H}.GetCurrentSoldiers'), "' soldados'", *extra, "', '", STATUS])


HIRED_DETAIL = f'{H}.GetHireTooltip'
# 0.4.4 (run 88c65d4c): la fila nativa de una compañía enseña su coste (MercenaryCompany.GetCostDesc)
# y, contratada por el jugador, el tiempo que queda (HIRED_TROOPS_VIEW_MC_HIRED_TIME_LEFT); la de una
# orden, su coste para el jugador (HIRED_TROOPS_VIEW_HO_HIRE_INFO). Solo en sus listas: en las de los
# gobernantes la compañía es nula.
MC = f'{H}.GetMercenaryCompany'
COMPANY_COST = (f"Select_CString({MC}.IsHiredByLocalPlayer, Concatenate(', quedan ', {MC}.GetHiredTimeLeft), "
                f"Concatenate(', coste ', {MC}.GetCostDesc))",)
ORDER_COST = ("', coste '", f'{H}.GetHolyOrder.GetCostDescForPlayer')
# 0.4.4: Ctrl+Intro contrata (HiredTroopItem.Hire con CanBeHired, el botón de la ventana de detalle) e
# Intro abre el detalle (hired_troop_sheet), como el clic de la fila nativa. Los gobernantes contratables
# se contratan con su interacción (hire_laamp_mercenaries_interaction), no con Hire.
HIRE = (Act(f'{H}.Hire', enabled=f'{H}.CanBeHired', reason=HIRED_DETAIL, said=join(["'Contratando: '", f'{H}.GetNameNoTooltip'])),)
LAAMP = "'hire_laamp_mercenaries_interaction'"
HIRE_RULER = (Act(f'{H}.GetHireableRuler.OpenPlayerInteraction({LAAMP})',
                  enabled=f'{H}.GetHireableRuler.IsPlayerInteractionValid({LAAMP})',
                  reason=f'{H}.GetHireableRuler.GetPlayerInteractionTooltip({LAAMP})', reread=False),)
OPEN_COMPANY = Act(f'ToggleMercenaryCompanyDetailView({H}.GetMercenaryCompany.Self)', reread=False)
# Run 88c65d4c: ToggleHolyOrderDetailView figura en el volcado de tipos pero el juego no la encuentra
# (error.log: «Could not find data system function»). La fila nativa de una orden no abre ningún
# detalle: su único clic abre la ventana del título de la orden, como hace ahora Intro.
OPEN_ORDER = Act(f"OpenGameViewData('title_view_window', {H}.GetHolyOrder.GetTitle)", reread=False)
OPEN_RULER = Act(f'OpenHireableRulerDetailView({H}.GetHireableRuler.Self)', reread=False)
TROOPS = 'troops'
CATEGORIES = (
    SUMMARY,
    Category('maa_list', "Localize('game_concept_men_at_arms')", (
        # 0.4.4: Intro abre la vista del regimiento (comprar, vender, acantonamiento).
        Rows('maa_rows', f'{M}.GetMilitaryItem.GetOwnedMaa', MAA, f'{R}.GetMAATooltip',
             action=Act(f'{R}.ToggleMaaView', reread=False)),
        # 0.4.4: «Crear regimiento de hombres de armas» abre la vista de tipos (maa_type_sheet).
        Scalar('add_maa', "Localize('ADD_MEN_AT_ARMS_LABEL')", 'Not(IsNomad(GetPlayer))',
               action=Act(f'{M}.GetMilitaryItem.OnClick', reread=False)),
    ), tab=TROOPS),
    Category('special_list', "Localize('MILITARY_VIEW_EVENT_TROOPS')", (
        Rows('special_rows', f'{M}.GetEventTroops', SPECIAL),
    ), has_items(f'{M}.GetEventTroops'), tab=TROOPS),
    Category('hired_list', "Localize('MILITARY_VIEW_HIRED_TROOPS')", (
        Rows('hired_mercenary_rows', f'{M}.GetHiredMercenaries', hired(COMPANY_COST), HIRED_DETAIL, action=OPEN_COMPANY),
        Rows('hired_order_rows', f'{M}.GetHiredHolyOrders', hired(), HIRED_DETAIL, action=OPEN_ORDER),
    ), f'Or({has_items(M + ".GetHiredMercenaries")}, {has_items(M + ".GetHiredHolyOrders")})', tab=TROOPS),
    pending(TABS[1]),
    Category('mercenary_list', TABS[2].label, (
        Rows('mercenary_rows', f'{M}.GetAllMercenaries', hired(COMPANY_COST), HIRED_DETAIL, action=OPEN_COMPANY, ctrl=HIRE),
    ), tab='mercenaries'),
    Category('ruler_list', TABS[3].label, (
        Rows('ruler_rows', f'{M}.GetAllHireableRulers',
             hired(("', coste '", f'{H}.GetHireableRulerCost')), HIRED_DETAIL, action=OPEN_RULER,
             ctrl=HIRE_RULER),
    ), empty="Localize('MV_MERCENARIES_NO_HIREABLE_RULERS_IN_RANGE')", tab='rulers'),
    Category('order_list', TABS[4].label, (
        Rows('order_rows', f'{M}.GetAllHolyOrders', hired(ORDER_COST), HIRED_DETAIL, action=OPEN_ORDER, ctrl=HIRE),
    ), empty="Localize('HIRED_TROOPS_VIEW_LIST_HO_NO_HOS')", tab='holy_orders'),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_military_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=1, notices=NOTICES, ceded=(RAISE_CLICK, '[PlayerRaiseAllMenAtArmsRegiments]', '[PlayerDisbandAll]',
                                                                             '[MilitaryView.OnMilitaryReinforcementClick]', '[MilitaryItem.OnClick]'))
VARIABLES = SHEET.variables()
MARKERS = ("MilitaryView.IsTabActive( 'owned_armies' )", "MilitaryView.IsTabActive( 'mercenary' )",
           "GetVariableSystem.Set( 'military_view_mercenaries', 'mercenaries' )", 'onclick = "[PlayerRaiseAllRegiments]"',
           'enabled = "[PlayerCanRaiseAnyRallyPoint]"', 'datamodel = "[MilitaryItem.GetOwnedMaa]"',
           'datamodel = "[MilitaryView.GetEventTroops]"', 'datamodel = "[MilitaryView.GetHiredMercenaries]"',
           'datamodel = "[MilitaryView.GetHiredHolyOrders]"', 'datamodel = "[MilitaryView.GetAllMercenaries]"',
           'datamodel = "[MilitaryView.GetAllHireableRulers]"', 'datamodel = "[MilitaryView.GetAllHolyOrders]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source="MilitaryView.IsTabActive y military_view_mercenaries",
                                   shortcuts={'tabs': 'Ctrl+1…3 y Alt+1…3 en Mercenarios (nativos)',
                                              'raise_all': 'Ctrl+Intro en «Reclutar ejércitos» (el botón nativo cede Intro y Alt+C)',
                                              'regiment': 'Intro abre la vista del regimiento'})
