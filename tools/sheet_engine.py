"""Motor común de «hojas» navegables de la campaña (F1 ficha, F2 Mi señorío).

Una hoja es una ventana nativa con categorías (fijas o de una pestaña) y
segmentos: datos sueltos (Scalar), filas de un modelo (Rows) o segmentos
propios (Custom, p. ej. las listas anidadas del Dominio). Cada hoja tiene su
prefijo de variables, su foco, su protocolo y su buzón; solo el emisor único
de la partida llama a la consola.

Reglas aprendidas con F1 (docs/plan-mi-senorio-f2.md): ningún trabajo depende
del _show de un hijo de la ventana; la toma y devolución del foco van en el
HUD; el pulso rápido es ligero y el cálculo por categoría va en un ciclo de
0,2 s; las cabeceras con contexto no pasan por Localize.
"""
from __future__ import annotations

from dataclasses import dataclass

from shortcut_diagnostics import boolean, get, join, set_value

ACTIVE = 'And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))'
PLAIN = 'Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown)))'
ALT_ONLY = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))'
SHIFT_ONLY = 'And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))'
YES = "'(bool)yes'"
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
# El relleno fuerza el volcado de debug.log; se guarda una vez y no en cada productor.
PAD = "'" + 'x' * 8192 + "'"
ROLLOVER = "'" + 'r' * 4095 + "'"
# Mismo bloqueo nativo de los retratos (tutorial): alwaystransparent.
PORTRAITS = "Not(GreaterThan_CFixedPoint(GetPlayer.MakeScope.Var('disable_clicking_portraits').GetValue, '(CFixedPoint)0'))"
SHORTCUTS = ('_up', '_down', 'zoom_in', 'zoom_out', '_alt_v', '_shift_v')
# Condiciones de apertura de cada hoja, evaluadas en el HUD. F2 cede ante F1
# (Intro sobre una persona) y la recupera al cerrarla.
# 0.3.1: el panel de Pistas (Tab) puede abrirse sobre F1/F2 y F1 sobre el panel
# (Intro sobre una pista). aac_sg_top indica que el panel es lo último abierto;
# lo mantiene el HUD por flancos (suggestions_panel.order_widget).
CHARACTER_RAW = "GetVariableSystem.HasValue('aac_cs_open', 'yes')"
PANEL_RAW = "GetVariableSystem.HasValue('aac_sg_open', 'yes')"
PANEL_TOP = f"And({PANEL_RAW}, GetVariableSystem.HasValue('aac_sg_top', 'yes'))"
CHARACTER_OPENED = f'And({CHARACTER_RAW}, Not({PANEL_TOP}))'
REALM_OPENED = f"And(IsGameViewOpen('my_realm'), And(Not({CHARACTER_RAW}), Not({PANEL_TOP})))"
# Run 2b0c6604: Intro sobre una pista abrió «Negociar alianza» (ventana central sin
# accesibilidad); el panel conservó el foco y el siguiente Intro lo recibió el botón
# primario nativo (shortcut confirm) mientras el mod leía el panel. Con una ventana
# central o de confirmación de interacción abierta, el panel cede el foco y sus teclas.
# Run 8fbe4763: «Nombrar médico personal» con la Corte (ventana derecha) no era central.
# Las izquierdas cuentan salvo F1 y F2, que tienen su propia hoja.
NATIVE_BLOCKER = ("Or(IsCenterWindowOpen, Or(IsInteractionConfirmationWindowOpen, Or(IsMapInteractionConfirmationWindowOpen, "
                  "Or(IsRightWindowOpen, Or(IsRightSubwindowOpen, Or(IsRightWindowNoSidebarOpen, Or(IsFullScreenWindowOpen, "
                  f"And(IsLeftWindowOpen, Not(Or({CHARACTER_RAW}, IsGameViewOpen('my_realm')))))))))))")
# Foco «native»: el panel cedió a una ventana del juego sin lectura. No anuncia «Campaña»
# (run 8fbe4763: lo decía encima del aviso) y las hojas pueden tomarlo como de Campaña.
FREE_FOCUS = ("Or(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), "
              "GetVariableSystem.HasValue('aac_campaign_focus', 'native'))")
SUGGESTIONS_OPENED = (f"And({PANEL_RAW}, And(Not({NATIVE_BLOCKER}), Or(GetVariableSystem.HasValue('aac_sg_top', 'yes'), "
                      f"Not(Or({CHARACTER_RAW}, IsGameViewOpen('my_realm'))))))")


def num(value: str) -> str:
    return f'IntToString({value})'


def fixed(value: str) -> str:
    return f'IntToString(FixedPointToInt({value}))'


def signed(value: str) -> str:
    return f"Select_CString(GreaterThan_int32({value}, '(int32)0'), Concatenate('+', IntToString({value})), IntToString({value}))"


def labelled(label: str, value: str) -> str:
    return join([f"'{label}: '", value])


def chain(options: list[tuple[str, str]], fallback: str) -> str:
    """Primera opción cuya condición se cumple; Select_CString no cortocircuita."""
    result = fallback
    for condition, value in reversed(options):
        result = f'Select_CString({condition}, {value}, {result})'
    return result


def any_of(options: list[str]) -> str:
    result = options[-1]
    for option in reversed(options[:-1]):
        result = f'Or({option}, {result})'
    return result


def tick(name: str, statements: str, duration: str = '0.05') -> str:
    # Los productores se muestran y ocultan con el cursor: _show reanuda el ciclo.
    return f'''state = {{ name = {name}_wait trigger_on_create = yes duration = {duration} next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = {name}_step on_finish = "[NOP]" }}
        state = {{ name = {name}_step duration = 0.01 next = {name}_wait {statements} }}'''


@dataclass(frozen=True)
class Scalar:
    key: str
    text: str
    available: str = YES
    detail: str = "''"
    person: str | None = None   # Character que abre Intro (DefaultOnCharacterClick)


@dataclass(frozen=True)
class Rows:
    key: str
    datamodel: str
    text: str
    detail: str = "''"
    context: str | None = None  # datacontext de la fila (Character en listas de selección)
    person: bool = False
    action: str | None = None   # onclick de Intro sobre la fila (acción nativa)


class Custom:
    """Segmento con navegación propia (p. ej. listas anidadas).

    Debe tener `key` y devolver sus expresiones de presencia, primera y última
    entrada y sus widgets (botones y productores dentro de su categoría).
    """
    key: str

    def present(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def first_entry(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def last_entry(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def widgets(self, sheet: 'Sheet', session: str) -> str:
        raise NotImplementedError


Segment = Scalar | Rows | Custom


@dataclass(frozen=True)
class Category:
    key: str
    label: str                  # expresión evaluada en la raíz
    segments: tuple[Segment, ...]
    available: str = YES
    empty: str = "'Ninguno.'"
    tab: str | None = None


@dataclass(frozen=True)
class Tab:
    key: str
    shown: str                  # condición nativa de pestaña visible
    label: str                  # expresión de la etiqueta anunciada


class Sheet:
    """Generador de una hoja; las subclases añaden atajos propios en extra_keys."""

    def __init__(self, *, prefix: str, root: str, focus: str, window: str, protocol: str, outbox: str,
                 root_widget: str, identity: str, opened: str, categories: tuple[Category, ...],
                 tabs: tuple[Tab, ...], fixed_count: int, notices: tuple[str, ...],
                 peers: tuple[tuple[str, str], ...] = ()) -> None:
        self.p = prefix                 # 'aac_cs_'
        self.root = root                # 'CharacterWindow.GetCharacter'
        self.focus_value = focus        # 'character'
        self.window = window            # 'character_sheet'
        self.protocol = protocol        # 'AACF1'
        self.outbox = outbox
        self.root_widget = root_widget  # 'aac_character_sheet'
        self.identity = identity        # cambia → hoja nueva (personaje de la ficha)
        self.opened = opened            # condición de ventana abierta, evaluada en el HUD
        self.categories = categories
        self.tabs = tabs
        self.fixed_count = fixed_count
        self.notices = notices
        self.peers = peers              # (foco, condición de apertura) de las otras hojas
        self.focus = f"GetVariableSystem.HasValue('aac_campaign_focus', '{focus}')"
        self.live = f'And({ACTIVE}, And({self.focus}, Not(IsPauseMenuShown)))'
        keys = [c.key for c in categories] + [s.key for c in categories for s in c.segments]
        if len(keys) != len(set(keys)) or any('/' in k or ':' in k for k in keys):
            raise ValueError('Claves de la hoja repetidas o con separadores.')
        tab_keys = {t.key for t in tabs}
        if any(c.tab is not None and c.tab not in tab_keys for c in categories) or \
                any(not any(c.tab == t for c in categories) for t in tab_keys):
            raise ValueError('Pestañas de la hoja sin categorías o desconocidas.')

    # --- nombres ---
    def v(self, name: str) -> str:
        return self.p + name

    def g(self, name: str) -> str:
        return get(self.p + name)

    def has(self, name: str, value: str) -> str:
        return f"GetVariableSystem.HasValue('{self.p}{name}', '{value}')"

    @property
    def fixed_categories(self) -> tuple[Category, ...]:
        return self.categories[:self.fixed_count]

    @property
    def tab_categories(self) -> tuple[Category, ...]:
        return self.categories[self.fixed_count:]

    def variables(self) -> tuple[str, ...]:
        return tuple(self.v(n) for n in (
            'open', 'alive', 'missing', 'cursor', 'cat', 'cat_label', 'tab', 'tab_label', 'char', 'notice',
            'detail', 'sig', 'publish', 'allowed', 'claim', 'changed', 'tabbed', 'release', 'cat_next', 'blocked',
            'need', 'closing')) + (self.outbox,)

    # --- segmentos ---
    def category_of(self, segment: str) -> Category:
        return next(c for c in self.categories if any(s.key == segment for s in c.segments))

    def size(self, rows: Rows) -> str:
        return f'GetDataModelSize({rows.datamodel})'

    def present(self, segment: Segment) -> str:
        if isinstance(segment, Scalar):
            return segment.available
        if isinstance(segment, Custom):
            return segment.present(self)
        return f"GreaterThan_int32({self.size(segment)}, '(int32)0')"

    def first_entry(self, segment: Segment) -> str:
        if isinstance(segment, Custom):
            return segment.first_entry(self)
        return f"'{segment.key}'" if isinstance(segment, Scalar) else f"'{segment.key}/0'"

    def last_entry(self, segment: Segment) -> str:
        if isinstance(segment, Scalar):
            return f"'{segment.key}'"
        if isinstance(segment, Custom):
            return segment.last_entry(self)
        return f"Concatenate('{segment.key}/', IntToString(Subtract_int32({self.size(segment)}, '(int32)1')))"

    def after(self, segment: Segment, fallback: str) -> str:
        category = self.category_of(segment.key)
        index = category.segments.index(segment)
        return chain([(self.present(s), self.first_entry(s)) for s in category.segments[index + 1:]], fallback)

    def before(self, segment: Segment, fallback: str) -> str:
        category = self.category_of(segment.key)
        index = category.segments.index(segment)
        return chain([(self.present(s), self.last_entry(s)) for s in reversed(category.segments[:index])], fallback)

    def tab_shown(self, key: str) -> str:
        return next(t.shown for t in self.tabs if t.key == key)

    def category_available(self, category: Category) -> str:
        if category.tab is None:
            return category.available
        return f'And({self.tab_shown(category.tab)}, {category.available})'

    def category_first(self, category: Category) -> str:
        return chain([(self.present(s), self.first_entry(s)) for s in category.segments], f"'empty:{category.key}'")

    def cursor_is(self, value: str) -> str:
        return f"EqualTo_string({self.g('cursor')}, {value})"

    def cat_is(self, category: Category) -> str:
        return self.has('cat', category.key)

    def label_value(self) -> str:
        """Etiqueta de la categoría del cursor, evaluada en la raíz."""
        return chain([(f"EqualTo_string({self.g('cat_next')}, '{c.key}')", c.label) for c in self.categories], "''")

    def current_tab(self) -> str:
        return chain([(t.shown, f"'{t.key}'") for t in self.tabs], "''")

    def tab_label(self) -> str:
        return chain([(t.shown, t.label) for t in self.tabs], "''")

    def first_var(self, key: str) -> str:
        return self.v('first_' + key)

    def available_var(self, key: str) -> str:
        return self.v('av_' + key)

    def precompute(self, event: str = 'on_finish') -> str:
        """Por categoría: primera entrada, disponibilidad y vecinas disponibles (lineal)."""
        lines = []
        for category in self.categories:
            lines.append(set_value(self.first_var(category.key), self.category_first(category), event))
            lines.append(set_value(self.available_var(category.key),
                                   f"Select_CString({self.category_available(category)}, 'yes', '')", event))
        keys = [c.key for c in self.categories]
        for index in range(len(keys) - 1, -1, -1):
            following = keys[index + 1] if index + 1 < len(keys) else None
            value = "''" if following is None else self.neighbour(following, self.v('after_'))
            lines.append(set_value(self.v('after_' + keys[index]), value, event))
        for index, key in enumerate(keys):
            previous = keys[index - 1] if index else None
            value = "''" if previous is None else self.neighbour(previous, self.v('before_'))
            lines.append(set_value(self.v('before_' + key), value, event))
        return '\n'.join(lines)

    def neighbour(self, key: str, prefix: str) -> str:
        """La vecina si está disponible; si no, la vecina que ella misma tiene."""
        return f"Select_CString(GetVariableSystem.HasValue('{self.available_var(key)}', 'yes'), '{key}', {get(prefix + key)})"

    def dynamic(self, prefix: str, key: str) -> str:
        return f"GetVariableSystem.Get(Concatenate('{prefix}', {key}))"

    def tab_category(self) -> str:
        """Primera categoría disponible de la pestaña activa (precalculada en el mismo pulso)."""
        options = []
        for tab in self.tabs:
            categories = [c for c in self.tab_categories if c.tab == tab.key]
            value = chain([(f"GetVariableSystem.HasValue('{self.available_var(c.key)}', 'yes')", f"'{c.key}'") for c in categories],
                          f"'{categories[0].key}'")
            options.append((f"EqualTo_string({self.current_tab()}, '{tab.key}')", value))
        return chain(options, self.g('cat'))

    def move(self, category: str, target: str | None = None, *, notice: str = "''") -> list[tuple[str, str]]:
        """Fija la categoría y, sin destino explícito, su primera entrada precalculada."""
        same = f"EqualTo_string({self.g('cat_next')}, {self.g('cat')})"
        first = self.dynamic(self.v('first_'), self.g('cat_next'))
        cursor = target if target is not None else f"Select_CString({same}, {self.g('cursor')}, {first})"
        return [(self.v('cat_next'), category), (self.v('cursor'), cursor), (self.v('cat'), self.g('cat_next')),
                (self.v('cat_label'), self.label_value()), (self.v('notice'), notice), (self.v('detail'), "''"),
                (self.v('sig'), "''")]

    def page(self, direction: str) -> str:
        """Re Pág/Av Pág: categoría disponible vecina; en el borde se queda y repite."""
        target = self.dynamic(self.v('after_') if direction == 'next' else self.v('before_'), self.g('cat'))
        return f"Select_CString(EqualTo_string({target}, ''), {self.g('cat')}, {target})"

    def guarded(self, changes: list[tuple[str, str]], flag: str, event: str = 'on_finish') -> str:
        allowed = f"GetVariableSystem.HasValue('{flag}', 'yes')"
        return '\n'.join(set_value(name, f'Select_CString({allowed}, {value}, {get(name)})', event)
                         for name, value in changes)

    def button(self, name: str, shortcut: str, enabled: str, changes: list[tuple[str, str]], extra: str = '',
               before: str = '') -> str:
        statements = (before + '\n' if before else '') + set_value(self.v('allowed'), f"Select_CString({enabled}, 'yes', '')", 'onclick')
        statements += '\n' + self.guarded(changes, self.v('allowed'), 'onclick')
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut} enabled = "[{enabled}]"
        {statements} {extra}
    }}'''

    def quiet(self) -> list[tuple[str, str]]:
        """Cambios que acompañan a un movimiento del cursor dentro de la categoría."""
        return [(self.v('notice'), "''"), (self.v('detail'), "''"), (self.v('sig'), "''")]

    def scalar_cursors(self) -> list[str]:
        return ([s.key for c in self.categories for s in c.segments if isinstance(s, Scalar)] +
                [f'empty:{c.key}' for c in self.categories])

    def root_moves(self, direction: str) -> str:
        """Arriba/Abajo con el cursor en un dato fijo o en una categoría vacía."""
        options = []
        for category in self.categories:
            for segment in category.segments:
                if isinstance(segment, Scalar):
                    target = self.after(segment, f"'{segment.key}'") if direction == 'down' else self.before(segment, f"'{segment.key}'")
                    options.append((self.cursor_is(f"'{segment.key}'"), target))
            options.append((self.cursor_is(f"'empty:{category.key}'"), self.category_first(category)))
        return chain(options, self.g('cursor'))

    def wire(self, session: str, kind: str, index: str, count: str, text: str) -> str:
        return join([f"'help help {self.protocol}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'), "'|'",
                     self.g('notice'), "'|'", boolean(f"GetVariableSystem.HasValue('{self.v('detail')}', 'yes')"), "'|'",
                     self.g('cat'), f"'|{kind}|'", f'IntToString({index})', "'|'", f'IntToString({count})',
                     "'|AAC_CATEGORY|'", self.g('cat_label'), "'|AAC_TAB|'", self.g('tab_label'),
                     "'|AAC_TEXT|'", text, "'|AAC_END| '", self.g('pad')])

    def publisher(self, session: str, name: str, condition: str, kind: str, text: str, detail: str,
                  index: str = "'(int32)-1'", count: str = "'(int32)0'") -> str:
        """Productor del elemento enfocado; publica al cambiar cursor, generación o detalle."""
        signature = join([get('aac_generation'), "'/'", self.g('cursor'), "'/'", self.g('detail')])
        detail_on = f"GetVariableSystem.HasValue('{self.v('detail')}', 'yes')"
        value = f"Select_CString({detail_on}, Select_CString(EqualTo_string({detail}, ''), 'Sin información adicional.', {detail}), {text})"
        # Mismo límite que los eventos (r{1,4096}); el centinela se guarda una vez al tomar el foco.
        rollover = f"EqualTo_string({get('aac_revision')}, {self.g('rollover')})"
        publish = f"GetVariableSystem.HasValue('{self.v('publish')}', 'yes')"
        statements = '\n'.join((
            set_value(self.v('publish'), f"Select_CString(And({condition}, Not(EqualTo_string({self.g('sig')}, {signature}))), 'yes', '')"),
            set_value('aac_generation', f"Select_CString(And({publish}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
            set_value('aac_revision', f"Select_CString({publish}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
            set_value(self.v('sig'), f"Select_CString({publish}, {signature}, {self.g('sig')})"),
            set_value(self.outbox, f"Select_CString({publish}, {self.wire(session, kind, index, count, value)}, {get(self.outbox)})"),
            set_value(self.v('notice'), f"Select_CString({publish}, '', {self.g('notice')})")))
        return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{condition}]"
        {tick(name, statements)}
    }}'''

    def open_button(self, name: str, enabled: str, character: str) -> str:
        # El retrato nativo abre con DefaultOnCharacterClick(Character.GetID).
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({enabled}, And({PLAIN}, {PORTRAITS}))]"
        onclick = "[DefaultOnCharacterClick({character}.GetID)]"
    }}'''

    def action_button(self, name: str, enabled: str, action: str, extra: str = '') -> str:
        """Intro sobre un elemento con una acción nativa (onclick del control original)."""
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({enabled}, {PLAIN})]"
        onclick = "[{action}]" {extra}
    }}'''

    def row_widgets(self, session: str, rows: Rows) -> str:
        category = self.category_of(rows.key)
        row = f"Concatenate('{rows.key}/', IntToString({INDEX}))"
        focused = f'And({self.live}, {self.cursor_is(row)})'
        nav = f'And({focused}, {PLAIN})'
        following = f"Concatenate('{rows.key}/', IntToString(Add_int32({INDEX}, '(int32)1')))"
        previous = f"Concatenate('{rows.key}/', IntToString(Subtract_int32({INDEX}, '(int32)1')))"
        down = f"Select_CString(GreaterThan_int32({self.size(rows)}, Add_int32({INDEX}, '(int32)1')), {following}, {self.after(rows, row)})"
        up = f"Select_CString(EqualTo_int32({INDEX}, '(int32)0'), {self.before(rows, row)}, {previous})"
        same = self.quiet()
        body = (self.button(f'{self.p}{rows.key}_up', '_up', nav, [(self.v('cursor'), up), *same]) +
                self.button(f'{self.p}{rows.key}_down', '_down', nav, [(self.v('cursor'), down), *same]) +
                (self.open_button(f'{self.p}{rows.key}_open', focused, 'Character') if rows.person else '') +
                (self.action_button(f'{self.p}{rows.key}_open', focused, rows.action) if rows.action else '') +
                self.publisher(session, f'{self.p}{rows.key}_publish', focused, 'row', rows.text, rows.detail,
                               INDEX, self.size(rows)))
        # Como en las listas nativas, el contexto de la persona va en un hijo de la fila.
        if rows.context:
            body = f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[{rows.context}]"
            {body}
        }}'''
        return f'''widget = {{ name = {self.p}{rows.key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({self.live}, {self.cat_is(category)})]"
        datamodel = "[{rows.datamodel}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {body}
        }} }}
    }}'''

    def scalar_widgets(self, session: str, scalar: Scalar) -> str:
        focused = f"And({self.live}, And({self.cursor_is(chr(39) + scalar.key + chr(39))}, {scalar.available}))"
        result = self.publisher(session, f'{self.p}{scalar.key}_publish', focused, 'scalar', scalar.text, scalar.detail)
        if scalar.person:
            result += self.open_button(f'{self.p}{scalar.key}_open', f'And({focused}, {scalar.person}.IsValid)', scalar.person)
        return result

    def empty_widgets(self, session: str, category: Category) -> str:
        focused = f"And({self.live}, {self.cursor_is(chr(39) + 'empty:' + category.key + chr(39))})"
        return self.publisher(session, f'{self.p}empty_{category.key}', focused, 'empty', category.empty, "''")

    def claim_changes(self) -> list[tuple[str, str]]:
        """Toma del foco desde el HUD; el observador de la ventana completa la hoja.

        <prefijo>char vacío obliga al observador a tratarla como hoja nueva: fija
        pestaña, cursor y etiqueta en el contexto de la ventana.
        """
        return [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                ('aac_campaign_focus', f"'{self.focus_value}'"), ('aac_window', f"'{self.window}'"),
                ('aac_stack', f"'campaign>{self.window}'"), (self.v('alive'), "'yes'"), (self.v('missing'), "''"),
                (self.v('char'), "''"), (self.v('cursor'), "''"), (self.v('sig'), "''"),
                (self.v('pad'), PAD), (self.v('rollover'), ROLLOVER)]

    def release_changes(self) -> list[tuple[str, str]]:
        """Devolución del foco a Campaña desde el HUD; <prefijo>char vacío hace nueva la próxima apertura."""
        return [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                ('aac_campaign_focus', "'campaign'"), ('aac_window', "'campaign'"), ('aac_stack', "'campaign'"),
                ('aac_event_cursor', "'campaign'"), ('aac_event_sig', "''"), (self.v('char'), "''")]

    def extra_keys(self) -> str:
        """Atajos propios de la hoja (p. ej. Retroceso sin historial en F1)."""
        return ''

    def segment_widgets(self, session: str) -> str:
        content = ''.join(self.scalar_widgets(session, s) for c in self.categories for s in c.segments if isinstance(s, Scalar))
        content += ''.join(self.row_widgets(session, s) for c in self.categories for s in c.segments if isinstance(s, Rows))
        content += ''.join(s.widgets(self, session) for c in self.categories for s in c.segments if isinstance(s, Custom))
        content += ''.join(self.empty_widgets(session, c) for c in self.categories)
        return content

    def window_widgets(self, session: str) -> str:
        first = self.category_first(self.fixed_categories[0])
        # Run 9394d473: tras soltar el foco el observador aún latía una vez, veía la
        # identidad borrada y subía la generación: «Campaña» se anunciaba dos veces.
        changed = f"And({self.focus}, Not(EqualTo_string({self.g('char')}, {self.identity})))"
        healing = chain([(f"And({self.cursor_is(chr(39) + 'empty:' + c.key + chr(39))}, Not(GetVariableSystem.HasValue('{self.first_var(c.key)}', 'empty:{c.key}')))",
                          get(self.first_var(c.key))) for c in self.categories], self.g('cursor'))
        # Run 8ab339ae: con todo el cálculo en cada pulso de 0,06 s (unos 49 KB de
        # expresiones) la ficha respondía con 1–2 s de retraso. Run ca4deb83: un hijo
        # que dependía de su _show para trabajar nunca se ejecutó (la ficha calló).
        # Ahora el pulso rápido solo atiende el cambio de identidad (barato) y un
        # segundo ciclo, visible igual que el observador, recalcula las categorías,
        # la pestaña y las listas tardías cada 0,2 s. Ningún trabajo depende de _show.
        observe = '\n'.join((
            set_value(self.v('alive'), "'yes'"),
            set_value(self.v('changed'), f"Select_CString({changed}, 'yes', '')"),
            self.guarded([('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                          (self.v('char'), self.identity), (self.v('tab'), self.current_tab()), (self.v('tab_label'), self.tab_label()),
                          *self.move(f"'{self.fixed_categories[0].key}'", first, notice="'open'")], self.v('changed'))))
        work = '\n'.join((
            self.precompute(),
            set_value(self.v('tabbed'), f"Select_CString(Not(EqualTo_string({self.g('tab')}, {self.current_tab()})), 'yes', '')"),
            self.guarded([(self.v('tab'), self.current_tab()), (self.v('tab_label'), self.tab_label()),
                          *self.move(f"Select_CString(EqualTo_string({self.current_tab()}, ''), {self.g('cat')}, {self.tab_category()})",
                                     notice=f"Select_CString(EqualTo_string({self.current_tab()}, ''), '', 'tab')")],
                         self.v('tabbed')),
            # Una lista que se construye tarde (Cortesanos) sustituye su «Ninguno».
            set_value(self.v('cursor'), healing)))
        worker = f"""widget = {{ name = {self.p}work size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{self.live}]"
        {tick(self.p + 'work', work, '0.2')}
    }}"""
        moves = [*self.quiet()]
        keys = (
            self.button(f'{self.p}up', '_up', f'And({self.live}, And({PLAIN}, {self._scalar_cursor()}))',
                        [(self.v('cursor'), self.root_moves('up')), *moves]) +
            self.button(f'{self.p}down', '_down', f'And({self.live}, And({PLAIN}, {self._scalar_cursor()}))',
                        [(self.v('cursor'), self.root_moves('down')), *moves]) +
            self.button(f'{self.p}previous', 'zoom_out', f'And({self.live}, {PLAIN})', self.move(self.page('previous'), notice="'category'"),
                        before=self.precompute('onclick')) +
            self.button(f'{self.p}next', 'zoom_in', f'And({self.live}, {PLAIN})', self.move(self.page('next'), notice="'category'"),
                        before=self.precompute('onclick')) +
            self.button(f'{self.p}repeat', '_alt_v', f'And({self.live}, {ALT_ONLY})', moves) +
            self.button(f'{self.p}detail', '_shift_v', f'And({self.live}, {SHIFT_ONLY})',
                        [(self.v('notice'), "''"), (self.v('detail'), "'yes'"), (self.v('sig'), "''")]) +
            self.extra_keys())
        return worker + f'''widget = {{ name = {self.root_widget} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{self.live}]"
        {tick(self.p + 'observe', observe)}
        {keys}
        {self.segment_widgets(session)}
    }}'''

    def _scalar_cursor(self) -> str:
        return any_of([self.cursor_is(f"'{value}'") for value in self.scalar_cursors()])

    def hud_widgets(self) -> str:
        """Toma y devuelve el foco de la hoja desde el HUD, que late siempre.

        Run 0e2b8be8: un widget de toma dentro de la ventana ya era visible con
        ella cerrada y su _show no se disparó al abrirla. El HUD observa la
        condición de apertura. Si el observador de la ventana deja de latir, se
        devuelve el foco y no se vuelve a tomar hasta reabrirla (<prefijo>blocked),
        para no alternar sin fin.
        """
        focus = self.focus
        opened = self.opened
        stalled = f"And(Not({self.has('alive', 'yes')}), {self.has('missing', 'yes')})"
        # Traspaso directo entre hojas (F1 ↔ F2): la que se cierra no vuelve a
        # Campaña si otra hoja está abierta; la otra toma el foco desde ella. Así
        # no se anuncia «Campaña» entre las dos (run ad098774).
        closed = f'Not({opened})'
        source = FREE_FOCUS
        for peer, peer_opened in self.peers:
            closed = f'And({closed}, Not({peer_opened}))'
            source = f"Or({source}, And(GetVariableSystem.HasValue('aac_campaign_focus', '{peer}'), Not({peer_opened})))"
        # Run 9394d473: F1 se cerraba un instante antes de abrirse Mi señorío y el
        # foco pasaba por Campaña. Cerrar exige dos pulsos seguidos (0,15 s) sin
        # ventana: si en ese margen se abre la otra hoja, la toma directamente.
        closing = f'And({focus}, {closed})'
        release = f"And({ACTIVE}, And({focus}, Or(And({closed}, {self.has('closing', 'yes')}), {stalled})))"
        claim = (f"And({ACTIVE}, And(Not(IsPauseMenuShown), And({source}, "
                 f"And({opened}, Not({self.has('blocked', 'yes')})))))")
        changes = self.release_changes()
        statements = '\n'.join((
            # Ambas decisiones se toman con el estado del inicio del pulso.
            set_value(self.v('claim'), f"Select_CString({claim}, 'yes', '')"),
            set_value(self.v('release'), f"Select_CString({release}, 'yes', '')"),
            set_value(self.v('blocked'), f"Select_CString(Not({opened}), '', Select_CString(And({release}, {stalled}), 'yes', {self.g('blocked')}))"),
            set_value(self.v('closing'), f"Select_CString({closing}, 'yes', '')"),
            self.guarded(changes, self.v('release')),
            self.guarded(self.claim_changes(), self.v('claim')),
            # El menú de pausa detiene el observador sin cerrar la hoja.
            set_value(self.v('missing'), f"Select_CString(And({focus}, And(Not(IsPauseMenuShown), Not({self.has('alive', 'yes')}))), 'yes', '')"),
            set_value(self.v('alive'), "''")))
        return f'''widget = {{ name = {self.root_widget}_release size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(self.p + 'release', statements, '0.15')}
    }}'''

    def check_shortcuts(self, tree) -> None:
        for shortcut in SHORTCUTS:
            if any(p.key == 'shortcut' and p.value.strip('"') == shortcut for b in tree.descendants() for p in b.properties):
                raise ValueError(f'La ventana nativa ya usa el atajo {shortcut}.')
