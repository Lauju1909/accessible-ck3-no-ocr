"""Creencias personales (window_personal_beliefs.gui, Ctrl+Alt+R) con el motor de hojas (0.7.2, AACPB1).

Pedido del jugador (6 de noviembre de 2026, una captura): la vista de dogmas personales en el orden de la imagen y con el texto
de la pantalla y de sus tooltips. Diseño en docs/diseno-creencias-personales-2026-11-06.md. Se abre con Ctrl+Alt+R (nativo),
el botón del HUD o el de la vista de fe; la hoja toma el foco con los _show/_hide de la raíz. Categorías (Re Pág/Av Pág):

* **Creencias personales**: «Sigues el insularismo» (Mayús+V: tooltip del rito) y «Parte de la fe calcedonia».
* **Tus dogmas personales**: casillas, cada dogma adoptado con su estandarte (realización espiritual y popularidad, iconos en
  pantalla) y su descripción corta; debajo «Rechazar dogma personal» (**Ctrl+Intro**, decisión del jugador) y «Cambiar dogma
  personal» (Intro abre la selección); las casillas libres son «Adoptar Dogma personal» (Intro).
* **Realización espiritual**: valor, nivel («Eres: En gracia», Mayús+V: sus efectos) y las marcas de la barra.
* **Dogmas** (pestaña): Ctrl+2 o Intro en la primera fila lleva a Doctrinas; orden; grupos plegables con cada dogma. En el modo de
  selección, la cabecera, «Dejar de seleccionar» (Intro; Escape nativo en el modo cambio) y cada dogma se elige con **Ctrl+Intro**.
* **Doctrinas** (pestaña): categorías plegables y, por grupo, la doctrina del rito con su estado.

Los nulos (casilla vacía sin TenetType, el dogma que se sustituye fuera del modo cambio, el cabeza del rito) se leen en listas o
datos `lazy` que solo existen con ellos. Ninguna clave de localización con funciones pasa por Localize (pierde el contexto): se
montan con sus getters.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import YES, decimal, num, size, whole
from sheet_engine import Act, Category, NativeKey, NestedRows, RowAction, Scalar, Sheet, Tab, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('personal_beliefs')
SOURCE = 'game/gui/window_personal_beliefs.gui'
ROOT = 'window_personal_beliefs'
NOTICES = ('', 'open', 'category', 'tab', 'native', 'nativekey')
W = 'PersonalBeliefsWindow'
C = f'{W}.GetCharacter'
R = 'Rite'
F = 'Faith'
V = 'GetVariableSystem'
FOLDS = 16
FOLD = "Concatenate('aac_pb_fold_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
DOCTRINE_FOLDS = 24
DOCTRINE_FOLD = "Concatenate('aac_pb_dfold_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
NEVER = f'Not({YES})'
ADDING = f'{W}.IsAddingPersonalTenet'
SWAPPING = f'{W}.IsSwappingPersonalTenet'
PICKING = f'Or({ADDING}, {SWAPPING})'
BROWSING = f'Not({PICKING})'
COOLDOWN = f'{C}.IsPersonalTenetChangeOnCooldown'
TENET = 'TenetType'
NAME = f'{TENET}.GetBaseNameNoTooltip'
# Casillas sin hijos del modelo: sus acciones (rechazar, cambiar) son filas fijas bajo el dogma (window_character.gui usa
# GetNullCharacterDataModel con recuentos que pueden ser cero).
NO_CHILDREN = "GetNullCharacterDataModel('(int32)0')"


def text(literal: str) -> str:
    return f"'{literal}'"


def after(prefix: str, value: str) -> str:
    """«prefijo + valor» solo si el valor no está vacío."""
    return f"Select_CString(StringIsEmpty({value}), '', Concatenate('{prefix}', {value}))"


def hint(reason: str) -> Act:
    """Intro que no actúa y dice qué tecla actúa (lo irreversible va con Ctrl+Intro)."""
    return Act('NOP', enabled=NEVER, reason=text(reason))


# --- Creencias personales (rito y fe) ---
RITE_HEAD = f'{R}.GetHeadOfRite'
OWN_RITE = f'ObjectsEqual(GetPlayer.GetRite.Self, {R}.Self)'
SAME_FAITH_SEPARATE = f'And(ObjectsEqual(GetPlayer.GetFaith.Self, {R}.GetFaith.Self), Not({R}.IsMain))'


def rite_tooltip(head: str) -> str:
    """rite_tooltip (shared/cooltip.gui): nombre, rito (principal) de fe, «Tu rito», divergencia, descripción y cabeza del rito."""
    return join([f'{R}.GetNameNoTooltip', text('. '), f"Select_CString({R}.IsMain, 'Rito principal de fe ', 'Rito de fe ')",
                 f'{R}.GetFaith.GetAdjectiveNoTooltip', f"Select_CString({OWN_RITE}, '. Tu rito', '')",
                 f"Select_CString({SAME_FAITH_SEPARATE}, Concatenate('. Divergencia: ', {decimal(f'CalcDivergenceScore({R}.Self)')}), '')",
                 after('. ', f'{R}.GetDescription'), text('. Cabeza del rito: '), head])


FOLLOWING = join([text('Sigues el '), f'{R}.GetNameNoTooltip'])
FOLLOWING_HEAD = Scalar('following', FOLLOWING, f'{RITE_HEAD}.IsValid', rite_tooltip('Character.GetUINameNoTooltip'),
                        context=RITE_HEAD, lazy=True)
FOLLOWING_NO_HEAD = Scalar('following_no_head', FOLLOWING, f'Not({RITE_HEAD}.IsValid)', rite_tooltip(text('nadie')))
PARENT_FAITH = Scalar('parent_faith', join([text('Parte de la fe '), f'{F}.GetAdjectiveNoTooltip']), YES,
                      join([f'{F}.GetNameNoTooltip', text('. Familia '), f'{F}.GetReligion.GetAdjectiveNoTooltip']))
BELIEFS = (FOLLOWING_HEAD, FOLLOWING_NO_HEAD, PARENT_FAITH)

# --- Estandarte, descripción y tooltip de un dogma ---
TIERS = (('TenetPopularityIsVeryPopular', 'Muy popular'), ('TenetPopularityIsPopular', 'Popular'),
         ('TenetPopularityIsNeutral', 'Neutral'), ('TenetPopularityIsUnpopular', 'Impopular'))
# Macros de data_binding/pam_data_bindings.txt (scripted GUI): falsas todas si la fe no usa popularidad.
TIER = join([f"Select_CString({macro}(TenetType, Faith), '{label}', '')" for macro, label in TIERS])
POPULARITY_SHOWN = f"And(Not({F}.HasTenetStatus({TENET}.Self, 'unknown')), IsUsingTenetPopularity(Faith))"
BANNER = join([text('. Realización espiritual '), 'TenetItem.GetSpiritualFulfillmentCurrent', after('. ', TIER)])
SHORT = f'{TENET}.GetPersonalTenetDescriptionShort({C}.Self)'
ITEM_TEXT = join([NAME, BANNER, after('. ', SHORT)])
# personal_tenet_tooltip: cabecera, glosario, «Dogma personal», popularidad, descripción completa, efectos como dogma de rito y
# descripción del dogma. El estado del dogma (TenetType.GetTenetStatus, un promote) no se lee: el título del grupo ya lo dice.
TENET_TOOLTIP = join([
    NAME, after('. ', f'{TENET}.GetHistoricalGlossary({R}.Self)'), text('. Dogma personal'),
    f"Select_CString({POPULARITY_SHOWN}, Concatenate('. Popularidad dogmática: ', Concatenate({TIER}, Concatenate(' (', "
    f"Concatenate({num(f'{F}.GetTenetPopularityScore({TENET}.Self)')}, ')')))), '')",
    after('. ', f'{TENET}.GetPersonalTenetDescription({C}.Self)'),
    text('. Efectos como dogma de rito: '), f'{TENET}.GetFaithEffectsDescription({R}.Self)',
    after('. ', f'{TENET}.GetDescription({R}.Self)')])
COOLDOWN_TEXT = join([text('Puedes cambiar tus dogmas personales de nuevo en '),
                      f'{C}.GetPersonalTenetChangeCooldownEnd.GetTimeToDate'])
COOLDOWN_TAIL = f"Select_CString({COOLDOWN}, Concatenate('. ', {COOLDOWN_TEXT}), '')"

# --- Tus dogmas personales ---
SLOTS_TITLE = Scalar('slots_title', join([text('Casillas de dogmas personales '), f'{W}.GetPersonalTenetsTitle']), YES,
                     f'{C}.GetPersonalTenetSlotsBreakdown')
SLOT_CONTEXT = ('TenetItem.GetTenet', 'TenetItem.GetFaith', 'TenetItem.GetRite')
REMOVE_TOOLTIP = join([text('Rechazar dogma personal. Cambio de realización espiritual: '), 'TenetItem.GetSpiritualFulfillmentOnLoss',
                       text('. Haz clic para rechazar '), f'{TENET}.GetNameNoTooltip({C}.GetRite)', COOLDOWN_TAIL])
SWAP_TOOLTIP = join([text('Cambiar dogma personal. Realización espiritual actual: '), 'TenetItem.GetSpiritualFulfillmentCurrent',
                     text('. Haz clic para cambiar '), f'{TENET}.GetNameNoTooltip({C}.GetRite)', COOLDOWN_TAIL])
BEING_SWAPPED = f'ObjectsEqual({W}.GetTenetBeingSwapped.Self, {TENET}.Self)'
# Las acciones de una casilla (rechazar, cambiar) cuelgan del padre desplegado fuera de su condición «lazy»: tras rechazar, la casilla
# enfocada queda vacía (sin TenetType) y sus filas no deben crearse (lección de 0.4.1 y 0.6).
NOT_EMPTY = 'Not(TenetItem.IsEmpty)'
# Elegir la otra casilla o el modo de selección muestra la lista de dogmas en la pestaña Dogmas.
TO_TENETS = f"{W}.SetActiveTab('tab_tenets')"
REMOVE = Act(f'{W}.RemovePersonalTenet({TENET}.Self)', enabled=f'Not({COOLDOWN})', reason=COOLDOWN_TEXT, reread=False,
             then=(f'{W}.StopPickingTenet',))
SWAP = Act(f'{W}.StartSwapPersonalTenet({TENET}.Self)', enabled=f'Not({COOLDOWN})', reason=COOLDOWN_TEXT, reread=False,
           then=(TO_TENETS,))
STOP = Act(f'{W}.StopPickingTenet', said=text('Selección cancelada'), reread=False)
SLOTS = NestedRows(
    'slots', f'{W}.GetPersonalTenets', ITEM_TEXT, NO_CHILDREN, detail=TENET_TOOLTIP, context=SLOT_CONTEXT,
    visible='Not(TenetItem.IsEmpty)', lazy=True, numbered=False, actions=(
        RowAction('remove', join([text('Rechazar dogma personal'),
                                  f"Select_CString({COOLDOWN}, '. No disponible', '. Control Intro: rechazar')"]),
                  intro=hint('Control Intro para rechazar'), ctrl=(REMOVE,), detail=REMOVE_TOOLTIP, visible=NOT_EMPTY, lazy=True),
        RowAction('swap', join([text('Cambiar dogma personal'), f"Select_CString({COOLDOWN}, '. No disponible', '. Intro: elegir otro')"]),
                  intro=SWAP, detail=SWAP_TOOLTIP, visible=f'And({NOT_EMPTY}, Not({BEING_SWAPPED}))', lazy=True),
        RowAction('stop_swap', text('Dejar de seleccionar. Intro o Escape'), intro=STOP, visible=f'And({NOT_EMPTY}, {BEING_SWAPPED})', lazy=True,
                  detail=text('Haz clic para dejar de seleccionar un dogma personal')),
    ))
ADD_LABEL = "Localize('PERSONAL_BELIEFS_VIEW_TENETS_ADD_LABEL')"
FREE_SLOTS = NestedRows(
    'free_slots', f'{W}.GetPersonalTenets', join([ADD_LABEL, text('. Intro: ver dogmas')]), None,
    detail=text('Adopta un nuevo dogma personal. Haz clic para ver dogmas'), visible='TenetItem.IsEmpty', lazy=True, numbered=False,
    action=Act(f'{W}.StartAddPersonalTenet', reread=False, then=(TO_TENETS,)))
PERSONAL = (SLOTS_TITLE, SLOTS, FREE_SLOTS)

# --- Realización espiritual ---
LEVEL = f'{C}.GetSpiritualFulfillmentLevel'
VALUE = Scalar('fulfillment_value', join([text('Realización espiritual: '), whole(f'{W}.GetCurrentSpiritualFulfillment')]), YES,
               "Localize('game_concept_spiritual_fulfillment_desc')")
LEVEL_ROW = Scalar('fulfillment_level', join([text('Eres: '), 'SpiritualFulfillmentLevel.GetName']), YES,
                   join(['SpiritualFulfillmentLevel.GetName', text('. '), 'SpiritualFulfillmentLevel.GetSpiritualFulfillmentLevelEffects']),
                   context=LEVEL)
MARK = f'{C}.GetSpiritualFulfillmentLevelByIndex(ComplexBarItem.GetIndex)'
MARKERS = NestedRows(
    'fulfillment_marks', f'{W}.GetComplexBar.GetItems',
    join([whole(f'{MARK}.GetThreshold'), text(', '), 'SpiritualFulfillmentLevel.GetName',
          f"Select_CString({C}.IsSpiritualFulfillmentLevelIndexActive(ComplexBarItem.GetIndex), ', activo', '')",
          # Run 18e48e80: con 100 de realización se oían activas 0, 30, 65 y 95; el nivel en que estás se dice aparte.
          f"Select_CString(EqualTo_int32(ComplexBarItem.GetIndex, {LEVEL}.GetIndex), ', tu nivel', '')"]), None,
    detail=join(['SpiritualFulfillmentLevel.GetName', text('. '), 'SpiritualFulfillmentLevel.GetSpiritualFulfillmentLevelEffects']),
    context=MARK, visible='ComplexBarItem.IsVisible', lazy=True, numbered=False)
FULFILLMENT = (VALUE, LEVEL_ROW, MARKERS)

# --- Pestaña Dogmas ---
TENETS_TAB = f"{W}.IsActiveTab('tab_tenets')"
DOCTRINES_TAB = f"{W}.IsActiveTab('tab_doctrines')"
TABS = (Tab('tenets', TENETS_TAB, "Localize('PERSONAL_BELIEFS_VIEW_TAB_TENETS')"),
        Tab('doctrines', DOCTRINES_TAB, "Localize('PERSONAL_BELIEFS_VIEW_TAB_DOCTRINES')"))
TO_DOCTRINES_ROW = Scalar('to_doctrines', text('Ir a la pestaña Doctrinas: Intro o Control 2'), BROWSING,
                          action=Act(f"{W}.SetActiveTab('tab_doctrines')", reread=False))
PICK_ADD = Scalar('pick_add', text('Elige un dogma personal que adoptar'), ADDING,
                  text('Cada dogma se elige con Control Intro. Escape cierra la ventana'))
PICK_SWAP = Scalar('pick_swap', join([text('Elige un dogma personal para sustituir el '), f'{TENET}.GetNameNoTooltip(GetPlayer.GetRite)']),
                   SWAPPING, text('Cada dogma se elige con Control Intro. Escape deja de seleccionar'),
                   context=f'{W}.GetTenetBeingSwapped', lazy=True)
CANCEL = Scalar('pick_cancel', text('Dejar de seleccionar'), PICKING,
                text('Haz clic para dejar de seleccionar un dogma personal'), action=STOP)
SORTER = f'{W}.GetTenetSortController'
SELECTED_OPTION = 'EqualTo_int32(PdxGuiWidget.GetIndexInDataModel, GetY_CVector2i(TenetSortController.GetOrderBySelectedIndex))'
SORT = NestedRows(
    'sort', "GetNullCharacterDataModel('(int32)1')", text('Ordenar por'), 'TenetSortController.GetOrderByOptions',
    'TenetSortOption.GetName', detail=text('El criterio solo se cambia con el desplegable del juego; el orden se invierte en la fila siguiente'),
    context=SORTER, expanded=NEVER, numbered=False, current=(SELECTED_OPTION, 'TenetSortOption.GetName'))
SORT_ORDER = Scalar(
    'sort_order', join([text('Orden: '), "Select_CString(TenetSortController.GetSortOrder, 'ascendente', 'descendente')",
                        text('. Intro: cambiar')]), YES, text('Haz clic para cambiar'), context=SORTER,
    action=Act('TenetSortController.RevertSortOrder'))
CAN_PICK = f'And(Not(TenetItem.IsPersonalTenet), {C}.CanPickAsPersonalTenet({TENET}.Self))'
# Pie del tooltip en el modo de selección (PERSONAL_BELIEFS_VIEW_TENETS_BROWSE_ADD_FOOTER / …SWAP_FOOTER).
REFUSAL = join([f"Select_CString(TenetItem.IsPersonalTenet, 'Advertencia. Ya practicas este dogma central. ', '')",
                f'{C}.GetCannotPickAsPersonalTenetReason({TENET}.Self)'])


def footer(verb: str) -> str:
    return join([f"Select_CString({CAN_PICK}, 'Haz clic para {verb}', '')", REFUSAL])


def picking_text(verb: str) -> str:
    return join([ITEM_TEXT, f"Select_CString({CAN_PICK}, '. Control Intro: {verb}', '. No disponible')"])


SELECT = Act(f'{W}.SelectNewPersonalTenet(TenetItem.GetTenet.Self)', enabled=f'And({PICKING}, {CAN_PICK})',
             reason=f"Select_CString({PICKING}, Concatenate('No se puede elegir. ', {REFUSAL}), "
                    f"'Para adoptar un dogma, elige antes Adoptar Dogma personal o Cambiar dogma personal en tus dogmas personales')",
             reread=False)
GROUPS = NestedRows(
    'tenet_groups', f'{W}.GetTenetGroupItems',
    join(['TenetGroupItem.GetGroupTitle', text(' ('), num(size('TenetGroupItem.GetTenets')), text(')')]), 'TenetGroupItem.GetTenets',
    child_context='TenetItem.GetTenet', visible=f'Or(TenetGroupItem.CanPick, {BROWSING})', lazy=True, numbered=False,
    expanded=f'Not({V}.Exists({FOLD}))', toggle=f'{V}.Toggle({FOLD})', child_lazy=True,
    child_ctrl=(SELECT,),
    child_variants=(
        # Run 18e48e80: Intro sobre un dogma fuera del modo de selección no decía nada.
        Variant(BROWSING, ITEM_TEXT, TENET_TOOLTIP,
                hint('Para adoptar un dogma, elige antes Adoptar Dogma personal o Cambiar dogma personal en tus dogmas personales')),
        Variant(ADDING, picking_text('adoptar'), join([TENET_TOOLTIP, text('. '), footer('adoptar')]),
                hint('Control Intro para adoptar')),
        Variant(SWAPPING, picking_text('intercambiar'), join([TENET_TOOLTIP, text('. '), footer('intercambiar')]),
                hint('Control Intro para intercambiar'))))
TENETS = (TO_DOCTRINES_ROW, PICK_ADD, PICK_SWAP, CANCEL, SORT, SORT_ORDER, GROUPS)

# --- Pestaña Doctrinas ---
TO_TENETS_ROW = Scalar('to_tenets', text('Ir a la pestaña Dogmas: Intro o Control 1'), BROWSING,
                       action=Act(TO_TENETS, reread=False))
DOCTRINES_HEADER = Scalar('doctrines_header', join([text('Doctrinas del '), f'{R}.GetNameNoTooltip', text('. Tu conocimiento religioso')]))
DOCTRINE = 'DoctrineType'
MAIN_RITE = f'{R}.GetFaith.GetMainRite'
STATUS = (f"Select_CString({R}.HasDoctrine({DOCTRINE}.Self), "
          f"Select_CString({MAIN_RITE}.HasDoctrine({DOCTRINE}.Self), Localize('doctrine_status_rite_mainline'), Localize('doctrine_status_rite')), "
          f"Select_CString({MAIN_RITE}.HasDoctrine({DOCTRINE}.Self), Localize('doctrine_status_mainline'), "
          f"Select_CString(GetPlayer.KnowsDoctrine({DOCTRINE}.Self), Localize('doctrine_status_known'), Localize('doctrine_status_unknown'))))")
# doctrine_type_tooltip: nombre descriptivo, glosario histórico, efectos y descripción.
DOCTRINE_TOOLTIP = join([f'{DOCTRINE}.GetDescriptiveNameNoTooltip(GetPlayer.GetFaith)',
                         after('. ', f'{DOCTRINE}.GetHistoricalGlossary({F}.Self)'),
                         after('. ', f'{DOCTRINE}.GetEffectsDescription(GetPlayer.GetRite)'),
                         after('. ', f'{DOCTRINE}.GetDescription(GetPlayer.GetFaith)')])
MAIN_TAGS = "Or(DoctrineCategoryItem.GetCategoryType.HasTag('main'), DoctrineCategoryItem.GetCategoryType.HasTag('special'))"


def doctrine_rows(key: str, tags: str) -> NestedRows:
    return NestedRows(
        key, f'{W}.GetDoctrines', 'DoctrineCategoryItem.GetCategoryType.GetName', 'DoctrineCategoryItem.GetDoctrineGroupItems',
        join([f'DoctrineGroupItem.GetGroupType.GetName(GetPlayer.GetFaith)', text(': '), f'{DOCTRINE}.GetNameNoTooltip({F}.Self)',
              text(', '), STATUS]),
        child_detail=DOCTRINE_TOOLTIP, child_context='DoctrineGroupItem.GetSelectedDoctrineItem.GetDoctrine',
        visible=f'And({tags}, DoctrineCategoryItem.GetCategoryType.IsVisible)', lazy=True, numbered=False,
        expanded=f'Not({V}.Exists({DOCTRINE_FOLD}))', toggle=f'{V}.Toggle({DOCTRINE_FOLD})')


DOCTRINES = (TO_TENETS_ROW, DOCTRINES_HEADER, doctrine_rows('doctrines_main', MAIN_TAGS),
             doctrine_rows('doctrines_other', f'Not({MAIN_TAGS})'))

CATEGORIES = (
    Category('beliefs', "Localize('PERSONAL_BELIEFS_VIEW_TITLE')", BELIEFS),
    Category('personal', text('Tus dogmas personales'), PERSONAL),
    Category('fulfillment', "Localize('game_concept_spiritual_fulfillment')", FULFILLMENT),
    Category('tenets', TABS[0].label, TENETS, tab='tenets', empty=text('Sin dogmas.')),
    Category('doctrines', TABS[1].label, DOCTRINES, tab='doctrines', empty=text('Sin doctrinas.')),
)
PICK_STATE = f"Select_CString({ADDING}, 'add', Select_CString({SWAPPING}, 'swap', 'none'))"
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_personal_beliefs_sheet',
    identity=join([f'{R}.GetNameNoTooltip', "'/'", f'{F}.GetNameNoTooltip']), categories=CATEGORIES, tabs=TABS, fixed_count=3,
    notices=NOTICES, section_edges=True,
    # 0.7.2: en el modo cambio el botón de la casilla que se sustituye deja de seleccionar con Escape (close_window). Se deja
    # actuar y se anuncia (decisión del jugador).
    native_keys=(NativeKey('stop_swap', 'close_window', f'[{W}.StopPickingTenet]', text('Selección cancelada')),),
    jumps=(
        # Al entrar en el modo de selección el cursor va a su cabecera; al salir (elegido, cancelado o Escape), a las casillas.
        (PICK_STATE, f"Select_CString({ADDING}, 'pick_add', Select_CString({SWAPPING}, 'pick_swap', 'slots_title'))",
         f"Select_CString({PICKING}, 'tenets', 'personal')"),
        # Adoptar o rechazar cambia el recuento de casillas: se relee la categoría.
        (f'{W}.GetPersonalTenetsTitle', "'slots_title'", "'personal'"),
    ))
VARIABLES = (SHEET.variables() + tuple(f'aac_pb_fold_{n}' for n in range(FOLDS)) +
             tuple(f'aac_pb_dfold_{n}' for n in range(DOCTRINE_FOLDS)))
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetPersonalTenets]"', f'datamodel = "[{W}.GetTenetGroupItems]"',
           f'datamodel = "[{W}.GetDoctrines]"', f'onclick = "[{W}.StartAddPersonalTenet]"',
           f'onclick = "[{W}.RemovePersonalTenet( TenetType.Self )]"', f'onclick = "[{W}.StartSwapPersonalTenet( TenetType.Self )]"',
           f'onclick = "[{W}.SelectNewPersonalTenet( TenetItem.GetTenet.Self )]"', 'text = "PERSONAL_BELIEFS_VIEW_FOLLOWING"',
           'hbox_sort_tenets = {', "shortcut = \"tab_1\"", "shortcut = \"tab_2\"")


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella."""
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Alt+R (nativo); Intro: Adoptar, Cambiar, Dejar de seleccionar, pestañas, orden y grupos plegables',
        'confirm': 'Ctrl+Intro (rechazar un dogma y elegir uno en el modo de selección)',
        'close': 'Escape (nativo; en el modo cambio deja de seleccionar)'})
