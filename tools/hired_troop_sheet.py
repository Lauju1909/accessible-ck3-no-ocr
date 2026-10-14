"""Detalle de tropas contratables (hired_troop_detail_view) con el motor de hojas (0.4.4, AACHT1).

Compañía de mercenarios, orden militar o gobernante contratable. Se abre con Intro sobre su
fila en F3 (ToggleMercenaryCompanyDetailView u OpenHireableRulerDetailView, los clics de la
fila nativa; las órdenes militares no tienen detalle en el juego: Intro abre su título). Lo de la vista nativa: nombre,
soldados y estado; su líder (capitán, gran maestre o gobernador; Intro abre su ficha);
«Contratar», o con la compañía ya contratada «Reclutar» y «Prorrogar» (y en los ejércitos
administrativos devolver o reclamar las tropas) con Ctrl+Intro; origen (cultura y capital,
ubicación del gobernante), coste y contrato (tiempo que queda); y los regimientos (Mayús+V: estadísticas).

Contratar como la ventana nativa: compañías y órdenes con HiredTroopItem.Hire (CanBeHired);
los gobernantes contratables, con la interacción hire_laamp_mercenaries_interaction (no con
Hire: su botón nativo es la interacción).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num
from maa_stats import stats
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('hired_troop')
SOURCE = 'game/gui/window_hired_troops_detail.gui'
ROOT = 'hired_troop_detail_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'HiredTroopDetailView'
H = 'HiredTroopItem'
RULER = f'{H}.GetHireableRuler'
LAAMP = "'hire_laamp_mercenaries_interaction'"
LEADER = f'{H}.GetTitle.GetHolder'
STATUS = (f"Select_CString({H}.IsHiredByPlayer, Localize('MV_MERCENARIES_STATUS_COMMANDED'), "
          f"Select_CString({H}.IsHired, Localize('HIRED_TROOPS_VIEW_NOT_AVAILABLE'), Localize('MV_MERCENARIES_STATUS_AVAILABLE')))")
TITLE = join([f'{H}.GetNameNoTooltip', "', '", num(f'{H}.GetCurrentSoldiers'), "' soldados, '", STATUS])
LEADER_LABEL = (f"Select_CString({H}.IsHolyOrder, Localize('HIRED_TROOPS_VIEW_HO_GRANDMASTER_LABEL'), "
                f"Select_CString({H}.IsAdministrativeArmy, Localize('HIRED_TROOPS_VIEW_AA_GOVERNOR_LABEL'), "
                f"Localize('HIRED_TROOPS_VIEW_MC_CAPTAIN_LABEL')))")
HIRE_BY_FUNCTION = (f'And({H}.CanBeHired, Or(Not(Or({H}.IsHireableRuler, {H}.IsAdministrativeArmy)), '
                    f'And({H}.IsAdministrativeArmy, GetPlayer.IsIndependentRuler)))')
HIRE_BY_INTERACTION = f'And({H}.IsHireableRuler, {RULER}.IsPlayerInteractionValid({LAAMP}))'
CAN_HIRE = f'Or({HIRE_BY_FUNCTION}, {HIRE_BY_INTERACTION})'
REASON = (f'Select_CString({H}.IsHireableRuler, {RULER}.GetPlayerInteractionTooltip({LAAMP}), {H}.GetHireTooltip)')
HIRE_TEXT = join(["'Contratar'", f"Select_CString({CAN_HIRE}, ': Ctrl+Intro', Concatenate('. No disponible: ', {REASON}))"])
SAID = join(["'Contratando: '", f'{H}.GetNameNoTooltip'])
HIRE = (Act(f'{H}.Hire', enabled=HIRE_BY_FUNCTION, reason=REASON, said=SAID),
        Act(f'{RULER}.OpenPlayerInteraction({LAAMP})', enabled=HIRE_BY_INTERACTION, reason=REASON, reread=False))
# Con la compañía ya contratada: reclutarla (botón primario nativo RaiseMercenaryCompany).
COMPANY = f'{H}.GetMercenaryCompany'
CAN_RAISE = f'And({COMPANY}.IsHiredByLocalPlayer, {COMPANY}.CanBeRaised)'
RAISE_TEXT = join(["Localize('RAISE_HIRED_TROOP')", f"Select_CString({CAN_RAISE}, ': Ctrl+Intro', ': no disponible ahora')"])
# Ejércitos administrativos: devolver o reclamar las tropas del título (botones nativos).
RETURN_TEXT = join(["Localize('HIRED_TROOPS_VIEW_RETURN')", "': Ctrl+Intro'"])
RECLAIM = "'request_title_troops_back_interaction'"
RECLAIM_TEXT = join(["Localize('HIRED_TROOPS_VIEW_RECLAIM')",
                     f"Select_CString({LEADER}.IsPlayerInteractionValid({RECLAIM}), ': Ctrl+Intro', "
                     f"Concatenate('. No disponible: ', {LEADER}.GetPlayerInteractionTooltip({RECLAIM})))"])
# 0.4.4 (run 88c65d4c): lo que la ventana nativa enseña y la hoja no leía. Cabecera de cada tipo
# (vbox_*_header_details): cultura y capital de la compañía, gobernante y ubicación, ejército
# administrativo. Coste (HIRED_TROOPS_VIEW_MC_HIRE_INFO, HR_COST_INFO, REASSIGN_COST) y, con la
# compañía contratada, «Contratadas por ti», el tiempo que queda y «Prorrogar» (extend_area).
# Cada dato en su elemento con su condición: Select_CString no cortocircuita y la compañía de
# un gobernante es nula.
ORIGIN = join(["'Compañía mercenaria '", f'{COMPANY}.GetCulture.GetName', "'. Capital: '", f'{COMPANY}.GetHomeCounty.GetNameNoTier'])
RULER_ORIGIN = join([f'{RULER}.GetShortUINameNoTooltip', "'. Ubicación: '", f'{RULER}.GetCapitalLocation.GetName'])
ADMIN_ORIGIN = join(["'Ejército de '", f'{H}.GetAdministrativeTitle.GetNameNoTierNoTooltip'])
CONTRACT = join([f'{COMPANY}.GetCostDesc', "' por un contrato de '", f'{COMPANY}.GetHireDurationDesc'])
COMPANY_COST = join([f"Select_CString({H}.IsHiredByPlayer, Concatenate(Localize('HIRED_TROOPS_VIEW_HIRED_BY_ME_LEFT'), "
                     f"Concatenate(' quedan ', Concatenate({COMPANY}.GetHiredTimeLeft, '. '))), '')", CONTRACT])
RULER_COST = join(["'Coste de contratación: '", f'{H}.GetHireableRulerCost'])
ADMIN_COST = join(["'Coste: '", f'{H}.GetAdminReassignCost'])
EXTEND_TEXT = join(["Localize('HIRED_TROOPS_VIEW_MC_EXTEND')",
                    f"Select_CString({H}.CanBeExtended, ': Ctrl+Intro', Concatenate('. No disponible: ', {H}.GetExtendTooltip))"])
REG = 'HiredTroopRegiment'
REGIMENT = join([f"Select_CString({REG}.IsLevies, Localize('LEVIES_LABEL'), {REG}.GetMenAtArmsType.GetNameNoTooltip)", "': '",
                 num(f'{REG}.GetCurrentSoldiers'), "' de '", num(f'{REG}.GetTotalSoldiers')])
CATEGORIES = (
    Category('troop', f'{H}.GetNameNoTooltip', (
        Scalar('title', TITLE, detail=f'{H}.GetHireTooltip'),
        Scalar('origin', ORIGIN, f'{H}.IsMercenaryCompany'),
        Scalar('ruler_origin', RULER_ORIGIN, f'{H}.IsHireableRuler'),
        Scalar('admin_origin', ADMIN_ORIGIN, f'{H}.IsAdministrativeArmy'),
        Scalar('leader', join([LEADER_LABEL, "': '", f'{LEADER}.GetUINameNoTooltip']), f'{LEADER}.IsValid', person=LEADER),
        Scalar('company_cost', COMPANY_COST, f'{H}.IsMercenaryCompany'),
        Scalar('ruler_cost', RULER_COST, f'And({H}.IsHireableRuler, Not({H}.IsHiredByPlayer))'),
        Scalar('admin_cost', ADMIN_COST, f'And({H}.IsAdministrativeArmy, And(GetPlayer.IsIndependentRuler, Not({H}.IsHiredByPlayer)))',
               detail=f'{H}.GetAdminReassignCostTooltip'),
        Scalar('hire', HIRE_TEXT, f'Not({H}.IsHiredByPlayer)', detail=REASON, ctrl=HIRE),
        Scalar('raise', RAISE_TEXT, f'And({H}.IsMercenaryCompany, {H}.IsHiredByPlayer)',
               ctrl=(Act(f'RaiseMercenaryCompany({COMPANY}.Self)', enabled=CAN_RAISE, said="Localize('RAISE_HIRED_TROOP')"),)),
        Scalar('extend', EXTEND_TEXT, f'And({H}.IsMercenaryCompany, {H}.IsHiredByPlayer)', detail=f'{H}.GetExtendTooltip',
               ctrl=(Act(f'{H}.Extend', enabled=f'{H}.CanBeExtended', reason=f'{H}.GetExtendTooltip',
                         said="'Contrato prorrogado'"),)),
        Scalar('return', RETURN_TEXT, f'And(And({H}.IsAdministrativeArmy, {H}.IsHiredByPlayer), {H}.GetTitle.CanReturnTitleMaaToOwner)',
               ctrl=(Act(f'{H}.GetTitle.ReturnTitleMaaToOwner', said="Localize('HIRED_TROOPS_VIEW_RETURN')"),)),
        Scalar('reclaim', RECLAIM_TEXT, f'{LEADER}.IsPlayerInteractionShown({RECLAIM})',
               detail=f'{LEADER}.GetPlayerInteractionTooltip({RECLAIM})',
               ctrl=(Act(f'{LEADER}.OpenPlayerInteractionWithTargetTitle({RECLAIM}, {H}.GetTitle)',
                         enabled=f'{LEADER}.IsPlayerInteractionValid({RECLAIM})',
                         reason=f'{LEADER}.GetPlayerInteractionTooltip({RECLAIM})', reread=False),)),
        Rows('regiment_rows', f'{H}.GetRegiments', REGIMENT,
             stats(f'{REG}.GetMenAtArmsType', 'GetNullProvince', 'GetNullLandedTitle')),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_hired_troop_sheet', identity=f'{H}.GetNameNoTooltip',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    ceded=('[HiredTroopItem.Hire]', "[Character.OpenPlayerInteraction( 'hire_laamp_mercenaries_interaction' )]",
           '[RaiseMercenaryCompany(MercenaryCompany.Self)]', '[HiredTroopItem.GetTitle.ReturnTitleMaaToOwner]',
           "[Character.OpenPlayerInteractionWithTargetTitle('request_title_troops_back_interaction', HiredTroopItem.GetTitle)]"))
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[HiredTroopDetailView.GetHiredTroop]"', 'onclick = "[HiredTroopItem.Hire]"',
           'datamodel = "[HiredTroopItem.GetRegiments]"', "hire_laamp_mercenaries_interaction")


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (líder: ficha F1)', 'confirm': 'Ctrl+Intro (contratar)'})
