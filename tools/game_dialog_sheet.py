"""Confirmaciones del juego (base_dialog de shared/dialogs.gui) con el motor de hojas (0.3.6).

Run 8311c665: al asignar un jefe de espías que reemplazaba a un vasallo poderoso,
el juego abrió «Despedir consejero» (basic_confirmation_popup). La ventana no se
leía, la hoja de debajo conservaba el foco y su botón «Despedir» aceptaba con
Intro; el Escape siguiente la canceló sin que el jugador supiera que existía.

Todas las ventanas de diálogo del juego derivan del tipo base_dialog (contexto
GameDialog: título, descripción, texto de aceptar, CanAccept y el motivo si no
se puede): confirmaciones, avisos con «Aceptar», renombrar… La hoja va en el
tipo y sirve para todas. Su apertura se observa con los _show/_hide del tipo
(se escriben los estados de Animation_ShowHide_Standard, el mismo efecto, con la
marca aac_gd_open).

Decisión del jugador (11 de octubre de 2026): lo que el juego confirma con Intro
va con Ctrl+Intro (GameDialog.Accept). Los botones nativos de aceptar ceden
Intro y Alt+C mientras haya una hoja o un evento con el foco; Escape cancela
(nativo, en las confirmaciones).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import ACTIVE, tick
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options, window_output
from shortcut_diagnostics import join, set_value

SPEC = campaign_sheets.spec('game_dialog')
SOURCE = 'game/gui/shared/dialogs.gui'
TYPE = 'base_dialog'
NOTICES = ('', 'open', 'category', 'nativekey')
D = 'GameDialog'
ACCEPT = f'[{D}.Accept]'
LABEL = f"Select_CString(EqualTo_string({D}.GetAcceptText, ''), Localize('OK_BUTTON'), {D}.GetAcceptText)"
CONFIRM = Act(f'{D}.Accept', enabled=f'{D}.CanAccept', reason=f'{D}.GetCanAcceptBlocker',
              said=join(["'Aceptado: '", f'{D}.GetTitle']))
CATEGORIES = (
    Category('dialog', f'{D}.GetTitle', (
        Scalar('title', f'{D}.GetTitle'),
        Scalar('description', f'{D}.GetDescription', f'Not(EqualTo_string({D}.GetDescription, \'\'))'),
        Scalar('accept', join([LABEL, f"Select_CString({D}.CanAccept, ': Ctrl+Intro', "
                                      f"Concatenate('. No disponible: ', {D}.GetCanAcceptBlocker))"]),
               detail=f'{D}.GetCanAcceptBlocker'),
        # Solo las confirmaciones (texto de aceptar propio) tienen Cancelar con Escape.
        Scalar('cancel', "'Escape cancela.'", f"Not(EqualTo_string({D}.GetAcceptText, ''))"),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=D, root_widget='aac_game_dialog_sheet', identity=f'{D}.GetTitle',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, confirm=(CONFIRM,), ceded=(ACCEPT,))
SEEN = 'aac_gd_seen'
VARIABLES = SHEET.variables() + (SEEN,)
MARKERS = ('type base_dialog = window {', 'using = Animation_ShowHide_Standard', 'text = "[GameDialog.GetTitle]"',
           'text = "[GameDialog.GetDescription]"', 'onclick = "[GameDialog.Accept]"', 'enabled = "[GameDialog.CanAccept]"',
           'onclick = [GameDialog.Decline]')
SHOW_HIDE = '''state = {{
            name = _show
            using = Animation_FadeIn_Standard
            {show}
        }}

        state = {{
            name = _hide
            using = Animation_FadeOut_Standard
            {hide}
        }}'''


def dialog_type(source: str):
    found = [b for b in parse(source).descendants() if b.kind == 'window' and b.get('name') == TYPE]
    if len(found) != 1:
        raise ValueError(f'Tipo {TYPE} no reconocido.')
    return found[0]


def adapt_window(source: str, session: str) -> str:
    """Hoja al final del tipo base_dialog y marca de apertura en sus _show/_hide."""
    from gui_source import apply_edits
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {TYPE} no reconocida: {marker}')
    block = dialog_type(source)
    using = [p for p in block.properties if p.key == 'using' and p.value == 'Animation_ShowHide_Standard']
    if len(using) != 1:
        raise ValueError(f'Animación de {TYPE} no reconocida.')
    states = SHOW_HIDE.format(show=set_value(SHEET.v('open'), "'yes'", 'on_start'),
                              hide=set_value(SHEET.v('open'), "''", 'on_start'))
    SHEET.check_shortcuts(parse(source))
    return apply_edits(source, [(using[0].start, using[0].end, states),
                                (block.closing, block.closing, '\n' + beat() + '\n' + SHEET.window_widgets(session))])


def beat() -> str:
    """Latido dentro del diálogo: mientras exista, marca aac_gd_open y aac_gd_seen.

    Run 8311c665 → 0.3.6: con «Despedir consejero» abierto la marca de _show nunca se
    fijó (la sonda no vio game_dialog=1); el juego crea estas ventanas para cada diálogo.
    El latido arranca al crearse (trigger_on_create) y el HUD borra la apertura cuando
    deja de latir.
    """
    statements = set_value(SHEET.v('open'), "'yes'") + '\n' + set_value(SEEN, "'yes'")
    return f'''widget = {{ name = aac_gd_beat size = {{ 1 1 }} alwaystransparent = yes
        {tick('aac_gd_beat', statements)}
    }}'''


def watch() -> str:
    """En el HUD: sin latido durante un pulso de 0,15 s, el diálogo está cerrado."""
    statements = (set_value(SHEET.v('open'), f"Select_CString(GetVariableSystem.HasValue('{SEEN}', 'yes'), 'yes', '')") + '\n' +
                  set_value(SEEN, "''"))
    return f'''widget = {{ name = aac_gd_watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_gd_watch', statements, '0.15')}
    }}'''


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + watch() + '\n' + SHEET.hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'confirm': 'Ctrl+Intro (aceptar; el botón nativo cede Intro)',
                                              'close': 'Escape (nativo, cancela)'})
