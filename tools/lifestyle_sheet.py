"""Estilo de vida de un personaje (character_lifestyle_window) con el motor de hojas (0.4.3, AACLS1).

Evaluación y diseño en docs/estilo-de-vida-0.4.3.md. La ventana la abren el botón de
estilo de vida de F1 (CharacterWindow.OnClickFocusButton: con un niño abre en su lugar
el enfoque de educación, education_focus_sheet), el botón del HUD y las alertas de
Pistas que piden elegir estilo de vida o desbloquear un don. El mod la abre desde F1
con Ctrl+Mayús+L o con el elemento «Estilo de vida» de Identidad (character_sheet).

Decisiones del jugador (14 de octubre de 2026): Ctrl+Mayús+L en vez de Ctrl+L (modo de
mapa de leyendas del juego); elegir enfoque, desbloquear un don y reiniciar los dones
van con Ctrl+Intro, aunque el juego pida además su confirmación (base_dialog, que se lee
desde 0.3.6).

Dos estados de la ventana: sin estilo abierto (lifestyle_selection) solo hay la lista de
estilos; con uno abierto (focus_view), sus enfoques y sus tres árboles de dones. Orden:
el encabezado (de quién, su enfoque, los dones por desbloquear; Mayús+V: el tooltip del
juego); los estilos («Diplomacia, actual, abierto, 1 don por desbloquear»; Mayús+V: la
descripción; Intro abre el estilo como la pestaña nativa); el estilo abierto (descripción,
experiencia, dones, reiniciar); sus enfoques («…, actual»; Mayús+V: descripción, efecto y
experiencia al mes); sus árboles de dones, recorridos en línea (NestedRows: el árbol y
sus nueve dones, «…, desbloqueado», «…, disponible», «…, bloqueado»; Mayús+V: el efecto
y el motivo del juego). Con otro personaje la ventana es de solo lectura, como la nativa.

Alt+1…3 son atajos nativos de los enfoques (SubTabShortcut, SelectFocus): abren la
confirmación del juego, que se lee; no se ceden.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import ONE, ZERO, num, whole
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('lifestyle')
SOURCE = 'game/gui/window_character_lifestyle.gui'
ROOT = 'character_lifestyle_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
L = 'CharacterLifestyleWindow'
C = f'{L}.GetCharacter'
S = f'{L}.GetSelectedLifestyle'
OPENED = f'{S}.IsValid'
MINE = f'{C}.IsLocalPlayer'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def perks(count: str) -> str:
    """«1 don» o «3 dones»."""
    return join([num(count), f"Select_CString(EqualTo_int32({count}, {ONE}), ' don', ' dones')"])


def percent(value: str) -> str:
    """Formato nativo |P0 de un CFixedPoint («120 %»)."""
    return join([whole(f"Multiply_CFixedPoint({value}, '(CFixedPoint)100')"), "' %'"])


# --- encabezado ---
WHOSE = f"Select_CString({MINE}, 'Tu estilo de vida', Concatenate('Estilo de vida de ', {C}.GetShortUINameNoTooltip))"
CURRENT_FOCUS = (f"Select_CString({C}.GetFocus.IsValid, Concatenate('. Enfoque actual: ', {C}.GetFocus.GetNameNoTooltip), "
                 f"'. Sin enfoque')")
TOTAL = f'{C}.GetTotalPerkPoints'
HEADING = join([WHOSE, CURRENT_FOCUS,
                optional(f'And({MINE}, GreaterThan_int32({TOTAL}, {ZERO}))',
                         join(["'. '", perks(TOTAL), "' por desbloquear'"]))])

# --- estilos (pestañas nativas y vista de elección) ---
ROW_POINTS = 'Character.GetPerkPoints(Lifestyle.Self)'
ROW_USED = 'Character.GetPerkPointsUsed(Lifestyle.Self)'
LIFESTYLE_ROW = join([
    'Lifestyle.GetNameNoTooltip',
    optional(f'EqualTo_string(Lifestyle.GetKey, {C}.GetLifestyle.GetKey)', "', actual'"),
    optional(f'EqualTo_string(Lifestyle.GetKey, {S}.GetKey)', "', abierto'"),
    optional(f'And({MINE}, GreaterThan_int32({ROW_POINTS}, {ZERO}))', join(["', '", perks(ROW_POINTS), "' por desbloquear'"])),
    optional(f'GreaterThan_int32({ROW_USED}, {ZERO})',
             join(["'. Dones desbloqueados: '", num(ROW_USED), "' de '", num('Lifestyle.GetPerksInLifestyle')])),
])
LIFESTYLE_DETAIL = join(['Lifestyle.GetDescription',
                         optional('Lifestyle.IsHighlightedForCharacter(Character.Self)',
                                  join(["'. '", 'Lifestyle.GetHighlightDescription']))])
# El clic de la pestaña nativa: abre el estilo y repite las animaciones de su contenido.
OPEN_LIFESTYLE = Act(f'{L}.OpenLifestyle(Lifestyle.Self)', said=join(["'Abierto: '", 'Lifestyle.GetNameNoTooltip']),
                     then=("PdxGuiTriggerAllAnimations('lifestyle_tabs_refresh')",))

# Run 4c4eb782: Ctrl+Intro sobre un estilo (como en enfoques y dones) callaba; un estilo se abre con Intro.
OPEN_HINT = Act('NOP', enabled="'(bool)no'", reason="'Intro abre este estilo de vida.'")

# --- estilo abierto ---
XP = f"{C}.GetLifestyleXp({S}.Self, '(bool)yes')"
POINTS = f'{C}.GetPerkPoints({S}.Self)'
USED = f'{C}.GetPerkPointsUsed({S}.Self)'
REFUND_WARNING = "'¡Solo puede hacerse una vez en la vida!'"
REFUND = Act(f'{L}.OpenRefundPerks', enabled=f'{L}.CanRefundPerks', reason=f'{L}.CanRefundPerksDesc',
             said="Localize('REFUND_PERKS')")

# --- enfoques ---
FOCUS_IS_CURRENT = f'EqualTo_string(FocusType.GetKey, {C}.GetFocus.GetKey)'
FOCUS_CAN = f'{L}.CanSelectFocus(FocusType.Self)'
FOCUS_ROW = join(['FocusType.GetNameNoTooltip', optional(FOCUS_IS_CURRENT, "', actual'"),
                  optional(f'And({MINE}, And(Not({FOCUS_CAN}), Not({FOCUS_IS_CURRENT})))', "', no disponible'")])
FOCUS_REASON = f"Select_CString({FOCUS_IS_CURRENT}, 'Ya es el enfoque actual.', {L}.CanSelectFocusDesc(FocusType.Self))"
# LONG_FOCUS_TEXT tiene los contextos FocusType y Character: se rehace con sus getters.
FOCUS_DETAIL = join([f'FocusType.GetDescription({C}.GetID)', "'. '", 'FocusType.GetEffectDescription',
                     "'. Experiencia de '", 'FocusType.GetLifestyle.GetNameNoTooltip', "': '",
                     percent('FocusType.GetGainAmount(GetPlayer.Self)'), "' al mes'",
                     optional(f'And({MINE}, Not({FOCUS_CAN}))', join(["'. '", FOCUS_REASON])),
                     optional(f'And({MINE}, {FOCUS_CAN})', "'. Ctrl+Intro: elegir este enfoque.'")])
# Run fbd78cb3: Intro sobre un enfoque no hacía nada y el jugador no lo supo. Intro dice ahora cómo
# se elige (o por qué no se puede); la acción es de Ctrl+Intro (decisión del jugador).
NEVER = "'(bool)no'"
FOCUS_HINT = Act('NOP', enabled=NEVER, reason=f"Select_CString(And({MINE}, {FOCUS_CAN}), 'Ctrl+Intro para elegir este enfoque.', "
                                              f"{FOCUS_REASON})")
SELECT_FOCUS = Act(f'{L}.SelectFocus(FocusType.Self)', enabled=f'And({MINE}, {FOCUS_CAN})', reason=FOCUS_REASON,
                   said=join(["'Eligiendo enfoque: '", 'FocusType.GetNameNoTooltip']))

# --- dones (hijos de cada árbol; el contexto del hijo es el Perk de PerkLineItem.GetItem) ---
HAS = f'{C}.HasPerk(Perk.Self)'
# Condición del botón nativo del don.
CAN = f'And({L}.CanSelectPerk(Perk.Self), {C}.GetLifestyle.IsValid)'
PERK_NAME = f'Perk.GetNameNoTooltip({C}.Self)'
PERK_STATE = (f"Select_CString({HAS}, ', desbloqueado', Select_CString(Not({MINE}), '', "
              f"Select_CString({CAN}, ', disponible', ', bloqueado')))")
PERK_REASON = (f"Select_CString({MINE}, Select_CString({C}.GetLifestyle.IsValid, {L}.CanSelectPerkDesc(Perk.Self), "
               f"Localize('SELECT_PERK_NO_LIFESTYLE_FOCUS')), 'Solo puedes desbloquear tus propios dones.')")
PERK_DETAIL = join([f'Perk.GetEffectDescription({C}.Self)',
                    optional(f'And({MINE}, And(Not({HAS}), Not({CAN})))', join(["'. '", PERK_REASON])),
                    optional(f'And({MINE}, {CAN})', "'. Ctrl+Intro: desbloquear.'")])
# El último don de un árbol puede dar un rasgo (Perk.GetUnlockTrait): solo se lee si existe.
TRAIT = join(["'. Da el rasgo '", f'Perk.GetUnlockTrait.GetNameNoTooltipWithDefault({C}.Self)'])
PERK_HINT = Act('NOP', enabled=NEVER, reason=f"Select_CString(And({MINE}, {CAN}), 'Ctrl+Intro para desbloquear este don.', "
                                             f"Select_CString({HAS}, 'Don ya desbloqueado.', {PERK_REASON}))")
UNLOCK_PERK = Act(f'{L}.SelectPerk(Perk.Self)', enabled=f'And({MINE}, {CAN})', reason=PERK_REASON,
                  said=join(["'Desbloqueando: '", PERK_NAME]))

CATEGORIES = (
    Category('lifestyles', "'Estilos de vida'", (
        Scalar('heading', HEADING, detail=f'GetLifestyleTooltipForCharacter({C})'),
        Rows('lifestyle_rows', f'{L}.GetLifestyles', LIFESTYLE_ROW, LIFESTYLE_DETAIL, action=OPEN_LIFESTYLE,
             ctrl=(OPEN_HINT,)),
    )),
    Category('opened', join(["'Estilo de vida '", f'{S}.GetNameNoTooltip']), (
        Scalar('description', join([f'{S}.GetDescription',
                                    optional(f'{S}.IsHighlightedForCharacter({C}.Self)',
                                             join(["'. '", f'{S}.GetHighlightDescription']))]), MINE),
        Scalar('experience', join(["'Experiencia: '", whole(XP), "' de '", num(f'{S}.GetXpPerLevel')]), MINE,
               f'{L}.GetLifestyleProgressTooltip({S}.Self)'),
        Scalar('points', join(["'Dones por desbloquear: '", num(POINTS), "'. Desbloqueados: '", num(USED), "' de '",
                               num(f'{S}.GetPerksInLifestyle')]), MINE),
        Scalar('refund', join(["Localize('REFUND_PERKS')",
                               f"Select_CString({L}.CanRefundPerks, ': Ctrl+Intro', "
                               f"Concatenate('. No disponible: ', {L}.CanRefundPerksDesc))"]), MINE,
               join([f'{L}.RefundPerksEffectsDesc', "' '", REFUND_WARNING]), ctrl=(REFUND,)),
    ), available=OPENED),
    Category('focuses', "'Enfoques'", (
        Rows('focus_rows', f'{L}.GetFocuses', FOCUS_ROW, FOCUS_DETAIL, action=FOCUS_HINT, ctrl=(SELECT_FOCUS,)),
    ), available=OPENED),
    Category('perks', "'Dones'", (
        NestedRows('trees', f'{L}.GetPerkTrees', join(['PerkGuiTree.GetName', optional('PerkGuiTree.IsCompleted', "', completado'")]),
                   'PerkGuiTree.GetItems', child_context='PerkLineItem.GetItem',
                   child_variants=(Variant('Perk.HasUnlockTrait', join([PERK_NAME, PERK_STATE, TRAIT]), PERK_DETAIL, PERK_HINT),
                                   Variant('Not(Perk.HasUnlockTrait)', join([PERK_NAME, PERK_STATE]), PERK_DETAIL, PERK_HINT)),
                   child_ctrl=(UNLOCK_PERK,)),
    ), available=OPENED),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=L, root_widget='aac_lifestyle_sheet', identity=f'UIntToString({C}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'datacontext = "[{C}]"', f'datacontext = "[{S}]"', "GetVariableSystem.Set( 'lifestyle_open', 'true' )",
           f'datamodel = "[{L}.GetLifestyles]"', f'onclick = "[{L}.OpenLifestyle( Lifestyle.Self )]"',
           "onclick = \"[PdxGuiTriggerAllAnimations('lifestyle_tabs_refresh')]\"",
           f'datamodel = "[{L}.GetFocuses]"', f'onclick = "[{L}.SelectFocus( FocusType.Self )]"',
           f'enabled = "[Or({L}.CanSelectFocus( FocusType.Self ), EqualTo_string( FocusType.GetKey, Character.GetFocus.GetKey ))]"',
           f'datamodel = "[{L}.GetPerkTrees]"', 'datamodel = "[PerkGuiTree.GetItems]"', 'datacontext = "[PerkLineItem.GetItem]"',
           f'onclick = "[{L}.SelectPerk( Perk.Self )]"',
           f'enabled = "[And({L}.CanSelectPerk( Perk.Self ), Character.GetLifestyle.IsValid)]"',
           f'onclick = "[{L}.OpenRefundPerks]"', f'enabled = "[{L}.CanRefundPerks]"',
           'text = "EXPERIENCE"', 'text = "UNLOCKED_PERKS"')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la raíz, y la marca en sus _show/_hide propios."""
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Mayús+L en F1, o Intro sobre «Estilo de vida» (Identidad)',
        'activate': 'Intro (abrir un estilo de vida)',
        'confirm': 'Ctrl+Intro (elegir enfoque, desbloquear un don, reiniciar los dones)',
        'native': 'Alt+1…3 (nativo: elegir el enfoque, con la confirmación del juego)',
        'close': 'Escape (nativo)'})
