"""Nombrar consejero (potential_councillor_window) navegable con el motor de hojas (0.3.6).

Se abre desde un puesto de F4 («Nombrar consejero» o «Cambiar consejero»,
GuiCouncilPosition.SelectCouncillor) o desde una pista. Contexto
PotentialCouncillorWindow; la raíz trae CharacterSelectionList y
PotentialCouncillorList. Su apertura se observa con _show/_hide (como el
detalle de una decisión).

Decisiones del jugador (11 de octubre de 2026): Intro es de la hoja y lo
irreversible va con Ctrl+Intro. Intro sobre un candidato abre su ficha F1;
Ctrl+Intro hace lo que el botón visible de su fila: Intercambiar (si ya es
consejero y se puede intercambiar), Reasignar, Asignar o reclutar al invitado
(abre una interacción del juego, aún sin lectura). «Despedir» al consejero
actual también es Ctrl+Intro. La fila del candidato: nombre, edad, relación,
opinión y la habilidad del puesto; el resto con Mayús+V.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('council_choice')
SOURCE = 'game/gui/window_council_potential_councillor.gui'
ROOT = 'potential_councillor_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'PotentialCouncillorWindow'
CURRENT = f'{W}.GetCouncillor'
ITEM = 'CharacterListItem'
NAME = 'Character.GetUINameNoTooltip'
GUEST = f'{ITEM}.GetCharacter.IsGuest'
PENDING = f'{W}.HasPendingInteraction({ITEM}.GetCharacter)'
SWAP = f"{ITEM}.GetBool('can_swap')"
# Run 8311c665: «Asignado» se oía aunque el juego pidiera antes confirmar el despido de un
# vasallo poderoso; se anuncia la acción en curso («Asignando») y la confirmación se lee aparte.
# Botones de la fila nativa (blockoverride button_box_content), en su orden y con su visibilidad.
# Si ninguno está disponible se anuncia el motivo (el del primero: ver Act).
REFUSAL = (f"Select_CString({PENDING}, 'Ya hay una interacción pendiente con este personaje.', "
           f"Select_CString({GUEST}, Character.GetPlayerInteractionTooltip('recruit_guest_interaction'), "
           f"Select_CString(Character.IsCouncillor, {ITEM}.GetText('assign_tooltip'), {W}.GetFireCouncillorTooltip)))")
CHOICES = (
    Act(f"{ITEM}.OnClick('swap_position')", enabled=f'And({SWAP}, Not({GUEST}))', reason=REFUSAL,
        said=join(["'Intercambiando: '", NAME])),
    Act(f"{ITEM}.OnClick('set_position')", enabled=f'And(And(And(Not({SWAP}), Character.IsCouncillor), Not({GUEST})), Not({PENDING}))',
        said=join(["'Reasignando: '", NAME])),
    Act(f"{ITEM}.OnClick('set_position')", enabled=f'And(And(Not(Character.IsCouncillor), Not({GUEST})), And({W}.CanFireCouncillor, Not({PENDING})))',
        said=join(["'Asignando: '", NAME])),
    Act("Character.OpenPlayerInteraction('recruit_guest_interaction')",
        enabled=f"And({GUEST}, Character.IsPlayerInteractionValid('recruit_guest_interaction'))"),
)
# La habilidad del puesto en la fila (la que resalta la ventana: GetCouncilPositionSkillItem).
SKILL = f"Select_CString({W}.HasMainSkill, {character_list.skill_of(f'{W}.GetCouncilPositionSkillItem.GetName')}, '')"
# Qué hace Ctrl+Intro con este candidato (texto del botón visible de la fila nativa).
VERB = (f"Select_CString({GUEST}, Character.GetPlayerInteractionName('recruit_guest_interaction'), "
        f"Select_CString({SWAP}, Localize('POTENTIAL_COUNCILLOR_SWAP'), Select_CString(Character.IsCouncillor, "
        f"Localize('POTENTIAL_COUNCILLOR_REASSIGN'), Localize('POTENTIAL_COUNCILLOR_ASSIGN'))))")
CANDIDATES = character_list.candidates(
    'candidates', 'CharacterSelectionList.GetList', extra=SKILL,
    more=join(["'Ctrl+Intro: '", VERB, f"Select_CString(EqualTo_string({ITEM}.GetText('assign_tooltip'), ''), '', "
               f"Concatenate('. ', {ITEM}.GetText('assign_tooltip')))"]),
    person=True, ctrl=CHOICES, available=f'{W}.CanReassignCouncillor')
TITLE = join(["'Nombrar: '", f'{W}.GetCouncilPositionType.GetNameForPlayer'])
CATEGORIES = (
    Category('choice', TITLE, (
        Scalar('title', TITLE),
        Scalar('current', join(["Localize('COUNCIL_WINDOW_CURRENTLY_APPOINTED')", "': '", f'{CURRENT}.GetUINameNoTooltip',
                                f"Select_CString({CURRENT}.HasRelationTo(GetPlayer), Concatenate(', ', {CURRENT}.GetRelationToString(GetPlayer)), '')"]),
               f'{W}.HasCouncillor', person=CURRENT),
        Scalar('fire', join(["Localize('CONFIRM_FIRE_COUNCILLOR_ACCEPT')", f"Select_CString({W}.CanFireCouncillor, ': Ctrl+Intro', '. No disponible')"]),
               f'{W}.HasCouncillor', detail=f'{W}.GetFireCouncillorTooltip',
               ctrl=(Act(f'{W}.FireCouncillor', enabled=f'{W}.CanFireCouncillor', reason=f'{W}.GetFireCouncillorTooltip',
                         said=join(["'Despidiendo: '", f'{CURRENT}.GetUINameNoTooltip'])),)),
        Scalar('locked', "Localize('COUNCIL_WINDOW_CANT_REASSIGN_WARNING')", f'Not({W}.CanReassignCouncillor)'),
        CANDIDATES,
    ), empty="Localize('NO_POTENTIAL_COUNCILLORS')"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_council_choice_sheet', identity=f'{W}.GetCouncilPositionType.GetName',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[PotentialCouncillorWindow.GetCharacterList]"', "CharacterListItem.OnClick('set_position')",
           "CharacterListItem.OnClick('swap_position')", 'onclick = "[PotentialCouncillorWindow.FireCouncillor]"',
           "Character.OpenPlayerInteraction('recruit_guest_interaction')", 'fixed_gridbox_character_list')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (candidato o consejero actual: ficha F1)',
                                              'confirm': 'Ctrl+Intro (asignar, reasignar, intercambiar o despedir)'})
