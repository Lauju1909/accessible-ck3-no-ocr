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
from domicile_guard import guarded
from gui_expr import num, size, tick
from sheet_engine import Act, Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('war_overview')
SOURCE = 'game/gui/window_war_overview.gui'
ROOT = 'war_overview_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
WO = 'WarOverviewWindow'
WAR = f'{WO}.GetWar'
CB_NAME = f'{WAR}.GetActiveCB.GetType.GetName'
WAR_NAME = f'{WAR}.GetName'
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
    """«Bajas de Inglaterra: 1200 en batalla, 300 por desgaste, 2 personajes» (war_overview_center_panel_losses).

    La ventana da a cada cifra su tooltip: participantes (batalla), ATTRITION_LOSSES_TT (desgaste) y personajes.
    """
    s = f'{WO}.Get{side}'
    text = join(["Localize('LOSSES_WAR_OVERVIEW')", "' de '", header, "': '", num(f'{s}.GetBattleLosses'), "' en batalla, '",
                 num(f'{s}.GetAttritionLosses'), "' por desgaste, '", num(f'{s}.GetCharactersLost'), "' personajes'"])
    return Scalar(key, text, detail=join([f'{s}.GetParticipantLossesTooltip', "'. '", "Localize('ATTRITION_LOSSES_TT')", "'. '",
                                          f'{s}.GetCharacterLossesTooltip']))


RANK = f'{WO}.GetContributionRank(GetPlayer)'
MINE = f'{WO}.GetPlayerParticipantItem'
PARTICIPANT = f'{WO}.IsPlayerParticipant'
# 0.6 (crash al ver la guerra de otro gobernante desde F1, 22 de octubre de 2026): sin participar, GetPlayerParticipantItem es
# nulo y ShowContribution lo desreferencia (lectura en 0x8; R9 apuntaba a «aac_wo_publish»). El ciclo de un widget corre una vez al
# crearse aunque no se vea y And/Select_CString no cortocircuitan: la disponibilidad solo lee una variable que escribe un ciclo
# que arranca únicamente participando (trigger_when, como domicile_guard) más la comprobación de participar. La ventana nativa
# lo evita con visible_at_creation = no.
MINE_SHOWN = f'{SPEC.prefix}mine'
CONTRIBUTION_READY = f"And(GetVariableSystem.HasValue('{MINE_SHOWN}', 'yes'), {PARTICIPANT})"
CONTRIBUTION = Scalar('contribution', join([
    "Localize('WAR_OVERVIEW_MY_CONTRIBUTION')", "': '", num(f'{MINE}.GetContribution'), "' ('",
    num(f'{MINE}.GetContributionPercentage'), "' %)'",
    optional(f'{WO}.ShowContributionRank', join(["', puesto '", f"Select_CString(EqualTo_int32({RANK}, '(int32)0'), '-', IntToString({RANK}))"]))]),
    CONTRIBUTION_READY, detail=f'{MINE}.GetContributionTooltip')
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
# Orden de la ventana (war_overview_center_panel_*): cabecera (nombre, «Guerra iniciada» y el icono del casus belli), puntuación
# bélica con sus cuatro partes, bajas, contribución propia y beneficiario, y las pestañas de la paz. La comparación de fuerzas
# está en el panel del bando de la derecha (icon_strength_balance), no en el centro. Sin tooltip propio, sin detalle.
WAR_CATEGORY = Category('war', "Localize('game_concept_war')", (
    Scalar('war_name', WAR_NAME),
    # WAR_OVERVIEW_STARTED y WAR_OVERVIEW_ALLIES_* leen WarOverviewWindow dentro de la cadena: desde la hoja salen vacíos y dan
    # «Data error in loc string» en error.log (sesión del 22 de octubre). Se monta el texto con la misma función.
    Scalar('war_started', join(["'Guerra iniciada: hace '", f'{WO}.GetWarDuration'])),
    Scalar('war_cb', join(["'Casus belli: '", CB_NAME]), detail=CB_NAME),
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


def side(key: str, side_: str, strength: bool = False) -> Category:
    """Un bando en el orden de su panel: líder, postura, comparación de fuerzas (solo el panel derecho), soldados y aliados.

    Cada elemento lleva el tooltip de la ventana: el del retrato del líder, el de la postura, el de la comparación (icono),
    el del total de soldados (calidad y composición) y «Mostrar aliados», que Intro hace con el clic nativo (el bando
    despliega la lista de participantes: characterlist_left/right).
    """
    leader = f'{WO}.Get{side_}SideLeaderItem'
    stance = f'{leader}.IsAttacker'
    stance_name = f'{WO}.GetWarStanceName({stance})'
    participants = f'{WO}.Get{side_}SideParticipantItems'
    composition = f'{WO}.Get{side_}SideComposition'
    shown = f'characterlist_{side_.lower()}'
    row = join([name('Character'), "', '", 'WarParticipantItem.GetComposition.GetSoldierCountString', "' soldados'",
                optional('WarParticipantItem.ShowContribution',
                         join(["', contribución '", num('WarParticipantItem.GetContributionPercentage'), "' %'"]))])
    ratio = f'{WO}.GetMilitaryStrengthInfo'
    toggle = Act(f"GetVariableSystem.Toggle('{shown}')", reread=False,
                 said=f"Select_CString(GetVariableSystem.Exists('{shown}'), 'Aliados ocultos.', 'Aliados mostrados.')")
    return Category(key, f'{WO}.Get{side_}SideHeader', (
        # Run e1ac1d96: el líder jugador se oyó «tú,»: «Líder: tú».
        Scalar(f'{key}_leader', join(["'Líder: '", name(f'{leader}.GetCharacter')]), detail=f'{leader}.GetLeaderTooltip',
               person=f'{leader}.GetCharacter'),
        # La postura llegó vacía en algún caso (run e1ac1d96): sin nombre no hay elemento.
        Scalar(f'{key}_stance', stance_name, f"Not(EqualTo_string({stance_name}, ''))", detail=f'{WO}.GetWarStanceDesc({stance})'),
        *((Scalar(f'{key}_strength', join(["'Comparación de fuerzas: '", f'{ratio}.GetRatioName']),
                  detail=f'{ratio}.GetRatioDescription'),) if strength else ()),
        Scalar(f'{key}_soldiers', join(["Localize('WAR_OVERVIEW_TOTAL_SOLDIERS')", "': '", f'{composition}.GetSoldierCountString',
                                        optional(f"Not(EqualTo_string({composition}.GetArmyQualityName, ''))",
                                                 join(["', '", f'{composition}.GetArmyQualityName']))]),
               detail=join([f'{composition}.GetSoldierCountString', "'. '", f'{composition}.GetArmyQualityName', "'. '",
                            f'{composition}.GetArmyCompositionTooltip'])),
        Scalar(f'{key}_allies', join(["'Aliados ('", num(size(participants)), "')'"]), detail="Localize('WAR_OVERVIEW_SHOW_ALLIES')",
               action=toggle),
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
    # El tooltip de los dos retratos (WAR_OVERVIEW_HOSTAGE_PICK_OFFER/DEMAND); la explicación es el resumen entre ambos.
    info = f"Localize('WAR_OVERVIEW_HOSTAGE_PICK_{kind.upper()}')"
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
    Scalar('hostage_summary', join(["Localize('exchange_hostage_interaction')", "'. '", "Localize('WAR_OVERVIEW_HOSTAGE_INFO')"]),
           HOSTAGES_OK),
    *hostage_pick('hostage_demand', 'WAR_OVERVIEW_HOSTAGE_DEMAND', 'Demand'),
    Scalar('peace_main', f'{WO}.GetCurrentTabMainOutputDescription'),
    Scalar('peace_other', OTHER_EFFECTS, f"Not(EqualTo_string({OTHER_EFFECTS}, ''))"),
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
PEACE_CATEGORY = Category('peace', "Localize('WAR_OVERVIEW_PEACE_TERMS')", (
    Scalar('peace_tab', join(["'Condiciones: '", TAB_LABEL]), detail=TAB_KEYS),
    *HOSTAGE_SEGMENTS,
    Scalar('answer', f'{WO}.GetAnswer', f'And({PARTICIPANT}, {WO}.NeedsAnswer)', detail=f'{WO}.GetAnswerReason'),
    Scalar('send', (f"Select_CString({WO}.CanSend, {join([LABEL, chr(39) + ': Ctrl+Intro' + chr(39)])}, "
                    f"{join([LABEL, chr(39) + '. No disponible: ' + chr(39), TOOLTIP])})"),
           PARTICIPANT, detail=TOOLTIP,
           ctrl=(Act(f'{WO}.Send', enabled=f'{WO}.CanSend', reason=TOOLTIP, said=join(["'Enviando: '", LABEL])),)),
), available=PEACE)

CATEGORIES = (WAR_CATEGORY, side('left', 'Left'), side('right', 'Right', strength=True), PEACE_CATEGORY)
# Saltos (el último que se cumple gana): Ctrl+1…3 nativos cambian la pestaña de la paz; la elección
# de cautivos se abre o se cierra. Un salto no se dispara desde un valor vacío (primera lectura): los dos
# estados de la elección tienen nombre.
TAB_JUMP = (f"Select_CString({PEACE}, {TAB_LABEL}, 'cerradas')", f"Select_CString({PEACE}, 'peace_tab', 'peace_keys')",
            f"Select_CString({PEACE}, 'peace', 'war')")
HOSTAGE_JUMP = (f"Select_CString({HOSTAGE_OPEN}, 'cautivos abierta', 'cautivos cerrada')",
                f"Select_CString({HOSTAGE_OPEN}, 'hostage_window', 'peace_tab')")


class WarOverviewSheet(Sheet):
    def extra_keys(self) -> str:
        """Resuelve «hay contribución propia» solo participando (ver MINE_SHOWN)."""
        statement = set_value(MINE_SHOWN, f"Select_CString({MINE}.ShowContribution, 'yes', 'no')")
        reader = f'''widget = {{ name = {MINE_SHOWN} size = {{ 1 1 }} alwaystransparent = yes
            {tick(MINE_SHOWN, statement)}
        }}'''
        return guarded(MINE_SHOWN, (PARTICIPANT,), reader)

    def scalar_widgets(self, session: str, scalar: Scalar) -> str:
        result = super().scalar_widgets(session, scalar)
        if scalar.key == 'contribution':
            # Sus productores consultan el objeto nulo del observador: ni siquiera arrancan al crearse.
            result = result.replace('trigger_on_create = yes', f'trigger_when = "[{CONTRIBUTION_READY}]"')
        return result


SHEET = WarOverviewSheet(
    **sheet_options(SPEC), root=WO, root_widget='aac_war_overview_sheet', identity=f'UIntToString({WAR}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES, ceded=(SEND, HOSTAGE_SEND),
    jumps=(TAB_JUMP, HOSTAGE_JUMP), valid=f'{WAR}.IsValid')
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), MINE_SHOWN)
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
