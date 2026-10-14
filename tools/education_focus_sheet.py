"""Enfoque de educación de un niño (character_focus_window) con el motor de hojas (0.4.3, AACEF1).

La abre el mismo botón de F1 que el estilo de vida (CharacterWindow.OnClickFocusButton)
cuando el personaje es un niño, y la alerta de Pistas de elegir enfoque (vista
character_focus). El mod la abre desde F1 con Ctrl+Mayús+L o con el elemento de Identidad
(character_sheet). Decisión del jugador (14 de octubre de 2026): va en 0.4.3 con el estilo
de vida (lifestyle_sheet).

La ventana no tiene lista: cinco botones por índice (CharacterFocusWindow.GetFocus('(int32)N')
y OnClickSetSelectedFocus('N')), la descripción del enfoque seleccionado y «Elegir enfoque»
(button_primary, OnClickChangeFocus). Orden: el título; los cinco enfoques («…, actual»,
«…, seleccionado»; Mayús+V: descripción y efecto; Intro lo selecciona como el clic); el
seleccionado con su descripción y efectos; el aviso del juego; «Elegir enfoque: Ctrl+Intro»
(el botón nativo cede Intro y Alt+C). Sin _show/_hide propios: latido, como memorias.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('education_focus')
SOURCE = 'game/gui/window_character_focus.gui'
ROOT = 'character_focus_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
FW = 'CharacterFocusWindow'
FOCUSES = 5
NAME = f'{FW}.GetSelectedFocusName'
CHOSEN = f'Not(StringIsEmpty({NAME}))'
CHANGE = f'{FW}.OnClickChangeFocus'


def focus(n: int) -> Scalar:
    """Botón N del pentágono: nombre y estado; Intro lo selecciona (OnClickSetSelectedFocus)."""
    item = f"{FW}.GetFocus('(int32){n}')"
    text = join([f'{item}.GetNameNoTooltip',
                 f"Select_CString({FW}.IsCharacterFocus('{n}'), ', actual', '')",
                 f"Select_CString({FW}.IsSelectedFocus('{n}'), ', seleccionado', '')"])
    detail = join([f'{item}.GetDescription({FW}.GetCharacter.GetID)', "'. '", f'{item}.GetEffectDescription'])
    return Scalar(f'focus_{n}', text, f'{item}.IsValid', detail,
                  action=Act(f"{FW}.OnClickSetSelectedFocus('{n}')", said=join(["'Seleccionado: '", f'{item}.GetNameNoTooltip'])))


CATEGORIES = (
    Category('education', f'{FW}.GetWindowTitle', (
        Scalar('title', f'{FW}.GetWindowTitle'),
        *(focus(n) for n in range(FOCUSES)),
        Scalar('selected', join([NAME, "'. '", f'{FW}.GetSelectedFocusDescription', "' '", f'{FW}.GetSelectedFocusEffectDesc']),
               CHOSEN, join([f'{FW}.GetFocusDescriptionFromDatabase', "' '", f'{FW}.GetSelectedFocusModifierDesc'])),
        Scalar('none', "Localize('EDUCATION_FOCUS_SELECTED_EMPTY_STATE')", f'StringIsEmpty({NAME})'),
        Scalar('warning', f'{FW}.GetWarningText', f'Not(StringIsEmpty({FW}.GetWarningText))'),
        Scalar('choose', join(["Localize('CHOOSE_FOCUS')", f"Select_CString({FW}.CanChangeFocus, ': Ctrl+Intro', "
                                                           f"Concatenate('. No disponible: ', {FW}.GetCanChangeFocusDescription))"]),
               detail=f'{FW}.GetCanChangeFocusDescription'),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=FW, root_widget='aac_education_focus_sheet', identity=f'UIntToString({FW}.GetCharacter.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    confirm=(Act(CHANGE, enabled=f'{FW}.CanChangeFocus', reason=f'{FW}.GetCanChangeFocusDescription',
                 said=join(["'Eligiendo enfoque: '", NAME])),),
    ceded=(f'[{CHANGE}]',))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'text = "[{FW}.GetWindowTitle]"', *(f"onclick = \"[{FW}.OnClickSetSelectedFocus('{n}')]\"" for n in range(FOCUSES)),
           *(f"datacontext = \"[{FW}.GetFocus( '(int32){n}' )]\"" for n in range(FOCUSES)),
           f'text = "[{NAME}]"', f'text = "[{FW}.GetSelectedFocusDescription]"', f'text = "[{FW}.GetWarningText]"',
           f'onclick = "[{CHANGE}]"', f'enabled = "[{FW}.CanChangeFocus]"', 'text = "CHOOSE_FOCUS"')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la raíz; sin _show/_hide propios, no hay marca de ciclo de vida."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    from gui_source import apply_edits, parse
    SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing,
                                 '\n' + main_tab_sheet.beat(SHEET) + '\n' + SHEET.window_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Mayús+L en F1 de un niño, o Intro sobre «Educación» (Identidad)',
        'activate': 'Intro (seleccionar un enfoque)',
        'confirm': 'Ctrl+Intro (elegir el enfoque; el botón nativo cede Intro)', 'close': 'Escape (nativo)'})
