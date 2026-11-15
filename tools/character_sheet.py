"""Ficha de personaje de la campaña (F1, character_window) navegable por categorías.

Zona fija: la parte de la ficha que no cambia con la pestaña. Zona de pestaña:
los subgrupos de la pestaña activa (Familia, Relación, Cortesanos, Súbditos,
Subordinados), con las mismas condiciones de visibilidad del original. Las
pestañas se cambian con los atajos nativos Ctrl+1…4; el mod solo observa el
cambio y lleva el cursor a la pestaña. Retroceso es el botón nativo
button_back (OpenFromViewHistory); el mod solo avisa cuando no hay historial.

El foco «character» sustituye a «campaign» mientras la ventana está abierta.
La ficha publica AACF1 en un buzón; solo el emisor único de la partida llama
a la consola. Todas las expresiones de la raíz usan CharacterWindow.GetCharacter
de forma explícita: dentro de las filas, «Character» es la persona de la fila.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import campaign_sheets
import character_list_controls as controls
import courtier_item
import neighbors_sheet
from gui_expr import ALT_ONLY, ONE, ZERO, whole, years
from gui_source import apply_edits, parse
from sheet_engine import (ACTIVE, PLAIN, YES, Act, Category, FromModel, Rows, Scalar, Sheet, Tab, fixed, labelled, num,
                          sheet_options, signed, window_output)
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('character')
OUTBOX = SPEC.outbox
SOURCE = 'game/gui/window_character.gui'
W = 'CharacterWindow.GetCharacter'
FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'character')"
LIVE = f'And({ACTIVE}, And({FOCUS}, Not(IsPauseMenuShown)))'
CHAR_ID = f'UIntToString({W}.GetID)'
TABS = (('family', 'CV_TAB_FAMILY'), ('relations', 'CV_TAB_RELATIONS'), ('court', 'CV_TAB_COURT'),
        ('subjects', 'CV_TAB_SUBJECTS'), ('subordinates', 'CV_TAB_SUBORDINATES'))
NOTICES = ('', 'open', 'category', 'tab', 'nohistory', 'native', 'nativekey')


def opinion(text: str, value: str, condition: str) -> str:
    return f"Select_CString({condition}, Concatenate('. {text}: ', {signed(value)}), '')"


ROW_RELATION = 'Character.GetRelationToStringExtended(GetPlayer)'


def breakdown(who: str, about: str, condition: str, after: str | None = None) -> str:
    """0.5.13: «Opinión de X sobre ti: +75» con sus causas, el tooltip de opinión de cada retrato (GetOpinionBreakdownText).

    El encabezado del juego ya termina en «:» (run 4d765205 del Consejo).
    """
    # «after» es el texto que lo precede: vacío, no hay «. » inicial (run del 20 de octubre: «. Opinión de William…»).
    lead = f"Select_CString(EqualTo_string({after}, ''), '', '. ')" if after else "'. '"
    return (f"Select_CString({condition}, Concatenate({lead}, Concatenate({who}.GetOpinionHeadingText({about}), "
            f"Concatenate(' ', {who}.GetOpinionBreakdownText({about})))), '')")


def alive_other(character: str) -> str:
    return f'And({character}.IsAlive, Not({character}.IsLocalPlayer))'


def dread_effect(about: str) -> str:
    """Efecto del temor del señor sobre el personaje (el icono del retrato del señor y del anfitrión)."""
    return (f"Select_CString({W}.ShouldShowDreadEffectIconFor({about}), Concatenate('. ', {W}.GetDreadEffectTooltipFor({about})), '')")


# 0.8.2: los iconos de estado del retrato de cada fila (portrait_status_icons_small), que ya leía Cortesanos
# (courtier_item.STATUS): la etiqueta en la fila y el tooltip de cada icono en Mayús+V.
ROW_DETAIL = join([ROW_RELATION, breakdown('Character', 'GetPlayer', alive_other('Character'), ROW_RELATION),
                   *courtier_item.status_tooltips()])


def dead(character: str) -> str:
    """« (muerto)» o « (muerta)» tras la edad de un personaje fallecido (petición del jugador)."""
    return f"Select_CString({character}.IsAlive, '', Select_CString({character}.IsFemale, ' (muerta)', ' (muerto)'))"


def Select(condition: str, yes: str, no: str) -> str:
    return f'Select_CString({condition}, {yes}, {no})'


def person(label: str, character: str, extra: str = "''", skip: tuple[str, ...] = (), more: tuple[str, ...] = ()) -> str:
    """Persona como en el retrato nativo: nombre, edad, iconos de estado (0.8.2) y opinión hacia ti."""
    default = opinion('Opinión hacia ti', f'{character}.GetOpinionOf(GetPlayer)',
                      f'And({character}.IsAlive, Not({character}.IsLocalPlayer))')
    return join([label, "': '", f'{character}.GetUINameNoTooltip', "', '", years(f'{character}.GetAge'), dead(character),
                 *courtier_item.status_labels(skip, character), *more, extra, default])


def row_person(extra: list[str] | None = None, skip: tuple[str, ...] = ()) -> str:
    """Fila de un modelo de personajes; el contexto de la fila es Character."""
    default = opinion('Opinión hacia ti', 'Character.GetOpinionOf(GetPlayer)',
                      'And(Character.IsAlive, Not(Character.IsLocalPlayer))')
    return join(['Character.GetUINameNoTooltip', "', '", years('Character.GetAge'), dead('Character'),
                 *courtier_item.status_labels(skip), *(extra or []), default])


def relation(key: str, label: str, available: str = YES, empty: str = "'Ninguno.'",
             slots: tuple[Scalar, ...] = ()) -> Category:
    model = f"CharacterWindow.GetRelationsOfType(GetRelation('{key}'))"
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('rel_' + key, heading,
                    (Rows('rel_' + key + '_rows', model, row_person(), ROW_DETAIL, person=True), *slots),
                    available, empty, 'relations')


# Cabeceras nativas que incluyen una cuenta evaluada en su propio contexto.
COUNTED = {'CV_CHILDREN_HEADING': 'Hijos', 'CV_SIBLINGS_HEADING': 'Hermanos',
           'CV_CONCUBINES_HEADING': 'Concubinato', 'DISCIPLE_LABEL': 'Discípulos'}
# CV_TAB_COURT es [Character.Custom('GetCourtierPlural')|U]; Localize pierde Character.
COURT_LABEL = "CharacterWindow.GetCharacter.Custom('GetCourtierPlural')"


def counted(label: str, model: str) -> str:
    """Cabecera con cuenta propia: Localize de CV_CHILDREN_HEADING pierde el modelo (run 7ee7ae27)."""
    return join([f"'{label} ('", num(f'GetDataModelSize({model})'), "')'"])


def family(key: str, label: str, model: str, available: str = YES, empty: str = "'Ninguno.'",
           slots: tuple[Scalar, ...] = ()) -> Category:
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('fam_' + key, heading,
                    (Rows('fam_' + key + '_rows', model, row_person(), ROW_DETAIL, person=True), *slots),
                    available, empty, 'family')


def slot(key: str, interaction: str, free: str | None = None) -> Scalar:
    """0.8.2: casilla «+» de una sección de Familia o Relación (el retrato vacío con un más de la ventana).

    Existe con la condición nativa (IsPlayerInteractionShown) y, donde la ventana crea una casilla por hueco, con huecos
    libres. El texto es el nombre de la interacción; Mayús+V, su tooltip (con los bloqueos); Intro la abre como el clic
    (find_spouse de Personas clave hace lo mismo con el cónyuge principal).
    """
    shown = f"{W}.IsPlayerInteractionShown('{interaction}')"
    tooltip = f"{W}.GetPlayerInteractionTooltip('{interaction}')"
    count = (f"Select_CString(GreaterThan_int32({free}, {ZERO}), Concatenate('. Huecos libres: ', {num(free)}), '')"
             if free else "''")
    return Scalar(key, join(["'Casilla libre: '", f"Localize('{interaction}')", count, "'. Intro para abrir'"]),
                  f'And({shown}, GreaterThan_int32({free}, {ZERO}))' if free else shown, tooltip,
                  action=Act(f"{W}.OpenPlayerInteraction('{interaction}')",
                             enabled=f"{W}.IsPlayerInteractionValid('{interaction}')", reason=tooltip, reread=False))


def subject_rows(key: str, model: str) -> Rows:
    relation_text = "Select_CString(Or(Character.GetLiege.IsLocalPlayer, Character.GetSuzerain.IsLocalPlayer), Concatenate('. ', Character.GetRelationToString(GetPlayer)), '')"
    powerful = "Select_CString(Character.IsPowerfulVassal, '. Vasallo poderoso', '')"
    size = f"Select_CString(NotEqualTo_int32(Character.GetPrimaryTitle.GetTierFrame, '(int32)2'), Concatenate('. Tamaño del señorío: ', {num('Character.RealmSize')}), '')"
    # La fila ya dice «Vasallo poderoso»: su icono no se repite (su tooltip sí va en Mayús+V).
    return Rows(key, model, row_person([relation_text, powerful, size], skip=('vasallo poderoso',)),
                ROW_DETAIL, 'CharacterListItem.GetCharacter', True)


GENDER = f"Select_CString({W}.IsFemale, 'femenino', 'masculino')"
LOC = f'{W}.GetCurrentLocation'
# 0.7.5: el encarcelado también dice dónde está (la ubicación de su carcelero): Intro y Ctrl+Intro lo llevan allí.
LOCATION = (f"Select_CString({W}.IsImprisoned, {join(["'Encarcelamiento por '", f'{W}.GetImprisonedBy.GetUINameNoTooltip', "', en '", f'{LOC}.GetName'])}, "
            f"Concatenate('Ubicación: ', {LOC}.GetName))")
RELATION = f'{W}.GetRelationToString(GetPlayer)'
LIEGE_OPINION = f'And({W}.GetLiege.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))'
# El botón «Encontrar cónyuge» de la ventana (button_marry_off, oculto con hide_ui_spouse o ya con cónyuge).
FIND_SPOUSE = 'marry_off_interaction'
FIND_SPOUSE_SHOWN = (f"And(CharacterWindow.ShouldShowSecondary, And(Not(CharacterWindow.GetSecondaryCharater.IsValid), "
                     f"And(Not({W}.IsConcubine), Not(GreaterThan_CFixedPoint(GetPlayer.MakeScope.Var('hide_ui_spouse').GetValue, "
                     f"'(CFixedPoint)0')))))")

# 0.7.5: ubicación con rumbo y condados de distancia desde tu capital (o desde tu ubicación si no tienes capital).
# CK3 no da distancia ni rumbo a la interfaz: la fila publica «AACLOC~origen~c|u~provincia origen~provincia~texto~ayuda»
# y la compañera lo calcula con el mapa del manifiesto (como el menú de vecinos, AACNB). Cuatro variantes perezosas:
# Select_CString no cortocircuita, y la capital de un jugador sin tierras o el título de una provincia de mar serían
# objetos nulos (lección de 0.4.1 y 0.6).
LAND = f'{LOC}.GetTitle.IsValid'
HAS_CAPITAL = 'GetPlayer.GetCapitalLocation.IsValid'
# Tooltip del enlace de la ubicación (ProvinceTooltip: LandedTitleTooltipBase sobre GetCoATitle): título con lo que tiene
# debajo, rango (TV_TIER_INFO, compuesto: Localize pierde el título) o descripción especial, y el texto del título.
LOCATION_TITLE = f'{LOC}.GetCoATitle'
LOCATION_DETAIL = join([f'{LOCATION_TITLE}.GetNameWithUnderlyingNoTooltip', "'. '",
                        f"Select_CString(StringIsEmpty({LOCATION_TITLE}.GetSpecialDescription), "
                        f"Concatenate({LOCATION_TITLE}.GetRankConcept, ' título'), {LOCATION_TITLE}.GetSpecialDescription)",
                        "'. '", f'{LOCATION_TITLE}.GetCOADefaultTooltip', "'. Intro para ver la propiedad.'"])
# El foco de Alt+X y de las vecinas pasa a la ubicación, como al abrir una vecina (province_navigation).
LOCATION_FOCUS = f"GetVariableSystem.Set('aac_province_focus', {LOC}.GetTitle.GetKey)"
# Intro: el clic del enlace (abre la vista de la propiedad, que lee la hoja de condado) con la cámara allí.
LOCATION_OPEN = Act(f'{LOC}.PanCameraTo', reread=False, then=(LOCATION_FOCUS, f"OpenGameViewData('holding_view', {LOC}.Self)"))
# Ctrl+Intro (decisión del jugador, 7 de noviembre de 2026): enfoca el mapa y cierra F1; al volver a Campaña se anuncia
# el condado enfocado («Cámara en …», petición «locate» de province_navigation).
LOCATION_LOCATE = Act(f'{LOC}.PanCameraTo', reread=False,
                      then=(LOCATION_FOCUS, "GetVariableSystem.Set('aac_province_request', 'locate')", 'CharacterWindow.Close'))
# En el mar no hay propiedad que abrir: solo la cámara, sin cerrar F1 para poder anunciarlo.
LOCATION_SEA = Act(f'{LOC}.PanCameraTo', said="'En el mar: cámara movida'")


def location_row(key: str, land: bool, capital: bool) -> Scalar:
    origin = 'GetPlayer.GetCapitalLocation' if capital else 'GetPlayer.GetCurrentLocation'
    hint = ("'Intro para ver la propiedad, Control Intro para ir al mapa'" if land
            else "'Intro o Control Intro para mover la cámara'")
    text = join([f"'AACLOC~{'c' if capital else 'u'}~'", f'UIntToString({origin}.GetID)', "'~'",
                 f'UIntToString({LOC}.GetID)', "'~'", LOCATION, "'~'", hint])
    available = f"And({W}.IsAlive, And({LAND if land else f'Not({LAND})'}, {HAS_CAPITAL if capital else f'Not({HAS_CAPITAL})'}))"
    if land:
        return Scalar(key, text, available, LOCATION_DETAIL, lazy=True, action=LOCATION_OPEN, ctrl=(LOCATION_LOCATE,))
    return Scalar(key, text, available, lazy=True, action=LOCATION_SEA, ctrl=(LOCATION_SEA,))


LOCATION_ROWS = (location_row('location', True, True), location_row('location_away', True, False),
                 location_row('location_sea', False, True), location_row('location_sea_away', False, False))

STATUS_SKIP = {'player_heir': ('heredero jugable',)}
SPOUSE = 'CharacterWindow.GetSecondaryCharater'
AWAY = f'And(Not({SPOUSE}.IsTraveling), {SPOUSE}.IsAwayFromHome)'
PERSONS = (
    Scalar('spouse', person('CharacterWindow.GetSecondaryText', SPOUSE, more=(f"Select_CString({AWAY}, ', lejos de casa', '')",)),
           'CharacterWindow.GetSecondaryCharater.IsValid', person='CharacterWindow.GetSecondaryCharater'),
    # 0.5.13: «Encontrar cónyuge» (el botón del retrato vacío): Intro abre la interacción de concertar matrimonio.
    Scalar('find_spouse', Select(f'{W}.IsLocalPlayer', "'Encontrar cónyuge. Intro para buscar uno'",
                                 "'Buscar cónyuge para esta persona. Intro para concertar su matrimonio'"),
           FIND_SPOUSE_SHOWN, f"{W}.GetPlayerInteractionTooltip('{FIND_SPOUSE}')",
           action=Act(f"{W}.OpenPlayerInteraction('{FIND_SPOUSE}')", enabled=f"{W}.IsPlayerInteractionValid('{FIND_SPOUSE}')",
                      reason=f"{W}.GetPlayerInteractionTooltip('{FIND_SPOUSE}')", reread=False)),
    Scalar('player_heir', person("'Heredero jugable'", f'{W}.GetPlayerHeir', skip=STATUS_SKIP['player_heir']),
           f'And({W}.GetPlayerHeir.IsValid, {W}.IsLocalPlayer)', person=f'{W}.GetPlayerHeir'),
    Scalar('primary_heir', person("'Heredero principal'", f'{W}.GetPrimaryTitle.GetHeir'),
           f'And(And({W}.GetPrimaryTitle.GetHeir.IsValid, Not({W}.IsLocalPlayer)), {W}.IsAlive)',
           person=f'{W}.GetPrimaryTitle.GetHeir'),
    Scalar('liege', person(f"Select_CString({W}.IsHostage, 'Tutor', 'Señor feudal')", f'{W}.GetLiegeEvenWhenDead',
                           opinion('Opinión del personaje hacia su señor', f'{W}.GetOpinionOf({W}.GetLiege)', LIEGE_OPINION)),
           'CharacterWindow.HasLiegeEvenWhenDead', person=f'{W}.GetLiegeEvenWhenDead'),
    Scalar('suzerain', person(f"Select_CString({W}.IsHostage, 'Tutor', 'Soberano')", f'{W}.GetSuzerain',
                              opinion('Opinión del personaje hacia su soberano', f'{W}.GetOpinionOf({W}.GetSuzerain)',
                                      f'And({W}.GetSuzerain.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))')),
           f'{W}.HasSuzerain', person=f'{W}.GetSuzerain'),
    Scalar('superior', person("'Superior religioso'", f'{W}.GetReligiousSuperior'),
           f'And({W}.GetReligiousSuperior.IsValid, Not(ObjectsEqual({W}.GetReligiousSuperior.Self, {W})))',
           person=f'{W}.GetReligiousSuperior'),
    Scalar('host', person("'Anfitrión'", 'CharacterWindow.GetCourtOwner',
                          opinion('Opinión del personaje hacia su anfitrión', f'{W}.GetOpinionOf(CharacterWindow.GetCourtOwner)',
                                  f'And({W}.IsAlive, Not({W}.IsLocalPlayer))')),
           f'And(Not(CharacterWindow.HasLiegeEvenWhenDead), And(CharacterWindow.GetCourtOwner.IsValid, Not({W}.IsRuler)))',
           person='CharacterWindow.GetCourtOwner'),
    Scalar('jailer', person("'Carcelero'", f'{W}.GetImprisonedBy'), f'{W}.GetImprisonedBy.IsValid',
           person=f'{W}.GetImprisonedBy'),
    Scalar('home_court', person("'Corte de origen'", f'{W}.GetHomeCourt'), f'{W}.GetHomeCourt.IsValid',
           person=f'{W}.GetHomeCourt'),
)
# Mayús+V sobre una persona: su relación detallada contigo (tooltip EXTENDED_RELATIONS_TOOLTIP).
# 0.5.13: «Encontrar cónyuge» no tiene persona: conserva su propio detalle (se sobrescribía con «None.…»).
# 0.5.13: y el desglose de la opinión (la del personaje hacia el señor, el soberano o el anfitrión cuando es la que muestra la
# fila; si no, la de la persona hacia ti), el efecto del temor del señor y del anfitrión, y el tipo de matrimonio del cónyuge.
OPINION_OF = {
    'liege': (W, f'{W}.GetLiege', LIEGE_OPINION),
    'suzerain': (W, f'{W}.GetSuzerain', f'And({W}.GetSuzerain.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))'),
    'host': (W, 'CharacterWindow.GetCourtOwner', f'And({W}.IsAlive, Not({W}.IsLocalPlayer))')}
EXTRA_DETAIL = {'liege': dread_effect(f'{W}.GetLiege'), 'host': dread_effect('CharacterWindow.GetCourtOwner'),
                'spouse': "Select_CString(CharacterWindow.ShowMarriageIcon, Concatenate('. ', CharacterWindow.GetMarriageIconTooltip), '')"}


# 0.8.2: iconos de estado de los retratos de Personas clave. La persona no es el contexto del widget: las condiciones de
# courtier_item.STATUS se escriben sobre su expresión. Sin esa persona serían lecturas sobre un objeto nulo (lección de
# 0.4.1 y 0.6): el dato pasa a ser perezoso y solo existe con su disponibilidad. El cónyuge lleva el retrato grande
# (portrait_status_icons), que añade «lejos de casa» (not_at_home_icon). Las etiquetas van en person(), antes de la opinión.
def with_status(scalar: Scalar) -> Scalar:
    skip = STATUS_SKIP.get(scalar.key, ())
    tooltips = courtier_item.status_tooltips(skip, scalar.person)
    if scalar.key == 'spouse':
        tooltips.append(f"Select_CString({AWAY}, '. Lejos de casa.', '')")
    return replace(scalar, detail=join([scalar.detail, *tooltips]), lazy=True)


def person_detail(scalar: Scalar) -> str:
    who, about, condition = OPINION_OF.get(scalar.key, (scalar.person, 'GetPlayer', alive_other(scalar.person)))
    relation = f'{scalar.person}.GetRelationToStringExtended(GetPlayer)'
    return join([relation, breakdown(who, about, condition, relation),
                 EXTRA_DETAIL.get(scalar.key, "''")])


PERSONS = tuple(with_status(replace(s, detail=person_detail(s))) if s.person else s for s in PERSONS)
INFLUENCE = f"{W}.GetGovernment.HasGovernmentFlag('government_has_influence')"
WARD_SLOTS = "CharacterWindow.CalcUnusedRelationSlots(GetRelation('ward'), '(int32)2')"
GUARDIAN_SLOTS = "CharacterWindow.CalcUnusedRelationSlots(GetRelation('guardian'), '(int32)1')"
# 0.4.3: botón de estilo de vida de la cabecera (open_focus_button). El juego decide qué abre:
# el estilo de vida de un adulto o el enfoque de educación de un niño (lifestyle_sheet y
# education_focus_sheet). Decisión del jugador: elemento de Identidad y Ctrl+Mayús+L.
FOCUS_SHOWN = f'Or({W}.GetFocus.IsValid, {W}.PlayerCanManageFocus)'
FOCUS_OPEN = f'And({FOCUS_SHOWN}, CharacterWindow.CanClickFocusButton)'
FOCUS_REFUSAL = ("Select_CString(" + FOCUS_SHOWN + ", CharacterWindow.GetFocusButtonTooltip, "
                 "'Este personaje no tiene estilo de vida ni enfoque.')")
OPEN_FOCUS = Act('CharacterWindow.OnClickFocusButton', enabled='CharacterWindow.CanClickFocusButton',
                 reason='CharacterWindow.GetFocusButtonTooltip', reread=False)
PERK_POINTS = f'{W}.GetTotalPerkPoints'
UNSPENT = (f"Select_CString(And({W}.IsLocalPlayer, GreaterThan_int32({PERK_POINTS}, {ZERO})), Concatenate(', ', "
           f"Concatenate(IntToString({PERK_POINTS}), Select_CString(EqualTo_int32({PERK_POINTS}, {ONE}), "
           f"' don por desbloquear', ' dones por desbloquear'))), '')")
FOCUS_LABEL = f"Select_CString({W}.IsAdult, 'Estilo de vida', 'Educación')"
OPEN_HOUSE = Act(f'DefaultOnHouseCoatOfArmsClick({W}.GetHouse.GetID)', reread=False)
# Relación entre la casa del personaje y la del jugador (el icono bajo el escudo); sin casa propia o de otra casa, nada.
HOUSE_DETAIL = (f"Select_CString(And({W}.GetHouse.IsPlayerMember, {W}.IsLocalPlayer), 'Es tu casa.', "
                f"Select_CString(And(GetPlayer.GetHouse.IsValid, {W}.GetHouse.HasHouseRelationWith(GetPlayer.GetHouse)), "
                f"Concatenate('Relación con tu casa: ', {W}.GetHouse.GetHouseRelationWith(GetPlayer.GetHouse).GetLevel.GetName), ''))")
TRAIT_TEXT = 'Trait.GetNameNoTooltipWithDefault(Character.Self)'
MODIFIER_DETAIL = 'ModifierItem.GetStaticModifier.GetDescWithEffects'
TRAIT_DETAIL = join([TRAIT_TEXT, "'. '", 'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)'])

# 0.5.13: aliados, guerras y demás elementos de Diplomacia. El texto es el tooltip del juego («Aliado con …, mediante
# matrimonio entre …»; GetInfo repite ese texto y se quitó del detalle, registro 20 de octubre); Mayús+V añade quién es
# el otro lado, su fuerza militar, su relación y la opinión de cada parte) e Intro abre su ficha, como el clic del
# elemento. Los lucha por la hegemonía y las confederaciones no tienen personaje: Character.IsValid desactiva Intro.
DIPLOMACY_MODEL = 'CharacterWindow.GetDiplomacyItems'
# El botón «Diplomacia» nativo (vbox_diplomacy_box) solo se ve con elementos.
DIPLOMACY_SHOWN = f"GreaterThan_int32(GetDataModelSize({DIPLOMACY_MODEL}), {ZERO})"
ALLY = 'Character.IsValid'
WAR = 'DiplomacyItem.HasWarScore'
DIPLOMACY_DETAIL = join([
    f"Select_CString({ALLY}, Concatenate(Character.GetUINameNoTooltip, Concatenate(', ', {years('Character.GetAge')})), '')",
    f"Select_CString(And({ALLY}, Character.HasLandedTitles), Concatenate('. Título principal: ', Character.GetPrimaryTitle.GetNameNoTooltip), '')",
    f"Select_CString({ALLY}, Concatenate('. Fuerza militar: ', Character.GetMilitaryStrengthText), '')",
    f"Select_CString(And({ALLY}, Not(EqualTo_string({ROW_RELATION}, ''))), Concatenate('. Relación contigo: ', {ROW_RELATION}), '')",
    opinion('Opinión hacia ti', 'Character.GetOpinionOf(GetPlayer)', ALLY),
    breakdown('Character', 'GetPlayer', alive_other('Character')),
    opinion('Tu opinión de esa persona', 'GetPlayer.GetOpinionOf(Character.Self)', ALLY),
    f"Select_CString({ALLY}, Concatenate('. Fe: ', Concatenate(Character.GetRite.GetAdjectiveNoTooltip, Concatenate('. Cultura: ', Character.GetCulture.GetNameNoTooltip))), '')",
    f"Select_CString(And({ALLY}, Character.HasDynasty), Concatenate('. Casa: ', Character.GetHouse.GetBaseNameNoTooltip), '')",
    "Select_CString(Character.IsValid, '. Intro para abrir su ficha', '')",
    f"Select_CString({WAR}, '. Ctrl+Intro: ver la guerra', '')"])
# 0.6: el tooltip de una guerra acaba en «Clic para ver» (el clic del escudo, DiplomacyItem.OnClick). Intro sigue abriendo
# la ficha del otro bando; Ctrl+Intro hace ese clic, como Ctrl+Intro de otras hojas lo hace con la acción nativa. Se limita a los
# elementos con puntuación bélica: los demás tipos (alianza, lucha, confederación) no tienen una vista de guerra.
DIPLOMACY_ROWS = Rows('diplomacy_rows', 'CharacterWindow.GetDiplomacyItems',
                      join(['DiplomacyItem.GetTooltip', f"Select_CString({WAR}, '. Ctrl+Intro: ver la guerra', '')"]), DIPLOMACY_DETAIL,
                      context='DiplomacyItem.GetTargetCharacter', person=True, person_when=ALLY,
                      ctrl=(Act('DiplomacyItem.OnClick', enabled=WAR, reread=False),))

# «Heredero de reserva» del tooltip de sucesión (succession_result_type_tooltip_fallback): un título o un personaje.
FALLBACK_HEIR = (f"Select_CString({W}.HasCustomFallbackSuccession, Concatenate('. Heredero de reserva: ', "
                 f"Select_CString({W}.GetFallbackSuccessionTitle.IsValid, {W}.GetFallbackSuccessionTitle.GetName, "
                 f"{W}.GetFallbackSuccessionCharacter.GetShortUIName)), '')")
# 0.5.13: Fe (rite_tooltip_click), gobierno y título del señorío (tooltip del escudo) y filas de Títulos.
RITE = f'{W}.GetRite'
FAITH_DETAIL = join([
    f'{RITE}.GetNameNoTooltip', f"Select_CString({RITE}.IsMain, '. Rito principal de fe ', '. Rito de fe ')",
    f'{RITE}.GetFaith.GetAdjective',
    f"Select_CString(ObjectsEqual(GetPlayer.GetRite.Self, {RITE}.Self), '. Es tu rito', '')",
    f"Select_CString({RITE}.GetHeadOfRite.IsValid, Concatenate('. Cabeza del rito: ', {RITE}.GetHeadOfRite.GetUINameNoTooltip), '. Cabeza del rito: nadie')",
    f"Select_CString(EqualTo_string({RITE}.GetDescription, ''), '', Concatenate('. ', {RITE}.GetDescription))"])
# 0.6.7: la vista del título tiene hoja y se anuncia sola (antes, run 30ab5222, se abría muda y F1 avisaba con un said).
OPEN_TITLE = Act('DefaultOnCoatOfArmsClick(Title.GetID)', reread=False)
TITLES_ROWS = Rows('titles_rows', 'CharacterWindow.GetTitles', 'TitleItem.GetTitle.GetNameNoTooltip', 'Title.GetCOADefaultTooltip',
                   context='TitleItem.GetTitle', action=OPEN_TITLE)
STRESS_DETAIL = join([
    "Select_CString(EqualTo_string(GetPlayer.StressLevelEffect, ''), '', Concatenate('Efectos: ', Concatenate(GetPlayer.StressLevelEffect, '. ')))",
    'GetPlayer.StressProgressDesc'])
LANGUAGES_DETAIL = join([
    "'Idiomas conocidos: '", f'{W}.GetKnownLanguagesString', "'. Límite de idiomas actual: '",
    fixed(f"{W}.MakeScope.ScriptValue('current_extra_languages')"), "' de '",
    fixed(f"{W}.MakeScope.ScriptValue('language_soft_cap')"), "'.'"])
# 0.7.9: nivel de fama y de devoción, que la ventana muestra con el dibujo del icono (GetPrestigeLevelTexture,
# GetPietyLevelTexture). Para ti, Mayús+V añade el progreso al nivel siguiente, que solo está en la barra superior
# (campaign_summary.LEVEL_RELAY lo deja en una variable mientras F1 está abierta).
def level_progress(variable: str) -> str:
    return f"Select_CString({W}.IsLocalPlayer, {get(variable)}, '')"


PRESTIGE_LEVEL = join(["'. Nivel de fama: '", f'GetPrestigeLevelName({W}.GetPrestigeLevel)'])
PIETY_LEVEL = join(["'. Nivel de devoción: '", f'GetPietyLevelName({W}.GetPietyLevel)'])
INFLUENCE_LEVEL = join(["'. Nivel de influencia: '", f'GetInfluenceLevelName({W}.GetInfluenceLevel)'])
# 0.7.9: el tooltip de legitimidad del juego (legitimacy_hud_tooltip de hud.gui) completo. Orden: primero el valor y lo
# que falta para el nivel siguiente (la pista de niveles, cuyo marcador dice «Necesita al menos X de legitimidad»), después
# los efectos y la legitimidad que esperan los vasallos; la voz es lineal y lo largo va al final.
# Dentro del dato, «LegitimacyLevel» es el nivel siguiente (FromModel con el índice acotado al último nivel); el actual se
# lee siempre como {W}.GetLegitimacyLevel.
LEGITIMACY_TYPE = f'{W}.GetLegitimacyType'
LEGITIMACY_LEVEL = f'{W}.GetLegitimacyLevel'
LAST_LEVEL = f"Subtract_int32(GetDataModelSize({LEGITIMACY_TYPE}.GetLevels), {ONE})"
HAS_NEXT_LEVEL = f'LessThan_int32({LEGITIMACY_LEVEL}.GetIndex, {LAST_LEVEL})'
NEXT_LEVEL = FromModel(f'{LEGITIMACY_TYPE}.GetLevels', f'Min_int32(Add_int32({LEGITIMACY_LEVEL}.GetIndex, {ONE}), {LAST_LEVEL})')


def level_name(level: str) -> str:
    """«Legítimo, 3 de 5» (legitmacy_flavor_and_level)."""
    return join([f'{LEGITIMACY_TYPE}.GetFlavorName({level}.Self)', "', '", num(f'{level}.GetIndex'), "' de '", num(LAST_LEVEL)])


def threshold(level: str) -> str:
    return whole(f'{level}.GetThreshold({W}.Self)')


def expectation(label: str, level: str) -> str:
    return join([f"'{label}: '", level_name(level)])


DENY_POWERFUL = f"{W}.GetGovernment.HasRule('deny_powerful_vassal')"
POWERFUL_EXPECTED = f'{W}.GetAveragePowerfulVassalLegitimacyExpectation'
VASSAL_EXPECTED = f'{W}.GetAverageVassalLegitimacyExpectation'
BELOW_EXPECTED = (f"Or(And(Not({DENY_POWERFUL}), LessThan_int32({LEGITIMACY_LEVEL}.GetIndex, {POWERFUL_EXPECTED}.GetIndex)), "
                  f"And({DENY_POWERFUL}, LessThan_int32({LEGITIMACY_LEVEL}.GetIndex, {VASSAL_EXPECTED}.GetIndex)))")
NEXT_LEVEL_TEXT = join([
    "'. Siguiente nivel: '", level_name('LegitimacyLevel'), "', necesita al menos '", threshold('LegitimacyLevel'),
    "' de legitimidad; faltan '", whole(f'Subtract_CFixedPoint(LegitimacyLevel.GetThreshold({W}.Self), {W}.GetLegitimacy)')])
POWERFUL_TEXT = f"Select_CString({DENY_POWERFUL}, '', {join([expectation('vasallos poderosos', POWERFUL_EXPECTED), "'; '"])})"
EXPECTED_TEXT = join(["'. Legitimidad esperada media: '", POWERFUL_TEXT, expectation('vasallos', VASSAL_EXPECTED)])
LEGITIMACY_DETAIL = join([
    # Título y subtítulo: «Legítimo gobernante, 3 de 5. Nivel de legitimidad para Rango de conde».
    f'{LEGITIMACY_TYPE}.GetFlavorName({LEGITIMACY_LEVEL}.Self)', "' gobernante, '", num(f'{LEGITIMACY_LEVEL}.GetIndex'), "' de '",
    num(LAST_LEVEL), "'. Nivel de legitimidad para '", f'{LEGITIMACY_TYPE}.GetName',
    # LEGITIMACY_TRACK_TITLE y el cambio mensual (que el juego omite con legitimidad 0).
    "'. Legitimidad: '", whole(f'{W}.GetLegitimacy'), "' de '", whole(f'{LEGITIMACY_TYPE}.GetMaxLegitimacy({W}.Self)'),
    f"Select_CString(EqualTo_CFixedPoint({W}.GetLegitimacy, '(CFixedPoint)0'), '', "
    f"Concatenate('. Cambio mensual: ', {W}.GetMonthlyLegitimacy))",
    # La pista de niveles: el siguiente (LEGITIMACY_TRACK_TOOLTIP) y el umbral del actual, por debajo del cual se baja.
    f"Select_CString({HAS_NEXT_LEVEL}, {NEXT_LEVEL_TEXT}, '. Es el nivel más alto')",
    "'. El nivel actual necesita al menos '", threshold(LEGITIMACY_LEVEL),
    # LEGITIMACY_EFFECTS: lo que pasa al entrar en el nivel (casi siempre vacío) y sus efectos.
    f"Select_CString(StringIsEmpty({LEGITIMACY_LEVEL}.GetOnLevelEnteredDesc({W}.Self)), '', "
    f"Concatenate('. ', {LEGITIMACY_LEVEL}.GetOnLevelEnteredDesc({W}.Self)))",
    "'. Efectos: '", f'{LEGITIMACY_LEVEL}.GetModifierDesc',
    f"Select_CString({HAS_NEXT_LEVEL}, Concatenate('. Efectos del siguiente nivel: ', LegitimacyLevel.GetModifierDesc), '')",
    # LEGITIMACY_AVERAGE_EXPECTATIONS (con vasallos) y su aviso.
    f"Select_CString({W}.HasVassals, {EXPECTED_TEXT}, '')",
    f"Select_CString(And({W}.HasVassals, {BELOW_EXPECTED}), '. Por debajo de la legitimidad esperada por todos los vasallos', '')",
    "'.'"])
# 0.7.9: CHARACTER_WINDOW_MILITARY_STRENGTH_TOOLTIP añade, si existe, a qué hombres de armas darías acceso como su señor.
MAA_POTENTIAL = 'CharacterWindow.GetMenAtArmsSubjectRecruitmentPotentialTooltip'
MILITARY_DETAIL = join([
    'CharacterWindow.GetMilitaryStrengthTooltip',
    f"Select_CString(StringIsEmpty({MAA_POTENTIAL}), '', Concatenate('. Proporcionará acceso a hombres de armas nuevos si "
    f"fuera tributario o vasallo tuyo: ', {MAA_POTENTIAL}))"])
# La barra bajo la fuerza militar (soldiers_max): soldados actuales sobre el máximo, si hay máximo.
SOLDIERS = (f"Select_CString(NotEqualTo_int32(CharacterWindow.GetMaxSoldiers, {ZERO}), Concatenate('. Soldados: ', "
            f"Concatenate(IntToString(CharacterWindow.GetCurrentSoldiers), Concatenate(' de ', "
            f"IntToString(CharacterWindow.GetMaxSoldiers)))), '')")
# Cultura: etos, herencia, idioma y tradición marcial, los pilares que el tooltip del juego lista primero.
CULTURE_DETAIL = join([
    "'Etos: '", f'{W}.GetCulture.GetEthos.GetNameNoTooltip', "'. Herencia: '", f'{W}.GetCulture.GetHeritage.GetNameNoTooltip',
    "'. Idioma: '", f'{W}.GetCulture.GetLanguage.GetNameNoTooltip', "'. Tradición marcial: '",
    f'{W}.GetCulture.GetMartial.GetNameNoTooltip', "'. Personajes de esta cultura: '", num(f'{W}.GetCulture.GetNumberOfCharacters'),
    "'.'"])
# 0.7.3: opinión del personaje de la ficha hacia ti (el recuadro del retrato principal) y su icono de temor.
OWN_OPINION = opinion('Opinión hacia ti', f'{W}.GetOpinionOf(GetPlayer)', alive_other(W))
OWN_DREAD = (f"Select_CString(And({alive_other(W)}, {W}.ShouldShowDreadEffectIcon), "
             f"Concatenate('. ', {W}.GetPlayerDreadEffectTooltip), '')")
OPEN_FAITH = Act("OpenGameViewData('faith', Rite.Self)", reread=False)
OPEN_CULTURE = Act("OpenGameViewData('culture_window', Culture.GetID)", reread=False)
FIXED = (
    Category('identity', "'Identidad'", (
        # El jugador pidió nombre y edad juntos al abrir: «Rey Haraldr IV «Hardrada» de Noruega. 51 años».
        # 0.7.3: y la opinión hacia ti, el recuadro bajo el retrato principal (portrait_opinion de portraits.gui); Mayús+V
        # da su desglose y el efecto del temor, el tooltip de ese recuadro (petición del jugador con Jarl Ivar, −29).
        Scalar('name', join([f'{W}.GetUINameNotMeNoTooltip', "'. '", years(f'{W}.GetAge'), dead(W), OWN_OPINION]),
               detail=join([f'{W}.GetDeathOrBirthDateInfo', breakdown(W, 'GetPlayer', alive_other(W)), OWN_DREAD])),
        Scalar('health', f'{W}.GetHealthInfo', f'Not({W}.IsDeadAndValid)'),
        Scalar('death', f'{W}.GetDeathOrBirthDateInfo', f'{W}.IsDeadAndValid'),
        Scalar('relation', join([f"Select_CString(EqualTo_string({RELATION}, ''), 'Sin relación contigo', {RELATION})",
                                 f"Select_CString(And({W}.IsPlayer, Not({W}.IsLocalPlayer)), Concatenate('. Jugador: ', {W}.GetHumanName), '')",
                                 f"Select_CString(Not({W}.IsPlayer), Concatenate('. Personalidad: ', {W}.GetAIPersonalityNoTooltip), '')"]),
               detail=f'{W}.GetRelationToStringExtended(GetPlayer)'),
        Scalar('sexuality', join(["'Orientación sexual: '", f'{W}.GetSexuality', "'. Género: '", GENDER])),
        # 0.5.13: el icono azul bajo el retrato (PLAYER_STRESS_TOOLTIP, solo el jugador) y el de idiomas
        # (KNOWN_LANGUAGES_TOOLTIP, con más de uno): la ventana los muestra y F1 no los leía.
        Scalar('stress', join(["'Estrés: nivel '", num('GetPlayer.GetStressLevel'), "', '", num('GetPlayer.GetStress'),
                               "' de '", num('GetMaxStress'), "' puntos'"]),
               f'And({W}.IsLocalPlayer, {W}.IsAlive)', STRESS_DETAIL),
        Scalar('languages', join(["'Idiomas: '", f'{W}.GetKnownLanguagesString']),
               f"GreaterThan_int32(GetDataModelSize({W}.GetKnownLanguages), '(int32)1')", LANGUAGES_DETAIL),
        # 0.5.7: Intro abre la ventana de casa y dinastía (el clic del escudo nativo, hoja house_sheet). La fila gana lo que
        # el juego solo muestra con iconos junto al escudo: bastardo (CV_TT_BASTARD) y cabeza de la dinastía
        # (GetDynastyHeadTooltip); Mayús+V da la relación entre la casa del personaje y la tuya.
        Scalar('house', join(["'Casa: '", f'{W}.GetHouse.GetBaseNameNoTooltip',
                              f"Select_CString({W}.IsHouseHead, ', cabeza de la casa', '')",
                              f"Select_CString({W}.IsDynast, ', cabeza de la dinastía', '')",
                              f"Select_CString({W}.IsLegitimateMemberOfHouse, '', ', no es miembro legítimo')",
                              "'. Intro para abrir'"]), f'{W}.HasDynasty', HOUSE_DETAIL, lazy=True,
               action=OPEN_HOUSE),
        Scalar('dynasty', join(["'Dinastía: '", f'{W}.GetDynasty.GetBaseNameNoTooltip', "'. Intro para abrir'"]),
               f'{W}.HasDynasty', f'{W}.GetDynasty.GetPrestigeLevelProgressTooltip', lazy=True, action=OPEN_HOUSE),
        *LOCATION_ROWS,
        # 0.3.9: el botón de memorias de la cabecera (open_memories, solo con el ratón sobre el
        # retrato). Decisión del jugador: un elemento de F1; la ventana tiene su hoja (memories_sheet).
        Scalar('memories', "'Memorias: Intro para abrir'", detail="Localize('OPEN_MEMORIES_TOOLTIP')",
               action=Act(f"ToggleGameViewData('memories', {W}.GetID)", reread=False)),
        # 0.4.3: «Estilo de vida: Asuntos exteriores, 1 don por desbloquear»; sin enfoque, otro elemento
        # (Select_CString no cortocircuita: el nombre de un enfoque inexistente daría errores de script).
        Scalar('focus', join([FOCUS_LABEL, "': '", f'{W}.GetFocus.GetNameNoTooltip', UNSPENT, "'. Intro para abrir'"]),
               f'And({FOCUS_SHOWN}, {W}.GetFocus.IsValid)', 'CharacterWindow.GetFocusButtonTooltip', action=OPEN_FOCUS),
        Scalar('no_focus', join([FOCUS_LABEL, "': sin enfoque'", UNSPENT, "'. Intro para abrir'"]),
               f'And({FOCUS_SHOWN}, Not({W}.GetFocus.IsValid))', 'CharacterWindow.GetFocusButtonTooltip',
               action=OPEN_FOCUS),
    )),
    # 0.5 (petición del jugador): los modificadores del cuadro de la cabecera (GetTimedModifiers) y el botón de la
    # lista de muertes (open_kill_list, solo con muertes conocidas por el jugador) en una categoría propia, segunda
    # tras Identidad. La ventana de la lista de muertes aún no tiene hoja: Intro la abre.
    Category('modifiers', "'Modificadores y muertes'", (
        Rows('modifiers_rows', 'CharacterWindow.GetTimedModifiers', 'ModifierItem.GetName', MODIFIER_DETAIL),
        Scalar('kills', join(["'Muertes: '", num(f'{W}.GetNumberOfKillsKnownTo(GetPlayer)'), "'. Intro para abrir la lista'"]),
               f'{W}.HasKillsKnownTo(GetPlayer)', detail="'Ver todos los personajes que este personaje ha matado y que tú conoces.'",
               action=Act(f"ToggleGameViewData('kill_list', {W}.GetID)", reread=False)),
    ), empty="'Sin modificadores ni muertes.'"),
    Category('traits', "'Rasgos'", (
        Rows('traits_personality', 'CharacterWindow.GetTraitArrays.GetPersonalityTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
        Rows('traits_other', 'CharacterWindow.GetTraitArrays.GetTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
    ), empty="'Sin rasgos.'"),
    Category('skills', "'Habilidades, fe y cultura'", (
        Rows('skills_rows', 'CharacterWindow.GetSkills', join(['SkillItem.GetName', "': '", num('SkillItem.GetValue')]),
             'SkillItem.GetSkillBreakdownTooltip'),
        Scalar('prowess', labelled('Destreza', num(f'{W}.GetProwess')), detail=f'{W}.GetProwessBreakdown'),
        Scalar('dread', labelled('Temor', fixed(f'{W}.GetDread')), f'{W}.HasLandedTitles', f'{W}.GetDreadBreakdown'),
        # 0.6.17: Intro abre la vista del rito y la de la cultura (el clic nativo de sus botones, con su datacontext), que tienen
        # hoja propia (faith_sheet, culture_sheet); la fila lo dice como Casa y Dinastía.
        Scalar('faith', join([labelled('Fe', f'{W}.GetRite.GetAdjectiveNoTooltip'), "'. Intro para abrir'"]), detail=FAITH_DETAIL,
               context=f'{W}.GetRite', action=OPEN_FAITH),
        Scalar('culture', join([labelled('Cultura', f'{W}.GetCulture.GetNameNoTooltip'), "'. Intro para abrir'"]), detail=CULTURE_DETAIL,
               context=f'{W}.GetCulture', action=OPEN_CULTURE),
    )),
    Category('persons', "'Personas clave'", PERSONS, empty="'Sin personas clave.'"),
    Category('realm', "'Señorío y recursos'", (
        # Run 9394d473: Custom('GetRealmOrDomicileTooltip') acaba en GOVERNMENT_ADJECTIVE_ICON, que
        # pierde Character: llenaba error.log en cada pulso y solo decía «Señorío». El gobierno ya
        # tiene su propia línea.
        Scalar('realm_name', join([f'{W}.GetPrimaryTitle.GetNameNoTooltip', "'. Intro para abrir'"]),
               f'{W}.HasLandedTitles', f'{W}.GetDefaultRealmFlagTooltipPrimaryTitleClickInfo',
               action=Act(f'DefaultOnCoatOfArmsClick({W}.GetPrimaryTitle.GetID)', reread=False)),
        Scalar('unlanded', join(["'Sin tierras. '", f'{W}.GetLocationDesc']), f'Not({W}.HasLandedTitles)'),
        Scalar('government', labelled('Gobierno', f'{W}.GetGovernment.GetName'), detail=f'{W}.GetGovernment.GetDescription'),
        Scalar('gold', labelled('Oro', fixed(f'{W}.GetGold')), f'{W}.IsAlive', f'{W}.GetGoldTooltipWithBalance'),
        Scalar('treasury', labelled('Tesoro', fixed(f'{W}.GetTreasury')), f'{W}.HasTreasury',
               f'{W}.GetTreasuryTooltipWithBalance'),
        Scalar('prestige', join([labelled('Prestigio', fixed(f'{W}.GetPrestige')), PRESTIGE_LEVEL]), f'{W}.IsAlive',
               join([f'{W}.GetPrestigeTooltipWithBalance', level_progress('aac_level_prestige')])),
        Scalar('piety', join([labelled('Piedad', fixed(f'{W}.GetPiety')), PIETY_LEVEL]), f'{W}.IsAlive',
               join([f'{W}.GetPietyTooltipWithBalance', level_progress('aac_level_piety')])),
        Scalar('herd', labelled('Rebaño', fixed(f'{W}.GetDomicile.GetHerd')), f'And({W}.IsAlive, IsNomad({W}))',
               f'{W}.GetDomicile.GetHerdBreakdown'),
        Scalar('influence', join([labelled('Influencia', fixed(f'{W}.GetInfluence')), INFLUENCE_LEVEL]),
               f'And({W}.IsAlive, {INFLUENCE})', f'{W}.GetInfluenceTooltipWithBalance'),
        # 0.7.9: el detalle lee el nivel siguiente en su contexto (NEXT_LEVEL); perezoso, solo existe con legitimidad.
        Scalar('legitimacy', join(["'Legitimidad: nivel '", num(f'{LEGITIMACY_LEVEL}.GetIndex'), "' de '", num(LAST_LEVEL)]),
               f'And({W}.IsAlive, {W}.ShouldShowLegitimacy)', LEGITIMACY_DETAIL, lazy=True, context=NEXT_LEVEL),
        Scalar('barter', labelled('Bienes de trueque', fixed(f"{W}.GetCurrency('barter_goods')")),
               f'And({W}.IsAlive, {W}.HasBarterGoods)', f'{W}.GetBarterGoodsTooltipWithBalance'),
        Scalar('military', join([labelled('Fuerza militar', 'CharacterWindow.GetCachedMilitaryStrengthText'), SOLDIERS]),
               f'And({W}.IsAlive, {W}.HasLandedTitles)', MILITARY_DETAIL),
        Scalar('domain', join(["'Límite de dominio: '", num(f'{W}.GetDomainSize'), "' de '", num(f'{W}.GetDomainLimit')]),
               f'And(Not({W}.GetPrimaryTitle.HasFaction), And({W}.HasLandedTitles, {W}.IsAlive))',
               f'{W}.GetDomainLimitTooltip'),
        # 0.5.13: los iconos de sucesión junto al nombre (player_succession_ y title_succession_result_type_tooltip).
        Scalar('succession_player', join(["'Tipo de heredero jugable: '", f'{W}.GetPlayerSuccessionResultTypeName']),
               f'And({W}.IsLocalPlayer, And({W}.IsAlive, {W}.HasLandedTitles))',
               join([f'{W}.GetPlayerSuccessionResultTypeDesc', FALLBACK_HEIR])),
        Scalar('succession_title', join(["'Tipo de heredero del título: '", f'{W}.GetPrimaryTitle.GetSuccessionResultTypeName']),
               f'And({W}.IsAlive, {W}.HasLandedTitles)',
               join([f'{W}.GetPrimaryTitle.GetSuccessionResultTypeDesc', FALLBACK_HEIR])),
    )),
    Category('titles', "'Títulos'", (TITLES_ROWS,),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetTitles), '(int32)0')"),
    Category('claims', "'Derechos'", (Rows('claims_rows', 'CharacterWindow.GetClaims', join([
        'Claim.GetTitle.GetNameNoTooltip',
        "Select_CString(Claim.GetTitle.GetHolder.IsValid, Concatenate('. Titular actual: ', Claim.GetTitle.GetHolder.GetUINameNoTooltip), '. Título aún no creado')"]),
        'Claim.GetTooltip'),), "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetClaims), '(int32)0')"),
    Category('diplomacy', "Localize('CV_DIPLOMACY')", (DIPLOMACY_ROWS,),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetDiplomacyItems), '(int32)0')"),
)

# 0.6.5: cada cortesano en tres líneas, como la tarjeta de la ventana (courtier_item.py).
COURT_ROWS, COURT_VARIABLES = courtier_item.courtiers('court_rows', 'CharacterWindow.GetCourt.GetList', 'aac_cs_cr',
                                                      'CharacterWindow.GetCourtOwner')
TAB = (
    family('parents', 'PARENTS', 'CharacterWindow.GetParents'),
    family('grandparents', 'GRANDPARENTS', 'CharacterWindow.GetGrandparents'),
    family('secondary_spouses', 'SECONDARY_SPOUSES', 'CharacterWindow.GetSecondarySpouses',
           f"GreaterThan_int32({W}.GetMaxSpouses, '(int32)1')",
           f"Concatenate('Ninguno. Huecos libres: ', {num(f'{W}.CalcUnusedSecondarySpouseSlots')})",
           (slot('fam_secondary_spouses_find', 'marry_off_interaction', f'{W}.CalcUnusedSecondarySpouseSlots'),)),
    family('concubines', 'CV_CONCUBINES_HEADING', 'CharacterWindow.GetConcubines',
           f"GreaterThan_int32({W}.GetMaxConsorts, '(int32)0')", slots=(slot('fam_concubines_find', 'find_concubine'),)),
    family('children', 'CV_CHILDREN_HEADING', 'CharacterWindow.GetChildren'),
    family('siblings', 'CV_SIBLINGS_HEADING', 'CharacterWindow.GetSiblings'),
    relation('ward', 'WARDS_LABEL', f'{W}.IsAdult',
             f"Concatenate('Ninguno. Huecos libres: ', {num(WARD_SLOTS)})",
             (slot('rel_ward_educate', 'educate_child_interaction', WARD_SLOTS),
              slot('rel_ward_offer', 'offer_ward_interaction', WARD_SLOTS))),
    relation('lover', 'LOVERS_LABEL', f'{W}.IsAdult'),
    relation('guardian', 'GUARDIAN_LABEL', f'Not({W}.IsAdult)',
             slots=(slot('rel_guardian_educate', 'educate_child_interaction', GUARDIAN_SLOTS),
                    slot('rel_guardian_offer', 'offer_guardianship_interaction', GUARDIAN_SLOTS))),
    relation('crush', 'CRUSHES_LABEL', f'Not({W}.IsAdult)'),
    relation('elder', 'ELDER_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('elder'))), '(int32)0')"),
    relation('friend', 'FRIENDS_LABEL'),
    relation('disciple', 'DISCIPLE_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('disciple'))), '(int32)0')"),
    relation('rival', 'RIVALS_LABEL'),
    relation('bully', 'BULLIES_LABEL', f'Not({W}.IsAdult)'),
    relation('victim', 'VICTIMS_LABEL', f'Not({W}.IsAdult)'),
    relation('grudge', 'GRUDGES_LABEL', "GreaterThanOrEqualTo_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('grudge'))), '(int32)1')"),
    Category('court', COURT_LABEL, (COURT_ROWS,), tab='court'),
    courtier_item.list_controls('court_sort', 'CharacterWindow.GetCourt', courtier_item.F1_FILTERS, 'court', SPEC.prefix),
    Category('subjects', "Localize('CV_TAB_SUBJECTS')", (subject_rows('subjects_rows', 'CharacterWindow.GetVassals.GetList'),),
             tab='subjects'),
    Category('subordinates', "Localize('CV_TAB_SUBORDINATES')",
             (subject_rows('subordinates_rows', 'CharacterWindow.GetReligiousSubordinates.GetList'),), tab='subordinates'),
)
CATEGORIES = FIXED + TAB


class CharacterSheet(Sheet):
    def extra_keys(self) -> str:
        # Con historial, Retroceso pertenece al botón nativo button_back.
        return (self.button('aac_cs_no_history', 'go_back_2', f'And({LIVE}, And({PLAIN}, Not(HasViewHistory)))',
                            [('aac_cs_notice', "'nohistory'"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")])
                + self.focus_key() + self.diplomacy_key())

    def diplomacy_key(self) -> str:
        """0.5.14: Alt+D abre y cierra la vista detallada de Diplomacia con los dos clics del botón nativo.

        La vista (diplomacy_expanded) enseña cada elemento con su texto y la puntuación de guerra sin pasar el
        ratón, y el modo de mapa cambia a relaciones diplomáticas: es lo que ve quien sigue la partida. El anuncio
        se evalúa antes de los clics, con el estado previo. El botón nativo solo existe con elementos.
        """
        keys = f'And({LIVE}, {ALT_ONLY})'
        count = num(f'GetDataModelSize({DIPLOMACY_MODEL})')
        opened = join(["'Vista detallada de diplomacia abierta, '", count, "Select_CString(EqualTo_int32("
                       f"GetDataModelSize({DIPLOMACY_MODEL}), {ONE}), ' elemento. Mapa de relaciones diplomáticas. Alt+D la cierra.', "
                       "' elementos. Mapa de relaciones diplomáticas. Alt+D la cierra.')"])
        said = f"Select_CString(CharacterWindow.AreDiplomacyExpanded, 'Vista detallada de diplomacia cerrada.', {opened})"
        return f'''button = {{ name = aac_cs_diplomacy_key size = {{ 1 1 }} alpha = 0
        shortcut = _alt_d enabled = "[And({keys}, {DIPLOMACY_SHOWN})]"
        {set_value('aac_cs_said', said, 'onclick')}
        onclick = "[SetMapMode( Select_CString( CharacterWindow.AreDiplomacyExpanded, 'realms', 'diplomatic_relations' ) )]"
        onclick = "[CharacterWindow.ToggleExpandedDiplomacy]"
    }}
    button = {{ name = aac_cs_diplomacy_key_refused size = {{ 1 1 }} alpha = 0
        shortcut = _alt_d enabled = "[And({keys}, Not({DIPLOMACY_SHOWN}))]"
        {set_value('aac_cs_said', "'Este personaje no tiene elementos de diplomacia.'", 'onclick')}
    }}'''

    def focus_key(self) -> str:
        """0.4.3: Ctrl+Mayús+L abre el estilo de vida (o el enfoque de educación) con el clic del botón nativo.

        Decisión del jugador: Ctrl+L es el modo de mapa de leyendas del juego. Sin botón, o con el
        botón deshabilitado, se dice el motivo.
        """
        keys = f'And({LIVE}, {neighbors_sheet.CTRL_SHIFT})'
        return f'''button = {{ name = aac_cs_focus_key size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_l enabled = "[And({keys}, {FOCUS_OPEN})]"
        onclick = "[CharacterWindow.OnClickFocusButton]"
    }}
    button = {{ name = aac_cs_focus_key_refused size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_l enabled = "[And({keys}, Not({FOCUS_OPEN}))]"
        {set_value('aac_cs_said', FOCUS_REFUSAL, 'onclick')}
    }}'''


def _tab_label(tab: str, key: str) -> str:
    label = COURT_LABEL if tab == 'court' else f"Localize('{key}')"
    return f"Concatenate({label}, Concatenate(' ', IntToString(CharacterWindow.GetTabItemsCount('{tab}'))))"


SHEET = CharacterSheet(
    # El _show nativo de la ventana fija aac_cs_open (adapt_window); el HUD lo observa.
    **sheet_options(SPEC), root=W, root_widget='aac_character_sheet', identity=CHAR_ID,
    categories=CATEGORIES, tabs=tuple(Tab(tab, f"CharacterWindow.IsTabShown('{tab}')", _tab_label(tab, key)) for tab, key in TABS),
    # Retroceso es del botón nativo button_back con historial; la hoja solo avisa sin él.
    fixed_count=len(FIXED), notices=NOTICES, shared_keys=('go_back_2',),
    # 0.3.8: Mayús+Intro abre el menú de interacciones del personaje mostrado (o de la persona enfocada).
    menu=W, section_edges=True)
VARIABLES = SHEET.variables() + COURT_VARIABLES + (controls.open_variable(SPEC.prefix),)


def window_widgets(session: str) -> str:
    return SHEET.window_widgets(session)


def hud_widgets(session: str) -> str:
    # 0.3.9: el elemento «Memorias» es una acción anunciada (aviso nativekey): el HUD necesita la sesión.
    return SHEET.hud_widgets(session)


def adapt_window(source: str, session: str) -> str:
    tree = parse(source)
    roots = [b for b in tree.children if b.kind == 'window' and b.get('name') == 'character_window']
    if len(roots) != 1:
        raise ValueError('Ventana nativa character_window no reconocida.')
    root = roots[0]
    edits: list[tuple[int, int, str]] = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            value = "'yes'" if state.get('name') == '_show' else "''"
            # 0.4: abrir o cerrar F1 cierra el menú de vecinos que hubiera quedado pedido.
            lifecycle = '\n' + set_value('aac_cs_open', value, 'on_start') + '\n' + set_value(neighbors_sheet.ON, "''", 'on_start')
            if state.get('name') == '_hide':
                lifecycle += '\n' + set_value('aac_mg_inspecting', "''", 'on_start')
            edits.append((state.closing, state.closing, lifecycle))
    if len(edits) != 2:
        raise ValueError('Ciclo de vida de character_window no reconocido.')
    back = [b for b in root.descendants() if b.kind == '"button_back"']
    if len(back) != 1 or '[OpenFromViewHistory]' not in source[back[0].opening:back[0].closing]:
        raise ValueError('Botón nativo de retroceso no reconocido.')
    for tab, _ in TABS:
        if f"CharacterWindow.SetTab('{tab}')" not in source:
            raise ValueError(f'Pestaña nativa no reconocida: {tab}')
    SHEET.check_shortcuts(tree)
    # 0.4: vecinos del señorío (Ctrl+Mayús+G): menú encima de F1 en el contexto de la ficha; F1 cede
    # su Escape y su Retroceso mientras está abierto.
    edits += neighbors_sheet.native_edits(source)
    edits.append((root.closing, root.closing,
                  '\n' + window_widgets(session) + '\n' + neighbors_sheet.window_widgets(session)))
    return apply_edits(source, edits)


def adapt_hud(source: str, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'meta_info')
    # 0.5.14: Alt+D es de la vista de Diplomacia de F1; el botón del campamento (nómadas y aventureros) cede ese atajo.
    camp = [b for b in tree.descendants() if b.get('name') == 'hud_camp_button']
    if len(camp) != 1 or [p.value.strip('"') for p in camp[0].properties if p.key == 'shortcut'] != ['domicile'] \
            or any(p.key == 'enabled' for p in camp[0].properties):
        raise ValueError('Botón nativo del campamento (Alt+D) no reconocido.')
    cede = f'enabled = "[Not(And({FOCUS}, {ALT_ONLY}))]"'
    return apply_edits(source, [(camp[0].closing, camp[0].closing, '\n' + cede + '\n'),
                                (root.closing, root.closing, '\n' + hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Generación de la hoja para build_mod: HUD y ventana adaptada y auditada."""
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACF1', window='character_window', focus='character',
                categories={c.key: c.tab or 'fixed' for c in CATEGORIES}, notices=list(NOTICES),
                shortcuts={'lifestyle': 'Ctrl+Mayús+L (estilo de vida o enfoque de educación)', 'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'tabs': 'Ctrl+1…4 (nativo)',
                           'open': 'Intro (retratos)', 'back': 'Retroceso (nativo)', 'repeat': 'Alt+V',
                           'detail': 'Shift+V', 'close': 'Escape (nativo)',
                           'diplomacy': 'Alt+D (vista detallada de Diplomacia, el botón nativo)'},
                native_back='button_back/OpenFromViewHistory', script_effects=False, human_validation=False)
