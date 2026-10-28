"""Pestaña Sucesión de Mi señorío (F2, Ctrl+4), 0.6.15: docs/sucesion-subditos-mi-senorio-0.6.15.md.

Orden de la ventana nativa (vbox_my_realm_succession_body_top y vbox_my_realm_succession_body): el heredero jugable con
quién lo prefiere y el botón de designar, los títulos que se heredan, los que se pierden y las excepciones, la línea de
sucesión y, con un gobernante nómada, el kurultái (que sustituye al contenido normal). Una categoría por bloque.

El heredero, el titular de un título y el heredero de una excepción pueden ser nulos: sus datos se leen dentro de un
datacontext que solo existe con ellos (HasHeir, Character.IsValid, Title.GetHeir.IsValid), nunca en un texto suelto
(Select_CString no cortocircuita y un nulo puede cerrar el juego).

Designar heredero (MyRealmWindow.CanDesignateHeir) solo se anuncia: window_succession_designate_heir.gui tiene un
botón primario que hereda Intro y se habilita con DesignateHeirWindow.CanDesignate; F2 no cede el foco ante ventanas sin
hoja y una segunda pulsación podría designar a alguien sin que el jugador lo sepa (como el presupuesto del tesoro).
"""
from __future__ import annotations

import courtier_item as card
from gui_expr import ONE, has_items, num, years
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Variant
from shortcut_diagnostics import join

PLAYER = 'MyRealmWindow.GetCharacter'
HEIR = f'{PLAYER}.GetPlayerHeir'
HAS_HEIR = 'MyRealmWindow.HasHeir'
KURULTAI = 'MyRealmWindow.GetKurultaiSuccession'
KURULTAI_ON = f'{KURULTAI}.IsValid'
NORMAL = f'Not({KURULTAI_ON})'
ADVENTURER = 'IsLandlessAdventurer(GetPlayer)'
LAW_NAME = "GetPlayer.GetActiveLawInGroupWithFlag('succession_order_laws').GetName"
STANCES = f'{PLAYER}.GetVassalStancesThatPrefer(Character.Self)'
PREFERS = f'And(Not({ADVENTURER}), Not(StringIsEmpty({STANCES})))'
OPEN_TITLE = Act('DefaultOnCoatOfArmsClick(Title.GetID)', reread=False)
TITLE_TOOLTIP = 'Title.GetCOADefaultTooltip'
TAB = 'succession'


def text(literal: str) -> str:
    return card.text(literal)


def after(value: str) -> str:
    """«. valor» si no está vacío."""
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('. ', {value}))"


# --- Heredero ---
NO_HEIR = Scalar('no_heir', text('No tienes heredero. La partida terminará cuando mueras'), f'And(Not({HAS_HEIR}), {NORMAL})')
HEIR_INTRO = Scalar('heir_intro', text('Al morir, pasarás a controlar a tu heredero jugable'), f'And({HAS_HEIR}, {NORMAL})')
RELATION = 'Character.GetRelationToString(GetPlayer)'


def heir_card(lead: str, preferred: str = 'Preferida') -> str:
    """«Heredero jugable: Brian, 20 años, Tu hijo, opinión +40»: el nombre, la edad, la relación y el retrato."""
    return join([lead, 'Character.GetUINameNoTooltip', text(', '), years('Character.GetAge'), card.dead(),
                 card.when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION),
                 *card.portrait(skip=('heredero jugable',)),
                 card.when(PREFERS, text(f'. {preferred} por '), STANCES)])


# El detalle del heredero: la relación y la opinión completas, los iconos del retrato y quién lo prefiere.
HEIR_DETAIL = join([*card.portrait_detail(), card.when(PREFERS, text('. Preferida por '), STANCES)])
HEIR_ROW = Scalar('heir', heir_card("'Heredero jugable: '"), f'And({HAS_HEIR}, {NORMAL})', HEIR_DETAIL, person='Character',
                  context=HEIR, lazy=True)
# MY_REALM_WINDOW_NOT_PRIMARY_HEIR: la condición exacta de la ventana (línea 2537), sin el aviso para gobiernos de mérito
# ni vasallos (heredan lo que sea), y el nombre leído dentro del heredero.
NOT_PRIMARY_ON = (f"And(And(Not(GetPlayer.GetGovernment.HasRule('merit')), Not(GetPlayer.IsIndependentRuler)), "
                  f"And({HAS_HEIR}, Not(ObjectsEqual({HEIR}, {PLAYER}.GetPrimaryTitle.GetHeir.Self))))")
NOT_PRIMARY = Scalar('not_primary', join(['Character.GetShortUINameNoTooltip', text(' no es tu heredero principal')]),
                     f'And({NORMAL}, {NOT_PRIMARY_ON})', context=HEIR, lazy=True)
# El mismo bloque para el kurultái: «Tu sucesor preferido» y la advertencia del caos, con el tooltip del estado.
KURULTAI_HEIR = Scalar('kurultai_heir', heir_card("'Tu sucesor preferido: '", 'Preferido'), f'And({KURULTAI_ON}, {HAS_HEIR})', HEIR_DETAIL,
                       person='Character', context=HEIR, lazy=True)
DESIGNATE = Scalar('designate', join([text('Nombrar heredero'), f"Select_CString(MyRealmWindow.CanDesignateHeir, "
                                      f"'. Se puede, pero su ventana aún no tiene lectura y la hoja no la abre', '. No disponible')"]),
                   f'Or({NORMAL}, {HAS_HEIR})', join([text('Cambiar heredero designado. '), 'MyRealmWindow.GetDesignateTooltip']))

# --- Kurultái (nómadas): estado, votos y electores ---
STABLE = f'{KURULTAI}.IsStable'
KURULTAI_STATUS = Scalar(
    'kurultai_status', "Select_CString(KurultaiSuccession.IsStable, 'Sucesión estable', 'Sucesión caótica')", KURULTAI_ON,
    join(["Select_CString(KurultaiSuccession.IsStable, Localize('MY_REALM_WINDOW_KURULTAI_STABLE_TOOLTIP_HEADER'), "
          "Localize('MY_REALM_WINDOW_KURULTAI_CHAOTIC_TOOLTIP_HEADER'))", "'. '", 'KurultaiSuccession.GetStatusTooltip', "'. '",
          "Select_CString(KurultaiSuccession.IsStable, Localize('MY_REALM_WINDOW_KURULTAI_STABLE_TOOLTIP_FOOTER'), "
          "Localize('MY_REALM_WINDOW_KURULTAI_CHAOTIC_TOOLTIP_FOOTER'))"]),
    context=KURULTAI, lazy=True)
KURULTAI_CHAOS = Scalar('kurultai_chaos', text('¡Sucederá una consecuencia al azar!'), f'And({KURULTAI_ON}, Not({STABLE}))')
KURULTAI_VOTES = Scalar(
    'kurultai_votes', join([text('Aprobación de sucesión de kurultái: '), num('KurultaiSuccession.GetObedientCount'),
                            text(' aprueban, '), num('KurultaiSuccession.GetDisobedientCount'), text(' se oponen, de '),
                            num('KurultaiSuccession.GetVoteCount')]),
    f'And({KURULTAI_ON}, GreaterThan_int32({KURULTAI}.GetVoteCount, \'(int32)0\'))',
    text('Los personajes obedientes aceptarán al sucesor que elijas.'), context=KURULTAI, lazy=True)
ELECTORS_ON = f'And({KURULTAI_ON}, {has_items(KURULTAI + ".GetElectors")})'
ELECTORS_HEADER = Scalar('electors_header', text('El kurultái y otra gente que tengan impacto en esta sucesión'), ELECTORS_ON)
ELECTORS = Rows('electors', f'{KURULTAI}.GetElectors',
                join(['Character.GetUINameNoTooltip', text(', '), years('Character.GetAge'), card.dead(),
                      card.when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION), *card.portrait()]),
                join(card.portrait_detail()), person=True, available=ELECTORS_ON)

# --- Títulos que se heredan, se pierden o tienen excepciones ---
PARTITION_MODEL = 'MyRealmWindow.GetMyPartitionShare'
PARTITION_ON = f'And({has_items(PARTITION_MODEL)}, Or(MyRealmWindow.HasPartition, {KURULTAI_ON}))'
TITLE_TEXT = join(['Title.GetNameNoTooltip', f"Select_CString(Title.HasLaws, ', con sus propias leyes de sucesión', '')",
                   text('. Intro: abrir el título')])
PARTITION_HEADER = Scalar('partition_header', join([text('Títulos heredados de '), LAW_NAME, text(' del señorío')]), PARTITION_ON,
                          lazy=True)
PARTITION = Rows('partition', PARTITION_MODEL, TITLE_TEXT, TITLE_TOOLTIP, context='TitleItem.GetTitle', action=OPEN_TITLE,
                 available=PARTITION_ON)

LOST_MODEL = 'MyRealmWindow.GetTitleSuccession'
LOST_ON = f'And({has_items(LOST_MODEL)}, {NORMAL})'
LOST_HEADER = Scalar('lost_header', join([text('Títulos perdidos en la sucesión: '), num('MyRealmWindow.GetNumTitlesLost')]), LOST_ON)
ITEM = 'TitleSuccessionItem'
SAME_DYNASTY = 'ObjectsEqual(Character.GetHouse.GetDynasty.Self, GetPlayer.GetHouse.GetDynasty.Self)'


def counted(model: str, one: str, many: str) -> str:
    """«. 2 títulos de excepción» si el modelo tiene elementos."""
    count = f'GetDataModelSize({model})'
    return (f"Select_CString({has_items(model)}, Concatenate('. ', Concatenate(IntToString({count}), "
            f"Select_CString(EqualTo_int32({count}, {ONE}), ' {one}', ' {many}'))), '')")


# El heredero de cada reparto es el datacontext de la fila (Character): sin heredero válido la fila no se lee (el recuento
# de la cabecera sí cuenta sus títulos).
LOST_TEXT = join([f'{ITEM}.GetTitlesLostToText(Character.Self)', f"Select_CString({SAME_DYNASTY}, '', '. No es parte de tu dinastía')",
                  counted(f'{ITEM}.GetPartitionTitles', 'título', 'títulos'),
                  counted(f'{ITEM}.GetExceptionTitles', 'título con excepción', 'títulos con excepción')])
LOST = NestedRows('lost', LOST_MODEL, LOST_TEXT, f'{ITEM}.GetPartitionTitles', TITLE_TEXT, detail='Character.GetRelationToStringExtended(GetPlayer)',
                  child_detail=TITLE_TOOLTIP, context=f'{ITEM}.GetHeir', child_context='TitleItem.GetTitle', child_action=OPEN_TITLE,
                  visible='Character.IsValid', available=LOST_ON, numbered=False, lazy=True)
REQUIRED = NestedRows('required', LOST_MODEL,
                      text('Condados perdidos por el tipo de posesión. No hay sucesor válido que posea estos condados'),
                      f'{ITEM}.GetRequiredGovernmentTitles', TITLE_TEXT, child_detail=TITLE_TOOLTIP, child_context='TitleItem.GetTitle',
                      child_action=OPEN_TITLE, visible=has_items(f'{ITEM}.GetRequiredGovernmentTitles'), available=LOST_ON,
                      numbered=False, lazy=True)

EXCEPTIONS_MODEL = 'MyRealmWindow.GetSuccessionExceptions'
EXCEPTIONS_HEADER = Scalar('exceptions_header', text('Títulos con sus propias leyes de sucesión'), has_items(EXCEPTIONS_MODEL))
HAS_TITLE_HEIR = 'Title.GetHeir.IsValid'
EXCEPTION_NAME = join(['Title.GetNameNoTooltip', text(': '), 'Title.GetTitleLawsTooltip'])
EXCEPTIONS = Rows('exceptions', EXCEPTIONS_MODEL, "''", context='TitleItem.GetTitle', lazy=True, variants=(
    Variant(HAS_TITLE_HEIR, join([EXCEPTION_NAME, text('. Heredero: '), 'Title.GetHeir.GetUINameNoTooltip', text('. Intro: abrir el título')]),
            TITLE_TOOLTIP, OPEN_TITLE),
    Variant(f'Not({HAS_TITLE_HEIR})', join([EXCEPTION_NAME, text('. Sin heredero. Intro: abrir el título')]), TITLE_TOOLTIP, OPEN_TITLE)))

# --- Línea de sucesión ---
LINE_ON = f'And(MyRealmWindow.HasSingleHeir, {NORMAL})'
LINE_HEADER = Scalar('line_header', join([text('Línea de sucesión ('), LAW_NAME, text(')')]), LINE_ON, lazy=True)
LINE = Rows('line', 'MyRealmWindow.GetLineOfSuccession',
            join(['Character.GetUINameNoTooltip', text(', '), years('Character.GetAge'), card.dead(),
                  card.when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION), *card.portrait(),
                  card.when(PREFERS, text('. Preferido por '), STANCES)]),
            join([text('Orden '), num('LineOfSuccessionItem.GetOrder'), text('. '), *card.portrait_detail(),
                  card.when(PREFERS, text('. Preferido por '), STANCES)]),
            context='LineOfSuccessionItem.GetCharacter', person=True, available=LINE_ON)

CATEGORIES = (
    Category('succession_heir', "'Heredero'", (NO_HEIR, HEIR_INTRO, HEIR_ROW, KURULTAI_STATUS, KURULTAI_HEIR, KURULTAI_CHAOS,
                                               DESIGNATE, NOT_PRIMARY, KURULTAI_VOTES), empty="'Sin heredero.'", tab=TAB),
    Category('succession_titles', "'Títulos de la sucesión'",
             (PARTITION_HEADER, PARTITION, LOST_HEADER, LOST, REQUIRED, EXCEPTIONS_HEADER, EXCEPTIONS),
             f'Or({PARTITION_ON}, Or({LOST_ON}, {has_items(EXCEPTIONS_MODEL)}))', empty="'Sin títulos que heredar.'", tab=TAB),
    Category('succession_line', "'Línea de sucesión'", (LINE_HEADER, LINE), LINE_ON, empty="'Sin línea de sucesión.'", tab=TAB),
    Category('succession_electors', "'Kurultái'", (ELECTORS_HEADER, ELECTORS), ELECTORS_ON, empty="'Sin electores.'", tab=TAB),
)
VARIABLES = ()
