"""Facciones (F7, factions_window) con el motor de hojas (0.3.7).

Pestañas nativas (Ctrl+1…2, variables targeting_factions y my_factions): «Contra
ti» (facciones contra el jugador y vasallos que no pueden unirse) y «Contra tu
señor» (tus facciones, otras facciones y las que puedes crear).

Cada facción es una fila: nombre, poder, descontento y si está en guerra;
Mayús+V lee su efecto y cuándo podrá enviar un ultimátum. Intro la despliega
(plegado propio por posición, como F8): su líder (Intro: ficha), Unirse y Abandonar (Intro, decisión del
jugador del 12 de octubre de 2026: se pueden deshacer), Presentar exigencias
(Ctrl+Intro: abre una guerra), Añadir miembros (abre una ventana del juego aún sin
lectura), el número de condados miembros y los personajes miembros (Intro: ficha).
Crear una facción es Ctrl+Intro sobre ella.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import main_tab_sheet
from gui_expr import INDEX, size, whole
from sheet_engine import Act, Category, NestedRows, RowAction, Rows, Sheet, Tab, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('factions')
SOURCE = 'game/gui/window_factions.gui'
ROOT = 'factions_window'
NOTICES = ('', 'category', 'tab', 'native', 'nativekey')
F = 'FactionsWindow'
# FACTIONS_WINDOW_MY_FACTIONS consulta GetPlayer (SelectLocalization): se dice su texto en español.
TABS = (
    Tab('targeting', "GetVariableSystem.Exists('targeting_factions')", "Localize('FACTIONS_WINDOW_TARGETING_FACTIONS')"),
    Tab('mine', "GetVariableSystem.Exists('my_factions')", "'Contra tu señor'"),
)
ITEM = 'FactionItem'
FACTION = 'Faction'
LEADER = f'{FACTION}.GetSpecialCharacterOrLeader'


def percent(value: str) -> str:
    """Formato nativo |%0: fracción en tanto por ciento redondeado."""
    return join([whole(f"Multiply_CFixedPoint({value}, '(CFixedPoint)100')"), "' %'"])


# El líder va en su propio elemento al desplegar: sin líder, su nombre daría errores de script.
ROW = join([f'{FACTION}.GetName',
            f"Select_CString({FACTION}.IsAtWar, ', en guerra', "
            f"{join([chr(39) + ', poder ' + chr(39), percent(f'{ITEM}.GetPower'), chr(39) + ', descontento ' + chr(39), percent(f'{ITEM}.GetDiscontent')])})",
            f"Select_CString(And({FACTION}.IsDangerous, Not({ITEM}.IsPlayerMember)), ', peligrosa', '')"])
ULTIMATUM = (f"Select_CString({ITEM}.IsDiscontentAtMax, Localize('FACTIONS_WINDOW_DISCONTENT_CAN_SEND'), "
             f"Select_CString({ITEM}.IsDiscontentIncreasing, "
             f"Concatenate('Puede enviar un ultimátum dentro de ', Concatenate(IntToString({ITEM}.GetMonthsUntilMaxDiscontent), ' meses')), "
             f"Localize('FACTIONS_WINDOW_DISCONTENT_TO_WEAK')))")
ROW_DETAIL = join([f'{FACTION}.GetShortEffectDescription', "'. '", ULTIMATUM])
NAME = f'{FACTION}.GetName'
ACTIONS = (
    RowAction('leader', join([f'{FACTION}.GetSpecialCharacterTitle', "': '", f'{LEADER}.GetUINameNoTooltip']),
              person=LEADER, visible=f'{FACTION}.HasSpecialCharacterOrLeader'),
    RowAction('join', "Localize('FACTION_WINDOW_JOIN')",
              intro=Act(f'{ITEM}.JoinFaction', enabled=f'{ITEM}.CanJoinFaction', reason=f'{ITEM}.BuildJoinFactionTooltip',
                        said=join(["'Te unes a '", NAME])),
              visible=f'{ITEM}.ShowJoinButton', detail=f'{ITEM}.BuildJoinFactionTooltip'),
    RowAction('leave', "Localize('FACTION_WINDOW_LEAVE')",
              intro=Act(f'{ITEM}.LeaveFaction', enabled=f'{ITEM}.CanLeaveFaction', reason=f'{ITEM}.BuildLeaveFactionTooltip',
                        said=join(["'Abandonas '", NAME])),
              visible=f'{ITEM}.IsPlayerMember', detail=f'{ITEM}.BuildLeaveFactionTooltip'),
    RowAction('demands', join(["Localize('FACTION_WINDOW_PRESS_DEMANDS')", "': Ctrl+Intro'"]),
              ctrl=(Act(f'{ITEM}.PressDemmands', enabled=f'{ITEM}.CanPressDemands', reason=f'{ITEM}.BuildPressDemandsTooltip',
                        said=join(["'Presentando exigencias: '", NAME])),),
              visible=f'And({ITEM}.IsPlayerLeader, Not({FACTION}.IsAtWar))', detail=f'{ITEM}.BuildPressDemandsTooltip'),
    RowAction('add', join(["'Añadir miembros ('", f'IntToString({F}.GetMembersAvailableToForce)', "')'"]),
              intro=Act(f'{ITEM}.ShowPotentialMembers', reread=False), visible=f'{ITEM}.IsPlayerMember',
              detail="Localize('FACTION_ADD_MEMBER_TT')"),
    RowAction('counties', join(["'Condados miembros: '", f'IntToString({size(ITEM + ".GetCountyMembers")})']),
              visible=f'{ITEM}.HasCountyMembers'),
)
FOLDS = 16


def factions(key: str, model: str, fold: str) -> NestedRows:
    """Lista de facciones desplegables; los hijos son los personajes miembros."""
    name = f"Concatenate('{fold}', IntToString({INDEX}))"
    return NestedRows(key, model, ROW, f'{ITEM}.GetCharacterMembers', character_list.text(),
                      detail=ROW_DETAIL, child_detail=character_list.detail(), context=f'{ITEM}.GetFaction',
                      child_context='FactionCharacterMember.GetMember', expanded=f'GetVariableSystem.Exists({name})',
                      toggle=f'GetVariableSystem.Toggle({name})', child_person=True, numbered=False, actions=ACTIONS)


TARGETING = factions('targeting_rows', f'{F}.GetTargetingFactions', 'aac_fa_tf_')
JOINED = factions('joined_rows', f'{F}.GetJoinedFactions', 'aac_fa_jf_')
JOINABLE = factions('joinable_rows', f'{F}.GetJoinableFactions', 'aac_fa_of_')
CREATE = 'CreateFactionItem'
CREATABLE = NestedRows('create_rows', f'{F}.GetCreateFactionItems', f'{CREATE}.GetCreateFactionText', None,
                       detail=f'{CREATE}.BuildCreateFactionTooltip', visible=f'{CREATE}.IsShown', numbered=False,
                       ctrl=(Act(f'{CREATE}.CreateFaction', enabled=f'{CREATE}.CanPlayerCreateFaction',
                                 reason=f'{CREATE}.BuildCreateFactionTooltip',
                                 said=join(["'Creando: '", f'{CREATE}.GetCreateFactionText'])),))
BLOCKED = Rows('blocked_rows', f'{F}.GetCantCreateOrJoinFactionVassals', character_list.text(), character_list.detail(),
               context='CantCreateOrJoinFactionVassal.GetVassal', person=True)
CATEGORIES = (
    Category('targeting', TABS[0].label, (TARGETING,), empty="Localize('FACTIONS_WINDOW_NOT_FACTION_AGAINST')", tab='targeting'),
    Category('blocked', "Localize('FACTIONS_WINDOW_CASSALC_CANT_CREATE_JOIN')", (BLOCKED,), empty="'Ninguno.'", tab='targeting'),
    Category('joined', "Localize('FACTION_WINDOW_JOINED_FACTIONS')", (JOINED,),
             empty="Localize('FACTIONS_WINDOW_NOT_IN_FACTION')", tab='mine'),
    Category('joinable', "Localize('FACTION_WINDOW_OTHER_FACTIONS')", (JOINABLE,),
             empty="Localize('FACTIONS_WINDOW_NOT_JOINABLE_FACTION')", tab='mine'),
    Category('creatable', "Localize('FACTION_WINDOW_FACTIONS_TO_CREATE')", (CREATABLE,),
             empty="Localize('FACTIONS_WINDOW_NOT_CREATABLE_FACTION')", tab='mine'),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=F, root_widget='aac_factions_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES)
VARIABLES = SHEET.variables() + tuple(f'{fold}{n}' for fold in ('aac_fa_tf_', 'aac_fa_jf_', 'aac_fa_of_') for n in range(FOLDS))
MARKERS = ("GetVariableSystem.Exists( 'targeting_factions' )", "GetVariableSystem.Exists( 'my_factions' )",
           f'datamodel = "[{F}.GetTargetingFactions]"', f'datamodel = "[{F}.GetJoinedFactions]"',
           f'datamodel = "[{F}.GetJoinableFactions]"', f'datamodel = "[{F}.GetCreateFactionItems]"',
           f'datamodel = "[{F}.GetCantCreateOrJoinFactionVassals]"', 'datacontext = "[FactionItem.GetFaction]"',
           'onclick = "[FactionItem.JoinFaction]"', 'onclick = "[FactionItem.LeaveFaction]"',
           'onclick = "[FactionItem.PressDemmands]"', 'onclick = "[FactionItem.ShowPotentialMembers]"',
           'onclick = "[CreateFactionItem.CreateFaction]"', 'enabled = "[CreateFactionItem.CanPlayerCreateFaction]"',
           'datamodel = "[FactionItem.GetCharacterMembers]"', 'datacontext = "[FactionCharacterMember.GetMember]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='targeting_factions / my_factions',
                                   shortcuts={'tabs': 'Ctrl+1…2 (nativo)',
                                              'open': 'Intro (facción: desplegar; Unirse, Abandonar; miembro: ficha F1)',
                                              'confirm': 'Ctrl+Intro (Presentar exigencias, crear facción)'})
