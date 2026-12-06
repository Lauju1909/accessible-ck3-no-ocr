"""Pacto de vasallaje: niveles, derechos y previsualización nativos (0.5.9)."""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from breakdown_parts import Breakdowns
from gui_expr import signed
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join
from gui_text import t

SPEC = campaign_sheets.spec('vassal_contract')
SOURCE = 'game/gui/interaction_modify_vassal_window.gui'
ROOT = 'modify_vassal_contract_interaction_window'
W = 'ModifySubjectContractInteractionWindow'
I = parts.W
O = 'ModifySubjectContractInteractionWindowObligationLevelOption'
PREVIEW = f'{W}.GetContractPreview'
SUBJECT = f'{PREVIEW}.GetSubject'
TITLE = join(["'Pacto de '", f'{PREVIEW}.GetContractGroup.GetName', "'. '", f'{SUBJECT}.GetUINameNoTooltip'])
TOOLTIP = f'{W}.GetObligationLevelTooltipFor({O}.Self)'
ENABLED = f'{W}.IsObligationLevelEnabled({O}.Self)'
LEVEL_TEXT = join([f'{O}.GetName',
                   f"Select_CString({W}.IsCurrentObligationLevel({O}.Self), ', actual', '')",
                   f"Select_CString({W}.IsObligationLevelSelected({O}.Self), ', seleccionado', '')",
                   f"Select_CString({ENABLED}, '', ', no disponible')"])
SELECT = Act(f'{W}.SelectObligationLevel({O}.Self)', enabled=ENABLED, reason=TOOLTIP)
MAJOR = NestedRows(
    'major', f'{W}.AccessObligationLevelLineTrees', 'ObligationContainerData.GetName',
    'ObligationLevelLineTree.AccessItems', LEVEL_TEXT,
    context='ObligationLevelLineTree.GetContainerData', child_context='ObligationLevelLineItem.AccessItem',
    visible=f'ObligationContainerData.ShouldShow({PREVIEW})',
    child_detail=TOOLTIP, child_action=SELECT, numbered=False)
SPECIAL = NestedRows(
    'special', f'{W}.AccessObligationLevelRadioButtons', 'ObligationContainerData.GetName',
    'ObligationLevelRadioButtons.Access', LEVEL_TEXT,
    context='ObligationLevelRadioButtons.GetContainerData',
    visible=f'ObligationContainerData.ShouldShow({PREVIEW})',
    child_visible=f'{W}.IsObligationLevelVisible({O}.Self)',
    child_detail=TOOLTIP, child_action=SELECT, numbered=False)
RIGHTS = NestedRows(
    'rights', f'{W}.AccessObligationLevelCheckboxes',
    join(['ObligationContainerData.GetName', "': '", LEVEL_TEXT,
          f"Select_CString({W}.IsObligationLevelSelected({O}.Self), ', activado', ', desactivado')"]), None,
    context=('ObligationLevelCheckbox.GetContainerData', "ObligationLevelCheckbox.GetLevel('(int32)1')"),
    visible=f'ObligationContainerData.ShouldShow({PREVIEW})', detail=TOOLTIP, numbered=False,
    action=Act(f'{W}.SelectObligationLevel(ObligationLevelCheckbox.GetLevel(ObligationLevelCheckbox.GetUnselectedLevelIndex))',
               then=('ObligationLevelCheckbox.ToggleSelection',), enabled=ENABLED, reason=TOOLTIP))
BD = Breakdowns('aac_vc_ex_', ('tax', 'levies', 'opinion'))


def taxes(value: str) -> str:
    """Formato nativo |=2: signo y dos decimales, sin perder las centésimas."""
    cents = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    fraction = f"Modulo_int32(Abs_int32({cents}), '(int32)100')"
    return join([f"Select_CString(LessThan_int32({cents}, '(int32)0'), '-', '+')",
                 f"IntToString(Divide_int32(Abs_int32({cents}), '(int32)100'))", t('decimal'),
                 f"Select_CString(LessThan_int32({fraction}, '(int32)10'), '0', '')", f'IntToString({fraction})'])


def contribution(key: str, label: str, value: str, source: str, shown: str) -> tuple[Scalar, NestedRows]:
    return (Scalar(key, join([f"'{label}: '", value, BD.hint(key)]), available=shown,
                   action=BD.act(key)), BD.rows(key, source, available=shown))


class ContractSheet(Sheet):
    def window_widgets(self, session: str) -> str:
        # La raíz nativa no tiene contexto: los tres datacontext están en window_content.
        return f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            datacontext = "[{W}.GetCharacterInteractionConfirmationWindow]"
            datacontext = "[{PREVIEW}]"
            datacontext = "[{I}.GetRecipient]"
            {super().window_widgets(session)}
        }}'''


CATEGORIES = (
    Category('obligations', "'Obligaciones y derechos'", (
        Scalar('heading', TITLE, detail=f'{I}.GetInteractionTooltip'), MAJOR, SPECIAL, RIGHTS,
        Scalar('signatures', join(["'Señor: '", f'{PREVIEW}.GetLiege.GetUINameNoTooltip',
                                   "'. Vasallo: '", f'{SUBJECT}.GetUINameNoTooltip'])),
        Scalar('reset', "'Reiniciar. Intro'", action=Act(f'{W}.ResetToCurrent',
               enabled=f'Not({W}.IsPreviewSameAsCurrent)', reason="'Ya es el pacto actual.'")),
    )),
    Category('result', "'Resultado del pacto'", (
        Scalar('profile', TITLE),
        Scalar('not_rightful', "'No eres su señor legítimo.'",
               f'Not(Or({W}.IsRightfulLiege, {PREVIEW}.IsTributary))'),
        Scalar('no_effects', "'Este es el pacto de vasallaje actual y sus obligaciones.'",
               f'Not({I}.GetEffectsDescription.GetDisplayedEffects.HasAnyEffects)'),
        *parts.effects("'(bool)yes'"),
        *contribution('tax', 'Nivel de impuestos', taxes(f'{W}.GetContractPreviewCachedTax'),
                      f'{W}.GetContractPreviewTaxBreakdown', f'{W}.HasContractTaxObligations'),
        *contribution('levies', 'Nivel de levas', f'{W}.GetContractPreviewCachedLeviesFormatted',
                      f'{W}.GetContractPreviewLeviesBreakdown', f'{W}.HasContractLevyObligations'),
        *contribution('opinion', 'Opinión', signed(f'{PREVIEW}.GetSubjectOpinionModification'),
                      f'{W}.GetContractPreviewOpinionBreakdown', f'Not({SUBJECT}.IsLocalPlayer)'),
        parts.options(),
        Scalar('once', "Localize('NON_FEUDAL_VASSAL_CONTRACT_OBLIGATION_ONLY_ONCE')",
               f'And(ObjectsEqual(GetPlayer, {PREVIEW}.GetLiege), {SUBJECT}.GetGovernment.IsType(\'feudal_government\'))'),
        parts.send(),
    )),
)
SHEET = ContractSheet(
    **sheet_options(SPEC), root=W, root_widget='aac_vassal_contract_sheet', identity=f'UIntToString({SUBJECT}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=2, notices=('', 'open', 'category', 'native', 'nativekey'),
    confirm=(parts.send_act(f'{W}.Send'),), ceded=(f'[{W}.Send]',))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),) + BD.variables
MARKERS = (f'onclick = "[{W}.Send]"', f'onclick = "[{W}.ResetToCurrent]"',
           f'datacontext = "[{PREVIEW}]"', f'datamodel = "[{W}.AccessObligationLevelLineTrees]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (elegir nivel, alternar derecho o anzuelo, desplegar desglose, reiniciar)',
        'confirm': 'Ctrl+Intro (modificar pacto)', 'close': 'Escape (nativo)'}, layouts=['default'])
