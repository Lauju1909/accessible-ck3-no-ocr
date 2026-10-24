"""Concertar matrimonio (marriage_interaction_window) con el motor de hojas (0.3.7).

Ventana propia de la interacción de matrimonio (seis pistas: «Tu hijo … puede
casarse»). Contextos MatchmakerInteractionWindow y
CharacterInteractionConfirmationWindow en la raíz, más MarriageInteractionWindow.

Mientras se elige: Matrilineal y Gran boda (Intro alterna; Matrilineal filtra la
lista), la indicación del juego y los candidatos («Ragnar, 18 años, Tu primo,
opinión +5, alianza posible»; fe, cultura, fuerza militar y habilidades con
Mayús+V; Intro elige). Con la pareja elegida: el matrimonio (hijos, casa,
consanguinidad con Mayús+V), los efectos, las opciones, la respuesta, el coste y
«Enviar propuesta: Ctrl+Intro». Los dos lados se cambian con Intro.

El botón «Enviar propuesta» está en el tipo vbox_arrangement_interaction_send_offer
de interaction_templates.gui (también lo usan los concubinatos): se cede allí
mientras una hoja o un evento tienen el foco. Apertura con latido, como la
interacción genérica.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import character_list_controls as controls
import list_text
import interaction_parts as parts
import main_tab_sheet
from gui_expr import YES, decimal, num, signed, size, whole, years
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import get, join

SPEC = campaign_sheets.spec('marriage')
SOURCE = 'game/gui/interaction_marriage.gui'
TEMPLATES = 'game/gui/interaction_templates.gui'
ROOT = 'marriage_interaction_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = parts.W
M = 'MatchmakerInteractionWindow'
INFO = 'MarriageInteractionWindow.GetMarriageInfo'
OFFER = f'{INFO}.GetBaseOffer'
PICKED = f'{M}.HasPickedCharacters'
SEND = f'[{M}.Send]'
LABEL = "Localize('send_marriage_proposal_button_name')"
LIST = f'{M}.GetCharacterList'
CHOOSING = f'Not({PICKED})'
BUILDING = f'{LIST}.IsBuildingList'
# 0.6.10: todos los filtros de la ventana (interaction_marriage.gui), primero los más usados para elegir pareja.
COUNT = join([num(size(f'{LIST}.GetList')), "' de '", num(f'{LIST}.GetTotalNumber'), "' personas'"])
FILTER_KEYS = ('religion_filter', 'culture_filter', 'alliance_filter', 'age_filter', 'age_diff_filter', 'adult_filter',
               'fertility_filter', 'health_filter', 'trait_filter', 'sexuality_filter', 'gender_filter', 'prestige_filter',
               'ruler_filter', 'dynasty_filter', 'claim_filter')


def opinion(character: str) -> str:
    """La opinión que muestra el retrato (Character.GetOpinionOf(GetPlayer)); el del jugador no la lleva."""
    return parts.optional(f'Not({character}.IsLocalPlayer)', join(["', opinión '", signed(f'{character}.GetOpinionOf(GetPlayer)')]))


def side(key: str, label: str, character: str, can_change: str, can_revert: str, change: str) -> Scalar:
    """«Tu lado: Énna, opinión +75. Intro: cambiar»; Intro cambia o restablece el personaje."""
    text = join([f"'{label}: '", parts.name(character), opinion(character),
                 parts.optional(f'Or({can_change}, {can_revert})', "'. Intro: cambiar'")])
    return Scalar(key, text, f'{character}.IsValid', action=Act(change, enabled=f'Or({can_change}, {can_revert})',
                                                                   said="'Elige de nuevo.'"))


def toggle(key: str, label: str, checked: str, action: str, available: str, enabled: str = "'(bool)yes'",
           reason: str = "''", detail: str = "''") -> Scalar:
    return Scalar(key, join([label, f"Select_CString({checked}, ', activado', ', desactivado')"]), available, detail,
                  action=Act(action, enabled=enabled, reason=reason,
                             said=join([f"Select_CString({checked}, 'Desactivado: ', 'Activado: ')", label])))


# --- candidatos: tres filas por personaje, siempre desplegadas (0.5.12) ---
# Fila 1: nombre, edad, relación, salud y opinión. Fila 2: habilidades y rasgos. Fila 3: fe, cultura, casa y alianza
# posible; sus aliados (nombre, fuerza militar, relación y opinión) van en Mayús+V. Intro elige y Alt+V abre la ficha
# desde cualquiera de las tres. Los rasgos y los aliados son listas: list_text.py las recorre solo para el enfocado.
ITEM = 'CharacterListItem'
TRAITS = f'{ITEM}.GetTraits'
ALLIES = f'{ITEM}.GetOtherCharacterItems'
TRAIT_PREFIX, ALLY_PREFIX = 'aac_mg_t', 'aac_mg_a'
CANDIDATE_ID = f'UIntToString({ITEM}.GetCharacter.GetID)'
TRAIT_OWNER = join([get('aac_generation'), "'/'", CANDIDATE_ID, "'/'", f'IntToString(GetDataModelSize({TRAITS}))'])
ALLY_OWNER = join([get('aac_generation'), "'/'", CANDIDATE_ID, "'/'", f'IntToString(GetDataModelSize({ALLIES}))'])
TRAIT_NAME = 'Trait.GetNameNoTooltipWithDefault(Character.Self)'
TRAIT_COLUMNS = (list_text.Column('names', TRAIT_NAME),
                 list_text.Column('details', join([TRAIT_NAME, "'. '", 'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)']),
                                  "'. '"))
# Dentro de cada aliado, Character es el aliado: el candidato solo se alcanza por CharacterListItem.
ALLY_COLUMNS = (list_text.Column('text', join([parts.name('Character'), "', fuerza militar '", 'Character.GetMilitaryStrengthText',
                                               parts.optional("Not(EqualTo_string(Character.GetRelationToString(GetPlayer), ''))",
                                                              join(["', '", 'Character.GetRelationToString(GetPlayer)'])),
                                               "', opinión '", signed('Character.GetOpinionOf(GetPlayer)')]), "'. '"),)
DETAIL_ON = f"GetVariableSystem.HasValue('{SPEC.prefix}detail', 'yes')"
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
CHOOSE = Act("CharacterListItem.OnClick('character')", enabled='CharacterListItem.IsSelectable',
             reason='CharacterListItem.GetUnselectableReason', said=join(["'Elegido: '", parts.name('Character')]))
ALLIANCE = f"Select_CString(GreaterThan_int32({size(ALLIES)}, '(int32)0'), 'alianza posible', '')"
# Salud en palabras del juego (HEALTH_STATE_LEVELS_VALUES: 0, 1, 3, 5, 7; la base es 5 = «Normal»). GetHealthInfo es un
# tooltip de varias líneas con las fuentes de salud (run del 20 de octubre): demasiado largo para la fila.
def _health_state() -> str:
    h = 'Character.GetHealth'
    result = "'excelente'"
    for limit, word in ((7, 'buena'), (5, 'normal'), (3, 'mala'), (1, 'a punto de morir'), (0, 'agonizando')):
        result = f"Select_CString(GreaterThan_CFixedPoint({h}, '(CFixedPoint){limit}'), {result}, '{word}')"
    return result


HEALTH_STATE = _health_state()
HEALTH_DETAIL = join(["'Salud '", decimal('Character.GetHealth'), "': '", 'Character.GetHealthInfo'])
LINE_ONE = join([parts.name('Character'), "', '", years('Character.GetAge'),
                 f"Select_CString(Character.HasRelationTo(GetPlayer), Concatenate(', ', Character.GetRelationToString(GetPlayer)), '')",
                 f"Select_CString(Character.IsDeadAndValid, '', Concatenate(', salud ', {HEALTH_STATE}))",
                 f"Select_CString(Character.IsLocalPlayer, '', Concatenate(', opinión ', {signed('Character.GetOpinionOf(GetPlayer)')}))"])
SKILLS = character_list.skills()
TRAITS_TEXT = join([SKILLS, "'. Rasgos: '", list_text.value(TRAIT_PREFIX, TRAIT_OWNER, 'names', "'ninguno'",
                                                          "'no se pudieron leer'")])
FAITH_CULTURE = join(["'Fe: '", 'Character.GetFaith.GetNameNoTooltip', "'. Cultura: '", 'Character.GetCulture.GetNameNoTooltip'])
HOUSE = join(["'. Casa: '", 'Character.GetHouse.GetBaseNameNoTooltip'])
ALLIES_DETAIL = join(["'Aliados posibles: '", list_text.value(ALLY_PREFIX, ALLY_OWNER, 'text', "'ninguno'", "'no se pudieron leer'")])
LINE_TWO = f"EqualTo_int32({INDEX}, '(int32)0')"
LINE_THREE = f"EqualTo_int32({INDEX}, '(int32)1')"
# Un hijo por línea; el texto de cada variante solo se evalúa con su condición (Select_CString no cortocircuita).
CANDIDATE_LINES = (
    Variant(f'And({LINE_TWO}, {list_text.settled(TRAIT_PREFIX, TRAIT_OWNER)})', TRAITS_TEXT,
            list_text.value(TRAIT_PREFIX, TRAIT_OWNER, 'details', "'Sin rasgos.'", "'No se pudieron leer los rasgos.'"), CHOOSE),
    Variant(f'And({LINE_THREE}, And(Character.HasDynasty, Or(Not({DETAIL_ON}), {list_text.settled(ALLY_PREFIX, ALLY_OWNER)})))',
            join([FAITH_CULTURE, HOUSE, parts.optional(f"GreaterThan_int32({size(ALLIES)}, '(int32)0')", "'. Alianza posible'")]),
            ALLIES_DETAIL, CHOOSE),
    Variant(f'And({LINE_THREE}, And(Not(Character.HasDynasty), Or(Not({DETAIL_ON}), {list_text.settled(ALLY_PREFIX, ALLY_OWNER)})))',
            join([FAITH_CULTURE, parts.optional(f"GreaterThan_int32({size(ALLIES)}, '(int32)0')", "'. Alianza posible'")]),
            ALLIES_DETAIL, CHOOSE),
)


def readers(sheet: Sheet) -> str:
    """Lectores de rasgos (fila 2 enfocada) y aliados (fila 3 enfocada con Mayús+V), dentro del padre desplegado."""
    def focused(line: int) -> str:
        return (f"And({sheet.live}, EqualTo_string({sheet.g('cursor')}, "
                f"Concatenate('candidates/', Concatenate({get(sheet.v('candidates_g'))}, '/{line}'))))")
    return (list_text.reader(TRAIT_PREFIX, TRAITS, TRAIT_OWNER, focused(0), TRAIT_COLUMNS, include='Trait.IsValid') + chr(10) +
            list_text.reader(ALLY_PREFIX, ALLIES, ALLY_OWNER, f'And({focused(1)}, {DETAIL_ON})', ALLY_COLUMNS))


CANDIDATES = NestedRows(
    'candidates', f'{M}.GetCharacterList.GetList', LINE_ONE, "GetNullCharacterDataModel('(int32)2')",
    detail=join([parts.optional("Not(EqualTo_string(Character.GetRelationToStringExtended(GetPlayer), ''))",
                      join(['Character.GetRelationToStringExtended(GetPlayer)', "'. '"])), HEALTH_DETAIL]), context=character_list.ROW_CONTEXT,
    child_context=character_list.ROW_CONTEXT, action=CHOOSE, child_variants=CANDIDATE_LINES, numbered=False,
    available=f'And({CHOOSING}, Not({BUILDING}))', inspect=("GetVariableSystem.Set('aac_mg_inspecting', 'yes')",),
    unfolded=readers)
PROMPT = Scalar('prompt', 'MarriageInteractionWindow.GetPrompt',
                f"And(Not({PICKED}), Not(EqualTo_string(MarriageInteractionWindow.GetPrompt, '')))")
MATRILINEAL_DESC = f'{INFO}.GetMatrilinealDesc'
NO_MATRILINEAL = f"EqualTo_string({MATRILINEAL_DESC}, '')"
DIFFERENT_SEX = f'Not({OFFER}.IsSameSex)'
# Remitente y receptor (retratos pequeños de las esquinas): solo si no son ya el personaje de su lado.
SENDER = f'{W}.GetPuppetOrActor'
RECIPIENT = f'{W}.GetRecipient'
ACTOR = f'{M}.GetActorToMatch'
SPOUSE = f'{M}.GetRecipientToMatch'
TRAIT = 'MatchmakerTraitInfo'
ALLIANCE_TEXT = join([parts.name('Character'), "', '", whole('GuiMilitaryStrength.GetTargetTotal'), "' '",
                      'GuiMilitaryStrength.GetRatioName'])


# MARRIAGE_IMPACT_ON_HOUSE_RELATION con Localize falla dentro de la hoja (run del 20 de octubre: «La relación de casa - mejorará
# un ().» y error de localización). Se monta con sus funciones. El juego da el cambio con el formato |=+^%: se acepta tanto
# 0,10 como 10 (por encima de 1 se toma como porcentaje ya hecho).
CHANGE = f'{INFO}.GetHouseRelationChange'
PERCENT = (f"Select_CString(GreaterThan_CFixedPoint({CHANGE}, '(CFixedPoint)1'), {whole(CHANGE)}, "
           f"{whole(f"Multiply_CFixedPoint({CHANGE}, '(CFixedPoint)100')")})")
HOUSE_RELATION = join(["'La relación de casa '", f'{INFO}.GetSecondaryActorHouse.GetName', "'-'",
                       f'{INFO}.GetSecondaryRecipientHouse.GetName', "' mejorará un +'", PERCENT, "'% ('",
                       f'{INFO}.GetNewHouseRelationLevel.GetName', "')'"])


def corner(key: str, label: str, character: str, side_character: str) -> Scalar:
    """«Remitente: Harold» / «Receptor: Bjorn, opinión +15» (INTERACTION_SENDER, INTERACTION_RECIPIENT)."""
    return Scalar(key, join([f"'{label}: '", parts.name(character), opinion(character)]),
                  f'And({character}.IsValid, Not(ObjectsEqual({character}.Self, {side_character})))', lazy=True)


def prestige(key: str, character: str, value: str, description: str) -> Scalar:
    """«Tú consigues: +50 de prestigio»; Mayús+V: el desglose (MARRIAGE_PRESTIGE_TOOLTIP_OUR y _THEIR)."""
    return Scalar(key, parts.prestige(character, value), f'And({PICKED}, {character}.IsValid)', detail=description, lazy=True)


def child(key: str, text: str, shown: str, detail: str = "''") -> Scalar:
    return Scalar(key, text, f'And({PICKED}, {shown})', detail, lazy=True)


CATEGORIES = (
    Category('marriage', f'{W}.GetSendName', (
        parts.heading(),
        corner('sender', 'Remitente', SENDER, ACTOR),
        corner('recipient', 'Receptor', RECIPIENT, SPOUSE),
        side('ours', 'Tu lado', f'{M}.GetActorToMatch', f'{M}.CanChangeActorCharacter', f'{M}.CanRevertActorCharacter',
             f'{M}.OnChangeOrRevertActorCharacter'),
        side('theirs', 'Otro lado', f'{M}.GetRecipientToMatch', f'{M}.CanChangeRecipientCharacter',
             f'{M}.CanRevertRecipientCharacter', f'{M}.OnChangeOrRevertRecipientCharacter'),
        # Prestigio que gana cada lado (esquinas inferiores de la ilustración).
        prestige('prestige_ours', ACTOR, f'{OFFER}.GetActorPrestige', f'{OFFER}.GetActorPrestigeDesc'),
        prestige('prestige_theirs', SPOUSE, f'{OFFER}.GetRecipientPrestige', f'{OFFER}.GetRecipientPrestigeDesc'),
        toggle('matrilineal', "Localize('MARRIAGE_MATRILINEAL_TOGGLE')", f'{INFO}.IsMatrilineal', f'{INFO}.ToggleMatrilineal',
               f'Not({PICKED})', detail="Localize('MARRIAGE_MATRILINEAL_TOGGLE_TOOLTIP')"),
        # MARRIAGE_GRAND_WEDDING_TOGGLE lleva un icono con contexto: se dice su nombre.
        toggle('grand_wedding', "'Gran boda'", f'{INFO}.IsGrandWeddingPromise', f'{INFO}.ToggleGrandWeddingPromise',
               f"And(Not({PICKED}), And(HasDlcFeature('advanced_activities'), HasDlcFeature('tours_and_tournaments')))",
               enabled=f'{INFO}.IsGrandWeddingPromiseValid', reason=f'{INFO}.GetGrandWeddingPromiseDesc',
               detail=f'{INFO}.GetGrandWeddingPromiseDesc'),
        PROMPT,
        Scalar('loading', "'Cargando candidatos.'", f'And({CHOOSING}, {BUILDING})'),
        CANDIDATES,
        Scalar('candidate_count', COUNT, f'And({CHOOSING}, Not({BUILDING}))'),
        Scalar('info', f'{INFO}.GetMarriageOrBetrothal', PICKED),
        # vbox_marriage_interaction_marriage_details, en el orden de la ventana.
        child('children_house', f'{OFFER}.GetChildrensHouse', f'And({NO_MATRILINEAL}, {DIFFERENT_SEX})'),
        child('matrilineal_desc', MATRILINEAL_DESC, f'And(Not({NO_MATRILINEAL}), {DIFFERENT_SEX})'),
        child('children_chance', f'{OFFER}.GetChanceOfChildrenDesc', YES, f'{OFFER}.GetChanceOfChildrenTooltip'),
        child('inbreeding', f'{OFFER}.GetInbreedingDesc', f'{OFFER}.HasInbreedingRisk'),
        child('traits_header', "Localize('INHERITABLE_TRAITS')", f'And({DIFFERENT_SEX}, {OFFER}.HasInheritableTraits)'),
        Rows('traits', f'{OFFER}.GetInheritableTraitItems',
             join(['Trait.GetNameNoTooltipWithDefault(Character.Self)',
                   parts.optional(f'And({TRAIT}.IsGuaranteed, Not({TRAIT}.CanUpgrade))', "', garantizado'"),
                   parts.optional(f'{TRAIT}.CanUpgrade', "', puede mejorar'")]),
             f'{TRAIT}.GetInheritanceInfo', context=(f'{TRAIT}.GetTrait', f'{TRAIT}.GetCharacter'),
             available=f'And({PICKED}, And({DIFFERENT_SEX}, {OFFER}.HasInheritableTraits))'),
        child('no_traits', "Localize('NO_INHERITABLE_TRAITS')", f'And({DIFFERENT_SEX}, Not({OFFER}.HasInheritableTraits))'),
        child('alliances_header', "'Alianzas'", f'{INFO}.HasAlliances'),
        Rows('alliances', f'{INFO}.GetAllianceItems', ALLIANCE_TEXT, context=('AllianceInfo.GetCharacter', 'AllianceInfo.GetMilitaryInfo'),
             person=True, available=f'And({PICKED}, {INFO}.HasAlliances)'),
        child('no_alliances', "Localize('MATCH_OFFER_NO_ALLIANCES')", f'Not({INFO}.HasAlliances)'),
        Scalar('house_relation', HOUSE_RELATION, f'And({PICKED}, {INFO}.HasHouseRelationChange)', lazy=True),
        # Sin pestañas de efectos: la ventana muestra vbox_character_interaction_effects_contents.
        *(s for s in parts.effects(PICKED) if s.key != 'effects_tab'),
        parts.options(PICKED),
        parts.answer(),
        parts.cost(),
        parts.send(LABEL, PICKED),
    ), empty="Localize('NO_CHARACTERS_TO_SELECT')"),
    Category('filters', "'Ordenar y filtrar'", (
        Scalar('filter_heading', "'Ordenar y filtrar candidatos. Intro en un filtro: ver sus opciones. Inicio y Fin saltan. X restablece.'"),
        Scalar('filter_count', f"Select_CString({BUILDING}, 'Cargando candidatos.', {COUNT})"),
        *controls.sorting(LIST),
        *controls.filters(LIST, FILTER_KEYS, SPEC.prefix),
        controls.reset_filters(LIST),
    ), available=CHOOSING, edges=True, reset=controls.reset_key(LIST)),
)
PICKED_JUMP = (f"Select_CString({PICKED}, 'elegido', 'eligiendo')", "'heading'", "'marriage'")
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_marriage_sheet',
    identity=join([f'{W}.GetSendName', "'/'", f'UIntToString({W}.GetRecipient.GetID)']),
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, confirm=(parts.send_act(f'{M}.Send'),),
    jumps=(PICKED_JUMP,), confirm_ready=(PICKED, "'Elige antes con quién.'"))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), 'aac_mg_inspecting', controls.open_variable(SPEC.prefix), *list_text.names(TRAIT_PREFIX, TRAIT_COLUMNS),
                                 *list_text.names(ALLY_PREFIX, ALLY_COLUMNS))
MARKERS = ('datacontext = "[MarriageInteractionWindow.GetBaseWindow]"',
           'datacontext = "[MatchmakerInteractionWindow.GetCharacterInteractionConfirmationWindow]"',
           'vbox_arrangement_interaction_send_offer = {', 'onclick = "[MarriageInfo.ToggleMatrilineal]"',
           'onclick = "[MarriageInfo.ToggleGrandWeddingPromise]"', 'widget_character_list_item = {',
           'datacontext = "[MatchmakerInteractionWindow.GetCharacterList]"', 'vbox_character_interaction_effects_contents = {}')
TEMPLATE_MARKERS = ('type vbox_arrangement_interaction_send_offer = ', f'onclick = "{SEND}"',
                    f'enabled = "[{W}.CanSend]"')


def adapt_window(source: str, session: str) -> str:
    tree = parse(source)
    # Durante la evaluación, Escape pertenece a la ficha lateral.
    close = [b for b in tree.descendants() if b.get('onclick') == f'[{M}.Close]']
    if len(close) != 1:
        raise ValueError('Cierre nativo de matrimonio no reconocido.')
    extra = [(close[0].closing, close[0].closing,
              f'\n enabled = "[Not(And({SPEC.character_inspection}, {campaign_sheets.spec("character").raw}))]"\n')]
    for state in tree.descendants():
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            extra.append((state.closing, state.closing,
                          '\n on_start = "[GetVariableSystem.Set(\'aac_mg_inspecting\', \'\')]"\n'
                          f' on_start = "[GetVariableSystem.Set(\'{controls.open_variable(SPEC.prefix)}\', \'\')]"\n'))
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session, extra)


def adapt_templates(source: str) -> str:
    """Cede «Enviar propuesta» (button_primary: Intro y Alt+C) mientras una hoja o un evento tienen el foco."""
    for marker in TEMPLATE_MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {TEMPLATES} no reconocida: {marker}')
    controls = [b for b in parse(source).descendants() if b.kind == 'button_primary'
                and any(p.key == 'onclick' and p.value == SEND for p in b.properties)]
    if len(controls) != 1:
        raise ValueError('Botón «Enviar propuesta» no reconocido.')
    edit = Sheet.guard_enabled(controls[0], SHEET.ceded_guard(), SEND)
    if isinstance(edit, str):
        raise ValueError('Botón «Enviar propuesta» sin habilitación nativa.')
    return apply_edits(source, [edit])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    hud, windows = main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True)
    templates = adapt_templates((game / TEMPLATES).read_text(encoding='utf-8-sig'))
    return hud, {**windows, TEMPLATES.removeprefix('game/'): templates}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (elegir candidato, alternar, cambiar un lado)',
                                              'filters': 'Re/Av Pág: Filtros de matrimonio; Intro selecciona fe, cultura o alianza',
                                              'sort': 'Intro: invertir orden u ordenar por Diplomacia, Marcial, Administración, Intriga, Aprendizaje',
                                              'character': 'Alt+V: abrir ficha del candidato; Escape: volver a la misma fila',
                                              'confirm': 'Ctrl+Intro (enviar propuesta; el botón nativo cede Intro)',
                                              'close': 'Escape (nativo)'})
