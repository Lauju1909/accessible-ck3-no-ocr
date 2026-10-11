"""Corte (F5, court_window) navegable con el motor común de hojas (0.3.5, solo lectura).

Pestañas nativas (Ctrl+1…3): puestos de la corte («Lectura pendiente», decisión
del jugador), cortesanos e invitados, y prisión. Las dos listas son
CharacterSelectionList (CourtWindow.GetCourt, GetPrisoners), construidas tarde
como Cortesanos en F1; Intro sobre una persona abre su ficha F1.

Las acciones en masa de la Prisión (Alt+1 rescate, Alt+2 liberación, Alt+3
ejecución, heredadas de hbox_mass_prison_actions) se anuncian, no se desactivan
(NativeKey, decisión del jugador): la primera fila de la pestaña las recuerda.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import signed
from sheet_engine import Category, NativeKey, Rows, Scalar, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('court')
SOURCE = 'game/gui/window_court.gui'
ROOT = 'court_window'
NOTICES = ('', 'category', 'tab', 'native', 'nativekey')
OWNER = 'CourtWindow.GetCourtOwner'
# COURT_WINDOW_COURT_POSITIONS y COURT_WINDOW_YOUR_COURTIERS usan CourtWindow: se arman con sus getters.
TABS = (
    Tab('positions', 'CourtWindow.IsShowPositions', f"{OWNER}.Custom('GetCourtPositionPlural')"),
    Tab('court', 'CourtWindow.IsShowCourt', join(["'Tus '", f"{OWNER}.Custom('GetCourtierPlural')"])),
    Tab('prison', 'CourtWindow.IsShowPrison', "Localize('INTRIGUE_WINDOW_PRISONERS')"),
)
ACTIONS = (('ransom', 'sub_tab_1', 'MASS_PRISONER_ACTION_RANSOM'), ('release', 'sub_tab_2', 'MASS_PRISONER_ACTION_RELEASE'),
           ('execute', 'sub_tab_3', 'MASS_PRISONER_ACTION_EXECUTE'))
NATIVE_KEYS = tuple(NativeKey(key, shortcut, f"[CourtWindow.MassPrisonerAction('{key}')]", f"Localize('{label}')")
                    for key, shortcut, label in ACTIONS)
# Run 71ff5cda: con CourtWindow.GetCourtOwner como argumento el texto no se evaluó en el
# juego (se consumió la revisión sin mensaje). La Corte muestra la corte del jugador.
RELATION = 'Character.GetRelationToString(GetPlayer)'
# Fila de cortesano (propuesta aceptada): nombre, parentesco con el dueño de la corte y opinión.
COURTIER = join(['Character.GetUINameNoTooltip',
                 f"Select_CString(Or(Character.IsHostage, EqualTo_string({RELATION}, '')), '', Concatenate(', ', {RELATION}))",
                 f"Select_CString(Character.IsLocalPlayer, '', Concatenate(', opinión ', {signed('Character.GetOpinionOf(GetPlayer)')}))"])
# Fila de prisionero: nombre, tipo de prisión y tiempo preso (textos de la fila nativa).
PRISONER = join(['Character.GetUINameNoTooltip', "', '", "CharacterListItem.GetText('tooltip')", "', '",
                 "CharacterListItem.GetText('imprisoned_time')"])
PEOPLE = 'Character.GetRelationToStringExtended(GetPlayer)'
MASS = join(["Localize('MASS_PRISONER_ACTIONS')", "': Alt+1 '", "Localize('MASS_PRISONER_ACTION_RANSOM')",
             "', Alt+2 '", "Localize('MASS_PRISONER_ACTION_RELEASE')", "', Alt+3 '", "Localize('MASS_PRISONER_ACTION_EXECUTE')"])
# Mayús+V: tooltips nativos de los tres botones (disponibilidad y a quién afecta).
MASS_DETAIL = join(["CourtWindow.GetMassPrisonerActionTooltip('ransom')", "'. '",
                    "CourtWindow.GetMassPrisonerActionTooltip('release')", "'. '",
                    "CourtWindow.GetMassPrisonerActionTooltip('execute')"])
CATEGORIES = (
    pending(TABS[0]),
    Category('courtiers', TABS[1].label, (
        Rows('courtier_rows', 'CourtWindow.GetCourt.GetList', COURTIER, PEOPLE, 'CharacterListItem.GetCharacter', True),
    ), empty=f"{OWNER}.Custom('GetNoGuestsOrNot')", tab='court'),
    Category('prisoners', TABS[2].label, (
        Scalar('mass', MASS, "GreaterThan_int32(CourtWindow.GetPrisoners.GetTotalNumber, '(int32)0')", MASS_DETAIL),
        Rows('prisoner_rows', 'CourtWindow.GetPrisoners.GetList', PRISONER, PEOPLE, 'CharacterListItem.GetCharacter', True),
    ), empty="Localize('PRISON_EMPTY')", tab='prison'),
)
SHEET = Sheet(
    **sheet_options(SPEC), root='CourtWindow', root_widget='aac_court_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES, native_keys=NATIVE_KEYS)
VARIABLES = SHEET.variables()
MARKERS = ('CourtWindow.IsShowPositions', 'CourtWindow.IsShowCourt', 'CourtWindow.IsShowPrison',
           'datacontext = "[CourtWindow.GetCourt]"', 'datacontext = "[CourtWindow.GetPrisoners]"',
           "CharacterListItem.GetText('imprisoned_time')", 'type hbox_mass_prison_actions')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='CourtWindow.IsShow…',
                                   shortcuts={'tabs': 'Ctrl+1…3 (nativo)', 'open': 'Intro (persona: ficha F1)',
                                              'mass_actions': 'Alt+1…3 en Prisión (nativo, anunciado)'})
