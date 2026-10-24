"""Pretendientes a un título (claimants_window, window_title_claimants.gui) con el motor de hojas (0.6.8, AACCL1).

Se abre con Intro sobre «Pretendientes» en la categoría Acciones de la hoja del título (TitleViewWindow.ToggleClaimants, el botón
nativo). Una categoría con la cabecera (el título y cuántos pretendientes hay) y la lista de pretendientes en el orden de la ventana
(fuerza militar): cada uno dice su nombre, el tipo de derecho (no reivindicado, reivindicado o implícito) y si es un aliado que no
supone una amenaza. Mayús+V da la comparación de fuerzas (la del pretendiente, sus aliados y la tuya) y el parentesco con la dinastía.
Intro abre la ficha del pretendiente y cierra esta ventana y la del título (como las listas de personas de casa y dinastía: sus hojas
están por encima de F1 y conservarían el foco). Escape (nativo) cierra y vuelve a la hoja del título.

0.6.11: cada pretendiente dice lo que muestra su tarjeta (edad, parentesco, opinión, iconos del retrato, derecho y casa).
Sin lectura: el desplegable «Ordenar por» (la lista de opciones no tiene función de datos).
Apertura con latido: la ventana hereda sus _show/_hide de una plantilla y se crea en cada uso.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
import courtier_item as card
from gui_expr import fixed, num, years
from sheet_engine import Category, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('claimants')
SOURCE = 'game/gui/window_title_claimants.gui'
ROOT = 'claimants_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'ClaimantsWindow'
C = 'GuiClaimant'
TITLE = f'{W}.GetParent.GetTitle'
STRENGTH = f'{C}.GetMilitaryStrengthInfo'
ALLY = f"Select_CString({C}.IsAlly, ', aliado tuyo, no es una amenaza', '')"
# Fuerza (strength_balance): la del pretendiente con sus aliados frente a la tuya (GuiMilitaryStrength). Los totales son
# CFixedPoint: IntToString directo es un error de tipo y el detalle (Mayús+V) no se publica (prueba del 23 de octubre de 2026).
DETAIL = join([f'{STRENGTH}.GetRatioName', "'. Fuerza del pretendiente: '", fixed(f'{STRENGTH}.GetTargetTotal'),
               "', aliados: '", num(f'{STRENGTH}.GetTargetAlliesCount'), "'. Tu fuerza: '", fixed(f'{STRENGTH}.GetViewerTotal'),
               "', aliados: '", num(f'{STRENGTH}.GetViewerAlliesCount'), "'. '", f'{STRENGTH}.GetRatioDescription'])
# Tres tipos de derecho, excluyentes como en la ventana; son booleanos del propio pretendiente, no hay nulos que evitar.
KIND = (f"Select_CString({C}.IsImplicit, 'Derecho implícito', "
        f"Select_CString({C}.IsPressed, 'Derecho reivindicado', 'Derecho no reivindicado'))")
# Llamar a Close sobre GetParent (también como datacontext) no carga: «requires non const promote», crash al iniciar en
# 0.6.8. La vista del título se cierra por su nombre, con la función global.
CLOSE = (f'{W}.Close', "CloseGameView( 'title_view_window' )")
# 0.6.11 (petición del jugador, captura del 24 de octubre de 2026): la tarjeta en el orden de la ventana. Nombre; el retrato
# (edad, parentesco, opinión hacia ti e iconos de estado, como los cortesanos); el tipo de derecho; y la casa (escudo y nombre,
# solo con dinastía). Mayús+V: relación completa, opinión desglosada, tooltip de cada icono, el concepto del derecho (y por qué
# no es una amenaza si es aliado) y la comparación de fuerzas.
RELATION = 'Character.GetRelationToString(GetPlayer)'
CARD = join(['Character.GetUINameNotMeNoTooltip', "', '", years('Character.GetAge'), card.dead(),
             card.when(f"Not(EqualTo_string({RELATION}, ''))", "', '", RELATION),
             *card.portrait(),
             "'. '", KIND, ALLY, card.when('Character.HasDynasty', "'. Casa '", 'Character.GetDynastyHouseNameNoTooltip')])
CLAIM_DETAIL = (f"Select_CString({C}.IsImplicit, Localize('game_concept_implicit_claim_desc'), Select_CString({C}.IsPressed, "
                "Localize('game_concept_pressed_claim_desc'), Localize('game_concept_unpressed_claim_desc')))")
CARD_DETAIL = join([*card.portrait_detail(), "'. '", CLAIM_DETAIL, card.when(f'{C}.IsAlly', "'. '", f'{C}.IsAllyDesc'), "'. '", DETAIL])
CLAIMANTS = Rows('claimant_rows', f'{W}.GetClaimants', CARD, CARD_DETAIL, context=f'{C}.GetCharacter', person=True,
                 person_then=CLOSE)
CATEGORIES = (
    Category('claimants', "Localize('TITLE_CLAIMANTS_HEADER')", (
        Scalar('heading', join(["'Pretendientes al título '", f'{TITLE}.GetNameNoTooltip', "': '",
                                num(f'GetDataModelSize({W}.GetClaimants)')])),
        CLAIMANTS,
    ), empty="'Sin pretendientes.'"),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_claimants_sheet', identity=f'{TITLE}.GetKey',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET),)
MARKERS = ('onclick = "[ClaimantsWindow.Close]"', 'datamodel = "[ClaimantsWindow.GetClaimants]"',
           'datacontext = "[GuiClaimant.GetCharacter]"', 'text = "TITLE_CLAIMANTS_HEADER"')


def adapt_window(source: str, session: str) -> str:
    """Latido y hoja al final de la raíz; los _show/_hide vienen de una plantilla, no hay marca de ciclo de vida."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    from gui_source import apply_edits, parse
    SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing,
                                 '\n' + main_tab_sheet.beat(SHEET) + '\n' + SHEET.window_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro sobre «Pretendientes» en las acciones de la hoja del título',
                                              'activate': 'Intro sobre un pretendiente (su ficha; cierra esta ventana y la del título)',
                                              'close': 'Escape (nativo, vuelve al título)'})
