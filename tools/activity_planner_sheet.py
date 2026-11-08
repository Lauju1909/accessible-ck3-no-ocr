"""Planificador de actividades (activity_planner, window_activity_planner.gui; 0.7.16).

Pedido del jugador (9 de noviembre de 2026): tras «Planificar Cacería» el mod se quedó mudo. **Causa (sesión
f7cca971)**: la última sonda AACZ1 salió a las 00:28:34 y ninguna después: el planificador cambia el modo de la
interfaz y oculta meta_info, donde viven el emisor y el foco. Se declara gui_mode.

La hoja sigue las etapas del juego (ActivityPlanner.IsPlanningStage), en el orden de la pantalla:
- siempre, «Dejar de planificar la actividad» (Intro: ActivityPlanner.Close, la salida segura);
- tipo especial (special_option_category, la captura de la cacería): el tipo elegido con su descripción y las
  tarjetas (Intro elige; Mayús+V su tooltip);
- lugar (location): la guía y los lugares del mapa. No hay lista en el juego: cada icono del mapa
  (ActivityPlannerMapIcon, map_icon_layer.gui) se apunta en una casilla libre aac_pn_li_N con su nombre, su tooltip
  y si está elegido; Intro escribe el lugar en aac_pn_pick y el propio icono llama a su OnClick nativo. Sin ratón;
- opciones (options): destino y días de viaje, intención, invitados (ventanas aún sin lectura), cada categoría de
  opciones (Intro abre sus tarjetas) y el coste;
- Ctrl+Intro pulsa el botón de la etapa desde cualquier fila («Confirmar» o «Empezar …»), con su motivo si no se puede.
Los botones nativos con Intro y Alt+C se ceden mientras la hoja tiene el foco. Al cambiar de etapa el cursor salta
a su primera fila y la lee. El multidestino de la gira queda sin lectura y se anuncia.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import any_of, chain, listing, tick, whole
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, NestedRows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('activity_planner')
SOURCE = 'game/gui/window_activity_planner.gui'
ROOT = 'activity_planner'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
P = 'ActivityPlanner'
TYPE = f'{P}.GetActivityType'
NAME = f'{TYPE}.GetNameNoTooltip'
PROGRESS, FINALIZE = f'[{P}.ProgressPlanningStage]', f'[{P}.FinalizeMultiDestinationSelection]'


def stage(name: str) -> str:
    return f"{P}.IsPlanningStage('{name}')"


SPECIAL, LOCATION, OPTIONS = stage('special_option_category'), stage('location'), stage('options')
EDITING = f'{P}.IsEditingOption'
SELECTED_SPECIAL = f'{P}.GetSelectedSpecialOption'
SINGLE = f'{TYPE}.IsSingleLocation'
PLAN = f'{P}.AccessAsTravelPlanner.GetTravelPlanData'

# --- lugares del mapa (casillas que llenan los iconos) ---
SLOTS = 8
OPEN = "GetVariableSystem.HasValue('aac_pn_open', 'yes')"
PICK = 'aac_pn_pick'
STAGE_VAR = 'aac_pn_stage'
# Diagnóstico de 0.7.16 (sesión de la segunda prueba): ninguna casilla se llenó y no hubo errores. Los iconos del mapa
# anotan si corren su ciclo, si alguno es seleccionable y su provincia; lo dice la fila «Todavía no se ha encontrado…».
DBG_ALIVE, DBG_SELECTABLE, DBG_ID = 'aac_pn_dbg_alive', 'aac_pn_dbg_sel', 'aac_pn_dbg_id'


def slot(n: int) -> str:
    return f'aac_pn_li_{n}'


def slot_name(n: int) -> str:
    return f'aac_pn_ln_{n}'


def slot_tip(n: int) -> str:
    return f'aac_pn_lt_{n}'


def slot_selected(n: int) -> str:
    return f'aac_pn_ls_{n}'


SLOT_VARIABLES = tuple(f(n) for n in range(SLOTS) for f in (slot, slot_name, slot_tip, slot_selected))


def location_row(n: int) -> Scalar:
    return Scalar(f'loc{n}', join([get(slot_name(n)), f"Select_CString(GetVariableSystem.HasValue('{slot_selected(n)}', 'yes'), "
                                                      "', elegido', '')"]),
                  f"And({LOCATION}, Not(StringIsEmpty({get(slot(n))})))", detail=get(slot_tip(n)),
                  action=Act(f"GetVariableSystem.Set('{PICK}', {get(slot(n))})",
                             said=join(["'Elegido: '", get(slot_name(n))])))


# --- tarjetas (tipo especial y edición de una opción) ---
OPTION = 'ActivityOption'
VALID = f'{OPTION}.IsValid(GetPlayer, {SELECTED_SPECIAL})'
VALID_DESC = f'{OPTION}.GetIsValidDesc(GetPlayer, {SELECTED_SPECIAL})'
CHOSEN = f'ObjectsEqual(ActiveActivityOption.GetOption, {OPTION}.Self)'


class EditingCards(NestedRows):
    """Tarjetas de la opción en edición. Sesión 76832965: en la etapa de lugar no hay opción en edición y el recorrido
    de la hoja evaluaba el tamaño de ActivityPlanner.GetEditingOption.GetCategory.GetOptions sobre un objeto nulo: el
    onclick de Abajo fallaba entero y el cursor no salía de la guía. Como en el juego, la lista cuelga del datacontext de
    la opción en edición, y su presencia en la raíz es solo «hay una opción en edición»."""

    def present(self, sheet: Sheet) -> str:
        return EDITING

    def widgets(self, sheet: Sheet, session: str) -> str:
        # Todos sus widgets (resolutores, lista y productores) se crean solo con una opción en edición y con su contexto.
        return f'''widget = {{ name = aac_pn_cards_scope size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{EDITING}]"
        datacontext = "[{P}.GetEditingOption]"
        {NestedRows.widgets(self, sheet, session)}
    }}'''


CARDS = EditingCards(
    'cards', 'ActiveActivityOption.GetCategory.GetOptions',
    join([f'{OPTION}.GetName', f"Select_CString({VALID}, '', ', no disponible')", f"Select_CString({CHOSEN}, ', seleccionada', '')"]),
    None, detail=join([f'{OPTION}.GetName', "'. '", VALID_DESC, "'. '", f'{OPTION}.GetDescription']),
    visible=f'{OPTION}.IsShown(GetPlayer, {SELECTED_SPECIAL})', numbered=False,
    action=Act(f'{P}.SelectOption({OPTION}.Self)', enabled=VALID, reason=join(["'No disponible. '", VALID_DESC]),
               said=join(["'Seleccionada: '", f'{OPTION}.GetName'])))

# --- opciones de la etapa de opciones ---
ACTIVE_OPTION = 'ActiveActivityOption'
OPTION_ROWS = NestedRows(
    'options', f'{P}.AccessOptions',
    join([f'{ACTIVE_OPTION}.GetCategory.GetName', "': '", f'{ACTIVE_OPTION}.GetOption.GetName']), None,
    detail=join([f'{ACTIVE_OPTION}.GetOption.GetName', "'. '", f'{ACTIVE_OPTION}.GetOption.GetDescription']),
    available=f'And({OPTIONS}, Not({EDITING}))', numbered=False,
    # Como el juego: la categoría del tipo especial no va en la lista (se lee «special_type: Cacería», sesión d6a5b723);
    # se muestra arriba con su botón de cambiar (fila special_choice).
    visible=f'Not(ObjectsEqual({ACTIVE_OPTION}.GetCategory, {TYPE}.GetSpecialOptionCategory))',
    action=Act(f'{P}.ToggleEditingOption({ACTIVE_OPTION}.AccessSelf)', reread=False))

INTENT = f'{P}.GetSelectedHostIntent.GetType'
# Coste (cost_breakdown_vbox de value_breakdown.gui): una cifra por recurso; GetDescription pide un argumento (error.log de la
# sesión 76832965: el productor entero se rechazaba).
BREAKDOWN = f'{P}.AccessCostBreakdown'
COST = listing([(f"{BREAKDOWN}.HasCost('{key}')", join([whole(f"{BREAKDOWN}.GetCost('{key}')"), f"' {label}'"]))
                for key, label in (('gold', 'de oro'), ('prestige', 'de prestigio'), ('piety', 'de piedad'), ('renown', 'de renombre'))])
PROGRESS_LABEL = (f"Select_CString({OPTIONS}, Concatenate('Empezar ', {NAME}), Localize('CONFIRM'))")
BUTTON = join([PROGRESS_LABEL, f"Select_CString({P}.CanProgressPlanningStage, ', Control Intro', "
                               f"Concatenate('. No disponible. ', {P}.GetCanProgressPlanningStageTooltip))"])
CATEGORIES = (
    Category('planner', join(["'Planificación de actividad: '", NAME]), (
        Scalar('quit', "Localize('ACTIVITY_PLANNER_QUIT')", action=Act(f'{P}.Close', reread=False)),
        # Cabecera de las etapas siguientes: el tipo elegido y su botón «Cambiar tipo de actividad».
        Scalar('special_choice', join([f'{OPTION}.GetName', "', cambiar tipo de actividad'"]),
               f'And(Not({SPECIAL}), And({TYPE}.HasSpecialOptionCategory, {P}.HasSelectedSpecialOption))',
               context=SELECTED_SPECIAL, lazy=True, action=Act(f'{P}.OpenSpecialOptionSelection', reread=False)),
        # Tipo especial
        Scalar('special', join([f'{OPTION}.GetName', "'. '", VALID_DESC, "'. '", f'{OPTION}.GetDescription']),
               f'And({SPECIAL}, {P}.HasSelectedSpecialOption)', context=SELECTED_SPECIAL, lazy=True),
        Scalar('cards_label', f'{P}.GetEditingOption.GetCategory.GetName', f'And({EDITING}, Not({SPECIAL}))', lazy=True),
        CARDS,
        Scalar('stop_editing', "'Cerrar las tarjetas de esta opción'", f'And({EDITING}, Not({SPECIAL}))',
               action=Act(f'{P}.StopEditingOption', reread=False)),
        # Lugar
        Scalar('location', join([f"{TYPE}.GetLocalizedTextWithFallback('destination_selection_header', "
                                 "'ACTIVITY_DESTINATION_SELECTION_HEADER')",
                                 "'. Las ubicaciones entre las que puedes elegir se muestran en el mapa. '",
                                 f"{TYPE}.GetLocalizedText('destination_selection')"]), LOCATION),
        *(location_row(n) for n in range(SLOTS)),
        Scalar('loc_none', join(["'Todavía no se ha encontrado ningún lugar en el mapa. Diagnóstico: etapa '", get(STAGE_VAR),
                                 "', iconos vivos '", get(DBG_ALIVE), "', seleccionables '", get(DBG_SELECTABLE),
                                 "', último '", get(DBG_ID)]),
               f"And({LOCATION}, StringIsEmpty({get(slot(0))}))"),
        Scalar('multi', "'Esta actividad elige varios destinos; esa elección no tiene lectura todavía.'",
               f'And({LOCATION}, Not({SINGLE}))'),
        # Opciones
        Scalar('destination', join(["'Destino: '", f'{PLAN}.GetNextDestination.GetProvince.GetName',
                                    "'. Viaje estimado: '", f'IntToString({P}.GetTotalEstimatedTravelDays)', "' días'"]),
               f'And({OPTIONS}, {PLAN}.HasNextDestination)', lazy=True),
        Scalar('intent', join(["'Intención: '", 'ActivityIntent.GetName']), f'And({OPTIONS}, Not({EDITING}))',
               detail='ActivityIntent.GetDescription', context=INTENT, lazy=True,
               action=Act(f"ToggleGameViewData('activity_intent_selection', {P}.AccessSelf)", reread=False)),
        Scalar('guests', join(["'Gestionar invitados ('", f'IntToString({P}.GetNumInvitedCharacters)', "')'"]),
               f'And({OPTIONS}, Not({EDITING}))',
               action=Act(f"OpenGameViewData('activity_guest_list', {P}.AccessSelf)", reread=False)),
        OPTION_ROWS,
        Scalar('cost', join(["'Coste: '", COST, f"Select_CString({BREAKDOWN}.CanAffordCosts(GetPlayer), '', ', no puedes pagarlo')"]),
               f'And({OPTIONS}, Not({EDITING}))'),
        Scalar('button', BUTTON, f'Or({SPECIAL}, {OPTIONS})', detail=f'{P}.GetCanProgressPlanningStageTooltip'),
    )),
)
CONFIRM_ACTS = (Act(f'{P}.ProgressPlanningStage', enabled=f'And(Or({SPECIAL}, {OPTIONS}), {P}.CanProgressPlanningStage)',
                    reread=False, reason=join(["'No se puede. '", f'{P}.GetCanProgressPlanningStageTooltip'])),)
STAGE = chain([(EDITING, "'edit'"), (SPECIAL, "'special'"), (LOCATION, "'location'"), (OPTIONS, "'options'")], "'other'")
# 0.7.16: la provincia capital salía con el nombre del condado («Úlster» en vez de Ráth Bhoth): nombre de la baronía.
TARGET = chain([(SPECIAL, "'special'"), (EDITING, "'cards_label'"), (LOCATION, "'location'"), (OPTIONS, "'destination'")],
               "'quit'")
SHEET = Sheet(
    **sheet_options(SPEC), root=P, root_widget='aac_activity_planner_sheet', identity=f'{TYPE}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=CONFIRM_ACTS, ceded=(PROGRESS, FINALIZE),
    jumps=((STAGE, TARGET),))
VARIABLES = SHEET.variables() + SLOT_VARIABLES + (PICK, STAGE_VAR, DBG_ALIVE, DBG_SELECTABLE, DBG_ID)
MARKERS = (f'onclick = "{PROGRESS}"', 'onclick = "[ActivityPlanner.Close]"', 'text = "ACTIVITY_PLANNER_QUIT"',
           "visible = \"[ActivityPlanner.IsPlanningStage( 'special_option_category' )]\"",
           'datamodel = "[ActiveActivityOption.GetCategory.GetOptions]"', 'datamodel = "[ActivityPlanner.AccessOptions]"',
           'onclick = "[ActivityPlanner.SelectOption( ActivityOption.Self )]"')


def stage_widget() -> str:
    """En la ventana: anota si la etapa es la de lugar (los iconos solo se apuntan entonces) y vacía las casillas fuera de
    ella, para que cada planificación empiece de cero."""
    location = f'And({OPEN}, {LOCATION})'
    statements = [set_value(STAGE_VAR, f"Select_CString({location}, 'location', 'no')")]
    statements += [set_value(v, f"Select_CString({location}, {get(v)}, 'no')") for v in (DBG_ALIVE, DBG_SELECTABLE, DBG_ID)]
    for n in range(SLOTS):
        for var in (slot(n), slot_name(n), slot_tip(n), slot_selected(n)):
            statements.append(set_value(var, f"Select_CString({location}, {get(var)}, '')"))
    return f'''widget = {{ name = aac_pn_stage_watch size = {{ 1 1 }} alwaystransparent = yes
        {tick('aac_pn_stage_watch', chr(10).join(statements), '0.1')}
    }}'''


def adapt_window(source: str, session: str) -> str:
    block = main_tab_sheet.root_block(source, ROOT)
    adapted = main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)
    block = main_tab_sheet.root_block(adapted, ROOT)
    return apply_edits(adapted, [(block.closing, block.closing, '\n' + stage_widget() + '\n')])


# --- map_icon_layer.gui: los iconos de lugar del planificador ---
ICONS = 'game/gui/map_icon_layer.gui'
ICON_ROOT = 'activity_planner_widget'
ICON_MARKERS = ('datacontext = "[ActivityPlannerMapIcon.GetProvince]"', 'onclick = "[ActivityPlannerMapIcon.OnClick]"',
                'tooltip = "[ActivityPlannerMapIcon.GetProvinceTooltip]"')
# Province.GetID es uint32: IntToString fallaba en silencio y ninguna casilla se llenaba (diagnóstico de la tercera prueba:
# iconos vivos y seleccionables, provincia «no»).
MINE = 'UIntToString(Province.GetID)'


def icon_widgets() -> str:
    """Dentro de cada icono: se apunta en la primera casilla libre (si no está ya en otra) y mantiene su nombre, su tooltip y
    si está elegido. Cada sentencia comprueba su condición (el ciclo corre una vez al crearse aunque no se vea)."""
    selectable = 'Or(ActivityPlannerMapIcon.CanSelectDestination, ActivityPlannerMapIcon.IsSelectedDestination)'
    live = f"And({OPEN}, And(GetVariableSystem.HasValue('{STAGE_VAR}', 'location'), {selectable}))"
    known = any_of([f'EqualTo_string({get(slot(n))}, {MINE})' for n in range(SLOTS)])
    statements = []
    for n in range(SLOTS):
        free = f'StringIsEmpty({get(slot(n))})'
        if n:
            free = f'And({free}, Not(StringIsEmpty({get(slot(n - 1))})))'
        statements.append(set_value(slot(n), f'Select_CString(And({live}, And({free}, Not({known}))), {MINE}, {get(slot(n))})'))
    for n in range(SLOTS):
        own = f'And({live}, EqualTo_string({get(slot(n))}, {MINE}))'
        statements += [set_value(slot_name(n), f'Select_CString({own}, Province.GetBaronyNameExplicitlyNoTooltip, {get(slot_name(n))})'),
                       set_value(slot_tip(n), f'Select_CString({own}, ActivityPlannerMapIcon.GetProvinceTooltip, {get(slot_tip(n))})'),
                       set_value(slot_selected(n), f"Select_CString({own}, Select_CString(ActivityPlannerMapIcon.IsSelectedDestination, "
                                                   f"'yes', ''), {get(slot_selected(n))})")]
    picked = f"And({OPEN}, EqualTo_string({get(PICK)}, {MINE}))"
    probe = chr(10).join((set_value(DBG_ALIVE, "'sí'"),
                        set_value(DBG_SELECTABLE, f"Select_CString(ActivityPlannerMapIcon.CanSelectDestination, 'sí', {get(DBG_SELECTABLE)})"),
                        set_value(DBG_ID, MINE)))
    return f'''widget = {{ name = aac_pn_icon_probe size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{OPEN}]"
        {tick('aac_pn_icon_probe', probe, '0.2')}
    }}
    widget = {{ name = aac_pn_icon size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{live}]"
        {tick('aac_pn_icon', chr(10).join(statements), '0.1')}
    }}
    widget = {{ name = aac_pn_icon_pick size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{picked}]"
        state = {{ name = _show duration = 0.01
            on_finish = "[ActivityPlannerMapIcon.OnClick]"
            {set_value(PICK, "''")}
        }}
    }}'''


def adapt_icons(source: str) -> str:
    roots = [b for b in parse(source).children if b.get('name') == ICON_ROOT]
    missing = [m for m in ICON_MARKERS if m not in source]
    if len(roots) != 1 or missing:
        raise ValueError(f'Icono de lugar del planificador no reconocido: {missing}')
    return apply_edits(source, [(roots[0].closing, roots[0].closing, '\n' + icon_widgets() + '\n')])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    hud, windows = main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)
    windows[ICONS.removeprefix('game/')] = adapt_icons((game / ICONS).read_text(encoding='utf-8-sig'))
    return hud, windows


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'select': 'Intro (salir, elegir tarjeta o lugar, abrir una opción)',
                                              'confirm': 'Ctrl+Intro (Confirmar o Empezar, desde cualquier fila)'})
