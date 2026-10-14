"""Declarar guerra (declare_war_window, interaction_declare_war.gui) con el motor de hojas (0.4.1).

Evaluación en docs/guerra-0.4.1.md. La interacción «Declarar guerra» (interface =
declare_war) abre su propia ventana con los contextos DeclareWarInteractionWindow y
CharacterInteractionConfirmationWindow en la raíz. Orden de la ventana: la interacción y
a quién; las fuerzas y el oro de los dos lados; los aliados de cada uno (Intro abre la
lista del juego, que se lee en la misma hoja); el señor del defensor que puede
intervenir; el casus belli (lista mientras no hay uno elegido; Intro elige y, elegido,
Intro lo cambia); los títulos objetivo (Intro elige); los efectos de la guerra (Ctrl+1
rendición, Ctrl+2 paz blanca, Ctrl+3 imponer exigencias, como las pestañas nativas de
Ver guerra; sin paz blanca, Ctrl+2 es imponer exigencias); el pretendiente; las
opciones (usar anzuelo); los avisos; los defensores que se unirán (Intro, su ficha); el
coste y «Declarar guerra: Ctrl+Intro».

Decisiones del jugador (14 de octubre de 2026): todo en una entrega, con la lista de
aliados; las pestañas de efectos con Ctrl+1…3. El botón nativo de declarar (shortcut
confirm) cede Intro mientras la hoja, otra hoja o un evento tienen el foco. Apertura con
latido, como la interacción genérica (0.3.7).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from gui_expr import has_items, listing, num, size, whole
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('declare_war')
SOURCE = 'game/gui/interaction_declare_war.gui'
ROOT = 'declare_war_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = parts.W
DW = 'DeclareWarInteractionWindow'
SELECTED = f'{DW}.HasSelectedCasusBelli'
ATTACKER = f'{DW}.GetAttackerCharacter'
DEFENDER = f'{DW}.GetDefenderCharacter'
LIEGE = f'{DW}.GetDefenderTopLiegeCharacter'
STRENGTH = f'{DW}.GetMilitaryStrengthInfo'
CHOSEN = f'{DW}.GetSelectedCasusBelliItem'
ALLIES = f'{DW}.GetAllyListContext'
ALLY_LIST = f'{ALLIES}.GetAllyList.GetList'
RECIPIENT = f'{W}.GetRecipient'
WHITE_PEACE = f'{DW}.GetCbType.IsWhitePeacePossible'
SEND = f'[{DW}.Send]'
CB = 'CasusBelliItem'
TITLE = 'CasusBelliTitleItem'
optional = parts.optional
name = parts.name


def soldiers(item: str) -> str:
    return f'{item}.GetComposition.GetSoldierCountString'


def two_sides(label: str, value) -> str:
    """«Soldados: Harold 3200, Bjorn 2100» con los dos lados de la ventana (atacante a la izquierda)."""
    return join([f"'{label}: '", name(f'{ATTACKER}.GetCharacter'), "' '", value(ATTACKER), "', '",
                 name(f'{DEFENDER}.GetCharacter'), "' '", value(DEFENDER)])


def allies(key: str, item: str) -> Scalar:
    """«Aliados de Bjorn: 2. Intro: ver la lista» o «Tus aliados: …» (botón «Aliados (2)» bajo cada retrato).

    Run e1ac1d96: el nombre del jugador es «tú» y se oía «Aliados de tú».
    """
    character = f'{item}.GetCharacter'
    label = f"Select_CString({character}.IsLocalPlayer, 'Tus aliados', Concatenate('Aliados de ', {name(character)}))"
    text = join([label, "': '", num(f'{item}.GetAllyCount'), "'. Intro: ver la lista'"])
    return Scalar(key, text, action=Act(f'{DW}.ShowAlliesForCharacter({item}.Self)', reread=False))


def liege() -> Scalar:
    """El soberano del defensor que puede unirse más tarde (plegable nativo, desplegado por defecto)."""
    value = f'{DW}.GetProtectVassalInteractionValue'
    joins = f"GreaterThan_CFixedPoint({value}, '(CFixedPoint)0')"
    text = join([f'{DW}.GetDefenderRelationToTopLiegeDesc', "'. '", name(f'{LIEGE}.GetCharacter'),
                 f"Select_CString({joins}, ' se unirá a la guerra', ' no se unirá a la guerra')",
                 "' ('", whole(value), "'). Soldados: '", soldiers(LIEGE), "'. Oro: '", whole(f'{LIEGE}.GetGold')])
    return Scalar('liege', text, f'{DW}.DefenderTopLiegeMightJoinLater', detail=f'{DW}.GetProtectVassalInteractionBreakdown',
                  person=f'{LIEGE}.GetCharacter')


# --- casus belli y objetivos ---
CB_PROMPT = Scalar('cb_prompt', join([
    optional(f'{DW}.HasNoValidCasusBellis', join(["Localize('NO_VALID_CASUS_BELLIS')", "'. '"])),
    "Localize('DECLARE_WAR_CHOOSE_CASUS_BELLI_INSTRUCTION')"]), f'Not({SELECTED})')
CASUS_BELLI = Rows('casus_belli', f'{DW}.GetCasusBelliItems',
                   join([f'{CB}.GetLabel', optional(f'Not({CB}.IsValid)', "', no válido'")]), f'{CB}.GetInvalidText',
                   action=Act(f'{CB}.OnClick', said=join(["'Elegido: '", f'{CB}.GetLabel'])), available=f'Not({SELECTED})')
CB_CHOSEN = Scalar('cb_chosen', join(["'Casus belli: '", f'{CHOSEN}.GetLabel', "'. Intro: cambiar'"]), SELECTED,
                   detail=f'{CHOSEN}.GetInvalidText', action=Act(f'{CHOSEN}.OnClick', said="'Elige de nuevo.'"))
GOALS_SHOWN = f'And({SELECTED}, {DW}.CanShowWarGoalSubview)'
GOAL_PROMPT = Scalar('goal_prompt', "Localize('DECLARE_WAR_CHOOSE_WARGOAL_INSTRUCTION')", GOALS_SHOWN)
UNPICK = f'And({TITLE}.IsSelected, Not({DW}.UsesMutuallyExclusiveTitles))'
GOALS = Rows('goals', f'{DW}.GetTitleItems', join([f'{TITLE}.GetName', optional(f'{TITLE}.IsSelected', "', elegido'")]),
             f'{TITLE}.GetBlockers', available=GOALS_SHOWN,
             action=Act(f'{TITLE}.OnClick', said=join([f"Select_CString({UNPICK}, 'Quitado: ', 'Elegido: ')", f'{TITLE}.GetName'])))

# --- efectos: Ctrl+1…3 como las pestañas nativas de Ver guerra (window_war_overview.gui) ---
TAB_KEYS = join(["'Ctrl+1: '", "Localize('TAB_DEFEAT')",
                 optional(WHITE_PEACE, join(["'. Ctrl+2: '", "Localize('TAB_WHITE_PEACE')"])),
                 f"Select_CString({WHITE_PEACE}, '. Ctrl+3: ', '. Ctrl+2: ')", "Localize('TAB_VICTORY')"])
TAB_LABEL = f'{DW}.GetCurrentTabEffectsLabel'
OTHER_EFFECTS = f'{DW}.GetCurrentTabEffectsDescription'
EFFECTS = (
    Scalar('effects_tab', join(["'Efectos: '", TAB_LABEL]), SELECTED, detail=TAB_KEYS),
    Scalar('effects_main', f'{DW}.GetCurrentTabMainOutputDescription', SELECTED),
    # La ventana pliega los demás efectos (ToggleWarEffectsExpanded); la hoja los lee siempre.
    Scalar('effects_other', OTHER_EFFECTS, f"And({SELECTED}, Not(EqualTo_string({OTHER_EFFECTS}, '')))"),
)
CLAIMANT = f'{DW}.GetClaimant'


# --- avisos (additional_warning_box) ---
def warnings() -> tuple[Scalar, ...]:
    cb = f'{DW}.GetCbType'
    same_faith = f'ObjectsEqual({ATTACKER}.GetCharacter.GetFaith, {DEFENDER}.GetCharacter.GetFaith)'
    # WAR_DEFENDER_FAITH_MIGHT_JOIN tiene el contexto Character del destinatario: se rehace con sus datos.
    defender_faith = join(["'Otros '", f'{RECIPIENT}.GetFaith.GetAdherentNamePlural',
                           "' pueden unirse a la guerra en el bando de '",
                           f"Select_CString({RECIPIENT}.IsLocalPlayer, 'tu personaje', {RECIPIENT}.GetShortUIName)"])
    return (
        Scalar('border_wars', "Localize('DECLARE_WAR_DISABLED_BORDER_WARS')",
               f"{RECIPIENT}.GetTopLiege.HasRealmLaw('top_liege_not_redirected_to_border_wars_law')"),
        Scalar('attacker_faith', "Localize('WAR_ATTACKER_FAITH_MIGHT_JOIN')", f'{cb}.GuiAttackerFaithMightJoin'),
        Scalar('defender_faith', defender_faith, f'{cb}.GuiDefenderFaithMightJoin'),
        Scalar('additional_warning', f'{DW}.WriteAdditionalWarningMessage', f'{DW}.ShouldShowAdditionalWarning'),
        Scalar('excommunication', "Localize('get_excommunicated_on_defeat_tt')",
               f'And({DW}.ShouldShowAdditionalWarning, And({cb}.GuiDefenderFaithMightJoin, {same_faith}))'),
    )


DEFENDERS = f'{DW}.GetDefenders'
STRENGTH_TEXT = join(["', fuerza militar '", 'Character.GetMilitaryStrengthText'])


# --- coste y declarar ---
CURRENCIES = ('piety', 'prestige', 'renown', 'influence', 'gold')


def cost() -> Scalar:
    """«Coste: Piedad 50, Oro 100» (o «Sin coste»); si no te lo puedes permitir, se dice."""
    amounts = [(f"NotZero_CFixedPoint({DW}.GetSpecificCost('{c}'))",
                join([f"Localize('game_concept_{c}')", "' '", whole(f"{DW}.GetSpecificCost('{c}')")])) for c in CURRENCIES]
    text = join([f"Select_CString({DW}.HasCost, {join(['Localize(' + chr(39) + 'WAR_COST' + chr(39) + ')', chr(39) + ' ' + chr(39), listing(amounts)])}, "
                 f"Localize('DECLARE_WAR_NO_COST'))",
                 optional(f'Not({DW}.CanAffordCosts)', "'. No te lo puedes permitir'")])
    return Scalar('cost', text, detail=f'{DW}.GetCostDescription')


LABEL = f'{W}.GetSendName'
TOOLTIP = f'{DW}.GetDeclareWarButtonTooltip'
WARNED = f'And({SELECTED}, Or(Or(Not({DW}.CanAffordCosts), {DW}.IsBreakingTruce), {DW}.IsBreakingAlliance))'
SEND_ITEM = Scalar('send', (
    f"Select_CString({DW}.CanSend, {join([LABEL, chr(39) + ': Ctrl+Intro' + chr(39), optional(WARNED, chr(39) + '. Con advertencias: Mayús+V' + chr(39))])}, "
    f"{join([LABEL, chr(39) + '. No disponible: ' + chr(39), TOOLTIP])})"), detail=TOOLTIP)
SEND_ACT = Act(f'{DW}.Send', enabled=f'{DW}.CanSend', reason=TOOLTIP, said=join(["'Enviando: '", LABEL]))

# --- lista de aliados (character_ally_list_subview, en la misma ventana) ---
ALLIES_SHOWN = f'{ALLIES}.IsShown'
ALLY_SEGMENTS = (
    Scalar('allies_heading', join([f'{ALLIES}.GetHeaderTitle', "': '", num(size(ALLY_LIST))]), ALLIES_SHOWN),
    Rows('ally_rows', ALLY_LIST, join([name('Character'), STRENGTH_TEXT]), 'Character.GetRelationToStringExtended(GetPlayer)',
         context='CharacterListItem.GetCharacter', person=True, available=ALLIES_SHOWN),
    Scalar('allies_close', "'Cerrar la lista de aliados: Intro'", ALLIES_SHOWN,
           action=Act(f'{ALLIES}.Close', said="'Lista de aliados cerrada.'")),
)

CATEGORIES = (
    Category('declare_war', f'{DW}.GetHeader', (
        parts.heading(),
        Scalar('strength', join([two_sides('Soldados', soldiers), "'. '", f'{DW}.GetMilitaryStrength']),
               detail=f'{STRENGTH}.GetRatioDescription'),
        Scalar('gold', two_sides('Oro', lambda item: whole(f'{item}.GetGold'))),
        allies('attacker_allies', ATTACKER),
        allies('defender_allies', DEFENDER),
        *ALLY_SEGMENTS,
        liege(),
        CB_PROMPT,
        CASUS_BELLI,
        CB_CHOSEN,
        GOAL_PROMPT,
        GOALS,
        *EFFECTS,
        Scalar('claimant', join(["'Pretendiente: '", name(CLAIMANT)]), f'And({SELECTED}, {CLAIMANT}.IsValid)', person=CLAIMANT),
        parts.options(SELECTED, also=(f'{DW}.ToggleHookCheckbox',)),
        *warnings(),
        Scalar('defenders_heading', join(["'Se unirán al defensor: '", num(size(DEFENDERS))]), has_items(DEFENDERS)),
        Rows('defenders', DEFENDERS, join([name('Character'), STRENGTH_TEXT]), 'WarAllyItem.GetAllianceReason',
             context='WarAllyItem.GetCharacter', person=True),
        cost(),
        SEND_ITEM,
    )),
)


class DeclareWarSheet(Sheet):
    def extra_keys(self) -> str:
        """Ctrl+1…3: pestañas de efectos, con el orden y las teclas de Ver guerra (sin paz blanca, Ctrl+2 es la victoria).

        Las teclas son de la hoja (la ventana no tiene atajos de pestaña): llevan el cursor a
        «Efectos» y la releen con la pestaña nueva.
        """
        moved = [(self.v('cursor'), "'effects_tab'"), *self.quiet()]
        result = ''
        for name_, shortcut, condition, action in (
                ('tab_1', 'tab_1', SELECTED, 'SetEffectsTabDefeat'),
                ('tab_2', 'tab_2', f'And({SELECTED}, {WHITE_PEACE})', 'SetEffectsTabWhitePeace'),
                ('tab_2_victory', 'tab_2', f'And({SELECTED}, Not({WHITE_PEACE}))', 'SetEffectsTabVictory'),
                ('tab_3', 'tab_3', f'And({SELECTED}, {WHITE_PEACE})', 'SetEffectsTabVictory')):
            result += self.button(f'{self.p}{name_}', shortcut, f'And({self.live}, {condition})', moved,
                                  f'onclick = "[{DW}.{action}]"')
        return result


# Saltos (el último que se cumple gana): la lista de aliados se abre o se cierra; se elige o se suelta
# el casus belli (la lista se oculta o vuelve). Un salto no se dispara desde un valor vacío (primera
# lectura): los dos estados tienen nombre.
ALLIES_JUMP = (f"Select_CString({ALLIES_SHOWN}, 'aliados abierta', 'aliados cerrada')",
               f"Select_CString({ALLIES_SHOWN}, 'allies_heading', 'attacker_allies')")
CB_JUMP = (f"Select_CString({SELECTED}, 'elegido', 'eligiendo')", f"Select_CString({SELECTED}, 'cb_chosen', 'cb_prompt')")
SHEET = DeclareWarSheet(
    **sheet_options(SPEC), root=DW, root_widget='aac_declare_war_sheet',
    identity=join([LABEL, "'/'", f'UIntToString({RECIPIENT}.GetID)']),
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(SEND_ACT,), ceded=(SEND,),
    jumps=(ALLIES_JUMP, CB_JUMP))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'onclick = "{SEND}"', f'enabled = "[{DW}.CanSend]"', f'datamodel = "[{DW}.GetCasusBelliItems]"',
           f'datamodel = "[{DW}.GetTitleItems]"', f'datamodel = "[{DW}.GetDefenders]"', 'onclick = "[CasusBelliItem.OnClick]"',
           f'onclick = "[{DW}.SetEffectsTabVictory]"', f'onclick = "[{DW}.SetEffectsTabWhitePeace]"',
           f'onclick = "[{DW}.SetEffectsTabDefeat]"', f'onclick = "[{DW}.ToggleHookCheckbox]"',
           f'onclick = "[{DW}.ShowAlliesForCharacter( CharacterItem.Self )]"', f'datacontext = "[{ALLIES}]"',
           f'text = "[{DW}.GetMilitaryStrength]"', f'text = "[{DW}.GetCurrentTabMainOutputDescription]"',
           f'text = "[{DW}.GetCurrentTabEffectsDescription]"', 'vbox_interaction_options = {', 'declare_war_cost = {}')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (elegir casus belli u objetivo, alternar una opción, ver aliados, ficha de un defensor)',
        'effects': 'Ctrl+1 rendición, Ctrl+2 paz blanca, Ctrl+3 imponer exigencias (sin paz blanca, Ctrl+2)',
        'confirm': 'Ctrl+Intro (declarar guerra; el botón nativo cede Intro)', 'close': 'Escape (nativo)'})
