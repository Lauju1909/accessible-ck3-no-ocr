"""Vista de un título (title_view_window, window_title.gui) con el motor de hojas (0.6.7, AACTI1).

Se abre con Intro sobre un título de iure de la vista de condado, sobre un título de la ficha del personaje, de la
barra lateral o de la lista de condados (DefaultOnCoatOfArmsClick, el clic del escudo nativo). Cuatro categorías con
Re Pág/Av Pág: Resumen (nombre, titular y su relación, reclamaciones, de quién es parte de iure, capital de iure y la
posesión), Vasallos (los títulos de iure por debajo agrupados por dueño y los vasallos que juran al título), Sucesión
(la descripción, la elección y la línea de sucesión) y Acciones.

Intro sobre un título de iure, un título de iure por debajo o la capital abre la vista de ese título: la ventana nativa
cambia de título sin cerrarse, así que la identidad de la hoja es la clave del título y la hoja relee. Intro sobre un
titular abre su ficha. Lo irreversible (crear, destruir, usurpar, hacer primario, quitar leyes) va con Ctrl+Intro y
el juego pide su confirmación (la lee la hoja de confirmaciones). Escape (nativo) cierra la vista y recupera el foco la
hoja que hubiera debajo (la vista de condado, F1…).

0.6.12: el nombre con su rango, la política de guerras fronterizas, el titular y la línea de sucesión como sus retratos
(opinión e iconos de estado), «Yo» y las interacciones con el titular junto a la capital.

Sin lectura todavía: regiones eclesiásticas, órdenes sagradas y compañías mercenarias (la hoja lo dice al abrirlas),
la sucesión por nombramiento (ShowAppointment) y las comprobaciones de fe de los imperios. Las ventanas que abre sin
hoja propia (historia, leyes, buscar vasallo, personalizar título) siguen con sus teclas nativas.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import courtier_item as card
import main_tab_sheet
from gui_expr import num, tick
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('title')
SOURCE = 'game/gui/window_title.gui'
ROOT = 'title_view_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'TitleViewWindow'
T = f'{W}.GetTitle'
HOLDER = f'{T}.GetHolder'
HAS_HOLDER = f'{T}.HasHolder'
MINE = f'And({HAS_HOLDER}, ObjectsEqual({HOLDER}, GetPlayer))'
OTHERS = f'And({HAS_HOLDER}, Not(ObjectsEqual({HOLDER}, GetPlayer)))'
SPECIAL = f'Or({T}.HasClericalRegion, Or({T}.IsHolyOrder, {T}.IsMercenaryCompany))'
OPEN_TITLE = Act('DefaultOnCoatOfArmsClick(Title.GetID)', reread=False)
# Las hojas de diálogo van sobre F1: al abrir una ficha se cierra la ventana (como en casa y dinastía) o conservaría el foco.
CLOSE = (f'{W}.Close',)


def after(prefix: str, value: str) -> str:
    """«, texto» solo con el valor no vacío."""
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


def command(expression: str, tooltip: str) -> Act:
    """Un comando del juego que pide confirmación (CreateCommandPopup); si no es válido, dice el motivo nativo."""
    return Act(f'CreateCommandPopup( {expression} )', enabled=f'IsValidCommand( {expression} )', reason=tooltip, reread=False)


# --- Datos que dependen del titular ---
# 0.6.12: la política de guerras fronterizas y las interacciones junto a la capital preguntan al titular (y a su señor
# supremo), que no existe en un título sin crear. And y Select_CString no cortocircuitan y la disponibilidad de un dato se
# evalúa siempre: un widget que solo existe con titular (su ciclo arranca con trigger_when) deja una marca por dato y la
# disponibilidad lee la marca junto a HasTitular.
TOP_LIEGE = f'{HOLDER}.GetTopLiege'
BORDER_ON, BORDER_OFF = 'top_liege_redirected_to_border_wars_law', 'top_liege_not_redirected_to_border_wars_law'
# Interacciones con el titular junto a la capital de iure (window_title.gui: botones redondos). «Pedir un título sin
# formar» se pregunta al arzobispo o al cabeza de la fe (container_single_interaction) y no se lee.
INTERACTIONS = (('bestow', 'ecclesiastical_bestow_title_interaction', False),
                ('church', 'demand_church_succession_interaction', False),
                ('church_head', 'demand_church_succession_religious_head_interaction', False),
                ('buy_claim', 'buy_claim_interaction', True))


def interaction_call(function: str, key: str, title: bool) -> str:
    target = f", {T}.Self" if title else ''
    return f"Character.{function}('{key}'{target})"


def shown_call(key: str, title: bool) -> str:
    return interaction_call('IsPlayerInteractionShownAndCanPickTitle' if title else 'IsPlayerInteractionShown', key, title)


GUARDS = (('border_on', f"Character.GetTopLiege.HasRealmLaw('{BORDER_ON}')"),
          ('border_off', f"Character.GetTopLiege.HasRealmLaw('{BORDER_OFF}')"),
          *((key, shown_call(name, title)) for key, name, title in INTERACTIONS))


def guard_flag(key: str) -> str:
    return f'aac_ti_g_{key}'


def guarded(key: str) -> str:
    return f"And({HAS_HOLDER}, GetVariableSystem.HasValue('{guard_flag(key)}', 'yes'))"


# --- Resumen ---
HOLDER_NAME = f"Select_CString({HOLDER}.IsPlayer, 'Tú', {HOLDER}.GetUINameNoTooltip)"
HOLDER_RELATION = f'{HOLDER}.GetRelationToString(GetPlayer)'
UNLESS_PLAYER = f"Select_CString({HOLDER}.IsPlayer, '', {after(', ', HOLDER_RELATION)})"
CLAIM = f'GetPlayer.HasClaimOnTitle({T})'
CAPITAL = f'{T}.GetPreferredCapital'
# Cada uno de estos datos depende de un objeto que no existe en todos los títulos (titular, capital, posesión): lazy.
CAPITAL_SHOWN = (f'And({CAPITAL}.IsValid, And(Not({T}.HasFaction), And(Not({T}.IsClericalRegion), '
                 f'Not({T}.HasClericalElector))))')
LIEGES = Rows('lieges', f'{W}.GetLiegeItems',
              join(["'Parte de iure de '", 'TitleItem.GetTitle.GetNameNoTooltip', "'. Intro: abrir el título'"]),
              'Title.GetCOADefaultTooltip', context='TitleItem.GetTitle', action=OPEN_TITLE)
# 0.6.12: el rango bajo el nombre («Ducado título», TV_TIER_INFO) o la descripción especial del título.
RANK = (f"Select_CString(StringIsEmpty({T}.GetSpecialDescription), Concatenate({T}.GetRankConcept, ' título'), "
        f"{T}.GetSpecialDescription)")
# El titular como su retrato: opinión hacia ti e iconos de estado (sin «con tierras»: lo es por ser titular).
HOLDER_TEXT = join(["'Titular: '", HOLDER_NAME, UNLESS_PLAYER,
                    card.when('Not(Character.IsLocalPlayer)', *card.portrait(skip=('con tierras',)))])
BORDER_TEXT = {law: join(["GetLawGroup('border_wars_laws').GetName", "' de '", f'{TOP_LIEGE}.GetPrimaryTitle.GetTierAsNameNoTooltip',
                          "': '", f"GetLaw('{law}').GetName"]) for law in (BORDER_ON, BORDER_OFF)}
SUMMARY = (
    Scalar('name', join([f'{T}.GetNameNoTooltip', "'. '", RANK,
                         f"Select_CString({T}.IsPinned, '. Fijado en la barra lateral', '')"])),
    Scalar('special', "'Título eclesiástico, orden sagrada o compañía mercenaria: partes de esta ventana no tienen lectura todavía'",
           SPECIAL),
    Scalar('uncreated', "'Aún no creado, sin titular'", f'Not({HAS_HOLDER})'),
    Scalar('holder', HOLDER_TEXT, HAS_HOLDER, card.when('Not(Character.IsLocalPlayer)', *card.portrait_detail()), person=HOLDER, person_then=CLOSE, lazy=True,
           context=HOLDER),
    Scalar('lessee', join(["'Arrendado a '", f'{T}.GetLessee.GetUINameNoTooltip']), f'And({HAS_HOLDER}, {T}.IsLeasedOut)',
           person=f'{T}.GetLessee', person_then=CLOSE, lazy=True),
    Scalar('mine', "Localize('TV_MY_TITLE')", MINE),
    Scalar('claim', f'{T}.GetClaimStateFor(GetPlayer)', f'And({OTHERS}, {CLAIM})', lazy=True),
    Scalar('no_claim', "Localize('TV_NO_CLAIM')", f'And({OTHERS}, And(Not({CLAIM}), {T}.CanHaveClaim))'),
    # La política de guerras fronterizas del señor supremo del titular (TITLE_VIEW_ENABLED/DISABLED_BORDER_WARS).
    Scalar('border_on', BORDER_TEXT[BORDER_ON], guarded('border_on'), lazy=True),
    Scalar('border_off', BORDER_TEXT[BORDER_OFF], guarded('border_off'), lazy=True),
    LIEGES,
    Scalar('capital', join([f"Select_CString({T}.HasClericalRegion, 'Capital de la región: ', 'Capital de iure: ')",
                            'Title.GetNameNoTooltip', "'. Intro: abrir el título'"]), CAPITAL_SHOWN, 'Title.GetCOADefaultTooltip',
           action=OPEN_TITLE, context=CAPITAL, lazy=True),
    Scalar('holding', join([f'{W}.GetTypeOfLanded', "': '", 'Holding.GetProvince.GetNameNoTooltip',
                            "'. Intro: ir a la posesión'"]),
           f'And({HAS_HOLDER}, {T}.IsLanded)', "'Ir a la posesión.'",
           action=Act(f'{W}.GoToHolding', reread=False), context=f'{W}.GetHolding', lazy=True),
)

# --- Vasallos ---
GROUP_SIZE = 'GetDataModelSize(DeJureVassalGroupItem.GetTitleItems)'
GROUP_TEXT = (f"Select_CString(EqualTo_string(DeJureVassalGroupItem.GetOwnedBy, ''), Select_CString(EqualTo_int32({GROUP_SIZE}, "
              f"'(int32)1'), '1 título', Concatenate(IntToString({GROUP_SIZE}), ' títulos')), DeJureVassalGroupItem.GetOwnedBy)")
VASSALS = (
    Scalar('vassal_description', f'{W}.GetDeJureDescription', f'DataModelHasItems({W}.GetVassalGroupItems)'),
    # El juego deja vacío el «propiedad de» de algunos grupos (prueba del 24 de octubre de 2026: «Sin texto»); entonces
    # la cabecera dice cuántos títulos tiene el grupo.
    NestedRows('groups', f'{W}.GetVassalGroupItems', GROUP_TEXT, 'DeJureVassalGroupItem.GetTitleItems',
               join(['TitleItem.GetTitle.GetNameNoTooltip', "'. Intro: abrir'"]), child_detail='Title.GetCOADefaultTooltip',
               child_context='TitleItem.GetTitle', child_action=OPEN_TITLE),
    Rows('allegiance', f'{W}.GetTitleAllegianceVassals', join(["'Jura lealtad al título: '", 'Character.GetUINameNoTooltip']),
         person=True, person_then=CLOSE),
)

# --- Sucesión ---
SUCCESSION = (
    Scalar('destroyed', "'El título se destruye al suceder'", f'{T}.IsDestroyedOnSuccession'),
    # 0.7.1 (run cc6994f8): un título sin crear no tiene descripción de sucesión y se oía «Sin texto».
    Scalar('succession_rule', f'{T}.GetSuccessionDescription',
           f"And(Not({T}.IsDestroyedOnSuccession), Not(EqualTo_string({T}.GetSuccessionDescription, '')))"),
    Scalar('election', "'Elección del heredero. Intro: abrir la ventana de la elección'",
           f"And(Not({T}.IsDestroyedOnSuccession), And({T}.HasSuccessionOrder('election'), Not({T}.HasClericalRegion)))",
           "'Muestra la ventana de la elección.'", action=Act(f'{W}.OpenElection', reread=False)),
    Rows('line', f'{W}.GetLineOfSuccession',
         join(['Character.GetUINameNoTooltip', after(', ', 'Character.GetRelationToString(GetPlayer)'), *card.portrait()]),
         join(card.portrait_detail()), person=True, person_then=CLOSE,
         available=f'And(Not({T}.IsDestroyedOnSuccession), Not({W}.ShowAppointment))'),
)

# --- Acciones ---
CREATE_SHOWN = (f'And(Nor4({T}.IsBarony, {HAS_HOLDER}, {T}.IsNobleFamilyTitle, {T}.HasClericalRegion), '
                f'Or(Not(IsNomad(GetPlayer)), GreaterThanOrEqualTo_int32(GetPlayer.GetPrimaryTitle.GetTierFrame, {T}.GetTierFrame)))')
PIETY = "GetPlayer.GetGovernment.HasRule( 'considers_piety_for_title_creation' )"
MAKE_PRIMARY = (f'And({MINE}, And({W}.CanMakePrimary, Not(GreaterThan_CFixedPoint('
                f"GetPlayer.MakeScope.Var('hide_make_primary_title').GetValue, '(CFixedPoint)0'))))")
LANDED_HOLDER = f'And({HAS_HOLDER}, Not({SPECIAL}))'
DESTROY = f'And({LANDED_HOLDER}, And({W}.ShowDestroy, And(Not({T}.IsClericalRegion), Not({T}.HasClericalElector))))'
USURP = (f'And({LANDED_HOLDER}, And(Not({MINE}), And({W}.ShowUsurp, Or(Not(IsNomad(GetPlayer)), '
         f'GreaterThanOrEqualTo_int32(GetPlayer.GetPrimaryTitle.GetTierFrame, {T}.GetTierFrame)))))')
FIND_VASSAL = f'And({MINE}, And({T}.CanUseFindVassal(GetPlayer), Not({T}.IsLeasedOut)))'
NOMAD = "GetDecisionWithKey('nomad_higher_tier_title_decision')"
NOMAD_SHOWN = f'And({NOMAD}.IsShownForPlayer, ObjectsEqual({T}.Self, GetPlayer.GetPrimaryTitle.GetDeJureLiege))'


def requirement(key: str, text: str, enough: str, available: str = 'Not(' + PIETY + ')') -> Scalar:
    """Un requisito para crear el título: su texto del juego y si se cumple."""
    return Scalar(key, join([text, f"Select_CString({enough}, ', cumplido', ', sin cumplir')"]),
                  f'And({CREATE_SHOWN}, {available})', lazy=True)


def interaction_row(key: str, name: str, title: bool) -> Scalar:
    valid = interaction_call('IsPlayerInteractionWithTargetTitleValid' if title else 'IsPlayerInteractionValid', name, title)
    tooltip = interaction_call('GetPlayerInteractionWithTargetTitleTooltip' if title else 'GetPlayerInteractionTooltip', name, title)
    opened = interaction_call('OpenPlayerInteractionWithTargetTitle' if title else 'OpenPlayerInteraction', name, title)
    return Scalar(f'ia_{key}', join([f"Localize('{name}')", f"Select_CString({valid}, '. Intro: abrir', "
                                     "'. No disponible, Mayús+V lee el motivo')"]),
                  guarded(key), tooltip, action=Act(opened, valid, tooltip, reread=False), context=HOLDER, lazy=True)


INTERACTION_ROWS = tuple(interaction_row(*entry) for entry in INTERACTIONS)

ACTIONS = (
    Scalar('customize', "'Personalizar el título. Intro: abrir la personalización'", f'{T}.CanPlayerCustomizeTitle',
           "'Personalizar título.'", action=Act(f'OpenTitleCustomizationWindow({T})', reread=False)),
    Scalar('pin', f"Select_CString({T}.IsPinned, 'Fijado en la barra lateral. Intro: quitar', "
                  f"'No fijado en la barra lateral. Intro: fijar')",
           detail="'Sigue este título fijándolo a la barra lateral a la derecha de la pantalla.'",
           action=Act('Title.ToggleTitlePinned', reread=False,
                      said="Select_CString(Title.IsPinned, 'Quitado de la barra lateral', 'Fijado en la barra lateral')"),
           context=T),
    Scalar('claimants', join([num(f'{W}.GetNumberOfClaimants'), "' pretendientes'",
                              f"Select_CString(GreaterThan_int32({W}.GetNumberOfClaimants, '(int32)0'), "
                              "'. Intro: ver la lista', '')"]),
           f'And({T}.CanHaveClaim, Not({HOLDER}.GetGovernment.IsType(\'landless_adventurer_government\')))',
           action=Act(f'{W}.ToggleClaimants', enabled=f'GreaterThan_int32({W}.GetNumberOfClaimants, \'(int32)0\')',
                      reason="'Nadie pretende este título'", reread=False)),
    Scalar('history', "'Historia del título. Intro: abrirla (sin lectura todavía)'",
           f'And(Not({T}.IsBarony), Not({T}.HasFaction))', action=Act(f'{W}.ToggleHistory', reread=False)),
    Scalar('back', "'Volver a la vista anterior. Intro: volver'", 'HasViewHistory', 'GetViewHistoryTooltip',
           action=Act('OpenFromViewHistory', reread=False)),
    # Botón «Yo» de la cabecera (CV_TOOLTIP_ME_BUTTON): tu ficha.
    Scalar('me', "'Tu personaje. Intro: abrir tu ficha'", detail="Localize('CV_TOOLTIP_ME_BUTTON')", person='GetPlayer',
           person_then=CLOSE),
    *INTERACTION_ROWS,
    Scalar('find_vassal', "'Buscar un vasallo para este título. Intro: abrir la lista (sin lectura todavía)'", FIND_VASSAL,
           "'Puedes conceder títulos a uno de tus vasallos, de tus invitados o a cualquier cortesano de tu reino.'",
           action=Act(f'{W}.ToggleFindVassalListWindow', reread=False)),
    Scalar('laws', "'Cambiar las leyes de sucesión del título. Intro: abrir las leyes (sin lectura todavía)'",
           f'And({MINE}, {W}.CanAddLaws)', action=Act(f'{W}.ToggleLaws', reread=False)),
    Scalar('clear_laws', join(["'Quitar las leyes del título'", f"Select_CString(IsValidCommand({W}.GetClearLaws), "
                               f"'. Ctrl+Intro: pedir la confirmación', '. No disponible, Mayús+V lee el motivo')"]),
           f'And({MINE}, {T}.HasLaws)', f'{W}.GetClearLawsButtonTooltip',
           ctrl=(command(f'{W}.GetClearLaws', f'{W}.GetClearLawsButtonTooltip'),), lazy=True),
    Scalar('make_primary', "'Hacer este título el primario. Ctrl+Intro: hacerlo primario'", MAKE_PRIMARY,
           "'Convierte este título en tu título primario.'",
           ctrl=(Act(f'{W}.MakePrimary', reread=False, said="'Título primario cambiado'"),)),
    Scalar('destroy', join(["'Destruir el título'", f"Select_CString(IsValidCommand({W}.GetDestroyTitle), "
                            f"'. Ctrl+Intro: pedir la confirmación', '. No disponible, Mayús+V lee el motivo')"]),
           DESTROY, f'{W}.GetDestroyTitleButtonTooltip',
           ctrl=(command(f'{W}.GetDestroyTitle', f'{W}.GetDestroyTitleButtonTooltip'),), lazy=True),
    Scalar('usurp', join(["'Usurpar el título'", f"Select_CString(IsValidCommand({W}.GetUsurpTitle), "
                          f"'. Ctrl+Intro: pedir la confirmación', '. No disponible, Mayús+V lee el motivo')"]),
           USURP, f'{W}.GetUsurpTitleButtonTooltip',
           ctrl=(command(f'{W}.GetUsurpTitle', f'{W}.GetUsurpTitleButtonTooltip'),), lazy=True),
    # Crear el título: los requisitos que muestra el juego y su botón (Intro nativo cedido: pide una confirmación).
    requirement('create_dejure', f'{W}.GetMinimumDeJureText', f'{W}.HasEnoughCounties'),
    requirement('create_gold', f'{W}.GetMinimumGoldText', f'{W}.HasEnoughGold'),
    # 0.7.1 (run cc6994f8): como el juego, solo mientras no se cumple; cumplido, su texto viene vacío («, cumplido»).
    requirement('create_titles', f'{W}.GetTitlesOfTierText', f'{W}.HasTitlesOfTier',
                f'And(Not({PIETY}), Not({W}.HasTitlesOfTier))'),
    Scalar('create_piety', f'{W}.GetMinimumPietyText', f'And({CREATE_SHOWN}, {PIETY})', f'{W}.GetMinimumPietyCostTooltip',
           lazy=True),
    requirement('create_piety_level', f'{W}.GetMinimumPietyLevelText', f'{W}.HasEnoughPietyLevel',
                f"And({PIETY}, GreaterThan_int32({T}.GetTierFrame, '(int32)3'))"),
    Scalar('create', join(["'Crear el título: '", f'{W}.GetGainText',
                           f"Select_CString(IsValidCommand({W}.GetCreateTitle), '. Ctrl+Intro: pedir la confirmación', "
                           "'. No disponible, Mayús+V lee el motivo')"]),
           CREATE_SHOWN, f'{W}.GetCreateTitleButtonTooltip',
           ctrl=(command(f'{W}.GetCreateTitle', f'{W}.GetCreateTitleButtonTooltip'),), lazy=True),
    Scalar('nomad', "'Crear el título con la decisión de los nómadas. Intro: abrir la decisión'", NOMAD_SHOWN,
           "'Abre el detalle de la decisión.'", action=Act("OpenGameViewData( 'decision_detail', Decision.Self)", reread=False),
           context=NOMAD, lazy=True),
)

CATEGORIES = (
    Category('summary', "'Resumen del título'", SUMMARY),
    Category('vassals', "'Vasallos y títulos de iure por debajo'", VASSALS, empty="'Sin títulos de iure por debajo.'"),
    Category('succession', "'Sucesión'", SUCCESSION, empty="'Sin sucesión que mostrar.'"),
    Category('actions', "'Acciones'", ACTIONS, empty="'Sin acciones.'"),
)
class TitleSheet(Sheet):
    def extra_keys(self) -> str:
        """Marcas de los datos del titular: solo existen con titular y su ciclo arranca con él (trigger_when)."""
        statements = '\n'.join(set_value(guard_flag(key), f"Select_CString({condition}, 'yes', '')") for key, condition in GUARDS)
        cycle = tick(f'{self.p}holder_guard', statements).replace('trigger_on_create = yes', f'trigger_when = "[{HAS_HOLDER}]"')
        return f'''widget = {{ name = {self.p}holder_scope size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{HAS_HOLDER}]"
        widget = {{ name = {self.p}holder_guard size = {{ 1 1 }} alwaystransparent = yes
            datacontext = "[{HOLDER}]"
            {cycle}
        }}
    }}'''


SHEET = TitleSheet(
    **sheet_options(SPEC), root=W, root_widget='aac_title_sheet', identity=f'{T}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    ceded=('[CreateCommandPopup( TitleViewWindow.GetCreateTitle )]', "[OpenGameViewData( 'decision_detail', Decision.Self)]"))
VARIABLES = SHEET.variables() + tuple(guard_flag(key) for key, _ in GUARDS)
MARKERS = ('datacontext = "[TitleViewWindow.GetTitle]"', 'onclick = "[TitleViewWindow.Close]"',
           'datamodel = "[TitleViewWindow.GetLiegeItems]"', 'datamodel = "[TitleViewWindow.GetVassalGroupItems]"',
           'datamodel = "[TitleViewWindow.GetLineOfSuccession]"', 'onclick = "[DefaultOnCoatOfArmsClick(Title.GetID)]"',
           'onclick = "[CreateCommandPopup( TitleViewWindow.GetCreateTitle )]"')


# 0.6.11 (prueba del 24 de octubre de 2026): con los pretendientes abiertos, Escape lo recibía el cierre de la vista del
# título, que cierra también los pretendientes, y el foco volvía a la hoja de debajo (F2) en vez de a esta. Mientras los
# pretendientes están abiertos ese cierre cede su tecla al de los pretendientes (ClaimantsWindow.Close).
CLOSE_ALL = 'onclick = "[TitleViewWindow.CloseClaimants]"'
CLAIMANTS_OPEN = "GetVariableSystem.HasValue('aac_cl_open', 'yes')"


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella; el cierre nativo cede ante los pretendientes."""
    if source.count(CLOSE_ALL) != 1:
        raise ValueError('Cierre nativo de la vista del título no reconocido.')
    at = source.index(CLOSE_ALL) + len(CLOSE_ALL)
    cede = (at, at, f' enabled = "[Not({CLAIMANTS_OPEN})]"')
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session,
                                     [*main_tab_sheet.lifecycle(source, ROOT, SHEET.v('open')), cede])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro sobre un título de iure en la vista de condado, en F1 o en la barra lateral',
                                              'activate': 'Intro sobre un título (abre su vista), un titular (su ficha) o una acción',
                                              'confirm': 'Ctrl+Intro (crear, destruir, usurpar, hacer primario, quitar leyes)',
                                              'close': 'Escape (nativo)'})
