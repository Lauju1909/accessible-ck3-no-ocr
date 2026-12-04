"""Sonda de acantonamiento (0.4.4, AACSP1): elegir la posesión sin el mapa.

El juego acantona un regimiento de hombres de armas con un clic de mapa: el botón
«Cambiar posesión de acantonamiento» (MenAtArmsView.OpenOriginProvinceSelect) abre un
modo de selección (window_select_men_at_arms_origin.gui) y el clic en una provincia
verde lo termina. Ninguna función de la interfaz de 1.20.0.3 elige la provincia y no
hay efecto de script para acantonar (investigación del 15 de octubre de 2026). El
jugador autorizó una excepción a la regla del ratón: un clic sintético solo como
sustituto del clic de mapa, dirigido y verificado por datos del juego, nunca por
imagen (AGENTS.md). La sonda tenía dos fases:

1. Sin ratón (descartada, run f6cb41d3): Ctrl+Mayús+E (DefaultOnCoatOfArmsClick sobre la
   baronía) abría la ventana de su condado y cancelaba el modo sin acantonar; la barra
   lateral no se ve en el modo (oculta el HUD). Se retiró.
2. Clic en el mapa: Ctrl+Mayús+Intro centra la cámara en la baronía (Province.PanCameraTo,
   función nativa) y pide a la compañera el clic en el centro de la ventana.

Run f6cb41d3: nunca se verificó. El cursor del jugador estaba en la esquina (0,0) y CK3
desplaza el mapa por el borde de la pantalla (screen_edge_scroll_mode_free); el modo oculta
el HUD y la cámara se deslizaba al noroeste (capturas: Atlántico junto a Irlanda e
Islandia). Desde entonces la compañera aparca el puntero en el centro mientras dura el modo
(mensaje «mode») y lo devuelve al terminar («end», del vigilante).

Run 08f148ef: **PanCameraTo y el clic en el centro acantonan** (Huscarles en Carisbrooke,
Mangoneles en Lunden; captura del jugador). Pero la verificación no valía: el icono de
acantonamiento (MAAOriginMapIcon) aparece a la vez sobre todas las posesiones válidas y
no sigue al puntero; un intento «verificado» en Salisbury hizo clic fuera del centro y no
acantonó.

Run c7324dfe: Holding.IsHovered tampoco sirve (siguió a 0 con el tooltip «Haz clic para
acantonar aquí» bajo el puntero): el juego no expone la provincia bajo el puntero. Decisión
del jugador (15 de octubre de 2026): verificar después del clic. La compañera hace un solo
clic en el centro tras PanCameraTo, solo en baronías válidas (no cedidas y donde aún no
está), y comprueba el resultado con el acantonamiento del regimiento.

Lista de baronías del dominio (la base de la vista definitiva): localización
personalizable con ordered_held_title (mecanismo de los vecinos de 0.4) y
GetTitleByKey; cada una con lo que ganaría el regimiento (MenAtArmsType.GetProvinceStat,
la función de la vista del juego). Ctrl+Mayús+Arriba/Abajo la recorren dentro del modo.

Entrada: Intro sobre un regimiento de F3 abre su vista (decisión 2 del jugador) y
Ctrl+Mayús+S en ella entra en el modo con el botón nativo. La vista de hombres de armas
y el modo publican su estado; la compañera lo dice (companion/station_model.py).
"""
from __future__ import annotations

import campaign_sheets
from gui_expr import ACTIVE, PLAIN, chain, decimal, q, tick
from gui_source import apply_edits, parse
from shortcut_diagnostics import get, join, set_value

P = 'aac_sp_'
PROTOCOL = 'AACSP1'
OUTBOX = 'aac_sp_outbox'
MODE_FLAG = campaign_sheets.STATION_PROBE_FLAG
SLOTS = 20
NONE = 'aac_sp_none'
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'
KEYS = f'And({ACTIVE}, And(Not(IsPauseMenuShown), {CTRL_SHIFT}))'
# Vista definitiva (tras el run d56f145d): Arriba/Abajo e Intro sin modificadores, como las hojas.
# Fuera de un evento: el modo saca la interfaz del modo normal y ninguna hoja tiene el foco.
# Run 95116d0d: con la confirmación «Sustituir» del juego (leída por game_dialog) la lista seguía
# recibiendo Arriba/Abajo/Intro y cada Intro repetía el clic. Solo sin hoja ni evento con el foco.
LIST_KEYS = f"And({ACTIVE}, And(Not(IsPauseMenuShown), And({PLAIN}, {campaign_sheets.FREE_FOCUS})))"
ORIGIN_ROOT = 'select_men_at_arms_origin_window'
MAA_ROOT = 'menatarms_view'
ICON_ROOT = 'men_at_arms_origin_widget'
ORIGIN_MARKERS = ('onclick = "[SelectMenAtArmsOriginView.Close]"', 'text = "SELECT_MEN_AT_ARMS_LOCATION"')
MAA_MARKERS = ('onclick = "[MenAtArmsView.OpenOriginProvinceSelect]"', 'MenAtArmsView.CanChangeOriginProvince',
               "on_start = \"[GetVariableSystem.Clear( 'menatarms_open' )]\"")
ICON_MARKERS = ('datacontext = "[MAAOriginMapIcon.GetProvince]"', 'visible = "[Not( MAAOriginMapIcon.IsExistingLocation )]"')


def v(name: str) -> str:
    return P + name


def g(name: str) -> str:
    return get(P + name)


def has(name: str, value: str) -> str:
    return f"GetVariableSystem.HasValue('{P}{name}', '{value}')"


def eq(a: str, b: str) -> str:
    return f'EqualTo_string({a}, {b})'


def bit(condition: str) -> str:
    return f"Select_CString({condition}, '1', '0')"


# --- localización personalizable (personaje: GetPlayer) -----------------------------
# Baronías del dominio por prosperidad del condado (desarrollo hasta CK3 1.20). Con empates el orden debe ser estable:
# la sonda publica la clave de cada casilla para comprobar que no se repiten.
# Las posesiones no cedidas (válidas para acantonar) primero; dentro, por prosperidad del condado.
ORDER = ('order_by = { value = title_province.county.prosperity_level '
         'if = { limit = { is_leased_out = no } add = 1000 } }')
TEXTS = {
    'aac_sp_key': '[aac_sp.GetKey]',
    **{f'aac_sp_n{n}': str(n) for n in range(SLOTS + 1)},
    'aac_sp_nmore': f'{SLOTS}+',
    NONE: '-',
}


def _at(n: int) -> str:
    """Solo el elemento n (desde 1): max es el final sin incluir (run f6452d57 de los vecinos)."""
    return f'min = {n - 1} max = {n} check_range_bounds = no'


def entries() -> list[tuple[str, str]]:
    result = []
    for n in range(1, SLOTS + 2):          # K21: solo para saber si hay más
        setup = (f'ordered_held_title = {{ limit = {{ tier = tier_barony }} {ORDER} {_at(n)} '
                 f'save_scope_as = aac_sp }}')
        result.append((f'AAC_SP_K{n}', '\n'.join((
            f'\ttext = {{ setup_scope = {{ {setup} }} trigger = {{ exists = scope:aac_sp }} localization_key = aac_sp_key }}',
            f'\ttext = {{ fallback = yes localization_key = {NONE} }}'))))
    counted = 'any_held_title = {{ tier = tier_barony count >= {N} }}'
    blocks = [f'\ttext = {{ trigger = {{ {counted.format(N=SLOTS + 1)} }} localization_key = aac_sp_nmore }}']
    blocks += [f'\ttext = {{ trigger = {{ {counted.format(N=n)} }} localization_key = aac_sp_n{n} }}'
               for n in range(SLOTS, 0, -1)]
    blocks.append('\ttext = { fallback = yes localization_key = aac_sp_n0 }')
    result.append(('AAC_SP_N', '\n'.join(blocks)))
    return result


def customizable_localization() -> str:
    return '\n\n'.join(f'{name} = {{\n\ttype = character\n{body}\n}}' for name, body in entries()) + '\n'


def localization_lines() -> list[str]:
    return [f' {key}:0 "{text}"' for key, text in TEXTS.items()]


# --- expresiones -------------------------------------------------------------------
def slot(n: int) -> str:
    return f"GetPlayer.Custom('AAC_SP_K{n}')"


COUNT = "GetPlayer.Custom('AAC_SP_N')"
KEY = g('key')
# Select_CString no cortocircuita: GetTitleByKey recibe siempre una clave válida.
SAFE = f"Select_CString(Or({eq(KEY, q(''))}, {eq(KEY, q('-'))}), GetPlayer.GetCapitalLocation.GetTitle.GetKey, {KEY})"
TITLE = f'GetTitleByKey({SAFE})'
PROVINCE = f'{TITLE}.GetProvince'
STATS = ('damage', 'toughness', 'pursuit', 'screen', 'siege_value')


def stat(name: str) -> str:
    return decimal(f"Regiment.GetMAAType.GetProvinceStat(GetPlayer, {PROVINCE}.Self, Regiment.GetOwningTitle.Self, '{name}')")


FLAGS = join(["'F3='", bit("IsGameViewOpen('military')"), "' MAA='", bit("GetVariableSystem.Exists('menatarms_open')"),
              "' normal='", bit('IsDefaultGUIMode'), "' foco='", get('aac_campaign_focus')])
ORIGIN = 'Regiment.GetOriginProvince'


def wire(kind: str, fields: list[str]) -> str:
    parts = [f"'help help {PROTOCOL}|{{session}}|{kind}|'", g('tok')]
    for field in fields:
        parts += ["'|'", field]
    parts.append("'|AAC_END|'")
    return join(parts)


HOLDING = f'{PROVINCE}.GetHolding'
# Diagnóstico (no decide el clic): marcas de «bajo el ratón» de la baronía elegida, su posesión y su
# condado. Run c7324dfe: Holding.IsHovered (lo que usa la barra lateral) y Title.IsHovered de la
# baronía siguieron a 0 con el tooltip «Haz clic para acantonar aquí» bajo el puntero; el icono de
# acantonamiento tampoco servía (run 08f148ef). El juego no expone la provincia bajo el puntero.
HOVERED = join([bit(f'{HOLDING}.IsHovered'), bit(f'{HOLDING}.IsHoldingOrNonCapitalHoldingHovered'), bit(f'{TITLE}.IsHovered'),
                bit(f'{PROVINCE}.GetCounty.GetTitle.IsHovered')])
OCCUPANT = f'{PROVINCE}.GetMaaOriginHere'
CURRENT = f'ObjectsEqual({OCCUPANT}.Self, Regiment.Self)'
# Run c7324dfe: las cuatro baronías no válidas («no está en tu dominio») eran templos cedidos
# (Title.IsLeasedOut, arrendatario distinto del jugador); los castillos, válidos. La doctrina de la
# fe decide la cesión (Tradición clerical «Teocrática»: los templos se ceden; «Clero laico»: el
# gobernante puede tenerlos; wiki de doctrinas): el dato del juego ya lo refleja.
IN_DOMAIN = f'And(Not({TITLE}.IsLeasedOut), ObjectsEqual({HOLDING}.GetLesseeOrHolder.Self, GetPlayer))'
VALID = f'And({IN_DOMAIN}, Not({CURRENT}))'
REFUSAL = f"Select_CString({CURRENT}, 'current', Select_CString(Not({IN_DOMAIN}), 'leased', 'other'))"


def target_fields() -> list[str]:
    return [g('i'), COUNT, SAFE, f'UIntToString({PROVINCE}.GetID)', f'{PROVINCE}.GetBaronyNameExplicitlyNoTooltip',
            f'{PROVINCE}.GetCounty.GetTitle.GetNameNoTooltip', *(stat(s) for s in STATS),
            f"Select_CString({OCCUPANT}.IsValid, {OCCUPANT}.GetNameNoTooltip, '')",
            bit(CURRENT), f'{HOLDING}.GetType.GetName', bit(f'{TITLE}.IsLeasedOut'),
            bit(f'ObjectsEqual({HOLDING}.GetHolder.Self, GetPlayer)'), bit(f'ObjectsEqual({HOLDING}.GetLesseeOrHolder.Self, GetPlayer)'),
            bit(IN_DOMAIN), bit(f'ObjectsEqual({PROVINCE}.GetController.Self, GetPlayer)')]


def next_index(step: int) -> str:
    """Casilla siguiente o anterior; en los extremos se queda (la compañera dice «primera»/«última»)."""
    options = []
    for n in range(1, SLOTS + 1):
        if step > 0:
            target = f"Select_CString({eq(slot(n + 1), q('-'))}, '{n}', '{n + 1}')" if n < SLOTS else f"'{n}'"
        else:
            target = f"'{max(n - 1, 1)}'"
        options.append((eq(g('i'), q(str(n))), target))
    return chain(options, "'1'")


def key_of_index() -> str:
    return chain([(eq(g('i'), q(str(n))), slot(n)) for n in range(1, SLOTS + 1)], slot(1))


def producer(name: str, kind: str, statements: list[str], session: str) -> str:
    """Publicación pedida (aac_sp_req = kind): solo se ve con el buzón libre, publica y se oculta.

    Lección de 0.4.2: un productor que evalúa su texto en cada pulso llena error.log; este
    solo existe el pulso en que publica.
    """
    body = '\n'.join((set_value(v('tok'), f"Concatenate({g('tok')}, 'a')"), *statements,
                      set_value(v('req'), "''")))
    return f'''widget = {{ name = {P}pub_{name} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({has('req', kind)}, {eq(get(OUTBOX), q(''))}))]"
            state = {{ name = _show duration = 0.01
                {body.replace('{session}', session)}
            }}
        }}'''


def button(name: str, key: str, enabled: str, actions: list[str]) -> str:
    return f'''button = {{ name = {P}{name} size = {{ 1 1 }} alpha = 0
            shortcut = {key} enabled = "[{enabled}]"
            {chr(10).join(actions)}
        }}'''


def origin_widgets(session: str) -> str:
    """Raíz del modo de acantonar: latido, recorrido de baronías, petición del clic y publicación.

    Ctrl+Mayús+Intro sobre una baronía válida centra la cámara y pide el clic; sobre una no
    válida (fuera del dominio, o donde ya está) publica el motivo y no mueve nada.
    """
    first = eq(g('announced'), q(''))
    beat = '\n'.join((
        set_value(MODE_FLAG, "'yes'"), set_value(v('seen'), "'yes'"),
        # Primera vez en el modo: primera casilla y anuncio del modo (su productor pide la clave:
        # la localización personalizable no se evalúa en cada pulso).
        set_value(v('i'), f"Select_CString({first}, '1', {g('i')})"),
        set_value(v('req'), f"Select_CString({first}, 'mode', {g('req')})"),
        set_value(v('announced'), "'yes'"),
))
    move = lambda step: [set_value(v('i'), next_index(step), 'onclick'), set_value(v('key'), key_of_index(), 'onclick'),
                         set_value(v('req'), "'target'", 'onclick')]
    target_id = f"Concatenate(UIntToString({PROVINCE}.GetID), Concatenate('~', {PROVINCE}.GetBaronyNameExplicitlyNoTooltip))"
    pan = [set_value(v('aim'), target_id, 'onclick'), set_value(v('req'), "'pan'", 'onclick'),
           f'onclick = "[{PROVINCE}.PanCameraTo]"']
    refuse = [set_value(v('aim'), target_id, 'onclick'), set_value(v('why'), REFUSAL, 'onclick'),
              set_value(v('req'), "'refuse'", 'onclick')]
    return f'''widget = {{ name = {P}origin size = {{ 1 1 }} alwaystransparent = yes
        datacontext = "[SelectMenAtArmsOriginView.GetRegiment]"
        visible = "[{ACTIVE}]"
        {tick(P + 'origin', beat)}
        {button('up', '_up', LIST_KEYS, move(-1))}
        {button('down', '_down', LIST_KEYS, move(1))}
        {button('click', 'confirm', f'And({LIST_KEYS}, {VALID})', pan)}
        {button('refuse', 'confirm', f'And({LIST_KEYS}, Not({VALID}))', refuse)}
        widget = {{ name = {P}pan size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, {has('req', 'pan')})]"
            state = {{ name = _show duration = 1.2 on_finish = "[GetVariableSystem.Set('{P}req', Select_CString({has('req', 'pan')}, 'click', {g('req')}))]" }}
        }}
        {producer('mode', 'mode', [set_value(v('key'), slot(1)), set_value(OUTBOX, wire('mode', [
            'Regiment.GetNameNoTooltip', f"Select_CString({ORIGIN}.IsValid, {ORIGIN}.GetBaronyNameExplicitlyNoTooltip, '')",
            COUNT, FLAGS, *target_fields()]))], session)}
        {producer('target', 'target', [set_value(OUTBOX, wire('target', target_fields()))], session)}
        {producer('click', 'click', [set_value(OUTBOX, wire('click', [g('aim'), "''", FLAGS]))], session)}
        {producer('refuse', 'refuse', [set_value(OUTBOX, wire('refuse', [g('aim'), g('why')]))], session)}
    }}'''


def maa_widgets(session: str) -> str:
    """Vista de un regimiento: su acantonamiento (al abrir y al cambiar) y Ctrl+Mayús+S para elegirlo.

    El estado se lee con el mismo contexto que la vista nativa: Regiment.GetOriginProvince
    solo con el regimiento acantonado (sin él, la provincia es nula).
    """
    stationed = f'{ORIGIN}.IsValid'
    sig_valid = set_value(v('maa_sig'), f"Select_CString({stationed}, Concatenate(Regiment.GetNameNoTooltip, "
                                        f"Concatenate('~', Province.GetBaronyNameExplicitlyNoTooltip)), {g('maa_sig')})")
    sig_none = set_value(v('maa_sig'), f"Select_CString(Not({stationed}), Concatenate(Regiment.GetNameNoTooltip, '~'), {g('maa_sig')})")
    go = f"And(Not({eq(g('maa_sig'), g('maa_pub'))}), {eq(get(OUTBOX), q(''))})"
    publish = '\n'.join((
        set_value(v('tok'), f"Concatenate({g('tok')}, 'a')"),
        set_value(OUTBOX, wire('maa', [g('maa_sig'), bit('MenAtArmsView.CanChangeOriginProvince'),
                                       'MenAtArmsView.GetCanChangeOriginProvinceTooltip', bit('Regiment.IsRaised'),
                                       FLAGS]).replace('{session}', session)),
        set_value(v('maa_pub'), g('maa_sig'))))
    enter = ['onclick = "[MenAtArmsView.OpenOriginProvinceSelect]"']
    # Sin poder cambiarlo: se vuelve a publicar el estado, que trae el motivo del juego.
    refuse = [set_value(v('maa_pub'), "''", 'onclick')]
    return f'''widget = {{ name = {P}maa size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        widget = {{ name = {P}maa_stationed size = {{ 1 1 }} alwaystransparent = yes
            datacontext = "[{ORIGIN}]"
            visible = "[{stationed}]"
            {tick(P + 'maa_stationed', sig_valid, '0.1')}
        }}
        widget = {{ name = {P}maa_unstationed size = {{ 1 1 }} alwaystransparent = yes
            visible = "[Not({stationed})]"
            {tick(P + 'maa_unstationed', sig_none, '0.1')}
        }}
        {button('station', '_ctrl_shift_s', f'And({KEYS}, MenAtArmsView.CanChangeOriginProvince)', enter)}
        {button('station_refused', '_ctrl_shift_s', f'And({KEYS}, Not(MenAtArmsView.CanChangeOriginProvince))', refuse)}
        widget = {{ name = {P}maa_publish size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, {go})]"
            state = {{ name = _show duration = 0.01
                {publish}
            }}
        }}
    }}'''


def hud_widgets(session: str) -> str:
    """Vigilante en meta_info: sin latido durante dos pulsos, el modo de acantonar terminó.

    Al terminar publica «end» (la compañera devuelve el cursor a su sitio) y descarta las
    peticiones pendientes (run f6cb41d3: una petición hecha al salir del modo se publicaba
    al volver a entrar).
    """
    shown, missed = has('seen', 'yes'), has('seen', 'miss')
    mode = campaign_sheets.STATION_PROBE_MODE
    statements = '\n'.join((
        set_value(v('ended'), f"Select_CString(And({mode}, And(Not({shown}), {missed})), 'yes', {g('ended')})"),
        set_value(MODE_FLAG, f"Select_CString({shown}, 'yes', Select_CString({missed}, '', {get(MODE_FLAG)}))"),
        set_value(v('seen'), f"Select_CString({shown}, '', 'miss')"),
        # Fuera del modo: la próxima entrada vuelve a anunciarse desde la primera baronía.
        *(set_value(v(name), f"Select_CString({mode}, {g(name)}, '')")
          for name in ('announced', 'cur', 'pub', 'hover', 'hover_seen', 'req'))))
    end = '\n'.join((set_value(v('tok'), f"Concatenate({g('tok')}, 'a')"),
                     set_value(OUTBOX, wire('end', [FLAGS]).replace('{session}', session)),
                     set_value(v('ended'), "''")))
    return f'''widget = {{ name = {P}watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(P + 'watch', statements, '0.15')}
        widget = {{ name = {P}pub_end size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, And({has('ended', 'yes')}, {eq(get(OUTBOX), q(''))}))]"
            state = {{ name = _show duration = 0.01
                {end}
            }}
        }}
    }}'''


def _root(source: str, name: str, markers: tuple[str, ...]):
    for marker in markers:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {name} no reconocida: {marker}')
    roots = [b for b in parse(source).children if b.get('name') == name]
    if len(roots) != 1:
        raise ValueError(f'Raíz nativa {name} no reconocida.')
    return roots[0]


def adapt_origin(source: str, session: str) -> str:
    root = _root(source, ORIGIN_ROOT, ORIGIN_MARKERS)
    return apply_edits(source, [(root.closing, root.closing, '\n' + origin_widgets(session) + '\n')])


def adapt_maa(source: str, session: str) -> str:
    root = _root(source, MAA_ROOT, MAA_MARKERS)
    hides = [s for s in root.children if s.kind == 'state' and s.get('name') == '_hide']
    if len(hides) != 1:
        raise ValueError('Cierre nativo de menatarms_view no reconocido.')
    # Al cerrar la vista, la próxima apertura vuelve a anunciar el regimiento.
    clear = '\n' + set_value(v('maa_pub'), "''", 'on_start') + '\n' + set_value(v('maa_sig'), "''", 'on_start') + '\n'
    return apply_edits(source, [(hides[0].closing, hides[0].closing, clear),
                                (root.closing, root.closing, '\n' + maa_widgets(session) + '\n')])


def adapt_icons(source: str) -> str:
    """Copia sin cambios (run 08f148ef: el icono de acantonamiento aparece a la vez en todas las
    posesiones válidas y no dice qué hay bajo el puntero). El archivo sigue en el inventario del
    instalador hasta la entrega definitiva, que lo retirará con su propio paso."""
    _root(source, ICON_ROOT, ICON_MARKERS)
    return source


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + hud_widgets(session) + '\n')])


FILES = {'gui/window_select_men_at_arms_origin.gui': 'origin', 'gui/window_menatarms.gui': 'maa',
         'gui/map_icon_layer.gui': 'icons'}
NEW_FILES = ('gui/window_menatarms.gui', 'gui/map_icon_layer.gui')
VARIABLES = (OUTBOX, MODE_FLAG, *(v(n) for n in ('seen', 'i', 'key', 'req', 'announced', 'cur', 'pub', 'hover',
                                                'hover_seen', 'tok', 'aim', 'why', 'maa_sig', 'maa_pub', 'ended')))


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol=PROTOCOL, slots=SLOTS, stats=list(STATS),
                shortcuts={'open_regiment': 'Intro sobre un regimiento de F3', 'enter_mode': 'Ctrl+Mayús+S (vista del regimiento)',
                           'choose': 'Arriba/Abajo', 'station': 'Intro',
                           'cancel': 'Escape (nativo)'},
                click='companion: puntero aparcado en el centro durante el modo; un clic en el centro tras '
                      'Province.PanCameraTo, solo en baronías válidas; resultado comprobado después',
                script_effects=False)
