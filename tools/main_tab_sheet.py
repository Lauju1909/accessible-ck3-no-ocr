"""Partes comunes de las hojas de pestaña principal (F3…F8) y del detalle de decisión.

Cada hoja (military_sheet, council_sheet…) es un módulo de datos: categorías,
pestañas y teclas nativas. Aquí está lo que realm_sheet hacía a mano: comprobar
la estructura nativa, añadir la hoja al final de su raíz, el HUD y el contrato
del manifiesto. Receta en docs/motor-hojas-0.3.4.md; entrega en
docs/hojas-principales-0.3.5.md.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
from gui_expr import ACTIVE, chain, tick
from gui_source import apply_edits, parse
from sheet_engine import Sheet, window_output
from shortcut_diagnostics import get, join, set_value

SHORTCUTS = {'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'repeat': 'Alt+V', 'detail': 'Shift+V',
             'close': 'Escape (nativo)'}


def root_block(source: str, name: str):
    roots = [b for b in parse(source).children if b.get('name') == name]
    if len(roots) != 1:
        raise ValueError(f'Ventana nativa {name} no reconocida.')
    return roots[0]


def adapt_root(source: str, sheet: Sheet, root: str, markers: tuple[str, ...], session: str,
               extra: list[tuple[int, int, str]] | None = None) -> str:
    """Comprueba la estructura nativa y añade los widgets de la hoja al final de la raíz."""
    block = root_block(source, root)
    for marker in markers:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {root} no reconocida: {marker}')
    sheet.check_shortcuts(parse(source))
    return apply_edits(source, [(block.closing, block.closing, '\n' + sheet.window_widgets(session)), *(extra or [])])


def lifecycle(source: str, root: str, flag: str) -> list[tuple[int, int, str]]:
    """Ediciones que fijan «flag» en los _show/_hide de la raíz (diálogos sin IsGameViewOpen).

    Método de F1 y del detalle de una decisión: el juego no consulta su vista en ningún
    IsGameViewOpen y una consulta inventada coincidió con un fallo de CK3 (run 40fddfa9).
    """
    block = root_block(source, root)
    edits = []
    for state in block.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            value = "'yes'" if state.get('name') == '_show' else "''"
            edits.append((state.closing, state.closing, '\n' + set_value(flag, value, 'on_start')))
    if len(edits) != 2:
        raise ValueError(f'Ciclo de vida de {root} no reconocido.')
    return edits


def adapt_dialog(source: str, sheet: Sheet, root: str, markers: tuple[str, ...], session: str) -> str:
    """Diálogo del juego (nombrar consejero, nombrar puesto…): apertura por _show/_hide y hoja al final."""
    return adapt_root(source, sheet, root, markers, session, lifecycle(source, root, sheet.v('open')))


def seen(sheet: Sheet) -> str:
    """Variable del latido: la ventana latió desde el último pulso del vigilante."""
    return sheet.v('seen')


def beat(sheet: Sheet, condition: str | None = None) -> str:
    """Latido dentro de la ventana: mientras exista, marca <prefijo>open y <prefijo>seen.

    Run 8311c665 → 0.3.6: con «Despedir consejero» abierto la marca de _show nunca se
    fijó; el juego crea esas ventanas para cada uso. El latido arranca al crearse
    (trigger_on_create) y el vigilante del HUD (watch) borra la apertura cuando deja
    de latir. 0.3.7: opción del motor (confirmaciones, interacciones, matrimonio).
    """
    statements = set_value(sheet.v('open'), "'yes'") + '\n' + set_value(seen(sheet), "'yes'")
    if condition:
        # 0.9.0: una ventana anidada y oculta (district_view) corre su ciclo al crearse con la vista que la contiene;
        # el latido comprueba su propia condición para no abrir la hoja sin verse (CLAUDE.md, 0.4.1).
        statements = (set_value(sheet.v('open'), f"Select_CString({condition}, 'yes', {sheet.g('open')})") + '\n' +
                      set_value(seen(sheet), f"Select_CString({condition}, 'yes', {get(seen(sheet))})"))
    return f'''widget = {{ name = {sheet.p}beat size = {{ 1 1 }} alwaystransparent = yes
        {tick(sheet.p + 'beat', statements)}
    }}'''


MISSED = "'miss'"


def watch(sheet: Sheet, fresh: bool = False) -> str:
    """En el HUD: sin latido durante dos pulsos seguidos de 0,15 s, la ventana está cerrada.

    0.4.2 (run 34c20461): con «Negociar alianza» abierta y sin ninguna ventana nueva se oyó
    «Ventana del juego sin lectura todavía». Bastaba un pulso sin latido (un fotograma
    atascado más de 0,15 s) para borrar la apertura; ese pulso la propia ventana contaba en
    la cesión ante ventanas nativas y su aviso salía (el foco no se perdía: soltarlo exige
    dos pulsos). Ahora el primer pulso sin latido solo lo anota (<prefijo>seen = 'miss') y el
    segundo cierra. Cerrar tarda un pulso más.

    Con «fresh», cerrarla borra también su identidad: la próxima apertura empieza de nuevo
    aunque el foco venga de otra hoja. Run 12f7e8cf (0.3.8): el menú de interacciones cede
    el foco a la interacción que abre, no a Campaña, y al volver a abrirlo desde F1 seguía
    en el elemento de la vez anterior.
    """
    shown = f"GetVariableSystem.HasValue('{seen(sheet)}', 'yes')"
    missed = f"GetVariableSystem.HasValue('{seen(sheet)}', {MISSED})"
    statements = ''
    if fresh:
        # Con la apertura del pulso anterior ya vacía: un latido perdido no devuelve el cursor
        # al principio.
        was_open = f"GetVariableSystem.HasValue('{sheet.v('open')}', 'yes')"
        statements = set_value(sheet.v('char'), f"Select_CString(Or({shown}, {was_open}), {sheet.g('char')}, '')") + '\n'
    statements += set_value(sheet.v('open'), f"Select_CString({shown}, 'yes', Select_CString({missed}, '', {sheet.g('open')}))")
    statements += '\n' + set_value(seen(sheet), f"Select_CString({shown}, '', {MISSED})")
    return f'''widget = {{ name = {sheet.p}watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(sheet.p + 'watch', statements, '0.15')}
    }}'''


def adapt_beating(source: str, sheet: Sheet, root: str, markers: tuple[str, ...], session: str,
                  extra: list[tuple[int, int, str]] | None = None) -> str:
    """Ventana creada para cada uso: latido y hoja al final de la raíz, más la marca de _show/_hide."""
    block = root_block(source, root)
    for marker in markers:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {root} no reconocida: {marker}')
    sheet.check_shortcuts(parse(source))
    edits = [*lifecycle(source, root, sheet.v('open')), *(extra or [])]
    return apply_edits(source, [(block.closing, block.closing, '\n' + beat(sheet) + '\n' + sheet.window_widgets(session)),
                                *edits])


def adapt_hud(source: str, sheet: Sheet, session: str, beating: bool = False, fresh: bool = False) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    widgets = (watch(sheet, fresh) + '\n' if beating else '') + sheet.hud_widgets(session)
    return apply_edits(source, [(root.closing, root.closing, '\n' + widgets)])


def build(sheet: Sheet, source: str, adapt_window, game: Path, hud: str, session: str,
          bindings: dict[str, str], beating: bool = False, fresh: bool = False) -> tuple[str, dict[str, str]]:
    """Generación para build_mod: HUD y ventana adaptada, auditada y con sus teclas nativas avisadas."""
    return adapt_hud(hud, sheet, session, beating, fresh), window_output(sheet, game, source, adapt_window, session, bindings)


def build_windows(sheet: Sheet, windows: tuple[tuple[str, str, tuple[str, ...], Sheet], ...], game: Path, hud: str,
                  session: str, bindings: dict[str, str], fresh: bool = False) -> tuple[str, dict[str, str]]:
    """Una hoja para varias ventanas creadas en cada uso: el HUD una vez y cada ventana con su variante.

    Cada ventana es (archivo, raíz, marcas, variante). La variante es la hoja con las expresiones
    y los botones cedidos de esa ventana; todas deben tener las mismas claves, porque el HUD,
    las variables y el contrato son los de «sheet». 0.3.9: propuestas recibidas (la misma hoja
    con otros botones cedidos); 0.4.2: llamar a la guerra e intervenir (otro contexto propio).
    """
    output: dict[str, str] = {}
    for relative, root, markers, variant in windows:
        if variant.variables() != sheet.variables():
            raise ValueError(f'La variante de {root} no tiene las claves de la hoja.')

        def adapt(source: str, session_: str, variant=variant, root=root, markers=markers) -> str:
            return adapt_beating(source, variant, root, markers, session_)
        output.update(window_output(variant, game, relative, adapt, session, bindings))
    return adapt_hud(hud, sheet, session, beating=True, fresh=fresh), output


def contract(spec: campaign_sheets.SheetSpec, sheet: Sheet, **extra) -> dict[str, object]:
    shortcuts = {**SHORTCUTS, **extra.pop('shortcuts', {})}
    return dict(enabled=True, protocol=spec.protocol, window=sheet.window, focus=spec.focus,
                categories={c.key: c.tab or 'fixed' for c in sheet.categories}, notices=list(sheet.notices),
                opened=campaign_sheets.opened(spec), native_keys={k.key: k.shortcut for k in sheet.native_keys},
                shortcuts=shortcuts, script_effects=False, human_validation=False, **extra)


# Clases de ventana del motor que usa NATIVE_BLOCKER, en el orden del mensaje AACZ1.
WINDOW_FLAGS = (('C', 'IsCenterWindowOpen'), ('I', 'IsInteractionConfirmationWindowOpen'),
                ('M', 'IsMapInteractionConfirmationWindowOpen'), ('R', 'IsRightWindowOpen'),
                ('S', 'IsRightSubwindowOpen'), ('N', 'IsRightWindowNoSidebarOpen'), ('F', 'IsFullScreenWindowOpen'),
                ('L', 'IsLeftWindowOpen'))


def window_probe(session: str) -> str:
    """Diagnóstico de la clasificación de ventanas (run 21999dba: F3…F8 nunca tomaron el foco).

    Cuando cambia alguna clase de ventana, la apertura de una hoja o el foco, deja en
    su buzón «AACZ1|sesión|C0 I0 … L1|realm=1 military=0 …|foco=…|evento=…|avisos=…|modo=…|cursor=…»; el emisor
    único lo escribe en debug.log. No se anuncia.
    """
    bit = lambda condition: f"Select_CString({condition}, '1', '0')"
    parts = []
    for letter, flag in WINDOW_FLAGS:
        parts += [f"'{letter}'", bit(flag), "' '"]
    parts.append("'|'")
    for spec in campaign_sheets.SHEETS:
        parts += [f"'{spec.focus}='", bit(spec.raw), "' '"]
    parts += ["'|foco='", get('aac_campaign_focus')]
    # 0.3.9: estado de los eventos (la carta de aceptación de matrimonio no se leía): la ventana de
    # evento visible (event_accessibility.DIAGNOSIS) y lo que el HUD sabe de ella.
    parts += ["'|evento='", get('aac_event_diag'), "' cursor='", get('aac_event_cursor'), "' superficie='",
              get('aac_event_surface'), "' prioridad='", get('aac_event_priority'),
              "' pendiente='", bit("Not(EqualTo_string(GetVariableSystem.Get('aac_event_pending'), ''))")]
    # 0.3.10: avisos del juego (notifications): variable de nombre dinámico escrita y calentamiento.
    parts += ["'|avisos=dinamica'", bit("GetVariableSystem.HasValue('aac_nt_dyn_ok', 'yes')"),
              "' calentado'", bit("GetVariableSystem.HasValue('aac_nt_warm', 'yes')")]
    # 0.4.1 (run 6c496b86): modo de la interfaz; Ver guerra y declarar guerra salen del normal.
    parts += ["'|modo=normal'", bit('IsDefaultGUIMode')]
    # 0.4.1 (runs e1ac1d96 y 1db2f766): la primera apertura de declarar guerra lee el encabezado y no
    # responde a ninguna tecla. El cursor de la hoja enfocada dice si las teclas llegan sin publicar.
    focused_cursor = chain([(f"GetVariableSystem.HasValue('aac_campaign_focus', '{spec.focus}')", get(f'{spec.prefix}cursor'))
                            for spec in campaign_sheets.SHEETS], "''")
    parts += ["'|cursor='", focused_cursor]
    # 0.8.0 (sonda de la vista del ejército, docs/sonda-ejercito-2026-11-10.md): ejército y combate abiertos.
    # Las vistas se llaman 'army' y 'combat' (sesión e75ce1fe); 'combat_window' y hide_bottom_left_HUD, que la sonda
    # también miraba, se retiraron al revisar 0.8.0.
    parts += ["'|ejercito='", bit("IsGameViewOpen('army')"), "' combate='", bit("IsGameViewOpen('combat')")]
    now, sig, go, box = 'aac_window_probe_now', 'aac_window_probe_sig', 'aac_window_probe_go', campaign_sheets.PROBE_OUTBOX
    fire = f"And(Not(EqualTo_string({get(now)}, {get(sig)})), EqualTo_string({get(box)}, ''))"
    wire = join([f"'help help AACZ1|{session}|'", get(now), "'|AAC_END|'"])
    statements = '\n'.join((
        set_value(now, join(parts)),
        set_value(go, f"Select_CString({fire}, 'yes', '')"),
        set_value(box, f"Select_CString(GetVariableSystem.HasValue('{go}', 'yes'), {wire}, {get(box)})"),
        set_value(sig, f"Select_CString(GetVariableSystem.HasValue('{go}', 'yes'), {get(now)}, {get(sig)})")))
    return f'''widget = {{ name = aac_window_probe size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, Not(IsPauseMenuShown))]"
        {tick('aac_window_probe', statements, '0.25')}
    }}'''


def adapt_hud_probe(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + window_probe(session))])


META_NATIVES = ('observer_status', 'build_version_text', 'beta_warning_text', None)


def keep_meta_info(source: str) -> str:
    """meta_info sigue visible con una ventana de hoja fuera del modo normal de la interfaz (0.4.1).

    Run 6c496b86 (y 81c11cf2): con Ver guerra o declarar guerra abiertas no salía nada del mod
    hasta pulsar Escape; entonces se oía lo que debía haberse leído al abrirlas. meta_info
    (visible = IsDefaultGUIMode) aloja el emisor único, la sonda AACZ1 y la toma y devolución
    del foco de todas las hojas: esas ventanas cambian el modo y todo se detenía hasta cerrarlas.
    Ahora meta_info también se ve mientras una de ellas está abierta (campaign_sheets.MODE_WINDOWS)
    y cada pieza nativa lleva IsDefaultGUIMode en su propio visible: el juego no muestra nada
    distinto (sin el fundido de Animation_ShowHide_Standard al cambiar de modo).
    """
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    visible = [p for p in root.properties if p.key == 'visible']
    if len(visible) != 1 or visible[0].value != '[IsDefaultGUIMode]':
        raise ValueError('Visibilidad nativa de meta_info no reconocida.')
    natives = [b for b in root.children if b.kind not in ('size', 'state') and not (b.get('name') or '').startswith('aac_')]
    if [b.get('name') for b in natives] != list(META_NATIVES):
        raise ValueError(f'Contenido nativo de meta_info no reconocido: {[b.get("name") for b in natives]}')
    edits = [(visible[0].start, visible[0].end, f'visible = "[Or(IsDefaultGUIMode, {campaign_sheets.MODE_WINDOWS})]"')]
    for block in natives:
        own = [p for p in block.properties if p.key == 'visible']
        if own:
            value = own[0].value
            if not (value.startswith('[') and value.endswith(']')):
                raise ValueError(f'Visibilidad nativa no reconocida en meta_info: {block.get("name")}')
            edits.append((own[0].start, own[0].end, f'visible = "[And({value[1:-1]}, IsDefaultGUIMode)]"'))
        else:
            edits.append((block.opening + 1, block.opening + 1, '\n\t\tvisible = "[IsDefaultGUIMode]"'))
    return apply_edits(source, edits)

