"""Vecinos del señorío (0.4): menú propio encima de F1 con Ctrl+Mayús+G (AACNB1).

Decisiones del jugador (13 de octubre de 2026), tras la sonda (docs/sonda-vecinos-0.4.md):
los señoríos que rodean el del personaje de la ficha y no están bajo su dominio, como un
árbol por gobernantes. Cada soberano vecino es una lista plegada; al desplegarla salen solo
sus vasallos con frontera (plegados a su vez, con sus propios vasallos con frontera) y sus
condados propios en la frontera. «Por mar» se dice en cada entrada. Dos categorías (Re
Pág/Av Pág), 0.5.16 (petición del jugador del 22 de octubre de 2026): los que tocan por
tierra y los que solo tocan por mar; en cada una, primero los que tienen algo que
desplegar y después los sueltos. Cada gobernante dice además sus soldados y si está en
guerra. **Intro abre la ficha;
Derecha despliega, Izquierda pliega (o sube al padre)**; Mayús+Intro, menú de
interacciones; Escape vuelve a F1. Un vasallo ve a su propio soberano como una entrada
más («su señor»), con su rama recorrida y sin él.

Datos (la GUI no tiene ninguna lista de vecinos): localización personalizable de tipo
character con setup_scope, comprobada por la sonda. Las raíces se piden al personaje de la
ficha (Custom). Los hijos de cualquier gobernante X se piden a X con el personaje de la
ficha como segundo alcance: X.Custom2('AAC_NB_v3', ficha) da su tercer vasallo con
frontera (scope:second). El nodo se identifica por la clave de su título principal y su
gobernante es GetTitleByKey(clave).GetHolder: así cualquier nodo da su ficha (Intro) y
sus propios hijos. Unas 70 entradas en total.

Rendimiento: lo caro (claves y cuentas de las raíces, cuentas de los hijos de una raíz)
se calcula al abrir y al desplegar, en variables; Arriba/Abajo solo leen variables; el
texto del nodo enfocado se calcula una vez por movimiento (marca «dirty»).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import ACTIVE, PLAIN, SHIFT_ONLY, YES, any_of, chain, q, tick
from gui_source import apply_edits, parse
from sheet_engine import Category, Custom, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('neighbors')
P = SPEC.prefix                       # 'aac_nb_'
ME = 'CharacterWindow.GetCharacter'
ROOTS = 30                            # soberanos vecinos R1…R30; R0 es el del personaje si es vasallo
SLOTS = 12                            # vasallos y condados propios por gobernante
NOTICES = ('', 'open', 'category', 'native')
FALLBACK = "'c_middlesex'"            # título siempre válido: Select_CString no cortocircuita
CTRL_SHIFT = 'And(IsCtrlDown, And(IsShiftDown, Not(IsAltDown)))'
F1_FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'character')"
F1_LIVE = f'And({ACTIVE}, And({F1_FOCUS}, Not(IsPauseMenuShown)))'
ON = f'{P}on'                         # menú pedido (Ctrl+Mayús+G); el latido de F1 lo mantiene abierto
EPOCH = f'{P}epoch'                   # cambia en cada apertura: plegado de nuevo y hoja nueva
CAP = f'{P}cap'                       # condado capital del personaje (rumbo en la compañera)
MORE = f'{P}more'                     # hay más soberanos de los que caben
WHO = f'{P}who'                       # personaje de la ficha para el que se abrió
P1, P2K, P2I, P3K, P3I = (f'{P}{n}' for n in ('p1', 'p2k', 'p2i', 'p3k', 'p3i'))
TEXT, PK, DIRTY = f'{P}text', f'{P}pk', f'{P}dirty'
SECTIONS = ('land', 'sea')            # por tierra (también «su señor») y solo por mar
KINDS = ('tree', 'loose')             # con algo que desplegar y sueltos; en cada sección, primero los primeros
CODES = tuple(f'{s}_{k}' for s in SECTIONS for k in KINDS)
# 0.4.3 (run 4c4eb782): con el enfoque de educación abierto encima de F1 (la ventana no tiene
# retroceso), Retroceso llegó al botón nativo de F1: la ficha volvió al personaje anterior sin
# anunciarse y el Escape siguiente cerró F1 en vez de la ventana de educación. Retroceso de F1
# cede también mientras una hoja de la capa de diálogos tiene el foco.
OVER_F1 = any_of([f"GetVariableSystem.HasValue('aac_campaign_focus', '{s.focus}')"
                  for s in campaign_sheets.layer('dialog') if s.focus != SPEC.focus])
CEDE_BACK = f'enabled = "[Not(Or(GetVariableSystem.HasValue(\'{ON}\', \'yes\'), {OVER_F1}))]"'
# 0.9.0 (run f3092a33): una pista abrió a la vez la ficha del obispo y la interacción «Comenzar conjura»; el Escape de la
# hoja de interacción cerró F1 y la interacción quedó abierta y muda. Escape de F1 cede también mientras una hoja de la
# capa de diálogos tiene el foco (el orden del Or distingue su texto del de Retroceso).
CEDE = f'enabled = "[Not(Or({OVER_F1}, GetVariableSystem.HasValue(\'{ON}\', \'yes\')))]"'

# --- localización personalizable -------------------------------------------------------
ORDER = 'order_by = { value = highest_held_title_tier multiply = 100000 add = sub_realm_size }'
# CK3 1.21 retira el desarrollo: los condados se ordenan por prosperidad.
COUNTY_ORDER = 'order_by = prosperity_level'
NONE = 'aac_nb_none'


def _person(passage: str) -> str:
    return (f'[aac_nb.GetPrimaryTitle.GetNameNoTooltip]~[aac_nb.GetUINameNoTooltip]~'
            f'[aac_nb.GetCapitalLocation.GetCounty.GetTitle.GetKey]~{passage}')


TEXTS = {
    **{f'aac_nb_p_{passage}': _person(passage) for passage in ('tierra', 'mar', 'senor')},
    'aac_nb_key': '[aac_nb.GetPrimaryTitle.GetKey]',
    'aac_nb_c_tierra': '[aac_nb_c.GetNameNoTooltip]~[aac_nb_c.GetHolder.GetUINameNoTooltip]~[aac_nb_c.GetKey]~tierra',
    'aac_nb_c_mar': '[aac_nb_c.GetNameNoTooltip]~[aac_nb_c.GetHolder.GetUINameNoTooltip]~[aac_nb_c.GetKey]~mar',
    **{f'aac_nb_np_{passage}': passage for passage in ('tierra', 'mar', 'senor')},
    **{f'aac_nb_n{n}': str(n) for n in range(SLOTS + 1)},
    'aac_nb_nmore': f'{SLOTS}+',
    NONE: '-',
}


def _at(n: int) -> str:
    """Solo el elemento n (desde 1): max es el final sin incluir (run f6452d57)."""
    return f'min = {n - 1} max = {n} check_range_bounds = no'


LAND_COUNTY = 'any_neighboring_county = { holder ?= { OR = { this = scope:second is_vassal_or_below_of = scope:second } } }'


def touches(me: str, ruler: str, water: bool = True) -> str:
    """El señorío de «ruler» (él o sus vasallos) tiene un condado vecino del de «me».

    Run f8564bb1: character_is_realm_neighbor funcionaba entre vasallos de un mismo reino y
    para un rey, pero no entre el vasallo de un reino y el soberano de otro (Northumbria no
    veía Escocia; Penllyn, Inglaterra). La frontera se mide ahora con la lista de condados
    vecinos del señorío de «me» (por tierra o por mar), que la sonda comprobó también para
    vasallos: el mismo criterio para reyes, duques y condes.
    """
    listing = 'any_character_to_title_neighboring_and_across_water_county' if water else 'any_character_to_title_neighboring_county'
    return (f'{me} = {{ {listing} = {{ holder ?= {{ OR = {{ this = {ruler} is_vassal_or_below_of = {ruler} }} }} }} }}')


# Hijo de X (root) para el personaje de la ficha (scope:second): no es él; o es su señor o
# superior (su rama contiene a sus vecinos internos), o su señorío toca el suyo.
CHILD = ('NOT = { this = scope:second } save_temporary_scope_as = aac_nb_x '
         f'OR = {{ scope:second = {{ is_vassal_or_below_of = scope:aac_nb_x }} {touches("scope:second", "scope:aac_nb_x")} }}')


def _texts(setup: str, require: str, options: list[tuple[str, str]]) -> str:
    """Textos con el mismo setup_scope: (condición extra, clave) en orden y el respaldo vacío."""
    lines = [f'\ttext = {{ setup_scope = {{ {setup} }} trigger = {{ {require} {condition}}} localization_key = {key} }}'
             for condition, key in options]
    return '\n'.join(lines + [f'\ttext = {{ fallback = yes localization_key = {NONE} }}'])


def _person_options(me: str) -> list[tuple[str, str]]:
    return [(f'{me} = {{ is_vassal_or_below_of = scope:aac_nb }} ', 'aac_nb_p_senor'),
            (touches(me, 'scope:aac_nb', water=False) + ' ', 'aac_nb_p_tierra'),
            ('', 'aac_nb_p_mar')]


def _root_pick(r: int) -> tuple[str, str]:
    """Raíz r pedida al personaje de la ficha (root): R0 su soberano, R1… los vecinos."""
    if r == 0:
        return 'top_liege ?= { save_scope_as = aac_nb }', 'exists = scope:aac_nb scope:aac_nb = { NOT = { this = root } }'
    # Los soberanos que tocan el reino de su soberano (él mismo si es independiente) y, de ellos,
    # los que tocan su propio señorío.
    return (f'top_liege ?= {{ ordered_neighboring_and_across_water_top_liege_realm_owner = {{ limit = {{ '
            f'save_temporary_scope_as = aac_nb_x {touches("root", "scope:aac_nb_x")} }} '
            f'{ORDER} {_at(r)} save_scope_as = aac_nb }} }}', 'exists = scope:aac_nb')


def entries() -> list[tuple[str, str]]:
    """(nombre, cuerpo) de cada entrada de localización personalizable."""
    result = []
    for r in range(0, ROOTS + 2):          # R31: solo para saber si hay más
        setup, require = _root_pick(r)
        result.append((f'AAC_NB_R{r}', _texts(setup, require, _person_options('root'))))
        result.append((f'AAC_NB_RK{r}', _texts(setup, require, [('', 'aac_nb_key')])))
    for k in range(1, SLOTS + 1):
        setup = f'ordered_vassal = {{ limit = {{ {CHILD} }} {ORDER} {_at(k)} save_scope_as = aac_nb }}'
        result.append((f'AAC_NB_v{k}', _texts(setup, 'exists = scope:aac_nb', _person_options('scope:second'))))
        result.append((f'AAC_NB_kv{k}', _texts(setup, 'exists = scope:aac_nb', [('', 'aac_nb_key')])))
        county = (f'scope:second = {{ ordered_character_to_title_neighboring_and_across_water_county = {{ '
                  f'limit = {{ holder = root }} {COUNTY_ORDER} {_at(k)} save_scope_as = aac_nb_c }} }}')
        result.append((f'AAC_NB_c{k}', _texts(county, 'exists = scope:aac_nb_c', [
            (f'scope:aac_nb_c = {{ {LAND_COUNTY} }} ', 'aac_nb_c_tierra'), ('', 'aac_nb_c_mar')])))
    for name, counted in (('nv', f'any_vassal = {{ count >= {{N}} {CHILD} }}'),
                          ('nc', 'scope:second = { any_character_to_title_neighboring_and_across_water_county = '
                                 '{ count >= {N} holder = root } }')):
        blocks = [f'\ttext = {{ trigger = {{ {counted.replace("{N}", str(SLOTS + 1))} }} localization_key = aac_nb_nmore }}']
        blocks += [f'\ttext = {{ trigger = {{ {counted.replace("{N}", str(n))} }} localization_key = aac_nb_n{n} }}'
                   for n in range(SLOTS, 0, -1)]
        blocks.append('\ttext = { fallback = yes localization_key = aac_nb_n0 }')
        result.append((f'AAC_NB_{name}', '\n'.join(blocks)))
    # 0.5.16: cómo toca el señorío de X (root) al de la ficha (scope:second), el mismo criterio que
    # «tierra», «mar» y «su señor» de las entradas. Decide la sección de la raíz al abrir.
    result.append(('AAC_NB_np', '\n'.join([
        '\ttext = { trigger = { scope:second = { is_vassal_or_below_of = root } } localization_key = aac_nb_np_senor }',
        f'\ttext = {{ trigger = {{ {touches("scope:second", "root", water=False)} }} localization_key = aac_nb_np_tierra }}',
        '\ttext = { fallback = yes localization_key = aac_nb_np_mar }'])))
    return result


def customizable_localization() -> str:
    return '\n\n'.join(f'{name} = {{\n\ttype = character\n{body}\n}}' for name, body in entries()) + '\n'


def localization_lines() -> list[str]:
    return [f' {key}:0 "{text}"' for key, text in TEXTS.items()]


# --- expresiones de la GUI -----------------------------------------------------------
def eq(a: str, b: str) -> str:
    return f'EqualTo_string({a}, {b})'


def sel(condition: str, yes: str, no: str) -> str:
    return f'Select_CString({condition}, {yes}, {no})'


def dyn(*parts: str) -> str:
    """Valor de una variable de nombre calculado."""
    return f'GetVariableSystem.Get({join(list(parts))})'


def dset(parts: list[str], value: str, event: str = 'onclick') -> str:
    return f'{event} = "[GetVariableSystem.Set({join(parts)}, {value})]"'


def safe(key: str) -> str:
    return sel(any_of([eq(key, "''"), eq(key, "'-'")]), FALLBACK, key)


def holder(key: str) -> str:
    return f'GetTitleByKey({safe(key)}).GetHolder'


def nonzero(n: str) -> str:
    return f"Not(Or({eq(n, q('0'))}, {eq(n, q(''))}))"


def nav(n: str) -> str:
    """Cuenta usable para navegar: «12+» son las 12 casillas."""
    return sel(eq(n, q(f'{SLOTS}+')), q(str(SLOTS)), n)


def succ(i: str) -> str:
    return chain([(eq(i, q(str(n))), q(str(n + 1))) for n in range(1, SLOTS)], "''")


def pred(i: str) -> str:
    return chain([(eq(i, q(str(n))), q(str(n - 1))) for n in range(2, SLOTS + 1)], "''")


G = get
C1, C2K, C2I, C3K, C3I = G(P1), G(P2K), G(P2I), G(P3K), G(P3I)
L1 = eq(C2K, "''")
L3 = f"Not({eq(C3K, q(''))})"
L2 = f'And(Not({L1}), Not({L3}))'


def rk(r: str) -> str:
    return dyn(q(f'{P}rk_'), r)


def rv(r: str) -> str:
    return dyn(q(f'{P}rv_'), r)


def rc(r: str) -> str:
    return dyn(q(f'{P}rc_'), r)


def cls(r: str) -> str:
    return dyn(q(f'{P}cls_'), r)


def k2(r: str, kind: str, index: str) -> str:
    return dyn(q(f'{P}k2_'), r, "'_'", kind, index)


def n2v(r: str, kind: str, index: str) -> str:
    return dyn(q(f'{P}n2v_'), r, "'_'", kind, index)


def n2c(r: str, kind: str, index: str) -> str:
    return dyn(q(f'{P}n2c_'), r, "'_'", kind, index)


def x1name(r: str) -> list[str]:
    return [q(f'{P}x_'), G(EPOCH), "'_'", r]


def x2name(r: str, kind: str, index: str) -> list[str]:
    return [q(f'{P}x_'), G(EPOCH), "'_'", r, "'_'", kind, index]


def x1(r: str) -> str:
    return f"GetVariableSystem.HasValue({join(x1name(r))}, 'yes')"


def x2(r: str, kind: str, index: str) -> str:
    return f"GetVariableSystem.HasValue({join(x2name(r, kind, index))}, 'yes')"


def expandable1(r: str) -> str:
    return eq(cls(r), "'tree'")


def kids2(r: str, kind: str, index: str) -> str:
    return f"And({eq(kind, q('v'))}, Or({nonzero(n2v(r, kind, index))}, {nonzero(n2c(r, kind, index))}))"


def first_child(nv: str, nc: str) -> tuple[str, str]:
    return (sel(nonzero(nv), "'v'", sel(nonzero(nc), "'c'", "''")),
            sel(nonzero(nv), "'1'", sel(nonzero(nc), "'1'", "''")))


def last_child(nv: str, nc: str) -> tuple[str, str]:
    return (sel(nonzero(nc), "'c'", sel(nonzero(nv), "'v'", "''")),
            sel(nonzero(nc), nav(nc), sel(nonzero(nv), nav(nv), "''")))


def next_child(kind: str, index: str, nv: str, nc: str) -> tuple[str, str]:
    """Hijo siguiente: los vasallos y después los condados propios."""
    last_v, last_c = eq(index, nav(nv)), eq(index, nav(nc))
    return (sel(eq(kind, "'v'"), sel(last_v, sel(nonzero(nc), "'c'", "''"), "'v'"), sel(last_c, "''", "'c'")),
            sel(eq(kind, "'v'"), sel(last_v, sel(nonzero(nc), "'1'", "''"), succ(index)), sel(last_c, "''", succ(index))))


def previous_child(kind: str, index: str, nv: str, nc: str) -> tuple[str, str]:
    first = eq(index, "'1'")
    return (sel(eq(kind, "'c'"), sel(first, sel(nonzero(nv), "'v'", "''"), "'c'"), sel(first, "''", "'v'")),
            sel(eq(kind, "'c'"), sel(first, sel(nonzero(nv), nav(nv), "''"), pred(index)), sel(first, "''", pred(index))))


GROUP = f'{P}grp'                     # sección del cursor: 'land' o 'sea'


def node_cursor() -> str:
    return join([G(GROUP), "':'", C1, "'/'", C2K, C2I, "'/'", C3K, C3I])


def t(name: str) -> str:
    return f'{P}t_{name}'


T = lambda name: G(t(name))  # noqa: E731


class Tree(Custom):
    """Árbol de vecinos de una sección («land»: por tierra; «sea»: solo por mar).

    En cada sección van primero las raíces con algo que desplegar y después las sueltas
    (el orden lo fijan al abrir las variables nx/pv de cada raíz, ver opening_statements).

    El cursor de la hoja es «<grupo>:r/kI/kI» (raíz, hijo y nieto) con la ruta también en
    variables (p1, p2k, p2i, p3k, p3i) y el grupo en aac_nb_grp. Los movimientos calculan
    la ruta nueva con las variables precalculadas y marcan «dirty»; un productor del nivel
    calcula entonces el texto del nodo y fija el cursor, lo que publica el elemento.

    Los dos grupos comparten navegación y productores (solo el primero los genera): la
    ruta y el grupo están en variables. Cada grupo solo aporta sus entradas («/first»,
    «/last»), que fijan el grupo y su primera o última raíz.
    """
    uses_toggle = False

    def __init__(self, key: str, shared: bool) -> None:
        self.key = key
        self.shared = shared

    def present(self, sheet: Sheet) -> str:
        return f"Not({eq(G(f'{P}r1st_{self.key}'), q(''))})"

    def first_entry(self, sheet: Sheet) -> str:
        return q(self.key + '/first')

    def last_entry(self, sheet: Sheet) -> str:
        return q(self.key + '/last')

    def widgets(self, s: Sheet, session: str) -> str:
        key = self.key
        here = f'And({s.live}, {s.cat_is(s.category_of(key))})'
        enter = ''
        for mark, start in (('first', f'{P}r1st_{key}'), ('last', f'{P}rlast_{key}')):
            enter += resolver(f'{P}{key}_{mark}', f'And({here}, {s.cursor_is(q(key + "/" + mark))})',
                              [(GROUP, q(key)), (P1, G(start)), (P2K, "''"), (P2I, "''"), (P3K, "''"), (P3I, "''"),
                               (DIRTY, "'yes'")])
        if not self.shared:
            return enter
        live = s.live
        # Run 5e5a6b8d: un primer mensaje salió sin categoría (la compañera lo rechazó): solo con la
        # categoría de la hoja fijada.
        categories = any_of([s.cat_is(c) for c in s.categories])
        focused = (f"And({live}, And(Not(GetVariableSystem.HasValue({q(DIRTY)}, 'yes')), "
                   f"And(And(Not({eq(G(GROUP), q(''))}), {categories}), {s.cursor_is(node_cursor())})))")
        moved = s.quiet() + [(DIRTY, "'yes'")]
        return (enter + self.refresh(s, live) + self.down(s, focused, moved) + self.up(s, focused, moved) +
                self.sideways(s, focused, moved) + self.intro(focused) +
                s.publisher(session, f'{P}nav_publish', focused, 'scalar', G(TEXT),
                            f'{holder(G(PK))}.GetRelationToStringExtended(GetPlayer)'))

    def refresh(self, s: Sheet, live: str) -> str:
        """Texto, ficha y estado del nodo de la ruta actual; después fija el cursor (publica).

        Un productor por nivel, visible solo en el suyo: Select_CString no cortocircuita y cada
        entrada recorre listas del juego. El gobernante padre es el contexto de datos del
        productor (Character); las claves de las entradas son fijas, una opción por casilla.
        """
        is_v2, is_v3 = eq(C2K, "'v'"), eq(C3K, "'v'")

        def slot(kind: str, index: str) -> str:
            return chain([(f"And({eq(kind, q(k))}, {eq(index, q(str(n)))})", f"Character.Custom2('AAC_NB_{k}{n}', {ME})")
                          for k in ('v', 'c') for n in range(1, SLOTS + 1)], "'-'")

        kv3 = chain([(eq(C3I, q(str(n))), f"Character.Custom2('AAC_NB_kv{n}', {ME})") for n in range(1, SLOTS + 1)], "'-'")
        levels = (
            ('1', L1, None, chain([(eq(C1, q(str(r))), f"{ME}.Custom('AAC_NB_R{r}')") for r in range(ROOTS + 1)], "'-'"),
             rk(C1), sel(expandable1(C1), sel(x1(C1), "'des'", "'ple'"), "'hoja'"), "'p'", rv(C1), rc(C1)),
            ('2', L2, holder(rk(C1)), slot(C2K, C2I), sel(is_v2, k2(C1, C2K, C2I), rk(C1)),
             sel(kids2(C1, C2K, C2I), sel(x2(C1, C2K, C2I), "'des'", "'ple'"), "'hoja'"), sel(is_v2, "'p'", "'c'"),
             sel(is_v2, n2v(C1, C2K, C2I), "'-'"), sel(is_v2, n2c(C1, C2K, C2I), "'-'")),
            ('3', L3, holder(k2(C1, C2K, C2I)), slot(C3K, C3I), sel(is_v3, kv3, k2(C1, C2K, C2I)), "'hoja'",
             sel(is_v3, "'p'", "'c'"), "'-'", "'-'"),
        )
        result = ''
        for level, condition, parent, raw, person, state, kind, nv, nc in levels:
            # 0.5.16: soldados y guerra del gobernante del nodo (no de un condado propio, que es de su padre).
            # Se leen de la clave ya guardada en PK: «person» recorre hasta 24 entradas personalizadas.
            ruler, is_person = holder(G(PK)), eq(kind, "'p'")
            soldiers = sel(is_person, f'{ruler}.GetMilitaryStrengthText', "''")
            war = sel(is_person, sel(f'{ruler}.IsAtWar', "'guerra'", "''"), "''")
            text = join(["'AACNB~'", G(CAP), f"'~{level}~'", kind, "'~'", state, "'~'", nv, "'~'", nc, "'~'", raw,
                         "'~'", soldiers, "'~'", war])
            statements = '\n'.join((set_value(PK, person), set_value(TEXT, text),
                                    set_value(s.v('cursor'), node_cursor()), set_value(DIRTY, "''")))
            name = f'{P}nav_refresh{level}'
            context = f'datacontext = "[{parent}]"' if parent else ''
            result += f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes {context}
        visible = "[And({live}, And(GetVariableSystem.HasValue({q(DIRTY)}, 'yes'), {condition}))]"
        {tick(name, statements)}
    }}'''
        return result

    @staticmethod
    def counts() -> list[tuple[str, str]]:
        """Cuentas de la raíz y del hijo actuales, una vez por pulsación."""
        return [(t('v1'), rv(C1)), (t('c1'), rc(C1)), (t('v2'), n2v(C1, C2K, C2I)), (t('c2'), n2c(C1, C2K, C2I))]

    def down(self, s: Sheet, focused: str, moved: list[tuple[str, str]]) -> str:
        fc1 = first_child(T('v1'), T('c1'))
        nc2 = next_child(C2K, C2I, T('v1'), T('c1'))
        fc2 = first_child(T('v2'), T('c2'))
        nc3 = next_child(C3K, C3I, T('v2'), T('c2'))
        steps = self.counts() + [(t('nr'), dyn(q(f'{P}nx_'), G(GROUP), "'_'", C1)), (t('a'), fc1[0]), (t('b'), fc1[1]),
                                 (t('c'), nc2[0]), (t('d'), nc2[1]), (t('e'), fc2[0]), (t('f'), fc2[1]),
                                 (t('g'), nc3[0]), (t('h'), nc3[1])]
        has = lambda name: f"Not({eq(T(name), q(''))})"  # noqa: E731
        e1 = f'And({expandable1(C1)}, {x1(C1)})'
        e2 = f"And({eq(C2K, q('v'))}, And(Or({nonzero(T('v2'))}, {nonzero(T('c2'))}), {x2(C1, C2K, C2I)}))"
        mode = chain([
            (L1, sel(e1, "'fc1'", sel(has('nr'), "'nr'", "'same'"))),
            (L2, sel(e2, "'fc2'", sel(has('c'), "'nc2'", sel(has('nr'), "'nr'", "'same'"))))],
            sel(has('g'), "'nc3'", sel(has('c'), "'nc2'", sel(has('nr'), "'nr'", "'same'"))))
        return s.button(f'{P}nav_down', '_down', f'And({focused}, {PLAIN})', steps + [(t('m'), mode)] + self.apply({
            'fc1': (C1, T('a'), T('b'), "''", "''"),
            'nr': (T('nr'), "''", "''", "''", "''"),
            'fc2': (C1, C2K, C2I, T('e'), T('f')),
            'nc2': (C1, T('c'), T('d'), "''", "''"),
            'nc3': (C1, C2K, C2I, T('g'), T('h'))}) + moved)

    def up(self, s: Sheet, focused: str, moved: list[tuple[str, str]]) -> str:
        pr = T('pr')
        lc1 = last_child(T('pv1'), T('pc1'))
        lc12 = last_child(T('pv2'), T('pc2'))
        pc2 = previous_child(C2K, C2I, T('v1'), T('c1'))
        lc2 = last_child(T('qv2'), T('qc2'))
        pc3 = previous_child(C3K, C3I, T('v2'), T('c2'))
        steps = self.counts() + [
            (t('pr'), dyn(q(f'{P}pv_'), G(GROUP), "'_'", C1)), (t('pv1'), rv(pr)), (t('pc1'), rc(pr)),
            (t('a'), lc1[0]), (t('b'), lc1[1]),
            (t('pv2'), n2v(pr, T('a'), T('b'))), (t('pc2'), n2c(pr, T('a'), T('b'))), (t('c'), lc12[0]), (t('d'), lc12[1]),
            (t('e'), pc2[0]), (t('f'), pc2[1]),
            (t('qv2'), n2v(C1, T('e'), T('f'))), (t('qc2'), n2c(C1, T('e'), T('f'))), (t('g'), lc2[0]), (t('h'), lc2[1]),
            (t('i'), pc3[0]), (t('j'), pc3[1])]
        has = lambda name: f"Not({eq(T(name), q(''))})"  # noqa: E731
        open_pr = f"And({expandable1(pr)}, And({x1(pr)}, {has('a')}))"
        deep_pr = f"And({eq(T('a'), q('v'))}, And({x2(pr, T('a'), T('b'))}, {has('c')}))"
        deep_pc2 = f"And({eq(T('e'), q('v'))}, And({x2(C1, T('e'), T('f'))}, {has('g')}))"
        mode = chain([
            (L1, sel(has('pr'), sel(open_pr, sel(deep_pr, "'prdeep'", "'prchild'"), "'pr'"), "'same'")),
            (L2, sel(has('e'), sel(deep_pc2, "'pc2deep'", "'pc2'"), "'parent1'"))],
            sel(has('i'), "'pc3'", "'parent2'"))
        return s.button(f'{P}nav_up', '_up', f'And({focused}, {PLAIN})', steps + [(t('m'), mode)] + self.apply({
            'pr': (pr, "''", "''", "''", "''"),
            'prchild': (pr, T('a'), T('b'), "''", "''"),
            'prdeep': (pr, T('a'), T('b'), T('c'), T('d')),
            'pc2': (C1, T('e'), T('f'), "''", "''"),
            'pc2deep': (C1, T('e'), T('f'), T('g'), T('h')),
            'parent1': (C1, "''", "''", "''", "''"),
            'pc3': (C1, C2K, C2I, T('i'), T('j')),
            'parent2': (C1, C2K, C2I, "''", "''")}) + moved)

    @staticmethod
    def apply(targets: dict[str, tuple[str, str, str, str, str]]) -> list[tuple[str, str]]:
        """Asigna la ruta del modo elegido (t_m); «same» la deja como está (se relee)."""
        mode = T('m')
        result = []
        for n, var in enumerate((P1, P2K, P2I, P3K, P3I)):
            # En temporales: cada asignación vería ya la anterior.
            result.append((t(f'n{n}'), chain([(eq(mode, q(m)), path[n]) for m, path in targets.items()], G(var))))
        return result + [(var, T(f'n{n}')) for n, var in enumerate((P1, P2K, P2I, P3K, P3I))]

    def sideways(self, s: Sheet, focused: str, moved: list[tuple[str, str]]) -> str:
        """Derecha despliega; Izquierda pliega o, en un hijo sin desplegar, sube al padre."""
        root_closed = f'And({L1}, And({expandable1(C1)}, Not({x1(C1)})))'
        node_closed = f'And({L2}, And({kids2(C1, C2K, C2I)}, Not({x2(C1, C2K, C2I)})))'
        root_open = f'And({L1}, {x1(C1)})'
        node_open = f'And({L2}, {x2(C1, C2K, C2I)})'
        changes = '\n'.join(set_value(var, value, 'onclick') for var, value in moved)
        # Al desplegar una raíz se precalculan sus vasallos (contexto: la raíz): clave y cuentas.
        caches = []
        for k in range(1, SLOTS + 1):
            caches.append(dset([q(f'{P}k2_'), C1, q(f'_v{k}')], f"Character.Custom2('AAC_NB_kv{k}', {ME})"))
            child = holder(dyn(q(f'{P}k2_'), C1, q(f'_v{k}')))
            caches.append(dset([q(f'{P}n2v_'), C1, q(f'_v{k}')], f"{child}.Custom2('AAC_NB_nv', {ME})"))
            caches.append(dset([q(f'{P}n2c_'), C1, q(f'_v{k}')], f"{child}.Custom2('AAC_NB_nc', {ME})"))
        expand_root = self.raw_button(f'{P}nav_expand_root', '_right', f'And({focused}, And({PLAIN}, {root_closed}))',
                                      [dset(x1name(C1), "'yes'"), *caches, changes])
        return (f'''widget = {{ name = {P}nav_root_context size = {{ 1 1 }} alwaystransparent = yes
        datacontext = "[{holder(rk(C1))}]"
        visible = "[{focused}]"
        {expand_root}
    }}''' +
                self.raw_button(f'{P}nav_expand_node', '_right', f'And({focused}, And({PLAIN}, {node_closed}))',
                                [dset(x2name(C1, C2K, C2I), "'yes'"), changes]) +
                self.raw_button(f'{P}nav_right', '_right',
                                f'And({focused}, And({PLAIN}, Not(Or({root_closed}, {node_closed}))))', [changes]) +
                self.raw_button(f'{P}nav_collapse_root', '_left', f'And({focused}, And({PLAIN}, {root_open}))',
                                [dset(x1name(C1), "''"), changes]) +
                self.raw_button(f'{P}nav_collapse_node', '_left', f'And({focused}, And({PLAIN}, {node_open}))',
                                [dset(x2name(C1, C2K, C2I), "''"), changes]) +
                self.raw_button(f'{P}nav_parent', '_left',
                                f'And({focused}, And({PLAIN}, And(Not({L1}), Not({node_open}))))',
                                [set_value(P2K, sel(L3, C2K, "''"), 'onclick'), set_value(P2I, sel(L3, C2I, "''"), 'onclick'),
                                 set_value(P3K, "''", 'onclick'), set_value(P3I, "''", 'onclick'), changes]) +
                self.raw_button(f'{P}nav_left', '_left', f'And({focused}, And({PLAIN}, And({L1}, Not({root_open}))))',
                                [changes]))

    @staticmethod
    def raw_button(name: str, shortcut: str, enabled: str, statements: list[str]) -> str:
        body = '\n'.join(statements)
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut} enabled = "[{enabled}]"
        {body}
    }}'''

    @staticmethod
    def intro(focused: str) -> str:
        """Intro abre la ficha del gobernante y Mayús+Intro su menú de interacciones; el menú se cierra."""
        person = holder(G(PK))
        close = set_value(ON, "''", 'onclick') + '\n' + set_value(f'{P}open', "''", 'onclick')
        return f'''button = {{ name = {P}nav_open_character size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({focused}, {PLAIN})]"
        {close}
        onclick = "[DefaultOnCharacterClick({person}.GetID)]"
    }}
    button = {{ name = {P}nav_menu size = {{ 1 1 }} alpha = 0
        shortcut = _shift_return enabled = "[And({focused}, {SHIFT_ONLY})]"
        {close}
        onclick = "[DefaultOnCharacterRightClick({person}.GetID)]"
    }}'''


def resolver(name: str, condition: str, changes: list[tuple[str, str]]) -> str:
    # 0.4.1: el ciclo corre una vez al crearse el widget aunque no sea visible (sheet_engine.resolver).
    flag = f'{P}resolve'
    allowed = f"GetVariableSystem.HasValue('{flag}', 'yes')"
    statements = '\n'.join([set_value(flag, f"Select_CString({condition}, 'yes', '')"),
                            *(set_value(var, f'Select_CString({allowed}, {value}, {get(var)})') for var, value in changes)])
    return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{condition}]"
        {tick(name, statements)}
    }}'''


class NeighborsSheet(Sheet):
    def extra_keys(self) -> str:
        # Escape y Ctrl+Mayús+G cierran el menú y devuelven F1 (su Escape nativo cede mientras tanto).
        return (self.button(f'{P}close', 'close_window', self.live, [(ON, "''"), (self.v('open'), "''")]) +
                self.button(f'{P}toggle', '_ctrl_shift_g', f'And({self.live}, {CTRL_SHIFT})',
                            [(ON, "''"), (self.v('open'), "''")]))


LABEL_MORE = sel(f"GetVariableSystem.HasValue('{MORE}', 'yes')", q(f'. Hay más de {ROOTS} vecinos: se muestran {ROOTS}'), "''")
CATEGORIES = (
    Category('by_land', join(["'Vecinos por tierra'", LABEL_MORE]), (Tree('land', True),), empty="'Ninguno.'"),
    Category('by_sea', join(["'Vecinos por mar'", LABEL_MORE]), (Tree('sea', False),), empty="'Ninguno.'"),
)
# Run 5e5a6b8d: tras Intro (otra ficha) el vigilante del HUD borraba la identidad antes de que se
# soltara el foco y la hoja, aún viva en la ficha, se anunciaba de nuevo («Sin datos…» o datos del
# personaje nuevo). Con «valid», la hoja deja de existir en cuanto el menú deja de estar pedido para
# el personaje de la ficha.
REQUESTED = f"And(GetVariableSystem.HasValue('{ON}', 'yes'), {eq(f'UIntToString({ME}.GetID)', G(WHO))})"
SHEET = NeighborsSheet(
    **sheet_options(SPEC), root=ME, root_widget='aac_neighbors_sheet',
    identity=G(EPOCH),
    categories=CATEGORIES, tabs=(), fixed_count=2, notices=NOTICES, valid=REQUESTED)
SEEN = main_tab_sheet.seen(SHEET)
ROOT_VARIABLES = tuple(f'{P}{name}_{r}' for name in ('rk', 'rv', 'rc', 'cls', 'sec', 'cod') for r in range(ROOTS + 1))
ORDER_VARIABLES = (tuple(f'{P}{name}_{key}_{r}' for name in ('nx', 'pv') for key in SECTIONS for r in range(ROOTS + 1)) +
                   tuple(f'{P}{name}_{key}_{r}' for name in ('nxt', 'prv') for key in CODES for r in range(ROOTS + 1)) +
                   tuple(f'{P}{name}_{key}' for name in ('fst', 'lst') for key in CODES))
TEMPS = tuple(t(name) for name in ('nr', 'pr', 'm', 'v1', 'c1', 'v2', 'c2', 'pv1', 'pc1', 'pv2', 'pc2', 'qv2', 'qc2',
                                   *'abcdefghij', *(f'n{n}' for n in range(5))))
VARIABLES = SHEET.variables() + (SEEN, ON, EPOCH, CAP, MORE, WHO, GROUP, P1, P2K, P2I, P3K, P3I, TEXT, PK, DIRTY,
                                 *(f'{P}r1st_{k}' for k in SECTIONS), *(f'{P}rlast_{k}' for k in SECTIONS),
                                 *ROOT_VARIABLES, *ORDER_VARIABLES, *TEMPS)


# --- apertura desde F1 ----------------------------------------------------------------
def opening_statements() -> list[str]:
    """Ctrl+Mayús+G en F1: raíces, sus cuentas, su clase y sección y el orden de cada sección."""
    rolled = sel(eq(G(EPOCH), q('e' * 64)), "'e'", f"Concatenate({G(EPOCH)}, 'e')")
    lines = [set_value(EPOCH, rolled, 'onclick'), set_value(WHO, f'UIntToString({ME}.GetID)', 'onclick'),
             set_value(CAP, f'{ME}.GetCapitalLocation.GetCounty.GetTitle.GetKey', 'onclick'),
             # Nada de una apertura anterior: ruta, grupo y texto vacíos.
             *(set_value(name, "''", 'onclick') for name in (GROUP, P1, P2K, P2I, P3K, P3I, TEXT, PK))]
    for r in range(ROOTS + 1):
        key = G(f'{P}rk_{r}')
        lines.append(set_value(f'{P}rk_{r}', f"{ME}.Custom('AAC_NB_RK{r}')", 'onclick'))
        lines.append(set_value(f'{P}rv_{r}', sel(eq(key, "'-'"), "'0'", f"{holder(key)}.Custom2('AAC_NB_nv', {ME})"), 'onclick'))
        lines.append(set_value(f'{P}rc_{r}', sel(eq(key, "'-'"), "'0'", f"{holder(key)}.Custom2('AAC_NB_nc', {ME})"), 'onclick'))
        has_kids = f"Or({nonzero(G(f'{P}rv_{r}'))}, Not(Or({eq(G(f'{P}rc_{r}'), q('0'))}, {eq(G(f'{P}rc_{r}'), q('1'))})))"
        lines.append(set_value(f'{P}cls_{r}', sel(eq(key, "'-'"), "''", sel(has_kids, "'tree'", "'loose'")), 'onclick'))
        # 0.5.16: sección. Solo «mar» (no toca por tierra ni es su señor) va a la de por mar.
        by_sea = eq(f"{holder(key)}.Custom2('AAC_NB_np', {ME})", "'mar'")
        lines.append(set_value(f'{P}sec_{r}', sel(eq(key, "'-'"), "''", sel(by_sea, "'sea'", "'land'")), 'onclick'))
        lines.append(set_value(f'{P}cod_{r}', sel(eq(key, "'-'"), "''", join([G(f'{P}sec_{r}'), "'_'", G(f'{P}cls_{r}')])), 'onclick'))
    # Orden de cada sección: primero las raíces con algo que desplegar y después las sueltas, cada grupo por
    # rango (el orden de las raíces). Una lista enlazada por clase (sección y tipo) con la raíz siguiente y
    # la anterior de la misma clase, y de ellas la de cada sección: tras la última «tree» sigue la primera «loose».
    for code in CODES:
        for r in range(ROOTS, -1, -1):
            value = "''" if r == ROOTS else sel(eq(G(f'{P}cod_{r + 1}'), q(code)), q(str(r + 1)), G(f'{P}nxt_{code}_{r + 1}'))
            lines.append(set_value(f'{P}nxt_{code}_{r}', value, 'onclick'))
        for r in range(ROOTS + 1):
            value = "''" if r == 0 else sel(eq(G(f'{P}cod_{r - 1}'), q(code)), q(str(r - 1)), G(f'{P}prv_{code}_{r - 1}'))
            lines.append(set_value(f'{P}prv_{code}_{r}', value, 'onclick'))
        lines.append(set_value(f'{P}fst_{code}', sel(eq(G(f'{P}cod_0'), q(code)), "'0'", G(f'{P}nxt_{code}_0')), 'onclick'))
        lines.append(set_value(f'{P}lst_{code}',
                               sel(eq(G(f'{P}cod_{ROOTS}'), q(code)), q(str(ROOTS)), G(f'{P}prv_{code}_{ROOTS}')), 'onclick'))
    for section in SECTIONS:
        tree, loose = f'{section}_tree', f'{section}_loose'
        for r in range(ROOTS + 1):
            code, after_tree, after_loose = G(f'{P}cod_{r}'), G(f'{P}nxt_{tree}_{r}'), G(f'{P}nxt_{loose}_{r}')
            value = sel(eq(code, q(tree)), sel(eq(after_tree, "''"), G(f'{P}fst_{loose}'), after_tree), after_loose)
            lines.append(set_value(f'{P}nx_{section}_{r}', value, 'onclick'))
        for r in range(ROOTS + 1):
            code, before_tree, before_loose = G(f'{P}cod_{r}'), G(f'{P}prv_{tree}_{r}'), G(f'{P}prv_{loose}_{r}')
            value = sel(eq(code, q(loose)), sel(eq(before_loose, "''"), G(f'{P}lst_{tree}'), before_loose), before_tree)
            lines.append(set_value(f'{P}pv_{section}_{r}', value, 'onclick'))
        first_tree, first_loose = G(f'{P}fst_{tree}'), G(f'{P}fst_{loose}')
        lines.append(set_value(f'{P}r1st_{section}', sel(eq(first_tree, "''"), first_loose, first_tree), 'onclick'))
        last_tree, last_loose = G(f'{P}lst_{tree}'), G(f'{P}lst_{loose}')
        lines.append(set_value(f'{P}rlast_{section}', sel(eq(last_loose, "''"), last_tree, last_loose), 'onclick'))
    lines.append(set_value(MORE, sel(eq(f"{ME}.Custom('AAC_NB_RK{ROOTS + 1}')", "'-'"), "''", "'yes'"), 'onclick'))
    lines.append(set_value(DIRTY, "''", 'onclick'))
    lines.append(set_value(ON, "'yes'", 'onclick'))
    return lines


def window_widgets(session: str) -> str:
    """Dentro de character_window: tecla de apertura en F1, latido mientras está pedido y la hoja."""
    # Run f8564bb1: un latido tardío tras Escape volvía a abrir el menú («open» de nuevo); el latido
    # solo marca con el menú pedido. Si la ficha pasa a otro personaje (el juego abre otra), se cierra.
    pedido = REQUESTED
    beat_statements = (set_value(SHEET.v('open'), sel(pedido, "'yes'", "''")) + '\n' +
                       set_value(SEEN, sel(pedido, "'yes'", "''")))
    return f'''widget = {{ name = aac_neighbors_menu size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        button = {{ name = {P}open_key size = {{ 1 1 }} alpha = 0
            shortcut = _ctrl_shift_g enabled = "[And({F1_LIVE}, {CTRL_SHIFT})]"
            {chr(10).join(opening_statements())}
        }}
        widget = {{ name = {P}beat size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{pedido}]"
            {tick(P + 'beat', beat_statements)}
        }}
    }}
    {SHEET.window_widgets(session)}'''


def native_edits(source: str) -> list[tuple[int, int, str]]:
    """F1 cede Escape (cerrar) y Retroceso (ficha anterior) mientras el menú está abierto.

    Los botones nativos están en buttons_window_control; F1 los configura con
    blockoverride «button_close» y «button_back», donde el juego también admite enabled
    (window_travel_planner.gui). Sin esto el Escape del menú cerraría F1.
    """
    root = next(b for b in parse(source).children if b.kind == 'window' and b.get('name') == 'character_window')
    edits = []
    for name, marker, cede in (('"button_close"', '[CharacterWindow.Close]', CEDE),
                               ('"button_back"', '[OpenFromViewHistory]', CEDE_BACK)):
        blocks = [b for b in root.descendants() if b.kind == name and marker in source[b.opening:b.closing]]
        if len(blocks) != 1:
            raise ValueError(f'Bloque nativo {name} de character_window no reconocido.')
        edits.append((blocks[0].closing, blocks[0].closing, f'\n{cede}\n'))
    return edits


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing,
                                 '\n' + main_tab_sheet.watch(SHEET, fresh=True) + '\n' + SHEET.hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """La ventana es la de F1: character_sheet añade los widgets; aquí solo el HUD."""
    return adapt_hud(hud, session), {}


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Ctrl+Mayús+G en F1', 'items': 'Arriba/Abajo', 'expand': 'Derecha', 'collapse': 'Izquierda (o sube al padre)',
        'categories': 'Re Pág/Av Pág', 'open_character': 'Intro', 'menu': 'Mayús+Intro', 'close': 'Escape o Ctrl+Mayús+G'})
