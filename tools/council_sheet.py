"""Consejo (F4, council_window) navegable con el motor común de hojas (0.3.5, solo lectura).

Pestañas nativas: tu consejo, el de tu señor y el de tu señor principal (Ctrl+1…3).
Cada pestaña es una categoría con un dato por puesto, en el orden de la
disposición nativa (vbox_council_layout): visir o cónyuge, capellán, canciller,
mayordomo, mariscal y maestro espía; con gobierno nómada, el maestro espía sube y
aparecen los cuatro puestos del kurultái; con ministerios (HasAccessToMinistry),
los nueve ministerios. Las condiciones son las de la ventana, con las macros de
data_binding desarrolladas.

Fila: «Canciller: Nombre, Diplomacia 12. Tarea: …, objetivo, tiempo». Mayús+V lee
el efecto de la tarea. En los consejos del señor, Intro abre la ficha F1 del
consejero.

0.3.6 (acciones, decisiones del jugador del 11 de octubre de 2026): en tu consejo
Intro despliega el puesto («Desplegado») con sus acciones y tareas como elementos
hijos: «Ficha de …» (F1), «Nombrar consejero» o «Cambiar consejero» (abre la
lista de candidatos, council_choice_sheet) y cada tarea posible («…, activa»;
Intro la elige). Las tareas que se eligen en el mapa (de condado o de corte,
potential_task_location_window) se anuncian y quedan para más adelante. Los
puestos son una lista fija de la disposición nativa recorrida con
GetNullCharacterDataModel (como los huecos de galardones de la ventana de
caballeros), en grupos de cinco: cada fila toma su puesto con
CouncilWindow.GetCouncillor(clave).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, any_of, chain, num
from sheet_engine import Act, Category, NestedRows, RowAction, Scalar, Sheet, Tab, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('council')
SOURCE = 'game/gui/window_council.gui'
ROOT = 'council_window'
NOTICES = ('', 'category', 'tab', 'native', 'nativekey')
NOMAD = "CouncilWindow.GetCharacter.GetGovernment.HasGovernmentFlag('government_is_nomadic')"
VIZIER = "CouncilWindow.GetCouncillor('councillor_vizier').GetActiveCouncilTask.GetCouncillor.IsValid"
MINISTRY = 'HasAccessToMinistry(CouncilWindow.GetCharacter)'
STANDARD = f'And(Not({MINISTRY}), Not({NOMAD}))'
NOMADIC = f'And(Not({MINISTRY}), {NOMAD})'
# (clave, puesto nativo, condición), en el orden de la ventana.
POSITIONS = (
    ('vizier', 'councillor_vizier', f'And(Not({MINISTRY}), {VIZIER})'),
    ('spouse', 'councillor_spouse', f'And(Not({MINISTRY}), Not({VIZIER}))'),
    ('spymaster_nomad', 'councillor_spymaster', NOMADIC),
    ('chaplain', 'councillor_court_chaplain', STANDARD),
    ('chancellor', 'councillor_chancellor', STANDARD),
    ('steward', 'councillor_steward', STANDARD),
    ('marshal', 'councillor_marshal', STANDARD),
    ('spymaster', 'councillor_spymaster', STANDARD),
    *((f'kurultai_{n}', f'councillor_kurultai_{n}', NOMADIC) for n in range(1, 5)),
    ('m_chancellor', 'councillor_chancellor', MINISTRY),
    ('m_spymaster', 'councillor_spymaster', MINISTRY),
    ('m_grand_marshal', 'minister_grand_marshal', MINISTRY),
    ('m_personnel', 'minister_personnel', MINISTRY),
    ('m_marshal', 'councillor_marshal', MINISTRY),
    ('m_steward', 'councillor_steward', MINISTRY),
    ('m_justice', 'minister_justice', MINISTRY),
    ('m_chaplain', 'councillor_court_chaplain', MINISTRY),
    ('m_works', 'minister_works', MINISTRY),
)
COUNCIL_TAB = "And(CouncilWindow.Is{}CouncilShown, Not(GetVariableSystem.Exists('diarchy_tab')))"
# COUNCIL_WINDOW_LIEGE_COUNCIL y _TOP_LIEGE_COUNCIL usan CouncilWindow: se arman con sus getters.
TABS = (
    Tab('player', COUNCIL_TAB.format('Player'), "Localize('COUNCIL_WINDOW_PLAYER_COUNCIL')"),
    Tab('liege', COUNCIL_TAB.format('Liege'), join([
        'CouncilWindow.GetPositionAtLiege', "' de '", "GetPlayer.GetLiege.Custom('GetCouncilWindowTitle')", "' del señor'"])),
    Tab('top', COUNCIL_TAB.format('TopLiege'), join([
        'CouncilWindow.GetPositionAtTopLiege', "' de '", "GetPlayer.GetTopLiege.Custom('GetCouncilWindowTitle')",
        "' del señor principal'"])),
)


def optional(value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate(', ', {value}))"


def post_text(pos: str) -> tuple[str, str, str]:
    """Texto, detalle y consejero de un puesto como en widget_councillor_item."""
    task = f'{pos}.GetActiveCouncilTask'
    who = f'{task}.GetCouncillor'
    skill = (f"Select_CString({task}.HasMainSkill, {join([chr(39) + ', ' + chr(39), f'{pos}.GetMainSkillItem.GetName', chr(39) + ' ' + chr(39), num(f'{pos}.GetMainSkillItem.GetValue')])}, '')")
    job = join(["'. Tarea: '", f'{task}.GetTaskTypeOrDefault.GetName', optional(f'{task}.GetTaskTarget'),
                optional(f'{task}.GetETA')])
    text = join([f'{task}.GetPositionName', "': '",
                 f"Select_CString({who}.IsValid, {join([f'{who}.GetUINameNoTooltip', skill, job])}, 'sin nombrar')"])
    return text, f'{task}.GetTaskTypeOrDefault.GetEffectDesc({task}.GetScopes)', who


def position(tab: str, key: str, native: str, condition: str) -> Scalar:
    """Puesto del consejo de tu señor: solo lectura; Intro abre la ficha del consejero."""
    text, detail, who = post_text(f"CouncilWindow.GetCouncillor('{native}')")
    return Scalar(f'{tab}_{key}', text, condition, detail, person=who)


# --- Tu consejo (0.3.6): puestos desplegables con acciones y tareas ---
POST = 'GuiCouncilPosition'
# Run dd93601f: con un solo GetNullCharacterDataModel de 21 filas la hoja no pasaba del
# canciller (la quinta fila): el modelo vacío del juego no da más de cinco elementos
# (sus usos nativos: huecos de galardones, KNIGHTS_VIEW_NUM_ACCOLADES = 5). Los puestos
# van en grupos de cinco, cada uno una lista seguida de la siguiente.
GROUP = 5
GROUPS = tuple(POSITIONS[n:n + GROUP] for n in range(0, len(POSITIONS), GROUP))


def post_key(group) -> str:
    """Clave nativa del puesto de cada fila (dinámica: el argumento de GetCouncillor es un texto)."""
    return chain([(f"EqualTo_int32({INDEX}, '(int32){n}')", f"'{native}'") for n, (_, native, _) in enumerate(group)],
                 f"'{group[0][1]}'")


def post_shown(group) -> str:
    return any_of([f"And(EqualTo_int32({INDEX}, '(int32){n}'), {condition})" for n, (_, _, condition) in enumerate(group)])


def fold(number: int) -> str:
    return f"Concatenate('aac_cn_fold_{number}_', IntToString({INDEX}))"
TASK = 'GuiPotentialCouncilTask'
TASK_TYPE = f'{TASK}.GetCouncilTaskType'
# Tareas de condado o de corte: se elige el objetivo en el mapa (potential_task_location_window).
ON_MAP = f'Or({TASK_TYPE}.IsCountyTask, {TASK_TYPE}.IsCourtTask)'
TASK_TEXT = join([f'{TASK_TYPE}.GetName', f"Select_CString({TASK}.IsActive, ', activa', '')",
                  f"Select_CString(Or({TASK}.IsActive, {TASK}.CanSelect), '', ', no disponible')",
                  f"Select_CString({ON_MAP}, ', se elige en el mapa', '')"])
TASK_DETAIL = join([f'{TASK_TYPE}.GetEffectDesc({POST}.GetActiveCouncilTask.GetScopes)',
                    f"Select_CString(Or({TASK}.IsActive, {TASK}.CanSelect), '', Concatenate('. ', {TASK}.GetCannotSelectTooltip))"])
CHOOSE_TASK = Act(f'{TASK}.SelectTaskType', enabled=f'And({TASK}.CanSelect, And(Not({TASK}.IsActive), Not({ON_MAP})))',
                  reason=chain([(ON_MAP, "'Esta tarea se elige en el mapa; todavía no es accesible.'"),
                                (f'{TASK}.IsActive', "'Ya es la tarea activa.'")], f'{TASK}.GetCannotSelectTooltip'),
                  said=f"Concatenate('Tarea elegida: ', {TASK_TYPE}.GetName)")
PLAYER_TEXT, PLAYER_DETAIL, PLAYER_WHO = post_text(POST)
POST_ACTIONS = (
    RowAction('sheet', join(["'Ficha de '", f'{PLAYER_WHO}.GetUINameNoTooltip']), person=PLAYER_WHO,
              visible=f'{PLAYER_WHO}.IsValid'),
    RowAction('choose', join([f"Select_CString({PLAYER_WHO}.IsValid, 'Cambiar consejero', 'Nombrar consejero')",
                              f"Select_CString({POST}.CanSelectCouncillor, '', '. No disponible')"]),
              intro=Act(f'{POST}.SelectCouncillor', enabled=f'{POST}.CanSelectCouncillor',
                        reason=f'{POST}.GetSelectCouncillorTooltip', reread=False),
              visible=f'{POST}.CanPotentiallySelectCouncillor', detail=f'{POST}.GetSelectCouncillorTooltip'),
)
PLAYER_POSTS = tuple(NestedRows(
    f'player_posts_{n}', f"GetNullCharacterDataModel('(int32){len(group)}')", PLAYER_TEXT, f'{POST}.GetPotentialCouncilTasks',
    TASK_TEXT, detail=PLAYER_DETAIL, child_detail=TASK_DETAIL, context=f'CouncilWindow.GetCouncillor({post_key(group)})',
    visible=post_shown(group), child_visible=f'{TASK}.IsVisible', expanded=f'GetVariableSystem.Exists({fold(n)})',
    toggle=f'GetVariableSystem.Toggle({fold(n)})', child_action=CHOOSE_TASK, numbered=False, actions=POST_ACTIONS)
    for n, group in enumerate(GROUPS))
CATEGORIES = (Category('player_council', TABS[0].label, PLAYER_POSTS, tab='player'),
              *(Category(f'{t.key}_council', t.label, tuple(position(t.key, *p) for p in POSITIONS), tab=t.key)
                for t in TABS[1:]))
SHEET = Sheet(
    **sheet_options(SPEC), root='CouncilWindow', root_widget='aac_council_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES,
    foreign_roots=('potential_task_location_window',))
VARIABLES = SHEET.variables() + tuple(f'aac_cn_fold_{n}_{i}' for n, group in enumerate(GROUPS) for i in range(len(group)))
MARKERS = ('CouncilWindow.IsPlayerCouncilShown', 'CouncilWindow.IsLiegeCouncilShown', 'CouncilWindow.IsTopLiegeCouncilShown',
           'HasAccessToMinistry( CouncilWindow.GetCharacter )', 'CouncilOwnerHasVizier', 'CouncilOwnerNomadic',
           *sorted({f"CouncilWindow.GetCouncillor('{native}')" for _, native, _ in POSITIONS}))


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='CouncilWindow.Is…CouncilShown',
                                   shortcuts={'tabs': 'Ctrl+1…3 (nativo)',
                                              'open': 'Intro (tu consejo: desplegar el puesto, elegir tarea o consejero; '
                                                      'consejo del señor: ficha F1)'})
