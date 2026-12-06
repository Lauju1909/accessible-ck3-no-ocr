"""Vista de condado (holding_view, window_county_view.gui) con el motor de hojas (0.5.2, AACCO1).

Fase 1, solo lectura (diseño del 16 de octubre de 2026): la hoja toma el foco cuando se abre la vista, por
cualquier vía (Intro sobre una posesión de F2, Ctrl+Mayús+1…0 dos veces, Alt+X dos veces, una pista). Seis
categorías con Re Pág/Av Pág: Resumen, Estadísticas, Modificadores, Baronías, Posesión seleccionada y Edificios.
Arriba/Abajo recorren los elementos; Izquierda y Derecha pasan a la baronía anterior o siguiente del condado
(el botón de pestaña nativo, GUICountyHolding.OnClick) y la hoja anuncia la nueva baronía; Intro sobre una
baronía de la lista la elige; Intro sobre un titular abre su ficha; Mayús+V lee el tooltip del juego.

Los edificios de otros personajes se leen igual: la vista es la misma y solo cambian las acciones del juego.
Pendiente de la fase 2 (acciones): construir, mejorar y cancelar edificios, construir una posesión, capital,
arrendamiento, buscar vasallo y arrasar. Hasta entonces esos controles siguen con sus teclas nativas.

Select_CString no cortocircuita y leer el nombre de un edificio inexistente puede cerrar el juego (la vista de
tipos de hombres de armas en 0.4.4): cada estado de una casilla tiene su propio productor (Rows.variants).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from breakdown_parts import Breakdowns
from gui_expr import ONE, PLAIN, INDEX, YES, any_of, balance, more, num, plus, tick, whole, decimal
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import get, join, set_value
from gui_text import t

SPEC = campaign_sheets.spec('county')
SOURCE = 'game/gui/window_county_view.gui'
ROOT = 'holding_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HoldingView'
P = f'{W}.GetProvince'          # la baronía mostrada (cada baronía es una provincia)
C = f'{P}.GetCounty'
T = f'{W}.GetCountyTitle'
H = f'{W}.GetHolding'
HOLDER = f'{T}.GetHolder'
HOLDING_MODEL = f'{W}.GetCountyHoldings'
DISTRICTS_MODEL = f'{W}.GetDistricts'
HAS_HOLDING = f'{W}.HasHolding'
MODIFIER_DETAIL = 'ModifierItem.GetStaticModifier.GetDescWithEffects'
ZERO = "'(int32)0'"


def hundredths(value: str) -> str:
    """Dos decimales, como el formato nativo |2= de los impuestos («1,37»)."""
    h = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    fraction = f"Modulo_int32(Abs_int32({h}), '(int32)100')"
    return join([f"Select_CString(LessThan_int32({h}, {ZERO}), '-', '')",
                 f"IntToString(Divide_int32(Abs_int32({h}), '(int32)100'))", t('decimal'),
                 f"Select_CString(LessThan_int32({fraction}, '(int32)10'), '0', '')", f'IntToString({fraction})'])


def after(prefix: str, value: str) -> str:
    """«, texto» solo con el valor no vacío."""
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


# --- Estadísticas y modificadores del condado ---
# Los desgloses (ValueBreakdown) son la lista que el juego muestra al pasar el ratón: se despliegan con Intro sobre su dato.
BREAKDOWNS = f'{W}.AccessCountyBreakdowns'
CONTROL_CHANGE = f'{BREAKDOWNS}.AccessControl({C}.Self)'
# 0.9.0: CK3 1.21 cambia el desarrollo por la prosperidad.
PROSPERITY_CHANGE = f'{BREAKDOWNS}.AccessProsperityChange({C}.Self)'
OPINION = f'{BREAKDOWNS}.AccessOpinion({C}.Self)'
PLAGUE = f'{W}.AccessPlagueResistanceBreakdown'
FERTILITY_CHANGE = f'{BREAKDOWNS}.AccessFertilityChange({C}.Self)'
BD = Breakdowns('aac_co_ex_', ('control', 'prosperity', 'opinion', 'plague', 'fertility'))
hint, expander, breakdown_rows = BD.hint, BD.act, BD.rows


# --- Resumen ---
RELATION = (f"Select_CString(ObjectsEqual({HOLDER}.Self, GetPlayer), 'tu condado', "
            f"Select_CString({HOLDER}.IsOtherLiegeOrAbove(GetPlayer), 'condado de tu reino', "
            f"Concatenate('condado en ', {HOLDER}.GetTopLiege.GetPrimaryTitle.GetNameNoTooltip)))")
HOLDER_RELATION = f'{HOLDER}.GetRelationToString(GetPlayer)'
HOLDER_NAME = f"Select_CString({HOLDER}.IsPlayer, 'Tú', {HOLDER}.GetUINameNoTooltip)"
UNLESS_PLAYER = f"Select_CString({HOLDER}.IsPlayer, '', {after(', ', HOLDER_RELATION)})"
FERTILE = f'{C}.UsesCountyFertility'
STEPPE = f"{C}.IsInSituation('the_great_steppe')"
# Tooltip nativo del condado ocupado (COUNTY_OCCUPIER_TOOLTIP, con contexto: no puede pasar por Localize).
OCCUPIED_DETAIL = join(["'Ocupado por '", f'{C}.GetCountyOccupant.GetUINameNoTooltip',
                        "'. Durante la ocupación no se pueden reclutar ni reforzar levas, no se pueden recaudar impuestos, "
                        "y el desarrollo y el control no aumentan.'"])
HERDER = f'{T}.CreateHerderForTitle( GetPlayer )'
HERDER_SHOWN = (f'And(And(ObjectsEqual({T}.GetHolder, GetPlayer), Not({T}.IsLeasedOut)), Not({P}.IsRealmCapital))')
MOVE_VALID = f'GetPlayer.GetDomicile.CanMoveTo( {P}.Self )'
MOVE_REASON = f'GetPlayer.GetDomicile.GetMoveToTooltip( {P}.Self )'
MOVE_DETAIL = f'GetPlayer.GetDomicile.GetType.GetMoveTooltip( GetPlayer.Self )'
# 0.6.7: Intro abre la vista del título de iure (el clic del escudo nativo, DefaultOnCoatOfArmsClick); la hoja del título la lee.
JURE_OPEN = Act('DefaultOnCoatOfArmsClick(Title.GetID)', reread=False)
JURE = Rows('jure', f'{W}.GetDeJureLieges', "''", variants=(
    Variant('Title.HasHolder', join(["'De iure: '", 'Title.GetNameNoTooltip', "'. Intro: abrir el título'"]),
            join(["'Titular: '", 'Title.GetHolder.GetUINameNoTooltip']), JURE_OPEN),
    Variant('Not(Title.HasHolder)', join(["'De iure: '", 'Title.GetNameNoTooltip', "', sin titular. Intro: abrir el título'"]),
            action=JURE_OPEN)))
SUMMARY = (
    Scalar('county', join([f'{T}.GetNameNoTooltip', "', '", RELATION])),
    Scalar('holder', join(["'Titular: '", HOLDER_NAME, UNLESS_PLAYER]), f'{HOLDER}.IsValid',
           f'{HOLDER}.GetRelationToStringExtended(GetPlayer)', person=HOLDER),
    JURE,
    Scalar('siege', "'Asedio en curso en la baronía. H: ir al asedio'", f'{P}.HasActiveSiege',
           f'{P}.GetSiege.GetSiegeDescription'),
    Scalar('raid', "'Incursión en curso en la baronía. H: ir a la incursión'", f'{P}.HasActiveRaid',
           join(["'Asalto en curso. Final estimado: '", f'{P}.GetRaid.GetEta.GetString', "'. Botín resultante: '",
                 whole(f'{P}.GetRaid.GetProvince.GetLoot')])),
    Scalar('occupied', join(["'Ocupado por '", f'{C}.GetCountyOccupant.GetUINameNoTooltip']), f'{C}.IsFullyOccupied',
           OCCUPIED_DETAIL),
    Scalar('fertility', join(["'Fertilidad: '", decimal(f'{C}.GetCountyFertility'), hint('fertility')]), FERTILE,
           join(["'Equilibrio de fertilidad: '", f'{C}.CalcProjectedFertilityEquilibrium']), action=expander('fertility')),
    breakdown_rows('fertility', FERTILITY_CHANGE, FERTILE),
    Scalar('herd', join(["'Rebaño mensual: '", balance(f'{C}.GetHerdFromCounty')]), FERTILE,
           f'{C}.GetHerdFromCountyTooltip'),
    Scalar('steppe', join(["'Estación de la estepa: '", f"{C}.GetCurrentPhaseTypeInSituation('the_great_steppe').GetName"]),
           f'And({FERTILE}, {STEPPE})'),
    # 0.6.6: los botones de la cabecera de la ventana (Cerrar es Escape y no se lee). Ninguno actúa sin anunciarse.
    Scalar('goto', "'Ir a la capital del condado en el mapa. Intro: centrar el mapa'", detail="'Ir a la provincia.'",
           action=Act(f'{W}.PanToCountyCapital', reread=False, said="'Mapa centrado en la capital del condado'")),
    Scalar('back', "'Volver a la vista anterior. Intro: volver'", 'HasViewHistory', 'GetViewHistoryTooltip',
           action=Act('OpenFromViewHistory', reread=False)),
    Scalar('next', join(["'Ir a la siguiente posesión'", f"Select_CString({W}.CanGoToNextCounty, '. Intro: ir', "
                         "'. No disponible: no hay otra posesión')"]),
           detail="'Ir a la siguiente posesión.'",
           action=Act(f'{W}.GoToNextCounty', enabled=f'{W}.CanGoToNextCounty', reason="'No hay otra posesión a la que ir'",
                      reread=False)),
    Scalar('customize', "'Personalizar el título. Intro: abrir la personalización'", f'{T}.CanPlayerCustomizeTitle',
           "'Personalizar título.'", action=Act(f'OpenTitleCustomizationWindow({T})', reread=False)),
    # Botón «abandonar tierras» (crear un pastor para el título): el juego pide confirmación; Ctrl+Intro la abre.
    Scalar('herder', join(["'Abandonar las tierras del condado'", f"Select_CString(IsValidCommand({HERDER}), "
                           f"'. Ctrl+Intro: abrir la confirmación', Concatenate('. No disponible: ', GetCommandDesc({HERDER})))"]),
           HERDER_SHOWN, f'GetCommandDesc({HERDER})',
           ctrl=(Act(f'CreateCommandPopup( {HERDER} )', enabled=f'IsValidCommand({HERDER})', reason=f'GetCommandDesc({HERDER})',
                     reread=False),), lazy=True),
    # Aventureros sin tierras: mover el domicilio a la baronía mostrada (planificador de mudanza).
    Scalar('domicile', join(["'Mover tu domicilio a '", f'{P}.GetTitle.GetNameNoTierNoTooltip',
                             f"Select_CString({MOVE_VALID}, '. Intro: abrir el planificador', Concatenate('. No disponible: ', "
                             f'{MOVE_REASON}))']),
           'IsLandlessAdventurer( GetPlayer )', MOVE_DETAIL,
           action=Act(f"OpenGameViewData( 'move_domicile_planner', {P}.Self )", enabled=MOVE_VALID, reason=MOVE_REASON,
                      reread=False), lazy=True),
)

CONTROL_SHOWN = (f"Or(LessThan_CFixedPoint({C}.GetControl, '(CFixedPoint)100'), "
                 f"LessThan_CFixedPoint({CONTROL_CHANGE}.GetFixedPointValue, '(CFixedPoint)0'))")
OWN_CULTURE = f'EqualTo_uint32({C}.GetCulture.GetID, GetPlayer.GetCulture.GetID)'
OWN_FAITH = f'EqualTo_uint32({C}.GetFaith.GetID, GetPlayer.GetFaith.GetID)'
PLAYER_CULTURE = 'GetPlayer.GetCulture'
CULTURE = f'{C}.GetCulture'
# CULTURE_ACCEPTANCE_TOOLTIP (con contexto: sus partes por separado).
CULTURE_DETAIL = join(["'Aceptación cultural: '", whole(f'{CULTURE}.GetAcceptance({PLAYER_CULTURE})'), "'%. '",
                       f'{CULTURE}.GetYearlyAcceptanceChangeDesc({PLAYER_CULTURE})', "' '",
                       f'{CULTURE}.GetAcceptanceBaselineDesc({PLAYER_CULTURE})', "' '",
                       f'{CULTURE}.GetAcceptanceChangelog({PLAYER_CULTURE})'])
RITE = f'{C}.GetRite'
RITE_DETAIL = join([f'{RITE}.GetNameNoTooltip', "', rito de la fe '", f'{RITE}.GetFaith.GetAdjective'])
STATS = (
    # 0.9.0: en CK3 1.21 la vista pone opinión popular, control y prosperidad, en ese orden.
    Scalar('opinion', join(["'Opinión popular: '", f'{OPINION}.GetValue', hint('opinion')]),
           detail=join(["'Opinión popular del condado hacia ti: '", f'{OPINION}.GetValue']), action=expander('opinion')),
    breakdown_rows('opinion', OPINION),
    Scalar('control', join(["'Control: '", f'{C}.GetControlLevel',
                            f"Select_CString({CONTROL_SHOWN}, Concatenate(' (', Concatenate({CONTROL_CHANGE}.GetValue, ' al mes)')), '')",
                            hint('control')]),
           detail=join(["'Control del condado: '", f'{C}.GetControlLevelOutOfMax']),
           action=expander('control')),
    breakdown_rows('control', CONTROL_CHANGE),
    # county_prosperity_tooltip_container: valor, motivo si el gobierno la ignora y progreso.
    Scalar('prosperity', join(["'Prosperidad: '", num(f'{C}.GetProsperityLevel'), "'. '",
                               f'{C}.GetProsperityProgressOutOfMax', hint('prosperity')]),
           detail=join(["'Prosperidad actual: '", num(f'{C}.GetProsperityLevel'), "'/100. '",
                        f"Select_CString({C}.GetCount.GetGovernment.IsAffectedByProsperity, '', "
                        f"Concatenate(Concatenate('Se ignora la prosperidad (salvo sus efectos sobre el límite de suministros y "
                        f"la prosperidad del mercado) porque el propietario del condado tiene un gobierno ', "
                        f"{C}.GetCount.GetGovernment.GetName), '. '))",
                        f'{C}.GetProsperityProgressOutOfMax']),
           action=expander('prosperity')),
    breakdown_rows('prosperity', PROSPERITY_CHANGE),
    # Intro abre la ventana de facciones (F7, que tiene su hoja); la vista se cierra para que esa hoja tome el foco.
    Scalar('faction', join(["'El condado apoya a la facción '", f'{W}.GetFaction.GetName', "'. Intro: ir a las facciones'"]),
           f'{W}.IsInFaction', join(["'¡En facción '", f'{W}.GetAllFactionNames', "' en mi contra!'"]),
           action=Act(f'{W}.OnGotoFaction', reread=False, then=(f'{W}.Close',))),
    Scalar('culture', join(["'Cultura: '", f'{CULTURE}.GetNameNoTooltip',
                            f"Select_CString({OWN_CULTURE}, '', Concatenate(', aceptación ', "
                            f"Concatenate({whole(f'{CULTURE}.GetAcceptance({PLAYER_CULTURE})')}, '%, no es de tu cultura')))"]),
           detail=CULTURE_DETAIL),
    Scalar('rite', join(["'Rito: '", f'{RITE}.GetNameNoTooltip',
                         f"Select_CString({OWN_FAITH}, '', Concatenate(', no es de tu fe: ', {C}.GetFaith.GetNameNoTooltip))"]),
           detail=RITE_DETAIL),
    Rows('modifiers_rows', f'{W}.GetCountyModifiers', 'ModifierItem.GetName', MODIFIER_DETAIL),
)

# --- Baronías ---
BARONY = 'GUICountyHolding.GetHolding'
BARONY_NAME = f'{BARONY}.GetProvince.GetTitle.GetNameNoTierNoTooltip'
SELECT = Act('GUICountyHolding.OnClick', then=("PdxGuiTriggerAllAnimations('holding_view_refresh')",))
SELECTED = "Select_CString(GUICountyHolding.IsSelected, ', seleccionada', '')"
# HOLDING_CLICK_TOOLTIP y holding_tooltip: tipo, título, titular (o «sin posesión»), arrendatario, terreno y suministros.
BARONY_DETAIL = join([
    "'Tipo de posesión: '", f'{BARONY}.GetType.GetConceptName', "'. Título: '", f'{BARONY}.GetProvince.GetTitle.GetName',
    "'. Titular: '", f'{BARONY}.GetProvince.GetTitle.GetHolder.GetUINameNoTooltip',
    f"Select_CString({BARONY}.GetProvince.GetTitle.IsLeasedOut, Concatenate('. Arrendatario: ', "
    f"{BARONY}.GetProvince.GetTitle.GetLessee.GetUINameNoTooltip), '')",
    "'. '", f'{BARONY}.GetTooltip', "'. Terreno: '", f'{BARONY}.GetProvince.GetTerrain.GetNameNoTooltip',
    "'. Límite de suministros: '", num(f'{BARONY}.GetProvince.GetSupplyLimitFor(GetPlayer)'), "'. '",
    f'{BARONY}.GetProvince.GetSupplyLimitDescFor(GetPlayer)', "' Haz clic para seleccionar.'"])
BARONY_EMPTY_DETAIL = join(["'Sin posesión. Controlada por: '",
                            f'{BARONY}.GetProvince.GetTitle.GetDeJureLiege.GetHolder.GetUINameNoTooltip',
                            "'. Terreno: '", f'{BARONY}.GetProvince.GetTerrain.GetNameNoTooltip'])
# 0.6.6: la lista dice el terreno de cada baronía (pedido del jugador del 23 de octubre de 2026): tampoco lo daba sin Mayús+V.
BARONY_TERRAIN = join(["', terreno '", f'{BARONY}.GetProvince.GetTerrain.GetNameNoTooltip'])
BARONY_TEXT = join([BARONY_NAME, "', '", f'{BARONY}.GetType.GetName', BARONY_TERRAIN,
                    f"Select_CString({BARONY}.GetProvince.GetTitle.IsCountyCapital, ', capital del condado', '')",
                    f"Select_CString({BARONY}.CanConstructAnyDistrict(GetPlayer), ', se puede construir un edificio', '')",
                    SELECTED])
BARONIES = (Rows('barony_rows', HOLDING_MODEL, "''", variants=(
    Variant(f'Not({BARONY}.IsEmpty)', BARONY_TEXT, BARONY_DETAIL, SELECT),
    Variant(f'{BARONY}.IsEmpty', join([BARONY_NAME, "', sin posesión'", BARONY_TERRAIN, SELECTED]), BARONY_EMPTY_DETAIL,
            SELECT))),)

# --- Posesión seleccionada ---
HAS_HOLDER = f'{W}.GetTitle.HasHolder'
LESSEE = f'{W}.GetTitle.GetLesseeOrHolder'
BARTER = f'{H}.GetHolder.HasBarterGoods'
NO_LEVIES = f"{H}.GetType.HasParameter('no_levies')"
REALM_CAPITAL = f'{P}.IsRealmCapital'
COUNTY_CAPITAL = f'{P}.GetTitle.IsCountyCapital'
HOLY = f'{P}.GetFaithsWithHolySiteInHoldingDesc'
LEASE = "'revoke_leased_title_interaction'"
LEASE_TITLE = f'{W}.GetTitle'
LEASE_TOOLTIP = f'{LEASE_TITLE}.GetLessee.GetPlayerInteractionWithTargetTitleTooltip({LEASE}, {LEASE_TITLE}.Self)'
LEASE_VALID = f'{LEASE_TITLE}.GetLessee.IsPlayerInteractionWithTargetTitleValid({LEASE}, {LEASE_TITLE}.Self)'
LEASE_SHOWN = (f'And({LEASE_TITLE}.IsLeasedOut, And(Or({LEASE_TITLE}.GetHolder.IsLocalPlayer, '
               f'{LEASE_TITLE}.GetHolder.IsOtherLiegeOrAbove(GetPlayer)), '
               f'{LEASE_TITLE}.GetLessee.IsPlayerInteractionShownAndCanPickTitle({LEASE}, {LEASE_TITLE}.Self)))')
RAZE = f'{P}.RazeHolding( GetPlayer )'
RAZE_SHOWN = f'And(And(ObjectsEqual({LEASE_TITLE}.GetHolder, GetPlayer), Not({LEASE_TITLE}.IsLeasedOut)), CanRazeHoldings(GetPlayer))'
def exclusive(conditions: list[str]) -> list[str]:
    """Cada condición con la negación de todas las anteriores: así solo una variante es visible."""
    return [f'And({c}, Not({any_of(conditions[:i])}))' if i else c for i, c in enumerate(conditions)]


STATUS_KINDS = (
    # 0.9.0: en CK3 1.21 la lista de estados de la posesión solo tiene la epidemia y la leyenda; invierno, terreno y
    # acantonamiento pasan a ser datos propios de la ventana (PROVINCE_TERRAIN más abajo) y los modificadores temporales
    # salen de ella.
    ('HoldingStatus.IsEpidemic', join(["'Epidemia: '", 'HoldingStatus.GetEpidemic.GetName']),
     join(['HoldingStatus.GetEpidemic.GetName', "'. Probabilidad de contraerla en '",
           f'{P}.GetTitle.GetNameNoTierNoTooltip'])),
    ('HoldingStatus.IsLegend', join(["'Leyenda: '", 'HoldingStatus.GetLegend.GetName']),
     'HoldingStatus.GetLegend.GetName'),
)
# 0.9.0 (CK3 1.21): invierno, terreno y regimiento acantonado, en el orden de la ventana (county_holding_status_winter,
# _terrain y _maa; tooltips PROVINCE_VIEW_TOOLTIP_WINTER, HOLDING_TERRAIN_TOTAL_TOOLTIP y VIEW_MAA_ORIGIN_TT). Los caminos
# (Road), nuevos en 1.21, aún no se leen.
WINTER = (f"Select_CString({P}.HasWinterLevel('(int32)1'), Localize('TERRAIN_MILD_WINTER'), "
          f"Select_CString({P}.HasWinterLevel('(int32)2'), Localize('TERRAIN_NORMAL_WINTER'), Localize('TERRAIN_HARSH_WINTER')))")
STATIONED = f'{P}.GetMaaOriginHere'
PROVINCE_TERRAIN = (
    Scalar('winter', WINTER, f'{P}.HasWinter',
           join(["'Severidad invernal: '", f'{P}.GetWinterSeverityName', "'. '", f'{P}.GetWinterEffectsDesc'])),
    Scalar('terrain', join(["'Terreno: '", f'{P}.GetTerrain.GetNameNoTooltip']), YES,
           join([f'{P}.GetTerrain.GetNameNoTooltip', "'. '", f'{P}.GetTerrainTooltipFor(GetPlayer)'])),
    Scalar('stationed', join(["'Hombres de armas acantonados aquí: '", f'{STATIONED}.GetName']),
           f'And({W}.GetHolder.IsLocalPlayer, {STATIONED}.IsValid)',
           join(["'Regimiento acantonado: '", f'{STATIONED}.GetName', "'. Se ve en el Ejército (F3).'"]), lazy=True),
)
# 0.9.0: GetHoldingStatuses conserva en 1.21 los estados que la ventana ya no muestra (terreno, invierno…); la ventana
# solo enseña la epidemia y la leyenda, que son los últimos del modelo (holding_rare_statuses). Leer el modelo entero
# dejaba elementos mudos tras el terreno (prueba del jugador del 5 de diciembre de 2026).
RARE_COUNT = f'Add_int32(GetDataModelSize({P}.GetEpidemics), GetDataModelSize({P}.GetLegends))'
RARE_STATUSES = (f'DataModelSkipFirst({W}.GetHoldingStatuses, '
                 f'Subtract_int32(GetDataModelSize({W}.GetHoldingStatuses), {RARE_COUNT}))')
STATUS_ROWS = Rows('status_rows', RARE_STATUSES, "''",
              variants=tuple(Variant(c, text, detail or "''") for c, (_, text, detail)
                             in zip(exclusive([k for k, _, _ in STATUS_KINDS]), STATUS_KINDS)))


# Buscar vasallo (FIND_VASSAL_BUTTON_TOOLTIP): conceder el título a un vasallo, invitado o cortesano.
FIND_SHOWN = (f'And(And(ObjectsEqual({W}.GetTitle.GetHolder, GetPlayer), {W}.GetTitle.CanUseFindVassal(GetPlayer)), '
              f'Not({W}.GetTitle.IsLeasedOut))')
HOLDING = (
    Scalar('barony', join([f'{P}.GetTitle.GetNameNoTierNoTooltip', "', '", f'{W}.GetHoldingDesc',
                           f"Select_CString({REALM_CAPITAL}, ', capital de tu reino', "
                           f"Select_CString({COUNTY_CAPITAL}, ', capital del condado', ''))"]), HAS_HOLDER,
           f"Select_CString({REALM_CAPITAL}, Localize('game_concept_realm_capital_desc'), "
           f"Select_CString({COUNTY_CAPITAL}, Localize('game_concept_county_capital_desc'), ''))"),
    Scalar('barony_free', join([f'{P}.GetTitle.GetNameNoTierNoTooltip', "', sin titular'"]), f'Not({HAS_HOLDER})'),
    # 0.6.6: terreno, invierno y demás estados de la posesión justo tras su nombre (antes eran lo último de la categoría).
    *PROVINCE_TERRAIN,
    STATUS_ROWS,
    # 0.9.0: los modificadores temporales de la posesión salen de la lista de estados (holding_modifiers).
    Rows('holding_modifier_rows', f'{W}.GetHoldingModifiers', 'ModifierItem.GetName', MODIFIER_DETAIL),
    Scalar('occupation', f'{W}.GetOccupiedInfo', f'{P}.IsOccupied'),
    # Alt+Q (tecla nativa) fija o quita la posesión de la barra lateral (PROVINCE_PIN_TT).
    # Alt+Q (tecla nativa) hace lo mismo sin avisar; Ctrl+Intro lo anuncia (PROVINCE_PIN_TT).
    Scalar('pinned', f"Select_CString({P}.IsPinned, 'Fijada en la barra lateral. Ctrl+Intro: quitar', "
                     f"'No fijada en la barra lateral. Ctrl+Intro: fijar')", HAS_HOLDING,
           "'Sigue la pista a esta posesión fijándola a la barra lateral a la derecha de la pantalla.'",
           ctrl=(Act('Province.ToggleProvincePinned', reread=False, said="Select_CString(Province.IsPinned, "
                     "'Quitada de la barra lateral', 'Fijada en la barra lateral')"),), context=P),
    Scalar('set_county_capital', "'Se puede trasladar aquí la capital del condado. Ctrl+Intro: trasladarla'",
           f'{W}.CanSetCountyCapital',
           join(["'Trasladar la capital del condado aquí. Convertir '", f'{P}.GetTitle.GetNameNoTierNoTooltip',
                 "' en la nueva capital.'"]),
           ctrl=(Act(f'{W}.SetCountyCapital', reread=False, said="'Capital del condado trasladada'"),)),
    Scalar('set_realm_capital', join(["'Se puede trasladar aquí la capital del señorío'",
                                      f"Select_CString({W}.CanSetRealmCapital, '. Ctrl+Intro: trasladarla', "
                                      f"Concatenate('. No disponible: ', {W}.GetSetRealmCapitalTooltip))"]),
           f'{W}.PotentialSetRealmCapital', f'{W}.GetSetRealmCapitalTooltip',
           ctrl=(Act(f'{W}.SetRealmCapital', enabled=f'{W}.CanSetRealmCapital', reason=f'{W}.GetSetRealmCapitalTooltip',
                     reread=False, said="'Capital del señorío trasladada'"),)),
    # Arrendamiento (revoke_leased_title_interaction): la interacción la lee la hoja de interacciones.
    Scalar('revoke', join(["'Arrendada a '", 'Character.GetUINameNoTooltip',
                           f"Select_CString(Character.IsPlayerInteractionWithTargetTitleValid({LEASE}, Title.Self), "
                           f"'. Ctrl+Intro: revocar el arriendo', Concatenate('. No disponible: ', "
                           f"Character.GetPlayerInteractionWithTargetTitleTooltip({LEASE}, Title.Self)))"]),
           LEASE_SHOWN, f'Character.GetPlayerInteractionWithTargetTitleTooltip({LEASE}, Title.Self)',
           ctrl=(Act(f'Character.OpenPlayerInteractionWithTargetTitle({LEASE}, Title.Self)',
                     enabled=f'Character.IsPlayerInteractionWithTargetTitleValid({LEASE}, Title.Self)',
                     reason=f'Character.GetPlayerInteractionWithTargetTitleTooltip({LEASE}, Title.Self)', reread=False),),
           context=(LEASE_TITLE, 'Title.GetLessee'), lazy=True),
    # Arrasar la posesión (F nativa, sin aviso): confirmación del juego (CreateCommandPopup) que lee la hoja de confirmaciones.
    Scalar('raze', join(["'Arrasar la posesión'", f"Select_CString(IsValidCommand({RAZE}), '. Ctrl+Intro: arrasar', "
                         f"Concatenate('. No disponible: ', GetCommandDesc({RAZE})))"]),
           RAZE_SHOWN, f'GetCommandDesc({RAZE})',
           ctrl=(Act(f'CreateCommandPopup( {RAZE} )', enabled=f'IsValidCommand({RAZE})', reason=f'GetCommandDesc({RAZE})',
                     reread=False),)),
    Scalar('holy', join(["'Lugar sagrado: '", HOLY]), f'Not(StringIsEmpty({HOLY}))'),
    Scalar('find_vassal', "'Buscar un vasallo para este título. Intro: abrir la lista'", FIND_SHOWN,
           "'Puedes conceder títulos a uno de tus vasallos, de tus invitados o a cualquier cortesano de tu reino.'",
           action=Act(f'{W}.ToggleFindVassalListWindow', reread=False)),
    Scalar('lord', join([f"Select_CString({W}.GetTitle.IsLeasedOut, 'Arrendatario: ', 'Titular: ')", f"Select_CString({LESSEE}.IsPlayer, 'Tú', {LESSEE}.GetUINameNoTooltip)",
                         f"Select_CString({W}.GetTitle.IsUnderTheocraticLease, ', propiedad de la Iglesia', '')"]),
           HAS_HOLDER, join([f'{LESSEE}.GetRelationToStringExtended(GetPlayer)',
                             f"Select_CString({W}.GetTitle.IsLeasedOut, Concatenate('. Arrendatario: ', "
                             f"Concatenate({LESSEE}.GetUINameNoTooltip, Concatenate('. Titular: ', "
                             f"{W}.GetTitle.GetHolder.GetUINameNoTooltip))), '')"]), person=LESSEE),
    # 0.9.0: CK3 1.21 cambió el tooltip del impuesto por un desglose sin texto propio.
    Scalar('tax', join(["'Impuesto: '", hundredths(f'{H}.GetIncome')]), f'And({HAS_HOLDING}, Not({BARTER}))'),
    Scalar('barter', join(["'Bienes de trueque: '", hundredths(f'{H}.GetBarterGoodsIncome')]),
           f'And({HAS_HOLDING}, {BARTER})', f'{H}.GetBarterGoodsIncomeTooltip'),
    Scalar('loot', join(["'Botín: '", whole(f'{H}.GetProvince.GetLoot')]), HAS_HOLDING),
    Scalar('levies', join(["'Levas: '", num(f'{H}.GetMaxLevySize')]), f'And({HAS_HOLDING}, Not({NO_LEVIES}))',
           f'{H}.GetLeviesTooltip'),
    Scalar('supply', join(["'Límite de suministros: '", num(f'{W}.GetSupplyLimit')]), HAS_HOLDING,
           f'{W}.GetSupplyLimitTooltip'),
    Scalar('plague', join(["'Resistencia a la peste: '", whole(f'{P}.GetEpidemicResistance'), hint('plague')]),
           HAS_HOLDING, join(["'Resistencia a la peste: '", whole(f'{P}.GetEpidemicResistance')]),
           action=expander('plague')),
    breakdown_rows('plague', PLAGUE),
    Scalar('fort', join(["'Fuerte de nivel '", num(f'{P}.GetFortLevel'), "', guarnición '", num(f'{W}.GetCurrentGarrisonSize')]),
           f'{P}.HasFort', join([f'{P}.GetFortLevelTooltip', "'. '", f'{W}.GetGarrisonTooltip'])),
    Scalar('constructing', join(["'Construyendo una posesión, queda '", f'{W}.GetConstructionTimeLeftForNewHolding',
                                 f"Select_CString({W}.CanCancelHoldingConstruction, '. Ctrl+Intro: cancelar la construcción', '')"]),
           f'And(Not({HAS_HOLDING}), {W}.IsBeingConstructed)', f'{W}.GetHoldingUnderConstructionTooltip(GetPlayer.Self)',
           ctrl=(Act(f'{W}.CancelHoldingConstruction', enabled=f'{W}.CanCancelHoldingConstruction',
                     reason="'No se puede cancelar ahora'", reread=False, said="'Construcción cancelada'"),)),
    Scalar('vacant', join(["'Baronía sin posesión'",
                           f"Select_CString({W}.CanNewHoldingBeConstructed, ', se puede construir una. Intro: elegir el tipo', "
                           f"', no se puede construir ahora')"]),
           f'And(Not({HAS_HOLDING}), Not({W}.IsBeingConstructed))', f'{W}.GetHoldingConstructionTooltip',
           action=Act(f'{W}.OnConstructHoldingClick', enabled=f'And({W}.CanNewHoldingBeConstructed, Not({W}.IsSelectingHoldingType))',
                      reason=f'{W}.GetHoldingConstructionTooltip', reread=False)),
)


# --- Distritos ---
# 0.9.0 (prueba del jugador del 5 de diciembre de 2026): CK3 1.21 cambió las casillas de edificio por distritos
# (GUIDistrictItem, holding_view_buildings_area). Cada distrito tiene sus edificios y la construcción se encola.
# Intro abre el distrito (o elige uno nuevo en una casilla vacía) en la subventana district_view, que tiene su hoja
# (county_building_sheet); Ctrl+Intro cancela una obra o la quita de la cola.
def open_district(item: str) -> Act:
    """Intro: el clic de la casilla (GUIDistrictItem.OnClick); habilitado como el botón nativo."""
    return Act(f'{item}.OnClick', enabled=f'Or(Not({item}.IsEmptySlot), {item}.IsDistrictButtonEnabled)',
               reason=f'{item}.GetCannotHaveDistrictReason', reread=False)


def cancel_district(item: str) -> Act:
    return Act(f'{item}.CancelConstruction', enabled=f'{item}.CanCancel', reason=f'{item}.GetCancelTooltip', reread=False,
               said=f"Select_CString({item}.IsInQueue, 'Obra quitada de la cola', 'Construcción cancelada')")


def district_states(item: str, label: str) -> list[tuple[str, str, str, str]]:
    """(sufijo, condición, texto, detalle) de una casilla de distrito según su estado (district_item_tooltip).

    Ninguna rama de una casilla vacía lee el distrito (GetCurrentOrConstrucingDistrict): cada estado tiene su productor.
    """
    empty = f'{item}.IsEmptySlot'
    name = f'{item}.GetCurrentOrConstrucingDistrict.CalcTriggeredNameNoTooltip({W}.GetProvince)'
    queued = f'And(Not({empty}), {item}.IsInQueue)'
    building = f'And(Not({empty}), And(Not({item}.IsInQueue), {item}.IsConstructing))'
    idle = f'And(Not({empty}), And(Not({item}.IsInQueue), Not({item}.IsConstructing)))'
    ruined = f'And({idle}, {item}.IsDistrictRuined)'
    built = f'And({idle}, Not({item}.IsDistrictRuined))'
    cancel = f"Select_CString({item}.CanShowCancel, '. Ctrl+Intro: cancelar', '')"
    flags = join([
        f"Select_CString({item}.IsDistrictInactive, ', inactivo', '')",
        f"Select_CString({item}.IsDistrictDisabled, ', desactivado', '')",
        f"Select_CString(And({item}.IsOperational, {item}.IsConstructingBuilding), ', construyendo un edificio', '')",
        f"Select_CString({item}.HasImmediatelyUpgradableBuilding, ', se puede mejorar un edificio', '')",
        f"Select_CString({item}.HasImmediatelyConstructableBuilding, ', se puede construir un edificio', '')",
        f"Select_CString({item}.IsRecommendedConstruction, ', recomendado', '')"])
    disabled_desc = join([f"Select_CString({item}.IsDistrictInactive, Localize('DISTRICT_INACTIVE_DESC'), '')",
                          f"Select_CString({item}.IsDistrictDisabled, {item}.GetDistrictDisabledDesc, '')"])
    return [
        ('empty_open', f'And({empty}, {item}.IsDistrictButtonEnabled)',
         join([label, "'casilla vacía'", f"Select_CString({item}.CanConstructDistrict, ', se puede construir un distrito', '')",
               "'. Intro: elegir un distrito'"]),
         "Localize('DISTRICT_TT_EMPTY_EXPLANATION')"),
        ('empty_closed', f'And({empty}, Not({item}.IsDistrictButtonEnabled))',
         join([label, "'casilla vacía, no disponible'"]), f'{item}.GetCannotHaveDistrictReason'),
        ('queued', queued, join([label, name, "', en cola: '",
                                 f'{item}.GetRemainingConstructionTime', cancel]), f'{item}.GetDistrictTypeText'),
        ('building', building, join([label, name, "', en construcción, queda '", f'{item}.GetRemainingConstructionTime',
                                     cancel]), f'{item}.GetDistrictTypeText'),
        ('ruined', ruined, join([label, name, f"Select_CString({item}.IsRebuilding, ', reconstruyéndose', ', en ruinas')",
                                 "'. Intro: abrir'"]), f'{item}.GetDistrictRuinedDesc'),
        ('built', built, join([label, name, flags, "'. Intro: abrir'"]),
         join([f'{item}.GetDistrictTypeText', "'. '", disabled_desc])),
    ]


def district_actions(item: str) -> dict:
    return dict(action=open_district(item), ctrl=(cancel_district(item),))


def fixed_district(key: str, item: str, label: str, shown: str) -> tuple[Scalar, ...]:
    """Casillas fijas (distrito de la posesión, recursos, puesto comercial…): el texto y la acción dentro del datacontext
    del GUIDistrictItem (Scalar.context). Intro sobre el edificio principal cerró el juego cuando se llamaba a OnClick
    sobre el resultado temporal de HoldingView.GetGUI… (0.5.2); por eso nada se llama en cadena."""
    chained = district_states(item, f"'{label}: '")
    named = district_states('GUIDistrictItem', f"'{label}: '")
    return tuple(Scalar(f'{key}_{suffix}', text, f'And({shown}, {condition})', detail, lazy=True, context=item,
                        **district_actions('GUIDistrictItem'))
                 for (suffix, condition, _, _), (_, _, text, detail) in zip(chained, named))


NO_BUILDINGS = f"{H}.GetType.HasParameter('no_buildings')"
WITH_DISTRICTS = f'And({HAS_HOLDING}, Not({NO_BUILDINGS}))'
TRADE_POST_SHOWN = (f'And({W}.HasTradePostDistrictSlot, Or(GetPlayer.CanOwnTradePosts, '
                    f'{H}.HasConstructedTradePost))')
DISTRICT_LABEL = join(["'Distrito '", plus(), "': '"])
DISTRICTS = (
    # holding_district_button: el distrito de la posesión (castillo, ciudad, templo…), en la cabecera de la ventana.
    *fixed_district('holding', f'{W}.GetGUIHoldingDistrict', 'Distrito de la posesión', HAS_HOLDING),
    *fixed_district('special_only', f'{W}.GetGUISpecialDistrict', 'Edificio especial',
                    f'And({HAS_HOLDING}, And({W}.HasSpecialDistrictSlot, {NO_BUILDINGS}))'),
    *fixed_district('resource', f'{W}.GetGUIResourceDistrict', 'Distrito de recursos',
                    f'And({WITH_DISTRICTS}, {W}.HasResourceDistrictSlot)'),
    *fixed_district('trade_post', f'{W}.GetGUITradePostDistrict', 'Puesto comercial',
                    f'And({WITH_DISTRICTS}, {TRADE_POST_SHOWN})'),
    *fixed_district('duchy', f'{W}.GetGUIDuchyCapitalDistrict', 'Distrito de capital ducal',
                    f'And({WITH_DISTRICTS}, {W}.HasDuchyCapitalDistrictSlot)'),
    *fixed_district('special', f'{W}.GetGUISpecialDistrict', 'Edificio especial',
                    f'And({WITH_DISTRICTS}, {W}.HasSpecialDistrictSlot)'),
    *fixed_district('great', f'{W}.GetGUIGreatDistrict', 'Gran edificio', f'And({WITH_DISTRICTS}, {W}.HasGreatDistrictSlot)'),
    *fixed_district('entrepot', f'{W}.GetGUIEntrepotDistrict', 'Distrito de entrepot',
                    f'And({WITH_DISTRICTS}, {W}.HasEntrepotDistrictSlot)'),
    Rows('district_rows', DISTRICTS_MODEL, "''", available=WITH_DISTRICTS,
         variants=tuple(Variant(condition, text, detail, open_district('GUIDistrictItem'))
                        for _, condition, text, detail in district_states('GUIDistrictItem', DISTRICT_LABEL)),
         ctrl=(cancel_district('GUIDistrictItem'),)),
)

CATEGORIES = (
    Category('summary', "'Resumen'", SUMMARY),
    Category('stats', "'Estadísticas y modificadores del condado'", STATS),
    Category('baronies', "'Baronías'", BARONIES, empty="'Sin baronías.'"),
    Category('holding', "'Posesión seleccionada'", HOLDING),
    Category('districts', "'Distritos'", DISTRICTS, empty="'Sin distritos.'"),
)


class CountySheet(Sheet):
    """Izquierda y Derecha cambian de baronía con el botón de pestaña nativo de cada una."""

    def variables(self) -> tuple[str, ...]:
        return super().variables() + (self.v('sel'), *BD.variables)

    def extra_keys(self) -> str:
        sel, live = self.v('sel'), self.live
        selected = 'GUICountyHolding.IsSelected'
        # Cada baronía anota su posición cuando está seleccionada; los botones de la anterior y la siguiente
        # solo existen con la vecina marcada, así que pulsan su propio GUICountyHolding.OnClick.
        is_next = f"EqualTo_string({self.g('sel')}, IntToString(Subtract_int32({INDEX}, {ONE})))"
        is_previous = f"EqualTo_string({self.g('sel')}, IntToString(Add_int32({INDEX}, {ONE})))"
        click = ('onclick = "[GUICountyHolding.OnClick]"\n'
                 "        onclick = \"[PdxGuiTriggerAllAnimations('holding_view_refresh')]\"")
        # El cursor vuelve al primer dato de la posesión: la lista de casillas cambia con la baronía y un
        # cursor en una casilla que ya no existe dejaría la hoja sin respuesta.
        # 0.9.0: una baronía sin titular no tiene «barony» sino «barony_free»; el cursor en un dato oculto dejaba
        # el cambio de baronía en silencio (prueba del jugador del 5 de diciembre de 2026, Bangor).
        move = self.move("'holding'", "Select_CString(GUICountyHolding.GetHolding.GetProvince.GetTitle.HasHolder, "
                                      "'barony', 'barony_free')", notice="'category'")
        first = f'And({selected}, EqualTo_int32({INDEX}, {ZERO}))'
        last = f'And({selected}, Not({more(HOLDING_MODEL)}))'
        edge = lambda text: [(self.v('said'), f"'{text}'")]
        body = (
            f'''widget = {{ name = {self.p}sel_writer size = {{ 1 1 }} alwaystransparent = yes
            {tick(self.p + 'sel_writer', set_value(sel, f"Select_CString({selected}, IntToString({INDEX}), {get(sel)})"))}
        }}''' +
            self.button(f'{self.p}barony_next', '_right', f'And({live}, And({PLAIN}, {is_next}))',
                        move, click) +
            self.button(f'{self.p}barony_previous', '_left', f'And({live}, And({PLAIN}, {is_previous}))', move, click) +
            self.button(f'{self.p}barony_last', '_right', f'And({live}, And({PLAIN}, {last}))', edge('Última baronía.')) +
            self.button(f'{self.p}barony_first', '_left', f'And({live}, And({PLAIN}, {first}))', edge('Primera baronía.')))
        return f'''widget = {{ name = {self.p}barony_keys size = {{ 1 1 }} alwaystransparent = yes
        datamodel = "[{HOLDING_MODEL}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {body}
        }} }}
    }}'''


SHEET = CountySheet(
    **sheet_options(SPEC), root=W, root_widget='aac_county_sheet', identity=f'{T}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    # 0.9.0: en CK3 1.21 la construcción es la subventana district_view de holding_view, hecha con tipos del archivo.
    foreign_roots=('holding_tracks_view', 'holding_type_selection_view', 'district_view', 'window_county_sub_window',
                   'hbox_track_item_action_row', 'button_building_track_current_standard'))
VARIABLES = SHEET.variables()
MARKERS = ('datamodel = "[HoldingView.GetCountyHoldings]"', 'onclick = "[GUICountyHolding.OnClick]"',
           'datamodel = "[HoldingView.GetHoldingStatuses]"', 'datamodel = "[HoldingView.GetDistricts]"',
           'onclick = "[GUIDistrictItem.OnClick]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    # La ventana es la de county_view: la lectura de provincias y las tres hojas del archivo, adaptadas juntas.
    import county_view
    return main_tab_sheet.adapt_hud(hud, SHEET, session), county_view.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'barony': 'Izquierda/Derecha (baronía anterior o siguiente)',
                                              'confirm': 'Intro (elegir baronía; ficha del titular)'})
