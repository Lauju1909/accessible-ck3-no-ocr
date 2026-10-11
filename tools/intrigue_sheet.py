"""Intriga (F6, intrigue_window) navegable con el motor común de hojas (0.3.5, solo lectura).

Pestañas nativas (Ctrl+1…3): Conjuras, Anzuelos y secretos, y Títeres («Lectura
pendiente», decisión del jugador). El _show nativo vuelve siempre a Conjuras.

Conjuras: tus conjuras en el orden de la ventana (contrato, hostiles,
personales y políticas; SkillSchemeGroup.GetSchemes) y las descubiertas.
Anzuelos y secretos, en el orden aceptado por el jugador: anzuelos que posees,
anzuelos sobre ti, tus secretos y secretos conocidos por ti (agrupados por
persona, como en la ventana). La ventana nativa no puede mostrar quién conoce
tus secretos (su lista existe pero nada la despliega): Mayús+V lee el tooltip
nativo del secreto. Intro sobre una persona abre su ficha F1.

Los porcentajes salen de los getters con el formato nativo |%/0 (valor ya en
tanto por ciento, sin decimales); las claves con contexto (SCHEME_WINDOW_*) no
pasan por Localize.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num, whole
from sheet_engine import Category, NestedRows, Rows, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('intrigue')
SOURCE = 'game/gui/window_intrigue.gui'
ROOT = 'intrigue_window'
NOTICES = ('', 'category', 'tab', 'native')
TABS = (
    Tab('schemes', "IntrigueWindow.IsTabShown('schemes')", "Localize('OPEN_SCHEMES_TAB')"),
    Tab('hooks', "IntrigueWindow.IsTabShown('hooks_and_secrets')", "Localize('OPEN_HOOKS_AND_SECRETS_TAB')"),
    Tab('puppets', "IntrigueWindow.IsTabShown('puppets')", "Localize('puppets_section_title')"),
)
S = 'SchemeItem.GetScheme'
# SCHEME_WINDOW_PROGRESS_INFO(_BASIC) y SCHEME_WINDOW_PROGRESS_FROZEN, con sus condiciones nativas.
PROGRESS = (f"Select_CString({S}.IsFrozen, Concatenate('. En pausa: ', {S}.GetFrozenReason), "
            f"Concatenate('. ', Concatenate(GetGameTimeDurationDays(Subtract_int32({S}.GetProgressGoal, {S}.GetProgress)), "
            f"Select_CString({S}.GetSchemeType.IsBasic, ' hasta su finalización', ' hasta la fase siguiente'))))")
SUCCESS = join(["', éxito '", whole(f'{S}.GetSuccessChance'), "' %'"])
SECRECY = f"Select_CString({S}.IsSecret, Concatenate(', secreto ', Concatenate({num(S + '.GetSecrecy')}, ' %')), '')"
EXPOSED = f"Select_CString({S}.IsExposed, ', descubierta', '')"
OWN = join([f'{S}.GetFullActionName', SUCCESS, SECRECY, EXPOSED, PROGRESS])
KNOWN = join([f'{S}.GetOwner.GetUINameNoTooltip', "': '", f'{S}.GetFullActionName', SUCCESS])
GROUPS = ('Contract', 'Hostile', 'Personal', 'Political')


def own_rows(group: str) -> Rows:
    # El objetivo puede ser un título, una fe o una cultura: sin contexto Character en la
    # fila (quedaría inválido); Intro abre la ficha del objetivo si es una persona.
    return Rows(f'own_{group.lower()}', f'IntrigueWindow.Get{group}Schemes.GetSchemes', OWN, f'{S}.GetTooltip',
                action=f'DefaultOnCharacterClick({S}.GetTargetCharacter.GetID)')


HOOK = 'IntrigueWindowHookItem.GetHook'
HOOK_TEXT = join(['Character.GetUINameNoTooltip', "': '", f'{HOOK}.GetName', "', '", f'{HOOK}.GetHookStrengthState'])
HOOK_ON_ME = join([HOOK_TEXT, f"Select_CString({HOOK}.HasExpirationDate, Concatenate(', expira el ', {HOOK}.GetExpirationDate.GetString), '')"])
SECRET = 'IntrigueWindowSecretItem.GetSecret'
SECRETS = 'IntrigueWindowSecretGroup.GetSecrets'
SECRET_COUNT = f'GetDataModelSize({SECRETS})'
# Anzuelo que da cada secreto conocido (iconos hook_secret de hbox_secret_item).
SECRET_HOOK = ("Select_CString(IntrigueWindowSecretItem.IsStrongHook(Character.Self), ', anzuelo fuerte', "
               "Select_CString(IntrigueWindowSecretItem.IsWeakHook(Character.Self), ', anzuelo débil', ''))")
SHOW_ALL = "GetVariableSystem.Exists('secrets_show_all')"
CATEGORIES = (
    Category('own_schemes', "'Tus conjuras'", tuple(own_rows(g) for g in GROUPS), empty="'Ninguna.'", tab='schemes'),
    Category('known_schemes', "Localize('SCHEME_WINDOW_KNOWN_SCHEMES_TITLE')", (
        Rows('known_rows', 'IntrigueWindow.GetKnownSchemes', KNOWN, f'{S}.GetTooltip', f'{S}.GetOwner', True),
    ), empty="Localize('SCHEME_WINDOW_NOT_KNOWN_SCHEMES')", tab='schemes'),
    Category('my_hooks', "Localize('INTRIGUE_WINDOW_MY_HOOKS_TITLE')", (
        Rows('my_hook_rows', 'IntrigueWindow.GetMyHooks', HOOK_TEXT, 'Character.GetRelationToStringExtended(GetPlayer)',
             'IntrigueWindowHookItem.GetCharacter', True),
    ), tab='hooks'),
    Category('hooks_on_me', "Localize('INTRIGUE_WINDOW_HOOKS_ON_ME_TITLE')", (
        Rows('hook_on_me_rows', 'IntrigueWindow.GetHooksOnMe', HOOK_ON_ME, 'Character.GetRelationToStringExtended(GetPlayer)',
             'IntrigueWindowHookItem.GetCharacter', True),
    ), tab='hooks'),
    Category('my_secrets', "Localize('INTRIGUE_WINDOW_MY_SECRETS_TITLE')", (
        Rows('my_secret_rows', 'IntrigueWindow.GetMySecrets', f'{SECRET}.GetDesc', f'{SECRET}.GetTooltipDesc'),
    ), empty="Localize('I_HAVE_NO_SECRETS')", tab='hooks'),
    Category('known_secrets', "Localize('INTRIGUE_WINDOW_SECRETS_KNOWN_TO_ME_TITLE')", (
        NestedRows('secrets_known', 'IntrigueWindow.GetSecretsKnownToMe',
                   join(['Character.GetUINameNoTooltip', "', '", num(SECRET_COUNT),
                         f"Select_CString(EqualTo_int32({SECRET_COUNT}, '(int32)1'), ' secreto', ' secretos')"]),
                   SECRETS, join([f'{SECRET}.GetDesc', SECRET_HOOK]),
                   detail='Character.GetRelationToStringExtended(GetPlayer)', child_detail=f'{SECRET}.GetTooltipDesc',
                   context='IntrigueWindowSecretGroup.GetCharacter',
                   child_visible=f'And({SECRET}.IsValid, Or(Not(IntrigueWindowSecretItem.IsSpent), {SHOW_ALL}))',
                   person=True),
    ), tab='hooks'),
    pending(TABS[2]),
)
SHEET = Sheet(
    **sheet_options(SPEC), root='IntrigueWindow', root_widget='aac_intrigue_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=0, notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ("IntrigueWindow.IsTabShown( 'schemes' )", "IntrigueWindow.IsTabShown( 'hooks_and_secrets' )",
           *(f'datacontext = "[IntrigueWindow.Get{g}Schemes]"' for g in GROUPS), 'datamodel = "[SkillSchemeGroup.GetSchemes]"',
           'datamodel = "[IntrigueWindow.GetKnownSchemes]"', 'datamodel = "[IntrigueWindow.GetMyHooks]"',
           'datamodel = "[IntrigueWindow.GetHooksOnMe]"', 'datamodel = "[IntrigueWindow.GetMySecrets]"',
           'datamodel = "[IntrigueWindow.GetSecretsKnownToMe]"', 'datamodel = "[IntrigueWindowSecretGroup.GetSecrets]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_root(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='IntrigueWindow.IsTabShown',
                                   shortcuts={'tabs': 'Ctrl+1…3 (nativo)', 'open': 'Intro (persona: ficha F1)'})
