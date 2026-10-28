"""Pestaña Súbditos de Mi señorío (F2, Ctrl+2), 0.6.15: docs/sucesion-subditos-mi-senorio-0.6.15.md.

Orden de la ventana nativa (vbox_my_realm_subjects_top y vbox_my_realm_subjects_body): opinión media de los vasallos, temor,
límite de vasallos y vasallos por postura; después tres listas (vasallos poderosos, tributarios y vasallos) de tarjetas
(widget_vassal_list_item de shared/lists.gui). Una categoría por bloque.

Cada súbdito se lee en **tres líneas** siempre desplegadas (decisión del jugador, 24 de octubre de 2026), como los cortesanos:

1. nombre, relación, postura, obediencia, opinión e iconos del retrato, directiva vigente;
2. señorío: título principal, tamaño, y lo que te paga (oro, levas, piedad, rebaño, trueque);
3. contrato: su grupo, las obligaciones feudales, la posición y el riesgo de dejar de pagar de un tributario, la lealtad del
   título y la circunscripción fiscal de un clan.

Intro abre la ficha desde cualquier línea y Mayús+Intro su menú. **Ctrl+Intro** hace la acción de la línea: dar directiva
(línea 1), liberar a un tributario (línea 2) o modificar su contrato (línea 3), siempre con la interacción del juego, que
abre sus hojas. Mayús+V lee los tooltips del juego de cada línea.

El contexto de cada fila repite los tres datacontext de la ventana: CharacterListItem.GetCharacter, MyRealmWindow.GetVassalInfo y
MyRealmWindowVassalItem.GetContract. Cada línea lee solo datos que existen en todos los súbditos; los que no (la lealtad del título
de un súbdito sin ella, las obligaciones de un contrato que no es feudal) van en variantes de línea que cuelgan de su condición
(NestedRows.child_lazy). La lista de vasallos se construye tarde (CharacterSelectionList.IsBuildingList).

Los dos desplegables de filtro (gobierno y postura) solo tienen onselectionchanged: no hay función de datos que elija una opción
(a diferencia de los CharacterListFilter), así que la hoja no los cambia; avisa del filtro de gobierno activo (el de postura no
muestra ningún texto en la ventana y GetActiveVassalStanceFilter no figura en ningún .gui).
"""
from __future__ import annotations

import character_list
import courtier_item as card
from gui_expr import YES, ZERO, decimal, has_items, num, plus, size, whole
from sheet_engine import Act, Category, NestedRows, Scalar, Variant
from shortcut_diagnostics import join

P = 'MyRealmWindow.GetCharacter'
TAB = 'subjects'
ITEM = 'MyRealmWindowVassalItem'
CONTRACT = 'SubjectContract'
GROUP = f'{CONTRACT}.GetContractGroup'
CONTEXTS = (character_list.ROW_CONTEXT, 'MyRealmWindow.GetVassalInfo( Character.Self )', f'{ITEM}.GetContract')
NONE_FIXED = "'(CFixedPoint)0'"
DIRECTIVE = 'give_vassal_directive_interaction'
RELEASE = 'release_tributary_interaction'
CONTRACTS = ('liege_modify_vassal_contract_interaction', 'admin_liege_modify_vassal_contract_interaction',
             'nomad_liege_modify_vassal_contract_interaction', 'suzerain_modify_tributary_contract_interaction')
TRIBUTARY = 'Character.HasSuzerain'
FEUDAL = f"{GROUP}.IsType('feudal_vassal')"
CLAN = f"{GROUP}.IsType('clan_vassal')"
ALLEGIANCE = f'{CONTRACT}.GetTitleAllegiance.IsValid'
OWN_VASSAL = 'Character.GetLiege.IsLocalPlayer'
text = card.text


def when(condition: str, *parts: str) -> str:
    return card.when(condition, *parts)


def shown(interaction: str) -> str:
    return f"Character.IsPlayerInteractionShown('{interaction}')"


def valid(interaction: str) -> str:
    return f"Character.IsPlayerInteractionValid('{interaction}')"


def tooltip(interaction: str) -> str:
    return f"Character.GetPlayerInteractionTooltip('{interaction}')"


def any_valid(interactions: tuple[str, ...]) -> str:
    result = valid(interactions[-1])
    for interaction in reversed(interactions[:-1]):
        result = f'Or({valid(interaction)}, {result})'
    return result


# --- línea 1: nombre, relación, postura, obediencia y retrato ---
RELATION = 'Character.GetRelationToString(GetPlayer)'
OBEDIENT = 'And(Character.HasOverlord, And(Character.UsesObedience, Character.IsObedientTo(Character.GetOverlord)))'
DISOBEDIENT = 'And(Character.HasOverlord, And(Character.UsesObedience, Not(Character.IsObedientTo(Character.GetOverlord))))'
# Todos los de una lista lo son por definición: se calla lo que repite el título de la categoría.
LISTED = ('vasallo poderoso', 'tributario', 'con tierras')
DIRECTIVE_TEXT = when(shown(DIRECTIVE), text('. Directiva: '), "Character.Custom('vassal_directive_text_and_icon')")
DIRECTIVE_HINT = when(valid(DIRECTIVE), text('. Ctrl+Intro: dar directiva'))
GIVE_DIRECTIVE = Act(f"Character.OpenPlayerInteraction('{DIRECTIVE}')", valid(DIRECTIVE),
                     f"Select_CString({shown(DIRECTIVE)}, {tooltip(DIRECTIVE)}, 'No puedes dar directivas a este súbdito')", reread=False)
STANCE = 'Character.GetVassalStance.GetNameNoTooltip'


def line_one(model: str, vassal: bool) -> str:
    """Los vasallos dicen su postura y su directiva; los tributarios no tienen ninguna de las dos (no se consultan)."""
    parts = ['Character.GetUINameNoTooltip', when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION)]
    if vassal:
        parts.append(when('Character.IsVassalOf(GetPlayer)', text(', postura '), STANCE))
    parts += [f"Select_CString({OBEDIENT}, ', obediente', Select_CString({DISOBEDIENT}, ', desobediente', ''))",
              *card.portrait(skip=LISTED), text('. '), card.line_two()]
    if vassal:
        parts += [DIRECTIVE_TEXT, DIRECTIVE_HINT]
    parts += [text('. '), plus(), text(' de '), num(size(model))]
    return join(parts)


def detail_one(vassal: bool) -> str:
    parts = card.portrait_detail() + [text('. '), card.detail_two()]
    if vassal:
        parts += [when('Character.IsVassalOf(GetPlayer)', text('. Postura: '), STANCE, text('. '), 'Character.GetVassalStance.GetDescription'),
                  when(shown(DIRECTIVE), text('. '), "Character.Custom('vassal_directive_text')", text('. '), tooltip(DIRECTIVE))]
    return join(parts)


# --- línea 2: señorío y lo que te paga ---
BARON = "EqualTo_int32(Character.GetPrimaryTitle.GetTierFrame, '(int32)2')"
RATIO = f"GreaterThan_CFixedPoint({ITEM}.GetContract.{{}}, {NONE_FIXED})"
PAYMENTS = (('Oro', f'Or({FEUDAL}, {RATIO.format("GetTaxRatioForLiege")})', decimal(f'{ITEM}.GetCachedTax')),
            ('Levas', RATIO.format('GetLevyRatioForLiege'), f'{ITEM}.GetCachedLeviesFormatted'),
            ('Piedad', RATIO.format('GetPietyRatioForLiege'), decimal(f'{ITEM}.GetCachedPiety')),
            ('Rebaño', RATIO.format('GetHerdRatioForLiege'), decimal(f'{ITEM}.GetCachedHerd')),
            ('Trueque', RATIO.format('GetBarterGoodsRatioForLiege'), decimal(f'{ITEM}.GetCachedBarterGoods')))
NOT_RIGHTFUL = f'And({OWN_VASSAL}, Not({CONTRACT}.IsRightfulLiege))'
NOT_RIGHTFUL_TEXT = 'Se reducen las levas y los impuestos porque no eres su señor de iure'
RELEASE_HINT = when(f'And({TRIBUTARY}, {valid(RELEASE)})', text('. Ctrl+Intro: liberar tributario'))


def line_two() -> str:
    parts = [text('Señorío: '), 'Character.GetPrimaryTitle.GetNameNoTooltip',
             when(f'Not({BARON})', text('. Tamaño del señorío: '), num('Character.RealmSize'), text(' condados'))]
    parts += [when(condition, text(f'. {label} '), value) for label, condition, value in PAYMENTS]
    parts += [when(NOT_RIGHTFUL, text('. ' + NOT_RIGHTFUL_TEXT)), RELEASE_HINT]
    return join(parts)


def detail_two() -> str:
    """REALM_WINDOW_SIZE_TT rearmado (Localize pierde el contexto de Character) y el aviso de señor no legítimo."""
    return join([when(f'Not({BARON})', text('Tamaño del señorío: '), num('Character.RealmSize'), text(' condados. Condados en su dominio: '),
                      num('Character.NumberOfDirectlyHeldCounties'), text('. Condados en señoríos vasallos: '),
                      num('Subtract_int32(Character.RealmSize, Character.NumberOfDirectlyHeldCounties)')),
                 when(NOT_RIGHTFUL, text('. ' + NOT_RIGHTFUL_TEXT)),
                 when(f'And({TRIBUTARY}, {shown(RELEASE)})', text('. '), tooltip(RELEASE))])


# --- línea 3: contrato ---
STANDING = f'GreaterThanOrEqualTo_CFixedPoint({CONTRACT}.GetSubjectStanding, {NONE_FIXED})'
LEVELS = join([text('. Impuestos: '), f"{CONTRACT}.GetShortObligationLevelNameWithHighlightFor('feudal_government_taxes')",
               text(', levas: '), f"{CONTRACT}.GetShortObligationLevelNameWithHighlightFor('feudal_government_levies')"])
MODIFY_HINT = when(any_valid(CONTRACTS), text('. Ctrl+Intro: modificar el contrato'))
TAX_SLOT = when(CLAN, text('. Circunscripción fiscal: '), "Select_CString(Character.IsAssignedAsTaxpayer, 'asignada', 'sin asignar')",
                text(' (su ventana aún no tiene lectura)'))
LOYAL_TITLE = join([text('. Es leal al título '), f'{CONTRACT}.GetTitleAllegiance.GetNameNoTooltip', text(' en vez de a ti')])
STANDING_TEXT = join([when(STANDING, text('. '), "Character.Custom('SubjectStanding')", text(' actual: '),
                           whole(f'{CONTRACT}.GetSubjectStanding')),
                      text('. Probabilidad de cese de pago de tributo: '), f'{CONTRACT}.GetCeasePayingTributeChanceLabel'])
STANDING_DETAIL = join([when(STANDING, text('. '), "Character.Custom('SubjectStandingLoss')"),
                        text('. '), f'{CONTRACT}.GetCeasePayingTributeChanceDesc'])
ALLEGIANCE_DETAIL = join([text('. '), f'{CONTRACT}.GetTitleAllegiance.GetNameNoTooltip', text(': '), 'Character.GetShortUINameNoTooltip',
                          text(' es leal a ese título en vez de a ti')])


def contract_variants() -> tuple[Variant, ...]:
    """Cinco formas de la línea 3: tributario, y vasallo feudal o no con y sin lealtad de título."""
    base = join([text('Contrato: '), f'{GROUP}.GetName'])
    line = card.LINE_THREE
    result = [Variant(f'And({line}, {TRIBUTARY})', join([base, STANDING_TEXT, MODIFY_HINT]), STANDING_DETAIL,
                      person=True)]
    for feudal in (True, False):
        for loyal in (True, False):
            condition = f'And({line}, And(Not({TRIBUTARY}), And({FEUDAL if feudal else f"Not({FEUDAL})"}, '
            condition += (ALLEGIANCE if loyal else f'Not({ALLEGIANCE})') + ')))'
            parts = [base] + ([LEVELS] if feudal else [TAX_SLOT]) + ([LOYAL_TITLE] if loyal else []) + [MODIFY_HINT]
            detail = ALLEGIANCE_DETAIL if loyal else "''"
            result.append(Variant(condition, join(parts), detail, person=True))
    return tuple(result)


def modify_contract() -> tuple[Act, ...]:
    """Ctrl+Intro en la línea 3: la primera interacción de contrato que el juego da por válida; en la 2, liberar al tributario."""
    line_three = card.LINE_THREE
    acts = [Act(f"Character.OpenPlayerInteraction('{name}')", f'And({line_three}, {valid(name)})',
                f"Select_CString({line_three}, 'No puedes modificar su contrato ahora', '')" if n == 0 else "''", reread=False)
            for n, name in enumerate(CONTRACTS)]
    acts.append(Act(f"Character.OpenPlayerInteraction('{RELEASE}')", f'And({card.LINE_TWO}, And({TRIBUTARY}, {valid(RELEASE)}))',
                    reread=False))
    return tuple(acts)


def vassals(key: str, model: str, vassal: bool) -> NestedRows:
    return NestedRows(key, f'{model}.GetList', line_one(f'{model}.GetList', vassal), card.LINES, detail=detail_one(vassal),
                      context=CONTEXTS, child_context=character_list.ROW_CONTEXT, person=True,
                      ctrl=(GIVE_DIRECTIVE,) if vassal else (),
                      child_ctrl=modify_contract(), child_variants=(
                          Variant(card.LINE_TWO, line_two(), detail_two(), person=True), *contract_variants()),
                      numbered=False, child_lazy=True)


# --- cabecera: opinión, temor, límite y posturas ---
VASSAL_COUNT = f'GreaterThan_int32(MyRealmWindow.GetVassalCount, {ZERO})'
OPINION = Scalar('vassal_opinion', join([text('Opinión de vasallos: '), 'IntToString(MyRealmWindow.GetVassalOpinion)']), YES,
                 join([text('Esta es la suma de las opiniones que afectarán a todos tus vasallos. Si el valor es bajo, es probable que '
                            'tengas muchas facciones en tu contra. Fuentes: '), 'MyRealmWindow.GetVassalOpinionBreakdown']))
DREAD = Scalar('dread', join([text('Temor: '), whole('GetPlayer.GetDread')]), YES, 'GetPlayer.GetDreadBreakdown')
OVER_LIMIT = f'GreaterThan_int32({P}.GetNumVassalsTowardsLimit, {P}.GetVassalLimit)'
LIMIT = Scalar('vassal_limit', join([text('Límite de vasallaje: '), num(f'{P}.GetNumVassalsTowardsLimit'), text(' de '),
                                     num(f'{P}.GetVassalLimit'), f"Select_CString({OVER_LIMIT}, '. Superado', '')"]), YES,
               f'{P}.GetVassalLimitTooltip')
NO_SUBJECTS = Scalar('no_subjects', text('No tienes súbditos'), f'EqualTo_int32(MyRealmWindow.GetVassalCount, {ZERO})')
STANCES_HEADER = Scalar('stances_header', text('Posturas vasallas'), VASSAL_COUNT)
HAS_STANCE = f'NotEqualTo_int32(MyRealmWindow.GetNumVassalsWithStance(VassalStance.Self), {ZERO})'
STANCE_COUNT = num('MyRealmWindow.GetNumVassalsWithStance(VassalStance.Self)')
STANCES = NestedRows(
    'stances', 'GetAllVassalStances', join(['VassalStance.GetNameNoTooltip', text(': '), STANCE_COUNT]), None,
    detail=join([text('Opinión de '), 'VassalStance.GetNameNoTooltip', text(': '), whole(f'VassalStance.GetModifierValueFor({P})'),
                 text('. Vasallos con la postura '), 'VassalStance.GetNameNoTooltip', text(': '), STANCE_COUNT, text('. Fuentes: '),
                 f'VassalStance.GetModifierDescriptionFor({P})']),
    visible=HAS_STANCE, available=VASSAL_COUNT, numbered=False, lazy=True)
GOVERNMENT_FILTER = Scalar('filter_government', join([text('Filtrando por gobierno: '), 'MyRealmWindow.GetActiveGovernmentTypeFilter.GetVassalsLabel',
                                                      text('. La hoja no puede cambiar el filtro')]),
                           'MyRealmWindow.HasActiveGovernmentTypeFilter', lazy=True)


def listed(key: str, label: str, getter: str, vassal: bool) -> Category:
    model = f'MyRealmWindow.{getter}'
    ready = f'And(Not({model}.IsBuildingList), {has_items(model + ".GetList")})'
    return Category(f'subjects_{key}', join([text(label + ': '), num(size(model + '.GetList'))]), (vassals(key, model, vassal),), ready,
                    empty=text('Sin súbditos.'), tab=TAB)


CATEGORIES = (
    Category('subjects_overview', text('Súbditos'), (NO_SUBJECTS, OPINION, DREAD, LIMIT, STANCES_HEADER, STANCES, GOVERNMENT_FILTER),
                empty=text('Sin súbditos.'), tab=TAB),
    listed('powerful', 'Vasallos poderosos', 'GetPowerfulVassals', True),
    listed('tributaries', 'Tributarios', 'GetTributaries', False),
    listed('regular', 'Vasallos', 'GetRegularVassals', True),
)
VARIABLES = ()
