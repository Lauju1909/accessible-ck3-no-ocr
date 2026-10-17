"""Concertar matrimonio (marriage_interaction_window) con el motor de hojas (0.3.7).

Ventana propia de la interacción de matrimonio (seis pistas: «Tu hijo … puede
casarse»). Contextos MatchmakerInteractionWindow y
CharacterInteractionConfirmationWindow en la raíz, más MarriageInteractionWindow.

Mientras se elige: Matrilineal y Gran boda (Intro alterna; Matrilineal filtra la
lista), la indicación del juego y los candidatos («Ragnar, 18 años, Tu primo,
opinión +5, alianza posible»; fe, cultura, fuerza militar y habilidades con
Mayús+V; Intro elige). Con la pareja elegida: el matrimonio (hijos, casa,
consanguinidad con Mayús+V), los efectos, las opciones, la respuesta, el coste y
«Enviar propuesta: Ctrl+Intro». Los dos lados se cambian con Intro.

El botón «Enviar propuesta» está en el tipo vbox_arrangement_interaction_send_offer
de interaction_templates.gui (también lo usan los concubinatos): se cede allí
mientras una hoja o un evento tienen el foco. Apertura con latido, como la
interacción genérica.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import campaign_sheets
import character_list_controls as controls
import interaction_parts as parts
import main_tab_sheet
from gui_expr import num, size
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('marriage')
SOURCE = 'game/gui/interaction_marriage.gui'
TEMPLATES = 'game/gui/interaction_templates.gui'
ROOT = 'marriage_interaction_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = parts.W
M = 'MatchmakerInteractionWindow'
INFO = 'MarriageInteractionWindow.GetMarriageInfo'
OFFER = f'{INFO}.GetBaseOffer'
PICKED = f'{M}.HasPickedCharacters'
SEND = f'[{M}.Send]'
LABEL = "Localize('send_marriage_proposal_button_name')"
LIST = f'{M}.GetCharacterList'
CHOOSING = f'Not({PICKED})'
BUILDING = f'{LIST}.IsBuildingList'
FILTER_KEYS = ('religion_filter', 'culture_filter', 'alliance_filter')


def side(key: str, label: str, character: str, can_change: str, can_revert: str, change: str) -> Scalar:
    """«Tu lado: Énna. Intro: cambiar»; Intro cambia o restablece el personaje."""
    text = join([f"'{label}: '", parts.name(character),
                 parts.optional(f'Or({can_change}, {can_revert})', "'. Intro: cambiar'")])
    return Scalar(key, text, f'{character}.IsValid', action=Act(change, enabled=f'Or({can_change}, {can_revert})',
                                                                   said="'Elige de nuevo.'"))


def toggle(key: str, label: str, checked: str, action: str, available: str, enabled: str = "'(bool)yes'",
           reason: str = "''", detail: str = "''") -> Scalar:
    return Scalar(key, join([label, f"Select_CString({checked}, ', activado', ', desactivado')"]), available, detail,
                  action=Act(action, enabled=enabled, reason=reason,
                             said=join([f"Select_CString({checked}, 'Desactivado: ', 'Activado: ')", label])))


ALLIANCE = f"Select_CString(GreaterThan_int32({size('CharacterListItem.GetOtherCharacterItems')}, '(int32)0'), 'alianza posible', '')"
CANDIDATE_DETAIL = join(["'Fe: '", 'Character.GetFaith.GetNameNoTooltip', "'. Cultura: '", 'Character.GetCulture.GetNameNoTooltip',
                         "'. Fuerza militar: '", 'Character.GetMilitaryStrengthText'])
PROMPT, CANDIDATES = parts.candidates(f'{M}.GetCharacterList.GetList', PICKED, extra=ALLIANCE, more=CANDIDATE_DETAIL)
CANDIDATES = replace(CANDIDATES, available=f'And({CHOOSING}, Not({BUILDING}))')
CANDIDATES = replace(CANDIDATES, inspect=("GetVariableSystem.Set('aac_mg_inspecting', 'yes')",))
PROMPT = Scalar('prompt', 'MarriageInteractionWindow.GetPrompt',
                f"And(Not({PICKED}), Not(EqualTo_string(MarriageInteractionWindow.GetPrompt, '')))")
MATRILINEAL_DESC = f'{INFO}.GetMatrilinealDesc'
INFO_DETAIL = join([parts.optional(f"Not(EqualTo_string({MATRILINEAL_DESC}, ''))", join([MATRILINEAL_DESC, "'. '"])),
                    f'{OFFER}.GetChanceOfChildrenDesc',
                    parts.optional(f'{OFFER}.HasInbreedingRisk', join(["'. '", f'{OFFER}.GetInbreedingDesc']))])
CATEGORIES = (
    Category('marriage', f'{W}.GetSendName', (
        parts.heading(),
        side('ours', 'Tu lado', f'{M}.GetActorToMatch', f'{M}.CanChangeActorCharacter', f'{M}.CanRevertActorCharacter',
             f'{M}.OnChangeOrRevertActorCharacter'),
        side('theirs', 'Otro lado', f'{M}.GetRecipientToMatch', f'{M}.CanChangeRecipientCharacter',
             f'{M}.CanRevertRecipientCharacter', f'{M}.OnChangeOrRevertRecipientCharacter'),
        toggle('matrilineal', "Localize('MARRIAGE_MATRILINEAL_TOGGLE')", f'{INFO}.IsMatrilineal', f'{INFO}.ToggleMatrilineal',
               f'Not({PICKED})', detail="Localize('MARRIAGE_MATRILINEAL_TOGGLE_TOOLTIP')"),
        # MARRIAGE_GRAND_WEDDING_TOGGLE lleva un icono con contexto: se dice su nombre.
        toggle('grand_wedding', "'Gran boda'", f'{INFO}.IsGrandWeddingPromise', f'{INFO}.ToggleGrandWeddingPromise',
               f"And(Not({PICKED}), And(HasDlcFeature('advanced_activities'), HasDlcFeature('tours_and_tournaments')))",
               enabled=f'{INFO}.IsGrandWeddingPromiseValid', reason=f'{INFO}.GetGrandWeddingPromiseDesc',
               detail=f'{INFO}.GetGrandWeddingPromiseDesc'),
        PROMPT,
        # Barra de ordenación de la captura: invertir y cinco habilidades, antes de la lista.
        *(replace(row, available=CHOOSING) for row in controls.sorting(LIST)),
        Scalar('loading', "'Cargando candidatos.'", f'And({CHOOSING}, {BUILDING})'),
        CANDIDATES,
        Scalar('candidate_count', join([num(size(f'{LIST}.GetList')), "' de '", num(f'{LIST}.GetTotalNumber'), "' personas'" ]),
               f'And({CHOOSING}, Not({BUILDING}))'),
        Scalar('info', f'{INFO}.GetMarriageOrBetrothal', PICKED, detail=INFO_DETAIL),
        # Sin pestañas de efectos: la ventana muestra vbox_character_interaction_effects_contents.
        *(s for s in parts.effects(PICKED) if s.key != 'effects_tab'),
        parts.options(PICKED),
        parts.answer(),
        parts.cost(),
        parts.send(LABEL, PICKED),
    ), empty="Localize('NO_CHARACTERS_TO_SELECT')"),
    Category('filters', "'Filtros de matrimonio'", (
        Scalar('filter_heading', "'Filtros de matrimonio. Intro: seleccionar una opción.'"),
        *controls.filters(LIST, FILTER_KEYS),
        controls.reset_filters(LIST),
    ), available=CHOOSING),
)
PICKED_JUMP = (f"Select_CString({PICKED}, 'elegido', 'eligiendo')", "'heading'", "'marriage'")
SHEET = Sheet(
    **sheet_options(SPEC), root=M, root_widget='aac_marriage_sheet',
    identity=join([f'{W}.GetSendName', "'/'", f'UIntToString({W}.GetRecipient.GetID)']),
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, confirm=(parts.send_act(f'{M}.Send'),),
    jumps=(PICKED_JUMP,), confirm_ready=(PICKED, "'Elige antes con quién.'"))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), 'aac_mg_inspecting')
MARKERS = ('datacontext = "[MarriageInteractionWindow.GetBaseWindow]"',
           'datacontext = "[MatchmakerInteractionWindow.GetCharacterInteractionConfirmationWindow]"',
           'vbox_arrangement_interaction_send_offer = {', 'onclick = "[MarriageInfo.ToggleMatrilineal]"',
           'onclick = "[MarriageInfo.ToggleGrandWeddingPromise]"', 'widget_character_list_item = {',
           'datacontext = "[MatchmakerInteractionWindow.GetCharacterList]"', 'vbox_character_interaction_effects_contents = {}')
TEMPLATE_MARKERS = ('type vbox_arrangement_interaction_send_offer = ', f'onclick = "{SEND}"',
                    f'enabled = "[{W}.CanSend]"')


def adapt_window(source: str, session: str) -> str:
    tree = parse(source)
    # Durante la evaluación, Escape pertenece a la ficha lateral.
    close = [b for b in tree.descendants() if b.get('onclick') == f'[{M}.Close]']
    if len(close) != 1:
        raise ValueError('Cierre nativo de matrimonio no reconocido.')
    extra = [(close[0].closing, close[0].closing,
              f'\n enabled = "[Not(And({SPEC.character_inspection}, {campaign_sheets.spec("character").raw}))]"\n')]
    for state in tree.descendants():
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            extra.append((state.closing, state.closing,
                          '\n on_start = "[GetVariableSystem.Set(\'aac_mg_inspecting\', \'\')]"\n'))
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session, extra)


def adapt_templates(source: str) -> str:
    """Cede «Enviar propuesta» (button_primary: Intro y Alt+C) mientras una hoja o un evento tienen el foco."""
    for marker in TEMPLATE_MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {TEMPLATES} no reconocida: {marker}')
    controls = [b for b in parse(source).descendants() if b.kind == 'button_primary'
                and any(p.key == 'onclick' and p.value == SEND for p in b.properties)]
    if len(controls) != 1:
        raise ValueError('Botón «Enviar propuesta» no reconocido.')
    edit = Sheet.guard_enabled(controls[0], SHEET.ceded_guard(), SEND)
    if isinstance(edit, str):
        raise ValueError('Botón «Enviar propuesta» sin habilitación nativa.')
    return apply_edits(source, [edit])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    hud, windows = main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True)
    templates = adapt_templates((game / TEMPLATES).read_text(encoding='utf-8-sig'))
    return hud, {**windows, TEMPLATES.removeprefix('game/'): templates}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (elegir candidato, alternar, cambiar un lado)',
                                              'filters': 'Re/Av Pág: Filtros de matrimonio; Intro selecciona fe, cultura o alianza',
                                              'sort': 'Intro: invertir orden u ordenar por Diplomacia, Marcial, Administración, Intriga, Aprendizaje',
                                              'character': 'Alt+V: abrir ficha del candidato; Escape: volver a la misma fila',
                                              'confirm': 'Ctrl+Intro (enviar propuesta; el botón nativo cede Intro)',
                                              'close': 'Escape (nativo)'})
