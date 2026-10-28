"""Reparto de poder / diarquía (diarchy_window, window_diarchy.gui) con el motor de hojas (0.6.16, AACDC1).

Se abre desde Mi señorío (Intro sobre la fila de diarquía del Resumen: ToggleGameViewData('diarchy', …)) o con el botón de
diarquía del juego. Tres categorías, según lo que muestra la ventana (Re Pág/Av Pág):

* **Reparto de poder**: el estado («Compartiendo poder en la regencia» o «No compartiendo poder»), las pestañas «Tu diarquía» y
  «Reparto de poder del señor» (Intro cambia de pestaña), los mandatos (Intro elige uno si el juego lo permite), la balanza de
  poder con sus niveles y «Mover la balanza», quien ocupa o ocupará el puesto con su retrato, su puntuación de sucesión, su
  aptitud, su lealtad y lo que consigue el señor o el diarca (los tres primeros con su desglose desplegable con Intro), y las
  interacciones «Fin de …» y «Afianzar la regencia».
* **Sucesión de regencia**: los sucesores con su puntuación y su lealtad.
* **Candidatos a regente**: la lista de la ventana cuando se elige a otro (Intro sobre «Nombrar»); **Ctrl+Intro** nombra al
  candidato (el juego pide una confirmación que lee la hoja de diálogos).

La ventana vive todo el juego y se muestra con DiarchyWindow.IsVisible: sus _show/_hide y un latido marcan la apertura
(main_tab_sheet.adapt_beating). Los widgets de una hoja corren su ciclo una vez al crearse aunque la ventana no se vea y la
ventana puede no tener diarca: todo dato del diarca o del dueño va con `valid` (la ventana visible) y en contenedores que solo
existen con su condición. El botón primario nativo «Fin de …» hereda Intro: se cede mientras la hoja tiene el foco.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import courtier_item as card
import main_tab_sheet
from breakdown_parts import Breakdowns
from gui_expr import chain, has_items, num, whole
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('diarchy')
SOURCE = 'game/gui/window_diarchy.gui'
ROOT = 'diarchy_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'DiarchyWindow'
OWNER = f'{W}.GetDiarchyOwner'
DIARCH = f'{W}.GetDisplayedDiarch'
DIARCHY = f'{OWNER}.GetDiarchy'
SHOWN = f'{W}.IsAvailableDiarchsShown'
LIST = f'Not({SHOWN})'
YOURS = f'{W}.IsYourDiarchyShown'
TITLE = f'{OWNER}.GetDiarchTitle'
text = card.text
CLOSE = (f'{W}.Close',)
SWING = 'swing_scales_currency_interaction'
ENTRENCH = 'diarch_entrench_regency_interaction'
COOLDOWN = f'{W}.IsDesignateDiarchOnCooldown'


def when(condition: str, *parts: str) -> str:
    return card.when(condition, *parts)


def interaction(name: str, what: str = 'IsPlayerInteractionValid') -> str:
    return f"Character.{what}('{name}')"


# --- estado y pestañas ---
ACTIVE_TEXT = join(["'Compartiendo poder en '", f"{OWNER}.Custom('GetDiarchyArticle')", "' '", f'{OWNER}.GetDiarchyTypeName'])
STATUS = Scalar('status', join([text('Reparto de poder. '), f"Select_CString({DIARCHY}.IsValid, {ACTIVE_TEXT}, 'No compartiendo poder')"]))
TABS_ON = f'And(Not({W}.GetCharacter.IsIndependentRuler), {LIST})'
LIEGE = f'{W}.IsLiegeDiarchyShown'


def tab(key: str, label: str, shown: str, switch: str) -> Scalar:
    return Scalar(key, join([text(label), f"Select_CString({shown}, ', pestaña abierta', '. Intro: abrir')"]), TABS_ON,
                  action=Act(f'{W}.{switch}', enabled=f'Not({shown})', reread=False))


TAB_YOURS = tab('tab_yours', 'Tu diarquía', YOURS, 'SetYourDiarchyTab')
TAB_LIEGE = tab('tab_liege', 'Reparto de poder del señor', LIEGE, 'SetLiegeDiarchyTab')

# --- mandatos ---
MANDATES = f'{W}.GetAvailableMandates'
MANDATES_HEADER = Scalar('mandates_header', text('Mandatos'), has_items(MANDATES))
CHOOSE = Act(f'{W}.SetMandate( Mandate.Self )', enabled=f'{W}.CanChangeMandate', reason=text('No se puede cambiar el mandato ahora'),
             said=join([text('Mandato: '), 'Mandate.GetName']))
MANDATE_ROWS = Rows('mandate_rows', MANDATES,
                    join(['Mandate.GetName', f"Select_CString({W}.IsMandateActive( Mandate.Self ), ', activo', '')",
                          f"Select_CString({W}.CanChangeMandate, '. Intro: elegir este mandato', '')"]),
                    'Mandate.GetDescription', action=CHOOSE)

# --- balanza de poder ---
LEVELS = f'{W}.GetAlternativePowerLevels.GetItems'
LEVEL = f'{W}.GetLevelForSwing( ComplexBarItem.GetValue )'
LEVEL_SHOWN = f"And(ComplexBarItem.IsVisible, GreaterThan_int32({LEVEL}, '(int32)0'))"
SCALES = Scalar('scales', text('Balanza de poder'),
                detail=join([text('Balanza de poder. '), f'{W}.GetSwingChangeDescription']))
SCALE_LEVELS = NestedRows(
    'scale_levels', LEVELS, join([text('Nivel '), num(LEVEL), f"Select_CString({W}.IsCurrentPowerLevel( ComplexBarItem.GetValue ), "
                                                             "', nivel actual', '')"]), None,
    detail=f'{W}.GetPowerLevelTooltip( PdxGuiWidget.GetIndexInDataModel )', visible=LEVEL_SHOWN, numbered=False, lazy=True)
SCALES_HELP = Scalar('scales_help', "Localize('DIARCHY_WINDOW_SCALES_OF_POWER_HELP')")


def swing(key: str, character: str, shown: str) -> Scalar:
    """«Mover la balanza»: dos botones de la ventana, uno con el diarca mostrado y otro con el dueño."""
    valid = interaction(SWING)
    return Scalar(key, join([text('Mover la balanza'), f"Select_CString({valid}, '. Intro: abrir', '. No disponible')"]), shown,
                  interaction(SWING, 'GetPlayerInteractionTooltip'), context=character, lazy=True,
                  action=Act(f"Character.OpenPlayerInteraction('{SWING}')", valid, interaction(SWING, 'GetPlayerInteractionTooltip'),
                             reread=False))


SWING_YOURS = swing('swing_yours', DIARCH, f"And({OWNER}.IsLocalPlayer, {DIARCH}.IsPlayerInteractionShown('{SWING}'))")
SWING_OTHER = swing('swing_other', OWNER, f"And(Not({OWNER}.IsLocalPlayer), {OWNER}.IsPlayerInteractionShown('{SWING}'))")

# --- el diarca (o quien lo será) ---
DESIGNATE_ON = f'And({W}.CanDesignateDiarch, {LIST})'
CHOOSE_OTHER = Scalar(
    'choose_other', join([text('Nombrar '), TITLE, f"Select_CString({COOLDOWN}, Concatenate('. No se puede nombrar a uno nuevo hasta que ', "
                                                  f"{W}.GetNextDesignationText), '. Intro: ver candidatos')"]), DESIGNATE_ON,
    join([text('Nombrar '), TITLE, text('. Elige a tu '), TITLE, text(' preferido, para anular la sucesión')]),
    action=Act(f'{W}.ToggleAvailableDiarchs', enabled=f'Not({COOLDOWN})', reason=f'{W}.GetNextDesignationText', reread=False))
RELATION = 'Character.GetRelationToString(GetPlayer)'


def five_skills() -> str:
    """Las cinco habilidades de la tarjeta, sin Destreza (la ventana no la muestra)."""
    parts = []
    for n, key in enumerate(character_list.SKILLS[:5]):
        parts += ([text(', ')] if n else []) + [f"Localize('game_concept_{key}')", text(' '), num(f"Character.GetSkill('{key}')")]
    return join(parts)


DIARCH_TEXT = join([f'{W}.GetDiarchLabel', text(': '), 'Character.GetUINameNoTooltip', text(', '), card.years('Character.GetAge'), card.dead(),
                    card.when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION), *card.portrait(skip=('heredero jugable',)),
                    text('. '), five_skills()])
DIARCH_ROW = Scalar('diarch', DIARCH_TEXT, LIST, join([*card.portrait_detail()]), person='Character', person_then=CLOSE,
                    context=DIARCH, lazy=True)
FLAGS = Breakdowns('aac_dy_bd_', ('score', 'aptitude', 'loyalty'))
SOURCES = {'score': f'{W}.GetDiarchySuccessionTooltip( {DIARCH}.Self )', 'aptitude': f'{W}.GetDiarchAptitudeTooltip( {DIARCH}.Self )',
           'loyalty': f'{W}.GetDiarchyLoyaltyTooltip( {DIARCH}.Self )'}


def figure(key: str, label: str, value: str, tooltip: str) -> tuple[Scalar, NestedRows]:
    shown = f'And({FLAGS.open(key)}, {LIST})'
    scalar = Scalar(key, join([text(label), value, FLAGS.hint(key)]), LIST, tooltip, action=FLAGS.act(key), lazy=True, context=DIARCH)
    return scalar, FLAGS.rows(key, SOURCES[key], shown)


SCORE, SCORE_ROWS = figure('score', 'Puntuación de sucesión: ', whole(f'{W}.GetDisplayedSuccessionScore'),
                           join([text('Sucesión de '), TITLE, text('. Intro: desglose')]))
APTITUDE, APTITUDE_ROWS = figure('aptitude', 'Aptitud general: ', f'{W}.GetDiarchAptitudeText( Character.Self )',
                                 text('Puntuación de aptitud'))
LOYALTY, LOYALTY_ROWS = figure('loyalty', 'Lealtad: ', 'Character.GetDiarchLoyaltyLabel', text('Lealtad del diarca'))
BENEFIT = f'{W}.GetModifierDescription( Character.Self )'
DIARCH_BENEFIT = f'{W}.GetModifierDescription( {DIARCH}.Self )'
HAS_BENEFIT = f'And(Not(StringIsEmpty({DIARCH_BENEFIT})), Or({YOURS}, {LIEGE}))'
INACTIVE_WARNING = join([text('Sin reparto de poder. Los beneficios del '), TITLE, text(' solo se aplican cuando hay un reparto de poder activo')])
INDISPOSED_WARNING = join([text('Diarca indispuesto. Los beneficios del '), TITLE,
                           text(' solo se aplican cuando puede ocuparse de sus obligaciones')])
BENEFITS = Scalar(
    'benefits', join([f"Select_CString({YOURS}, 'Señor consigue ', 'Diarca consigue ')", BENEFIT]), f'And({LIST}, {HAS_BENEFIT})',
    join([f"Select_CString(Not({DIARCHY}.IsValid), {INACTIVE_WARNING}, '')",
          f"Select_CString(And({DIARCHY}.IsValid, Not({DIARCH}.IsDiarchAble)), {INDISPOSED_WARNING}, '')"]),
    context=DIARCH, lazy=True)
END_ON = f'And({DIARCHY}.IsValid, {YOURS})'
END = Scalar('end', join([text('Fin de '), f'{OWNER}.GetDiarchyTypeNameNoTooltip',
                          f"Select_CString(Character.IsPlayerInteractionValid( {W}.GetEndInteractionName ), '. Intro: abrir', '. No disponible')"]),
             f'And({LIST}, {END_ON})', 'Character.GetPlayerInteractionTooltip( ' + f'{W}.GetEndInteractionName )', context=DIARCH, lazy=True,
             action=Act(f'Character.OpenPlayerInteraction( {W}.GetEndInteractionName )',
                        f'Character.IsPlayerInteractionValid( {W}.GetEndInteractionName )',
                        f'Character.GetPlayerInteractionValidBlockers( {W}.GetEndInteractionName )', reread=False))
ENTRENCH_ON = f"And({LIST}, And({DIARCH}.IsLocalPlayer, {OWNER}.IsPlayerInteractionShown('{ENTRENCH}')))"
ENTRENCH_ROW = Scalar('entrench', join([f"Character.GetPlayerInteractionName('{ENTRENCH}')",
                                        f"Select_CString({interaction(ENTRENCH)}, '. Intro: abrir', '. No disponible')"]), ENTRENCH_ON,
                      interaction(ENTRENCH, 'GetPlayerInteractionTooltip'), context=OWNER, lazy=True,
                      action=Act(f"Character.OpenPlayerInteraction('{ENTRENCH}')", interaction(ENTRENCH),
                                 interaction(ENTRENCH, 'GetPlayerInteractionTooltip'), reread=False))

# --- sucesión de regencia ---
SUCCESSION_ON = f'And({LIST}, Or({W}.HasSuccession, Not({W}.HasActiveScalesOfPower)))'
SUCCESSION_HEADER = Scalar('succession_header', join([text('Sucesión de '), f'{OWNER}.GetDiarchyTypeNameNoTooltip']), LIST, lazy=True)
NO_SUCCESSION = Scalar('no_succession', join([f'{OWNER}.GetDiarchyTypeNameNoTooltip', text(' no usa la sucesión de diarca')]),
                       f'And({LIST}, And(Not({W}.HasSuccession), {W}.HasActiveScalesOfPower))', lazy=True)
SUCCESSORS = Rows(
    'successors', f'{W}.GetDiarchySuccession',
    join(['Character.GetUINameNoTooltip', text(', '), card.years('Character.GetAge'), card.dead(),
          card.when(f"Not(EqualTo_string({RELATION}, ''))", text(', '), RELATION), *card.portrait(),
          text('. Puntuación de sucesión: '), whole('DiarchySuccessor.GetScore'), text('. Lealtad: '), 'Character.GetDiarchLoyaltyLabel']),
    join([*card.portrait_detail()]), context='DiarchySuccessor.GetCharacter', person=True, person_then=CLOSE, available=SUCCESSION_ON)

# --- candidatos a regente ---
CANDIDATES = f'{W}.GetAvailableDiarchs'
ITEM = 'CharacterListItem'
NAME = 'Character.GetUINameNoTooltip'
DESIGNATE = Act(f'{W}.DesignateDiarch( Character.Self )', enabled=f'Not({COOLDOWN})',
                reason=join([text('No se puede nombrar a uno nuevo hasta que '), f'{W}.GetNextDesignationText']),
                said=join([text('Nombrando a '), NAME]))
CANDIDATE_EXTRA = join([text('aptitud '), f"{ITEM}.GetText( 'aptitude_label' )", text(', lealtad '), f"{ITEM}.GetText( 'loyalty_label' )",
                        text(', puntuación de sucesión '), whole(f"{ITEM}.GetFixedPoint( 'succession_score' )"),
                        f"Select_CString({COOLDOWN}, '', '. Ctrl+Intro: nombrar')"])
CANDIDATE_ROWS = Rows(
    'candidate_rows', f'{CANDIDATES}.GetList', character_list.text(CANDIDATE_EXTRA),
    character_list.detail(join([f"Select_CString(StringIsEmpty({W}.GetModifierDescription( Character.Self )), '', "
                                f"Concatenate('Señor consigue ', {W}.GetModifierDescription( Character.Self )))",
                                text('. Nombrar como futuro '), TITLE])),
    context=character_list.ROW_CONTEXT, person=True, person_then=CLOSE, ctrl=(DESIGNATE,),
    available=f'Not({CANDIDATES}.IsBuildingList)')
BACK = Scalar('back', text('Volver al reparto de poder. Intro'), SHOWN, text('Volver a la ventana de Reparto de poder'),
              action=Act(f'{W}.ToggleAvailableDiarchs', enabled=f'Not({COOLDOWN})', reason=f'{W}.GetNextDesignationText', reread=False))
CANDIDATES_HEADER = Scalar('candidates_heading', join([text('Candidatos a '), TITLE, text(': '), num(f'GetDataModelSize({CANDIDATES}.GetList)')]),
                           SHOWN)
BUILDING = Scalar('building_candidates', text('Cargando candidatos.'), f'And({SHOWN}, {CANDIDATES}.IsBuildingList)')

CATEGORIES = (
    Category('diarchy', text('Diarquía'), (
        STATUS, TAB_YOURS, TAB_LIEGE, MANDATES_HEADER, MANDATE_ROWS, SCALES, SCALE_LEVELS, SCALES_HELP, SWING_YOURS, SWING_OTHER,
        CHOOSE_OTHER, DIARCH_ROW, SCORE, SCORE_ROWS, APTITUDE, APTITUDE_ROWS, LOYALTY, LOYALTY_ROWS, BENEFITS, END, ENTRENCH_ROW),
        LIST, empty=text('Sin datos.')),
    Category('succession', join([text('Sucesión de '), f'{OWNER}.GetDiarchyTypeNameNoTooltip']), (SUCCESSION_HEADER, NO_SUCCESSION, SUCCESSORS),
             LIST, empty=text('Sin sucesión.')),
    Category('candidates', text('Candidatos a regente'), (BACK, CANDIDATES_HEADER, BUILDING, CANDIDATE_ROWS), SHOWN,
             empty=text('Sin candidatos.')),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_diarchy_sheet', identity=f'UIntToString({OWNER}.GetID)', categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    valid=f'{W}.IsVisible',
    # El botón primario «Fin de …» hereda Intro (shared/buttons.gui): la hoja lo cede mientras tiene el foco.
    ceded=(f'[Character.OpenPlayerInteraction( {W}.GetEndInteractionName )]',),
    jumps=((f"Select_CString({SHOWN}, 'list', 'main')", chain([(SHOWN, "'back'")], "'status'"), chain([(SHOWN, "'candidates'")], "'diarchy'")),))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), *FLAGS.variables)
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{MANDATES}]"', f'datamodel = "[{W}.GetDiarchySuccession]"',
           f'onclick = "[{W}.ToggleAvailableDiarchs]"', f'onclick = "[{W}.DesignateDiarch( Character.Self )]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (cambiar de pestaña, elegir mandato, desplegar un desglose, abrir una interacción, ficha del diarca o del '
                'candidato; ver candidatos)',
        'confirm': 'Ctrl+Intro (nombrar al candidato a regente; el juego pide confirmación)', 'close': 'Escape (nativo)'})
