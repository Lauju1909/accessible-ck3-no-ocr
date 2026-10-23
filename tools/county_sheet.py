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
from gui_expr import ONE, PLAIN, INDEX, any_of, balance, more, num, plus, tick, whole, decimal
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import get, join, set_value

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
SLOTS_MODEL = f'{W}.GetBuildings'
HAS_HOLDING = f'{W}.HasHolding'
MODIFIER_DETAIL = 'ModifierItem.GetStaticModifier.GetDescWithEffects'
ZERO = "'(int32)0'"


def hundredths(value: str) -> str:
    """Dos decimales, como el formato nativo |2= de los impuestos («1,37»)."""
    h = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    fraction = f"Modulo_int32(Abs_int32({h}), '(int32)100')"
    return join([f"Select_CString(LessThan_int32({h}, {ZERO}), '-', '')",
                 f"IntToString(Divide_int32(Abs_int32({h}), '(int32)100'))", "','",
                 f"Select_CString(LessThan_int32({fraction}, '(int32)10'), '0', '')", f'IntToString({fraction})'])


def after(prefix: str, value: str) -> str:
    """«, texto» solo con el valor no vacío."""
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


# --- Estadísticas y modificadores del condado ---
# Los desgloses (ValueBreakdown) son la lista que el juego muestra al pasar el ratón: se despliegan con Intro sobre su dato.
BREAKDOWNS = f'{W}.AccessCountyBreakdowns'
CONTROL_CHANGE = f'{BREAKDOWNS}.AccessControl({C}.Self)'
DEVELOPMENT_CHANGE = f'{BREAKDOWNS}.AccessDevelopmentChange({C}.Self)'
OPINION = f'{BREAKDOWNS}.AccessOpinion({C}.Self)'
PLAGUE = f'{W}.AccessPlagueResistanceBreakdown'
FERTILITY_CHANGE = f'{BREAKDOWNS}.AccessFertilityChange({C}.Self)'
BD = Breakdowns('aac_co_ex_', ('control', 'development', 'opinion', 'plague', 'fertility'))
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
    Scalar('control', join(["'Control: '", f'{C}.GetControlLevel',
                            f"Select_CString({CONTROL_SHOWN}, Concatenate(' (', Concatenate({CONTROL_CHANGE}.GetValue, ' al mes)')), '')",
                            hint('control')]),
           detail=join(["'Control del condado: '", f'{C}.GetControlLevelOutOfMax', "'. '", f'{C}.GetCountyControlEffectsDesc']),
           action=expander('control')),
    breakdown_rows('control', CONTROL_CHANGE),
    Scalar('development', join(["'Desarrollo: '", num(f'{C}.GetDevelopmentLevel'), "'. '",
                                f'{C}.GetDevelopmentProgressOutOfMax', hint('development')]),
           detail=join(["'Desarrollo: '", num(f'{C}.GetDevelopmentLevel'), "' de 100. '",
                        f'{C}.GetDevelopmentProgressOutOfMax', "'. '", f'{C}.GetCountyDevelopmentEffectsDesc']),
           action=expander('development')),
    breakdown_rows('development', DEVELOPMENT_CHANGE),
    Scalar('opinion', join(["'Opinión popular: '", f'{OPINION}.GetValue', hint('opinion')]),
           detail=join(["'Opinión popular del condado hacia ti: '", f'{OPINION}.GetValue']), action=expander('opinion')),
    breakdown_rows('opinion', OPINION),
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
                    f"Select_CString({BARONY}.CanConstructAnyBuilding(GetPlayer), ', se puede construir un edificio', '')",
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
    # HOLDING_TERRAIN_TOTAL_TOOLTIP, VIEW_MAA_ORIGIN_TT, SHOW_MAA_ORIGIN_TT y PROVINCE_VIEW_TOOLTIP_WINTER.
    ('HoldingStatus.IsTerrainType', join(["'Terreno: '", 'HoldingStatus.GetTerrainType.GetName']),
     join([f'{P}.GetTerrain.GetNameNoTooltip', "'. '", f'{P}.GetTerrainTooltipFor(GetPlayer)'])),
    ('HoldingStatus.IsMAAOriginHere', join(["'Hombres de armas acantonados aquí: '", 'HoldingStatus.GetMAAOriginHere.GetName']),
     join(["'Regimiento acantonado: '", 'HoldingStatus.GetMAAOriginHere.GetName', "'. Se ve en el Ejército (F3).'"])),
    ('HoldingStatus.IsMAATypeOriginHere', join(["'Puede acantonarse aquí: '", 'HoldingStatus.GetMAATypeOriginHere.GetName']),
     join([f'{P}.GetTitle.GetHolder.GetUINameNoTooltip', "' tiene acantonado un regimiento de '",
           f'{P}.GetMaaOriginHere.GetName', "' en esta posesión.'"])),
    ('HoldingStatus.IsWinterLevel',
     f"Select_CString(EqualTo_int32(HoldingStatus.GetWinterLevel, {ONE}), 'Invierno leve', "
     f"Select_CString(EqualTo_int32(HoldingStatus.GetWinterLevel, '(int32)2'), 'Invierno normal', 'Invierno duro'))",
     join(["'Severidad invernal: '", f'{P}.GetWinterSeverityName', "'. '", f'{P}.GetWinterEffectsDesc'])),
    ('HoldingStatus.IsEpidemic', join(["'Epidemia: '", 'HoldingStatus.GetEpidemic.GetName']),
     join(['HoldingStatus.GetEpidemic.GetName', "'. Probabilidad de contraerla en '",
           f'{P}.GetTitle.GetNameNoTierNoTooltip'])),
    ('HoldingStatus.IsLegend', join(["'Leyenda: '", 'HoldingStatus.GetLegend.GetName']),
     'HoldingStatus.GetLegend.GetName'),
    ('HoldingStatus.IsTimedModifier', 'HoldingStatus.GetTimedModifier.GetName',
     'HoldingStatus.GetTimedModifier.GetStaticModifier.GetDescWithEffects'),
)
STATUS_ROWS = Rows('status_rows', f'{W}.GetHoldingStatuses', "''",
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
    STATUS_ROWS,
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
    Scalar('tax', join(["'Impuesto: '", hundredths(f'{H}.GetIncome')]), f'And({HAS_HOLDING}, Not({BARTER}))',
           f'{H}.GetTaxTooltip'),
    Scalar('barter', join(["'Bienes de trueque: '", hundredths(f'{H}.GetBarterGoodsIncome')]),
           f'And({HAS_HOLDING}, {BARTER})', f'{H}.GetBarterGoodsIncomeTooltip'),
    Scalar('loot', join(["'Botín: '", whole(f'{H}.GetProvince.GetLoot')]), HAS_HOLDING, f'{H}.GetProvince.GetLootTooltip'),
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
    Scalar('constructing', join(["'Construyendo una posesión, queda '", f"{W}.GetConstructionTimeLeftForSlot('(int32)0')",
                                 f"Select_CString({W}.CanCancelConstruction, '. Ctrl+Intro: cancelar la construcción', '')"]),
           f'And(Not({HAS_HOLDING}), {W}.IsBeingConstructed)', f'{W}.GetHoldingUnderConstructionTooltip',
           ctrl=(Act(f'{W}.CancelHoldingConstruction', enabled=f'{W}.CanCancelConstruction',
                     reason="'No se puede cancelar ahora'", reread=False, said="'Construcción cancelada'"),)),
    Scalar('vacant', join(["'Baronía sin posesión'",
                           f"Select_CString({W}.CanNewHoldingBeConstructed, ', se puede construir una. Intro: elegir el tipo', "
                           f"', no se puede construir ahora')"]),
           f'And(Not({HAS_HOLDING}), Not({W}.IsBeingConstructed))', f'{W}.GetHoldingConstructionTooltip',
           action=Act(f'{W}.OnConstructHoldingClick', enabled=f'And({W}.CanNewHoldingBeConstructed, Not({W}.IsSelectingHoldingType))',
                      reason=f'{W}.GetHoldingConstructionTooltip', reread=False)),
)


# --- Edificios ---
def open_slot(item: str) -> Act:
    """Intro: el clic de la casilla (GUIBuildingItem.OnClick); la vista de construcción tiene su hoja."""
    return Act(f'{item}.OnClick', enabled=f'{item}.IsBuildingButtonEnabled', reason=f'{item}.GetTooltip', reread=False)


def slot_states(item: str, label: str, shown: str = "'(bool)yes'") -> list[tuple[str, str, str, str]]:
    """(sufijo, condición, texto, detalle) de una casilla de edificio según su estado (GUIBuildingItem).

    Ninguna rama lee el edificio de una casilla que no lo tiene: arruinada, en construcción (sin nombre; el
    tooltip lo dice) y vacía no llaman a GetCurrentOrConstrucingBuilding.
    """
    ruined = f'{item}.IsBuildingRuined'
    constructing = f'And(Not({ruined}), {item}.IsConstructing)'
    idle = f'And(Not({ruined}), Not({item}.IsConstructing))'
    built = f'And({idle}, {item}.HasLevel)'
    building = f'{item}.GetCurrentOrConstrucingBuilding'
    name = join([f'{building}.GetNameNoTooltip', "', nivel '", num(f'{building}.GetLevel')])
    tooltip = f'{item}.GetTooltip'
    hint = f"Select_CString({item}.IsBuildingButtonEnabled, '. Intro: abrir', '')"
    return [
        ('ruined', ruined, join([label, "'en ruinas'", hint]), f'{item}.GetBuildingRuinedDesc'),
        ('building', constructing, join([label, "'en construcción'", hint]), tooltip),
        ('disabled', f'And({built}, {item}.IsBuildingDisabled)',
         join([label, name, "', desactivado: '", f'{item}.GetBuildingDisabledDesc', hint]), tooltip),
        ('built', f'And({built}, Not({item}.IsBuildingDisabled))',
         join([label, name, f"Select_CString({item}.CanUpgrade, ', se puede mejorar', '')", hint]), tooltip),
        ('empty', f'And({idle}, Not({item}.HasLevel))',
         join([label, "'casilla vacía'", f"Select_CString({item}.HasPotentialBuilding, ', se puede construir', '')", hint]),
         tooltip),
    ]


def fixed_slot(key: str, item: str, label: str, shown: str) -> tuple[Scalar, ...]:
    """Casillas fijas: el texto y la acción dentro del datacontext del GUIBuildingItem (Scalar.context), la disponibilidad
    en cadena. Intro sobre el edificio principal cerró el juego cuando se llamaba a OnClick sobre el resultado temporal."""
    chained = slot_states(item, f"'{label}: '")
    named = slot_states('GUIBuildingItem', f"'{label}: '")
    return tuple(Scalar(f'{key}_{suffix}', text, f'And({shown}, {condition})', detail, action=open_slot('GUIBuildingItem'),
                        lazy=True, context=item)
                 for (suffix, condition, _, _), (_, _, text, detail) in zip(chained, named))


WITH_BUILDINGS = f"And({HAS_HOLDING}, Not({H}.GetType.HasParameter('no_buildings')))"
SLOT_LABEL = join(["'Casilla '", plus(), "': '"])
BUILDINGS = (
    *fixed_slot('main', f'{W}.GetGUIHoldingBuilding', 'Edificio principal', WITH_BUILDINGS),
    *fixed_slot('duchy', f'{W}.GetGUIDuchyCapitalBuilding', 'Edificio de capital ducal', f'{W}.HasDuchyCapitalBuildingSlot'),
    *fixed_slot('special', f'{W}.GetGUISpecialBuilding', 'Edificio especial', f'{W}.HasSpecialBuildingSlot'),
    *fixed_slot('great', f'{W}.GetGUIGreatBuilding', 'Gran edificio', f'{W}.HasGreatBuildingSlot'),
    Rows('slot_rows', SLOTS_MODEL, "''", available=WITH_BUILDINGS,
         variants=tuple(Variant(condition, text, detail, open_slot('GUIBuildingItem'))
                        for _, condition, text, detail in slot_states('GUIBuildingItem', SLOT_LABEL))),
)

CATEGORIES = (
    Category('summary', "'Resumen'", SUMMARY),
    Category('stats', "'Estadísticas y modificadores del condado'", STATS),
    Category('baronies', "'Baronías'", BARONIES, empty="'Sin baronías.'"),
    Category('holding', "'Posesión seleccionada'", HOLDING),
    Category('buildings', "'Edificios'", BUILDINGS, empty="'Sin casillas de edificio.'"),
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
        move = self.move("'holding'", "'barony'", notice="'category'")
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
    foreign_roots=('holding_tracks_view', 'holding_type_selection_view'))
VARIABLES = SHEET.variables()
MARKERS = ('datamodel = "[HoldingView.GetCountyHoldings]"', 'onclick = "[GUICountyHolding.OnClick]"',
           'datamodel = "[HoldingView.GetBuildings]"', 'datamodel = "[HoldingView.GetHoldingStatuses]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    # La ventana es la de county_view: la lectura de provincias y las tres hojas del archivo, adaptadas juntas.
    import county_view
    return main_tab_sheet.adapt_hud(hud, SHEET, session), county_view.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'barony': 'Izquierda/Derecha (baronía anterior o siguiente)',
                                              'confirm': 'Intro (elegir baronía; ficha del titular)'})
