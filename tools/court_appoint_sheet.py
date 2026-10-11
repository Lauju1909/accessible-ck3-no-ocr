"""Nombrar un puesto de la corte (appoint_court_position_view) con el motor de hojas (0.3.6).

Se abre desde un puesto de la Corte (F5: «Nombrar», «Sustituir a …») o desde una
pista («No empleas a un Médico personal»). Contexto AppointCourtPositionView; la
apertura se observa con _show/_hide (como el detalle de una decisión).

Decisiones del jugador (11 de octubre de 2026): Intro es de la hoja y elige al
candidato (CharacterListItem.OnClick('character'), como el clic en su fila);
Ctrl+Intro nombra al elegido con el botón del juego «Nombrar»
(AppointSelectedCourtier). Ese botón hereda Intro y Alt+C (button_primary): se
deshabilita mientras la hoja tiene el foco para que Intro elija y no nombre.
La fila del candidato: nombre, edad, relación, opinión y aptitud; el resto con
Mayús+V.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('court_appoint')
SOURCE = 'game/gui/window_court_position_appoint.gui'
ROOT = 'appoint_court_position_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'AppointCourtPositionView'
REPLACED = f'{W}.GetCourtPositionToReplace'
SELECTED = f'{W}.GetSelectedCharacter'
APPOINT = f'[{W}.AppointSelectedCourtier]'
TITLE = (f"Select_CString({W}.IsReplacingPosition, Concatenate('Sustituir: ', {W}.GetPositionNameNoTooltip), "
         f"Concatenate('Nombrar: ', {W}.GetPositionNameNoTooltip))")
# El puesto se nombra en la corte del jugador (como interaction_court_task: GetEmployerSalaryTextFor(GetPlayer)).
POSITION_TYPE = f'{W}.GetCourtPositionType'
SALARY = f'{POSITION_TYPE}.GetEmployerSalaryTextFor(GetPlayer)'
CHOOSE = Act("CharacterListItem.OnClick('character')", enabled='CharacterListItem.IsSelectable',
             reason='CharacterListItem.GetUnselectableReason', said=join(["'Elegido: '", 'Character.GetUINameNoTooltip']))
CANDIDATES = character_list.candidates(
    'candidates', f'{W}.GetCourt.GetList',
    extra=join(["'aptitud '", f'{W}.GetAptitudeTextFor(Character.Self)',
                f"Select_CString({W}.IsItemSelected(CharacterListItem.Self), ', elegido', '')"]),
    action=CHOOSE)
CONFIRM = Act(f'{W}.AppointSelectedCourtier', enabled=f'{W}.HasSelectedCharacter',
              reason="'Elige antes un personaje con Intro.'", said=join(["'Nombrado: '", f'{SELECTED}.GetUINameNoTooltip']))
CATEGORIES = (
    Category('appoint', TITLE, (
        Scalar('title', join([TITLE, "', salario '", SALARY]), detail=f'{POSITION_TYPE}.CalcTriggeredDescription(GetPlayer)'),
        Scalar('current', join(["'Ya nombrado: '", f'{REPLACED}.GetEmployee.GetUINameNoTooltip', "', aptitud '",
                                f'{REPLACED}.GetAptitudeText']), f'{W}.IsReplacingPosition'),
        CANDIDATES,
        Scalar('confirm', f"Select_CString({W}.HasSelectedCharacter, "
                          f"{join([chr(39) + 'Nombrar a ' + chr(39), f'{SELECTED}.GetUINameNoTooltip', chr(39) + ': Ctrl+Intro' + chr(39)])}, "
                          f"Localize('APPOINT_COURT_POSITION_VIEW_NO_SELECTED_COURTIER'))"),
    ), empty="Localize('NO_CHARACTERS_TO_SELECT')"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_court_appoint_sheet', identity=f'{POSITION_TYPE}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(CONFIRM,), ceded=(APPOINT,))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "{APPOINT}"', f'enabled = "[{W}.HasSelectedCharacter]"', "CharacterListItem.OnClick('character')",
           f'datacontext = "[{W}.GetCourt]"', f'IsItemSelected(CharacterListItem.Self)')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (elegir candidato)',
                                              'confirm': 'Ctrl+Intro (nombrar al elegido; el botón nativo cede Intro)'})
