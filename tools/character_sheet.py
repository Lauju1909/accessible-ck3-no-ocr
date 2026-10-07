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

from dataclasses import dataclass, field, replace

from gui_source import apply_edits, parse
from shortcut_diagnostics import boolean, get, join, set_value

OUTBOX = 'aac_character_outbox'
SOURCE = 'game/gui/window_character.gui'
W = 'CharacterWindow.GetCharacter'
FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'character')"
ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
LIVE = f'And({ACTIVE}, And({FOCUS}, Not(IsPauseMenuShown)))'
PLAIN = 'Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown)))'
ALT_ONLY = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
SHIFT_ONLY = 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))'
YES = "'(bool)yes'"
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
CHAR_ID = f'UIntToString({W}.GetID)'
# El relleno fuerza el volcado de debug.log; se guarda una vez y no en cada productor.
PAD = "'" + 'x' * 8192 + "'"
ROLLOVER = "'" + 'r' * 4095 + "'"
# Mismo bloqueo nativo de los retratos (tutorial): alwaystransparent.
PORTRAITS = "Not(GreaterThan_CFixedPoint(GetPlayer.MakeScope.Var('disable_clicking_portraits').GetValue, '(CFixedPoint)0'))"
TABS = (('family', 'CV_TAB_FAMILY'), ('relations', 'CV_TAB_RELATIONS'), ('court', 'CV_TAB_COURT'),
        ('subjects', 'CV_TAB_SUBJECTS'), ('subordinates', 'CV_TAB_SUBORDINATES'))
NOTICES = ('', 'open', 'category', 'tab', 'nohistory')
VARIABLES = ('aac_cs_open', 'aac_cs_alive', 'aac_cs_missing', 'aac_cs_cursor', 'aac_cs_cat',
             'aac_cs_cat_label', 'aac_cs_tab', 'aac_cs_tab_label', 'aac_cs_char', 'aac_cs_notice',
             'aac_cs_detail', 'aac_cs_sig', 'aac_cs_publish', 'aac_cs_allowed', 'aac_cs_claim',
             'aac_cs_changed', 'aac_cs_tabbed', 'aac_cs_release', 'aac_cs_cat_next', 'aac_cs_blocked',
             'aac_cs_need', OUTBOX)


def num(value: str) -> str:
    return f'IntToString({value})'


def fixed(value: str) -> str:
    return f'IntToString(FixedPointToInt({value}))'


def signed(value: str) -> str:
    return f"Select_CString(GreaterThan_int32({value}, '(int32)0'), Concatenate('+', IntToString({value})), IntToString({value}))"


def labelled(label: str, value: str) -> str:
    return join([f"'{label}: '", value])


def opinion(text: str, value: str, condition: str) -> str:
    return f"Select_CString({condition}, Concatenate('. {text}: ', {signed(value)}), '')"


ROW_RELATION = 'Character.GetRelationToStringExtended(GetPlayer)'


def dead(character: str) -> str:
    """« (muerto)» o « (muerta)» tras la edad de un personaje fallecido (petición del jugador)."""
    return f"Select_CString({character}.IsAlive, '', Select_CString({character}.IsFemale, ' (muerta)', ' (muerto)'))"


def person(label: str, character: str, extra: str = "''") -> str:
    """Persona como en el retrato nativo: nombre, edad y opinión hacia ti."""
    default = opinion('Opinión hacia ti', f'{character}.GetOpinionOf(GetPlayer)',
                      f'And({character}.IsAlive, Not({character}.IsLocalPlayer))')
    return join([label, "': '", f'{character}.GetUINameNoTooltip', "', '", num(f'{character}.GetAge'),
                 "' años'", dead(character), extra, default])


def row_person(extra: list[str] | None = None) -> str:
    """Fila de un modelo de personajes; el contexto de la fila es Character."""
    default = opinion('Opinión hacia ti', 'Character.GetOpinionOf(GetPlayer)',
                      'And(Character.IsAlive, Not(Character.IsLocalPlayer))')
    return join(['Character.GetUINameNoTooltip', "', '", num('Character.GetAge'), "' años'", dead('Character'),
                 *(extra or []), default])


@dataclass(frozen=True)
class Scalar:
    key: str
    text: str
    available: str = YES
    detail: str = "''"
    person: str | None = None   # Character que abre Intro (DefaultOnCharacterClick)


@dataclass(frozen=True)
class Rows:
    key: str
    datamodel: str
    text: str
    detail: str = "''"
    context: str | None = None  # datacontext de la fila (Character en listas de selección)
    person: bool = False


@dataclass(frozen=True)
class Category:
    key: str
    label: str                  # expresión evaluada en la raíz
    segments: tuple[Scalar | Rows, ...]
    available: str = YES
    empty: str = "'Ninguno.'"
    tab: str | None = None


def relation(key: str, label: str, available: str = YES, empty: str = "'Ninguno.'") -> Category:
    model = f"CharacterWindow.GetRelationsOfType(GetRelation('{key}'))"
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('rel_' + key, heading,
                    (Rows('rel_' + key + '_rows', model, row_person(), ROW_RELATION, person=True),),
                    available, empty, 'relations')


# Cabeceras nativas que incluyen una cuenta evaluada en su propio contexto.
COUNTED = {'CV_CHILDREN_HEADING': 'Hijos', 'CV_SIBLINGS_HEADING': 'Hermanos',
           'CV_CONCUBINES_HEADING': 'Concubinato', 'DISCIPLE_LABEL': 'Discípulos'}
# CV_TAB_COURT es [Character.Custom('GetCourtierPlural')|U]; Localize pierde Character.
COURT_LABEL = "CharacterWindow.GetCharacter.Custom('GetCourtierPlural')"


def counted(label: str, model: str) -> str:
    """Cabecera con cuenta propia: Localize de CV_CHILDREN_HEADING pierde el modelo (run 7ee7ae27)."""
    return join([f"'{label} ('", num(f'GetDataModelSize({model})'), "')'"])


def family(key: str, label: str, model: str, available: str = YES, empty: str = "'Ninguno.'") -> Category:
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('fam_' + key, heading,
                    (Rows('fam_' + key + '_rows', model, row_person(), ROW_RELATION, person=True),),
                    available, empty, 'family')


def subject_rows(key: str, model: str) -> Rows:
    relation_text = "Select_CString(Or(Character.GetLiege.IsLocalPlayer, Character.GetSuzerain.IsLocalPlayer), Concatenate('. ', Character.GetRelationToString(GetPlayer)), '')"
    powerful = "Select_CString(Character.IsPowerfulVassal, '. Vasallo poderoso', '')"
    size = f"Select_CString(NotEqualTo_int32(Character.GetPrimaryTitle.GetTierFrame, '(int32)2'), Concatenate('. Tamaño del señorío: ', {num('Character.RealmSize')}), '')"
    return Rows(key, model, row_person([relation_text, powerful, size]),
                'Character.GetRelationToStringExtended(GetPlayer)', 'CharacterListItem.GetCharacter', True)


GENDER = f"Select_CString({W}.IsFemale, 'femenino', 'masculino')"
LOCATION = (f"Select_CString({W}.IsImprisoned, Concatenate('Encarcelamiento por ', {W}.GetImprisonedBy.GetUINameNoTooltip), "
            f"Concatenate('Ubicación: ', {W}.GetCurrentLocation.GetName))")
RELATION = f'{W}.GetRelationToString(GetPlayer)'
LIEGE_OPINION = f'And({W}.GetLiege.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))'
PERSONS = (
    Scalar('spouse', person('CharacterWindow.GetSecondaryText', 'CharacterWindow.GetSecondaryCharater'),
           'CharacterWindow.GetSecondaryCharater.IsValid', person='CharacterWindow.GetSecondaryCharater'),
    Scalar('player_heir', person("'Heredero jugable'", f'{W}.GetPlayerHeir'),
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
PERSONS = tuple(replace(s, detail=f'{s.person}.GetRelationToStringExtended(GetPlayer)') for s in PERSONS)
INFLUENCE = f"{W}.GetGovernment.HasGovernmentFlag('government_has_influence')"
WARD_SLOTS = "CharacterWindow.CalcUnusedRelationSlots(GetRelation('ward'), '(int32)2')"
TRAIT_TEXT = 'Trait.GetNameNoTooltipWithDefault(Character.Self)'
TRAIT_DETAIL = join([TRAIT_TEXT, "'. '", 'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)'])

FIXED = (
    Category('identity', "'Identidad'", (
        # El jugador pidió nombre y edad juntos al abrir: «Rey Haraldr IV «Hardrada» de Noruega. 51 años».
        Scalar('name', join([f'{W}.GetUINameNotMeNoTooltip', "'. '", num(f'{W}.GetAge'), "' años'", dead(W)]),
               detail=f'{W}.GetDeathOrBirthDateInfo'),
        Scalar('health', f'{W}.GetHealthInfo', f'Not({W}.IsDeadAndValid)'),
        Scalar('death', f'{W}.GetDeathOrBirthDateInfo', f'{W}.IsDeadAndValid'),
        Scalar('relation', join([f"Select_CString(EqualTo_string({RELATION}, ''), 'Sin relación contigo', {RELATION})",
                                 f"Select_CString(And({W}.IsPlayer, Not({W}.IsLocalPlayer)), Concatenate('. Jugador: ', {W}.GetHumanName), '')",
                                 f"Select_CString(Not({W}.IsPlayer), Concatenate('. Personalidad: ', {W}.GetAIPersonalityNoTooltip), '')"]),
               detail=f'{W}.GetRelationToStringExtended(GetPlayer)'),
        Scalar('sexuality', join(["'Orientación sexual: '", f'{W}.GetSexuality', "'. Género: '", GENDER])),
        Scalar('house', join(["'Casa: '", f'{W}.GetHouse.GetBaseNameNoTooltip',
                              f"Select_CString({W}.IsHouseHead, ', cabeza de la casa', '')"]), f'{W}.HasDynasty'),
        Scalar('location', LOCATION, f'{W}.IsAlive'),
    )),
    Category('traits', "'Rasgos'", (
        Rows('traits_personality', 'CharacterWindow.GetTraitArrays.GetPersonalityTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
        Rows('traits_other', 'CharacterWindow.GetTraitArrays.GetTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
    ), empty="'Sin rasgos.'"),
    Category('skills', "'Habilidades, fe y cultura'", (
        Rows('skills_rows', 'CharacterWindow.GetSkills', join(['SkillItem.GetName', "': '", num('SkillItem.GetValue')]),
             'SkillItem.GetSkillBreakdownTooltip'),
        Scalar('prowess', labelled('Destreza', num(f'{W}.GetProwess')), detail=f'{W}.GetProwessBreakdown'),
        Scalar('dread', labelled('Temor', fixed(f'{W}.GetDread')), f'{W}.HasLandedTitles', f'{W}.GetDreadBreakdown'),
        Scalar('faith', labelled('Fe', f'{W}.GetRite.GetAdjectiveNoTooltip')),
        Scalar('culture', labelled('Cultura', f'{W}.GetCulture.GetNameNoTooltip')),
    )),
    Category('persons', "'Personas clave'", PERSONS, empty="'Sin personas clave.'"),
    Category('realm', "'Señorío y recursos'", (
        Scalar('realm_name', join([f'{W}.GetPrimaryTitle.GetNameNoTooltip', "'. '", f"{W}.Custom('GetRealmOrDomicileTooltip')"]),
               f'{W}.HasLandedTitles'),
        Scalar('unlanded', join(["'Sin tierras. '", f'{W}.GetLocationDesc']), f'Not({W}.HasLandedTitles)'),
        Scalar('government', labelled('Gobierno', f'{W}.GetGovernment.GetName')),
        Scalar('gold', labelled('Oro', fixed(f'{W}.GetGold')), f'{W}.IsAlive', f'{W}.GetGoldTooltipWithBalance'),
        Scalar('treasury', labelled('Tesoro', fixed(f'{W}.GetTreasury')), f'{W}.HasTreasury',
               f'{W}.GetTreasuryTooltipWithBalance'),
        Scalar('prestige', labelled('Prestigio', fixed(f'{W}.GetPrestige')), f'{W}.IsAlive',
               f'{W}.GetPrestigeTooltipWithBalance'),
        Scalar('piety', labelled('Piedad', fixed(f'{W}.GetPiety')), f'{W}.IsAlive', f'{W}.GetPietyTooltipWithBalance'),
        Scalar('herd', labelled('Rebaño', fixed(f'{W}.GetDomicile.GetHerd')), f'And({W}.IsAlive, IsNomad({W}))',
               f'{W}.GetDomicile.GetHerdBreakdown'),
        Scalar('influence', labelled('Influencia', fixed(f'{W}.GetInfluence')), f'And({W}.IsAlive, {INFLUENCE})',
               f'{W}.GetInfluenceTooltipWithBalance'),
        Scalar('legitimacy', join(["'Legitimidad: nivel '", num(f'{W}.GetLegitimacyLevel.GetIndex'), "' de '",
                                   num(f"Subtract_int32(GetDataModelSize({W}.GetLegitimacyType.GetLevels), '(int32)1')")]),
               f'And({W}.IsAlive, {W}.ShouldShowLegitimacy)'),
        Scalar('barter', labelled('Bienes de trueque', fixed(f"{W}.GetCurrency('barter_goods')")),
               f'And({W}.IsAlive, {W}.HasBarterGoods)', f'{W}.GetBarterGoodsTooltipWithBalance'),
        Scalar('military', labelled('Fuerza militar', 'CharacterWindow.GetCachedMilitaryStrengthText'),
               f'And({W}.IsAlive, {W}.HasLandedTitles)', 'CharacterWindow.GetMilitaryStrengthTooltip'),
        Scalar('domain', join(["'Límite de dominio: '", num(f'{W}.GetDomainSize'), "' de '", num(f'{W}.GetDomainLimit')]),
               f'And(Not({W}.GetPrimaryTitle.HasFaction), And({W}.HasLandedTitles, {W}.IsAlive))',
               f'{W}.GetDomainLimitTooltip'),
    )),
    Category('titles', "'Títulos'", (Rows('titles_rows', 'CharacterWindow.GetTitles', 'TitleItem.GetTitle.GetNameNoTooltip'),),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetTitles), '(int32)0')"),
    Category('claims', "'Derechos'", (Rows('claims_rows', 'CharacterWindow.GetClaims', join([
        'Claim.GetTitle.GetNameNoTooltip',
        "Select_CString(Claim.GetTitle.GetHolder.IsValid, Concatenate('. Titular actual: ', Claim.GetTitle.GetHolder.GetUINameNoTooltip), '. Título aún no creado')"]),
        'Claim.GetTooltip'),), "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetClaims), '(int32)0')"),
    Category('diplomacy', "Localize('CV_DIPLOMACY')", (Rows('diplomacy_rows', 'CharacterWindow.GetDiplomacyItems', 'DiplomacyItem.GetTooltip'),),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetDiplomacyItems), '(int32)0')"),
)

TAB = (
    family('parents', 'PARENTS', 'CharacterWindow.GetParents'),
    family('grandparents', 'GRANDPARENTS', 'CharacterWindow.GetGrandparents'),
    family('secondary_spouses', 'SECONDARY_SPOUSES', 'CharacterWindow.GetSecondarySpouses',
           f"GreaterThan_int32({W}.GetMaxSpouses, '(int32)1')",
           f"Concatenate('Ninguno. Huecos libres: ', {num(f'{W}.CalcUnusedSecondarySpouseSlots')})"),
    family('concubines', 'CV_CONCUBINES_HEADING', 'CharacterWindow.GetConcubines',
           f"GreaterThan_int32({W}.GetMaxConsorts, '(int32)0')"),
    family('children', 'CV_CHILDREN_HEADING', 'CharacterWindow.GetChildren'),
    family('siblings', 'CV_SIBLINGS_HEADING', 'CharacterWindow.GetSiblings'),
    relation('ward', 'WARDS_LABEL', f'{W}.IsAdult',
             f"Concatenate('Ninguno. Huecos libres: ', {num(WARD_SLOTS)})"),
    relation('lover', 'LOVERS_LABEL', f'{W}.IsAdult'),
    relation('guardian', 'GUARDIAN_LABEL', f'Not({W}.IsAdult)'),
    relation('crush', 'CRUSHES_LABEL', f'Not({W}.IsAdult)'),
    relation('elder', 'ELDER_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('elder'))), '(int32)0')"),
    relation('friend', 'FRIENDS_LABEL'),
    relation('disciple', 'DISCIPLE_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('disciple'))), '(int32)0')"),
    relation('rival', 'RIVALS_LABEL'),
    relation('bully', 'BULLIES_LABEL', f'Not({W}.IsAdult)'),
    relation('victim', 'VICTIMS_LABEL', f'Not({W}.IsAdult)'),
    relation('grudge', 'GRUDGES_LABEL', "GreaterThanOrEqualTo_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('grudge'))), '(int32)1')"),
    Category('court', COURT_LABEL, (Rows('court_rows', 'CharacterWindow.GetCourt.GetList', row_person([
        "Select_CString(Character.IsHostage, '', Concatenate('. ', Character.GetRelationToString(CharacterWindow.GetCourtOwner)))",
        "'. '", 'Character.GetCulture.GetNameNoTooltip', "', '", 'Character.GetRite.GetAdjectiveNoTooltip']),
        'Character.GetRelationToStringExtended(GetPlayer)', 'CharacterListItem.GetCharacter', True),), tab='court'),
    Category('subjects', "Localize('CV_TAB_SUBJECTS')", (subject_rows('subjects_rows', 'CharacterWindow.GetVassals.GetList'),),
             tab='subjects'),
    Category('subordinates', "Localize('CV_TAB_SUBORDINATES')",
             (subject_rows('subordinates_rows', 'CharacterWindow.GetReligiousSubordinates.GetList'),), tab='subordinates'),
)
CATEGORIES = FIXED + TAB


def _check() -> None:
    keys = [c.key for c in CATEGORIES] + [s.key for c in CATEGORIES for s in c.segments]
    if len(keys) != len(set(keys)) or any('/' in k or ':' in k for k in keys):
        raise ValueError('Claves de la ficha repetidas o con separadores.')


_check()


def category_of(segment: str) -> Category:
    return next(c for c in CATEGORIES if any(s.key == segment for s in c.segments))


def size(rows: Rows) -> str:
    return f'GetDataModelSize({rows.datamodel})'


def present(segment: Scalar | Rows) -> str:
    if isinstance(segment, Scalar):
        return segment.available
    return f"GreaterThan_int32({size(segment)}, '(int32)0')"


def first_entry(segment: Scalar | Rows) -> str:
    return f"'{segment.key}'" if isinstance(segment, Scalar) else f"'{segment.key}/0'"


def last_entry(segment: Scalar | Rows) -> str:
    if isinstance(segment, Scalar):
        return f"'{segment.key}'"
    return f"Concatenate('{segment.key}/', IntToString(Subtract_int32({size(segment)}, '(int32)1')))"


def chain(options: list[tuple[str, str]], fallback: str) -> str:
    """Primera opción cuya condición se cumple; Select_CString no cortocircuita."""
    result = fallback
    for condition, value in reversed(options):
        result = f'Select_CString({condition}, {value}, {result})'
    return result


def after(segment: Scalar | Rows, fallback: str) -> str:
    category = category_of(segment.key)
    index = category.segments.index(segment)
    return chain([(present(s), first_entry(s)) for s in category.segments[index + 1:]], fallback)


def before(segment: Scalar | Rows, fallback: str) -> str:
    category = category_of(segment.key)
    index = category.segments.index(segment)
    return chain([(present(s), last_entry(s)) for s in reversed(category.segments[:index])], fallback)


def category_available(category: Category) -> str:
    if category.tab is None:
        return category.available
    return f"And(CharacterWindow.IsTabShown('{category.tab}'), {category.available})"


def category_first(category: Category) -> str:
    return chain([(present(s), first_entry(s)) for s in category.segments], f"'empty:{category.key}'")


def cursor_is(value: str) -> str:
    return f"EqualTo_string({get('aac_cs_cursor')}, {value})"


def cat_is(category: Category) -> str:
    return f"GetVariableSystem.HasValue('aac_cs_cat', '{category.key}')"


def label_value() -> str:
    """Etiqueta de la categoría del cursor, evaluada en la raíz (CV_TAB_COURT usa Character)."""
    return chain([(f"EqualTo_string({get('aac_cs_cat_next')}, '{c.key}')", c.label) for c in CATEGORIES], "''")


def current_tab() -> str:
    return chain([(f"CharacterWindow.IsTabShown('{tab}')", f"'{tab}'") for tab, _ in TABS], "''")


def tab_label() -> str:
    return chain([(f"CharacterWindow.IsTabShown('{tab}')",
                   f"Concatenate({COURT_LABEL if tab == 'court' else chr(39).join(['Localize(', key, ')'])}, Concatenate(' ', IntToString(CharacterWindow.GetTabItemsCount('{tab}'))))")
                  for tab, key in TABS], "''")


def first_var(key: str) -> str:
    return f'aac_cs_first_{key}'


def available_var(key: str) -> str:
    return f'aac_cs_av_{key}'


def precompute(event: str = 'on_finish') -> str:
    """Por categoría: primera entrada, disponibilidad y vecinas disponibles (lineal)."""
    lines = []
    for category in CATEGORIES:
        lines.append(set_value(first_var(category.key), category_first(category), event))
        lines.append(set_value(available_var(category.key), f"Select_CString({category_available(category)}, 'yes', '')", event))
    keys = [c.key for c in CATEGORIES]
    for index in range(len(keys) - 1, -1, -1):
        following = keys[index + 1] if index + 1 < len(keys) else None
        value = "''" if following is None else neighbour(following, 'aac_cs_after_')
        lines.append(set_value('aac_cs_after_' + keys[index], value, event))
    for index, key in enumerate(keys):
        previous = keys[index - 1] if index else None
        value = "''" if previous is None else neighbour(previous, 'aac_cs_before_')
        lines.append(set_value('aac_cs_before_' + key, value, event))
    return '\n'.join(lines)


def neighbour(key: str, prefix: str) -> str:
    """La vecina si está disponible; si no, la vecina que ella misma tiene."""
    return f"Select_CString(GetVariableSystem.HasValue('{available_var(key)}', 'yes'), '{key}', {get(prefix + key)})"


def dynamic(prefix: str, key: str) -> str:
    return f"GetVariableSystem.Get(Concatenate('{prefix}', {key}))"


def tab_category() -> str:
    """Primera categoría disponible de la pestaña activa (precalculada en el mismo pulso)."""
    options = []
    for tab, _ in TABS:
        categories = [c for c in TAB if c.tab == tab]
        value = chain([(f"GetVariableSystem.HasValue('{available_var(c.key)}', 'yes')", f"'{c.key}'") for c in categories],
                      f"'{categories[0].key}'")
        options.append((f"EqualTo_string({current_tab()}, '{tab}')", value))
    return chain(options, get('aac_cs_cat'))


def move(category: str, target: str | None = None, *, notice: str = "''") -> list[tuple[str, str]]:
    """Fija la categoría y, sin destino explícito, su primera entrada precalculada."""
    same = f"EqualTo_string({get('aac_cs_cat_next')}, {get('aac_cs_cat')})"
    first = dynamic('aac_cs_first_', get('aac_cs_cat_next'))
    cursor = target if target is not None else f"Select_CString({same}, {get('aac_cs_cursor')}, {first})"
    return [('aac_cs_cat_next', category), ('aac_cs_cursor', cursor), ('aac_cs_cat', get('aac_cs_cat_next')),
            ('aac_cs_cat_label', label_value()), ('aac_cs_notice', notice), ('aac_cs_detail', "''"),
            ('aac_cs_sig', "''")]


def page(direction: str) -> str:
    """Re Pág/Av Pág: categoría disponible vecina; en el borde se queda y repite."""
    target = dynamic('aac_cs_after_' if direction == 'next' else 'aac_cs_before_', get('aac_cs_cat'))
    return f"Select_CString(EqualTo_string({target}, ''), {get('aac_cs_cat')}, {target})"


def guarded(changes: list[tuple[str, str]], flag: str, event: str = 'on_finish') -> str:
    allowed = f"GetVariableSystem.HasValue('{flag}', 'yes')"
    return '\n'.join(set_value(name, f'Select_CString({allowed}, {value}, {get(name)})', event)
                     for name, value in changes)


def button(name: str, shortcut: str, enabled: str, changes: list[tuple[str, str]], extra: str = '',
           before: str = '') -> str:
    statements = (before + '\n' if before else '') + set_value('aac_cs_allowed', f"Select_CString({enabled}, 'yes', '')", 'onclick')
    statements += '\n' + guarded(changes, 'aac_cs_allowed', 'onclick')
    return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut} enabled = "[{enabled}]"
        {statements} {extra}
    }}'''


def tick(name: str, statements: str, duration: str = '0.05') -> str:
    # Los productores se muestran y ocultan con el cursor: _show reanuda el ciclo.
    return f'''state = {{ name = {name}_wait trigger_on_create = yes duration = {duration} next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = {name}_step duration = 0.01 next = {name}_wait {statements} }}'''


def scalar_cursors() -> list[str]:
    return [s.key for c in CATEGORIES for s in c.segments if isinstance(s, Scalar)] + [f'empty:{c.key}' for c in CATEGORIES]


def root_moves(direction: str) -> str:
    """Arriba/Abajo con el cursor en un dato fijo o en una categoría vacía."""
    options = []
    for category in CATEGORIES:
        for segment in category.segments:
            if isinstance(segment, Scalar):
                target = after(segment, f"'{segment.key}'") if direction == 'down' else before(segment, f"'{segment.key}'")
                options.append((cursor_is(f"'{segment.key}'"), target))
        options.append((cursor_is(f"'empty:{category.key}'"), category_first(category)))
    return chain(options, get('aac_cs_cursor'))


def wire(session: str, kind: str, index: str, count: str, text: str) -> str:
    return join([f"'help help AACF1|{session}|'", get('aac_generation'), "'|'", get('aac_revision'), "'|'",
                 get('aac_cs_notice'), "'|'", boolean("GetVariableSystem.HasValue('aac_cs_detail', 'yes')"), "'|'",
                 get('aac_cs_cat'), f"'|{kind}|'", f'IntToString({index})', "'|'", f'IntToString({count})',
                 "'|AAC_CATEGORY|'", get('aac_cs_cat_label'), "'|AAC_TAB|'", get('aac_cs_tab_label'),
                 "'|AAC_TEXT|'", text, "'|AAC_END| '", get('aac_cs_pad')])


def publisher(session: str, name: str, condition: str, kind: str, text: str, detail: str,
              index: str = "'(int32)-1'", count: str = "'(int32)0'") -> str:
    """Productor del elemento enfocado; publica al cambiar cursor, generación o detalle."""
    signature = join([get('aac_generation'), "'/'", get('aac_cs_cursor'), "'/'", get('aac_cs_detail')])
    value = f"Select_CString(GetVariableSystem.HasValue('aac_cs_detail', 'yes'), Select_CString(EqualTo_string({detail}, ''), 'Sin información adicional.', {detail}), {text})"
    # Mismo límite que los eventos (r{1,4096}); el centinela se guarda una vez al tomar el foco.
    rollover = f"EqualTo_string({get('aac_revision')}, {get('aac_cs_rollover')})"
    publish = "GetVariableSystem.HasValue('aac_cs_publish', 'yes')"
    statements = '\n'.join((
        set_value('aac_cs_publish', f"Select_CString(And({condition}, Not(EqualTo_string({get('aac_cs_sig')}, {signature}))), 'yes', '')"),
        set_value('aac_generation', f"Select_CString(And({publish}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        set_value('aac_revision', f"Select_CString({publish}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
        set_value('aac_cs_sig', f"Select_CString({publish}, {signature}, {get('aac_cs_sig')})"),
        set_value(OUTBOX, f"Select_CString({publish}, {wire(session, kind, index, count, value)}, {get(OUTBOX)})"),
        set_value('aac_cs_notice', f"Select_CString({publish}, '', {get('aac_cs_notice')})")))
    return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{condition}]"
        {tick(name, statements)}
    }}'''


def open_button(name: str, enabled: str, character: str) -> str:
    # El retrato nativo abre con DefaultOnCharacterClick(Character.GetID).
    return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({enabled}, And({PLAIN}, {PORTRAITS}))]"
        onclick = "[DefaultOnCharacterClick({character}.GetID)]"
    }}'''


def row_widgets(session: str, rows: Rows) -> str:
    category = category_of(rows.key)
    row = f"Concatenate('{rows.key}/', IntToString({INDEX}))"
    focused = f'And({LIVE}, {cursor_is(row)})'
    nav = f'And({focused}, {PLAIN})'
    following = f"Concatenate('{rows.key}/', IntToString(Add_int32({INDEX}, '(int32)1')))"
    previous = f"Concatenate('{rows.key}/', IntToString(Subtract_int32({INDEX}, '(int32)1')))"
    down = f"Select_CString(GreaterThan_int32({size(rows)}, Add_int32({INDEX}, '(int32)1')), {following}, {after(rows, row)})"
    up = f"Select_CString(EqualTo_int32({INDEX}, '(int32)0'), {before(rows, row)}, {previous})"
    same = [('aac_cs_notice', "''"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]
    body = (button(f'aac_cs_{rows.key}_up', '_up', nav, [('aac_cs_cursor', up), *same]) +
            button(f'aac_cs_{rows.key}_down', '_down', nav, [('aac_cs_cursor', down), *same]) +
            (open_button(f'aac_cs_{rows.key}_open', focused, 'Character') if rows.person else '') +
            publisher(session, f'aac_cs_{rows.key}_publish', focused, 'row', rows.text, rows.detail,
                      INDEX, size(rows)))
    # Como en las listas nativas, el contexto de la persona va en un hijo de la fila.
    if rows.context:
        body = f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[{rows.context}]"
            {body}
        }}'''
    return f'''widget = {{ name = aac_cs_{rows.key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({LIVE}, {cat_is(category)})]"
        datamodel = "[{rows.datamodel}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {body}
        }} }}
    }}'''


def scalar_widgets(session: str, scalar: Scalar) -> str:
    focused = f"And({LIVE}, And({cursor_is(chr(39) + scalar.key + chr(39))}, {scalar.available}))"
    result = publisher(session, f'aac_cs_{scalar.key}_publish', focused, 'scalar', scalar.text, scalar.detail)
    if scalar.person:
        result += open_button(f'aac_cs_{scalar.key}_open', f'And({focused}, {scalar.person}.IsValid)', scalar.person)
    return result


def empty_widgets(session: str, category: Category) -> str:
    focused = f"And({LIVE}, {cursor_is(chr(39) + 'empty:' + category.key + chr(39))})"
    return publisher(session, f'aac_cs_empty_{category.key}', focused, 'empty', category.empty, "''")


def claim_changes() -> list[tuple[str, str]]:
    """Toma del foco desde el HUD; el observador de la ventana completa la ficha.

    aac_cs_char vacío obliga al observador a tratarla como personaje nuevo: fija
    pestaña, cursor y etiqueta en el contexto de CharacterWindow y anuncia «Ficha».
    """
    return [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
            ('aac_campaign_focus', "'character'"), ('aac_window', "'character_sheet'"),
            ('aac_stack', "'campaign>character_sheet'"), ('aac_cs_alive', "'yes'"), ('aac_cs_missing', "''"),
            ('aac_cs_char', "''"), ('aac_cs_cursor', "''"), ('aac_cs_sig', "''"),
            ('aac_cs_pad', PAD), ('aac_cs_rollover', ROLLOVER)]


def window_widgets(session: str) -> str:
    first = category_first(FIXED[0])
    changed = f"Not(EqualTo_string({get('aac_cs_char')}, {CHAR_ID}))"
    healing = chain([(f"And({cursor_is(chr(39) + 'empty:' + c.key + chr(39))}, Not(GetVariableSystem.HasValue('{first_var(c.key)}', 'empty:{c.key}')))",
                      get(first_var(c.key))) for c in CATEGORIES], get('aac_cs_cursor'))
    # Run 8ab339ae: con todo el cálculo en cada pulso de 0,06 s (unos 49 KB de
    # expresiones) la ficha respondía con 1–2 s de retraso. Run ca4deb83: un hijo
    # que dependía de su _show para trabajar nunca se ejecutó (la ficha calló).
    # Ahora el pulso rápido solo atiende el cambio de personaje (barato) y un
    # segundo ciclo, visible igual que el observador, recalcula las categorías,
    # la pestaña y las listas tardías cada 0,2 s. Ningún trabajo depende de _show.
    observe = '\n'.join((
        set_value('aac_cs_alive', "'yes'"),
        set_value('aac_cs_changed', f"Select_CString({changed}, 'yes', '')"),
        guarded([('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                 ('aac_cs_char', CHAR_ID), ('aac_cs_tab', current_tab()), ('aac_cs_tab_label', tab_label()),
                 *move(f"'{FIXED[0].key}'", first, notice="'open'")], 'aac_cs_changed')))
    work = '\n'.join((
        precompute(),
        set_value('aac_cs_tabbed', f"Select_CString(Not(EqualTo_string({get('aac_cs_tab')}, {current_tab()})), 'yes', '')"),
        guarded([('aac_cs_tab', current_tab()), ('aac_cs_tab_label', tab_label()),
                 *move(f"Select_CString(EqualTo_string({current_tab()}, ''), {get('aac_cs_cat')}, {tab_category()})",
                       notice=f"Select_CString(EqualTo_string({current_tab()}, ''), '', 'tab')")],
                'aac_cs_tabbed'),
        # Una lista que se construye tarde (Cortesanos) sustituye su «Ninguno».
        set_value('aac_cs_cursor', healing)))
    worker = f"""widget = {{ name = aac_cs_work size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{LIVE}]"
        {tick('aac_cs_work', work, '0.2')}
    }}"""
    keys = (
        button('aac_cs_up', '_up', f'And({LIVE}, And({PLAIN}, {_scalar_cursor()}))',
               [('aac_cs_cursor', root_moves('up')), ('aac_cs_notice', "''"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]) +
        button('aac_cs_down', '_down', f'And({LIVE}, And({PLAIN}, {_scalar_cursor()}))',
               [('aac_cs_cursor', root_moves('down')), ('aac_cs_notice', "''"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]) +
        button('aac_cs_previous', 'zoom_out', f'And({LIVE}, {PLAIN})', move(page('previous'), notice="'category'"),
               before=precompute('onclick')) +
        button('aac_cs_next', 'zoom_in', f'And({LIVE}, {PLAIN})', move(page('next'), notice="'category'"),
               before=precompute('onclick')) +
        button('aac_cs_repeat', '_alt_v', f'And({LIVE}, {ALT_ONLY})',
               [('aac_cs_notice', "''"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]) +
        button('aac_cs_detail', '_shift_v', f'And({LIVE}, {SHIFT_ONLY})',
               [('aac_cs_notice', "''"), ('aac_cs_detail', "'yes'"), ('aac_cs_sig', "''")]) +
        # Con historial, Retroceso pertenece al botón nativo button_back.
        button('aac_cs_no_history', 'go_back_2', f'And({LIVE}, And({PLAIN}, Not(HasViewHistory)))',
               [('aac_cs_notice', "'nohistory'"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]))
    content = ''.join(scalar_widgets(session, s) for c in CATEGORIES for s in c.segments if isinstance(s, Scalar))
    content += ''.join(row_widgets(session, s) for c in CATEGORIES for s in c.segments if isinstance(s, Rows))
    content += ''.join(empty_widgets(session, c) for c in CATEGORIES)
    return worker + f'''widget = {{ name = aac_character_sheet size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{LIVE}]"
        {tick('aac_cs_observe', observe)}
        {keys}
        {content}
    }}'''


def _or(options: list[str]) -> str:
    result = options[-1]
    for option in reversed(options[:-1]):
        result = f'Or({option}, {result})'
    return result


def _scalar_cursor() -> str:
    options = [cursor_is(f"'{value}'") for value in scalar_cursors()]
    result = options[-1]
    for option in reversed(options[:-1]):
        result = f'Or({option}, {result})'
    return result


def hud_widgets() -> str:
    """Toma y devuelve el foco de la ficha desde el HUD, que late siempre.

    Run 0e2b8be8: un widget de toma dentro de character_window ya era visible
    con la ventana cerrada y su _show no se disparó al abrirla con F1. El _show
    nativo de la ventana fija aac_cs_open; el HUD lo observa. Si el observador
    de la ventana deja de latir, se devuelve el foco y no se vuelve a tomar
    hasta reabrir la ficha (aac_cs_blocked), para no alternar sin fin.
    """
    focus = FOCUS
    opened = "GetVariableSystem.HasValue('aac_cs_open', 'yes')"
    stalled = "And(Not(GetVariableSystem.HasValue('aac_cs_alive', 'yes')), GetVariableSystem.HasValue('aac_cs_missing', 'yes'))"
    release = f'And({ACTIVE}, And({focus}, Or(Not({opened}), {stalled})))'
    claim = (f"And({ACTIVE}, And(Not(IsPauseMenuShown), And(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), "
             f"And({opened}, Not(GetVariableSystem.HasValue('aac_cs_blocked', 'yes'))))))")
    changes = [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
               ('aac_campaign_focus', "'campaign'"), ('aac_window', "'campaign'"), ('aac_stack', "'campaign'"),
               ('aac_event_cursor', "'campaign'"), ('aac_event_sig', "''"), ('aac_cs_char', "''")]
    statements = '\n'.join((
        # Ambas decisiones se toman con el estado del inicio del pulso.
        set_value('aac_cs_claim', f"Select_CString({claim}, 'yes', '')"),
        set_value('aac_cs_release', f"Select_CString({release}, 'yes', '')"),
        set_value('aac_cs_blocked', f"Select_CString(Not({opened}), '', Select_CString(And({release}, {stalled}), 'yes', {get('aac_cs_blocked')}))"),
        guarded(changes, 'aac_cs_release'),
        guarded(claim_changes(), 'aac_cs_claim'),
        # El menú de pausa detiene el observador sin cerrar la ficha.
        set_value('aac_cs_missing', f"Select_CString(And({focus}, And(Not(IsPauseMenuShown), Not(GetVariableSystem.HasValue('aac_cs_alive', 'yes')))), 'yes', '')"),
        set_value('aac_cs_alive', "''")))
    return f'''widget = {{ name = aac_character_sheet_release size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_cs_release', statements, '0.15')}
    }}'''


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
            edits.append((state.closing, state.closing, '\n' + set_value('aac_cs_open', value, 'on_start')))
    if len(edits) != 2:
        raise ValueError('Ciclo de vida de character_window no reconocido.')
    back = [b for b in root.descendants() if b.kind == '"button_back"']
    if len(back) != 1 or '[OpenFromViewHistory]' not in source[back[0].opening:back[0].closing]:
        raise ValueError('Botón nativo de retroceso no reconocido.')
    for tab, _ in TABS:
        if f"CharacterWindow.SetTab('{tab}')" not in source:
            raise ValueError(f'Pestaña nativa no reconocida: {tab}')
    for shortcut in ('_up', '_down', 'zoom_in', 'zoom_out', '_alt_v', '_shift_v'):
        if any(p.key == 'shortcut' and p.value.strip('"') == shortcut for b in tree.descendants() for p in b.properties):
            raise ValueError(f'La ficha nativa ya usa el atajo {shortcut}.')
    edits.append((root.closing, root.closing, '\n' + window_widgets(session)))
    return apply_edits(source, edits)


def adapt_hud(source: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + hud_widgets())])


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACF1', window='character_window', focus='character',
                categories={c.key: c.tab or 'fixed' for c in CATEGORIES},
                shortcuts={'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'tabs': 'Ctrl+1…4 (nativo)',
                           'open': 'Intro (retratos)', 'back': 'Retroceso (nativo)', 'repeat': 'Alt+V',
                           'detail': 'Shift+V', 'close': 'Escape (nativo)'},
                native_back='button_back/OpenFromViewHistory', script_effects=False, human_validation=False)
