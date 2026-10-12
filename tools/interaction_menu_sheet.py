"""Menú de interacciones de un personaje (character_interaction_menu_window) con el motor de hojas (0.3.8).

Se abre con Mayús+Intro sobre una persona de cualquier hoja, o en F1 sobre el
personaje mostrado (DefaultOnCharacterRightClick, el clic secundario del juego).
Decisiones del jugador (12 de octubre de 2026): solo Mayús+Intro (la tecla
Aplicaciones no tiene nombre en el motor); todas las categorías desplegadas, como
las muestra el juego (también las de depuración con -debug_mode); textos fieles;
la vista de títeres incluida. docs/evaluacion-interacciones-2026-10-12.md.

Orden: el personaje («Interacciones: Godwine»), la vista de títere activa
(«Actuar como …», Intro vuelve), «Demasiado lejos…», la descripción del filtro,
fijar en la barra lateral, los títeres disponibles (Intro actúa como ellos), las
categorías con sus interacciones (Intro hace lo que el clic: abre la ventana de la
interacción; no disponible, dice el motivo) y la lista «Más…» cuando el juego la
despliega. Mayús+V: el tooltip de la interacción (requisitos y aceptación).

Apertura: la sonda de 0.3.8 (sesión 438c4dd5) vio que el menú no activa ninguna
clase de ventana y que un latido en su raíz sigue su apertura y su cierre; la raíz
no tiene _show/_hide propios. Escape (nativo) lo cierra y vuelve a la hoja de debajo.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('interaction_menu')
SOURCE = 'game/gui/interaction_menu_window.gui'
ROOT = 'character_interaction_menu_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
M = 'CharacterInteractionMenuWindow'
CHARACTER = f'{M}.GetCharacter'
CAT = 'InteractionCategoryItem'
ITEM = 'InteractionItem'
FILTER = 'PuppetInteractionsFilter'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def interaction_text(item: str = ITEM) -> str:
    """«Influencia (conjura), dificultad: Fácil», «Encarcelar, no disponible», «Pedir alianza, no aceptará»."""
    # El juego dibuja una cruz si no la aceptaría (sin «Más…»), el icono de dificultad de las
    # conjuras (GetSchemeOddsLevelNameFromValue, el mismo texto de su ventana) y un aviso.
    return join([f'{item}.GetName',
                 optional(f'Not({item}.IsValid)', "', no disponible'"),
                 optional(f'And({item}.IsValid, Not({item}.IsPotentialAccept))', "', no aceptará'"),
                 optional(f'{item}.HasPreviewSchemeOdds',
                          join(["', dificultad: '", f'GetSchemeOddsLevelNameFromValue({item}.GetPreviewSchemeOdds)'])),
                 optional(f"And({item}.ShouldUseExtraIcon, Not(EqualTo_string({item}.GetExtraIconText, '')))",
                          join(["', '", f'{item}.GetExtraIconText'])),
                 optional(f'And({item}.IsPuppetInteraction, Not({M}.IsPuppetViewActive))', "', mediante un títere'"),
                 optional(f'{item}.HasWarningIcon', "', con aviso'")])


def interaction_detail(item: str = ITEM) -> str:
    return join([f'{item}.GetTooltip', optional(f'{item}.HasWarningIcon', join(["'. '", f'{item}.GetWarningTooltipDesc']))])


def interaction_act(item: str = ITEM) -> Act:
    """Intro: el clic del juego (abre la ventana de la interacción); no disponible, el motivo."""
    return Act(f'{item}.OnClick', enabled=f'{item}.IsValid', reason=f'{item}.GetTooltip', reread=False)


CHECKED = f"EqualTo_int32({ITEM}.GetCheckboxFrame, '(int32)2')"
MARRIAGE_LABEL = "Localize('CHARACTER_INTERACTION_ALLOWED_TO_MARRY')"
CHILDREN = (
    # Casilla «Permitir matrimonio» (personajes que el juego deja casar o no).
    Variant(f'{ITEM}.IsMarriageSetting',
            join([MARRIAGE_LABEL, f"Select_CString({CHECKED}, ', activado', ', desactivado')"]),
            f'{ITEM}.GetCheckboxTooltip',
            Act(f'{ITEM}.OnClickCheckbox', enabled=f'{ITEM}.CheckboxEnabled', reason=f'{ITEM}.GetCheckboxTooltip',
                said=join([f"Select_CString({CHECKED}, 'Desactivado: ', 'Activado: ')", MARRIAGE_LABEL]))),
    # «3 más…»: el clic despliega la lista «Más…» (salto del cursor a ella).
    Variant(f'And(Not({ITEM}.IsMarriageSetting), {ITEM}.IsMore)', f'{ITEM}.GetName', "''",
            Act(f'{ITEM}.OnClick', reread=False)),
    Variant(f'And(Not({ITEM}.IsMarriageSetting), Not({ITEM}.IsMore))', interaction_text(), interaction_detail(),
            interaction_act()),
)
NAME = f'{CHARACTER}.GetUINameNoTooltip'
PUPPET_TYPE = f'{FILTER}.GetPuppetType'
PUPPET_SELECTED = f'And({M}.IsPuppetViewActive, ObjectsEqual({M}.GetSelectedPuppetType, {PUPPET_TYPE}))'
SEGMENTS = (
    Scalar('character', f"Select_CString({CHARACTER}.IsLocalPlayer, 'Tus interacciones', Concatenate('Interacciones: ', {NAME}))",
           detail=f'{CHARACTER}.GetRelationToStringExtended(GetPlayer)'),
    # puppet_interact_as_title: «Actuar como [Character.GetShortUINameNoTooltip|U]».
    Scalar('puppet_view', join(["'Actuar como '", f'{M}.GetCurrentPuppetCharacter.GetShortUINameNoTooltip',
                                "'. Intro: volver a tus interacciones'"]),
           f'{M}.IsPuppetViewActive', action=Act(f'{M}.ClearPuppetFilter', said="'Tus interacciones.'")),
    Scalar('far', "Localize('OUT_OF_DIPLOMACY_RANGE')", f'{M}.OutsideDiplomaticRange'),
    Scalar('filter', f'{M}.GetFilterDescription', f'{M}.IsFiltered'),
    # El botón nativo solo fija (button_pin con el personaje sin fijar); la hoja también quita,
    # como Alt+Q en F1 y el botón de la barra lateral.
    Scalar('pin', f"Select_CString({CHARACTER}.IsPinned, 'Quitar de la barra lateral', 'Fijar en la barra lateral')",
           f'Not({CHARACTER}.IsLocalPlayer)',
           action=Act(f'{CHARACTER}.ToggleCharacterPinned',
                      said=f"Select_CString({CHARACTER}.IsPinned, 'Quitado de la barra lateral.', 'Fijado en la barra lateral.')")),
    Rows('puppets', f'{M}.GetAvailablePuppets',
         join([f'{PUPPET_TYPE}.GetNameNoTooltip', "', '", f'IntToString({M}.GetAvailableActionsForPuppetType({PUPPET_TYPE}))',
               "' acciones'", optional(PUPPET_SELECTED, "', elegido'")]),
         f'{FILTER}.GetPuppetTypeTooltip',
         action=Act(f'{M}.SelectPuppet({PUPPET_TYPE})', said=join(["'Actuar como: '", f'{PUPPET_TYPE}.GetNameNoTooltip']))),
    NestedRows('interactions', f'{M}.GetCategoryItems', f'{CAT}.GetName', f'{CAT}.GetInteractions',
               visible=f'{CAT}.IsVisible', numbered=False, child_variants=CHILDREN),
    NestedRows('more', f'{M}.GetMoreInteractions', interaction_text(), None, detail=interaction_detail(),
               visible=f'Not({ITEM}.IsMarriageSetting)', action=interaction_act(), numbered=False,
               available=f'{M}.AreMoreInteractionsVisisble'),
)
CATEGORIES = (Category('menu', "'Interacciones'", SEGMENTS, empty="'Sin interacciones.'"),)
# Elegir un títere o volver cambia toda la lista; desplegar «Más…» añade la lista al final.
JUMPS = ((f"Select_CString({M}.IsPuppetViewActive, 'puppet', 'own')",
          f"Select_CString({M}.IsPuppetViewActive, 'puppet_view', 'character')"),
         (f"Select_CString({M}.AreMoreInteractionsVisisble, 'more', 'none')",
          f"Select_CString({M}.AreMoreInteractionsVisisble, 'more/first', 'interactions/first')"))
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_interaction_menu_sheet', identity=f'UIntToString({CHARACTER}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, jumps=JUMPS)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'datamodel = "[{M}.GetCategoryItems]"', f'datamodel = "[{M}.GetAvailablePuppets]"',
           f'datamodel = "[{M}.GetMoreInteractions]"', f'onclick = "[{M}.Close]"',
           f'onclick = "[{M}.SelectPuppet( PuppetInteractionsFilter.GetPuppetType )]"',
           f'onclick = "[{M}.ClearPuppetFilter]"', f'visible = [{M}.OutsideDiplomaticRange]')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la raíz; sin _show/_hide propios, la apertura es solo el latido."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    SHEET.check_shortcuts(parse(source))
    widgets = main_tab_sheet.beat(SHEET) + '\n' + SHEET.window_widgets(session)
    return apply_edits(source, [(block.closing, block.closing, '\n' + widgets)])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    # Cada apertura empieza en «Interacciones: …» (run 12f7e8cf: reabierto desde F1 seguía donde se dejó).
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Mayús+Intro sobre una persona (F1: el personaje mostrado)',
                                              'activate': 'Intro (abrir la interacción, actuar como un títere, fijar)',
                                              'close': 'Escape (nativo)'})
