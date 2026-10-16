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
Intro la elige). Las tareas de corte, que se eligen en el mapa (potential_task_location_window), se anuncian y quedan para más adelante;
0.5.5: la fila y los hijos de solo lectura dicen opinión, parentesco, obispo, tierras y desglose de habilidad
(docs/consejo-informacion-0.5.5.md; el bonus por tarea se retiró: dejó mudas las filas de tarea);
las de condado (0.5.4) se empiezan con Intro sobre el condado del foco de Alt+X, con su validez y motivo en la fila. Los
puestos son una lista fija de la disposición nativa recorrida con
GetNullCharacterDataModel (como los huecos de galardones de la ventana de
caballeros), en grupos de cinco: cada fila toma su puesto con
CouncilWindow.GetCouncillor(clave).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import INDEX, any_of, chain, num, signed
from province_navigation import FOCUS
from sheet_engine import Act, Category, NestedRows, RowAction, Scalar, Sheet, Tab, Variant, sheet_options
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
    # Run 4fefe219: el jugador no sabía que el consejo del señor es otra pestaña (Ctrl+2); se avisa al abrir si existe.
    Tab('player', COUNCIL_TAB.format('Player'), join([
        "Localize('COUNCIL_WINDOW_PLAYER_COUNCIL')",
        "Select_CString(GetPlayer.IsIndependentRuler, '', '. Ctrl+2: consejo del señor')",
        "Select_CString(CouncilWindow.CanShowTopLiegeTab, '. Ctrl+3: consejo del señor principal', '')"])),
    Tab('liege', COUNCIL_TAB.format('Liege'), join([
        'CouncilWindow.GetPositionAtLiege', "' de '", "GetPlayer.GetLiege.Custom('GetCouncilWindowTitle')", "' del señor'"])),
    Tab('top', COUNCIL_TAB.format('TopLiege'), join([
        'CouncilWindow.GetPositionAtTopLiege', "' de '", "GetPlayer.GetTopLiege.Custom('GetCouncilWindowTitle')",
        "' del señor principal'"])),
)


def optional(value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate(', ', {value}))"


# 0.5.5: datos de la tarjeta del consejero que el juego solo muestra como números e iconos (portrait_opinion,
# icono de aprobación del obispo, corona de tierras, relation.dds de portrait_status_icons). La fila dice solo la
# cifra y las marcas que aplican; los desgloses van en hijos del puesto desplegado (info_rows) y en Mayús+V.
def liege(who: str) -> str:
    return f'{who}.GetLiege'


def to_player(who: str) -> str:
    return f'ObjectsEqual({liege(who)}.Self, GetPlayer.Self)'


def opinion_value(who: str) -> str:
    return signed(f'{who}.GetOpinionOf({liege(who)})')


def has_opinion(who: str) -> str:
    return f'And({who}.IsValid, Not({who}.IsLocalPlayer))'


def kin(who: str) -> str:
    """Icono de parentesco (relation.dds): árbol verde, gota verde o gota roja según el juego."""
    return f"And({who}.IsValid, LessThan_int32({who}.GetPlayerDynastyRelationFrame, '(int32)9'))"


def approves(who: str) -> str:
    return f'And({who}.TheocraticLesseeHasApprovalStatus, {who}.TheocraticLesseeApprovesOfLiege)'


def bishop(who: str) -> str:
    return f'And({who}.IsValid, {who}.IsTheocraticLesseeOf(GetPlayer))'


def flags(who: str) -> str:
    """«, opinión +51, familiar, con tierras»: lo que la tarjeta nativa muestra al lado del retrato."""
    opinion = f"Select_CString({has_opinion(who)}, Concatenate(Select_CString({to_player(who)}, ', opinión ', ', opinión hacia su señor '), {opinion_value(who)}), '')"
    # Run 90592b7a: el juego da relación a todo consejero («Tu Administrador»), así que «pariente» no puede ser su alternativa.
    # Run 2b0c4830: en el consejo del señor tú mismo salías como «tú, …, Eres tú., pariente»; sin relación ni parentesco contigo.
    kinship = (f"Select_CString({who}.IsLocalPlayer, '', Concatenate(Select_CString({who}.HasRelationTo(GetPlayer), "
               f"Concatenate(', ', {who}.GetRelationToString(GetPlayer)), ''), Select_CString({kin(who)}, ', pariente', '')))")
    church = f"Select_CString({bishop(who)}, Select_CString({approves(who)}, ', aprueba a su señor', ', desaprueba a su señor'), '')"
    landed = f"Select_CString(And({who}.IsValid, {who}.HasLandedTitles), ', con tierras', '')"
    return join([opinion, kinship, church, landed])


def opinion_detail(who: str) -> str:
    # Run 4d765205: el encabezado del juego ya termina en «:» («Opinión de X sobre ti:»); con «. » se oía «:.».
    return join([f'{who}.GetOpinionHeadingText({liege(who)})', "' '", f'{who}.GetOpinionBreakdownText({liege(who)})'])


def skill_detail(pos: str) -> str:
    return f'{pos}.GetMainSkillItem.GetSkillBreakdownTooltip'


def post_text(pos: str, fallback: str | None = None) -> tuple[str, str, str]:
    """Texto, detalle y consejero de un puesto como en widget_councillor_item."""
    task = f'{pos}.GetActiveCouncilTask'
    who = f'{task}.GetCouncillor'
    skill = (f"Select_CString({task}.HasMainSkill, {join([chr(39) + ', ' + chr(39), f'{pos}.GetMainSkillItem.GetName', chr(39) + ' ' + chr(39), num(f'{pos}.GetMainSkillItem.GetValue')])}, '')")
    job = join(["'. Tarea: '", f'{task}.GetTaskTypeOrDefault.GetName', optional(f'{task}.GetTaskTarget'),
                optional(f'{task}.GetETA')])
    # Run 4fefe219: sin cónyuge ni tarea el puesto no tiene nombre y se leía «: sin nombrar»; se usa el nombre del juego del puesto.
    name = f'{task}.GetPositionName'
    if fallback:
        name = f"Select_CString(EqualTo_string({name}, ''), {fallback}, {name})"
    text = join([name, "': '",
                 f"Select_CString({who}.IsValid, {join([f'{who}.GetUINameNoTooltip', skill, flags(who), job])}, 'sin nombrar')"])
    effect = f'{task}.GetTaskTypeOrDefault.GetEffectDesc({task}.GetScopes)'
    # Mayús+V: efecto de la tarea y, tras él, el desglose de la opinión y de la habilidad (solo con consejero).
    detail = join([effect, f"Select_CString({has_opinion(who)}, Concatenate('. ', {opinion_detail(who)}), '')",
                   f"Select_CString(And({who}.IsValid, {task}.HasMainSkill), Concatenate('. Habilidad: ', {skill_detail(pos)}), '')"])
    return text, detail, who


def position(tab: str, key: str, native: str, condition: str) -> Scalar:
    """Puesto del consejo de tu señor: solo lectura; Intro abre la ficha del consejero."""
    text, detail, who = post_text(f"CouncilWindow.GetCouncillor('{native}')", f"Localize('{native}')")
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
# Tareas de condado o de corte: el juego pide el objetivo en el mapa (potential_task_location_window).
ON_MAP = f'Or({TASK_TYPE}.IsCountyTask, {TASK_TYPE}.IsCourtTask)'
# 0.5.4: las de condado se empiezan sin mapa con GetPlayer.StartCouncilTaskIn (la usa el botón nativo de inventar derecho,
# gui/shared/misc_components.gui) sobre la capital del condado del foco de Alt+X (province_navigation.FOCUS). La función
# pide la clave de la tarea y CouncilTaskType no la expone: se deduce comparando GetName con Localize de cada clave
# (common/council_tasks, task_type_county). Los tipos del kurultái (clave por puesto, nombre compartido) quedan fuera.
COUNTY_TASKS = ('task_integrate_title', 'task_conversion', 'task_fabricate_claim', 'task_increase_control',
                'task_develop_county', 'task_promote_culture', 'task_accept_culture', 'task_convince_dejure')
TASK_NAMED = [(f"EqualTo_string({TASK_TYPE}.GetName, Localize('{key}'))", f"'{key}'") for key in COUNTY_TASKS]
TASK_KEY = chain(TASK_NAMED, f"'{COUNTY_TASKS[0]}'")
KNOWN_TASK = any_of([condition for condition, _ in TASK_NAMED])
COUNTY = f'{FOCUS}.GetCounty'
TARGET = f'{COUNTY}.GetCapital'
TARGET_NAME = f'{COUNTY}.GetTitle.GetNameNoTooltip'
TASK_VALID = f'GetPlayer.IsCouncilTaskValid({TASK_KEY}, {TARGET})'
TASK_WHY = f'GetPlayer.GetStartCouncilTaskInTooltip({TASK_KEY}, {TARGET})'
COUNTY_KNOWN = f'And({TASK_TYPE}.IsCountyTask, {KNOWN_TASK})'
ON_MAP_ONLY = f'And(Not({COUNTY_KNOWN}), {ON_MAP})'
ACTIVE = f"Select_CString({TASK}.IsActive, ', activa', '')"
TASK_TEXT = join([f'{TASK_TYPE}.GetName', ACTIVE,
                  f"Select_CString(Or({TASK}.IsActive, {TASK}.CanSelect), '', ', no disponible')"])
COUNTY_TEXT = join([f'{TASK_TYPE}.GetName', ACTIVE, "', en '", TARGET_NAME,
                    f"Select_CString({TASK_VALID}, '', ', no disponible aquí')"])
MAP_TEXT = join([TASK_TEXT, "', se elige en el mapa'"])
TASK_DETAIL = join([f'{TASK_TYPE}.GetEffectDesc({POST}.GetActiveCouncilTask.GetScopes)',
                    f"Select_CString(Or({TASK}.IsActive, {TASK}.CanSelect), '', Concatenate('. ', {TASK}.GetCannotSelectTooltip))"])
COUNTY_DETAIL = join([f'{TASK_TYPE}.GetEffectDesc({POST}.GetActiveCouncilTask.GetScopes)',
                      f"Select_CString({TASK_VALID}, '', Concatenate('. ', {TASK_WHY}))"])
CHOOSE_TASK = Act(f'{TASK}.SelectTaskType', enabled=f'And({TASK}.CanSelect, Not({TASK}.IsActive))',
                  reason=chain([(f'{TASK}.IsActive', "'Ya es la tarea activa.'")], f'{TASK}.GetCannotSelectTooltip'),
                  said=f"Concatenate('Tarea elegida: ', {TASK_TYPE}.GetName)")
CHOOSE_COUNTY = Act(f'GetPlayer.StartCouncilTaskIn({TASK_KEY}, {TARGET})', enabled=TASK_VALID, reason=TASK_WHY,
                    said=join([f"'Tarea elegida: '", f'{TASK_TYPE}.GetName', "' en '", TARGET_NAME]))
NO_MAP = Act(f'{TASK}.SelectTaskType', enabled=f'Not({ON_MAP})',
             reason="'Esta tarea se elige en el mapa; todavía no es accesible.'")
TASK_VARIANTS = (
    Variant(COUNTY_KNOWN, COUNTY_TEXT, COUNTY_DETAIL, CHOOSE_COUNTY),
    Variant(ON_MAP_ONLY, MAP_TEXT, TASK_DETAIL, NO_MAP),
    Variant(f'Not({ON_MAP})', TASK_TEXT, TASK_DETAIL, CHOOSE_TASK))
PLAYER_TEXT, PLAYER_DETAIL, PLAYER_WHO = post_text(POST)


def group_text(group) -> str:
    """Texto del puesto con el nombre del juego del puesto de cada fila del grupo si la tarea no lo trae."""
    names = chain([(f"EqualTo_int32({INDEX}, '(int32){n}')", f"Localize('{native}')") for n, (_, native, _) in enumerate(group)],
                  f"Localize('{group[0][1]}')")
    return post_text(POST, names)[0]
POST_ACTIONS = (
    RowAction('sheet', join(["'Ficha de '", f'{PLAYER_WHO}.GetUINameNoTooltip']), person=PLAYER_WHO,
              visible=f'{PLAYER_WHO}.IsValid'),
    RowAction('choose', join([f"Select_CString({PLAYER_WHO}.IsValid, 'Cambiar consejero', 'Nombrar consejero')",
                              f"Select_CString({POST}.CanSelectCouncillor, '', '. No disponible')"]),
              intro=Act(f'{POST}.SelectCouncillor', enabled=f'{POST}.CanSelectCouncillor',
                        reason=f'{POST}.GetSelectCouncillorTooltip', reread=False),
              visible=f'{POST}.CanPotentiallySelectCouncillor', detail=f'{POST}.GetSelectCouncillorTooltip'),
    # 0.5.5: datos de solo lectura de la tarjeta (sin Intro); se saltan si no aplican.
    RowAction('opinion', join([f"'Opinión de '", f'{PLAYER_WHO}.GetUINameNoTooltip',
                               f"Select_CString({to_player(PLAYER_WHO)}, ' hacia ti: ', ' hacia su señor: ')",
                               opinion_value(PLAYER_WHO)]),
              visible=has_opinion(PLAYER_WHO), detail=opinion_detail(PLAYER_WHO)),
    RowAction('kin', join(["'Parentesco: '", f'{PLAYER_WHO}.GetPlayerDynastyRelationTooltip']), visible=kin(PLAYER_WHO)),
    RowAction('bishop', join([f"Select_CString({approves(PLAYER_WHO)}, 'Aprobación del obispo: aprueba a su señor', "
                              "'Aprobación del obispo: desaprueba a su señor')"]),
              visible=bishop(PLAYER_WHO), detail=f'{PLAYER_WHO}.GetTheocraticLesseeApprovalTooltip'),
    RowAction('skill', join([f"'Habilidad: '", f'{POST}.GetMainSkillItem.GetName', "' '", num(f'{POST}.GetMainSkillItem.GetValue')]),
              visible=f'And({PLAYER_WHO}.IsValid, {POST}.GetActiveCouncilTask.HasMainSkill)', detail=skill_detail(POST)),
)
PLAYER_POSTS = tuple(NestedRows(
    f'player_posts_{n}', f"GetNullCharacterDataModel('(int32){len(group)}')", group_text(group), f'{POST}.GetPotentialCouncilTasks',
    "''", detail=PLAYER_DETAIL, context=f'CouncilWindow.GetCouncillor({post_key(group)})',
    visible=post_shown(group), child_visible=f'{TASK}.IsVisible', expanded=f'GetVariableSystem.Exists({fold(n)})',
    toggle=f'GetVariableSystem.Toggle({fold(n)})', child_variants=TASK_VARIANTS, numbered=False, actions=POST_ACTIONS)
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
