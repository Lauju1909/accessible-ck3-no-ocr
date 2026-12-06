"""Cultura (culture_window, window_culture.gui) con el motor de hojas (0.6.17, AACCU1).

Se abre con Intro sobre «Cultura» en F1 (OpenGameViewData('culture_window', Culture.GetID), el clic nativo del botón), desde
la vista de condado o desde la lista de ledger: la hoja toma el foco con la ventana, sea cual sea la vía. La ventana tiene dos
pestañas (tradiciones y pilares; innovaciones) que se cambian con Ctrl+1 y Ctrl+2, nativos; la hoja lee ambas por categorías
(Re Pág/Av Pág) y no cambia la pestaña nativa. Cuatro categorías:

* **Cultura**: nombre, relación con la tuya y origen, aceptación cultural y cabeza de cultura (Intro abre su ficha).
* **Pilares y tradiciones**: etos, herencia, marcialidad (con la extensión que la permite), idioma, estética y las tradiciones
  con su efecto en Mayús+V.
* **Innovaciones**: fascinación actual, difusión actual y la prevista, y la lista de eras (Intro selecciona una).
* **Innovaciones de la era**: las de la era seleccionada, agrupadas como en la ventana (Intro pliega el grupo); **Ctrl+Intro**
  elige una como fascinación si eres el cabeza de la cultura.

Los botones que abren otras ventanas sin hoja (reformar, añadir una tradición, hibridar, divergir) no se leen: son la fase
siguiente. Los widgets de una hoja corren su ciclo una vez al crearse aunque no se vean y la reforma (`Culture.GetReformation`),
la cabeza, la fascinación, la difusión y la predicción pueden no existir: todos van en contextos `lazy` con su condición.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import courtier_item as card
import main_tab_sheet
from gui_expr import YES, num, size, whole
from sheet_engine import Act, Category, NestedRows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join
from gui_text import t

SPEC = campaign_sheets.spec('culture')
SOURCE = 'game/gui/window_culture.gui'
ROOT = 'culture_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'CultureWindow'
C = 'Culture'
PLAYER_CULTURE = 'GetPlayer.GetCulture'
OWN = f'ObjectsEqual({C}.Self, {PLAYER_CULTURE})'
text = card.text
CLOSE = (f'{W}.Close',)
FOLDS = 16
FOLD = f"Concatenate('aac_cu_fold_', IntToString(PdxGuiWidget.GetIndexInDataModel))"


def after(prefix: str, value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


def percent(value: str) -> str:
    """«|%/0»: el juego compara la aceptación con 100 (window_county_view.gui) y la formatea con «%»: la escala ya es de 0 a 100."""
    return join([whole(value), "'%'"])


def signed(value: str) -> str:
    """«|2+=»: el cambio con signo y dos decimales («+0,25»)."""
    hundredths = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    magnitude = f'Abs_int32({hundredths})'
    return join([f"Select_CString(LessThan_int32({hundredths}, '(int32)0'), '-', '+')",
                 f"IntToString(Divide_int32({magnitude}, '(int32)100'))", t('decimal'),
                 f"Select_CString(LessThan_int32(Modulo_int32({magnitude}, '(int32)100'), '(int32)10'), '0', '')",
                 f"IntToString(Modulo_int32({magnitude}, '(int32)100'))"])


# --- Tradiciones y pilares: el orden de la ventana (título, pilares, tradiciones, botones y líder cultural) ---
ACCEPTANCE = f'{C}.GetAcceptance({PLAYER_CULTURE})'
DIFF = f'{C}.GetAcceptanceDiff({PLAYER_CULTURE})'
HEADING = Scalar('name', join([text('Cultura '), f'{C}.GetNameNoTooltip', after('. ', f'{C}.GetPlayerRelationString'),
                               after('. ', f'{C}.GetCreationString')]),
                 detail=join([num(f'{C}.GetNumberOfCharacters'), text(' personajes en '), num(f'{C}.GetNumberOfCounties'),
                              text(' condados. '), num(f'{C}.GetNumberOfRulers'), text(' gobernantes')]))
BACK = Scalar('back', text('Volver a la vista anterior. Intro: volver'), 'HasViewHistory', 'GetViewHistoryTooltip',
              action=Act('OpenFromViewHistory', reread=False))
ACCEPTANCE_ROW = Scalar(
    'acceptance', join([text('Aceptación: '), percent(ACCEPTANCE),
                        f"Select_CString(NotEqualTo_CFixedPoint({DIFF}, '(CFixedPoint)0'), Concatenate(', variación ', {signed(DIFF)}), '')"]),
    f'Not({OWN})',
    join([text('Aceptación cultural: '), percent(ACCEPTANCE), text('. Aceptación mutua entre la '), f'{PLAYER_CULTURE}.GetNameNoTooltip',
          text(' y la '), f'{C}.GetNameNoTooltip', text('. '), f'{C}.GetYearlyAcceptanceChangeDesc({PLAYER_CULTURE})', text('. '), f'{C}.GetAcceptanceBaselineDesc({PLAYER_CULTURE})',
          text('. '), f'{C}.GetAcceptanceChangelog({PLAYER_CULTURE})']))
PILLAR = 'CulturePillar'
PILLAR_DETAIL = join([f'{PILLAR}.GetEffectDescription({C}.Self)',
                      f"Select_CString({PILLAR}.HasEffectDescription({C}.Self), '. ', '')", f'{PILLAR}.GetDescription({C}.Self)'])
HERITAGE_NOTE = (f"Select_CString(ObjectsEqual({PLAYER_CULTURE}.GetHeritage, {PILLAR}.Self), ', la tuya', ', distinta de la tuya')")
LANGUAGE_NOTE = (f"Select_CString(ObjectsEqual({PLAYER_CULTURE}.GetLanguage, {PILLAR}.Self), ', tu idioma nativo', ', distinto del tuyo')")
COURT_NOTE = f"Select_CString(ObjectsEqual(GetPlayer.GetCourtLanguage, {PILLAR}.Self), ', el idioma de tu corte', '')"
ETHOS = Scalar('ethos', join([text('Etos: '), f'{PILLAR}.GetNameNoTooltip']), YES, PILLAR_DETAIL, context=f'{C}.GetEthos')
PILLARS_HEADER = Scalar('pillars_header', text('Pilares culturales'))
HERITAGE = Scalar('heritage', join([text('Herencia '), f'{PILLAR}.GetNameNoTooltip', HERITAGE_NOTE]), YES,
                  join([f"Select_CString(ObjectsEqual({PLAYER_CULTURE}.GetHeritage, {PILLAR}.Self), Localize('CULTURE_PILLAR_TOOLTIP_HERITAGE_SAME'), "
                        "Localize('CULTURE_PILLAR_TOOLTIP_HERITAGE_DIFF'))", text('. '), "Localize('CULTURE_PILLAR_TOOLTIP_HERITAGE_EFFECT')",
                        text('. '), PILLAR_DETAIL]), context=f'{C}.GetHeritage')
LANGUAGE = Scalar('language', join([text('Idioma de la cultura '), f'{PILLAR}.GetNameNoTooltip', LANGUAGE_NOTE, COURT_NOTE]), YES,
                  join(["Localize('CULTURE_PILLAR_TOOLTIP_LANGUAGE_EFFECT')", text('. '), PILLAR_DETAIL]), context=f'{C}.GetLanguage')
MARTIAL = Scalar('martial', join([text('Marcialidad: '), f'{PILLAR}.GetNameNoTooltip']), "HasDlcFeature('diverge_culture')", PILLAR_DETAIL,
                 context=f'{C}.GetMartial')
AESTHETICS = Scalar('aesthetics', join([text('Estética '), f'{C}.GetNameNoTooltip']), YES, join([
    text('Tradición de nombres: '), f'{C}.GetNamingListName', text('. Arquitectura: '), f'{C}.GetBuildingGfxName', text('. Moda: '),
    f'{C}.GetClothingGfxName', text('. Escudo de armas: '), f'{C}.GetCoAGfxName', text('. Equipo militar: '), f'{C}.GetUnitGfxName',
    text('. Estilo de nombres: '), f'{C}.GetNamingAestheticName']))
TRADITIONS = f'{C}.GetTraditions'
TRADITIONS_HEADER = Scalar('traditions_header', join([text('Tradiciones: '), num(size(TRADITIONS)), text('/'),
                                                      num(f'{C}.GetMaxNumberOfTraditions')]),
                           detail=f'{C}.GetMaxNumberOfTraditionsBreakdown')
TRADITION = 'CultureTradition'
TRADITION_ROWS = NestedRows(
    'traditions', f'{W}.GetCultureTraditions', f'{TRADITION}.GetNameNoTooltip', None,
    detail=join([f'{TRADITION}.GetEffectDescription({C}.Self)', text('. '), f'{TRADITION}.GetDescription({C}.Self)']),
    context='GuiCultureTradition.GetTradition', visible='Not(GuiCultureTradition.IsEmpty)', numbered=False)
REFORM = Scalar('reform', join([text('Reforma de la cultura en curso. Se impondrá en '), f'{C}.GetReformation.GetTimeLeft']),
                f'{C}.IsReforming', f'{C}.GetReformation.GetProgressBreakdown', context=f'{C}.GetReformation', lazy=True)

# Los botones de la ventana que abren otra ventana (sin lectura todavía: el juego avisa al abrirse) y, como el original, cierran esta.
CLOSE_AFTER = (f'{W}.Close',)
HYBRID_BASE = f"And(And(HasDlcFeature('hybridize_culture'), Not({OWN})), GetPlayer.IsValid)"
PLAYER_CHILD = f'{PLAYER_CULTURE}.IsChildOf({C}.Self)'
CULTURE_CHILD = f'{C}.IsChildOf({PLAYER_CULTURE})'
SAME_HERITAGE = f'ObjectsEqual({C}.GetHeritage, {PLAYER_CULTURE}.GetHeritage)'
NO_HYBRID = (
    Scalar('no_hybrid_parent', "Localize('NO_HYBRIDIZE_INFO_PARENT')", f'And({HYBRID_BASE}, {PLAYER_CHILD})'),
    Scalar('no_hybrid_child', "Localize('NO_HYBRIDIZE_INFO_CHILD')", f'And({HYBRID_BASE}, {CULTURE_CHILD})'),
    Scalar('no_hybrid_heritage', "Localize('NO_HYBRIDIZE_INFO_HERITAGE')",
           f'And({HYBRID_BASE}, And({SAME_HERITAGE}, And(Not({PLAYER_CHILD}), Not({CULTURE_CHILD}))))'))
CAN_HYBRIDIZE = f'{PLAYER_CULTURE}.CanHybridize({C}.Self)'
HYBRIDIZE = Scalar(
    'hybridize', join([text('Formar cultura híbrida'), f"Select_CString({CAN_HYBRIDIZE}, '. Intro: abrir', '. No disponible')"]),
    f'And({HYBRID_BASE}, And(Not({SAME_HERITAGE}), And(Not({PLAYER_CHILD}), Not({CULTURE_CHILD}))))',
    join([text('Formar una cultura híbrida en una combinación de aspectos de las culturas '), f'{PLAYER_CULTURE}.GetNameNoTooltip',
          text(' y '), f'{C}.GetNameNoTooltip', text('. '), f'{PLAYER_CULTURE}.GetHybridizationBlockers({C}.Self)']),
    action=Act(f'{C}.OpenHybridizationWindow', enabled=CAN_HYBRIDIZE, reason=f'{PLAYER_CULTURE}.GetHybridizationBlockers({C}.Self)',
               reread=False, then=CLOSE_AFTER))
ADD_TRADITION = Scalar(
    'add_tradition', join([text('Crear tradición'), f"Select_CString({C}.CanAddTradition, '. Intro: abrir', '. No disponible')"]),
    f"And(ObjectsEqual({C}.GetCultureHead.Self, GetPlayer.Self), Not(HasDlcFeature('reform_culture')))",
    join([text('Añadir una tradición nueva a la cultura '), f'{C}.GetNameNoTooltip', text('. '), f'{C}.GetAddTraditionBlockers']),
    action=Act(f'{C}.OpenAddTraditionWindow', enabled=f'{C}.CanAddTradition', reason=f'{C}.GetAddTraditionBlockers', reread=False))
DIVERGE = Scalar(
    'diverge', join([text('Divergir cultura'), f"Select_CString({PLAYER_CULTURE}.CanDiverge, '. Intro: abrir', '. No disponible')"]),
    f"And({OWN}, HasDlcFeature('diverge_culture'))",
    join([text('Difiere de la cultura '), f'{C}.GetNameNoTooltip', text(' al crear una nueva cultura divergente. '),
          f'{PLAYER_CULTURE}.GetDivergenceBlockers']),
    action=Act(f'{C}.OpenDivergenceWindow', enabled=f'{PLAYER_CULTURE}.CanDiverge', reason=f'{PLAYER_CULTURE}.GetDivergenceBlockers',
               reread=False, then=CLOSE_AFTER))

# El líder cultural está debajo de los botones en las dos pestañas: dos copias con claves distintas.
HEAD = 'Character'
HEAD_INFO = join([
    f"Select_CString({OWN}, {W}.GetCultureHeadInfo({HEAD}.Self), '')",
    f"Select_CString(And({OWN}, {W}.ShouldShowMyCultureInfo), Concatenate('. ', {W}.GetMyCultureInfo(GetPlayer.Self)), '')",
    f"Select_CString(And(Not({OWN}), Not(ObjectsEqual({C}.GetCultureHead.Self, GetPlayer.Self))), "
    f"Localize('CULTURE_WINDOW_NOT_CULTURE_HEAD_INFO'), '')"])


def head_rows(suffix: str) -> tuple[Scalar, Scalar]:
    row = Scalar(
        'head' + suffix, join([text('Líder cultural: '), f'{HEAD}.GetUINameNoTooltip', text(', '), card.years(f'{HEAD}.GetAge'),
                               card.dead(), after('. ', HEAD_INFO), text('. Intro: abrir su ficha')]),
        f'{C}.HasCultureHead', f'{HEAD}.GetRelationToStringExtended(GetPlayer)', person=HEAD, person_then=CLOSE,
        context=f'{C}.GetCultureHead', lazy=True)
    none = Scalar('no_head' + suffix, join(["Localize('CULTURE_WINDOW_NO_HEAD')", after('. ', f'{C}.GetNoHeadReason')]),
                  f'And(Not({W}.IsInReformationMode), Not({C}.HasCultureHead))')
    return row, none


OVERVIEW = (HEADING, BACK, ACCEPTANCE_ROW, ETHOS, PILLARS_HEADER, HERITAGE, LANGUAGE, MARTIAL, AESTHETICS, TRADITIONS_HEADER,
            TRADITION_ROWS, REFORM, *NO_HYBRID, HYBRIDIZE, ADD_TRADITION, DIVERGE, *head_rows(''))

# --- Innovaciones ---
INNOVATION = 'CultureInnovation'
INNOVATION_NAME = join([f'{INNOVATION}.GetNameNoTooltip',
                        f"Select_CString(Not(EqualTo_string({INNOVATION}.GetNameNoTooltip, {INNOVATION}.GetType.GetName)), "
                        f"Concatenate(' (', Concatenate({INNOVATION}.GetType.GetName, ')')), '')"])
SELECTED_ERA = f'{W}.GetSelectedCultureEra'
SHOW_ERA = f'Not(ObjectsEqual({SELECTED_ERA}.GetCultureEra.Self, {INNOVATION}.GetCultureEra.Self))'
PROGRESS = join([text('progreso '), whole(f'{INNOVATION}.GetProgress'), text('%')])
INNOVATION_DETAIL = join([
    f'{INNOVATION}.GetType.GetDescription', text('. '), f"{INNOVATION}.GetType.GetEffectsDesc({PLAYER_CULTURE}, GetPlayer)",
    f"Select_CString(StringIsEmpty({INNOVATION}.GetBonusProgressDescription), '', Concatenate('. ', {INNOVATION}.GetBonusProgressDescription))",
    f"Select_CString(And(Not({INNOVATION}.IsActive), Not({INNOVATION}.CanGainProgress)), "
    f"Concatenate('. ', {INNOVATION}.GetCantGainProgressReason), '')"])
INNOVATION_TITLE = Scalar('innovations_title', join([text('Innovaciones de la cultura '), f'{C}.GetNameNoTooltip', text(' por era')]))
FASCINATION_ROW = Scalar(
    'fascination', join([text('Fascinación actual: '), INNOVATION_NAME, f"Select_CString({SHOW_ERA}, Concatenate(', era ', "
                                                                      f"{INNOVATION}.GetCultureEra.GetName), '')", text(', '), PROGRESS]),
    f'{C}.HasFascination', INNOVATION_DETAIL, context=f'{C}.GetFascination', lazy=True)
NO_FASCINATION = Scalar('no_fascination', text('Sin fascinación actual'), f'Not({C}.HasFascination)')
SPREAD_ROW = Scalar(
    'spread', join([text('Difusión cultural actual: '), INNOVATION_NAME, f"Select_CString({SHOW_ERA}, Concatenate(', era ', "
                                                                         f"{INNOVATION}.GetCultureEra.GetName), '')", text(', '), PROGRESS,
                    f"Select_CString({INNOVATION}.HasSpreadMarker, Concatenate(', desde la cultura ', "
                    f"{C}.GetSpreadingCulture.GetNameNoTooltip), '')"]),
    f'{C}.HasSpread', INNOVATION_DETAIL, context=f'{C}.GetSpread', lazy=True)
NO_SPREAD = Scalar('no_spread', text('Sin difusión cultural actual'), f'Not({C}.HasSpread)')
NEXT_SPREAD = Scalar(
    'next_spread', join([text('La próxima difusión probablemente sea '), f'{INNOVATION}.GetName', text(', de la cultura '),
                         f'{W}.GetNextSpreadCulture.GetName']),
    f'{W}.CanPredictNextSpread', INNOVATION_DETAIL, context=f'{W}.GetNextSpreadInnovation', lazy=True)
ERA = 'CultureEra'
ERA_TYPE = f'{ERA}.GetType'
ERA_TEXT = join([f'{ERA}.GetNameNoTooltip', f"Select_CString({ERA}.IsActive, ', alcanzada', ', aún no alcanzada')", text(', '),
                 num(f'{ERA}.GetNumberOfActiveInnovations'), text(' de '), num(f'{ERA}.GetNumberOfInnovations'), text(' innovaciones'),
                 f"Select_CString(GuiCultureEra.IsSelected, '. Seleccionada', '. Intro: ver sus innovaciones')"])
ERA_DETAIL = join([
    f'{ERA_TYPE}.GetDescription', text('. '), f'{ERA_TYPE}.GetEffectsDesc({ERA}.GetCulture, GetPlayer)',
    f"Select_CString({ERA}.IsActive, '', Concatenate('. Los ', Concatenate({ERA}.GetCulture.GetCollectiveNounNoTooltip, "
    f"Concatenate(' aún no han alcanzado la era ', {ERA}.GetNameNoTooltip))))",
    f"Select_CString(And(Not({ERA}.IsActive), Not({ERA}.CanGainProgress)), Concatenate('. ', {ERA}.GetCantGainProgressReason), '')",
    f"Select_CString(And(Not({ERA}.IsActive), {ERA}.CanGainProgress), Concatenate('. ', {ERA}.GetProgressAndGainBreakdown), '')"])
ERA_ROWS = NestedRows(
    'eras', f'{W}.GetCultureEras', ERA_TEXT, None, detail=ERA_DETAIL, context='GuiCultureEra.GetCultureEra',
    action=Act('GuiCultureEra.Select', said=join([text('Era '), f'{ERA}.GetNameNoTooltip', text(' seleccionada')])))

# --- Contenido de la era seleccionada (debajo de la lista de eras) ---
SELECTED = f'{SELECTED_ERA}.GetCultureEra'
ERA_NOTE = Scalar(
    'era_note', join([text('Era '), f'{ERA}.GetNameNoTooltip',
                      f"Select_CString({ERA_TYPE}.IsInvalidForPlayerGovernment, Concatenate('. Como tu gobierno es ', "
                      f"Concatenate(GetPlayer.GetGovernment.GetName, ', el progreso de la fascinación será muy lento')), '')",
                      f"Select_CString({ERA}.IsActive, '', Concatenate('. Los ', Concatenate({ERA}.GetCulture.GetCollectiveNounNoTooltip, "
                      f"Concatenate(' aún no han alcanzado esta era', Select_CString({ERA_TYPE}.IsInvalidForPlayerGovernment, "
                      "'. No pueden alcanzarla', '')))))"]),
    detail=ERA_DETAIL, context=SELECTED)
GROUP = 'GuiCultureEraGroup'
CHILD = 'GuiCultureInnovation'
CAN_SELECT = f'And({INNOVATION}.CanPlayerSetAsFascination, Not({INNOVATION}.IsFascination))'
STATE = (f"Select_CString({INNOVATION}.IsFascination, ', fascinación actual', Select_CString({INNOVATION}.IsActive, ', desbloqueada', "
         f"Concatenate(', ', {INNOVATION}.GetInnovationState)))")
ERA_GROUPS = NestedRows(
    'era_groups', f'{SELECTED_ERA}.GetCultureEraGroups', join([f'{GROUP}.GetName', text(' ('), num(size(f'{GROUP}.GetInnovations')),
                                                               text(' innovaciones)')]),
    f'{GROUP}.GetInnovations', visible=f'{GROUP}.HasInnovations', numbered=False, lazy=True,
    expanded=f'Not(GetVariableSystem.Exists({FOLD}))', toggle=f'GetVariableSystem.Toggle({FOLD})',
    child_context=f'{CHILD}.GetCultureInnovation', child_lazy=True,
    child_variants=(
        Variant(f'{INNOVATION}.HasSpreadMarker',
                join([INNOVATION_NAME, STATE, text(', '), PROGRESS, f"Concatenate(', difundiéndose desde ', {C}.GetSpreadingCulture.GetNameNoTooltip)",
                      f"Select_CString({CAN_SELECT}, '. Ctrl+Intro: elegir como fascinación', '')"]), INNOVATION_DETAIL),
        Variant(f'Not({INNOVATION}.HasSpreadMarker)',
                join([INNOVATION_NAME, STATE, text(', '), PROGRESS,
                      f"Select_CString({CAN_SELECT}, '. Ctrl+Intro: elegir como fascinación', '')"]), INNOVATION_DETAIL)),
    child_ctrl=(Act(f'{INNOVATION}.SelectAsFascination', enabled=CAN_SELECT,
                    reason=join([f"Select_CString({INNOVATION}.IsFascination, 'Ya es la fascinación actual', "
                                 f"Select_CString({INNOVATION}.IsActive, 'Ya está desbloqueada', "
                                 "'Solo el cabeza de la cultura puede elegir la fascinación'))"]),
                    said=join([text('Fascinación: '), INNOVATION_NAME])),))
INNOVATIONS = (INNOVATION_TITLE, ERA_ROWS, FASCINATION_ROW, NO_FASCINATION, SPREAD_ROW, NO_SPREAD, NEXT_SPREAD, ERA_NOTE,
               ERA_GROUPS, *head_rows('_innovations'))

CATEGORIES = (
    Category('overview', text('Tradiciones y pilares'), OVERVIEW),
    Category('innovations', join([text('Innovaciones ('), f'{C}.GetCultureEra.GetNameNoTooltip', text(')')]), INNOVATIONS,
             empty=text('Sin innovaciones.')),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_culture_sheet', identity=f'UIntToString({C}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    section_edges=True)
VARIABLES = SHEET.variables() + tuple(f'aac_cu_fold_{n}' for n in range(FOLDS))
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetCultureTraditions]"', f'datamodel = "[{W}.GetCultureEras]"',
           'datamodel = "[GuiCultureEra.GetCultureEraGroups]"', 'datamodel = "[GuiCultureEraGroup.GetInnovations]"',
           'text = "CULTURE_WINDOW_CULTURE"', 'onclick = "[CultureInnovation.SelectAsFascination]"',
           'on_finish = "[GuiCultureEra.Select]"', 'text = "CULTURE_VIEW_ACCEPTANCE"')


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella."""
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro en F1 sobre «Cultura» (ficha, lista de eras y grupos de innovaciones)',
        'confirm': 'Ctrl+Intro (elegir una innovación como fascinación si eres el cabeza de la cultura)',
        'close': 'Escape (nativo)'})
