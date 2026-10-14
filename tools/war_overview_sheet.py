"""Ver guerra / Ofrecer paz (war_overview_window, window_war_overview.gui) con el motor de hojas (0.4.1).

Evaluación en docs/guerra-0.4.1.md. La vista de una guerra se abre con Alt+W (estandarte
de guerra del HUD), con la lista de guerras del mod (Ctrl+Mayús+W) y con «Ver guerra» u
«Ofrecer paz» del menú de interacciones (interface = offer_peace). Contexto
WarOverviewWindow, sin datacontext en la raíz.

Categorías (Re Pág/Av Pág):
- La guerra: nombre, casus belli y duración; comparación de fuerzas; puntuación bélica
  y su reparto (marcando, batallas, ocupación, encarcelamiento), con cada desglose en
  Mayús+V; bajas de cada bando; tu contribución y, en una gran guerra santa, tu
  beneficiario (Intro lo elige).
- Cada bando: su líder y su postura (Intro, ficha; Mayús+Intro, menú de interacciones),
  sus soldados y sus participantes.
- Condiciones de la paz (solo si la ventana las muestra): la pestaña (Ctrl+1…3, nativas:
  rendición, paz blanca, imponer exigencias; sin paz blanca, Ctrl+2 es imponer
  exigencias), sus efectos, los cautivos que ofrecer o exigir (Intro abre la elección del
  juego, que se lee en la misma categoría), la respuesta y el envío con Ctrl+Intro sobre
  su elemento (Ctrl+Intro sobre «Confirmar» en la elección de cautivos).

Los botones primarios nativos (enviar y confirmar cautivos) ceden Intro y Alt+C mientras
la hoja, otra hoja o un evento tienen el foco. Escape cierra (nativo). Apertura con
latido y la marca de los _show/_hide de la raíz: el juego no consulta
IsGameViewOpen('war_overview') en ninguna parte (run 40fddfa9).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import interaction_parts as parts
import main_tab_sheet
from gui_expr import num, size
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('war_overview')
SOURCE = 'game/gui/window_war_overview.gui'
ROOT = 'war_overview_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
WO = 'WarOverviewWindow'
WAR = f'{WO}.GetWar'
CB_NAME = f'{WAR}.GetActiveCB.GetType.GetName'
WHITE_PEACE = f'{WAR}.GetActiveCB.GetType.IsWhitePeacePossible'
HX = f'{WO}.GetHostageExchangeWindow'
SEND = f'[{WO}.Send]'
HOSTAGE_SEND = '[HostageExchangeWindow.Send]'
PEACE = f'{WO}.IsPeaceTermsOpen'
optional = parts.optional
name = parts.name


def score(key: str, label: str, getter: str, extra: str = "''") -> Scalar:
    """Una parte de la puntuación bélica con su desglose nativo en Mayús+V."""
    return Scalar(key, join([label, "': '", f'{WO}.Get{getter}', extra]), detail=f'{WO}.Get{getter}Tooltip')


def losses(key: str, side: str, header: str) -> Scalar:
    """«Bajas de Inglaterra: 1200 en batalla, 300 por desgaste, 2 personajes» (war_overview_center_panel_losses)."""
    s = f'{WO}.Get{side}'
    text = join(["Localize('LOSSES_WAR_OVERVIEW')", "' de '", header, "': '", num(f'{s}.GetBattleLosses'), "' en batalla, '",
                 num(f'{s}.GetAttritionLosses'), "' por desgaste, '", num(f'{s}.GetCharactersLost'), "' personajes'"])
    return Scalar(key, text, detail=join([f'{s}.GetParticipantLossesTooltip', "'. '", f'{s}.GetCharacterLossesTooltip']))


RANK = f'{WO}.GetContributionRank(GetPlayer)'
MINE = f'{WO}.GetPlayerParticipantItem'
CONTRIBUTION = Scalar('contribution', join([
    "Localize('WAR_OVERVIEW_MY_CONTRIBUTION')", "': '", num(f'{MINE}.GetContribution'), "' ('",
    num(f'{MINE}.GetContributionPercentage'), "' %)'",
    optional(f'{WO}.ShowContributionRank', join(["', puesto '", f"Select_CString(EqualTo_int32({RANK}, '(int32)0'), '-', IntToString({RANK}))"]))]),
    f'{MINE}.ShowContribution', detail=f'{MINE}.GetContributionTooltip')
BENEFICIARY_NAME = f'{WO}.GetBeneficiaryName'
BENEFICIARY = Scalar('beneficiary', join([
    "Localize('WAR_OVERVIEW_BENEFICIARY')", "': '",
    f"Select_CString(EqualTo_string({BENEFICIARY_NAME}, ''), Localize('WAR_OVERVIEW_NO_BENEFICIARY'), {BENEFICIARY_NAME})",
    "'. Intro: elegir'"]), f'{WO}.ShowBeneficiary',
    action=Act("OpenCharacterInteraction('select_ghw_beneficiary_interaction', GetPlayer)", reread=False))

# Pestañas de la paz (Ctrl+1…3 nativas, siempre visibles): elegir una abre las condiciones.
TAB_KEYS = join(["'Ctrl+1: '", "Localize('TAB_DEFEAT')",
                 optional(WHITE_PEACE, join(["'. Ctrl+2: '", "Localize('TAB_WHITE_PEACE')"])),
                 f"Select_CString({WHITE_PEACE}, '. Ctrl+3: ', '. Ctrl+2: ')", "Localize('TAB_VICTORY')"])
# Run ba389d0a: la categoría se llamaba como la guerra y Re Pág la decía dos veces; las condiciones
# de paz solo aparecen tras Ctrl+1…3 y nada lo decía.
WAR_CATEGORY = Category('war', "Localize('game_concept_war')", (
    Scalar('war_name', join([f'{WAR}.GetName', "'. Casus belli: '", CB_NAME, "'. Iniciada hace '", f'{WO}.GetWarDuration']),
           detail=join(["'Iniciada el '", f'{WAR}.GetStartDate.GetString'])),
    Scalar('strength', join(["'Comparación de fuerzas: '", f'{WO}.GetMilitaryStrengthInfo.GetRatioName']),
           detail=f'{WO}.GetMilitaryStrengthInfo.GetRatioDescription'),
    score('war_score', "Localize('game_concept_war_score')", 'WarScore'),
    score('ticking', "'Marcando'", 'TickingWarScore'),
    score('battles', "'Batallas'", 'BattlesWarScore',
          optional(f'{WO}.IsBattlesWarScoreCapped', join(["', '", "Localize('BATTLES_WAR_SCORE_CAPPED')"]))),
    score('occupation', "'Ocupación'", 'OccupationWarScore'),
    score('prisoners', "'Encarcelamiento'", 'ImprisonmentWarScore'),
    losses('losses_left', 'LeftSide', f'{WO}.GetLeftSideHeader'),
    losses('losses_right', 'RightSide', f'{WO}.GetRightSideHeader'),
    CONTRIBUTION,
    BENEFICIARY,
    Scalar('peace_keys', join(["Localize('WAR_OVERVIEW_PEACE_TERMS')", "': '", TAB_KEYS]), f'Not({PEACE})'),
))


def side(key: str, side_: str) -> Category:
    """Un bando: líder y postura, soldados y participantes (lista desplegable nativa «Aliados (n)»)."""
    leader = f'{WO}.Get{side_}SideLeaderItem'
    stance = f'{leader}.IsAttacker'
    participants = f'{WO}.Get{side_}SideParticipantItems'
    row = join([name('Character'), "', '", 'WarParticipantItem.GetComposition.GetSoldierCountString', "' soldados'",
                optional('WarParticipantItem.ShowContribution',
                         join(["', contribución '", num('WarParticipantItem.GetContributionPercentage'), "' %'"]))])
    return Category(key, f'{WO}.Get{side_}SideHeader', (
        # Run e1ac1d96: la postura llegó vacía y el líder jugador se oyó «tú,»: «Líder: tú».
        Scalar(f'{key}_leader', join(["'Líder: '", name(f'{leader}.GetCharacter'),
                                      optional(f"Not(EqualTo_string({WO}.GetWarStanceName({stance}), ''))",
                                               join(["', '", f'{WO}.GetWarStanceName({stance})']))]),
               detail=join([f'{WO}.GetWarStanceDesc({stance})', "'. '", f'{leader}.GetLeaderTooltip']),
               person=f'{leader}.GetCharacter'),
        Scalar(f'{key}_soldiers', join(["Localize('WAR_OVERVIEW_TOTAL_SOLDIERS')", "': '",
                                        f'{WO}.Get{side_}SideComposition.GetSoldierCountString']),
               detail=f'{WO}.Get{side_}SideComposition.GetArmyCompositionTooltip'),
        Scalar(f'{key}_allies', join([f'{WO}.Get{side_}SideAlliesHeader', "': '", num(size(participants))])),
        Rows(f'{key}_participants', participants, row, 'WarParticipantItem.GetParticipantTooltip',
             context='WarParticipantItem.GetCharacter', person=True),
    ))


# --- condiciones de la paz ---
TAB_LABEL = f'{WO}.GetCurrentTabEffectsLabel'
OTHER_EFFECTS = f'{WO}.GetCurrentTabEffectsDescription'
DEFEAT = f'{WO}.IsEffectsTabDefeat'
ADVENTURER = f"{WO}.GetPlayer.GetGovernment.IsType('landless_adventurer_government')"
HOSTAGES = f'And({PEACE}, Not({DEFEAT}))'
HOSTAGES_OK = f'And({HOSTAGES}, And({WO}.DoesAllowHostages, Not({ADVENTURER})))'
HOSTAGE_OPEN = f'And({PEACE}, {HX}.IsOpen)'
HOSTAGE_LIST = f'{HX}.GetCharacterList.GetList'


def hostage_pick(key: str, label: str, kind: str) -> tuple[Scalar, Scalar]:
    """«Ofrecer: Edith. Intro: elegir» o «Ofrecer: nadie…»; Intro abre la elección del juego.

    Dos elementos: Select_CString no cortocircuita y el nombre de un cautivo no elegido daría
    errores de script en cada pulso.
    """
    chosen = f'{HX}.HasSelected{kind}Character'
    character = f'{HX}.Get{kind}Character'
    pick = Act(f'{HX}.Open{kind}Hostage', enabled=f'{HX}.CanExchangeHostage',
               reason="'Ahora no se pueden intercambiar cautivos.'", reread=False)
    info = "Localize('WAR_OVERVIEW_HOSTAGE_INFO')"
    return (Scalar(key, join([f"Localize('{label}')", "': '", name(character), "'. Intro: elegir otro'"]),
                   f'And({HOSTAGES_OK}, {chosen})', detail=info, action=Act(f'{HX}.Open{kind}Hostage', reread=False)),
            Scalar(f'{key}_none', join([f"Localize('{label}')", "': nadie. Intro: elegir'"]),
                   f'And({HOSTAGES_OK}, Not({chosen}))', detail=info, action=pick))


ACCEPTS = (f"Select_CString({HX}.GetRecipient.IsPlayer, '', Select_CString({HX}.WouldPotentiallyAcceptHostage(CharacterListItem.Self), "
           f"'lo aceptaría', 'no lo aceptaría'))")
CHOOSE = Act("CharacterListItem.OnClick('character')", enabled='CharacterListItem.IsSelectable',
             reason='CharacterListItem.GetUnselectableReason', said=join(["'Elegido: '", name('Character')]))
HOSTAGE_SEGMENTS = (
    Scalar('hostages_disallowed', join(["'No se puede usar a los cautivos para solucionar la '", CB_NAME]),
           f'And({HOSTAGES}, Not({WO}.DoesAllowHostages))'),
    Scalar('hostages_adventurer', "Localize('WAR_OVERVIEW_HOSTAGES_DISALLOWED_LANDLESS_ADVENTURER')",
           f'And({HOSTAGES}, And({WO}.DoesAllowHostages, {ADVENTURER}))'),
    *hostage_pick('hostage_offer', 'WAR_OVERVIEW_HOSTAGE_OFFER', 'Offer'),
    *hostage_pick('hostage_demand', 'WAR_OVERVIEW_HOSTAGE_DEMAND', 'Demand'),
    # Elección de cautivos (window_exchange_hostages, ventana interior de la misma raíz).
    Scalar('hostage_window', join([f'{HX}.GetHeader', "'. '", f'{HX}.GetActionInfo']), HOSTAGE_OPEN),
    character_list.candidates('hostage_candidates', HOSTAGE_LIST, extra=ACCEPTS,
                              more=f'{HX}.GetAcceptanceTooltipBreakdown(CharacterListItem.Self)', action=CHOOSE,
                              available=HOSTAGE_OPEN),
    Scalar('hostage_nobody', "Localize('NO_CHARACTERS_TO_SELECT')", f'And({HOSTAGE_OPEN}, IsDataModelEmpty({HOSTAGE_LIST}))'),
    Scalar('hostage_clear', "'Quitar la elección: Intro'", f'And({HOSTAGE_OPEN}, {HX}.CanClear)',
           action=Act(f'{HX}.OnClear', said="'Elección quitada.'")),
    Scalar('hostage_confirm', join(["Localize('CONFIRM')", f"Select_CString({HX}.CanSend, ': Ctrl+Intro', '. No disponible')"]),
           HOSTAGE_OPEN, ctrl=(Act(f'{HX}.Send', enabled=f'{HX}.CanSend', said="'Cautivo confirmado.'"),)),
    Scalar('hostage_close', "'Cerrar la elección de cautivos: Intro'", HOSTAGE_OPEN,
           action=Act(f'{HX}.Close', said="'Elección de cautivos cerrada.'")),
)
LABEL = f'{WO}.GetSendButtonLabel'
TOOLTIP = f'{WO}.GetSendButtonTooltip'
PARTICIPANT = f'{WO}.IsPlayerParticipant'
PEACE_CATEGORY = Category('peace', "Localize('WAR_OVERVIEW_PEACE_TERMS')", (
    Scalar('peace_tab', join(["'Condiciones: '", TAB_LABEL]), detail=TAB_KEYS),
    Scalar('peace_main', f'{WO}.GetCurrentTabMainOutputDescription'),
    Scalar('peace_other', OTHER_EFFECTS, f"Not(EqualTo_string({OTHER_EFFECTS}, ''))"),
    *HOSTAGE_SEGMENTS,
    Scalar('answer', f'{WO}.GetAnswer', f'And({PARTICIPANT}, {WO}.NeedsAnswer)', detail=f'{WO}.GetAnswerReason'),
    Scalar('send', (f"Select_CString({WO}.CanSend, {join([LABEL, chr(39) + ': Ctrl+Intro' + chr(39)])}, "
                    f"{join([LABEL, chr(39) + '. No disponible: ' + chr(39), TOOLTIP])})"),
           PARTICIPANT, detail=TOOLTIP,
           ctrl=(Act(f'{WO}.Send', enabled=f'{WO}.CanSend', reason=TOOLTIP, said=join(["'Enviando: '", LABEL])),)),
), available=PEACE)

CATEGORIES = (WAR_CATEGORY, side('left', 'Left'), side('right', 'Right'), PEACE_CATEGORY)
# Saltos (el último que se cumple gana): Ctrl+1…3 nativos cambian la pestaña de la paz; la elección
# de cautivos se abre o se cierra. Un salto no se dispara desde un valor vacío (primera lectura): los dos
# estados de la elección tienen nombre.
TAB_JUMP = (f"Select_CString({PEACE}, {TAB_LABEL}, 'cerradas')", f"Select_CString({PEACE}, 'peace_tab', 'peace_keys')",
            f"Select_CString({PEACE}, 'peace', 'war')")
HOSTAGE_JUMP = (f"Select_CString({HOSTAGE_OPEN}, 'cautivos abierta', 'cautivos cerrada')",
                f"Select_CString({HOSTAGE_OPEN}, 'hostage_window', 'peace_tab')")
SHEET = Sheet(
    **sheet_options(SPEC), root=WO, root_widget='aac_war_overview_sheet', identity=f'UIntToString({WAR}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, ceded=(SEND, HOSTAGE_SEND),
    jumps=(TAB_JUMP, HOSTAGE_JUMP), valid=f'{WAR}.IsValid')
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'onclick = "{SEND}"', f'enabled = "[{WO}.CanSend]"', f'onclick = "{HOSTAGE_SEND}"',
           f'visible = "[{PEACE}]"', f'datamodel = "[{WO}.GetLeftSideParticipantItems]"',
           f'datamodel = "[{WO}.GetRightSideParticipantItems]"', f'text = "[{WO}.GetWarScore]"',
           f'text = "[{WO}.GetCurrentTabMainOutputDescription]"', f'text = "[{WO}.GetCurrentTabEffectsDescription]"',
           f'onclick = "[{WO}.SetEffectsTabDefeat]"', f'onclick = "[{WO}.SetEffectsTabWhitePeace]"',
           f'onclick = "[{WO}.SetEffectsTabVictory]"', 'shortcut = "tab_1"', 'shortcut = "tab_2"',
           f'onclick = "[HostageExchangeWindow.OpenOfferHostage]"', f'onclick = "[HostageExchangeWindow.OpenDemandHostage]"',
           f'datacontext = "[{HX}]"', 'war_overview_exchange_hostage_window = {}')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Alt+W (nativo), Intro en la lista de guerras (Ctrl+Mayús+W) o «Ver guerra»/«Ofrecer paz» del menú',
        'activate': 'Intro (ficha de un participante, elegir cautivo o beneficiario)',
        'menu': 'Mayús+Intro sobre un participante (menú de interacciones)',
        'effects': 'Ctrl+1…3 (nativo: rendición, paz blanca, imponer exigencias; sin paz blanca, Ctrl+2)',
        'confirm': 'Ctrl+Intro sobre Enviar o Confirmar (los botones nativos ceden Intro y Alt+C)',
        'close': 'Escape (nativo)'})
