"""Lecciones del tutorial y consejos reactivos (tutorial_window, window_tutorial.gui) con el motor de hojas (0.6.9, AACLC1).

Los consejos reactivos son las alertas «?» de la barra superior (se leen en Pistas, categoría Alertas); Intro sobre una
abre la lección, una ventana no modal que sigue abierta mientras se juega y que pide abrir otras ventanas («Abre la
vista Rito», «Abre la ventana Intriga y selecciona la pestaña Títeres»). Decisión del jugador (23 de octubre de 2026):
**aviso y atajo**, no toma el foco. Al aparecer la lección o cambiar de paso, con Campaña o Pistas con el foco, se
dice «Lección: título (1/5). Control Mayús T para leerla» (aviso newalert de Pistas); **Ctrl+Mayús+T** abre la hoja,
y Escape o la misma tecla devuelven el foco. Un paso nuevo con la hoja abierta se relee desde el título.

Orden de la ventana (de arriba abajo, como en la captura): título con el paso «(1/5)», el cierre «Leer más tarde» (la X
de la cabecera, con su tooltip), el texto, «Para continuar:» con la instrucción, la fila de tutorial completo o rápido y los
botones Atrás, Repetir, Omitir lección y Siguiente. **Omitir lección va con Ctrl+Intro** (decisión del jugador): es lo único
que no se puede deshacer; los demás con Intro. Siguiente deshabilitado dice la instrucción pendiente.

Los controles nativos Siguiente (Intro y Alt+C) y la X (Escape) se ceden: mientras otra hoja o un evento tienen el foco no
actúan. Con Campaña siguen como en el juego. Los tooltips que muestra la ventana son solo el de la X; los enlaces de
conceptos del texto (personajes, rito, fe) no tienen función de datos y no se leen aparte.

La ventana nativa es una instancia (`tutorial_window`) creada al cargar y visible solo con Tutorial.ShouldBeVisible: sus
widgets corren su ciclo una vez al crearse aunque no se vea (0.4.1), así que el latido y la tecla comprueban esa condición
dentro de sus propias sentencias. Sin _show/_hide propios en la instancia (los define el tipo): latido y vigilante.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
import reactive_advice
import suggestions_panel
from campaign_sheets import FREE_FOCUS
from gui_expr import ACTIVE, tick
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('lesson')
P = SPEC.prefix                       # 'aac_lc_'
SOURCE = 'game/gui/window_tutorial.gui'
ROOT = 'tutorial_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
T = 'Tutorial'
VISIBLE = f'{T}.ShouldBeVisible'
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'
OPEN = f"GetVariableSystem.HasValue('{P}open', 'yes')"
TOLD, GO, LATER, LATER_GO = f'{P}told', f'{P}go', f'{P}later', f'{P}later_go'
STEP = join([f'{T}.GetStepName', f"Select_CString(StringIsEmpty({T}.GetStepHeaderInfo), '', "
                                 f"Concatenate(' (', Concatenate({T}.GetStepHeaderInfo, ')')))"])
IDENTITY = join([f'{T}.GetStepName', "'|'", f'{T}.GetStepHeaderInfo'])
INSTRUCTIONS = join(["Localize('TUTORIAL_STEP_INSTRUCTIONS')", "' '", f'{T}.GetStepInstructions'])


def go(name: str) -> str:
    return f"{T}.OnClickTransition('{name}')"


def has(name: str) -> str:
    return f"{T}.HasTransition('{name}')"


def enabled(name: str) -> str:
    return f"{T}.IsTransitionEnabled('{name}')"


def button(name: str, *, hint: str = "''", said: str = "''", reason: str = "'No disponible ahora'", ctrl: bool = False):
    """Botón de la ventana: su texto, su presencia (HasTransition) y su acción nativa (OnClickTransition).

    Un botón sin transición no se evalúa (lazy): GetTransitionText de una transición que no existe no tiene dato.
    Deshabilitado, el texto lo dice; la acción anuncia el motivo.
    """
    act = Act(go(name), enabled(name), reason, said, reread=False)
    text = join([f"{T}.GetTransitionText('{name}')", hint, f"Select_CString({enabled(name)}, '', ', no disponible')"])
    return Scalar(name, text, has(name), lazy=True, **({'ctrl': (act,)} if ctrl else {'action': act}))


NEXT = button('next', reason=join(["'Aún no puedes continuar. '", f'{T}.GetStepInstructions']))
CATEGORIES = (
    Category('lesson', "'Lección'", (
        Scalar('title', join(["'Lección: '", STEP])),
        # La X de la cabecera: solo existe con la transición «read_later». Su tooltip es el único de la ventana.
        Scalar('later', "Localize('tutorial_lesson_button_read_later')", has('read_later'),
               detail="Localize('tutorial_lesson_button_read_later')", lazy=True,
               action=Act(go('read_later'), enabled('read_later'), "'No disponible ahora'", "'Lección guardada para leerla más tarde'",
                          reread=False)),
        Scalar('text', f'{T}.GetStepText'),
        Scalar('instructions', INSTRUCTIONS, f'{T}.HasStepInstructions', lazy=True),
        Scalar('explanation', join([f"{T}.GetTransitionText('full_tutorial_explanation')", "', '",
                                    f"{T}.GetTransitionText('quick_tutorial_explanation')"]),
               has('full_tutorial_explanation'), lazy=True),
        button('back'),
        button('repeat'),
        button('skip', hint="', tecla Control Intro'", said="'Lección omitida'", ctrl=True),
        NEXT,
    ), empty="'Sin lección.'"),
)


class LessonSheet(Sheet):
    def extra_keys(self) -> str:
        # Escape y Ctrl+Mayús+T devuelven el foco: la hoja deja de estar pedida y el vigilante conserva la lección.
        close = [(self.v('open'), "''")]
        return (self.button(f'{P}close', 'close_window', self.live, close) +
                self.button(f'{P}toggle', '_ctrl_shift_t', f'And({self.live}, {CTRL_SHIFT})', close))


# Siguiente (Intro y Alt+C) y la X (Escape) nativos: mientras otra hoja o un evento tienen el foco no actúan.
NEXT_CLICK = f"[{go('next')}]"
LATER_CLICK = f"[{go('read_later')}]"
SHEET = LessonSheet(
    **sheet_options(SPEC), root=T, root_widget='aac_lesson_sheet', identity=IDENTITY, valid=VISIBLE,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, ceded=(NEXT_CLICK, LATER_CLICK))
WANT = reactive_advice.WANT
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), TOLD, GO, LATER, LATER_GO, WANT)
MARKERS = ('tutorial_window = {', 'visible = "[And( Tutorial.ShouldBeVisible, Not(IsGameViewOpen(\'barbershop\')) )]"',
           'text = "[Tutorial.GetStepText]"', 'text = "[Tutorial.GetStepName]"',
           "onclick = \"[Tutorial.OnClickTransition('next')]\"", "onclick = \"[Tutorial.OnClickTransition('read_later')]\"",
           "onclick = \"[Tutorial.OnClickTransition('skip')]\"", "onclick = \"[Tutorial.OnClickTransition('back')]\"")


def announcement(session: str) -> str:
    """Aviso de lección nueva o de paso nuevo, por el buzón de avisos de Campaña de Pistas (newalert).

    Solo con Campaña con el foco (la misma condición de Ctrl+Mayús+T: el HUD no toma el foco desde Pistas), la hoja cerrada y
    el buzón libre; si no, espera y se dice después: Intro sobre una alerta abre la lección desde Pistas y el aviso sale al
    cerrar el panel. La identidad (título y paso) cambia con cada paso, también cuando se avanza sola al cumplir la
    instrucción. Con la hoja pedida solo se marca como dicha.
    """
    notify, rollover, ready = suggestions_panel.NOTIFY, 'aac_sg_nrollover', 'aac_sg_nready'
    fire = (f"And(Not(EqualTo_string({get(TOLD)}, {IDENTITY})), And({FREE_FOCUS}, And(Not({OPEN}), "
            f"And(EqualTo_string({get(notify)}, ''), GetVariableSystem.Exists('{ready}')))))")
    sending = f"GetVariableSystem.HasValue('{GO}', 'yes')"
    spent = f"EqualTo_string({get('aac_revision')}, {get(rollover)})"
    text = join(["'Lección: '", STEP, "'. Control Mayús T para leerla'"])
    wire = join([f"'help help {suggestions_panel.PROTOCOL}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'),
                 f"'|newalert|0|alerts|scalar|-1|0|AAC_CATEGORY||AAC_TAB||AAC_TEXT|'", text, "'|AAC_END|'"])
    statements = '\n'.join((
        set_value(GO, f"Select_CString(And({VISIBLE}, {fire}), 'yes', '')"),
        set_value('aac_generation', f"Select_CString(And({sending}, {spent}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        set_value('aac_revision', f"Select_CString({sending}, Select_CString({spent}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
        set_value(notify, f"Select_CString({sending}, {wire}, {get(notify)})"),
        set_value(TOLD, f"Select_CString(And({VISIBLE}, Or({sending}, {OPEN})), {IDENTITY}, {get(TOLD)})")))
    return f'''widget = {{ name = {P}announce size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, And(Not(IsPauseMenuShown), {VISIBLE}))]"
        {tick(P + 'announce', statements, '0.5')}
    }}'''


def later_notice(session: str) -> str:
    """Aviso de «Leer más tarde» cuando la X nativa (Escape) actuó con Campaña: la lección desaparece sin decir nada.

    CLAUDE.md: una acción nativa no anunciada pasa inadvertida al jugador ciego. La auditoría no permite anunciar la tecla
    (la hoja también usa close_window), así que el control nativo marca <prefijo>later antes de su onclick (adapt_window) y
    este widget del HUD lo dice por el buzón de avisos de Campaña. Con otra hoja en foco el control no actúa (ceded).
    """
    notify, rollover, ready = suggestions_panel.NOTIFY, 'aac_sg_nrollover', 'aac_sg_nready'
    sending = f"GetVariableSystem.HasValue('{LATER_GO}', 'yes')"
    spent = f"EqualTo_string({get('aac_revision')}, {get(rollover)})"
    wire = join([f"'help help {suggestions_panel.PROTOCOL}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'),
                 "'|newalert|0|alerts|scalar|-1|0|AAC_CATEGORY||AAC_TAB||AAC_TEXT|'",
                 "'Lección guardada para leerla más tarde. Sigue entre las alertas'", "'|AAC_END|'"])
    statements = '\n'.join((
        set_value(LATER_GO, f"Select_CString(And(GetVariableSystem.HasValue('{LATER}', 'yes'), And(EqualTo_string({get(notify)}, ''), "
                      f"GetVariableSystem.Exists('{ready}'))), 'yes', '')"),
        set_value('aac_generation', f"Select_CString(And({sending}, {spent}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        set_value('aac_revision', f"Select_CString({sending}, Select_CString({spent}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
        set_value(notify, f"Select_CString({sending}, {wire}, {get(notify)})"),
        set_value(LATER, f"Select_CString({sending}, '', {get(LATER)})")))
    return f'''widget = {{ name = {P}later_notice size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(P + 'later_notice', statements, '0.15')}
    }}'''


def window_widgets(session: str) -> str:
    """Al final de tutorial_window: latido, tecla de apertura, aviso y la hoja.

    El latido solo marca <prefijo>seen con la lección a la vista (comprobado en la propia sentencia: corre una vez al
    crearse la ventana aunque no se vea); no abre la hoja, solo la tecla la pide.
    """
    seen = f"Select_CString({VISIBLE}, 'yes', '')"
    # Intro sobre un consejo en Pistas (aac_lc_want): la lección que aparece a continuación toma el foco.
    asked = f"And({VISIBLE}, Not(EqualTo_string({get(WANT)}, '')))"
    asked_open = f"Select_CString({asked}, 'yes', {SHEET.g('open')})"
    asked_clear = f"Select_CString({asked}, '', {get(WANT)})"
    return f'''widget = {{ name = {P}beat size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{VISIBLE}]"
        {tick(P + 'beat', set_value(main_tab_sheet.seen(SHEET), seen) + chr(10) + set_value(SHEET.v('open'), asked_open) + chr(10) +
                          set_value(WANT, asked_clear))}
    }}
    button = {{ name = {P}open_key size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_t enabled = "[And({ACTIVE}, And(Not(IsPauseMenuShown), And({VISIBLE}, And({CTRL_SHIFT}, And({FREE_FOCUS}, Not({OPEN}))))))]"
        {set_value(SHEET.v('open'), "'yes'", 'onclick')}
    }}
    {announcement(session)}
    {SHEET.window_widgets(session)}'''


def watch() -> str:
    """Vigilante del HUD: sin latido durante dos pulsos de 0,15 s la lección se cerró y la hoja deja de estar pedida.

    Como main_tab_sheet.watch con «fresh», pero sin abrir la hoja al ver el latido: la abre solo Ctrl+Mayús+T. Cerrada la
    lección también se olvida el último paso avisado, para que la próxima se anuncie aunque sea la misma.
    """
    shown = f"GetVariableSystem.HasValue('{main_tab_sheet.seen(SHEET)}', 'yes')"
    missed = f"GetVariableSystem.HasValue('{main_tab_sheet.seen(SHEET)}', {main_tab_sheet.MISSED})"
    statements = '\n'.join((
        set_value(SHEET.v('char'), f"Select_CString(Or({shown}, {OPEN}), {SHEET.g('char')}, '')"),
        set_value(TOLD, f"Select_CString({missed}, '', {get(TOLD)})"),
        # La petición caduca a los 3 s (20 pulsos) si ninguna lección aparece.
        set_value(WANT, f"Select_CString(Or(EqualTo_string({get(WANT)}, ''), EqualTo_string({get(WANT)}, '{'w' * 20}')), '', "
                        f"Concatenate({get(WANT)}, 'w'))"),
        set_value(SHEET.v('open'), f"Select_CString({missed}, '', {SHEET.g('open')})"),
        set_value(main_tab_sheet.seen(SHEET), f"Select_CString({shown}, '', {main_tab_sheet.MISSED})")))
    return f'''widget = {{ name = {P}watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(P + 'watch', statements, '0.15')}
    }}'''


def adapt_window(source: str, session: str) -> str:
    """Hoja al final de la raíz tutorial_window: la instancia no tiene _show/_hide propios (los define el tipo)."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    SHEET.check_shortcuts(parse(source))
    # La X nativa (Escape) marca «later» antes de su onclick: con Campaña la lección desaparece y el HUD lo dice.
    later = [p for b in parse(source).descendants() if not (b.get('name') or '').startswith('aac_')
             for p in b.properties if p.key == 'onclick' and p.value == LATER_CLICK]
    if len(later) != 1:
        raise ValueError('Cierre nativo «Leer más tarde» de la lección no reconocido.')
    mark = set_value(LATER, "'yes'", 'onclick') + '\n'
    return apply_edits(source, [(later[0].start, later[0].start, mark),
                                (block.closing, block.closing, '\n' + window_widgets(session))])


def adapt_hud(source: str, session: str) -> str:
    if any(p.key == 'shortcut' and p.value.strip('"') == '_ctrl_shift_t' for b in parse(source).descendants() for p in b.properties):
        raise ValueError('Ctrl+Mayús+T ya tiene un receptor en hud.gui.')
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + watch() + '\n' + later_notice(session) + '\n' +
                                 SHEET.hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    from sheet_engine import window_output
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Mayús+T con una lección a la vista (también se avisa al aparecer o cambiar de paso)',
        'activate': 'Intro (Atrás, Repetir, Siguiente, Leer más tarde); Omitir lección con Ctrl+Intro',
        'close': 'Escape o Ctrl+Mayús+T'})
