"""Corte real (Mayús+F2, royal_court_window, window_royal_court.gui) con el motor de hojas (0.6.23, AACRK1).

No es la Corte de F5 (court_sheet). Diseño en docs/diseno-corte-real-2026-10-30.md y entrega en docs/corte-real-0.6.23.md.
La abre el botón del HUD (Mayús+F2), la ficha, el inventario o la vista de idioma; la ventana tiene `_show`/`_hide` propios, así que
la apertura es la de un diálogo (`main_tab_sheet.adapt_dialog`). Se compone con la adaptación de eventos (`observe_parent`,
`aac_court_window_active`), que `generate_events` aplica después sobre esta salida.

Zona fija «Corte real» (se abre aquí): el encabezado (nivel, «Corte real de [título]», nombre del nivel y pestaña activa) y las cuatro
pestañas con icono (Salón del Trono, Artefactos, Grandeza y Elementos visuales), que Intro activa; Ctrl+1…3 siguen nativos y la hoja
sigue la pestaña. Esta primera entrega lee el **Salón del Trono**: las situaciones de corte (Intro las abre) y «Celebrar corte» (o «Pedir
audiencia» en la corte del señor), que abre el detalle de decisión ya accesible. Artefactos, Grandeza y Visuales anuncian «Lectura pendiente».

Fuera: el modo foto y los personajes de la escena (solo se alcanzan con el ratón, sin lista en el modelo de datos); las inspiraciones no
tienen reconocimiento hecho.

Los widgets de una hoja corren su ciclo al crearse aunque la ventana no se vea: todo dato que dependa de la decisión o de un evento va en
contenedores `lazy` o con la condición dentro de la sentencia.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import courtier_item as card
import main_tab_sheet
from gui_expr import YES, chain, num
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Tab, pending, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('royal_court')
SOURCE = 'game/gui/window_royal_court.gui'
ROOT = 'royal_court_window'
NOTICES = ('', 'open', 'category', 'tab', 'native', 'nativekey')
W = 'RoyalCourtWindow'
text = card.text
DLC = "HasDlcFeature('royal_court')"
LEVEL = 'CourtGrandeurData.GetCurrentLevel'
EXPECTED = 'CourtGrandeurData.GetMinimumExpectedLevel'
EVENTS = 'LocalPlayerCourtEvents.GetNumberCourtEvents'
PENDING = 'Character.GetNumPendingCourtEvents'
NEW_ARTIFACTS = "LocalPlayerNewArtifacts.GetNumNewArtifactsOfCategory( 'court' )"
OPEN_EVENT = 'CourtEventWindow.GetEventWindowInsert.HasOpenEvent'

# --- pestañas (Ctrl+1…3 nativos) ---
TABS = (
    Tab('throne', f'{W}.IsActiveThroneTab', "Localize('ROYAL_COURT_TAB_THRONE')"),
    Tab('artifacts', f'{W}.IsActiveArtifactsTab', "Localize('ROYAL_COURT_TAB_COURT_ARTIFACTS')"),
    Tab('grandeur', f'{W}.IsActiveGrandeurTab', "Localize('ROYAL_COURT_TAB_COURT_GRANDEUR')"),
    Tab('visuals', f'{W}.IsActiveVisualsTab', "Localize('ROYAL_COURT_TAB_COURT_VISUALS')"),
)
SHORTCUT = {'throne': ', Ctrl+1', 'artifacts': ', Ctrl+2', 'grandeur': ', Ctrl+3', 'visuals': ''}
BADGES = {
    'throne': join([text(', '), num(f'Add_int32({EVENTS}, {PENDING})')]),
    'artifacts': join([text(', '), num(NEW_ARTIFACTS)]),
    'grandeur': f"Select_CString(LessThan_int32({LEVEL}, {EXPECTED}), ', por debajo de lo esperado', '')",
    'visuals': "''",
}
BADGE_ON = {
    'throne': f"GreaterThan_int32(Add_int32({EVENTS}, {PENDING}), '(int32)0')",
    'artifacts': f"GreaterThan_int32({NEW_ARTIFACTS}, '(int32)0')",
}
TAB_SHOWN = {'throne': YES, 'artifacts': YES, 'grandeur': DLC,
             'visuals': f'And({DLC}, {W}.ShouldShowCourtVisualsTab)'}


# LocalPlayerCourtEvents y LocalPlayerNewArtifacts no son globales: la ventana los pone como datacontext (primera prueba: las filas
# del Trono y de Artefactos quedaron mudas, sin error en el registro).
TAB_CONTEXT = {'throne': 'AccessLocalPlayerCachedData.AccessCourtEvents', 'artifacts': 'AccessLocalPlayerCachedData.AccessNewArtifacts'}


def set_tab(key: str) -> str:
    return f"{W}.SetActiveTab( '{key}' )"


def tab_row(tab: Tab) -> Scalar:
    key = tab.key
    badge = card.when(BADGE_ON[key], BADGES[key]) if key in BADGE_ON else BADGES[key]
    label = join([tab.label, f"Select_CString({tab.shown}, ', activa', '')", badge, text(SHORTCUT[key])])
    # Un clic nativo de Artefactos limpia además la lista y la selección (tab_2): la hoja los repite.
    then = ("VariableSystem.Clear( 'artifacts_tab' )", f'{W}.ClearSelectedArtifact', f'{W}.ClearSelectedSlot')         if key == 'artifacts' else ()
    return Scalar(f'tab_{key}', label, TAB_SHOWN[key], detail=TAB_DETAIL[key], context=TAB_CONTEXT.get(key),
                  action=Act(set_tab(key), f'Not({tab.shown})', text('Ya está abierta'), reread=False, then=then))


PLURAL = "GreaterThan_int32({n}, '(int32)1')"
TAB_DETAIL = {
    'throne': join([
        card.when(f"GreaterThan_int32({PENDING}, '(int32)0')",
                  text('Desde que celebraste corte ('), 'Character.GetLastTriggeredPendingCourtEventsDate.GetStringLong', text('), '),
                  num(PENDING), f"Select_CString({PLURAL.format(n=PENDING)}, ' situaciones nuevas. ', ' situación nueva. ')"),
        card.when(f"GreaterThan_int32({EVENTS}, '(int32)0')",
                  text('Tienes '), num(EVENTS), f"Select_CString({PLURAL.format(n=EVENTS)}, ' situaciones', ' situación')",
                  text(' sin resolver'))]),
    'artifacts': card.when(f"GreaterThan_int32({NEW_ARTIFACTS}, '(int32)0')",
                           text('Tienes '), num(NEW_ARTIFACTS), f"Select_CString({PLURAL.format(n=NEW_ARTIFACTS)}, ' artefactos de la corte nuevos', "
                                                                f"' artefacto de la corte nuevo')"),
    'grandeur': card.when(f'LessThan_int32({LEVEL}, {EXPECTED})', text('Tu grandeza de la corte está por debajo de lo que esperan de ti')),
    'visuals': "''",
}

# --- encabezado común (zona fija) ---
HEADER = Scalar(
    'header', join([card.when(DLC, num(LEVEL), text('. ')), text('Corte real de '), 'Character.GetPrimaryTitle.GetNameNoTierNoTooltip',
                    card.when(DLC, text('. '), f'GetCourtGrandeurLevelModifier( {LEVEL} ).GetName'),
                    text('. '), chain([(t.shown, t.label) for t in TABS], "''")]),
    detail=card.when(DLC, text('Nivel de grandeza '), num(LEVEL), text('. '),
                     f'CourtGrandeurWindow.GetModifierDescForLevelCumulative( {LEVEL} )'),
    context='RoyalCourtWindow.GetCourtGrandeurWindow')

# --- Salón del Trono ---
ITEM = 'CourtEventItem'
EVENT_ROWS = Rows(
    'situations', 'CourtEventWindow.GetCourtEventItems',
    # El tooltip del juego ya trae «quedan N días»; es una CUTF8String y Concatenate la descarta en silencio (prueba del 30 de
    # octubre: la fila con el sufijo quedó vacía y se leyó el detalle), así que la fila es el tooltip tal cual.
    f'{ITEM}.GetTooltip',
    f'{ITEM}.GetTooltip',
    action=Act(f'CourtEventWindow.OpenEvent( {ITEM}.Self )', f'Not({OPEN_EVENT})', text('Ya hay un evento de corte abierto'),
               reread=False),
    available=f"{W}.GetCharacter.IsLocalPlayer")

HOLD = "GetDecisionWithKey( 'hold_court_decision' )"
PETITION = "GetDecisionWithKey( 'petition_liege_decision' )"
OWN_COURT = f'{W}.GetCharacter.IsLocalPlayer'


def decision_row(key: str, decision: str, shown: str, before: tuple[str, ...] = (), then: tuple[str, ...] = ()) -> Scalar:
    """Botón de la ventana que abre el detalle de una decisión (Decision = el contexto)."""
    possible = f'And(Decision.IsPossibleForPlayer, Not({OPEN_EVENT}))'
    # Mismo orden que el botón nativo: lo previo, el detalle y lo posterior.
    clicks = (*before, f'{W}.OpenDecisionDetailView( {decision} )', *then)
    return Scalar(
        key, join(['Decision.GetTitleForPlayer', f"Select_CString({possible}, '. Intro: abrir', '. No disponible')"]),
        f'And({shown}, {decision}.IsShownForPlayer)',
        join(['Decision.GetTitleForPlayer', text('. '), 'Decision.GetShortDescForPlayer',
              card.when(f'Not(StringIsEmpty(Decision.GetCommandDescForPlayer))', text('. '), 'Decision.GetCommandDescForPlayer')]),
        context=decision, lazy=True,
        action=Act(clicks[0], possible,
                   join([card.when(OPEN_EVENT, text('Hay un evento de corte abierto. ')), 'Decision.GetShortDescForPlayer']),
                   reread=False, then=clicks[1:]))


HOLD_COURT = decision_row('hold_court', HOLD, f'And({DLC}, {OWN_COURT})')
PETITION_LIEGE = decision_row('petition_liege', PETITION, f'{W}.IsLiegesCourt', before=(f'{W}.SetPetitionerCharacter( GetPlayer )',),
                              then=("GetVariableSystem.Set('show_decision_step_two', 'true')",))

PHOTO = Scalar('photo_mode', "Localize('ROYAL_COURT_SCREENSHOT_BUTTON_TT')",
               f'And({OWN_COURT}, {W}.IsActiveThroneTab)', "''")

HEADER_CATEGORY = Category(
    'court', text('Corte real'), (HEADER, *(tab_row(tab) for tab in TABS)), empty=text('Sin corte real.'))
CATEGORIES = (
    HEADER_CATEGORY,
    Category('throne', TABS[0].label, (EVENT_ROWS, HOLD_COURT, PETITION_LIEGE, PHOTO), empty=text('Sin situaciones de corte.'),
             tab='throne'),
    pending(TABS[1]), pending(TABS[2]), pending(TABS[3]),
)
class RoyalCourtSheet(Sheet):
    def extra_keys(self) -> str:
        # Elementos visuales no tiene atajo nativo; Ctrl+4 (tab_4) lo abre, como Ctrl+1…3 abren las otras (el jugador lo pulsó).
        shown = f"And({self.live}, And({TAB_SHOWN['visuals']}, Not({TABS[3].shown})))"
        return self.button(f'{self.p}tab_visuals', 'tab_4', shown, [], extra=f'onclick = "[{set_tab("visuals")}]"')


SHEET = RoyalCourtSheet(
    **sheet_options(SPEC), root=W, root_widget='aac_royal_court_sheet', identity='UIntToString(Character.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = (f'onclick = "[{W}.Close]"', f"onclick = \"[{W}.SetActiveTab( 'throne' )]\"", 'datamodel = "[CourtEventWindow.GetCourtEventItems]"',
           f"onclick = \"[{W}.OpenDecisionDetailView( GetDecisionWithKey( 'hold_court_decision' ) )]\"",
           f"onclick = \"[{W}.SetPetitionerCharacter( GetPlayer )]\"")


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=False)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=f'{W}.IsActive…Tab', shortcuts={
        'tabs': 'Ctrl+1…3 (nativo); Intro sobre una pestaña la abre',
        'open': 'Intro (situación de corte: abrirla; Celebrar corte o Pedir audiencia: detalle de decisión)', 'close': 'Escape (nativo)'})
