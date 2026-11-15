"""Tarjeta de cortesano en tres líneas (0.6.5): Cortesanos de F1 (Ctrl+3) y Tus cortesanos de la Corte (F5).

La plantilla nativa widget_courtier_item (shared/lists.gui) pone en cada tarjeta: el retrato con sus iconos de estado
y la opinión, el nombre con las cinco habilidades a la derecha, la relación con el dueño de la corte (y los avisos de
«quiere irse» y «sin tutor») y, abajo, la casa, los rasgos, las reclamaciones, el rito y la cultura. Petición del
jugador (23 de octubre de 2026): tres líneas por personaje, como los candidatos de matrimonio (0.5.12), siempre
desplegadas y en el orden de la imagen:

1. nombre, edad, relación, opinión e iconos de estado del retrato;
2. las cinco habilidades de la ventana (sin Destreza);
3. casa, rasgos, reclamaciones, fe (rito) y cultura.

Mayús+V de cada línea concatena los tooltips de sus elementos en ese mismo orden. Intro abre la ficha desde cualquier
línea. Los rasgos son una lista: `list_text.py` la recorre solo para el personaje enfocado en la línea 3.
"""
from __future__ import annotations

import re

import character_list
import character_list_controls as controls
import list_text
from gui_expr import INDEX, ONE, ZERO, num, years
from sheet_engine import Category, NestedRows, Variant
from shortcut_diagnostics import get, join

ITEM = 'CharacterListItem'
TRAITS = f'{ITEM}.GetTraits'
SKILLS = ('Diplomacy', 'Martial', 'Stewardship', 'Intrigue', 'Learning')
# El «Hijo» de cada línea: el modelo vacío del juego da hasta cinco elementos (0.5.12).
LINES = "GetNullCharacterDataModel('(int32)2')"
LINE_TWO = f'EqualTo_int32({INDEX}, {ZERO})'
LINE_THREE = f'EqualTo_int32({INDEX}, {ONE})'
CHARACTER_ID = f'UIntToString({ITEM}.GetCharacter.GetID)'
TRAIT_NAME = 'Trait.GetNameNoTooltipWithDefault(Character.Self)'
TRAIT_COLUMNS = (list_text.Column('names', TRAIT_NAME),
                 list_text.Column('details', join([TRAIT_NAME, "'. '", 'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)']),
                                  "'. '"))
ALIVE_OTHER = 'And(Character.IsAlive, Not(Character.IsLocalPlayer))'


def when(condition: str, *parts: str) -> str:
    return f"Select_CString({condition}, {join(list(parts))}, '')"


def text(literal: str) -> str:
    return f"'{literal}'"


# --- iconos de estado del retrato (portrait_status_icons_small, de abajo arriba) ---
# (etiqueta de la línea, condición del juego, tooltip). Los tooltips del juego con clave de localización usan Character,
# que Localize pierde dentro de la hoja: esos se escriben a mano. Sin lectura: inspiración, obediencia, movimientos del
# ciclo dinástico y jugador impredecible (su tooltip es un widget, no una función). Run del 23 de octubre: GetHostageTooltip y
# PunishmentTooltip (CHARACTER_HOSTAGE_TOOLTIP, I_CAN_PUNISH_DESCRIPTION) dan error de localización cuando no aplican y
# Select_CString no cortocircuita: también se escriben a mano.
STATUS = (
    ('pariente', "LessThan_int32(Character.GetPlayerDynastyRelationFrame, '(int32)9')", 'Character.GetPlayerDynastyRelationTooltip'),
    ('rehén', 'Character.IsHostage', text('Rehén: está en tu corte como rehén.')),
    ('viajando', 'Character.IsTraveling', text('Viajando: está de viaje.')),
    ('títere', 'Character.IsPuppetOf(GetPlayer)', text('Títere: es tu títere.')),
    ('incapaz', 'Character.IsIncapable', text('Incapaz: no puede actuar de forma independiente.')),
    ('castigable', 'Character.CanBePunished', text('Castigable: puedes castigarlo.')),
    ('con ganchos', 'Character.PlayerHasHooksOrHookableSecrets', 'Character.HookTooltip'),
    ('vasallo poderoso', 'Character.IsMyPowerfulVassal', 'Character.GetPowerfulVassalTooltip'),
    ('tributario', 'Character.IsTributaryOf(GetPlayer)', text('Es tu tributario.')),
    ('caballero aclamado', 'Character.IsAcclaimedKnight', text('Caballero aclamado.')),
    ('jefe de familia poderosa', 'And(And(Character.IsHouseHead, Character.GetHouse.IsPowerful), Character.IsVassalOf(GetPlayer))',
     text('Jefe de una familia poderosa.')),
    ('jefe de familia dominante', 'And(And(Character.IsHouseHead, Character.GetHouse.IsDominant), Character.IsVassalOf(GetPlayer))',
     text('Jefe de una familia dominante.')),
    ('parentesco con el jefe de dinastía', "LessThan_int32(Character.GetDynastyHeadRelationFrame('(bool)yes'), '(int32)9')",
     "Character.GetDynastyHeadRelationTooltip"),
    ('heredero jugable', 'ObjectsEqual(Character.Self, GetPlayer.GetPlayerHeir)', 'Character.GetPlayableFrameTooltip'),
    ('encarcelado', 'Character.IsImprisoned',
     join([text('Encarcelado por '), 'Character.GetImprisonedBy.GetUINameNoTooltip', text('.')])),
    ('con tierras', 'Character.HasLandedTitles', 'Character.GetPrimaryTitle.GetNameNoTooltip'),
    ('temor', f'And({ALIVE_OTHER}, Character.ShouldShowDreadEffectIcon)', 'Character.GetPlayerDreadEffectTooltip'),
)
LEAVES = 'And(Character.CourtierWantsToLeaveCourt, Not(Character.IsImprisoned))'
NO_GUARDIAN = 'And(Not(Character.IsAdult), Not(Character.HasGuardian))'


def dead() -> str:
    return "Select_CString(Character.IsAlive, '', Select_CString(Character.IsFemale, ' (muerta)', ' (muerto)'))"


def opinion_breakdown(lead: str) -> str:
    return when(ALIVE_OTHER, lead, 'Character.GetOpinionHeadingText(GetPlayer)', text(' '),
                'Character.GetOpinionBreakdownText(GetPlayer)')


def signed_opinion() -> str:
    value = 'Character.GetOpinionOf(GetPlayer)'
    return (f"Select_CString(GreaterThan_int32({value}, '(int32)0'), Concatenate('+', IntToString({value})), IntToString({value}))")


def line_one(owner: str, guest: bool = False) -> str:
    """«Sétna, 35 años, Tu invitado, opinión -10, rehén»: lo que rodea al nombre en la tarjeta.

    0.7.8: con `guest` (Tus cortesanos de la Corte), un invitado dice la relación con su descripción de invitado, como la
    fila de window_court.gui (SelectLocalization(Character.IsGuest, Character.GetRelationAndGuestDesc, …)).
    """
    relation = f'Character.GetRelationToString({owner})'
    if guest:
        relation = f'Select_CString(Character.IsGuest, Character.GetRelationAndGuestDesc, {relation})'
    parts = ['Character.GetUINameNoTooltip', text(', '), years('Character.GetAge'), dead(),
             when(f"Not(EqualTo_string({relation}, ''))", text(', '), relation),
             *portrait()]
    parts += [when(LEAVES, text('. Quiere abandonar la corte')), when(NO_GUARDIAN, text('. '), "Localize('COURT_WINDOW_NO_GUARDIAN')")]
    return join(parts)


def portrait(skip: tuple[str, ...] = ()) -> list[str]:
    """Lo que muestra el retrato de una tarjeta (0.6.12): «, opinión +65, heredero jugable» (la opinión hacia ti y los iconos)."""
    return [when('Not(Character.IsLocalPlayer)', text(', opinión '), signed_opinion())] + status_labels(skip)


def status_labels(skip: tuple[str, ...] = (), who: str = 'Character') -> list[str]:
    """«, rehén, con ganchos»: solo los iconos de estado. 0.8.2: las filas de F1 los añaden a su texto.

    «who» sustituye a Character cuando la persona no es el contexto del widget (Personas clave de F1).
    """
    return [when(_of(condition, who), text(f', {label}')) for label, condition, _ in STATUS if label not in skip]


def status_tooltips(skip: tuple[str, ...] = (), who: str = 'Character') -> list[str]:
    """Mayús+V: el tooltip de cada icono de estado presente."""
    return [when(_of(condition, who), text('. '), _of(tooltip, who)) for label, condition, tooltip in STATUS if label not in skip]


def _of(expression: str, who: str) -> str:
    return expression if who == 'Character' else re.sub(r'\bCharacter\.', who + '.', expression)


def portrait_detail() -> list[str]:
    """Mayús+V del retrato: relación completa, opinión desglosada y tooltip de cada icono de estado."""
    relation = 'Character.GetRelationToStringExtended(GetPlayer)'
    parts = [relation, opinion_breakdown(f"Select_CString(EqualTo_string({relation}, ''), '', '. ')")]
    return parts + status_tooltips()


def detail_one() -> str:
    """Mayús+V: relación completa, opinión desglosada, tooltip de cada icono, aviso de salida y «sin tutor»."""
    parts = portrait_detail()
    parts += [when(LEAVES, text('. '), 'Character.GetCourtierLeaveDescription'),
              when(NO_GUARDIAN, text('. '), "Localize('COURT_WINDOW_NO_GUARDIAN_TOOLTIP')")]
    return join(parts)


def skill(name: str) -> str:
    return f'{ITEM}.Get{name}Skill'


def line_two() -> str:
    parts = []
    for n, name in enumerate(SKILLS):
        parts += ([text(', ')] if n else []) + [f'{skill(name)}.GetName', text(' '), num(f'{skill(name)}.GetValue')]
    return join(parts)


def detail_two() -> str:
    """SKILL_ITEM_TOOLTIP de cada habilidad: desglose y efectos."""
    parts = []
    for n, name in enumerate(SKILLS):
        s = skill(name)
        parts += ([text('. ')] if n else []) + [f'{s}.GetName', text(' '), num(f'{s}.GetValue'), text(': '),
                                                f'{s}.GetSkillBreakdownTooltip', text('. Efectos: '), f'{s}.GetSkillEffects']
    return join(parts)


HOUSE_NAME = join([text('Casa '), 'Character.GetHouse.GetBaseNameNoTooltip', text('. ')])
# La relación entre casas (GetHouseRelationWith) no se lee aquí: Select_CString no cortocircuita y sin relación daría un nulo.
HOUSE_DETAIL = join([
    'Character.GetHouse.GetBaseNameNoTooltip',
    when('Character.IsHouseHead', text(', cabeza de la casa')),
    when('And(Character.GetHouse.IsPlayerMember, Character.IsLocalPlayer)', text('. Es tu casa')),
    text('. ')])
CLAIMS = when(f'{ITEM}.HasTitleItems', text('. Reclamaciones: '), num(f'{ITEM}.GetTitleItemCount'))
CLAIMS_DETAIL = when(f'{ITEM}.HasTitleItems', text('. '), f'{ITEM}.ListTitleItems')
FAITH_CULTURE = join([text('. Fe: '), 'Character.GetRite.GetAdjectiveNoTooltip', text('. Cultura: '),
                      'Character.GetCulture.GetNameNoTooltip'])
RITE = 'Character.GetRite'
RITE_DETAIL = join([
    text('. '), f'{RITE}.GetNameNoTooltip', f"Select_CString({RITE}.IsMain, '. Rito principal de fe ', '. Rito de fe ')",
    f'{RITE}.GetFaith.GetAdjective',
    f"Select_CString({RITE}.GetHeadOfRite.IsValid, Concatenate('. Cabeza del rito: ', {RITE}.GetHeadOfRite.GetUINameNoTooltip), "
    "'. Cabeza del rito: nadie')",
    f"Select_CString(EqualTo_string({RITE}.GetDescription, ''), '', Concatenate('. ', {RITE}.GetDescription))"])
CULTURE_DETAIL = join([
    text('. Cultura: '), 'Character.GetCulture.GetNameNoTooltip', text('. Etos: '), 'Character.GetCulture.GetEthos.GetNameNoTooltip',
    text('. Herencia: '), 'Character.GetCulture.GetHeritage.GetNameNoTooltip', text('. Idioma: '),
    'Character.GetCulture.GetLanguage.GetNameNoTooltip', text('. Tradición marcial: '),
    'Character.GetCulture.GetMartial.GetNameNoTooltip'])


def courtiers(key: str, model: str, prefix: str, owner: str, guest: bool = False) -> tuple[NestedRows, tuple[str, ...]]:
    """La lista de cortesanos de una hoja: el segmento y las variables de su lector de rasgos.

    `prefix` es el del lector de rasgos (uno por hoja) y `owner` el personaje con el que se compara la relación
    (CharacterWindow.GetCourtOwner en F1, GetPlayer en la Corte: run 71ff5cda).
    """
    trait_owner = join([get('aac_generation'), "'/'", CHARACTER_ID, "'/'", f'IntToString(GetDataModelSize({TRAITS}))'])
    settled = list_text.settled(prefix, trait_owner)
    names = list_text.value(prefix, trait_owner, 'names', "'ninguno'", "'no se pudieron leer'")
    details = list_text.value(prefix, trait_owner, 'details', "'Sin rasgos.'", "'No se pudieron leer los rasgos.'")
    traits = join([text('Rasgos: '), names])
    traits_detail = join([text('Rasgos: '), details])
    lines = (
        Variant(LINE_TWO, line_two(), detail_two(), person=True),
        Variant(f'And({LINE_THREE}, And(Character.HasDynasty, {settled}))',
                join([HOUSE_NAME, traits, CLAIMS, FAITH_CULTURE]),
                join([HOUSE_DETAIL, traits_detail, CLAIMS_DETAIL, RITE_DETAIL, CULTURE_DETAIL]), person=True),
        Variant(f'And({LINE_THREE}, And(Not(Character.HasDynasty), {settled}))',
                join([traits, CLAIMS, FAITH_CULTURE]),
                join([traits_detail, CLAIMS_DETAIL, RITE_DETAIL, CULTURE_DETAIL]), person=True),
    )

    def readers(sheet) -> str:
        focused = (f"And({sheet.live}, EqualTo_string({sheet.g('cursor')}, "
                   f"Concatenate('{key}/', Concatenate({get(sheet.v(key + '_g'))}, '/1'))))")
        return list_text.reader(prefix, TRAITS, trait_owner, focused, TRAIT_COLUMNS, include='Trait.IsValid')

    segment = NestedRows(key, model, line_one(owner, guest), LINES, detail=detail_one(), context=character_list.ROW_CONTEXT,
                         child_context=character_list.ROW_CONTEXT, person=True, child_variants=lines, numbered=False,
                         unfolded=readers)
    return segment, list_text.names(prefix, TRAIT_COLUMNS)


# 0.6.5: la barra de la lista (filtros, orden y cinco botones de habilidad) y los filtros de su ventana, según cada ventana nativa
# (window_character.gui para F1, window_court.gui para la Corte). El desplegable «Ordenar por» no tiene función de datos que
# lo lea: se ordena por habilidad e invirtiendo el orden.
F1_FILTERS = ('adult_filter', 'religion_filter', 'culture_filter', 'hook_filter', 'married_filter', 'gender_filter',
              'health_filter', 'inspiration_filter', 'sexuality_filter', 'dynasty_filter', 'hostage_filter')
COURT_FILTERS = ('adult_filter', 'claim_filter', 'hostage_filter', 'religion_filter', 'culture_filter', 'hook_filter',
                 'married_filter', 'gender_filter', 'health_filter', 'inspiration_filter', 'tutor_filter', 'dynasty_filter')


def list_controls(key: str, model: str, filter_keys: tuple[str, ...], tab: str, prefix: str) -> Category:
    """«Ordenar y filtrar»: tras la lista de cortesanos (Av Pág), para no interponerse entre la pestaña y sus personajes."""
    return Category(key, "'Ordenar y filtrar cortesanos'",
                    (*controls.sorting(model), *controls.filters(model, filter_keys, prefix), controls.reset_filters(model)),
                    tab=tab, edges=True, reset=controls.reset_key(model))
