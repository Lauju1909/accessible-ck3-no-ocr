"""Consejo (F4, council_window) navegable con el motor común de hojas (0.3.5, solo lectura).

Pestañas nativas: tu consejo, el de tu señor y el de tu señor principal (Ctrl+1…3).
Cada pestaña es una categoría con un dato por puesto, en el orden de la
disposición nativa (vbox_council_layout): visir o cónyuge, capellán, canciller,
mayordomo, mariscal y maestro espía; con gobierno nómada, el maestro espía sube y
aparecen los cuatro puestos del kurultái; con ministerios (HasAccessToMinistry),
los nueve ministerios. Las condiciones son las de la ventana, con las macros de
data_binding desarrolladas.

Fila: «Canciller: Nombre, Diplomacia 12. Tarea: …, objetivo, tiempo». Intro abre
la ficha F1 del consejero. Mayús+V lee el efecto de la tarea. Elegir consejero o
tarea llegará en una entrega de acciones; la lista de tareas posibles se deja
para entonces (decisión del jugador, 11 de octubre de 2026).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num
from sheet_engine import Category, Scalar, Sheet, Tab, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('council')
SOURCE = 'game/gui/window_council.gui'
ROOT = 'council_window'
NOTICES = ('', 'category', 'tab', 'native')
NOMAD = "CouncilWindow.GetCharacter.GetGovernment.HasGovernmentFlag('government_is_nomadic')"
VIZIER = "CouncilWindow.GetCouncillor('councillor_vizier').GetActiveCouncilTask.GetCouncillor.IsValid"
MINISTRY = 'HasAccessToMinistry(CouncilWindow.GetCharacter)'
STANDARD = f'And(Not({MINISTRY}), Not({NOMAD}))'
NOMADIC = f'And(Not({MINISTRY}), {NOMAD})'
# (clave, puesto nativo, condición), en el orden de la ventana.
POSITIONS = (
    ('vizier', 'councillor_vizier', f'And(Not({MINISTRY}), {VIZIER})'),
    ('spouse', 'councillor_spouse', f'And(Not({MINISTRY}), Not({VIZIER}))'),
    ('spymaster_nomad', 'councillor_spymaster', NOMADIC),
    ('chaplain', 'councillor_court_chaplain', STANDARD),
    ('chancellor', 'councillor_chancellor', STANDARD),
    ('steward', 'councillor_steward', STANDARD),
    ('marshal', 'councillor_marshal', STANDARD),
    ('spymaster', 'councillor_spymaster', STANDARD),
    *((f'kurultai_{n}', f'councillor_kurultai_{n}', NOMADIC) for n in range(1, 5)),
    ('m_chancellor', 'councillor_chancellor', MINISTRY),
    ('m_spymaster', 'councillor_spymaster', MINISTRY),
    ('m_grand_marshal', 'minister_grand_marshal', MINISTRY),
    ('m_personnel', 'minister_personnel', MINISTRY),
    ('m_marshal', 'councillor_marshal', MINISTRY),
    ('m_steward', 'councillor_steward', MINISTRY),
    ('m_justice', 'minister_justice', MINISTRY),
    ('m_chaplain', 'councillor_court_chaplain', MINISTRY),
    ('m_works', 'minister_works', MINISTRY),
)
COUNCIL_TAB = "And(CouncilWindow.Is{}CouncilShown, Not(GetVariableSystem.Exists('diarchy_tab')))"
# COUNCIL_WINDOW_LIEGE_COUNCIL y _TOP_LIEGE_COUNCIL usan CouncilWindow: se arman con sus getters.
TABS = (
    Tab('player', COUNCIL_TAB.format('Player'), "Localize('COUNCIL_WINDOW_PLAYER_COUNCIL')"),
    Tab('liege', COUNCIL_TAB.format('Liege'), join([
        'CouncilWindow.GetPositionAtLiege', "' de '", "GetPlayer.GetLiege.Custom('GetCouncilWindowTitle')", "' del señor'"])),
    Tab('top', COUNCIL_TAB.format('TopLiege'), join([
        'CouncilWindow.GetPositionAtTopLiege', "' de '", "GetPlayer.GetTopLiege.Custom('GetCouncilWindowTitle')",
        "' del señor principal'"])),
)


def optional(value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate(', ', {value}))"


def position(tab: str, key: str, native: str, condition: str) -> Scalar:
    """Puesto como en widget_councillor_item: nombre del puesto, consejero, aptitud y tarea activa."""
    pos = f"CouncilWindow.GetCouncillor('{native}')"
    task = f'{pos}.GetActiveCouncilTask'
    who = f'{task}.GetCouncillor'
    skill = (f"Select_CString({task}.HasMainSkill, {join([chr(39) + ', ' + chr(39), f'{pos}.GetMainSkillItem.GetName', chr(39) + ' ' + chr(39), num(f'{pos}.GetMainSkillItem.GetValue')])}, '')")
    job = join(["'. Tarea: '", f'{task}.GetTaskTypeOrDefault.GetName', optional(f'{task}.GetTaskTarget'),
                optional(f'{task}.GetETA')])
    text = join([f'{task}.GetPositionName', "': '",
                 f"Select_CString({who}.IsValid, {join([f'{who}.GetUINameNoTooltip', skill, job])}, 'sin nombrar')"])
    detail = f'{task}.GetTaskTypeOrDefault.GetEffectDesc({task}.GetScopes)'
    return Scalar(f'{tab}_{key}', text, condition, detail, person=who)


CATEGORIES = tuple(Category(f'{t.key}_council', t.label, tuple(position(t.key, *p) for p in POSITIONS), tab=t.key)
                   for t in TABS)
SHEET = Sheet(
    **sheet_options(SPEC), root='CouncilWindow', root_widget='aac_council_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES,
    foreign_roots=('potential_task_location_window',))
VARIABLES = SHEET.variables()
MARKERS = ('CouncilWindow.IsPlayerCouncilShown', 'CouncilWindow.IsLiegeCouncilShown', 'CouncilWindow.IsTopLiegeCouncilShown',
           'HasAccessToMinistry( CouncilWindow.GetCharacter )', 'CouncilOwnerHasVizier', 'CouncilOwnerNomadic',
           *sorted({f"CouncilWindow.GetCouncillor('{native}')" for _, native, _ in POSITIONS}))


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='CouncilWindow.Is…CouncilShown',
                                   shortcuts={'tabs': 'Ctrl+1…3 (nativo)', 'open': 'Intro (consejero: ficha F1)'})
