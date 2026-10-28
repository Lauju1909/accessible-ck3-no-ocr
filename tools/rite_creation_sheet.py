"""Crear, modificar o reformar un rito (rite_creation_window, window_rite_creation.gui) con el motor de hojas (0.6.18, AACRC1).

Se abre con Intro sobre «Crear rito», «Modificar rito» o «Reformar rito» de la categoría Acciones de la vista de fe
(OpenGameViewData('rite_creation', FaithWindow.GetSelectedRite)); la vista de fe sigue debajo. Seis categorías (Re Pág/Av Pág), en el
orden de la ventana:

* **Preceptos centrales**: el título («Crear rito separado de la fe católica», «Modificar el rito…», «Reformar el rito…»), el nombre
  propuesto y cada hueco de precepto con su coste; Intro lo cambia y abre la lista de preceptos.
* **Pecados y virtudes** del rito que se crea.
* **Doctrinas**: las cuatro secciones («principales», matrimonio, delitos, clero); Intro cambia una y abre la lista de doctrinas.
* **Resumen** (panel de la derecha, sin lista abierta): por qué no se puede, tolerancia de fe, adopción del señorío, divergencia y
  avisos de herejía o de nueva fe, coste, aviso de una sola vez y el botón («Modificar rito», «Crear rito/fe» o «Reformar rito»):
  **Ctrl+Intro** lo ejecuta.
* **Elegir precepto** y **Elegir doctrina** (solo con su lista abierta, a la que salta el cursor): Intro elige; Cancelar vuelve.

Sin lectura todavía: editar el nombre y la descripción, el icono y el color, y la lista de convertidos («Mostrar convertidos»). Los
widgets de la hoja corren su ciclo una vez al crearse: las listas de elección (que dependen de `GetDoctrineCategoryWindow`, nulo hasta
elegir un hueco) solo existen con su panel abierto. El botón primario nativo hereda Intro y Alt+C: se cede.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import courtier_item as card
import main_tab_sheet
from gui_expr import YES, chain, decimal, num, whole
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('rite_creation')
SOURCE = 'game/gui/window_rite_creation.gui'
ROOT = 'rite_creation_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'RiteCreationWindow'
V = 'GetVariableSystem'
VIEW = "'faith_creation_right_view'"
TENET_VIEW = f"{V}.HasValue({VIEW}, 'tenet_selection')"
DOCTRINE_VIEW = f"{V}.HasValue({VIEW}, 'doctrine_selection')"
MAIN_VIEW = f'Not({V}.Exists({VIEW}))'
text = card.text
PLAYER_FAITH = 'GetPlayer.GetFaith'
PLAYER_RITE = 'GetPlayer.GetRite'
FOLDS = 16
FOLD = "Concatenate('aac_rc_fold_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
SCOPE = f'{W}.GetFaithScope'


def after(prefix: str, value: str) -> str:
    return f"Select_CString(StringIsEmpty({value}), '', Concatenate('{prefix}', {value}))"


# --- título y nombre ---
TITLE = Scalar('title', chain([
    (f'{PLAYER_FAITH}.IsUnreformed', join([text('Reformar el rito '), f'{PLAYER_RITE}.GetAdherentNameNoTooltip'])),
    (f'{W}.IsEditing', join([text('Modificar el rito '), f'{PLAYER_FAITH}.GetAdherentNameNoTooltip'])),
    (f'{W}.DivergenceResultsInFaithCreation', join([text('Crear nueva fe '), f'{PLAYER_FAITH}.GetReligion.GetAdjectiveNoTooltip']))],
    join([text('Crear rito separado de la fe '), f'{PLAYER_FAITH}.GetAdjectiveNoTooltip'])))
BACK = Scalar('back', text('Volver a la vista anterior. Intro: volver'), 'HasViewHistory', 'GetViewHistoryTooltip',
              action=Act('OpenFromViewHistory', reread=False))
NAME = f'{W}.GetNewRiteName'
NAME_ROW = Scalar('name', join([text('Nombre: '), f"Select_CString(StringIsEmpty({NAME}), 'Elegir nombre', {NAME})"]), YES,
                  text('El nombre, el icono y el color no se pueden editar desde la hoja todavía'))

# --- preceptos centrales ---
TENET = 'TenetType'
TENET_CONTEXT = ('TenetItem.GetTenet', 'TenetItem.GetFaith', 'TenetItem.GetRite')
TENET_DETAIL = join([f'{TENET}.GetFaithEffectsDescription(Rite.Self)', text('. '), f'{TENET}.GetDescription(Rite.Self)',
                     text('. Coste: '), f'{W}.GetTenetCostTooltip({TENET}.Self)'])
OPEN_TENETS = Act(f'{W}.GetDoctrineCategoryWindow.ShowWindowSortList(TenetItem.GetSlotIndex)', reread=False,
                  then=(f"{V}.Set({VIEW}, 'tenet_selection')",))
TENET_SLOTS = Rows(
    'tenet_slots', f'{W}.GetTenets', "''", context=TENET_CONTEXT, lazy=True, variants=(
        Variant(f'{TENET}.IsValid', join([f'{TENET}.GetBaseNameNoTooltip', after(', ', f'{W}.GetTenetCostString({TENET}.Self, \'(bool)yes\')'),
                                          text('. Intro: cambiar')]), TENET_DETAIL, OPEN_TENETS),
        Variant(f'Not({TENET}.IsValid)', text('Hueco de precepto vacío. Intro: elegir'), "''", OPEN_TENETS)))
TENETS = (TITLE, BACK, NAME_ROW, TENET_SLOTS)

# --- pecados y virtudes ---
TRAIT = 'Trait.GetNameNoTooltipWithDefault(GetPlayer.Self)'
SINS = Rows('sin_rows', f'{W}.GetSins', join([text('Pecado: '), TRAIT]), 'VirtueOrSinItem.GetFullDescription',
            context='VirtueOrSinItem.GetTrait')
VIRTUES = Rows('virtue_rows', f'{W}.GetVirtues', join([text('Virtud: '), TRAIT]), 'VirtueOrSinItem.GetFullDescription',
               context='VirtueOrSinItem.GetTrait')

# --- doctrinas ---
DOCTRINE = 'DoctrineType'
DOCTRINE_CONTEXT = ('DoctrineItem.GetFaith', 'DoctrineItem.GetRite', 'DoctrineItem.GetDoctrine', f'{DOCTRINE}.GetGroup')
DOCTRINE_TEXT = join([f'DoctrineGroupType.GetName(Faith.Self)', text(': '), f'{DOCTRINE}.GetNameNoTooltip(Faith.Self)',
                      f"Select_CString(NotEqualTo_CFixedPoint(DoctrineItem.GetDivergence, '(CFixedPoint)0'), "
                      f"Concatenate(', divergencia ', {decimal('DoctrineItem.GetDivergence')}), '')",
                      f"Select_CString(And(DoctrineItem.IsFaithLocked, {W}.IsCreatingFaith), ', bloqueada', '')"])
DOCTRINE_DETAIL = join([text('Coste: '), f'{W}.GetDoctrineCostTooltip({DOCTRINE}.Self)', text('. '),
                        f'{DOCTRINE}.GetEffectsDescription({PLAYER_RITE})', text('. '), f'{DOCTRINE}.GetDescription({PLAYER_FAITH})'])
OPEN_DOCTRINES = Act(f'{W}.GetDoctrineCategoryWindow.ShowWindow(DoctrineItem.GetSlotIndex)', reread=False,
                     then=(f"{V}.Set({VIEW}, 'doctrine_selection')", f"{V}.Set('doctrine_group_name', DoctrineGroupType.GetName(Faith.Self))"))


def doctrines(key: str, category: str, header: str) -> tuple[Scalar, Rows]:
    return (Scalar(key + '_header', f"Localize('{header}')"),
            Rows(key, f"{W}.GetCategoryHelper('{category}').GetCategory", join([DOCTRINE_TEXT, text('. Intro: cambiar')]), DOCTRINE_DETAIL,
                 context=DOCTRINE_CONTEXT, action=OPEN_DOCTRINES))


DOCTRINES = (*doctrines('main_doctrines', 'main_group', 'FAITH_DOCTRINES_IMPORTANT'), *doctrines('marriage_doctrines', 'marriage', 'FAITH_DOCTRINES_MARRIAGE'),
             *doctrines('crimes_doctrines', 'crimes', 'FAITH_DOCTRINES_CRIMES'), *doctrines('clergy_doctrines', 'clergy', 'FAITH_DOCTRINES_CLERGY'))

# --- resumen (panel de la derecha) ---
ON = YES
HERESY = f'{PLAYER_FAITH}.GetHeresyThreshold'
BELOW = f'LessThan_CFixedPoint({W}.GetRiteDivergence, {HERESY})'
BLOCKED = Scalar('blocked', join([f"Select_CString({W}.IsEditing, 'No se puede modificar rito', 'No se puede crear rito')",
                                  f"Select_CString({W}.IsEditing, Concatenate('. ', {W}.GetEditBlockers), "
                                  f"Concatenate('. ', {W}.GetCreationBlockers))"]), f'And({ON}, {W}.HasBlockers)')
TOLERANCE = Scalar('tolerance', join([text('Tolerancia de fe. Tu fe considerará que el rito de tu nueva rama es '),
                                      f'GetHostilityLevelName({W}.GetHostilityLevel)']), ON)
ADOPTION = Scalar(
    'adoption', join([text('Adopción de señorío. Mi sacerdote del reino se convertirá. Mi familia cercana se convertirá'),
                      f"Select_CString(GreaterThan_int32(VassalConversionWindow.GetNumberOfVassals, '(int32)0'), "
                      f"Concatenate('. ', Concatenate(IntToString(VassalConversionWindow.GetNumberOfVassals), ' vasallos se convertirán')), '')",
                      f"Select_CString(GreaterThan_int32(VassalConversionWindow.GetNumberOfSubordinates, '(int32)0'), "
                      f"Concatenate('. ', Concatenate(IntToString(VassalConversionWindow.GetNumberOfSubordinates), ' subordinados se convertirán')), '')"]), ON)
PAGAN_TEXT = join([text('Reformar '), f'{PLAYER_FAITH}.GetName', text(' la convertirá en una fe organizada. Las fes organizadas tienen acceso a '
                                                                   'guerras santas y sus capellanes de corte son más hábiles al convertir condados')])
PAGAN = Scalar('pagan', join([text('Reformar fe pagana. '), PAGAN_TEXT]),
               f"And({ON}, Or({PLAYER_FAITH}.HasDoctrineByKey('unreformed_faith_doctrine'), "
               f"{PLAYER_FAITH}.HasDoctrineByKey('west_african_unreformed_faith_doctrine')))")
DIVERGENCE = Scalar('divergence', join([text('Divergencia de rito: '), whole(f'{W}.GetRiteDivergence')]), ON)
HERESY_NOTE = join([text('Si la divergencia de rito de tu rito supera '), whole(HERESY), text(', puede tildarse de herético')])
HERESY_INFO = Scalar('heresy_info', HERESY_NOTE, f"And({ON}, And(And(Or(Not({PLAYER_RITE}.IsMain), {W}.IsCreating), "
                                                  f"Not({W}.DivergenceResultsInFaithCreation)), {BELOW}))")
HERESY_WARNING = Scalar('heresy_warning', join([text('Advertencia. '), HERESY_NOTE]),
                        f"And({ON}, Not(Or(And({PLAYER_RITE}.IsMain, {W}.IsEditing), Or({W}.DivergenceResultsInFaithCreation, {BELOW}))))")
NEW_FAITH = Scalar('new_faith', join([text('Advertencia. Divergencia de rito en o por encima de '),
                                     whole("GetDefine('NRite', 'RITE_CREATION_DIVERGENCE_FAITH_THRESHOLD')"), text(': crearás una nueva fe')]),
                  f'And({ON}, {W}.DivergenceResultsInFaithCreation)')
COST = Scalar('cost', join([text('Coste: '), whole(f'{W}.CalcPietyCost'), text(' de piedad'),
                            f"Select_CString(GreaterThan_CFixedPoint({W}.CalcPietyMissing, '(CFixedPoint)0'), "
                            f"Concatenate('. Te faltan ', Concatenate({whole(f'{W}.CalcPietyMissing')}, ' de piedad')), '')"]), ON,
              )
COOLDOWN = Scalar('cooldown', "Localize('RITE_CREATION_VIEW_BLOCKER_COOLDOWN')", ON)
UNREFORMED = f'{PLAYER_FAITH}.IsUnreformed'


def confirm(key: str, label: str, shown: str, can: str, action: str, blockers: str) -> Scalar:
    return Scalar(key, join([label, f"Select_CString({can}, '. Ctrl+Intro: confirmar', '. No disponible')"]), f'And({ON}, {shown})',
                  blockers, ctrl=(Act(f'{W}.{action}', enabled=can, reason=blockers, said=text('Hecho')),))


CAN_EDIT = f'And({W}.CanEditRite, Not(IsObserver))'
CAN_CREATE = f'And({W}.CanCreateRite, Not(IsObserver))'
EDIT = confirm('edit', text('Modificar rito'), f'And({W}.IsEditing, Not({UNREFORMED}))', CAN_EDIT, 'EditRite', f'{W}.GetEditBlockers')
CREATE = confirm('create', f"Select_CString({W}.DivergenceResultsInFaithCreation, 'Crear fe', 'Crear rito')",
                 f'And({W}.IsCreating, Not({UNREFORMED}))', CAN_CREATE, 'CreateRite', f'{W}.GetCreationBlockers')
REFORM = confirm('reform', text('Reformar rito'), UNREFORMED, CAN_CREATE, 'CreateRite', f'{W}.GetCreationBlockers')
SUMMARY = (BLOCKED, TOLERANCE, ADOPTION, PAGAN, DIVERGENCE, HERESY_INFO, HERESY_WARNING, NEW_FAITH, COST, COOLDOWN, EDIT, CREATE, REFORM)

# --- elegir precepto ---
CLEAR = (f'{V}.Clear({VIEW})',)
PICKABLE = f'And(TenetItem.CanPick({W}.GetFounder.Self, TopScope.Self), TenetPickableForEditedRite)'
CURRENT = f'EqualTo_int32(TenetItem.GetSlotIndex, {W}.GetDoctrineCategoryWindow.GetSlotIndex)'
TENET_PICK_HEADER = Scalar('pick_tenet_header', text('Elegir precepto central. Intro elige y vuelve al resumen'), TENET_VIEW)
TENET_PICK = NestedRows(
    'tenet_groups', f'{W}.GetTenetGroupItems', 'TenetGroupItem.GetGroupTitle', 'TenetGroupItem.GetTenets',
    join([f'{TENET}.GetBaseNameNoTooltip', after(', ', f"{W}.GetTenetCostString({TENET}.Self, '(bool)yes')"), text('. Intro: elegir')]),
    child_detail=join([f"Select_CString({CURRENT}, 'Es el precepto actual del hueco. ', '')",
                       f"Select_CString({PICKABLE}, '', 'No disponible. ')", f'{W}.GetTenetBlockersAndCost({TENET}.Self)', text('. '),
                       f'{TENET}.GetFaithEffectsDescription(TenetItem.GetRite.Self)']),
    context=SCOPE, child_context='TenetItem.GetTenet', numbered=False, lazy=True,
    expanded=f'Not({V}.Exists({FOLD}))', toggle=f'{V}.Toggle({FOLD})', available=TENET_VIEW,
    child_action=Act(f'{W}.SelectTenet(TenetItem.Self)', enabled=PICKABLE, reason=join([text('No se puede elegir. '), f'{W}.GetTenetBlockersAndCost({TENET}.Self)']), reread=False,
                     then=CLEAR))
TENET_CANCEL = Scalar('pick_tenet_cancel', text('Cancelar. Intro o Ctrl+Intro: volver'), TENET_VIEW, action=Act(f'{V}.Clear({VIEW})', reread=False),
                      ctrl=(Act(f'{V}.Clear({VIEW})', reread=False),))

# --- elegir doctrina ---
PICKER_CONTEXT = (SCOPE, 'DoctrineItem.GetDoctrine', f'{DOCTRINE}.GetGroup.GetCategory', 'DoctrineItem.GetFaith', 'DoctrineItem.GetRite')
KNOWN = f"GetScriptedGui('pam_know_doctrine').IsValid(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('doctrine', {DOCTRINE}.MakeScope).End)"
CAN_PICK = f'And(DoctrineItem.CanPick(TopScope.Self), {KNOWN})'
DOCTRINE_PICK_HEADER = Scalar('pick_doctrine_header', f"{V}.Get('doctrine_group_name')", DOCTRINE_VIEW)
DOCTRINE_PICK = NestedRows(
    'doctrine_pick_rows', f'{W}.GetDoctrineCategoryWindow.GetDoctrineItems',
    join([f'{DOCTRINE}.GetNameNoTooltip(Faith.Self)', f"Select_CString(NotEqualTo_CFixedPoint(DoctrineItem.GetDivergence, '(CFixedPoint)0'), "
                                                      f"Concatenate(', divergencia ', {decimal('DoctrineItem.GetDivergence')}), '')",
          f"Select_CString(DoctrineItem.CanPick(TopScope.Self), '', ', no disponible')",
          after(', ', f"{W}.GetDoctrineCost({DOCTRINE}.Self, '(bool)yes')"), text('. Intro: elegir')]), None,
    detail=join([f'{W}.GetDoctrineBlockersAndCost({DOCTRINE}.Self)', text('. '), f'{DOCTRINE}.GetEffectsDescription({PLAYER_RITE})', text('. '),
                 f'{DOCTRINE}.GetDescription({PLAYER_FAITH})']),
    context=PICKER_CONTEXT, visible='DoctrineItem.ShouldDisplay(TopScope.Self)', numbered=False, available=DOCTRINE_VIEW,
    action=Act(f'{W}.SelectDoctrine(DoctrineItem.Self)', enabled=CAN_PICK, reason=join([text('No se puede elegir. '), f'{W}.GetDoctrineBlockersAndCost({DOCTRINE}.Self)']),
               reread=False, then=CLEAR))
DOCTRINE_CANCEL = Scalar('pick_doctrine_cancel', text('Cancelar. Intro o Ctrl+Intro: volver'), DOCTRINE_VIEW,
                         action=Act(f'{V}.Clear({VIEW})', reread=False), ctrl=(Act(f'{V}.Clear({VIEW})', reread=False),))

CATEGORIES = (
    Category('tenets', text('Preceptos centrales'), TENETS),
    Category('virtues', text('Pecados y virtudes'), (SINS, VIRTUES), empty=text('Sin virtudes ni pecados.')),
    Category('doctrines', text('Doctrinas'), DOCTRINES),
    Category('summary', text('Resumen'), SUMMARY),
    Category('pick_tenet', text('Elegir precepto'), (TENET_PICK_HEADER, TENET_PICK, TENET_CANCEL), TENET_VIEW),
    Category('pick_doctrine', text('Elegir doctrina'), (DOCTRINE_PICK_HEADER, DOCTRINE_PICK, DOCTRINE_CANCEL), DOCTRINE_VIEW),
)
WATCHED = f"Select_CString({V}.Exists({VIEW}), {V}.Get({VIEW}), 'main')"
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_rite_creation_sheet',
    identity=join([f'{PLAYER_FAITH}.GetNameNoTooltip', "'/'", f'{PLAYER_RITE}.GetNameNoTooltip']), categories=CATEGORIES, tabs=(),
    fixed_count=len(CATEGORIES), notices=NOTICES, section_edges=True,
    # Los botones primarios nativos heredan Intro y Alt+C (shared/buttons.gui): se ceden mientras la hoja tiene el foco.
    ceded=(f'[{W}.EditRite]', f'[{W}.CreateRite]'),
    jumps=((WATCHED, chain([(TENET_VIEW, "'pick_tenet_header'"), (DOCTRINE_VIEW, "'pick_doctrine_header'"), (f'{W}.HasBlockers', "'blocked'")], "'tolerance'"),
            chain([(TENET_VIEW, "'pick_tenet'"), (DOCTRINE_VIEW, "'pick_doctrine'")], "'summary'")),))
VARIABLES = SHEET.variables() + tuple(f'aac_rc_fold_{n}' for n in range(FOLDS))
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetTenets]"', f'datamodel = "[{W}.GetTenetGroupItems]"',
           f'onclick = "[{W}.EditRite]"', f'onclick = "[{W}.CreateRite]"', f'onclick = "[{W}.SelectDoctrine( DoctrineItem.Self )]"',
           f'onclick = "[{W}.SelectTenet( TenetItem.Self )]"', 'text = "RITE_CREATION_VIEW_NEW_NAME"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (cambiar un precepto o una doctrina, elegir en la lista, cancelar)',
        'confirm': 'Ctrl+Intro (modificar, crear o reformar el rito)', 'close': 'Escape (nativo)'})
