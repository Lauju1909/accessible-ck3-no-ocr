"""Construcción en un distrito (subventana district_view de holding_view, window_county_view.gui) con el motor de hojas
(0.5.2, AACCB1; portada a CK3 1.21 en 0.9.0).

CK3 1.21 cambió las casillas de edificio por distritos y la construcción por una cola de obras. Intro sobre un distrito
de la vista de condado (`GUIDistrictItem.OnClick`, categoría Distritos de county_sheet) abre la subventana
`window_county_sub_window` (`HoldingView.IsBuildingTracksViewShown`), que tiene cuatro estados; cada uno es una categoría
de la hoja y Re Pág/Av Pág pasa entre las que haya:
- **Distrito** (sin elegir uno nuevo): el nombre del distrito, sus casillas ocupadas, el edificio principal y las demás
  casillas de edificio (`GetNonPrimaryBuildingItems`). Intro sobre un edificio lo elige (`GUIBuildingItem.OnClick`) y
  abre «Edificio»; sobre una casilla vacía abre «Edificios posibles». Reemplazar el distrito y cerrar, con Intro.
- **Edificio** (`IsSelectingConstruction`, el `GUITrackItem` de `HoldingView.GetTrack`): niveles, descripción, efectos,
  costes con su desglose y las acciones con Ctrl+Intro: construir o mejorar (o ponerlo en cola si hay otra obra),
  cancelar, reemplazar y reconstruir un gran edificio.
- **Distritos posibles** (`IsSelectingNewDistrict`/`IsReplacingDistrict`): cada distrito con su coste y su tiempo;
  Ctrl+Intro lo construye o lo pone en cola (`GUIPotentialDistrictItem.Queue`).
- **Edificios posibles** (`IsSelectingNewBuilding`/`IsReplacingBuilding`): los que se pueden construir (Ctrl+Intro, igual)
  y los aún bloqueados; Intro sobre «Volver» regresa al distrito.

Mayús+V lee el tooltip del juego de cada elemento. La ventana no tiene `_show` propio (es un tipo del archivo): la hoja la
detecta con un latido dentro de ella. Mientras está abierta, la vista de condado cede el foco (va antes en el registro).
"""
from __future__ import annotations

from dataclasses import replace
from itertools import product
from pathlib import Path

import campaign_sheets
import main_tab_sheet
from breakdown_parts import Breakdowns
from gui_expr import num, plus
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('county_building')
SOURCE = 'game/gui/window_county_view.gui'
ROOT = 'district_view'          # widgetid de la instancia de window_county_sub_window dentro de holding_view
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HoldingView'
TR = f'{W}.GetTrack'
PROVINCE = f'{W}.GetProvince'
YES = "'(bool)yes'"
BD = Breakdowns('aac_cb_ex_', ('cost', 'prestige', 'piety', 'time', 'next_cost', 'next_prestige', 'next_piety', 'next_time'))
CLOSE = f'{W}.CloseTracksView'

# --- Estados de la subventana (window_county_sub_window y vbox_construct_new_*) ---
# La subventana vive dentro de holding_view y se crea con ella aunque esté oculta: todo estado exige SHOWN para que el
# ciclo de creación no abra la hoja ni le robe el foco a la ficha del condado.
SHOWN = f'{W}.IsBuildingTracksViewShown'
_NEW_DISTRICT = f'Or({W}.IsSelectingNewDistrict, {W}.IsReplacingDistrict)'
_NEW_BUILDING = f'Or({W}.IsSelectingNewBuilding, {W}.IsReplacingBuilding)'
NEW_DISTRICT = f'And({SHOWN}, {_NEW_DISTRICT})'
NEW_BUILDING = f'And({SHOWN}, {_NEW_BUILDING})'
IN_TRACK = f'And({SHOWN}, {W}.IsSelectingConstruction)'
IN_DISTRICT = f'And({SHOWN}, Not(Or({W}.IsViewingNewDistrict, Or({_NEW_DISTRICT}, {_NEW_BUILDING}))))'


def available(*conditions: str) -> str:
    result = conditions[-1]
    for condition in reversed(conditions[:-1]):
        result = f'And({condition}, {result})'
    return result


def name_of(building_type: str) -> str:
    return f'{building_type}.CalcTriggeredNameNoTooltip({PROVINCE})'


def effects(building_type: str) -> str:
    return f'{building_type}.GetEffectDescriptionAtProvinceWithoutNeedsOrMarketEffect(GetPlayer.Self, {PROVINCE})'


# --- Distrito: edificio principal y casillas ---
B = 'GUIBuildingItem'


def building_states(label: str) -> tuple[Variant, ...]:
    """Una casilla de edificio de un distrito (widget_building_item_draggable_slot) según su estado.

    Solo la casilla con edificio lee su nombre: la vacía, la encolada y la que está en obras se describen con su tooltip.
    """
    empty = f'And(Not({B}.HasBuilding), And(Not({B}.IsInQueue), Not({B}.IsConstructing)))'
    queued = f'{B}.IsInQueue'
    building = f'And(Not({B}.IsInQueue), {B}.IsConstructing)'
    built = f'And({B}.HasBuilding, And(Not({B}.IsInQueue), Not({B}.IsConstructing)))'
    tooltip = f'{B}.GetTooltip'
    open_ = Act(f'{B}.OnClick', reread=False)
    return (
        Variant(empty, join([label, "'casilla vacía'",
                             f"Select_CString({B}.CanConstructAnyBuildingImmediately, ', se puede construir ya', '')",
                             f"Select_CString({B}.IsBuildingButtonEnabled, '. Intro: elegir un edificio', ', no disponible')"]),
                tooltip, Act(f'{B}.OnClick', enabled=f'{B}.IsBuildingButtonEnabled', reason=tooltip, reread=False)),
        Variant(queued, join([label, "'obra en cola. Intro: abrir'"]), tooltip, open_),
        Variant(building, join([label, "'en construcción. Intro: abrir'"]), tooltip, open_),
        Variant(built, join([label, f'{B}.GetCurrentOrConstrucingBuilding.GetNameNoTooltip',
                             f"Select_CString({B}.IsBuildingDisabled, ', desactivado', '')",
                             f"Select_CString({B}.CanUpgradeImmediately, ', se puede mejorar ya', '')",
                             f"Select_CString({B}.IsRecommendedConstruction, ', recomendado', '')", "'. Intro: abrir'"]),
                tooltip, open_),
    )


DISTRICT = (
    Scalar('district_name', join([name_of(f'{W}.GetViewedDistrictType'), "'. Casillas de edificio ocupadas: '",
                                  num(f'{W}.CalcNumOccupiedBuildSlots'), "' de '", num(f'{W}.EstimateTotalNumAvailableBuildSlots')]),
           IN_DISTRICT),
    # El edificio principal es el primero de GetBuildingItems (la ventana solo muestra de ese modelo el principal).
    Rows('primary', f"DataModelFirst({W}.GetBuildingItems, '(int32)1')", "''", available=IN_DISTRICT,
         variants=building_states("'Edificio principal: '"), lazy=True),
    Rows('building_rows', f'{W}.GetNonPrimaryBuildingItems', "''", available=IN_DISTRICT,
         variants=building_states(join(["'Casilla '", plus(), "': '"])), lazy=True),
    Scalar('replace_district', "'Reemplazar el distrito. Intro: elegir otro'",
           available(IN_DISTRICT, f'{W}.CanReplaceDistrict', f'Not(And({TR}.IsCurrentBuildingSelected, {TR}.CanReplace))'),
           "Localize('REPLACE_DISTRICT_TOOLTIP')", action=Act(f'{W}.OnReplaceDistrict', reread=False)),
    Scalar('close', "'Cerrar la construcción. Intro: cerrar'", IN_DISTRICT, action=Act(CLOSE, reread=False)),
)


# --- Distritos y edificios posibles: coste y tiempo de cada uno (potential_item_costs) ---
def potential_costs(item: str, potential: str, name: str, detail: str, extra: str) -> tuple[Variant, ...]:
    """Un productor por combinación de costes (oro, prestigio y piedad): un coste ausente no se lee.

    `item` es el GUIPotentialDistrictItem o GUIPotentialBuildingItem y `potential` su GUIPotentialItem.
    """
    variants = []
    for gold, prestige, piety in product((True, False), repeat=3):
        condition = None
        for present, flag in ((gold, f'{potential}.HasCost'), (prestige, f'{potential}.HasPrestigeCost'),
                              (piety, f'{potential}.HasPietyCost')):
            part = flag if present else f'Not({flag})'
            condition = part if condition is None else f'And({condition}, {part})'
        costs = []
        if gold:
            costs.append(join([f'{potential}.GetGoldCost(GetPlayer.Self).GetValue',
                               f"Select_CString({potential}.CanAffordCost(GetPlayer.Self), '', ' (no puedes pagarlo)')"]))
        for present, kind, wallet in ((prestige, 'Prestige', 'GetPlayer.GetPrestige'), (piety, 'Piety', 'GetPlayer.GetPiety')):
            if present:
                value = f'{potential}.Get{kind}Cost(GetPlayer.Self)'
                word = 'prestigio' if kind == 'Prestige' else 'piedad'
                costs.append(join([f'{value}.GetValue', f"' de {word}'",
                                   f"Select_CString(LessThan_CFixedPoint({wallet}, {value}.GetFixedPointValue), ' (no te alcanza)', '')"]))
        cost = join(["', coste '", join([part if i == 0 else join(["' y '", part]) for i, part in enumerate(costs)])]) \
            if costs else "', sin coste'"
        text = join([name, cost, "', tiempo '", f'{potential}.GetConstructionTime.GetValue',
                     f"Select_CString({potential}.IsRecommendedConstruction, ', recomendado', '')",
                     f"Select_CString({item}.CanConstruct, '. Ctrl+Intro: construir', "
                     f"Select_CString({item}.CanQueue, '. Ctrl+Intro: poner en cola', '. No se puede construir ahora'))",
                     extra])
        variants.append(Variant(condition, text, detail))
    return tuple(variants)


def queue(item: str, name: str, clear: str) -> Act:
    """START_CONSTRUCTION y QUEUE_CONSTRUCTION: el mismo Queue; empieza la obra si se puede y si no la encola."""
    return Act(f'{item}.Queue', enabled=f'Or({item}.CanConstruct, {item}.CanQueue)', reason=f'{item}.GetTooltip(GetPlayer.Self)',
               then=(f"GetVariableSystem.Clear('{clear}')",), reread=False,
               said=join([f"Select_CString({item}.CanConstruct, 'Construcción iniciada: ', 'Obra en cola: ')", name]))


PD = 'GUIPotentialDistrictItem'
PD_POTENTIAL = f'{PD}.AccessAsPotentialItem'
PD_NAME = name_of(f'{PD}.GetDistrictType')
NEW_DISTRICTS = (
    Scalar('nd_title', join([f'{W}.GetTracksViewLabel', "'. '", f'{W}.GetTracksViewPrompt']), NEW_DISTRICT),
    Rows('potential_districts', f'{W}.GetPotentialDistricts', "''", available=NEW_DISTRICT, lazy=True,
         variants=potential_costs(PD, PD_POTENTIAL, PD_NAME,
                                  join([f'{PD}.GetTooltip(GetPlayer.Self)', "'. '", f'{PD}.GetDistrictType.GetGameplayDescription']),
                                  "''"),
         ctrl=(queue(PD, PD_NAME, 'selected_potential_district'),)),
    Scalar('nd_close', "'Cerrar la construcción. Intro: cerrar'", NEW_DISTRICT, action=Act(CLOSE, reread=False)),
)

PB = 'GUIPotentialBuildingItem'
PB_POTENTIAL = f'{PB}.AccessAsPotentialItem'
PB_TYPE = f'{PB_POTENTIAL}.GetBuilding'
PB_NAME = name_of(PB_TYPE)
PB_DETAIL = join([f'{PB}.GetTooltip(GetPlayer.Self)', "'. '", f'{PB_TYPE}.GetDescription', "'. '", effects(PB_TYPE)])
NEW_BUILDINGS = (
    Scalar('nb_title', join([f'{W}.GetTracksViewLabel', "'. '", f'{W}.GetTracksViewPrompt']), NEW_BUILDING),
    Scalar('nb_empty', "Localize('NO_POTENTIAL_BUILDINGS_WARNING')", available(NEW_BUILDING, f'IsDataModelEmpty({W}.GetPotentialBuildings)')),
    Rows('potential_buildings', f'{W}.GetPotentialBuildings', "''", available=NEW_BUILDING, lazy=True,
         variants=potential_costs(PB, PB_POTENTIAL, PB_NAME, PB_DETAIL, "''"),
         ctrl=(queue(PB, PB_NAME, 'selected_potential_building'),)),
    # FUTURE_POSSIBLE_BUILDINGS: los que aún no se pueden construir; el tooltip dice por qué.
    Rows('locked_buildings', f'{W}.GetLockedBuildings', join([PB_NAME, "', aún no disponible'"]), PB_DETAIL,
         available=NEW_BUILDING),
    Scalar('nb_back', "'Volver al distrito. Intro: volver'", available(NEW_BUILDING, f'{W}.IsSelectingNewBuilding'),
           action=Act(f'{W}.ReturnToDistrictView', reread=False)),
    Scalar('nb_close', "'Cerrar la construcción. Intro: cerrar'", NEW_BUILDING, action=Act(CLOSE, reread=False)),
)

# --- Edificio elegido: niveles, descripción, costes y acciones (GetTrack, hbox_track_item_action_row) ---
SELECTED = f'{TR}.GetSelectedBuilding'
CURRENT = f'{TR}.GetCurrentBuilding'
NEXT = f'{TR}.GetNextBuilding'
LEVEL_ITEM = 'BuildingLevelItem'
LEVEL_TEXT = join([f'{LEVEL_ITEM}.GetTooltip(GetPlayer.Self)',
                   f"Select_CString({LEVEL_ITEM}.IsSelected, ', seleccionado', '. Intro: elegirlo')"])
SELECT_LEVEL = Act(f'{LEVEL_ITEM}.OnClick')
FIRST_LEVEL = f"EqualTo_int32({NEXT}.GetLevel, '(int32)1')"
CAN_BUILD = f'{TR}.CanConstructNextBuilding'
CAN_QUEUE = f'{TR}.CanQueueNextBuilding'
ONLY_QUEUE = f'And({CAN_QUEUE}, And(Not({CAN_BUILD}), Not({TR}.UpgradesViaGreatProject)))'
CONSTRUCT_SHOWN = available(f'{TR}.HasNextBuilding', f'Not({TR}.IsUpgradingWithGreatProject)', f'Not({TR}.IsGreatBuildingRuined)',
                            f'Not({TR}.IsSponsorConstructionVisible)')
NEXT_COSTS_SHOWN = f'And({TR}.HasNextBuilding, Not({TR}.IsGreatBuildingRuined))'
SELECTED_COSTS_SHOWN = (f"And(And(GreaterThan_int32({SELECTED}.GetLevel, {CURRENT}.GetLevel), "
                        f"GreaterThan_int32({SELECTED}.GetLevel, '(int32)1')), Not({TR}.IsNextBuildingSelected))")
NEXT_TOOLTIP = f'{TR}.GetNextBuildingTooltip(GetPlayer.Self)'


def cost_scalars(prefix: str, label: dict[str, str], shown: str, fields: dict[str, tuple[str | None, str, str | None, str | None]]) -> tuple:
    """Coste, prestigio, piedad y tiempo de un edificio: cada uno con su desglose y avisos de lo que no alcanza."""
    scalars = []
    for key, (has, source, wallet, afford) in fields.items():
        name = f'{prefix}{key}'
        short = "''"
        if afford:
            short = f"Select_CString({afford}, '', ' (no puedes pagarlo)')"
        elif wallet:
            short = f"Select_CString(LessThan_CFixedPoint({wallet}, {source}.GetFixedPointValue), ' (no te alcanza)', '')"
        condition = available(IN_TRACK, shown, has) if has else available(IN_TRACK, shown)
        scalars.append(Scalar(name, join([f"'{label[key]}: '", f'{source}.GetValue', short, BD.hint(name)]), condition,
                              action=BD.act(name)))
        scalars.append(BD.rows(name, source, condition))
    return tuple(scalars)


LABELS = {'cost': 'Coste', 'prestige': 'Coste de prestigio', 'piety': 'Coste de piedad', 'time': 'Tiempo de construcción'}
SELECTED_COSTS = cost_scalars('', LABELS, SELECTED_COSTS_SHOWN, {
    'cost': (f'{TR}.HasSelectedCost', f'{TR}.GetSelectedCost(GetPlayer.Self)', None, f'{TR}.CanAffordSelectedCost(GetPlayer.Self)'),
    'prestige': (f'{TR}.HasSelectedPrestigeCost', f'{TR}.GetSelectedPrestigeCost', 'GetPlayer.GetPrestige', None),
    'piety': (f'{TR}.HasSelectedPietyCost', f'{TR}.GetSelectedPietyCost', 'GetPlayer.GetPiety', None),
    'time': (None, f'{TR}.GetSelectedConstructionTime', None, None)})
NEXT_COSTS = cost_scalars('next_', {k: f'{v} del siguiente nivel' for k, v in LABELS.items()}, NEXT_COSTS_SHOWN, {
    'cost': (f'{TR}.HasNextGoldCost', f'{TR}.GetNextGoldCost(GetPlayer.Self)', None, f'{TR}.CanAffordNextCost(GetPlayer.Self)'),
    'prestige': (f'{TR}.HasNextPrestigeCost', f'{TR}.GetNextPrestigeCost', 'GetPlayer.GetPrestige', None),
    'piety': (f'{TR}.HasNextPietyCost', f'{TR}.GetNextPietyCost', 'GetPlayer.GetPiety', None),
    'time': (f"LessThan_CFixedPoint('(CFixedPoint)0', {TR}.GetNextConstructionTime.GetFixedPointValue)",
             f'{TR}.GetNextConstructionTime', None, None)})
GREAT_REBUILD = f'{PROVINCE}.RebuildGreatDistrict( GetPlayer )'
CONSTRUCT_VERB = (f"Select_CString({ONLY_QUEUE}, 'Poner en cola ', Select_CString({FIRST_LEVEL}, 'Construir ', "
                  f"Select_CString({TR}.UpgradesViaGreatProject, 'Planificar la expansión de ', 'Mejorar a ')))")
TRACK = (
    Scalar('selected', join([name_of(SELECTED), "', nivel '", num(f'{SELECTED}.GetLevel')]), IN_TRACK,
           f'{SELECTED}.GetDescription'),
    Rows('pre_levels', f'{TR}.GetPreLevelItems', LEVEL_TEXT, available=IN_TRACK, action=SELECT_LEVEL),
    Scalar('current', join(["'Edificio actual: '", name_of(CURRENT), "', nivel '", num(f'{CURRENT}.GetLevel'),
                            f"Select_CString({TR}.IsCurrentBuildingSelected, ', seleccionado', '. Intro: elegirlo')"]),
           available(IN_TRACK, f'{TR}.HasCurrentBuilding'), f'{TR}.GetCurrentBuildingTooltip(GetPlayer.Self)',
           action=Act(f'{TR}.OnCurrentBuildingClick')),
    Scalar('next', join(["'Siguiente nivel: '", name_of(NEXT), "', nivel '", num(f'{NEXT}.GetLevel'),
                         f"Select_CString({TR}.IsNextBuildingSelected, ', seleccionado', '. Intro: elegirlo')"]),
           available(IN_TRACK, f'{TR}.HasNextBuilding'), NEXT_TOOLTIP, action=Act(f'{TR}.OnNextBuildingClick')),
    Rows('post_levels', f'{TR}.GetPostLevelItems', LEVEL_TEXT, available=IN_TRACK, action=SELECT_LEVEL),
    Scalar('description', f'{SELECTED}.GetDescription', IN_TRACK),
    Scalar('effects', effects(SELECTED), IN_TRACK),
    *SELECTED_COSTS,
    # 0.9.0 (run f3092a33): como cant_construct de la ventana, solo con un nivel posterior al siguiente elegido (dentro
    # del contenedor de los costes del elegido); con el actual elegido decía «Ya se ha construido» dos veces.
    Scalar('blocked', join(["'No se puede construir ahora: '", f'{TR}.GetSelectedBuildingBlockReasons']),
           available(IN_TRACK, SELECTED_COSTS_SHOWN, f'Not({TR}.CanConstructSelectedBuilding)')),
    Scalar('progress', join(["'En construcción, termina el '", f'{TR}.GetConstructionEndDate', "', queda '",
                             f'{TR}.GetConstructTimeLeft']),
           available(IN_TRACK, f'{TR}.IsConstructing')),
    Scalar('cancel', join(["'Cancelar la construcción'", f"Select_CString({TR}.CanCancel, '. Ctrl+Intro: cancelar', "
                           f"Concatenate('. No disponible: ', {TR}.GetCancelTooltip))"]),
           # 0.9.0 (run f3092a33): abort_button vive dentro de vbox visible = IsConstructing; sin él la fila salía en
           # edificios sin obra, con «Ctrl+Intro: cancelar».
           available(IN_TRACK, f'{TR}.IsConstructing', f'{TR}.CanShowCancel'), f'{TR}.GetCancelTooltip',
           ctrl=(Act(f'{TR}.Cancel', enabled=f'{TR}.CanCancel', reason=f'{TR}.GetCancelTooltip', reread=False,
                     said="'Construcción cancelada'"),)),
    Scalar('replace', join(["'Reemplazar el edificio'", f"Select_CString({TR}.CanReplace, '. Ctrl+Intro: reemplazar', "
                            f"Concatenate('. No disponible: ', {TR}.GetReplaceTooltip))"]),
           available(IN_TRACK, f'{TR}.IsCurrentBuildingSelected', f'{TR}.CanReplace'), f'{TR}.GetReplaceTooltip',
           ctrl=(Act(f'{TR}.Replace', reread=False, said="'Reemplazando el edificio'"),)),
    *NEXT_COSTS,
    Scalar('construct', join([CONSTRUCT_VERB, name_of(NEXT),
                              f"Select_CString({CAN_QUEUE}, '. Ctrl+Intro', Concatenate('. No disponible: ', {NEXT_TOOLTIP}))"]),
           available(IN_TRACK, CONSTRUCT_SHOWN), NEXT_TOOLTIP,
           ctrl=(Act(f'{TR}.OnClick', enabled=CAN_QUEUE, reason=NEXT_TOOLTIP, reread=False,
                     said=join([f"Select_CString({CAN_BUILD}, 'Construcción iniciada: ', 'Obra en cola: ')", name_of(NEXT)])),)),
    Scalar('great_project', "'Ver el gran proyecto de mejora. Intro: abrirlo'",
           available(IN_TRACK, f'{TR}.IsUpgradingWithGreatProject'),
           action=Act(f'{TR}.ShowGreatProjectUpgrade', then=(CLOSE,), reread=False)),
    Scalar('rebuild', join(["'Reconstruir el gran edificio, tiempo '", f'{TR}.GetRebuildConstructionTime',
                            f"Select_CString(IsValidCommand({GREAT_REBUILD}), '. Ctrl+Intro: reconstruir', "
                            f"Concatenate('. No disponible: ', GetCommandDesc({GREAT_REBUILD})))"]),
           available(IN_TRACK, f'{TR}.IsGreatBuildingRuined'), f'GetCommandDesc({GREAT_REBUILD})',
           ctrl=(Act(f'CreateCommandPopup( {GREAT_REBUILD} )', enabled=f'IsValidCommand({GREAT_REBUILD})',
                     reason=f'GetCommandDesc({GREAT_REBUILD})', reread=False),)),
    Scalar('back', "'Volver a la lista de edificios. Intro: volver'",
           available(IN_TRACK, f'And({TR}.HasNextBuilding, And({FIRST_LEVEL}, Not({TR}.IsConstructing)))'),
           action=Act(f'{TR}.GoBack', reread=False)),
)


def named(expression: str) -> str:
    """La expresión dentro del datacontext del GUITrackItem (como la ventana nativa), no en cadena desde HoldingView."""
    return expression.replace(f'{TR}.', 'GUITrackItem.')


def in_context(act: Act) -> Act:
    return replace(act, action=named(act.action), enabled=named(act.enabled), reason=named(act.reason), said=named(act.said),
                   then=tuple(named(t) for t in act.then))


def contextual(item):
    """Los datos del edificio: su texto y sus acciones dentro del datacontext de HoldingView.GetTrack (ver Scalar.context)."""
    if not isinstance(item, Scalar):
        return item
    act = lambda a: in_context(a) if isinstance(a, Act) else (named(a) if isinstance(a, str) else a)
    return replace(item, text=named(item.text), detail=named(item.detail), action=act(item.action),
                   ctrl=tuple(in_context(a) for a in item.ctrl), context=TR, lazy=True)


def lazy(item):
    return replace(item, lazy=True) if isinstance(item, Scalar) else item


# Cada estado es una categoría disponible solo en él; todos los datos son lazy (ninguno se crea antes de existir su estado)
# y los del edificio llaman a las acciones dentro del datacontext del GUITrackItem.
CATEGORIES = (
    Category('district', "'Distrito'", tuple(lazy(s) for s in DISTRICT), available=IN_DISTRICT),
    Category('construction', "'Edificio'", tuple(contextual(s) for s in TRACK), available=IN_TRACK),
    Category('new_district', "'Distritos posibles'", tuple(lazy(s) for s in NEW_DISTRICTS), available=NEW_DISTRICT),
    Category('new_building', "'Edificios posibles'", tuple(lazy(s) for s in NEW_BUILDINGS), available=NEW_BUILDING),
)
# Al cambiar de estado (elegir un edificio, una casilla vacía, volver) la hoja salta a la categoría del estado nuevo.
STATE = (f"Select_CString({NEW_DISTRICT}, 'new_district', Select_CString({NEW_BUILDING}, 'new_building', "
         f"Select_CString({IN_TRACK}, 'construction', 'district')))")
FIRST = (f"Select_CString({NEW_DISTRICT}, 'nd_title', Select_CString({NEW_BUILDING}, 'nb_title', "
         f"Select_CString({IN_TRACK}, 'selected', 'district_name')))")
JUMPS = ((STATE, FIRST, STATE),)
# Construir o mejorar (button_primary y button_tertiary de main_construction_button) toman su onclick y su enabled de la
# plantilla Main_Construction_Button: ceder [GUITrackItem.OnClick] protege la plantilla, que es donde está el onclick.
TEMPLATE = 'Main_Construction_Button'


class DistrictSheet(Sheet):
    beat_condition = SHOWN

    def opening(self) -> tuple[str, str, str]:
        """La hoja abre en la categoría del estado de la subventana (Intro sobre una casilla vacía abre los distritos
        posibles); fuera del distrito anuncia la categoría."""
        return STATE, FIRST, f"Select_CString(EqualTo_string({STATE}, 'district'), 'open', 'category')"

    def in_foreign_root(self, block, source: str = '') -> bool:
        if any(p.key == 'using' and p.value == TEMPLATE for p in block.properties):
            return True
        return super().in_foreign_root(block, source)


SHEET = DistrictSheet(
    **sheet_options(SPEC), root=W, root_widget='aac_county_building_sheet', identity="'county_building'",
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, jumps=JUMPS,
    foreign_roots=('holding_view', 'holding_type_selection_view', 'holding_tracks_view'),
    ceded=('[GUITrackItem.OnClick]', '[GUITrackItem.ShowGreatProjectUpgrade]', f'[CreateCommandPopup( {GREAT_REBUILD} )]',
           '[GUIPotentialDistrictItem.Queue]', '[GUIPotentialBuildingItem.Queue]', '[GUITrackItem.OnCurrentBuildingClick]',
           '[GUITrackItem.OpenSponsorConstructionInteraction]'))
VARIABLES = (*SHEET.variables(), *BD.variables)
MARKERS = ('widgetid = "district_view"', 'datamodel = "[HoldingView.GetPotentialDistricts]"',
           'datamodel = "[HoldingView.GetPotentialBuildings]"', 'datamodel = "[HoldingView.GetNonPrimaryBuildingItems]"',
           'onclick = "[GUITrackItem.OnCurrentBuildingClick]"', 'onclick = "[GUIPotentialDistrictItem.Queue]"',
           'datamodel = "[GUITrackItem.GetPreLevelItems]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import county_view
    return main_tab_sheet.adapt_hud(hud, SHEET, session, beating=True, fresh=True), county_view.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (abrir un edificio, elegir nivel, volver, cerrar)',
                                              'confirm': 'Ctrl+Intro (construir o poner en cola, cancelar, reemplazar)'})
