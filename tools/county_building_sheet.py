"""Construcción de edificios (holding_tracks_view, window_county_view.gui) con el motor de hojas (0.5.2, AACCB1).

La abre Intro sobre una casilla de la vista de condado (`GUIBuildingItem.OnClick`) y tiene dos estados, como la
ventana nativa:
- **Casilla vacía** (`IsSelectingNewBuilding`): la lista de edificios que se pueden construir con su coste y su tiempo.
  Intro abre el detalle de ese edificio (`ShowDetails`); Ctrl+Intro lo construye y cierra la ventana.
- **Edificio** (`IsSelectingBuildingToConstruct`, el `GUITrackItem` de `HoldingView.GetTrack`): los niveles anteriores,
  el actual, el siguiente y los posteriores (Intro elige el nivel), su descripción y efectos, sus costes (con el
  desglose desplegable) y las acciones: construir o mejorar, cancelar, reemplazar y reconstruir un gran edificio
  (Ctrl+Intro); volver a la lista y ver el gran proyecto (Intro).

Mayús+V lee el tooltip del juego de cada elemento. Escape (nativo) cierra la ventana y la vista de condado recupera el foco.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import product
from pathlib import Path

import campaign_sheets
import main_tab_sheet
from breakdown_parts import Breakdowns
from gui_expr import num
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('county_building')
SOURCE = 'game/gui/window_county_view.gui'
ROOT = 'holding_tracks_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HoldingView'
TR = f'{W}.GetTrack'
YES = "'(bool)yes'"
IN_TRACK = f'{W}.IsSelectingBuildingToConstruct'
IN_LIST = f'Not({W}.IsSelectingBuildingToConstruct)'
BD = Breakdowns('aac_cb_ex_', ('cost', 'prestige', 'piety', 'time', 'next_cost', 'next_prestige', 'next_piety', 'next_time'))
CLOSE = f'{W}.CloseSubwindows'

# --- Casilla vacía: edificios que se pueden construir ---
PB = 'GUIPotentialBuildingItem'
BUILDING = f'{PB}.GetBuilding'
EFFECTS_AT_PROVINCE = f'{W}.GetProvince.Self'


def effects(building: str) -> str:
    return f'{building}.GetEffectDescriptionAtProvince( {W}.GetHolder.Self, {EFFECTS_AT_PROVINCE} )'


def list_costs() -> tuple[Variant, ...]:
    """Un productor por combinación de costes que tiene el edificio (oro, prestigio y piedad): un coste ausente no se lee."""
    variants = []
    for gold, prestige, piety in product((True, False), repeat=3):
        flags = [(gold, f'{PB}.HasCost'), (prestige, f'{PB}.HasPrestigeCost'), (piety, f'{PB}.HasPietyCost')]
        condition = None
        for present, flag in flags:
            part = flag if present else f'Not({flag})'
            condition = part if condition is None else f'And({condition}, {part})'
        costs = []
        if gold:
            costs.append(join([f'{PB}.GetCost.GetValue', f"Select_CString({PB}.CanAffordCost(GetPlayer.Self), '', ' (no puedes pagarlo)')"]))
        if prestige:
            costs.append(join([f'{PB}.GetPrestigeCost.GetValue', "' de prestigio'",
                               f"Select_CString(LessThan_CFixedPoint(GetPlayer.GetPrestige, {PB}.GetPrestigeCost.GetFixedPointValue), "
                               f"' (no te alcanza)', '')"]))
        if piety:
            costs.append(join([f'{PB}.GetPietyCost.GetValue', "' de piedad'",
                               f"Select_CString(LessThan_CFixedPoint(GetPlayer.GetPiety, {PB}.GetPietyCost.GetFixedPointValue), "
                               f"' (no te alcanza)', '')"]))
        cost = join(["', coste '", join([part if i == 0 else join(["' y '", part]) for i, part in enumerate(costs)])]) \
            if costs else "', sin coste'"
        text = join([f'{BUILDING}.GetTypeName', cost, "', tiempo '", f'{PB}.GetConstructionTime.GetValue',
                     f"Select_CString({PB}.CanConstruct, '. Ctrl+Intro: construir', '. No se puede construir ahora')",
                     "'. Intro: ver los niveles'"])
        detail = join([f'{PB}.GetTooltip', "'. '", f'{BUILDING}.GetTypeDescription', "'. '", effects(BUILDING)])
        variants.append(Variant(condition, text, detail, Act(f'{PB}.ShowDetails', reread=False)))
    return tuple(variants)


BUILD = Act(f'{PB}.Construct', enabled=f'{PB}.CanConstruct', reason=f'{PB}.GetTooltip', then=(CLOSE,),
            said=join(["'Construyendo: '", f'{BUILDING}.GetTypeName']), reread=False)
NEW = (
    Scalar('list_title', join([f'{W}.GetTracksViewLabel', "'. '", f'{W}.GetTracksViewPrompt']), IN_LIST),
    Scalar('list_empty', "Localize('NO_POTENTIAL_BUILDINGS_WARNING')",
           f'And({IN_LIST}, IsDataModelEmpty({W}.GetPotentialBuildings))'),
    Rows('potential', f'{W}.GetPotentialBuildings', "''", variants=list_costs(), ctrl=(BUILD,), available=IN_LIST, lazy=True),
)

# --- Edificio: niveles, descripción, costes y acciones ---
SELECTED = f'{TR}.GetSelectedBuilding'
CURRENT = f'{TR}.GetCurrentBuilding'
NEXT = f'{TR}.GetNextBuilding'
LEVEL_ITEM = 'BuildingLevelItem'
LEVEL = f'{LEVEL_ITEM}.GetBuilding'
LEVEL_TEXT = join([f'{LEVEL}.GetNameNoTooltip', "', nivel '", num(f'{LEVEL}.GetLevel'),
                   f"Select_CString({LEVEL_ITEM}.IsSelected, ', seleccionado', '. Intro: elegirlo')"])
SELECT_LEVEL = Act(f'{LEVEL_ITEM}.OnClick')
FIRST_LEVEL = f"EqualTo_int32({NEXT}.GetLevel, '(int32)1')"
CAN_BUILD = f'{TR}.CanConstructNextBuilding'
CONSTRUCT_SHOWN = f'And(And({TR}.HasNextBuilding, Not({TR}.IsUpgradingWithGreatProject)), Not({TR}.IsGreatBuildingRuined))'
NEXT_COSTS_SHOWN = f'And({TR}.HasNextBuilding, Not({TR}.IsGreatBuildingRuined))'
SELECTED_COSTS_SHOWN = (f"And(And(GreaterThan_int32({SELECTED}.GetLevel, {CURRENT}.GetLevel), "
                        f"GreaterThan_int32({SELECTED}.GetLevel, '(int32)1')), Not({TR}.IsNextBuildingSelected))")


def available(*conditions: str) -> str:
    result = conditions[-1]
    for condition in reversed(conditions[:-1]):
        result = f'And({condition}, {result})'
    return result


def cost_scalars(prefix: str, label: str, shown: str, fields: dict[str, tuple[str, str, str | None, str | None]]) -> tuple:
    """Coste, prestigio, piedad y tiempo de un edificio: cada uno con su desglose y avisos de lo que no alcanza."""
    scalars = []
    for key, (has, source, wallet, afford) in fields.items():
        name = f'{prefix}{key}'
        short = "''"
        if afford:
            short = f"Select_CString({afford}, '', ' (no puedes pagarlo)')"
        elif wallet:
            short = f"Select_CString(LessThan_CFixedPoint({wallet}, {source}.GetFixedPointValue), ' (no te alcanza)', '')"
        scalars.append(Scalar(name, join([f"'{label[key]}: '", f'{source}.GetValue', short, BD.hint(name)]),
                              available(IN_TRACK, shown, has) if has else available(IN_TRACK, shown),
                              action=BD.act(name)))
        scalars.append(BD.rows(name, source, available(IN_TRACK, shown, has) if has else available(IN_TRACK, shown)))
    return tuple(scalars)


LABELS = {'cost': 'Coste', 'prestige': 'Coste de prestigio', 'piety': 'Coste de piedad', 'time': 'Tiempo de construcción'}
SELECTED_COSTS = cost_scalars('', LABELS, SELECTED_COSTS_SHOWN, {
    'cost': (f'{TR}.HasSelectedCost', f'{TR}.GetSelectedCost', None, f'{TR}.CanAffordSelectedCost(GetPlayer.Self)'),
    'prestige': (f'{TR}.HasSelectedPrestigeCost', f'{TR}.GetSelectedPrestigeCost', 'GetPlayer.GetPrestige', None),
    'piety': (f'{TR}.HasSelectedPietyCost', f'{TR}.GetSelectedPietyCost', 'GetPlayer.GetPiety', None),
    'time': (None, f'{TR}.GetSelectedConstructionTime', None, None)})
NEXT_COSTS = cost_scalars('next_', {k: f'{v} del siguiente nivel' for k, v in LABELS.items()}, NEXT_COSTS_SHOWN, {
    'cost': (f'{TR}.HasNextCost', f'{TR}.GetNextCost', None, f'{TR}.CanAffordNextCost(GetPlayer.Self)'),
    'prestige': (f'{TR}.HasNextPrestigeCost', f'{TR}.GetNextPrestigeCost', 'GetPlayer.GetPrestige', None),
    'piety': (f'{TR}.HasNextPietyCost', f'{TR}.GetNextPietyCost', 'GetPlayer.GetPiety', None),
    'time': (f'LessThan_CFixedPoint(\'(CFixedPoint)0\', {TR}.GetNextConstructionTime.GetFixedPointValue)',
             f'{TR}.GetNextConstructionTime', None, None)})
GREAT_REBUILD = f'{W}.GetProvince.RebuildGreatBuilding( GetPlayer )'
CONSTRUCT_VERB = (f"Select_CString({FIRST_LEVEL}, 'Construir', "
                  f"Select_CString({TR}.UpgradesViaGreatProject, 'Planificar la expansión de', 'Mejorar a'))")
TRACK = (
    Scalar('selected', join([f'{SELECTED}.GetNameNoTooltip', "', '", f'{TR}.GetBuildingTypeText']), IN_TRACK,
           f'{TR}.GetSelectedBuildingTooltip'),
    Rows('pre_levels', f'{TR}.GetPreLevelItems', LEVEL_TEXT, f'{LEVEL_ITEM}.GetTooltip', available=IN_TRACK,
         action=SELECT_LEVEL),
    Scalar('current', join(["'Edificio actual: '", f'{CURRENT}.GetNameNoTooltip', "', nivel '", num(f'{CURRENT}.GetLevel'),
                            f"Select_CString({TR}.IsCurrentBuildingSelected, ', seleccionado', '. Intro: elegirlo')"]),
           available(IN_TRACK, f'{TR}.HasCurrentBuilding'), f'{TR}.GetCurrentBuildingTooltip',
           action=Act(f'{TR}.OnCurrentBuildingClick')),
    Scalar('next', join(["'Siguiente nivel: '", f'{NEXT}.GetNameNoTooltip', "', nivel '", num(f'{NEXT}.GetLevel'),
                         f"Select_CString({TR}.IsNextBuildingSelected, ', seleccionado', '. Intro: elegirlo')"]),
           available(IN_TRACK, f'{TR}.HasNextBuilding'), f'{TR}.GetNextBuildingTooltip',
           action=Act(f'{TR}.OnNextBuildingClick')),
    Rows('post_levels', f'{TR}.GetPostLevelItems', LEVEL_TEXT, f'{LEVEL_ITEM}.GetTooltip', available=IN_TRACK,
         action=SELECT_LEVEL),
    Scalar('description', f'{SELECTED}.GetDescription', IN_TRACK),
    Scalar('effects', effects(SELECTED), IN_TRACK),
    *SELECTED_COSTS,
    Scalar('blocked', join(["'No se puede construir ahora: '", f'{TR}.GetSelectedBuildingBlockReasons']),
           available(IN_TRACK, f'Not({TR}.CanConstructSelectedBuilding)')),
    Scalar('progress', join(["'Construyendo '", f'{TR}.GetConstructingBuilding.GetNameNoTooltip', "', terminará el '",
                             f'{TR}.GetConstructionEndDate', "', queda '", f'{TR}.GetConstructTimeLeft']),
           available(IN_TRACK, f'{TR}.IsConstructing')),
    Scalar('cancel', join(["'Cancelar la construcción'", f"Select_CString({TR}.CanCancel, '. Ctrl+Intro: cancelar', "
                           f"Concatenate('. No disponible: ', {TR}.GetCancelTooltip))"]),
           available(IN_TRACK, f'{TR}.CanShowCancel'), f'{TR}.GetCancelTooltip',
           ctrl=(Act(f'{TR}.Cancel', enabled=f'{TR}.CanCancel', reason=f'{TR}.GetCancelTooltip', reread=False,
                     said="'Construcción cancelada'"),)),
    Scalar('replace', join(["'Reemplazar el edificio'", f"Select_CString({TR}.CanReplace, '. Ctrl+Intro: reemplazar', "
                            f"Concatenate('. No disponible: ', {TR}.GetReplaceTooltip))"]),
           available(IN_TRACK, f'{TR}.IsCurrentBuildingSelected', f'{TR}.CanReplace'), f'{TR}.GetReplaceTooltip',
           ctrl=(Act(f'{TR}.Replace', reread=False, said="'Reemplazando el edificio'"),)),
    *NEXT_COSTS,
    Scalar('construct', join([CONSTRUCT_VERB, "' '", f'{NEXT}.GetNameNoTooltip',
                              f"Select_CString({CAN_BUILD}, '. Ctrl+Intro', Concatenate('. No disponible: ', "
                              f"{TR}.GetNextBuildingTooltip))"]),
           available(IN_TRACK, CONSTRUCT_SHOWN), f'{TR}.GetNextBuildingTooltip',
           ctrl=(Act(f'{TR}.OnClick', enabled=CAN_BUILD, reason=f'{TR}.GetNextBuildingTooltip', then=(CLOSE,),
                     said=join(["'Construyendo: '", f'{NEXT}.GetNameNoTooltip']), reread=False),)),
    Scalar('great_project', "'Ver el gran proyecto de mejora. Intro: abrirlo'",
           available(IN_TRACK, f'{TR}.IsUpgradingWithGreatProject'),
           action=Act(f'{TR}.ShowGreatProjectUpgrade', then=(CLOSE,), reread=False)),
    Scalar('rebuild', join(["'Reconstruir el gran edificio: '", f'{CURRENT}.GetRebuildCostDescription( GetPlayer)',
                            "', tiempo '", f'{TR}.GetRebuildConstructionTime',
                            f"Select_CString(IsValidCommand({GREAT_REBUILD}), '. Ctrl+Intro: reconstruir', "
                            f"Concatenate('. No disponible: ', GetCommandDesc({GREAT_REBUILD})))"]),
           available(IN_TRACK, f'{TR}.IsGreatBuildingRuined'), f'GetCommandDesc({GREAT_REBUILD})',
           ctrl=(Act(f'CreateCommandPopup( {GREAT_REBUILD} )', enabled=f'IsValidCommand({GREAT_REBUILD})',
                     reason=f'GetCommandDesc({GREAT_REBUILD})', reread=False),)),
    Scalar('back', "'Volver a la lista de edificios. Intro: volver'",
           available(IN_TRACK, f'And({FIRST_LEVEL}, Not({TR}.IsConstructing))'),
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


# Una sola categoría: los elementos de cada estado existen solo en él y la hoja abre en el primero que haya.
# Los datos del edificio llaman a las acciones dentro del datacontext y todos son lazy: ninguno se crea hasta que su
# estado existe (ver Scalar.lazy y Scalar.context).
CATEGORIES = (Category('building', "'Construcción de edificio'",
                       (*(replace(s, lazy=True) if isinstance(s, Scalar) else s for s in NEW),
                        *(contextual(s) for s in TRACK))),)
STATE = f"Select_CString({IN_TRACK}, 'track', 'list')"
# Al pasar de la lista al edificio (o a la inversa) el cursor salta al primer elemento del nuevo estado.
JUMPS = ((STATE, f"Select_CString({IN_TRACK}, 'selected', 'list_title')"),)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_county_building_sheet', identity="'county_building'",
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, jumps=JUMPS,
    foreign_roots=('holding_view', 'holding_type_selection_view'),
    ceded=('[GUITrackItem.OnClick]', '[GUITrackItem.ShowGreatProjectUpgrade]', f'[CreateCommandPopup( {GREAT_REBUILD} )]'))
VARIABLES = (*SHEET.variables(), *BD.variables)
MARKERS = ('datamodel = "[HoldingView.GetPotentialBuildings]"', 'onclick = "[GUITrackItem.OnCurrentBuildingClick]"',
           'onclick = "[GUIPotentialBuildingItem.Construct]"', 'datamodel = "[GUITrackItem.GetPreLevelItems]"')


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    import county_view
    return main_tab_sheet.adapt_hud(hud, SHEET, session), county_view.window(game, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (elegir nivel, ver niveles, volver)',
                                              'confirm': 'Ctrl+Intro (construir, mejorar, cancelar, reemplazar)'})
