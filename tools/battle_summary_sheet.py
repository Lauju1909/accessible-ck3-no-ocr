"""Resumen de batalla (battle_summary, window_battle_summary.gui) con el motor de hojas (0.7.11).

Pedido del jugador (7 de noviembre de 2026, con una captura de la ventana): Intro sobre «¡Victoria! Batalla de Ailech» en la
categoría Diplomacia del panel Tab (0.7.10) abría esta ventana y no se leía nada. «Teniendo en cuenta cómo la imagen
distribuye la información, para ser muy fiel a lo que un jugador que puede ver percibe.»

Contexto BattleSummaryWindow, sin datacontext en la raíz. La ventana la crea el motor (OnClick del aviso diplomático
END_OF_COMBAT o al terminar una batalla); tiene _show, _hide y un tercer estado «dismiss». Apertura por latido y la marca
de _show/_hide, como Ver guerra.

Categorías (Re Pág/Av Pág):
- Resumen. Primero la cabecera centrada («Victoria. Batalla en Ailech. 15 noviembre 874»: al abrir solo se lee el elemento
  enfocado) y después, en el orden de la imagen, de izquierda a derecha y de arriba abajo: tu comandante (Mayús+V: su tooltip;
  Intro: su ficha) y el estandarte de tu bando; las recompensas (oro, prestigio o fama, piedad o devoción, puntuación bélica, contribución); el
  comandante enemigo y su estandarte; las dos mitades de la barra de fuerzas con su tooltip; tus soldados (iniciales, bajas,
  supervivientes), el terreno (Mayús+V: sus efectos) y los del enemigo en el orden en que se ven (espejados); Detalles,
  Descartar (Intro; el botón nativo cede Intro y Alt+C), Ir allí y Ocultar (Escape, nativo).
- Soldados y Caballeros, solo con los detalles abiertos (Ctrl+1 y Ctrl+2 nativos; al cambiar, el cursor salta y se anuncia
  la categoría). Soldados: las tres fases (Total, Fase principal, Persecución), el orden, tus regimientos y los enemigos con
  sus tropas, muertes y bajas de la fase elegida. Caballeros: Estadísticas y Eventos; tus caballeros y los enemigos (muertes,
  destreza, herido, muerto; Intro: su ficha) o los eventos de la batalla. Al final de ambas, «Expandir automáticamente».

Pendiente (docs/resumen-batalla-0.7.11.md): el desplegable de criterio de orden, las secuencias de eventos de un caballero
(tooltip del evento), los contrarrestos y bonificaciones de terreno de cada regimiento (tooltip del icono).
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import campaign_sheets
import interaction_parts as parts
import main_tab_sheet
from gui_expr import chain, num, signed, truncated, whole as rounded
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Variant
from shortcut_diagnostics import join

# 0.7.13: otra vez en el registro de campaña (experimento de memoria); antes tenía un registro propio.
REGISTRY = campaign_sheets.REGISTRY
SPEC = REGISTRY.spec('battle_summary')
OPTIONS = dict(prefix=SPEC.prefix, focus=SPEC.focus, window=SPEC.window, protocol=SPEC.protocol, outbox=SPEC.outbox,
               opened=REGISTRY.opened(SPEC), peers=REGISTRY.peers(SPEC), yields=SPEC.yields, pause=False, submenu=SPEC.submenu)
SOURCE = 'game/gui/window_battle_summary.gui'
ROOT = 'battle_summary'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'BattleSummaryWindow'
RESULT = f'{W}.GetCombatResultData'
name = parts.name
whole = truncated   # |0 del juego: trunca (151,5 se ve 151). La puntuación bélica (|%0+=) sigue con `rounded`.
optional = parts.optional


def loc(key: str) -> str:
    return f"Localize('{key}')"


def text(literal: str) -> str:
    return f"'{literal}'"


SOLDIERS_SHOWN = f'{W}.IsSoldiersShown'
KNIGHTS_SHOWN = f'{W}.IsKnightsShown'
DETAILS = f'Or({SOLDIERS_SHOWN}, {KNIGHTS_SHOWN})'

# --- cabecera: «Victoria», BATTLE_SUMMARY_BATTLE_TITLE («Batalla en Ailech») y la fecha ---
# El título lee BattleSummaryWindow dentro de la cadena: desde la hoja saldría vacío («Data error», lección de Ver guerra en
# 0.4.1). Se monta con las mismas funciones y claves.
FLAVOR = chain([(f'{W}.IsMinorBattle', loc('BATTLE_SUMMARY_FLAVOR_MINOR_BATTLE')),
                (f'{W}.IsBigLosses', loc('BATTLE_SUMMARY_FLAVOR_BIG_LOSSES'))], loc('BATTLE_SUMMARY_FLAVOR_BATTLE'))
TITLE = join([FLAVOR, text(' en '), f'{W}.GetLocation.GetNameNoTooltip'])
# Al abrir solo se lee el elemento enfocado: la cabecera (resultado, título y fecha, centrada arriba) es el primero.
HEADER = Scalar('header', join([f'{W}.GetWonLostLabel', text('. '), TITLE, text('. '), f'{W}.GetEndDate']))

# --- comandantes y estandartes (portrait_torso con su tooltip; coa_realm_medium_crown) ---
# El comandante puede faltar: su texto solo se evalúa dentro de su datacontext y con él válido (lección de 0.6).


def commander(key: str, side: str, label: str) -> tuple[Scalar, Scalar]:
    character = f'{W}.Get{side}SideResult.GetCommander'
    participant = f'{W}.Get{side}SideMainParticipant'
    wounded = optional(f'{W}.IsKnightWounded(Character.Self)', join([text(', '), loc('BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT')]))
    lead = Scalar(f'{key}_commander', join([text(label), name('Character'), wounded]), f'{character}.IsValid',
                  detail=f'{W}.Get{side}SideCommanderTooltip', person='Character', context=character, lazy=True)
    # El estandarte derecho solo se ve si el comandante es gobernante (visible = Character.IsRuler).
    shown = f'{participant}.IsValid' if side == 'Left' else f'And({character}.IsValid, And({character}.IsRuler, {participant}.IsValid))'
    realm = Scalar(f'{key}_realm', join([text('Estandarte: '), name('Character')]), shown,
                   detail=f'{W}.Get{side}SideRealmFlagTooltip', person='Character', context=participant, lazy=True)
    return lead, realm


# --- recompensas (vbox gold, prestige, piety, warscore, contribution): valor y concepto, como se ven ---
LEADER = f'{RESULT}.PlayerIsWinnerWarLeader'


def reward(key: str, shown: str, value: str, concept: str, leader_concept: str | None = None) -> Scalar:
    label = (f"Select_CString({LEADER}, {loc(leader_concept)}, {loc(concept)})" if leader_concept else loc(concept))
    return Scalar(key, join([whole(value), text(' '), label]), shown)


WAR_SCORE = f'{W}.GetWarScore'
HUNDRED = f"Multiply_CFixedPoint({WAR_SCORE}, '(CFixedPoint)100')"
# |%0+=: porcentaje redondeado con signo («+26%»).
WAR_SCORE_TEXT = join([f"Select_CString(GreaterThan_CFixedPoint({WAR_SCORE}, '(CFixedPoint)0'), '+', '')", rounded(HUNDRED), text('% '),
                       loc('game_concept_war_score')])
CONTRIBUTION = f'{RESULT}.GetWarContribution(GetPlayer)'
# END_OF_COMBAT_CONTRIBUTION_TOOLTIP lee BattleSummaryWindow en la cadena: se monta igual.
CONTRIBUTION_TIP = join([text('Contribución bélica cambiada por '), signed(CONTRIBUTION)])
REWARDS = (
    reward('gold', f'{RESULT}.PlayerGotGold', f'{RESULT}.GetPlayerGoldGain', 'game_concept_gold'),
    reward('prestige', f'{RESULT}.PlayerGotPrestige', f'{RESULT}.GetPlayerPrestigeGain', 'game_concept_prestige',
           'game_concept_prestige_experience'),
    reward('piety', f'{RESULT}.PlayerGotPiety', f'{RESULT}.GetPlayerPietyGain', 'game_concept_piety', 'game_concept_piety_experience'),
    Scalar('war_score', WAR_SCORE_TEXT),
    Scalar('contribution', join([signed(CONTRIBUTION), text(' '), loc('game_concept_contribution')]),
           f'{RESULT}.GotWarContribution(GetPlayer)', detail=CONTRIBUTION_TIP),
)

# --- barra de fuerzas (progressbar left_ratio / right_ratio) y soldados (iniciales, bajas, supervivientes) ---


def bar(side: str, label: str) -> Scalar:
    return Scalar(f'{side.lower()}_bar', join([text(label), f'{W}.Get{side}TotalTooltip']), detail=f'{W}.Get{side}TotalTooltip')


def soldiers(side: str, label: str, mirrored: bool) -> Scalar:
    result = f'{W}.Get{side}SideResult'
    counts = [('BS_INITIAL_SOLDIERS', 'GetInitialNumberOfSoldiers'), ('BS_LOSSES', 'GetNumberOfLostSoldiers'),
              ('BS_SURVIVORS', 'GetNumberOfSurvivingSoldiers')]
    if mirrored:
        counts.reverse()
    pieces = [text(label)]
    for index, (key, getter) in enumerate(counts):
        pieces += [*([text(', ')] if index else []), loc(key), text(': '), whole(f'{result}.{getter}')]
    return Scalar(f'{side.lower()}_soldiers', join(pieces))


TERRAIN = f'{W}.GetLocation.GetTerrain'
# HOLDING_TERRAIN_TOOLTIP: nombre del terreno y sus efectos, en el contexto Terrain.
# Terrain no tiene IsValid (data_types): la ventana lo muestra siempre y la hoja también.
TERRAIN_ITEM = Scalar('terrain', join([text('Terreno: '), 'Terrain.GetNameNoTooltip']),
                      detail=join(['Terrain.GetNameNoTooltip', text('. '), 'Terrain.GetEffects']), context=TERRAIN, lazy=True)

# --- botones: Detalles y Descartar (bottom_buttons); Ir allí y Ocultar (buttons_window_control) ---
DISMISS = f'[{W}.Dismiss]'
BUTTONS = (
    Scalar('details', loc('BATTLE_SUMMARY_DETAILS'), f'Not({DETAILS})',
           action=Act(f'{W}.OnShowSoldiers', then=(f'{W}.RestoreSort',), reread=False)),
    # Descartar quita el aviso de la barra superior (Diplomacia); Ocultar (Escape) solo cierra la ventana.
    Scalar('dismiss', loc('DISMISS'), detail=text('Cierra el resumen y quita el aviso de la categoría Diplomacia del panel Tab.'),
           action=Act(f'{W}.Dismiss', said=text('Descartado.'))),
    Scalar('go_to', loc('GOTO_PROVINCE'), detail=join([text('Mueve la cámara a '), f'{W}.GetLocation.GetNameNoTooltip']),
           action=Act(f'{W}.GoToProvince', said=join([text('Cámara en '), f'{W}.GetLocation.GetNameNoTooltip']))),
    Scalar('hide', join([loc('MINIMIZE'), text(': Escape')]),
           detail=text('Oculta el resumen; el aviso sigue en la categoría Diplomacia del panel Tab.'),
           action=Act(f'{W}.Close', said=text('Resumen oculto.'))),
)

SUMMARY = Category('summary', text('Resumen'), (
    HEADER,
    *commander('left', 'Left', ''),
    *REWARDS,
    *commander('right', 'Right', 'Enemigo: '),
    bar('Left', 'Tu ejército. '),
    bar('Right', 'Ejército enemigo. '),
    soldiers('Left', 'Tus soldados: ', mirrored=False),
    TERRAIN_ITEM,
    soldiers('Right', 'Soldados enemigos: ', mirrored=True),
    *BUTTONS,
))

# --- detalles: pestañas (Ctrl+1 Soldados, Ctrl+2 Caballeros) ---
TAB_KEYS = join([text('Ctrl+1: '), loc('BATTLE_SUMMARY_SOLDIERS'), text('. Ctrl+2: '), loc('BATTLE_SUMMARY_KNIGHTS')])
AUTO = Scalar('auto_expand', join([loc('BATTLE_SUMMARY_AUTO_EXPAND'), f"Select_CString({W}.IsAutoExpand, ': sí', ': no')"]),
              detail=loc('BATTLE_SUMMARY_AUTO_EXPAND_TT'),
              action=Act(f'{W}.ToggleAutoExpand', said=f"Select_CString({W}.IsAutoExpand, 'Desactivado.', 'Activado.')"))
SORT = Scalar('sort_order', join([loc('BATTLE_SUMMARY_SORT_ORDER_DESC'), text(': '),
                                  f"Select_CString({W}.IsSortDescending, 'descendente', 'ascendente')"]),
              action=Act(f'{W}.ToggleSortOrder', then=(f'{W}.RestoreSort',),
                         said=f"Select_CString({W}.IsSortDescending, 'Ascendente.', 'Descendente.')"))


def tab(key: str, label: str, shown: str) -> Scalar:
    return Scalar(f'{key}_tab', join([text('Pestaña: '), loc(label)]), shown, detail=TAB_KEYS)


# Fases (button_standard_clean con regiment_tab): Intro hace los cuatro onclick del botón.
PHASES = (('total', 'BATTLE_SUMMARY_TOTAL', '3'), ('main', 'BATTLE_SUMMARY_MAIN_PHASE', '1'),
          ('pursuit', 'BATTLE_SUMMARY_PURSUIT', '2'))


def phase(key: str, label: str, number: str) -> Scalar:
    on = f"GetVariableSystem.HasValue('regiment_tab', '{key}')"
    return Scalar(f'phase_{key}', join([loc(label), optional(on, text(', seleccionado'))]), detail=loc(f'{label}_TT'),
                  action=Act(f"GetVariableSystem.Set('regiment_tab', '{key}')",
                             then=(f"{W}.SetDisplayedPhase('(int32){number}')", f'{W}.RestoreSort',
                                   "PdxGuiTriggerAllAnimations('battle_summary_kl_refresh')"),
                             said=join([loc(label), text(', seleccionado')])))


R = 'RegimentCombatStats'


def by_phase(total: str, main: str, pursuit: str) -> str:
    return chain([("GetVariableSystem.HasValue('regiment_tab', 'main')", whole(f'{R}.{main}')),
                  ("GetVariableSystem.HasValue('regiment_tab', 'pursuit')", whole(f'{R}.{pursuit}'))], whole(f'{R}.{total}'))


KILLS = by_phase('GetTotalKills', 'GetMainKills', 'GetPursuitKills')
LOSSES = by_phase('GetTotalLosses', 'GetMainLosses', 'GetPursuitLosses')
KILLS_TIP = chain([("GetVariableSystem.HasValue('regiment_tab', 'main')", loc('BATTLE_SUMMARY_KILLS_MAIN_TT')),
                   ("GetVariableSystem.HasValue('regiment_tab', 'pursuit')", loc('BATTLE_SUMMARY_KILLS_PURSUIT_TT'))],
                  loc('BATTLE_SUMMARY_KILLS_TOTAL_TT'))
LOSSES_TIP = chain([("GetVariableSystem.HasValue('regiment_tab', 'main')", loc('BATTLE_SUMMARY_LOSSES_MAIN_TT')),
                    ("GetVariableSystem.HasValue('regiment_tab', 'pursuit')",
                     join([text('Bajas durante fase de retirada. Muertes por las fuerzas de persecución: '),
                           whole(f'{R}.GetPursuitLossesByMaa'), text('. Abandonados en la retirada: '),
                           whole(f'{R}.GetPursuitLossesSelf')]))],
                   loc('BATTLE_SUMMARY_LOSSES_TOTAL_TT'))
# Fila de regimiento (widget_regiment_left/right): nombre, muertes, tropas restantes/iniciales y bajas de la fase elegida.
FIGURES = join([text(', '), loc('BATTLE_SUMMARY_KILLS'), text(': '), KILLS, text(', tropas: '), whole(f'{R}.GetFinalCount'),
                text(' de '), whole(f'{R}.GetInitialCount'), text(', '), loc('BATTLE_SUMMARY_SORT_LOSSES'), text(': '), LOSSES,
                optional(f"EqualTo_CFixedPoint({R}.GetFinalCount, '(CFixedPoint)0')", text(', aniquilado'))])
FIGURES_TIP = join([KILLS_TIP, text('. '), loc('BATTLE_SUMMARY_REGIMENT_COUNT'), text('. '), LOSSES_TIP])
# El nombre de un hombre de armas solo existe en sus filas: cada tipo de fila es una variante con su propio productor.
REGIMENT_VARIANTS = (
    Variant(f'{R}.IsLevy', join([loc('ARMY_VIEW_LEVIES'), FIGURES]), join([loc('ARMY_VIEW_LEVIES_TOOLTIP'), text('. '), FIGURES_TIP])),
    Variant(f'{R}.IsKnight', join([loc('BATTLE_SUMMARY_KNIGHTS'), FIGURES]), FIGURES_TIP),
    Variant(f'{R}.IsMaa', join([f'{R}.GetMenAtArmsType.GetNameNoTooltip', FIGURES]),
            join([f'{R}.GetMenAtArmsType.GetNameNoTooltip', text('. Tipo: '), f'{R}.GetMenAtArmsType.GetBaseTypeName', text('. '),
                  FIGURES_TIP])),
)


def regiments(key: str, model: str) -> Rows:
    return Rows(key, model, "''", variants=REGIMENT_VARIANTS, lazy=True, available=SOLDIERS_SHOWN)


LEFT_SOLDIERS = f'{W}.GetLeftSoldiersStats'
RIGHT_SOLDIERS = f'{W}.GetRightSoldiersStats'
SOLDIERS = Category('soldiers', loc('BATTLE_SUMMARY_SOLDIERS'), (
    tab('soldiers', 'BATTLE_SUMMARY_SOLDIERS', SOLDIERS_SHOWN),
    *(phase(*spec) for spec in PHASES),
    SORT,
    Scalar('own_soldiers', join([loc('BATTLE_SUMMARY_YOUR_SOLDIERS'), text(' ('), num(f'GetDataModelSize({LEFT_SOLDIERS})'), text(')')]),
           detail=loc('BATTLE_SUMMARY_KL_TT')),
    regiments('own_regiments', LEFT_SOLDIERS),
    Scalar('enemy_soldiers', join([loc('BATTLE_SUMMARY_ENEMY_SOLDIERS'), text(' ('), num(f'GetDataModelSize({RIGHT_SOLDIERS})'),
                                   text(')')]), detail=loc('BATTLE_SUMMARY_KL_TT')),
    regiments('enemy_regiments', RIGHT_SOLDIERS),
    Scalar('no_soldiers', loc('BS_NO_DETAILS_TO_SHOW'),
           f'And(IsDataModelEmpty({LEFT_SOLDIERS}), IsDataModelEmpty({RIGHT_SOLDIERS}))'),
    AUTO,
), available=SOLDIERS_SHOWN)

# --- caballeros: Estadísticas y Eventos (knight_tab) ---
STATS = "GetVariableSystem.HasValue('knight_tab', 'stats')"
EVENTS = "GetVariableSystem.HasValue('knight_tab', 'events')"


def knight_view(key: str, label: str, on: str) -> Scalar:
    return Scalar(f'knights_{key}', join([loc(label), optional(on, text(', seleccionado'))]),
                  action=Act(f"GetVariableSystem.Set('knight_tab', '{key}')",
                             then=(f'{W}.RestoreSort', "PdxGuiTriggerAllAnimations('battle_summary_knights_refresh')"),
                             said=join([loc(label), text(', seleccionado')])))


def fate(character: str, killed: str | None = None) -> str:
    """Herido y caído; la ventana consulta lo caído con RegimentCombatStats.GetKnight, no con Character.Self (0.7.13)."""
    killed = killed or character
    return join([optional(f'{W}.IsKnightWounded({character})', join([text(', '), loc('BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT')])),
                 optional(f'{W}.IsKnightKilled({killed})', join([text(', '), loc('BATTLE_SUMMARY_KNIGHTS_KILLED_TT')]))])


# Fila de caballero (widget_knight_left/right, datacontext RegimentCombatStats.GetKnight): nombre, muertes, destreza y lo que
# muestra el retrato (opinión hacia ti, calavera si ha muerto). La ventana pone Character.GetNameNoTooltip (nombre corto: sin
# patronímico), no el nombre completo de la interfaz (0.7.13).
KNIGHT_NAME = 'Character.GetNameNoTooltip'


def portrait_status(character: str) -> str:
    """Opinión hacia el jugador (el número del retrato) y «muerto» si el retrato lleva la calavera y la batalla no lo da por caído."""
    killed = f'{W}.IsKnightKilled({R}.GetKnight)'
    dead = f"Select_CString({character}.IsFemale, ', muerta', ', muerto')"
    return join([optional(f'Not({character}.IsLocalPlayer)',
                          join([text(', opinión '), signed(f'{character}.GetOpinionOf(GetPlayer)')])),
                 optional(f'And(Not({character}.IsAlive), Not({killed}))', dead)])


KNIGHT_ROW = join([KNIGHT_NAME, text(', '), loc('BATTLE_SUMMARY_KILLS'), text(': '), whole(f'{R}.GetTotalKills'), text(', '),
                   loc('game_concept_prowess'), text(': '), num('Character.GetProwess'), portrait_status('Character'),
                   fate('Character.Self', f'{R}.GetKnight')])
KNIGHT_TIP = join([loc('BATTLE_SUMMARY_KILLS_TOTAL_TT'), text('. '), loc('game_concept_prowess')])
LEFT_KNIGHTS = f'{W}.GetLeftKnightsStats'
RIGHT_KNIGHTS = f'{W}.GetRightKnightsStats'
ATTACKER = f'{W}.IsPlayerAttacker'
CULTURE_PLURAL = "Custom('KnightCulturePlural')"


def knights(key: str, model: str) -> Rows:
    return Rows(key, model, KNIGHT_ROW, KNIGHT_TIP, context=f'{R}.GetKnight', person=True,
                available=f'And({KNIGHTS_SHOWN}, {STATS})')


# Fila de evento (battle_events): el caballero propio, el título del evento y el enemigo. Un lado puede faltar (visible =
# Character.IsValid en la ventana): cada combinación es una variante con su productor.
LEFT_EVENT = f'BattleEvent.GetLeftCharacter({ATTACKER})'
RIGHT_EVENT = f'BattleEvent.GetRightCharacter({ATTACKER})'


def fighter(character: str, wound: str) -> str:
    return join([f'{character}.GetNameNoTooltip', text(', '), loc('BATTLE_SUMMARY_KILLS'), text(': '), whole(f'{W}.GetKnightKills({character})'),
                 text(', '), loc('game_concept_prowess'), text(': '), num(f'{character}.GetProwess'),
                 optional(wound, join([text(', '), loc('BATTLE_SUMMARY_KNIGHTS_WOUNDED_TT')])),
                 optional(f'{W}.IsKnightKilled({character})', join([text(', '), loc('BATTLE_SUMMARY_KNIGHTS_KILLED_TT')]))])


MESSAGE = join([f'BattleEvent.GetTitle({ATTACKER})', text(' '), f'{W}.GetEventSequenceSizeText({RIGHT_EVENT})'])
LEFT_WOUND = f'And(BattleEvent.IsWound, BattleEvent.IsShowForPlayer({ATTACKER}))'
RIGHT_WOUND = f'And(BattleEvent.IsWound, Not(BattleEvent.IsShowForPlayer({ATTACKER})))'
LEFT_OK, RIGHT_OK = f'{LEFT_EVENT}.IsValid', f'{RIGHT_EVENT}.IsValid'
EVENT_VARIANTS = (
    Variant(f'And({LEFT_OK}, {RIGHT_OK})', join([fighter(LEFT_EVENT, LEFT_WOUND), text('. '), MESSAGE, text('. '),
                                                 fighter(RIGHT_EVENT, RIGHT_WOUND)])),
    Variant(f'And({LEFT_OK}, Not({RIGHT_OK}))', join([fighter(LEFT_EVENT, LEFT_WOUND), text('. '), MESSAGE])),
    Variant(f'And(Not({LEFT_OK}), {RIGHT_OK})', join([MESSAGE, text('. '), fighter(RIGHT_EVENT, RIGHT_WOUND)])),
)
BATTLE_EVENTS = f'{W}.GetBattleEvents'
KNIGHTS = Category('knights', loc('BATTLE_SUMMARY_KNIGHTS'), (
    tab('knights', 'BATTLE_SUMMARY_KNIGHTS', KNIGHTS_SHOWN),
    knight_view('stats', 'BATTLE_SUMMARY_KNIGHTS_STATS', STATS),
    knight_view('events', 'BATTLE_SUMMARY_KNIGHTS_EVENTS', EVENTS),
    replace(SORT, key='knights_sort_order'),
    # BATTLE_SUMMARY_YOUR_KNIGHTS y _ENEMY_KNIGHTS leen BattleSummaryWindow en la cadena: se montan igual.
    Scalar('own_knights', join([text('Tus '), f'Character.{CULTURE_PLURAL}', text(' ('), num(f'GetDataModelSize({LEFT_KNIGHTS})'),
                                text(')')]), f'And({STATS}, {W}.GetLeftSideMainParticipant.IsValid)',
           context=f'{W}.GetLeftSideMainParticipant', lazy=True),
    knights('own_knight_rows', LEFT_KNIGHTS),
    Rows('events', BATTLE_EVENTS, "''", variants=EVENT_VARIANTS, lazy=True, available=f'And({KNIGHTS_SHOWN}, {EVENTS})'),
    Scalar('no_events', loc('BATTLE_SUMMARY_NO_EVENTS'), f'And({EVENTS}, IsDataModelEmpty({BATTLE_EVENTS}))'),
    Scalar('enemy_knights', join([text('('), num(f'GetDataModelSize({RIGHT_KNIGHTS})'), text(') '), f'Character.{CULTURE_PLURAL}',
                                  text(' enemigos')]), f'And({STATS}, {W}.GetRightSideMainParticipant.IsValid)',
           context=f'{W}.GetRightSideMainParticipant', lazy=True),
    knights('enemy_knight_rows', RIGHT_KNIGHTS),
    Scalar('no_knights', loc('BATTLE_SUMMARY_NO_KNIGHTS'),
           f'And({STATS}, And(IsDataModelEmpty({LEFT_KNIGHTS}), IsDataModelEmpty({RIGHT_KNIGHTS})))'),
    replace(AUTO, key='knights_auto_expand'),
), available=KNIGHTS_SHOWN)

CATEGORIES = (SUMMARY, SOLDIERS, KNIGHTS)
# Detalles, Ctrl+1 y Ctrl+2 cambian lo que se ve: el cursor salta a la pestaña y se anuncia la categoría.
SHOWN = chain([(SOLDIERS_SHOWN, "'soldados'"), (KNIGHTS_SHOWN, "'caballeros'")], "'resumen'")
TAB_JUMP = (SHOWN, chain([(SOLDIERS_SHOWN, "'soldiers_tab'"), (KNIGHTS_SHOWN, "'knights_tab'")], "'dismiss'"),
            chain([(SOLDIERS_SHOWN, "'soldiers'"), (KNIGHTS_SHOWN, "'knights'")], "'summary'"))
IDENTITY = join([f'{W}.GetEndDate', text('|'), f'{W}.GetLocation.GetNameNoTooltip', text('|'), f'{W}.GetWonLostLabel'])
SHEET = Sheet(
    **OPTIONS, root=W, root_widget='aac_battle_summary_sheet', identity=IDENTITY, categories=CATEGORIES, tabs=(),
    fixed_count=len(CATEGORIES), notices=NOTICES, ceded=(DISMISS,), jumps=(TAB_JUMP,))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'onclick = "{DISMISS}"', f'onclick = "[{W}.Close]"', f'onclick = "[{W}.GoToProvince]"',
           f'onclick = "[{W}.OnShowSoldiers]"', f'onclick = "[{W}.OnShowKnights]"', 'shortcut = "tab_1"', 'shortcut = "tab_2"',
           f'text = "[{W}.GetWonLostLabel]"', 'text = "BATTLE_SUMMARY_BATTLE_TITLE"', f'text = "[{W}.GetEndDate]"',
           f'datamodel = "[{LEFT_SOLDIERS}]"', f'datamodel = "[{RIGHT_SOLDIERS}]"', f'datamodel = "[{LEFT_KNIGHTS}]"',
           f'datamodel = "[{RIGHT_KNIGHTS}]"', f'datamodel = "[{BATTLE_EVENTS}]"', f'onclick = "[{W}.ToggleAutoExpand]"',
           f'onclick = "[{W}.ToggleSortOrder]"', f'text = "[{W}.GetWarScore|%0+=]"',
           f'tooltip = "[{W}.GetLeftTotalTooltip]"', f'tooltip = "[{W}.GetRightTotalTooltip]"',
           "onclick = \"[GetVariableSystem.Set( 'regiment_tab', 'pursuit' )]\"",
           "onclick = \"[GetVariableSystem.Set( 'knight_tab', 'events' )]\"")


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    result = main_tab_sheet.contract(campaign_sheets.spec('war_overview'), SHEET, tab_source=None, shortcuts={
        'open': 'Intro sobre una batalla en la categoría Diplomacia del panel Tab (o al terminar una batalla)',
        'activate': 'Intro (ficha de un comandante o caballero; Detalles, Descartar, Ir allí, Ocultar, fases, orden)',
        'menu': 'Mayús+Intro sobre un comandante o caballero (menú de interacciones)',
        'tabs': 'Ctrl+1 Soldados y Ctrl+2 Caballeros (nativos, con los detalles abiertos)',
        'confirm': 'Intro sobre Descartar (el botón nativo cede Intro y Alt+C)',
        'close': 'Escape (nativo: Ocultar)'})
    # main_tab_sheet.contract lee la apertura del registro global, donde esta hoja no está.
    return {**result, 'protocol': SPEC.protocol, 'focus': SPEC.focus, 'opened': REGISTRY.opened(SPEC)}
