"""Fe y rito (faith_window, window_faith.gui) con el motor de hojas (0.6.17, AACFH1).

Se abre con Intro sobre «Fe» en F1 (OpenGameViewData('faith', Rite.Self), el clic nativo del botón del rito), desde la vista de
condado, la lista de vasallos o el ledger: la hoja toma el foco con la ventana, sea cual sea la vía. La ventana muestra **un rito**
(`FaithWindow.GetSelectedRite`: el tuyo, el de otro personaje o uno separado) dentro de su fe. Tiene tres pestañas (Creencias, Órdenes
sagradas y Lugares sagrados, Ctrl+1…3 nativos) y tres subventanas (Religión, Rito y Detalles de la fe con Alt+D) que esta entrega no
lee. Siete categorías (Re Pág/Av Pág), en el orden de la ventana:

* **Rito**: nombre y condición del rito (principal o separado, herético, el tuyo), su divergencia, la fe y su familia, el fervor,
  los ritos separados y los aspirantes, tu cumplimiento espiritual y cómo se consideran tu rito y este.
* **Cabezas y aspirantes**: cabeza de la fe, cabeza del rito y aspirantes (Intro abre su ficha y cierra la ventana).
* **Preceptos centrales**, **Doctrinas** (por categoría, plegables con Intro), **Virtudes y pecados**.
* **Lugares sagrados** y **Órdenes sagradas**, con lo que lee la ventana.

Sin lectura todavía: comparar fes (religión, rito y precepto), santos, reformar o crear un rito, convertirse y los botones que abren
otras ventanas. Los nulos (cabeza de la fe, cabeza del rito) se leen en contextos `lazy` que solo existen con ellos.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import courtier_item as card
import main_tab_sheet
from gui_expr import YES, decimal, has_items, num, size, whole
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('faith')
SOURCE = 'game/gui/window_faith.gui'
ROOT = 'faith_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'FaithWindow'
F = 'Faith'
R = 'Rite'
text = card.text
CLOSE = (f'{W}.Close',)
FOLDS = 16
FOLD = "Concatenate('aac_fh_fold_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
PLAYER_RITE = f'ObjectsEqual(GetPlayer.GetRite.Self, {R}.Self)'
OWN_FAITH = f'ObjectsEqual(GetPlayer.GetFaith, {F}.Self)'
DIVERGENCE = f'CalcDivergenceScore({R}.Self)'
THRESHOLD = f'{R}.GetFaith.GetHeresyThreshold'
HERETICAL = f'GreaterThanOrEqualTo_CFixedPoint({DIVERGENCE}, {THRESHOLD})'
HEAD = f'{F}.GetReligiousHead'
RITE_HEAD = f'{R}.GetHeadOfRite'


def after(prefix: str, value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


def percent(value: str) -> str:
    """«|%0» de la divergencia: una fracción (prueba del 28 de octubre: 37 de 65 daba «0%» sin multiplicar)."""
    return join([whole(f"Multiply_CFixedPoint({value}, '(CFixedPoint)100')"), "'%'"])


# --- Rito ---
STATUS = join([f"Select_CString({R}.IsMain, '. Rito principal', '. Rito separado')",
               f"Select_CString({HERETICAL}, '. Rito herético', '')", f"Select_CString({PLAYER_RITE}, '. Tu rito', '')"])
RITE_NAME = Scalar('rite_name', join([f'{R}.GetNameNoTooltip', STATUS]), YES, f'{R}.GetDescription')
DIVERGENCE_ROW = Scalar(
    'divergence', join([text('Divergencia de rito: '), percent(f'CalcDivergencePercent({R}.Self)')]), f'Not({R}.IsMain)',
    join([text('Divergencia: '), decimal(DIVERGENCE), text('. Umbral de herejía: '), decimal(THRESHOLD),
          f"Select_CString({HERETICAL}, '. El rito es herético', '')"]))
FAITH_ROW = Scalar(
    'faith', join([text('Fe '), f'{F}.GetAdjectiveNoTooltip']), YES,
    join([text('Familia '), f'{F}.GetReligion.GetAdjectiveNoTooltip', f"Select_CString({F}.IsUnreformed, '. Sin reformar', '. Organizada')",
          text('. '), num(f'{F}.GetNumberOfFollowers'), text(' practicantes en '), num(f'{F}.GetNumberOfCountiesOfFaith'),
          text(' condados')]))
FERVOR = Scalar(
    'fervor', join([text('Fervor: '), whole(f'{F}.GetFervor'), text(' %'),
                    f"Select_CString(GreaterThan_CFixedPoint({F}.GetYearlyFervorChange, '(CFixedPoint)0'), ', en aumento', "
                    f"Select_CString(LessThan_CFixedPoint({F}.GetYearlyFervorChange, '(CFixedPoint)0'), ', en descenso', ''))"]), YES,
    join([f'{F}.GetYearlyFervorChangeDesc', text('. '), f'{F}.GetFervorChangelog']))
RITES_COUNT = Scalar('rites_count', join([num(f"Subtract_int32({size(f'{F}.GetRites')}, '(int32)1')"), text(' ritos separados')]),
                     f"And({R}.IsMain, GreaterThan_int32({size(f'{F}.GetRites')}, '(int32)1'))")
NO_RITES = Scalar('no_rites', text('No hay ritos separados'), f"And({R}.IsMain, EqualTo_int32({size(f'{F}.GetRites')}, '(int32)1'))")
CHALLENGERS_COUNT = Scalar('challengers_count', join([num(size(f'{F}.GetChallengers')), text(' aspirantes a cabeza de la fe')]),
                           f'And({R}.IsMain, {has_items(f"{F}.GetChallengers")})')
# 0.7.2: el juego la llama «Realización espiritual» (game_concept_spiritual_fulfillment); al lado está el botón de las creencias
# personales (button_personal_beliefs, el mismo onclick que Ctrl+Alt+R), que Intro pulsa.
FULFILMENT = Scalar(
    'fulfilment', join([text('Realización espiritual: '), 'Character.GetSpiritualFulfillmentLevelWithTooltip',
                        text('. Intro: ver tus creencias personales')]), OWN_FAITH,
    join([text('Puntos: '), decimal('GetPlayer.GetSpiritualFulfillment')]), context='GetPlayer', lazy=True,
    action=Act("ToggleGameViewData('personal_beliefs_window', GetPlayer.Self)", reread=False))
HOSTILITY = f'And(Not({OWN_FAITH}), {R}.IsVisibleInGui)'
OUR_VIEW = Scalar('our_view', join([text('Consideramos este rito de condición '), f'GetPlayer.GetRite.GetRelationNameTo({R}.Self)']), HOSTILITY)
THEIR_VIEW = Scalar('their_view', join([text('Nos consideran de condición '), f'{R}.GetRelationNameTo(GetPlayer.GetRite)']), HOSTILITY)
BACK = Scalar('back', text('Volver a la vista anterior. Intro: volver'), 'HasViewHistory', 'GetViewHistoryTooltip',
              action=Act('OpenFromViewHistory', reread=False))
RITE = (RITE_NAME, FAITH_ROW, FERVOR, DIVERGENCE_ROW, RITES_COUNT, NO_RITES, CHALLENGERS_COUNT, OUR_VIEW, THEIR_VIEW, FULFILMENT, BACK)

# --- Cabezas y aspirantes ---
PERSON = join(['Character.GetUINameNoTooltip', text(', '), card.years('Character.GetAge'), card.dead(), text('. Intro: abrir su ficha')])
RELATION = 'Character.GetRelationToString(GetPlayer)'
HEAD_ROW = Scalar('head_of_faith', join([text('Cabeza de la fe: '), PERSON]), f'{HEAD}.IsValid',
                  join(['Character.GetRelationToStringExtended(GetPlayer)']), person='Character', person_then=CLOSE, context=HEAD, lazy=True)
NO_HEAD = Scalar('no_head_of_faith', f"Select_CString({F}.HasDoctrineByKey('doctrine_no_head'), 'Sin cabeza de la fe', "
                                      "'Cabeza de la fe: vacante')", f'Not({HEAD}.IsValid)')
RITE_HEAD_ROW = Scalar(
    'head_of_rite', join([text('Cabeza del rito: '), PERSON]),
    f'And({RITE_HEAD}.IsValid, Not(ObjectsEqual({RITE_HEAD}.Self, {HEAD}.Self)))',
    join(['Character.GetRelationToStringExtended(GetPlayer)']), person='Character', person_then=CLOSE, context=RITE_HEAD, lazy=True)
CHALLENGER_VISIBLE = f'Or(ObjectsEqual(Character.GetRite.Self, {R}.Self), {R}.IsMain)'
# Intro abre la ficha y cierra la ventana (NestedRows no tiene person_then): la hoja está sobre F1 y se quedaría con el foco.
OPEN_PERSON = Act('DefaultOnCharacterClick(Character.GetID)', then=CLOSE, reread=False)
CHALLENGERS = NestedRows(
    'challengers', f'{F}.GetChallengers',
    join([text('Aspirante a cabeza de la fe: '), PERSON]), None, detail='Character.GetRelationToStringExtended(GetPlayer)',
    context='Challenger.GetChallengerTitle.GetHolder', visible=CHALLENGER_VISIBLE, action=OPEN_PERSON, numbered=False)
PEOPLE = (HEAD_ROW, NO_HEAD, RITE_HEAD_ROW, CHALLENGERS)

# --- Preceptos centrales ---
TENET = 'TenetType'
TENET_ROWS = NestedRows(
    'tenet_rows', f'{W}.GetCoreTenetItems',
    join([f'{TENET}.GetBaseNameNoTooltip', f"Select_CString({F}.HasTenetStatus({TENET}.Self, 'unknown'), ', desconocido', '')"]), None,
    detail=join([f'{TENET}.GetFaithEffectsDescription({R}.Self)', text('. '), f'{TENET}.GetDescription({R}.Self)',
                 f"Select_CString({R}.IsMain, '', Concatenate('. Divergencia de rito: ', {decimal('TenetItem.GetDivergence')}))"]),
    context=('TenetItem.GetTenet', 'TenetItem.GetFaith', 'TenetItem.GetRite'), visible=f'{TENET}.IsValid', numbered=False)

# --- Doctrinas ---
DOCTRINE = 'DoctrineType'
CATEGORY_TITLE = 'DoctrineCategoryItem.GetCategoryType.GetName'
GROUP_TITLE = f'DoctrineGroupItem.GetGroupType.GetName({F}.Self)'
DOCTRINE_ROWS = NestedRows(
    'doctrine_rows', f'{W}.GetDoctrineCategoryItems', CATEGORY_TITLE, 'DoctrineCategoryItem.GetDoctrineGroupItems',
    join([GROUP_TITLE, text(': '), f'{DOCTRINE}.GetNameNoTooltip({F}.Self)',
          f"Select_CString({R}.HasDoctrine({DOCTRINE}.Self), '', ', doctrina del rito principal')"]),
    child_detail=join([f'{DOCTRINE}.GetEffectsDescription(GetPlayer.GetRite)', text('. '), f'{DOCTRINE}.GetDescription(GetPlayer.GetFaith)',
                       f"Select_CString({R}.IsMain, '', Concatenate('. Divergencia de rito: ', "
                       f"{decimal('DoctrineGroupItem.GetSelectedDoctrineItem.GetDivergence')}))"]),
    visible='DoctrineCategoryItem.GetCategoryType.IsVisible', numbered=False,
    expanded=f'Not(GetVariableSystem.Exists({FOLD}))', toggle=f'GetVariableSystem.Toggle({FOLD})',
    child_context='DoctrineGroupItem.GetSelectedDoctrineItem.GetDoctrine', lazy=True)

# --- Virtudes y pecados ---
TRAIT = 'Trait.GetNameNoTooltipWithDefault(GetPlayer.Self)'
VIRTUES = Rows('virtue_rows', f'{W}.GetVirtues', join([text('Virtud: '), TRAIT]), 'VirtueOrSinItem.GetFullDescription',
               context='VirtueOrSinItem.GetTrait')
SINS = Rows('sin_rows', f'{W}.GetSins', join([text('Pecado: '), TRAIT]), 'VirtueOrSinItem.GetFullDescription',
            context='VirtueOrSinItem.GetTrait')

# --- Lugares sagrados ---
SITE = 'HolySiteItem'
SITE_HEAD = join(['HolySite.GetNameNoTooltip', text('. '), f"Select_CString({SITE}.IsEminent, 'Lugar sagrado eminente', 'Lugar sagrado')"])
SITE_OPEN = Act("ToggleGameViewData('holy_site', HolySite.Self)", reread=False)
SITE_CONTROLLED = join([SITE_HEAD, f"Select_CString({SITE}.IsHeldByFaith, '. En posesión del ', '. Advertencia. En posesión del ')",
                        'HolySite.GetController.GetRite.GetNameNoTooltip', text('. Intro: ver el lugar sagrado')])
SITE_VARIANTS = (Variant('HolySite.GetCounty.HasHolder', SITE_CONTROLLED, f'HolySite.GetEffectDesc({F}.Self)', SITE_OPEN),
                 Variant('Not(HolySite.GetCounty.HasHolder)', join([SITE_HEAD, text('. Intro: ver el lugar sagrado')]),
                         f'HolySite.GetEffectDesc({F}.Self)', SITE_OPEN))


def sites(key: str, model: str) -> Rows:
    return Rows(key, f'{W}.{model}', "''", variants=SITE_VARIANTS, lazy=True, context=f'{SITE}.GetHolySite')


ADHERENTS = f'{R}.GetAdherentNamePluralNoTooltip'
RITE_SITES = f'{W}.GetSelectedRiteHolySiteItems'
SITES_HEADER = Scalar('sites_header', join([text('Lugares sagrados de la fe '), f'{R}.GetFaith.GetAdjectiveNoTooltip', text(' en manos de los '),
                                            ADHERENTS]), f'Not(IsDataModelEmpty({RITE_SITES}))')
SITES_NONE = Scalar('sites_none', join([text('Los '), ADHERENTS, text(' no controlan lugares sagrados de la fe '),
                                        f'{F}.GetAdjectiveNoTooltip']), f'IsDataModelEmpty({RITE_SITES})')
SITES_OTHER_RITES_HEADER = Scalar('sites_other_rites_header', join([text('Lugares sagrados en manos de otros ritos de la fe '),
                                                                    f'{F}.GetAdjectiveNoTooltip']),
                                  f'Not(IsDataModelEmpty({W}.GetOtherRiteHolySiteItems))')
SITES_OTHER_FAITHS_HEADER = Scalar('sites_other_faiths_header', text('Lugares sagrados en manos de otras fes'),
                                   f'Not(IsDataModelEmpty({W}.GetOtherFaithHolySiteItems))')
SITES = (SITES_HEADER, SITES_NONE, sites('sites_rite', 'GetSelectedRiteHolySiteItems'), SITES_OTHER_RITES_HEADER,
         sites('sites_other_rites', 'GetOtherRiteHolySiteItems'), SITES_OTHER_FAITHS_HEADER,
         sites('sites_other_faiths', 'GetOtherFaithHolySiteItems'))

# --- Órdenes sagradas ---
ORDER = 'HolyOrder'
# Los elementos del modelo son HiredTroopItem (la tarjeta de window_military.gui): la orden está en GetHolyOrder. Con el contexto
# de HolyOrder las lecturas no resolvían y la categoría se quedaba muda (prueba del 28 de octubre).
ORDER_ROWS = Rows(
    'order_rows', f'{W}.GetHolyOrders',
    join([f'{ORDER}.GetNameNoTooltip', f"Select_CString({ORDER}.IsMilitary, ', orden militar', ', orden monástica')",
          text(', rito '), f'{ORDER}.GetRite.GetNameNoTooltip',
          f"Select_CString(GreaterThan_CFixedPoint(CalcDivergenceScore({ORDER}.GetRite.Self), '(CFixedPoint)0'), "
          f"Concatenate(', divergencia ', {whole(f'{ORDER}.GetDivergence')}), '')",
          text(', '), num(size(f'{ORDER}.GetLeasedTitles')), text(' posesiones. Intro: ver su título')]),
    "''", context='HiredTroopItem.GetHolyOrder',
    action=Act(f"OpenGameViewData('title_view_window', {ORDER}.GetTitle)", reread=False))
NO_ORDERS = Scalar('no_orders', text('No hay órdenes sagradas de la fe'), f"IsDataModelEmpty({W}.GetHolyOrders)")

# --- Acciones (los botones de debajo de las doctrinas) ---
OPEN_RITE_CREATION = Act(f"OpenGameViewData('rite_creation', {W}.GetSelectedRite)", reread=False)
EDIT_RITE = Scalar(
    'edit_rite', join([f"Select_CString({R}.GetFaith.IsUnreformed, 'Reformar rito', 'Modificar rito')", text('. Intro: abrir')]),
    f'And(GetPlayer.IsValid, {W}.CanEditRite)',
    join([text('El cabeza del rito puede, solo una vez en su vida, ajustar los preceptos centrales y las doctrinas de su rito'),
          f"Select_CString({R}.GetFaith.IsUnreformed, Concatenate('. Reformar ', Concatenate(GetPlayer.GetFaith.GetName, ' la convertirá en una fe organizada')), '')"]),
    action=OPEN_RITE_CREATION)
CREATE_RITE = Scalar(
    'create_rite', join([f"Select_CString(GetPlayer.GetFaith.IsUnreformed, 'Reformar rito', "
                         f"Concatenate('Crear rito separado de la fe ', GetPlayer.GetFaith.GetAdjectiveNoTooltip))", text('. Intro: abrir')]),
    f'And(GetPlayer.IsValid, {W}.CanCreateRite)',
    join([text('Crear un rito nuevo eligiendo preceptos centrales y doctrinas. Con suficiente divergencia se crea una fe nueva')]),
    action=OPEN_RITE_CREATION)
ACTIONS = (EDIT_RITE, CREATE_RITE)

CATEGORIES = (
    Category('rite', text('Rito'), RITE),
    Category('people', text('Cabezas y aspirantes'), PEOPLE, empty=text('Sin personajes.')),
    Category('tenets', text('Preceptos centrales'), (TENET_ROWS,), empty=text('Sin preceptos.')),
    Category('virtues', text('Pecados y virtudes'), (SINS, VIRTUES), empty=text('Sin virtudes ni pecados.')),
    Category('doctrines', text('Doctrinas'), (DOCTRINE_ROWS,), empty=text('Sin doctrinas.')),
    Category('actions', text('Acciones'), ACTIONS, empty=text('Sin acciones disponibles.')),
    Category('sites', text('Lugares sagrados'), SITES, empty=text('Sin lugares sagrados.')),
    Category('orders', text("Órdenes militares"), (NO_ORDERS, ORDER_ROWS), empty=text('Sin órdenes sagradas.')),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_faith_sheet', identity=join([f'{F}.GetNameNoTooltip', "'/'", f'{R}.GetNameNoTooltip']),
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    section_edges=True)
VARIABLES = SHEET.variables() + tuple(f'aac_fh_fold_{n}' for n in range(FOLDS))
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetCoreTenetItems]"', f'datamodel = "[{W}.GetDoctrineCategoryItems]"',
           f'datamodel = "[{W}.GetSelectedRiteHolySiteItems]"', f'datamodel = "[{W}.GetHolyOrders]"', f'datamodel = "[{W}.GetSins]"',
           'datamodel = "[Faith.GetChallengers]"', 'text = "FAITH_VIEW_RITE_COOLTIP_GETNAME"',
           'datamodel = "[DoctrineCategoryItem.GetDoctrineGroupItems]"')


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella."""
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro en F1 sobre «Fe» (ficha de la cabeza de la fe, de la del rito o de un aspirante; grupos de doctrinas)',
        'close': 'Escape (nativo)'})
