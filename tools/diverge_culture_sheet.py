"""Divergir de la cultura (diverge_culture_window, window_diverge_culture.gui) con el motor de hojas (0.6.18, AACDV1).

Se abre con Intro sobre «Divergir cultura» de la vista de cultura (Culture.OpenDivergenceWindow; la vista de cultura se cierra, como en
el original). Cuatro categorías (Re Pág/Av Pág), en el orden de la ventana:

* **Pilares** (pestaña Pilares): el nombre de la cultura nueva y, bajo su rótulo, la ética, el idioma, la herencia, la tradición marcial y
  la estética; Intro elige cada uno (lo bloqueado dice por qué).
* **Tradiciones** (pestaña Tradiciones): el nombre y las tradiciones de tu cultura con su coste; Intro elige la que se sustituye y abre
  el panel de sustitución.
* **Resumen** (panel de la derecha): por qué no se puede crear, la nueva cultura, la aceptación, la adopción del señorío, el coste, el
  aviso de enfriamiento y «Divergir cultura»; **Ctrl+Intro divergía** y cierra la ventana.
* **Sustituir tradición** (solo con el panel abierto): «Tradiciones disponibles», las cinco categorías con su cantidad (Intro elige),
  la lista de la categoría elegida (Intro sustituye) y Cancelar. Al abrirse o cerrarse el panel el cursor salta a esta categoría o a la
  lista de tradiciones.

Sin lectura todavía: editar el nombre, el nombre colectivo y el prefijo, el color del mapa y la lista de vasallos que se convertirán
(«Mostrar vasallos»). Los pilares, la estética y la tradición elegidos se aplican con las funciones nativas de la ventana. El botón primario
nativo «Divergir cultura» hereda Intro y Alt+C: se cede mientras la hoja tiene el foco.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import YES, chain, num, size
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('diverge_culture')
SOURCE = 'game/gui/window_diverge_culture.gui'
ROOT = 'diverge_culture_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'DivergenceWindow'
C = 'Culture'
V = 'GetVariableSystem'
RIGHT_VIEW = "'culture_creation_right_view'"
REPLACING = f"{V}.HasValue({RIGHT_VIEW}, 'tradition_selection')"
MAIN_VIEW = f'Not({V}.Exists({RIGHT_VIEW}))'
text = lambda literal: f"'{literal}'"  # noqa: E731
CATEGORIES_OF_TRADITIONS = ('realm', 'combat', 'societal', 'ritual', 'regional')


def after(prefix: str, value: str) -> str:
    return f"Select_CString(StringIsEmpty({value}), '', Concatenate('{prefix}', {value}))"


# --- nombre ---
NAME = f'{W}.GetNewCultureName'
NAME_TEXT = join([text('Nombre: '), f"Select_CString(StringIsEmpty({NAME}), 'Elegir nombre', {NAME})"])
NAME_DETAIL = join(["Localize('CULTURE_CREATION_NAME_TOOLTIP')", text('. El nombre no se puede editar desde la hoja todavía')])


def name_row(key: str) -> Scalar:
    return Scalar(key, NAME_TEXT, YES, NAME_DETAIL)


# --- pilares ---
PILLAR = 'CulturePillar'
BLOCKERS = f'{W}.GetPickPillarBlockers({PILLAR}.Self)'
PILLAR_DETAIL = join([after('', BLOCKERS), f"Select_CString(StringIsEmpty({BLOCKERS}), '', '. ')", f'{PILLAR}.GetEffectDescription({C}.Self)',
                      f"Select_CString({PILLAR}.HasEffectDescription({C}.Self), '. ', '')", f'{PILLAR}.GetDescription({C}.Self)'])
PICK = Act(f'{W}.SetPillar({PILLAR}.Self)', enabled=f'{W}.CanPickPillar({PILLAR}.Self)', reason=BLOCKERS)
PILLAR_TEXT = join([f'{PILLAR}.GetNameNoTooltip', f"Select_CString({W}.HasPillar({PILLAR}.Self), ', elegido', '')",
                    f"Select_CString({W}.CanPickPillar({PILLAR}.Self), '', ', no disponible')"])


def pillars(key: str, model: str, header: str) -> tuple[Scalar, Rows]:
    return (Scalar(key + '_header', header),
            Rows(key, f'{W}.{model}', PILLAR_TEXT, PILLAR_DETAIL, action=PICK))


ETHOS = pillars('ethos', 'GetPossibleEthos', "Localize('CULTURE_CREATION_ETHOS')")
LANGUAGE = pillars('language', 'GetPossibleLanguage', "Localize('CULTURE_CREATION_LANGUAGE')")
HERITAGE = pillars('heritage', 'GetPossibleHeritage', "Localize('CULTURE_CREATION_HERITAGE')")
MARTIAL = pillars('martial', 'GetPossibleMartial', "Localize('CULTURE_CREATION_MARTIAL_CUSTOM')")
AESTHETIC = 'CultureAesthetics'
AESTHETICS_HEADER = Scalar('aesthetics_header', text('Estética'))
AESTHETICS = Rows('aesthetics', f'{W}.GetPossibleAesthetics',
                  join([f'{AESTHETIC}.GetName', f"Select_CString({W}.HasAesthetic({AESTHETIC}.Self), ', elegida', '')"]),
                  join([f'{AESTHETIC}.GetName', text('. '), f'{AESTHETIC}.GetDesc']), action=Act(f'{W}.SetAesthetic({AESTHETIC}.Self)'))
PILLARS = (name_row('name_pillars'), *ETHOS, *LANGUAGE, *HERITAGE, *MARTIAL, AESTHETICS_HEADER, AESTHETICS)

# --- tradiciones ---
TRADITION = 'CultureTradition'
TRADITION_BLOCKERS = f'{W}.GetPickTraditionBlockers({TRADITION}.Self)'
COST = f'{W}.GetTraditionCost({TRADITION}.Self)'
TRADITION_TEXT = join([f'{TRADITION}.GetNameNoTooltip', after(', ', COST),
                       f"Select_CString({W}.CanPickTradition({TRADITION}.Self), '', ', no disponible')"])
TRADITION_DETAIL = join([after('', TRADITION_BLOCKERS), f"Select_CString(StringIsEmpty({TRADITION_BLOCKERS}), '', '. ')",
                         f'{TRADITION}.GetEffectDescription({C}.Self)', text('. '), f'{TRADITION}.GetDescription({C}.Self)',
                         text('. Coste: '), f'{W}.GetTraditionCostBreakdown({TRADITION}.Self)'])
OPEN_REPLACE = Act(f'{W}.SetSelectedTradition({TRADITION}.Self)', reread=False,
                   then=(f"{V}.Set({RIGHT_VIEW}, 'tradition_selection')",))
TRADITION_ROWS = Rows('tradition_rows', f'{W}.GetTraditions', join([TRADITION_TEXT, text('. Intro: sustituirla')]), TRADITION_DETAIL,
                      action=OPEN_REPLACE)
TRADITIONS = (name_row('name_traditions'), TRADITION_ROWS)

# --- resumen (panel de la derecha) ---
SUMMARY_ON = MAIN_VIEW
BLOCKED = Scalar('blocked', join(["Localize('CULTURE_CREATION_BLOCKERS_HEADER')", after('. ', f'{W}.GetDivergeBlockers')]),
                 f'And({SUMMARY_ON}, Not({W}.CanDiverge))')
NEW_CULTURE = Scalar('new_culture', join(["Localize('CULTURE_CREATION_NEW_CULTURE_HEADER')", text('. '),
                                          "Localize('CULTURE_CREATION_NEW_CULTURE_TEXT')"]), SUMMARY_ON)
ACCEPTANCE = Scalar('acceptance', join([text('Aceptación. La aceptación de los '), f'GetPlayer.GetCulture.GetCollectiveNounNoTooltip',
                                        text(' será del 100 %')]), SUMMARY_ON)
CONVERSION = 'VassalConversionWindow'
ADOPTION = Scalar('adoption', join(["Localize('CULTURE_CREATION_REALM_ADOPTION_HEADER')", text('. Mi familia cercana se convertirá. '),
                                    num(f'{CONVERSION}.GetNumberOfVassalsToConvert'), text(' vasallos de '),
                                    num(f'{CONVERSION}.GetNumberOfVassals'), text(' se convertirán')]), SUMMARY_ON,
                  "Localize('CULTURE_CREATION_REALM_COUNTY_ADOPTION_TEXT')")
COST_ROW = Scalar('cost', join([text('Coste: '), f'{W}.GetDivergeCostString',
                                f"Select_CString({W}.CanPayCost, '', '. No puedes pagarlo')"]), SUMMARY_ON, f'{W}.GetDivergeCostBreakdown')
COOLDOWN = Scalar('cooldown', "Localize('CULTURE_DIVERGENCE_COOLDOWN')", SUMMARY_ON)
DIVERGE = Scalar(
    'diverge', join([text('Divergir cultura'), f"Select_CString({W}.CanDiverge, '. Ctrl+Intro: divergir', '. No disponible')"]), SUMMARY_ON,
    join([text('Diferenciarse de la cultura '), f'{C}.GetNameNoTooltip', text(' y crear una cultura divergente nueva. '),
          f'{W}.GetDivergeBlockers']),
    ctrl=(Act(f'{W}.DivergeCulture', enabled=f'{W}.CanDiverge', reason=f'{W}.GetDivergeBlockers', said=text('Divergiendo cultura'),
              then=(f'{W}.Close',)),))
SUMMARY = (BLOCKED, NEW_CULTURE, ACCEPTANCE, ADOPTION, COST_ROW, COOLDOWN, DIVERGE)

# --- sustituir tradición (panel de la derecha con una tradición elegida) ---
REPLACE_HEADER = Scalar('replace_header', join(["Localize('CULTURE_CREATION_REPLACE_TRADITION_HEADER')", text('. Sustituye a '),
                                                f'{W}.GetSelectedTradition.GetNameNoTooltip']), REPLACING)


def grouping(name: str) -> str:
    return f"{W}.GetTraditionGrouping('{name}')"


def category_tab(name: str) -> Scalar:
    group = grouping(name)
    return Scalar(
        f'replace_{name}', join([f'{group}.GetGroupingName', text(' ('), num(size(f'{group}.GetPossibleTraditions')), text(')'),
                                 f"Select_CString({W}.HasTraditionCategory({group}.GetCategory), ', seleccionada', '. Intro: ver')"]),
        REPLACING, action=Act(f'{W}.SetTraditionCategory({group}.GetCategory)'))


def replacements(name: str) -> Rows:
    group = grouping(name)
    return Rows(f'replace_{name}_rows', f'{group}.GetPossibleTraditions', join([TRADITION_TEXT, text('. Intro: sustituir')]), TRADITION_DETAIL,
                available=f'And({REPLACING}, {W}.HasTraditionCategory({group}.GetCategory))',
                action=Act(f'{W}.ReplaceTradition({TRADITION}.Self)', enabled=f'{W}.CanPickTradition({TRADITION}.Self)',
                           reason=TRADITION_BLOCKERS, reread=False, then=(f"{V}.Clear({RIGHT_VIEW})",)))


CANCEL = Scalar('replace_cancel', text('Cancelar. Intro: volver a las tradiciones'), REPLACING,
                action=Act(f"{V}.Clear({RIGHT_VIEW})", reread=False, then=(f'{W}.ClearSelectedTradition',)))
REPLACE = (REPLACE_HEADER, *(category_tab(n) for n in CATEGORIES_OF_TRADITIONS), *(replacements(n) for n in CATEGORIES_OF_TRADITIONS), CANCEL)

CATEGORIES = (
    Category('pillars', text('Pilares'), PILLARS, f'Not({REPLACING})'),
    Category('traditions', text('Tradiciones'), TRADITIONS, f'Not({REPLACING})', empty=text('Sin tradiciones.')),
    Category('summary', text('Resumen'), SUMMARY, SUMMARY_ON),
    Category('replace', text('Sustituir tradición'), REPLACE, REPLACING),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_diverge_culture_sheet', identity=f'UIntToString({C}.GetID)', categories=CATEGORIES,
    tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, section_edges=True,
    # El botón primario «Divergir cultura» hereda Intro y Alt+C (shared/buttons.gui): se cede mientras la hoja tiene el foco.
    ceded=(f'[{W}.DivergeCulture]',),
    jumps=((f"Select_CString({REPLACING}, 'replace', 'main')", chain([(REPLACING, "'replace_header'")], "'name_traditions'"),
            chain([(REPLACING, "'replace'")], "'traditions'")),))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetPossibleEthos]"', f'datamodel = "[{W}.GetPossibleAesthetics]"',
           f'datamodel = "[{W}.GetTraditions]"', 'datamodel = "[TraditionGrouping.GetPossibleTraditions]"',
           f'onclick = "[{W}.DivergeCulture]"', f'onclick = "[{W}.ReplaceTradition( CultureTradition.Self )]"',
           'text = "DIVERGE_CULTURE_NAME"', f'onclick = "[{W}.SetSelectedTradition( CultureTradition.Self )]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (elegir un pilar o la estética, sustituir una tradición, cambiar de categoría de tradiciones)',
        'confirm': 'Ctrl+Intro (divergir la cultura y cerrar la ventana)', 'close': 'Escape (nativo)'})
