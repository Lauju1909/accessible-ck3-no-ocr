"""Motor común de «hojas» navegables de la campaña (F1 ficha, F2 Mi señorío, Pistas).

Una hoja es una ventana nativa con categorías (fijas o de una pestaña) y
segmentos: datos sueltos (Scalar), filas de un modelo (Rows), listas de dos
niveles (NestedRows) o segmentos propios (Custom, p. ej. el Dominio de F2).
Cada hoja tiene su prefijo de variables, su foco, su protocolo y su buzón; solo
el emisor único de la partida llama a la consola. Sus relaciones con las demás
hojas salen del registro (campaign_sheets).

Reglas aprendidas con F1 (docs/plan-mi-senorio-f2.md): ningún trabajo depende
del _show de un hijo de la ventana; la toma y devolución del foco van en el
HUD; el pulso rápido es ligero y el cálculo por categoría va en un ciclo de
0,2 s; las cabeceras con contexto no pasan por Localize.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import re

import campaign_sheets
from campaign_sheets import FREE_FOCUS, NATIVE_BLOCKER, PANEL_RAW, PANEL_TOP, SheetSpec
from gui_expr import (ACTIVE, ALT_ONLY, CTRL_ONLY, INDEX, ONE, PLAIN, ROLLOVER, SHIFT_ONLY, YES, ZERO, any_of, chain, fixed,
                      has_items, labelled, more, num, q, signed, size, tick)
from shortcut_diagnostics import boolean, get, join, set_value

# 0.7.7: protagonista de un evento consultado con Intro (event_names.INSPECTING).
EVENT_INSPECTING = "GetVariableSystem.HasValue('aac_event_inspect', 'yes')"

# Mismo bloqueo nativo de los retratos (tutorial): alwaystransparent.
PORTRAITS = "Not(GreaterThan_CFixedPoint(GetPlayer.MakeScope.Var('disable_clicking_portraits').GetValue, '(CFixedPoint)0'))"
SHORTCUTS = ('_up', '_down', 'zoom_in', 'zoom_out', '_alt_v', '_shift_v')
# Condiciones de apertura, evaluadas en el HUD (campaign_sheets.opened). F2 cede ante
# F1 (Intro sobre una persona) y la recupera al cerrarla. 0.3.1: el panel de Pistas
# (Tab) puede abrirse sobre F1/F2 y F1 sobre el panel (Intro sobre una pista);
# aac_sg_top indica que el panel es lo último abierto (suggestions_panel.order_widget).
CHARACTER_RAW = campaign_sheets.spec('character').raw
CHARACTER_OPENED = campaign_sheets.opened(campaign_sheets.spec('character'))
REALM_OPENED = campaign_sheets.opened(campaign_sheets.spec('realm'))
SUGGESTIONS_OPENED = campaign_sheets.opened(campaign_sheets.spec('suggestions'))
TOGGLED_STATE = "Select_CString({}, 'Desplegado', 'Plegado')"


# 0.6.3: algo encima del menú de pausa: una ventana hija con pause_submenu (guardar, cargar, configuración) o la
# confirmación de salir (latido propio).
PAUSE_UNDER = "Or(GetVariableSystem.Exists('pause_submenu'), GetVariableSystem.HasValue('aac_px_open', 'yes'))"


def sheet_options(spec: SheetSpec) -> dict[str, object]:
    """Argumentos del Sheet que salen del registro."""
    return dict(prefix=spec.prefix, focus=spec.focus, window=spec.window, protocol=spec.protocol, outbox=spec.outbox,
                opened=campaign_sheets.opened(spec), peers=campaign_sheets.peers(spec), yields=spec.yields,
                pause=spec.layer == 'pause', submenu=spec.submenu)


@dataclass(frozen=True)
class Act:
    """Acción nativa de Intro o de Ctrl+Intro sobre un elemento (0.3.6).

    Con la condición nativa cumplida ejecuta la acción; si no, anuncia el motivo
    (sin motivo no hace nada). Con «said» anuncia ese texto, evaluado al pulsar
    (antes de la acción: p. ej. «Activada: Patrullar»); sin él se relee el elemento.
    Decisión del jugador (11 de octubre de 2026): Intro es de la hoja (elegir,
    desplegar) y lo irreversible (nombrar, asignar, despedir) va con Ctrl+Intro.
    """
    action: str
    enabled: str = YES
    reason: str = "''"
    said: str = "''"
    # Sin «said», la acción relee el elemento; las que abren otra ventana (que se anuncia
    # ella sola) no lo releen (run 8311c665: «Nombrar. Nombrar: Médico personal»).
    reread: bool = True
    # 0.4.1: onclick nativos que siguen a la acción, en el mismo orden que el control original
    # (la opción «Usar anzuelo» de declarar guerra también llama a ToggleHookCheckbox).
    then: tuple[str, ...] = ()


@dataclass(frozen=True)
class RowAction:
    """Acción fija que aparece como hijo de una fila desplegada, antes de los hijos del modelo.

    p. ej. «Ficha de Ragnar» o «Cambiar consejero» bajo un puesto del Consejo.
    Se evalúa en el contexto del padre.
    """
    key: str
    text: str
    intro: Act | None = None
    ctrl: tuple[Act, ...] = ()
    person: str | None = None   # Intro abre la ficha F1 de este Character
    visible: str = YES
    detail: str = "''"
    lazy: bool = False  # evita evaluar el texto de un hijo opcional sin su objeto (p. ej. elector sin candidato)


@dataclass(frozen=True)
class Variant:
    """Hijo de una lista anidada según su tipo (0.3.7: historia, situación o lucha).

    Cada variante tiene su productor y su Intro, visibles solo con su condición:
    Select_CString no cortocircuita y leer el nombre de un tipo que no es daría
    errores de script en cada pulso.
    """
    condition: str
    text: str
    detail: str = "''"
    action: 'str | Act | None' = None
    # 0.6.5: Intro abre la ficha del Character del contexto (cortesanos en tres líneas).
    person: bool = False


@dataclass(frozen=True)
class FromModel:
    """0.7.9: datacontext de un elemento de un modelo por índice (`datacontext_from_model`, como los marcadores de nivel
    de legitimidad de hud.gui). El índice debe estar siempre dentro del modelo."""
    datamodel: str
    index: str

    def bind(self) -> str:
        return f'datacontext_from_model = {{ datamodel = "[{self.datamodel}]" index = "[{self.index}]" }}'


def bind_context(expression: 'str | FromModel') -> str:
    return expression.bind() if isinstance(expression, FromModel) else f'datacontext = "[{expression}]"'


@dataclass(frozen=True)
class Scalar:
    key: str
    text: str
    available: str = YES
    detail: str = "''"
    person: str | None = None   # Character que abre Intro (DefaultOnCharacterClick)
    # 0.5.7: onclick que siguen a la apertura de la ficha (como Rows.person_then): una hoja de la capa de diálogos,
    # sobre F1, conserva el foco si su ventana sigue abierta (casa y dinastía cierran su ventana).
    person_then: tuple[str, ...] = ()
    # Intro: acción nativa (p. ej. desplegar las tareas de un puesto). 0.6.11: varias Act, la primera habilitada actúa
    # (contrato de vasallaje feudal o administrativo); sin ninguna, el motivo de la primera.
    action: 'str | Act | tuple[Act, ...] | None' = None
    notice: str | None = None   # aviso tras Intro ("'activate'"); sin él se relee el dato
    ctrl: tuple[Act, ...] = ()  # Ctrl+Intro (0.3.6)
    # 0.5.2 (crash al abrir la construcción de un edificio): los widgets de una hoja corren su ciclo una vez al crearse,
    # aunque no sean visibles, y evalúan su texto con Select_CString (no cortocircuita). Un dato que depende de un objeto
    # que solo existe en cierto estado (la obra en curso, el coste de prestigio, el edificio siguiente) se evaluaba con ese
    # objeto nulo. Con «lazy» sus widgets cuelgan de un contenedor visible solo con la disponibilidad: se crean cuando
    # el dato existe.
    lazy: bool = False
    # 0.5.2 (crash al pulsar Intro sobre el edificio principal): una acción llamada sobre el resultado temporal de una
    # función (HoldingView.GetGUIHoldingBuilding.OnClick) cerró el juego; la ventana nativa la llama dentro de un
    # datacontext con el nombre del tipo (GUIBuildingItem.OnClick). Con «context» (una expresión o varias, de fuera a dentro)
    # todos los widgets del dato cuelgan de esos datacontext y su texto, detalle y acciones usan los nombres de tipo.
    # La disponibilidad se sigue evaluando fuera, con la expresión completa. 0.7.9: un FromModel toma un elemento de un modelo.
    context: 'str | FromModel | tuple[str | FromModel, ...] | None' = None


@dataclass(frozen=True)
class Rows:
    key: str
    datamodel: str
    text: str
    detail: str = "''"
    # datacontext de la fila (Character en listas de selección). 0.5.8: varios, de fuera a dentro como los de la ventana
    # nativa (una relación entre casas tiene DynastyHouse y HouseRelation), todos en el mismo widget.
    context: 'str | tuple[str, ...] | None' = None
    person: bool = False
    action: str | Act | None = None  # onclick de Intro sobre la fila (acción nativa)
    available: str = YES        # la lista solo existe con esta condición (p. ej. desplegada)
    ctrl: tuple[Act, ...] = ()  # Ctrl+Intro (0.3.6)
    # 0.5: onclick que siguen a la apertura de la ficha con Intro (p. ej. cerrar la ventana que la contenía,
    # si su hoja está por encima de F1 y se quedaría con el foco). Mayús+Intro (menú) no los ejecuta.
    person_then: tuple[str, ...] = ()
    # 0.5.13: condición, en el contexto de la fila, para que Intro y Mayús+Intro abran la ficha (filas de un modelo
    # mixto como la diplomacia, donde solo parte de los elementos tiene un personaje).
    person_when: str = YES
    # 0.5.2: texto, detalle e Intro según la fila (como Variant en NestedRows): cada variante tiene su propio
    # productor, visible solo con su condición. Una fila cuyo dato solo existe en un estado (el nombre de
    # un edificio en una casilla ocupada) no puede evaluarlo en otro: Select_CString no cortocircuita.
    variants: tuple[Variant, ...] = ()
    # Con variantes: el productor de cada una cuelga de un contenedor visible solo con su condición (ver Scalar.lazy):
    # un dato que solo existe en una variante (el coste de prestigio de un edificio) no se evalúa en las demás.
    lazy: bool = False
    # Alt+V abre la ficha sin ejecutar la selección de Intro; callbacks posteriores opcionales.
    inspect: tuple[str, ...] | None = None


class Custom:
    """Segmento con navegación propia (p. ej. listas anidadas).

    Debe tener `key` y devolver sus expresiones de presencia, primera y última
    entrada y sus widgets (botones y productores dentro de su categoría).
    """
    key: str
    uses_toggle = False         # Intro despliega o pliega: el motor limpia <prefijo>toggled al moverse

    def present(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def first_entry(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def last_entry(self, sheet: 'Sheet') -> str:
        raise NotImplementedError

    def widgets(self, sheet: 'Sheet', session: str) -> str:
        raise NotImplementedError

    def variables(self, sheet: 'Sheet') -> tuple[str, ...]:
        return ()


class NestedRows(Custom):
    """Lista de dos niveles recorrida en línea: padre, sus hijos y el padre siguiente.

    Generaliza el Dominio de F2 y las Pistas para F3–F8. El cursor es
    «clave/i» (padre) o «clave/i/j» (hijo). Solo el padre enfocado
    (<prefijo><clave>_g) muestra sus hijos, así cada hijo conoce a su padre sin
    leerlo. Los movimientos dejan marcas que resuelve en el pulso siguiente el
    widget que tiene los datos: «/f» hacia delante y «/b» hacia atrás (saltan los
    elementos ocultos; «/b» en un padre desplegado lleva a su último hijo) y
    «/next» tras el último hijo. <prefijo><clave>_from guarda la fila de origen:
    si no queda nada visible se pasa al segmento vecino o se vuelve a ella.

    Todas las expresiones de los hijos se evalúan en su contexto, con el del
    padre accesible (como CountyGroup dentro de HoldingItem en F2). Con
    elementos ocultos conviene numbered=False: «N de M» contaría los ocultos.
    0.3.7: sin hijos (children=None) sirve de lista de un nivel con filas ocultas
    (opciones de una interacción, OptionItem.IsShown).
    """

    def __init__(self, key: str, model: str, text: str, children: str | None, child_text: str = "''", *, detail: str = "''",
                 child_detail: str = "''", context: str | tuple[str, ...] | None = None, child_context: str | None = None,
                 visible: str | None = None, child_visible: str | None = None, expanded: str | None = None,
                 toggle: str | None = None, toggled_text: str | None = None, action: str | Act | None = None,
                 child_action: str | Act | None = None, person: bool = False, child_person: bool = False,
                 notice: str | None = None, numbered: bool = True, actions: tuple[RowAction, ...] = (),
                 ctrl: tuple[Act, ...] = (), child_ctrl: tuple[Act, ...] = (),
                 child_variants: tuple[Variant, ...] = (), available: str = YES,
                 inspect: tuple[str, ...] | None = None, unfolded: 'str | Callable[[Sheet], str]' = '',
                 current: tuple[str, str] | None = None, lazy: bool = False, child_lazy: bool = False) -> None:
        if '/' in key or ':' in key:
            raise ValueError('Clave de lista con separadores.')
        if sum(map(bool, (toggle, action, person))) > 1 or (child_action and child_person):
            raise ValueError('Intro tendría dos acciones sobre la misma fila.')
        if any(a.intro and a.person for a in actions) or len({a.key for a in actions}) != len(actions):
            raise ValueError('Acciones de fila repetidas o con dos acciones de Intro.')
        if actions and not children:
            raise ValueError('Acciones de fila sin lista de hijos.')
        self.key, self.model, self.text, self.children, self.child_text = key, model, text, children, child_text
        self.detail, self.child_detail = detail, child_detail
        self.context, self.child_context = context, child_context
        self.visible, self.child_visible = visible, child_visible
        self.expanded, self.toggle, self.action, self.child_action = expanded, toggle, action, child_action
        self.person, self.child_person, self.notice, self.numbered = person, child_person, notice, numbered
        self.actions, self.ctrl, self.child_ctrl = actions, ctrl, child_ctrl
        self.child_variants = child_variants
        # 0.3.7: la lista entera solo existe con esta condición (opciones del matrimonio sin pareja).
        self.available = available
        # 0.5.12: Alt+V sobre el padre y sobre cada hijo (candidatos de matrimonio en tres filas).
        self.inspect = inspect
        # 0.5.12: widgets extra dentro del padre desplegado (los lectores de listas que solo existen con el padre enfocado).
        self.unfolded = unfolded
        if child_variants and (child_action or child_person or child_text != "''"):
            raise ValueError('Variantes de hijo junto a un hijo único.')
        # 0.6.10: valor actual de la lista como parte del texto del padre («Cultura: francesa»). (condición, texto) se
        # evalúan en el contexto de cada hijo: un espejo oculto copia el texto del hijo que cumple la condición a una
        # variable, y el padre la lee sin recorrer sus hijos. Así los filtros se recorren en una fila cada uno.
        self.current = current
        # 0.6.14: con filas ocultas (visible), el texto, las acciones y el productor del padre cuelgan de un contenedor
        # visible solo con su condición: su ciclo corre una vez al crearse aunque no se vea y evaluaría el texto de
        # todos los elementos del modelo, también de los que no existen para este jugador (grupos de leyes no
        # disponibles). La navegación y los resolutores de marcas quedan fuera, para saltar las filas ocultas.
        self.lazy = lazy
        # 0.6.15: lo mismo para las variantes de hijo: el productor de cada una cuelga de un contenedor visible solo con su
        # condición, así una línea que lee un dato que no existe en todos los hijos (la lealtad del título de un súbdito,
        # la directiva de quien no es vasallo) no lo evalúa en los demás (Rows.lazy hace lo mismo con sus variantes).
        self.child_lazy = child_lazy
        self.toggled_text = toggled_text or (None if current else TOGGLED_STATE.format(expanded or YES))
        self.uses_toggle = toggle is not None

    @property
    def acts(self) -> tuple[Act, ...]:
        """Acciones con condición nativa: anuncian su «said» o su motivo."""
        found = [a for a in (self.action, self.child_action, *(v.action for v in self.child_variants)) if isinstance(a, Act)]
        found += [*self.ctrl, *self.child_ctrl]
        for row in self.actions:
            found += ([row.intro] if row.intro else []) + list(row.ctrl)
        return tuple(found)

    def present(self, sheet: 'Sheet') -> str:
        return has_items(self.model) if self.available == YES else f'And({self.available}, {has_items(self.model)})'

    def first_entry(self, sheet: 'Sheet') -> str:
        return q(self.key + '/first')

    def last_entry(self, sheet: 'Sheet') -> str:
        return q(self.key + '/last')

    def variables(self, sheet: 'Sheet') -> tuple[str, ...]:
        mirror = (sheet.v(self.key + '_cur'),) if self.current else ()
        return (sheet.v(self.key + '_g'), sheet.v('nest_from'), *mirror)

    def widgets(self, s: 'Sheet', session: str) -> str:
        key, quiet = self.key, s.quiet()
        # Run dd93601f (0.3.6): la fila de origen es común a todas las listas anidadas de la
        # hoja. Si se pasa a otra lista sin nada visible (grupos de puestos ocultos del
        # Consejo), se vuelve a la fila de partida y no a «Ninguno». Entrar desde otra lista
        # usa las marcas «/firstk» y «/lastk», que conservan el origen.
        cursor, g, origin = s.v('cursor'), s.v(key + '_g'), s.v('nest_from')
        category = s.category_of(key)
        shown_list = f'And({s.live}, {s.cat_is(category)})'
        if self.available != YES:
            shown_list = f'And({shown_list}, {self.available})'
        empty = q('empty:' + category.key)
        no_origin = f"EqualTo_string({get(origin)}, '')"
        fallback = f'Select_CString({no_origin}, {empty}, {get(origin)})'
        index = category.segments.index(self)

        def entry(segment, last: bool) -> str:
            if isinstance(segment, NestedRows):
                return q(segment.key + ('/lastk' if last else '/firstk'))
            return s.last_entry(segment) if last else s.first_entry(segment)
        onward = chain([(s.present(x), entry(x, False)) for x in category.segments[index + 1:]], fallback)
        backward = chain([(s.present(x), entry(x, True)) for x in reversed(category.segments[:index])], fallback)
        kind = 'row' if self.numbered else 'scalar'

        def nav(focused: str) -> str:
            return f'And({focused}, {PLAIN})'

        def intro(name: str, focused: str, action: 'str | Act | None', person: 'bool | str', toggle: str | None = None) -> str:
            if person:
                return s.open_button(name, focused, 'Character' if person is True else person)
            if toggle:
                # Run dd93601f: tras Mayús+V, Intro releía el detalle en vez de «Desplegado».
                return s.action_button(name, focused, toggle, set_value(s.v('sig'), "''", 'onclick') + '\n' +
                                       set_value(s.v('detail'), "''", 'onclick') + '\n' +
                                       set_value(s.v('toggled'), "'yes'", 'onclick'))
            if isinstance(action, Act):
                return s.act_buttons(name, focused, (action,))
            if action:
                # Tras Intro se relee la fila, no el tooltip de un Mayús+V anterior (run 71ff5cda).
                after = set_value(s.v('sig'), "''", 'onclick') + '\n' + set_value(s.v('detail'), "''", 'onclick')
                if self.notice:
                    after += '\n' + set_value(s.v('notice'), self.notice, 'onclick')
                return s.action_button(name, focused, action, after)
            return ''

        def ordinal(model: str) -> tuple[str, str]:
            # Sin numerar (elementos ocultos) se publica como dato: sin ordinal de fila.
            return (INDEX, size(model)) if self.numbered else ("'(int32)-1'", "'(int32)0'")

        def marked(base: str, n: int, mark: str) -> str:
            return join([base, q(f'/a{n}/{mark}')])

        # --- padre (INDEX es el padre) ---
        i = num(INDEX)
        here = join([q(key + '/'), i])
        # 0.3.6: con acciones fijas (RowAction) la fila desplegada muestra primero sus
        # acciones visibles («/aK») y después los hijos del modelo.
        has_children = has_items(self.children) if self.children else f'Not({YES})'
        content = has_children
        if self.actions:
            content = f'Or({any_of([a.visible for a in self.actions])}, {content})'
        shown = content if self.expanded is None else f'And({self.expanded}, {content})'
        visible = self.visible or YES
        focused = f'And({s.live}, {s.cursor_is(here)})'
        following = join([q(key + '/'), f"IntToString(Add_int32({INDEX}, {ONE}))", q('/f')])
        previous = join([q(key + '/'), f"IntToString(Subtract_int32({INDEX}, {ONE}))", q('/b')])
        first_row = f'GreaterThan_int32({INDEX}, {ZERO})'
        last_child = (join([here, q('/'), f'IntToString(Subtract_int32({size(self.children)}, {ONE}))', q('/b')])
                      if self.children else here)
        first_inside = f"Concatenate({here}, '/0/f')"
        if self.actions:
            first_inside = marked(here, 0, 'f')
            last_child = f'Select_CString({has_children}, {last_child}, {marked(here, len(self.actions) - 1, "b")})'
        base, toggled_text, mirror = self.text, self.toggled_text, ''
        if self.current:
            condition, value = self.current
            var = s.v(key + '_cur')
            base = join([self.text, "': '", f"Select_CString(EqualTo_string({get(var)}, ''), 'sin valor', {get(var)})"])
            toggled_text = join([base, "'. '", f"Select_CString({self.expanded or YES}, 'Opciones desplegadas', 'Plegado')"])
            # El espejo cuelga del padre (siempre creado con la hoja), no de «unfolded»: el valor debe estar al enfocarlo.
            mirror = f'''widget = {{ name = {s.p}{key}_mirror size = {{ 1 1 }} alwaystransparent = yes
                datamodel = "[{self.children}]"
                item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                    state = {{ name = {s.p}{key}_mir trigger_on_create = yes trigger_when = "[{condition}]" duration = 0.01
                        {set_value(var, f"Select_CString({condition}, {value}, {get(var)})")}
                    }}
                }} }}
            }}'''
        text = f'Select_CString({s.has("toggled", "yes")}, {toggled_text}, {base})' if self.toggle else base
        parent = mirror + (
            s.button(f'{s.p}{key}_up', '_up', nav(focused),
                     [(origin, here), (cursor, f'Select_CString({first_row}, {previous}, {s.before(self, here)})'), *quiet]) +
            s.button(f'{s.p}{key}_down', '_down', nav(focused),
                     [(origin, here), (g, i), (cursor, f"Select_CString({shown}, {first_inside}, "
                                                       f"Select_CString({more(self.model)}, {following}, {s.after(self, here)}))"),
                      *quiet]) +
            resolver(s, f'{s.p}{key}_forward', f"Concatenate({here}, '/f')", [
                (cursor, f'Select_CString({visible}, {here}, Select_CString({more(self.model)}, {following}, {onward}))')]) +
            resolver(s, f'{s.p}{key}_back', f"Concatenate({here}, '/b')", [
                (g, f'Select_CString({visible}, {i}, {get(g)})'),
                (cursor, f'Select_CString({visible}, Select_CString({shown}, {last_child}, {here}), '
                         f'Select_CString({first_row}, {previous}, {backward}))')]) +
            resolver(s, f'{s.p}{key}_next', f"Concatenate({here}, '/next')", [
                (cursor, f'Select_CString({more(self.model)}, {following}, {onward})')]) +
            self._gated(s, key, visible, (
                intro(f'{s.p}{key}_open', focused, self.action, self.person, self.toggle) +
                s.ctrl_buttons(f'{s.p}{key}_ctrl', focused, self.ctrl) +
                (s.inspect_widgets(f'{s.p}{key}_inspect', focused, self.inspect) if self.inspect is not None else '') +
                s.publisher(session, f'{s.p}{key}_publish', focused, kind, text, self.detail, *ordinal(self.model)))))

        if category.edges:
            parent += s.edge_buttons(f'{s.p}{key}', nav(focused), category, [(origin, "''")])

        # --- acciones fijas del padre desplegado (INDEX sigue siendo el padre) ---
        fixed = ''
        for n, row in enumerate(self.actions):
            mark = join([here, q(f'/a{n}')])
            afocused = f'And({s.live}, {s.cursor_is(mark)})'
            down = (marked(here, n + 1, 'f') if n + 1 < len(self.actions) else
                    f"Select_CString({has_children}, Concatenate({here}, '/0/f'), Concatenate({here}, '/next'))")
            up = marked(here, n - 1, 'b') if n else here
            publication = s.publisher(session, f'{s.p}{key}_a{n}_publish', f'And({afocused}, {row.visible})',
                                      'scalar', row.text, row.detail)
            if row.lazy and row.visible != YES:
                publication = f'''widget = {{ name = {s.p}{key}_a{n}_lazy size = {{ 1 1 }} alwaystransparent = yes
                    visible = "[{row.visible}]"
                    {publication}
                }}'''
            fixed += (
                s.button(f'{s.p}{key}_a{n}_up', '_up', nav(afocused), [(origin, mark), (cursor, up), *quiet]) +
                s.button(f'{s.p}{key}_a{n}_down', '_down', nav(afocused), [(origin, mark), (cursor, down), *quiet]) +
                resolver(s, f'{s.p}{key}_a{n}_forward', f"Concatenate({mark}, '/f')", [
                    (cursor, f'Select_CString({row.visible}, {mark}, {down})')]) +
                resolver(s, f'{s.p}{key}_a{n}_back', f"Concatenate({mark}, '/b')", [
                    (cursor, f'Select_CString({row.visible}, {mark}, {up})')]) +
                intro(f'{s.p}{key}_a{n}_open', afocused, row.intro, row.person or False) +
                s.ctrl_buttons(f'{s.p}{key}_a{n}_ctrl', afocused, row.ctrl) +
                publication)
            if row.visible != YES:
                # Run 7cfbfa4b (0.3.7): tras despedir al médico, «Despedir a» siguió enfocado sin
                # titular y se leyó «Despedir a.». Una acción que deja de verse pasa a la siguiente.
                # 0.4.1: el ciclo corre una vez al crearse aunque no sea visible (resolver).
                skipping = f'And({afocused}, Not({row.visible}))'
                skip = set_value(cursor, f"Select_CString({skipping}, {join([mark, q('/f')])}, {get(cursor)})")
                fixed += f'''widget = {{ name = {s.p}{key}_a{n}_skip size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{skipping}]"
        {tick(f'{s.p}{key}_a{n}_skip', skip)}
    }}'''

        # --- hijo (INDEX es el hijo; <clave>_g es su padre) ---
        if not self.children:
            return self._roots(s, key, origin, cursor, empty, onward, backward) + f'''widget = {{ name = {s.p}{key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{shown_list}]"
        datamodel = "[{self.model}]"
        item = {{ widget = {{ name = {s.p}{key}_item size = {{ 1 1 }} alwaystransparent = yes
            {self._bound(parent)}
        }} }}
    }}'''
        base = join([q(key + '/'), get(g)])
        child = join([base, q('/'), num(INDEX)])
        child_visible = self.child_visible or YES
        cfocused = f'And({s.live}, {s.cursor_is(child)})'
        child_next = join([base, q('/'), f"IntToString(Add_int32({INDEX}, {ONE}))", q('/f')])
        child_previous = join([base, q('/'), f"IntToString(Subtract_int32({INDEX}, {ONE}))", q('/b')])
        after_children = f"Concatenate({base}, '/next')"
        above = base if not self.actions else marked(base, len(self.actions) - 1, 'b')
        children = (
            s.button(f'{s.p}{key}_child_up', '_up', nav(cfocused),
                     [(origin, child), (cursor, f'Select_CString({first_row}, {child_previous}, {above})'), *quiet]) +
            s.button(f'{s.p}{key}_child_down', '_down', nav(cfocused),
                     [(origin, child), (cursor, f'Select_CString({more(self.children)}, {child_next}, {after_children})'), *quiet]) +
            resolver(s, f'{s.p}{key}_child_forward', f"Concatenate({child}, '/f')", [
                (cursor, f'Select_CString({child_visible}, {child}, Select_CString({more(self.children)}, {child_next}, {after_children}))')]) +
            resolver(s, f'{s.p}{key}_child_back', f"Concatenate({child}, '/b')", [
                (cursor, f'Select_CString({child_visible}, {child}, Select_CString({first_row}, {child_previous}, {above}))')]) +
            '')
        if self.child_variants:
            children += s.ctrl_buttons(f'{s.p}{key}_child_ctrl', cfocused, self.child_ctrl)
            for n, variant in enumerate(self.child_variants):
                vfocused = f'And({cfocused}, {variant.condition})'
                part = s.publisher(session, f'{s.p}{key}_child{n}_publish', vfocused, kind, variant.text,
                                   variant.detail, *ordinal(self.children))
                if self.child_lazy:
                    part = f'''widget = {{ name = {s.p}{key}_child{n}_lazy size = {{ 1 1 }} alwaystransparent = yes
                visible = "[{variant.condition}]"
                {part}
            }}'''
                children += intro(f'{s.p}{key}_child{n}_open', vfocused, variant.action, variant.person) + part
        else:
            children += (intro(f'{s.p}{key}_child_open', cfocused, self.child_action, self.child_person) +
                         s.ctrl_buttons(f'{s.p}{key}_child_ctrl', cfocused, self.child_ctrl) +
                         s.publisher(session, f'{s.p}{key}_child_publish', cfocused, kind, self.child_text, self.child_detail,
                                     *ordinal(self.children)))
        if category.edges:
            # Dentro de las opciones, Inicio y Fin saltan a la primera y a la última, no al borde de la categoría.
            last = join([base, q('/'), f'IntToString(Subtract_int32({size(self.children)}, {ONE}))', q('/b')])
            children += (s.button(f'{s.p}{key}_child_home', '_home', nav(cfocused),
                                  [(origin, child), (cursor, f"Concatenate({base}, '/0/f')"), *quiet]) +
                         s.button(f'{s.p}{key}_child_end', '_end', nav(cfocused), [(origin, child), (cursor, last), *quiet]))
        if self.inspect is not None:
            children += s.inspect_widgets(f'{s.p}{key}_child_inspect', cfocused, self.inspect)
        if self.child_context:
            children = f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[{self.child_context}]"
                {children}
            }}'''
        extra = self.unfolded(s) if callable(self.unfolded) else self.unfolded
        # La poda va en un widget propio, sin datamodel: así INDEX es el del padre.
        parent += f'''widget = {{ name = {s.p}{key}_unfolded size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And(EqualTo_string({get(g)}, {i}), {shown})]"
            {fixed}{extra}widget = {{ name = {s.p}{key}_children size = {{ 1 1 }} alwaystransparent = yes
                datamodel = "[{self.children}]"
                item = {{ widget = {{ name = {s.p}{key}_child size = {{ 1 1 }} alwaystransparent = yes
                    {children}
                }} }}
            }}
        }}'''
        return self._roots(s, key, origin, cursor, empty, onward, backward) + f'''widget = {{ name = {s.p}{key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{shown_list}]"
        datamodel = "[{self.model}]"
        item = {{ widget = {{ name = {s.p}{key}_item size = {{ 1 1 }} alwaystransparent = yes
            {self._bound(parent)}
        }} }}
    }}'''

    def _gated(self, s: 'Sheet', key: str, visible: str, content: str) -> str:
        if not self.lazy or visible == YES:
            return content
        return f'''widget = {{ name = {s.p}{key}_lazy size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{visible}]"
            {content}
        }}'''

    def _bound(self, parent: str) -> str:
        if not self.context:
            return parent
        contexts = (self.context,) if isinstance(self.context, str) else self.context
        bound = ' '.join(f'datacontext = "[{c}]"' for c in contexts)
        return f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes {bound}
            {parent}
        }}'''

    def _roots(self, s: 'Sheet', key: str, origin: str, cursor: str, empty: str, onward: str, backward: str) -> str:
        last = join([q(key + '/'), f'IntToString(Subtract_int32({size(self.model)}, {ONE}))', q('/b')])
        return (
            resolver(s, f'{s.p}{key}_first', q(key + '/first'), [
                (origin, "''"), (cursor, f"Select_CString({has_items(self.model)}, {q(key + '/0/f')}, {s.after(self, empty)})")]) +
            resolver(s, f'{s.p}{key}_last', q(key + '/last'), [
                (origin, "''"), (cursor, f"Select_CString({has_items(self.model)}, {last}, {s.before(self, empty)})")]) +
            resolver(s, f'{s.p}{key}_firstk', q(key + '/firstk'), [
                (cursor, f"Select_CString({has_items(self.model)}, {q(key + '/0/f')}, {onward})")]) +
            resolver(s, f'{s.p}{key}_lastk', q(key + '/lastk'), [
                (cursor, f"Select_CString({has_items(self.model)}, {last}, {backward})")]))


@dataclass(frozen=True)
class NativeKey:
    """Tecla de un control nativo de la ventana que la hoja deja actuar y anuncia.

    Decisión del jugador (10 de octubre de 2026): las teclas peligrosas del juego
    (Intro que levanta todos los ejércitos en F3, Alt+1…3 de la Prisión en F5,
    Intro que toma la decisión en su detalle) se anuncian, no se ceden. El
    control se reconoce por su onclick nativo; el mod añade antes un aviso.
    0.3.5: mientras otra hoja o un evento tienen el foco, el control se
    deshabilita con enabled (su Intro sería de la otra hoja; run 2b0c6604: el
    botón primario nativo ganó el Intro al panel).
    """
    key: str            # identidad corta del aviso
    shortcut: str       # nombre nativo del atajo ('confirm', 'sub_tab_3')
    onclick: str        # onclick nativo que identifica el control ('[PlayerRaiseAllRegiments]')
    label: str          # expresión anunciada, evaluada en el contexto del control al pulsarlo


Segment = Scalar | Rows | Custom


@dataclass(frozen=True)
class Category:
    key: str
    label: str                  # expresión evaluada en la raíz
    segments: tuple[Segment, ...]
    available: str = YES
    empty: str = "'Ninguno.'"
    tab: str | None = None
    # 0.6.10: Inicio y Fin saltan al primer y último elemento de la categoría (dentro de las opciones desplegadas de un
    # filtro, a la primera y la última opción). «reset» = (datacontext de la lista, acción): X la ejecuta con la categoría
    # visible. Las teclas nativas de Inicio y X se ceden con campaign_sheets.filter_keys_gate.
    edges: bool = False
    reset: tuple[str, Act] | None = None


@dataclass(frozen=True)
class Tab:
    key: str
    shown: str                  # condición nativa de pestaña visible
    label: str                  # expresión de la etiqueta anunciada


def pending(tab: Tab) -> Category:
    """Categoría de una pestaña aún sin leer: se anuncia «Lectura pendiente» (primera entrega de F2)."""
    return Category(tab.key + '_pending', tab.label, (), empty="'Lectura pendiente.'", tab=tab.key)


def resolver(s: 'Sheet', name: str, marker: str, changes: list[tuple[str, str]]) -> str:
    """Resuelve una marca del cursor en el siguiente pulso, en el widget que tiene los datos.

    Runs e1ac1d96, 1db2f766 y ba389d0a (0.4.1): la primera apertura de declarar guerra leía el
    encabezado y no respondía a ninguna tecla; el cursor quedaba en «options/0/b». Los widgets de
    la hoja se crean la primera vez que su raíz se hace visible y su ciclo corre una vez al
    crearse aunque no sean visibles: el resolutor de «options/last» escribía el cursor sin
    cumplirse su condición, y la lista de opciones (oculta sin casus belli) nunca resolvía la
    marca. Cada resolutor comprueba ahora su propia condición antes de escribir.
    """
    condition = f'And({s.live}, {s.cursor_is(marker)})'
    statements = (set_value(s.v('resolve'), f"Select_CString({condition}, 'yes', '')") + '\n' +
                  s.guarded(changes, s.v('resolve')))
    return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{condition}]"
        {tick(name, statements)}
    }}'''


class Sheet:
    """Generador de una hoja; las subclases añaden atajos propios en extra_keys."""

    # El aviso de ventana nativa va dentro de la hoja; el panel lo coloca él mismo.
    NATIVE_IN_WINDOW = True

    def __init__(self, *, prefix: str, root: str, focus: str, window: str, protocol: str, outbox: str,
                 root_widget: str, identity: str, opened: str, categories: tuple[Category, ...],
                 tabs: tuple[Tab, ...], fixed_count: int, notices: tuple[str, ...],
                 peers: tuple[tuple[str, str], ...] = (), yields: bool = False,
                 native_keys: tuple[NativeKey, ...] = (), shared_keys: tuple[str, ...] = (),
                 foreign_roots: tuple[str, ...] = (), valid: str | None = None,
                 confirm: tuple[Act, ...] = (), ceded: tuple[str | tuple[str, str, str], ...] = (),
                 jumps: tuple[tuple[str, ...], ...] = (), confirm_ready: tuple[str, str] | None = None,
                 menu: str | None = None, pause: bool = False, submenu: str | None = None,
                 typing: str | None = None, section_edges: bool = False) -> None:
        # 0.6.18: Ctrl+Inicio y Ctrl+Fin saltan al primer y último elemento de la categoría actual (F1, cultura, fe…).
        self.section_edges = section_edges
        self.yields = yields            # cede ante ventanas nativas sin lectura (campaign_sheets)
        # 0.3.8: Mayús+Intro abre el menú de interacciones de la persona enfocada; fuera de una
        # persona, el de este personaje (F1: el mostrado). Decisión del jugador del 12 de octubre.
        self.menu = menu
        self.native_keys = native_keys  # teclas nativas que se dejan actuar y se anuncian
        # 0.3.6: Ctrl+Intro de la hoja con cualquier elemento enfocado (p. ej. «Nombrar» en el
        # nombramiento de un puesto) y onclick de los controles nativos que pierden su tecla
        # mientras la hoja tiene el foco (su Intro es de la hoja: elegir un candidato).
        self.confirm = confirm
        self.ceded = ceded
        # 0.3.7: (expresión vigilada, destino del cursor). Si la ventana cambia de estado sin
        # que la hoja se mueva (elegir un candidato oculta la lista; Ctrl+3 muestra los efectos
        # al rechazar), el ciclo de 0,2 s lleva el cursor al destino y lo lee.
        # 0.4.1 (run ba389d0a): un tercer elemento opcional es la categoría del destino (expresión);
        # el salto cambia también de categoría y la anuncia (Ctrl+1 en Ver guerra abre las
        # condiciones de paz).
        self.jumps = jumps
        # 0.3.7 (run 7cfbfa4b): (condición, aviso). Los receptores de Ctrl+Intro solo existen con
        # la condición: su enabled se evalúa en cada fotograma y CanSend del matrimonio sin pareja
        # elegida llenó error.log (24 028 errores de marry_off_interaction:is_valid).
        self.confirm_ready = confirm_ready
        self.shared_keys = shared_keys  # atajos nativos que la hoja complementa (Retroceso de F1)
        # Raíces del mismo archivo que son otra ventana (p. ej. la ubicación de una tarea
        # del Consejo, que se elige en el mapa): sus atajos no compiten con la hoja.
        self.foreign_roots = foreign_roots
        if not fixed_count and not tabs:
            raise ValueError('Una hoja sin categorías fijas necesita pestañas.')
        if native_keys and 'nativekey' not in notices:
            raise ValueError('Una hoja con teclas nativas anunciadas necesita el aviso nativekey.')
        if yields and 'native' not in notices:
            raise ValueError('Una hoja que cede ante ventanas nativas necesita el aviso native.')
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
        # 0.6.1: hoja del menú de pausa. El menú es modal y silencia a las demás hojas (todas llevan
        # Not(IsPauseMenuShown)), así que no usa el foco de campaña: «tener el foco» es que el menú esté
        # a la vista, y cede mientras haya una ventana encima (pause_submenu: cargar, guardar, configuración).
        # 0.6.2: las hojas de guardar y cargar (submenu) tienen el foco mientras su ventana hija esté encima.
        self.pause = pause
        self.submenu = submenu
        # 0.6.2: condición de «escribiendo en un campo»: Arriba/Abajo, Av/Re Pág, Alt+V y Mayús+V se apartan para que
        # las flechas y las letras (una V mayúscula) lleguen al campo y no a la hoja.
        self.typing = typing
        if pause:
            self.focus = opened if submenu else 'IsPauseMenuShown'
            self.live = (f'And({ACTIVE}, {self.focus})' if submenu else
                         f'And({ACTIVE}, And(IsPauseMenuShown, Not({PAUSE_UNDER})))')
        # Run 40fddfa9: CK3 falló al cerrar el detalle de una decisión con Escape. Con
        # «valid», ningún widget de la hoja evalúa la ventana cuando pierde sus datos.
        if valid:
            self.live = f'And({valid}, {self.live})'
        keys = [c.key for c in categories] + [s.key for c in categories for s in c.segments]
        if len(keys) != len(set(keys)) or any('/' in k or ':' in k for k in keys):
            raise ValueError('Claves de la hoja repetidas o con separadores.')
        tab_keys = {t.key for t in tabs}
        if any(c.tab is not None and c.tab not in tab_keys for c in categories) or \
                any(not any(c.tab == t for c in categories) for t in tab_keys):
            raise ValueError('Pestañas de la hoja sin categorías o desconocidas.')
        if self.announces and 'nativekey' not in notices:
            raise ValueError('Una hoja con acciones anunciadas necesita el aviso nativekey.')
        if confirm and any(getattr(s, 'ctrl', ()) or (isinstance(s, NestedRows) and (s.child_ctrl or any(a.ctrl for a in s.actions)))
                           for s in self.segments):
            raise ValueError('Ctrl+Intro de la hoja y de un elemento a la vez.')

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

    @property
    def segments(self) -> tuple[Segment, ...]:
        return tuple(s for c in self.categories for s in c.segments)

    @property
    def acts(self) -> tuple[Act, ...]:
        found = list(self.confirm) + [c.reset[1] for c in self.categories if c.reset]
        for s in self.segments:
            if isinstance(s, NestedRows):
                found += s.acts
            elif isinstance(s, (Scalar, Rows)):
                found += ([s.action] if isinstance(s.action, Act) else list(s.action) if isinstance(s.action, tuple) else [])
                found += list(s.ctrl)
                if isinstance(s, Rows):
                    found += [v.action for v in s.variants if isinstance(v.action, Act)]
        return tuple(found)

    @property
    def announces(self) -> bool:
        """La hoja anuncia acciones con su widget del HUD (aviso nativekey)."""
        return bool(self.native_keys or self.acts)

    @property
    def uses_toggle(self) -> bool:
        return any(isinstance(s, Custom) and s.uses_toggle for s in self.segments)

    def variables(self) -> tuple[str, ...]:
        names = tuple(self.v(n) for n in (
            'open', 'alive', 'missing', 'cursor', 'cat', 'cat_label', 'tab', 'tab_label', 'char', 'notice',
            'detail', 'sig', 'publish', 'allowed', 'claim', 'changed', 'tabbed', 'release', 'cat_next', 'blocked',
            'need', 'closing', 'open_now', 'resolve')) + (self.outbox,)
        names += tuple(dict.fromkeys(name for s in self.segments if isinstance(s, Custom) for name in s.variables(self)))
        if self.uses_toggle:
            names += (self.v('toggled'),)
        if self.yields and self.NATIVE_IN_WINDOW:
            names += (self.v('native'), self.v('native_go'))
        if self.announces:
            names += (self.v('said'), self.v('said_go'), self.v('said_hold'))
        if self.pause and not self.submenu:
            names += (self.v('sub'), self.v('back'))
        if self.menu:
            names += (self.v('person_at'),)
        if self.has_inspect():
            names += (self.v('inspect_at'),)
        names += tuple(self.v(f'jump{n}') for n in range(len(self.jumps)))
        names += tuple(self.v(f'jump{n}_go') for n in range(len(self.jumps)))
        return names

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
        present = f"GreaterThan_int32({self.size(segment)}, '(int32)0')"
        return present if segment.available == YES else f'And({segment.available}, {present})'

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
        clicksound = ""
        {statements} {extra}
    }}'''

    def category_last(self, category: Category) -> str:
        return chain([(self.present(x), self.last_entry(x)) for x in reversed(category.segments)], f"'empty:{category.key}'")

    def edge_buttons(self, name: str, enabled: str, category: Category, extra: list[tuple[str, str]] = ()) -> str:
        """Inicio y Fin: primer y último elemento de la categoría (0.6.10)."""
        moves = [*extra, *self.quiet()]
        return (self.button(f'{name}_home', '_home', enabled, [(self.v('cursor'), self.category_first(category)), *moves]) +
                self.button(f'{name}_end', '_end', enabled, [(self.v('cursor'), self.category_last(category)), *moves]))

    def category_keys(self) -> str:
        """Inicio, Fin y X (restablecer) de las categorías que los declaran."""
        result = ''
        for c in self.categories:
            if c.edges:
                enabled = f'And({self.keys_live}, And({PLAIN}, And({self.cat_is(c)}, {self._scalar_cursor()})))'
                result += self.edge_buttons(f'{self.p}{c.key}', enabled, c)
            if c.reset:
                model, act = c.reset
                after = '\n'.join((set_value(self.v('detail'), "''", 'onclick'),
                                   set_value(self.v('sig'), self.signature(), 'onclick'),
                                   set_value(self.v('said'), act.said, 'onclick')))
                result += f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[{model}]"
        button = {{ name = {self.p}{c.key}_reset size = {{ 1 1 }} alpha = 0
            shortcut = _x enabled = "[And({self.keys_live}, And({PLAIN}, And({self.cat_is(c)}, {act.enabled})))]"
            {after}
            onclick = "[{act.action}]"
        }}
    }}'''
        return result

    def quiet(self) -> list[tuple[str, str]]:
        """Cambios que acompañan a un movimiento del cursor dentro de la categoría."""
        result = [(self.v('notice'), "''"), (self.v('detail'), "''"), (self.v('sig'), "''")]
        # Cualquier movimiento o repetición vuelve a leer la fila completa tras desplegarla.
        return result + [(self.v('toggled'), "''")] if self.uses_toggle else result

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
                     "'|AAC_TEXT|'", text, "'|AAC_END|'"])

    def publisher(self, session: str, name: str, condition: str, kind: str, text: str, detail: str,
                  index: str = "'(int32)-1'", count: str = "'(int32)0'") -> str:
        """Productor del elemento enfocado; publica al cambiar cursor, generación o detalle."""
        detail_on = f"GetVariableSystem.HasValue('{self.v('detail')}', 'yes')"
        if detail != "''":
            # Run dd93601f (0.3.6): Select_CString no cortocircuita y el productor late cada
            # 0,05 s: el tooltip (efecto de una tarea sin consejero, coste de una tarea de la
            # corte) se evaluaba siempre y llenaba error.log de errores de script. El dato y su
            # detalle tienen ahora productores separados; el del detalle solo con Mayús+V.
            detail_name = name.removesuffix('_publish') + '_detail_publish' if name.endswith('_publish') else name + '_detail'
            shown = f"Select_CString(EqualTo_string({detail}, ''), 'Sin información adicional.', {detail})"
            return (self.producer(session, name, f'And({condition}, Not({detail_on}))', kind, text, index, count) +
                    self.producer(session, detail_name, f'And({condition}, {detail_on})', kind, shown, index, count))
        value = f"Select_CString({detail_on}, Select_CString(EqualTo_string({detail}, ''), 'Sin información adicional.', {detail}), {text})"
        return self.producer(session, name, condition, kind, value, index, count)

    def signature(self) -> str:
        """Firma del elemento publicado: generación, cursor y detalle."""
        return join([get('aac_generation'), "'/'", self.g('cursor'), "'/'", self.g('detail')])

    def producer(self, session: str, name: str, condition: str, kind: str, value: str, index: str, count: str) -> str:
        signature = self.signature()
        # Mismo límite que los eventos (r{1,4096}); el centinela se guarda una vez al tomar el foco.
        rollover = f"EqualTo_string({get('aac_revision')}, {self.g('rollover')})"
        publish = f"GetVariableSystem.HasValue('{self.v('publish')}', 'yes')"
        # 0.6.10 (run 513afd25): un aviso sin enviar en el buzón no se pisa; ver announcer.
        hold = f"Not(GetVariableSystem.HasValue('{self.v('said_hold')}', 'yes'))" if self.announces else YES
        statements = '\n'.join((
            set_value(self.v('publish'), f"Select_CString(And({condition}, And({hold}, Not(EqualTo_string({self.g('sig')}, {signature})))), 'yes', '')"),
            set_value('aac_generation', f"Select_CString(And({publish}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
            set_value('aac_revision', f"Select_CString({publish}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
            set_value(self.v('sig'), f"Select_CString({publish}, {signature}, {self.g('sig')})"),
            set_value(self.outbox, f"Select_CString({publish}, {self.wire(session, kind, index, count, value)}, {get(self.outbox)})"),
            set_value(self.v('notice'), f"Select_CString({publish}, '', {self.g('notice')})")))
        # 0.4.2 (run 34c20461): el productor solo publica cuando cambia la firma, pero latía cada 0,05 s
        # mientras su elemento estaba enfocado y Select_CString evaluaba el texto en cada pulso. Con
        # Mayús+V sobre «Llamar a la guerra» (tooltip con una clave rota del juego) error.log recibió
        # 27 líneas por segundo hasta mover el cursor. Ahora el productor solo se ve con una
        # publicación pendiente: publica y se oculta; un cambio de firma lo vuelve a mostrar (_show).
        pending = f'Not(EqualTo_string({self.g("sig")}, {signature}))'
        return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({condition}, {pending})]"
        {tick(name, statements)}
    }}'''

    def open_button(self, name: str, enabled: str, character: str, then: tuple[str, ...] = ()) -> str:
        """Intro abre la ficha y Mayús+Intro el menú de interacciones, como clic y clic secundario del retrato.

        0.3.8: la sonda (sesión 438c4dd5) comprobó que DefaultOnCharacterRightClick abre el
        menú. Con un personaje por defecto (menu), la persona enfocada deja su cursor en
        <prefijo>person_at para que el receptor por defecto no actúe a la vez.
        """
        following = ''.join(f'\n        onclick = "[{extra}]"' for extra in then)
        result = f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({enabled}, And({PLAIN}, {PORTRAITS}))]"
        onclick = "[DefaultOnCharacterClick({character}.GetID)]"{following}
    }}
    button = {{ name = {name}_menu size = {{ 1 1 }} alpha = 0
        shortcut = _shift_return enabled = "[And({enabled}, And({SHIFT_ONLY}, {PORTRAITS}))]"
        onclick = "[DefaultOnCharacterRightClick({character}.GetID)]"
    }}'''
        if self.menu:
            result += f'''widget = {{ name = {name}_person size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{enabled}]"
        {tick(name + '_person', set_value(self.v('person_at'), self.g('cursor')))}
    }}'''
        return result

    def menu_button(self) -> str:
        """Mayús+Intro fuera de una persona: el menú del personaje por defecto de la hoja."""
        if not self.menu:
            return ''
        elsewhere = f"Not(EqualTo_string({self.g('person_at')}, {self.g('cursor')}))"
        return f'''button = {{ name = {self.p}menu size = {{ 1 1 }} alpha = 0
        shortcut = _shift_return enabled = "[And({self.live}, And({SHIFT_ONLY}, And({PORTRAITS}, {elsewhere})))]"
        onclick = "[DefaultOnCharacterRightClick({self.menu}.GetID)]"
    }}'''

    def action_button(self, name: str, enabled: str, action: str, extra: str = '') -> str:
        """Intro sobre un elemento con una acción nativa (onclick del control original)."""
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({enabled}, {PLAIN})]"
        onclick = "[{action}]" {extra}
    }}'''

    def act_buttons(self, name: str, focused: str, acts: tuple[Act, ...], ctrl: bool = False) -> str:
        """Intro (o Ctrl+Intro) con acciones nativas condicionadas (Act).

        La primera habilitada actúa; si ninguna lo está, se anuncia el motivo de la
        primera. Con «said» se anuncia ese texto (widget del HUD, aviso nativekey) y
        no se relee el elemento: el modelo cambia un pulso después de la acción.
        """
        if not acts:
            return ''
        shortcut = 'shortcut = _ctrl_return' if ctrl else 'shortcut = confirm shortcut = confirm_2'
        modifier = CTRL_ONLY if ctrl else PLAIN
        result, earlier = '', []
        for n, act in enumerate(acts):
            enabled = f'And({focused}, And({modifier}, {act.enabled}))'
            if earlier:
                enabled = f'And({enabled}, Not({any_of(earlier)}))'
            earlier.append(act.enabled)
            if act.said != "''" or not act.reread:
                # Run 88c65d4c (0.4.4): tras Mayús+V, Intro abrió el detalle de una compañía y al
                # cerrarlo F3 releyó «Sin información adicional.» en vez de la fila: estas acciones
                # no borraban la marca del detalle. Se borra y la firma se iguala para no releer ahora.
                after = (set_value(self.v('detail'), "''", 'onclick') + '\n' +
                         set_value(self.v('sig'), self.signature(), 'onclick'))
                if act.said != "''":
                    after += '\n' + set_value(self.v('said'), act.said, 'onclick')
            else:
                after = set_value(self.v('sig'), "''", 'onclick') + '\n' + set_value(self.v('detail'), "''", 'onclick')
            following = ''.join(f'\n        onclick = "[{extra}]"' for extra in act.then)
            result += f'''button = {{ name = {name}{n} size = {{ 1 1 }} alpha = 0
        {shortcut} enabled = "[{enabled}]"
        {after}
        onclick = "[{act.action}]"{following}
    }}'''
        if acts[0].reason != "''":
            result += f'''button = {{ name = {name}_refused size = {{ 1 1 }} alpha = 0
        {shortcut} enabled = "[And({focused}, And({modifier}, Not({any_of(earlier)})))]"
        {set_value(self.v('said'), acts[0].reason, 'onclick')}
    }}'''
        return result

    def ctrl_buttons(self, name: str, focused: str, acts: tuple[Act, ...]) -> str:
        return self.act_buttons(name, focused, acts, ctrl=True)

    def inspect_widgets(self, name: str, focused: str, actions: tuple[str, ...]) -> str:
        """Alt+V abre la ficha del Character del contexto sin ejecutar la selección de Intro (0.5.9).

        0.5.12: común a Rows y NestedRows. <name>_person anota el cursor donde se abrió, para que
        la repetición (Alt+V) ceda mientras la ficha está abierta.
        """
        following_actions = ''.join(f'\n onclick = "[{action}]"' for action in actions)
        return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
                shortcut = _alt_v enabled = "[And({focused}, And({ALT_ONLY}, {PORTRAITS}))]"
                onclick = "[DefaultOnCharacterClick(Character.GetID)]"{following_actions}
            }}
            widget = {{ name = {name}_person size = {{ 1 1 }} alwaystransparent = yes
                visible = "[{focused}]"
                {tick(name + '_person', set_value(self.v('inspect_at'), self.g('cursor')))}
            }}'''

    def has_inspect(self) -> bool:
        return any(isinstance(s, (Rows, NestedRows)) and s.inspect is not None for s in self.segments)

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
        if rows.variants:
            if rows.text != "''" or rows.detail != "''" or rows.action or rows.person:
                raise ValueError(f'La fila {rows.key} mezcla variantes con texto, detalle o acción únicos.')
            body = (self.button(f'{self.p}{rows.key}_up', '_up', nav, [(self.v('cursor'), up), *same]) +
                    self.button(f'{self.p}{rows.key}_down', '_down', nav, [(self.v('cursor'), down), *same]) +
                    self.ctrl_buttons(f'{self.p}{rows.key}_ctrl', focused, rows.ctrl))
            for n, variant in enumerate(rows.variants):
                inside = f'And({focused}, {variant.condition})'
                if isinstance(variant.action, Act):
                    body += self.act_buttons(f'{self.p}{rows.key}_v{n}_open', inside, (variant.action,))
                elif variant.action:
                    body += self.action_button(f'{self.p}{rows.key}_v{n}_open', inside, variant.action)
                part = self.publisher(session, f'{self.p}{rows.key}_v{n}_publish', inside, 'row', variant.text,
                                      variant.detail, INDEX, self.size(rows))
                if rows.lazy:
                    part = f'''widget = {{ name = {self.p}{rows.key}_v{n}_lazy size = {{ 1 1 }} alwaystransparent = yes
                visible = "[{variant.condition}]"
                {part}
            }}'''
                body += part
        else:
            body = (self.button(f'{self.p}{rows.key}_up', '_up', nav, [(self.v('cursor'), up), *same]) +
                    self.button(f'{self.p}{rows.key}_down', '_down', nav, [(self.v('cursor'), down), *same]) +
                    (self.open_button(f'{self.p}{rows.key}_open', focused if rows.person_when == YES else f'And({focused}, {rows.person_when})',
                                      'Character', rows.person_then) if rows.person else '') +
                    (self.act_buttons(f'{self.p}{rows.key}_open', focused, (rows.action,)) if isinstance(rows.action, Act) else
                     self.action_button(f'{self.p}{rows.key}_open', focused, rows.action) if rows.action else '') +
                    self.ctrl_buttons(f'{self.p}{rows.key}_ctrl', focused, rows.ctrl) +
                    self.publisher(session, f'{self.p}{rows.key}_publish', focused, 'row', rows.text, rows.detail,
                                   INDEX, self.size(rows)))
        # Como en las listas nativas, el contexto de la persona va en un hijo de la fila.
        if rows.inspect is not None:
            body += self.inspect_widgets(f'{self.p}{rows.key}_inspect', focused, rows.inspect)
        if rows.context:
            contexts = (rows.context,) if isinstance(rows.context, str) else rows.context
            bound = ' '.join(f'datacontext = "[{c}]"' for c in contexts)
            body = f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes {bound}
            {body}
        }}'''
        shown = f'And({self.live}, {self.cat_is(category)})'
        if rows.available != YES:
            shown = f'And({shown}, {rows.available})'
        return f'''widget = {{ name = {self.p}{rows.key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{shown}]"
        datamodel = "[{rows.datamodel}]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {body}
        }} }}
    }}'''

    def scalar_widgets(self, session: str, scalar: Scalar) -> str:
        focused = f"And({self.live}, And({self.cursor_is(chr(39) + scalar.key + chr(39))}, {scalar.available}))"
        result = self.publisher(session, f'{self.p}{scalar.key}_publish', focused, 'scalar', scalar.text, scalar.detail)
        if scalar.person and scalar.action:
            raise ValueError(f'Intro tendría dos acciones sobre {scalar.key}.')
        if scalar.person:
            result += self.open_button(f'{self.p}{scalar.key}_open', f'And({focused}, {scalar.person}.IsValid)', scalar.person,
                                       scalar.person_then)
        if isinstance(scalar.action, (Act, tuple)):
            acts = scalar.action if isinstance(scalar.action, tuple) else (scalar.action,)
            result += self.act_buttons(f'{self.p}{scalar.key}_open', focused, acts)
        elif scalar.action:
            # Sin aviso, el dato se relee (p. ej. «Desplegado»); con aviso, se dice ese aviso.
            after = set_value(self.v('sig'), "''", 'onclick')
            if scalar.notice:
                after += '\n' + set_value(self.v('notice'), scalar.notice, 'onclick')
            result += self.action_button(f'{self.p}{scalar.key}_open', focused, scalar.action, after)
        result += self.ctrl_buttons(f'{self.p}{scalar.key}_ctrl', focused, scalar.ctrl)
        if scalar.context:
            contexts = scalar.context if isinstance(scalar.context, tuple) else (scalar.context,)
            for expression in reversed(contexts):
                result = f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes {bind_context(expression)}
        {result}
    }}'''
        if scalar.lazy and scalar.available != YES:
            result = f'''widget = {{ name = {self.p}{scalar.key}_lazy size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{scalar.available}]"
        {result}
    }}'''
        return result

    def empty_widgets(self, session: str, category: Category) -> str:
        # Runs 7cfbfa4b y 3a16f2cf (0.3.7): al abrir F7 desde F8 y F6 desde F7 salió un «vacío»
        # sin categoría antes del observador (errores AACL1 y AACN1). Las listas solo existen
        # dentro de su categoría; el vacío también.
        focused = (f"And({self.live}, And({self.cursor_is(chr(39) + 'empty:' + category.key + chr(39))}, "
                   f"{self.cat_is(category)}))")
        return self.publisher(session, f'{self.p}empty_{category.key}', focused, 'empty', category.empty, "''")

    def claim_changes(self) -> list[tuple[str, str]]:
        """Toma del foco desde el HUD; el observador de la ventana completa la hoja.

        <prefijo>char vacío obliga al observador a tratarla como hoja nueva: fija
        pestaña, cursor y etiqueta en el contexto de la ventana.

        Run 8311c665 (0.3.6): al volver de otra hoja (un diálogo, F1) la hoja empezaba de
        nuevo («Pestaña Puestos… Médico personal» tras cada nombramiento). Si el foco viene
        de otra hoja se conservan identidad y cursor (como el panel desde 0.3.1) y se relee
        el elemento; desde Campaña es una apertura nueva. Va primero: se decide antes de
        cambiar el foco.

        Run 7cfbfa4b (0.3.7): F7 abierta desde F8 conservó el cursor de una apertura
        anterior («empty:creatable») y lo publicó sin categoría antes del observador
        (error AACL1). La devolución del foco borra <prefijo>char: sin él la hoja no
        estaba abierta debajo y la apertura es nueva aunque venga de otra hoja.

        Run 12f7e8cf (0.3.9): al volver del menú de interacciones, la barra lateral empezaba
        por su primer grupo. El foco pasaba por «native» (o la barra lo soltaba un pulso antes
        de que el menú lo tomara) y eso contaba como apertura nueva. Ahora solo Campaña o una
        identidad vacía hacen nueva la apertura: la identidad se conserva mientras la ventana
        siga abierta debajo y se borra al cerrarse (forget).
        """
        fresh = f"Or(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), EqualTo_string({self.g('char')}, ''))"
        return [(self.v('char'), f"Select_CString({fresh}, '', {self.g('char')})"),
                (self.v('cursor'), f"Select_CString({fresh}, '', {self.g('cursor')})"),
                ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                ('aac_campaign_focus', f"'{self.focus_value}'"), ('aac_window', f"'{self.window}'"),
                ('aac_stack', f"'campaign>{self.window}'"), (self.v('alive'), "'yes'"), (self.v('missing'), "''"),
                (self.v('sig'), "''"), (self.v('rollover'), ROLLOVER),
                *(((self.v('said_hold'), "''"),) if self.announces else ())]

    def release_changes(self) -> list[tuple[str, str]]:
        """Devolución del foco a Campaña desde el HUD; <prefijo>char vacío hace nueva la próxima apertura.

        Si la hoja cede ante una ventana nativa sin lectura, el foco pasa a «native»,
        que no se anuncia (run 8fbe4763) y se vuelve a Campaña al cerrarla
        (suggestions_panel.native_widget).

        Run 3a16f2cf (0.3.7): al enviar «Negociar alianza», abierta con F1 y el panel debajo,
        se oyó «Campaña» antes del panel: durante un pulso ni F1 ni el panel se veían
        abiertos (sus aperturas van un pulso por detrás). Con otra hoja aún abierta el foco
        también pasa a «native» y esa hoja lo toma sin anunciar Campaña.
        """
        others = [s.raw for s in campaign_sheets.SHEETS if s.focus != self.focus_value and s.layer != 'pause']
        waiting = any_of([NATIVE_BLOCKER, *others]) if self.yields else any_of(others)
        # 0.7.7: con un evento esperando debajo (protagonista consultado) se pasa por «native», que no se
        # anuncia, y el evento recupera el foco en su fila.
        focus = f"Select_CString(Or({waiting}, {EVENT_INSPECTING}), 'native', 'campaign')"
        # 0.3.9: tapada (su ventana sigue abierta y el foco espera en «native»), conserva la identidad.
        kept = f"Select_CString(And({self.raw}, {waiting}), {self.g('char')}, '')" if self.raw else "''"
        return [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
                ('aac_campaign_focus', focus), ('aac_window', "'campaign'"), ('aac_stack', "'campaign'"),
                ('aac_event_cursor', "'campaign'"), ('aac_event_sig', "''"), (self.v('char'), kept),
                ('aac_event_inspect', "''")]

    @property
    def raw(self) -> str | None:
        """Ventana nativa abierta, aunque otra hoja la tape (registro de campaign_sheets)."""
        return next((s.raw for s in campaign_sheets.SHEETS if s.focus == self.focus_value), None)

    def forget(self) -> str:
        """Sin la ventana abierta y sin el foco, la hoja olvida su identidad (0.3.9).

        La próxima apertura empieza de nuevo aunque venga de otra hoja o de «native»; mientras
        la ventana sigue abierta debajo de otra, la conserva (run 12f7e8cf).
        """
        if not self.raw:
            return ''
        return set_value(self.v('char'), f"Select_CString(Or({self.raw}, {self.focus}), {self.g('char')}, '')")

    def native_widgets(self) -> str:
        """Aviso «Ventana del juego sin lectura» antes de ceder el foco (run 2b0c6604).

        Con una ventana nativa central, de interacción o lateral encima, el HUD
        devuelve el foco (la apertura de la hoja excluye NATIVE_BLOCKER); antes se
        avisa una vez, porque esa ventana aún no se lee y el Intro siguiente es suyo.
        """
        fire = f"And({NATIVE_BLOCKER}, Not({self.has('native', 'yes')}))"
        statements = '\n'.join((
            set_value(self.v('native_go'), f"Select_CString({fire}, 'yes', '')"),
            self.guarded([(self.v('notice'), "'native'"), (self.v('detail'), "''"), (self.v('sig'), "''")], self.v('native_go')),
            set_value(self.v('native'), f"Select_CString({NATIVE_BLOCKER}, 'yes', '')")))
        return f'''widget = {{ name = {self.p}native size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{self.live}]"
        {tick(self.p + 'native', statements)}
    }}'''

    def announcer(self, session: str) -> str:
        """Anuncia una tecla nativa que actuó (NativeKey): un mensaje con el aviso nativekey.

        El control nativo deja en <prefijo>said el texto del aviso, evaluado en su
        contexto antes de su propio onclick (announce_native). El aviso espera a que
        el buzón esté libre para no pisar al productor del elemento enfocado. Late en
        el HUD: tomar una decisión cierra su detalle y con él la ventana de la hoja.
        """
        said = self.g('said')
        label = said
        go = f"GetVariableSystem.HasValue('{self.v('said_go')}', 'yes')"
        rollover = f"EqualTo_string({get('aac_revision')}, {self.g('rollover')})"
        wire = join([f"'help help {self.protocol}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'),
                     "'|nativekey|0|'", self.g('cat'), "'|scalar|-1|0|AAC_CATEGORY|'", self.g('cat_label'), "'|AAC_TAB|'",
                     self.g('tab_label'), "'|AAC_TEXT|'", label, "'|AAC_END|'"])
        statements = '\n'.join((
            set_value(self.v('said_go'), f"Select_CString(And(Not(EqualTo_string({said}, '')), EqualTo_string({get(self.outbox)}, '')), 'yes', '')"),
            set_value('aac_generation', f"Select_CString(And({go}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
            set_value('aac_revision', f"Select_CString({go}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
            set_value(self.outbox, f"Select_CString({go}, {wire}, {get(self.outbox)})"),
            set_value(self.v('said'), f"Select_CString({go}, '', {said})"),
            # 0.6.10 (run 513afd25): el productor del elemento enfocado pisaba el aviso aún sin enviar («Filtros restablecidos»
            # con Abajo 0,2 s después; la revisión 206 se perdió). Mientras el aviso está en el buzón, los productores esperan.
            set_value(self.v('said_hold'), f"Select_CString({go}, 'yes', Select_CString(EqualTo_string({get(self.outbox)}, ''), '', "
                                           f"{self.g('said_hold')}))")))
        return f'''widget = {{ name = {self.p}announcer size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(self.p + 'announcer', statements)}
    }}'''

    def extra_keys(self) -> str:
        """Atajos propios de la hoja (p. ej. Retroceso sin historial en F1)."""
        return ''

    def segment_widgets(self, session: str) -> str:
        content = ''.join(self.scalar_widgets(session, s) for c in self.categories for s in c.segments if isinstance(s, Scalar))
        content += ''.join(self.row_widgets(session, s) for c in self.categories for s in c.segments if isinstance(s, Rows))
        content += ''.join(s.widgets(self, session) for c in self.categories for s in c.segments if isinstance(s, Custom))
        content += ''.join(self.empty_widgets(session, c) for c in self.categories)
        return content

    def opening(self) -> tuple[str, str, str]:
        """Categoría, primera entrada y aviso al abrir la hoja.

        Con zona fija se abre en su primera categoría («open»: solo el dato, como el
        nombre en F1). Sin ella (Consejo, Corte, Intriga, Decisiones) se abre en la
        primera categoría de la pestaña visible y se anuncia la pestaña («tab»): esa
        categoría debe existir siempre, porque aún no hay disponibilidad calculada.
        """
        if self.fixed_categories:
            category = self.fixed_categories[0]
            # 0.6.1: el menú de pausa dice su nombre al abrirse («Menú de pausa. Continuar»).
            return f"'{category.key}'", self.category_first(category), "'category'" if self.pause else "'open'"
        firsts = [(t.shown, next(c for c in self.tab_categories if c.tab == t.key)) for t in self.tabs]
        default = firsts[0][1]
        return (chain([(shown, f"'{c.key}'") for shown, c in firsts], f"'{default.key}'"),
                chain([(shown, self.category_first(c)) for shown, c in firsts], self.category_first(default)), "'tab'")

    def window_widgets(self, session: str) -> str:
        category, first, notice = self.opening()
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
                          *self.move(category, first, notice=notice),
                          *((self.v(f'jump{n}'), "''") for n in range(len(self.jumps)))], self.v('changed'))))
        work = '\n'.join((
            self.precompute(),
            # Run 2f0b0095: tras tomar el foco, este ciclo veía la pestaña guardada de la
            # apertura anterior antes que el observador y anunciaba la pestaña dos veces
            # (F4, F5, F6 y F1). Solo cuenta un cambio de pestaña de la hoja ya registrada.
            set_value(self.v('tabbed'), f"Select_CString(And(Not(EqualTo_string({self.g('tab')}, {self.current_tab()})), "
                                        f"EqualTo_string({self.g('char')}, {self.identity})), 'yes', '')"),
            self.guarded([(self.v('tab'), self.current_tab()), (self.v('tab_label'), self.tab_label()),
                          *self.move(f"Select_CString(EqualTo_string({self.current_tab()}, ''), {self.g('cat')}, {self.tab_category()})",
                                     notice=f"Select_CString(EqualTo_string({self.current_tab()}, ''), '', 'tab')")],
                         self.v('tabbed')),
            # Una lista que se construye tarde (Cortesanos) sustituye su «Ninguno».
            set_value(self.v('cursor'), healing), *([self.jump_statements()] if self.jumps else [])))
        worker = f"""widget = {{ name = {self.p}work size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{self.live}]"
        {tick(self.p + 'work', work, '0.2')}
    }}"""
        moves = [*self.quiet()]
        keys = (
            self.button(f'{self.p}up', '_up', f'And({self.keys_live}, And({PLAIN}, {self._scalar_cursor()}))',
                        [(self.v('cursor'), self.root_moves('up')), *moves]) +
            self.button(f'{self.p}down', '_down', f'And({self.keys_live}, And({PLAIN}, {self._scalar_cursor()}))',
                        [(self.v('cursor'), self.root_moves('down')), *moves]) +
            self.button(f'{self.p}previous', 'zoom_out', f'And({self.keys_live}, {PLAIN})', self.move(self.page('previous'), notice="'category'"),
                        before=self.precompute('onclick')) +
            self.button(f'{self.p}next', 'zoom_in', f'And({self.keys_live}, {PLAIN})', self.move(self.page('next'), notice="'category'"),
                        before=self.precompute('onclick')) +
            self.button(f'{self.p}repeat', '_alt_v', f'And({self.keys_live}, And({ALT_ONLY}, {self.repeat_enabled()}))', moves) +
            self.button(f'{self.p}detail', '_shift_v', f'And({self.keys_live}, {SHIFT_ONLY})',
                        [(self.v('notice'), "''"), (self.v('detail'), "'yes'"), (self.v('sig'), "''")]) +
            self.confirm_buttons() +
            self.section_edge_buttons() +
            self.window_edge_buttons() +
            self.menu_button() +
            self.category_keys() +
            self.extra_keys())
        if self.yields and self.NATIVE_IN_WINDOW:
            worker += self.native_widgets()
        return worker + f'''widget = {{ name = {self.root_widget} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{self.live}]"
        {tick(self.p + 'observe', observe)}
        {keys}
        {self.segment_widgets(session)}
    }}'''

    def section_edge_buttons(self) -> str:
        """Ctrl+Inicio y Ctrl+Fin: primer y último elemento de la categoría del cursor, con cualquier cursor."""
        if not self.section_edges:
            return ''
        cursor = self.v('cursor')
        first = chain([(self.cat_is(c), self.category_first(c)) for c in self.categories], self.g('cursor'))
        last = chain([(self.cat_is(c), self.category_last(c)) for c in self.categories], self.g('cursor'))
        enabled = f'And({self.keys_live}, {CTRL_ONLY})'
        return (self.button(f'{self.p}section_start', '_ctrl_home', enabled, [(cursor, first), *self.quiet()]) +
                self.button(f'{self.p}section_end', '_ctrl_end', enabled, [(cursor, last), *self.quiet()]))

    def window_edge_buttons(self) -> str:
        """Ctrl+Alt+Home and Ctrl+Alt+End: jump to the first or last item of the entire window."""
        if not self.categories:
            return ''
        ctrl_alt = 'And(And(IsCtrlDown, IsAltDown), Not(IsShiftDown))'
        first = chain([(c.visible, self.category_first(c)) for c in self.categories], self.g('cursor'))
        last = chain([(c.visible, self.category_last(c)) for c in reversed(self.categories)], self.g('cursor'))
        enabled = f'And({self.keys_live}, {ctrl_alt})'
        return (self.button(f'{self.p}window_start', '_ctrl_alt_home', enabled, self.move(first, notice="'category'")) +
                self.button(f'{self.p}window_end', '_ctrl_alt_end', enabled, self.move(last, notice="'category'")))

    @property
    def keys_live(self) -> str:
        return f'And({self.live}, Not({self.typing}))' if self.typing else self.live

    def repeat_enabled(self) -> str:
        if self.has_inspect():
            return f"Not(EqualTo_string({self.g('inspect_at')}, {self.g('cursor')}))"
        return YES

    def confirm_buttons(self) -> str:
        buttons = self.ctrl_buttons(f'{self.p}confirm', self.live, self.confirm)
        if not self.confirm_ready:
            return buttons
        ready, refusal = self.confirm_ready
        return f'''widget = {{ name = {self.p}confirm_ready size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ready}]"
        {buttons}
    }}
    widget = {{ name = {self.p}confirm_unready size = {{ 1 1 }} alwaystransparent = yes
        visible = "[Not({ready})]"
        button = {{ name = {self.p}confirm_waiting size = {{ 1 1 }} alpha = 0
            shortcut = _ctrl_return enabled = "[And({self.live}, {CTRL_ONLY})]"
            {set_value(self.v('said'), refusal, 'onclick')}
        }}
    }}'''

    # Condición que suprime los saltos (la acción que cambió el estado ya fijó categoría y cursor y lo anunció).
    jump_unless = ''

    def jump_statements(self) -> str:
        """Saltos del cursor al cambiar una expresión vigilada (no en la primera lectura)."""
        lines = []
        for n, (watched, target, *category) in enumerate(self.jumps):
            was, go = self.v(f'jump{n}'), self.v(f'jump{n}_go')
            fire = f"And(Not(EqualTo_string({get(was)}, '')), Not(EqualTo_string({get(was)}, {watched})))"
            if self.jump_unless:
                fire = f'And({fire}, Not({self.jump_unless}))'
            lines.append(set_value(go, f"Select_CString({fire}, 'yes', '')"))
            if category:
                lines.append(self.guarded(self.move(category[0], target, notice="'category'"), go))
            else:
                lines.append(self.guarded([(self.v('cursor'), target), (self.v('notice'), "''"), (self.v('detail'), "''"),
                                           (self.v('sig'), "''")], go))
            lines.append(set_value(was, watched))
        return '\n'.join(lines)

    def _scalar_cursor(self) -> str:
        return any_of([self.cursor_is(f"'{value}'") for value in self.scalar_cursors()])

    def hud_widgets(self, session: str = '') -> str:
        """Toma y devuelve el foco de la hoja desde el HUD, que late siempre.

        Run 0e2b8be8: un widget de toma dentro de la ventana ya era visible con
        ella cerrada y su _show no se disparó al abrirla. El HUD observa la
        condición de apertura. Si el observador de la ventana deja de latir, se
        devuelve el foco y no se vuelve a tomar hasta reabrirla (<prefijo>blocked),
        para no alternar sin fin.
        """
        if self.pause:
            return self.pause_hud_widgets(session)
        focus = self.focus
        # 0.3.5: las aperturas (la propia y las de las otras hojas, con la cesión ante
        # ventanas nativas) se evalúan una vez al principio del pulso y se leen después;
        # con nueve hojas, repetirlas en cada decisión cuadruplicaba el HUD.
        opened = self.has('open_now', 'yes')
        stalled = f"And(Not({self.has('alive', 'yes')}), {self.has('missing', 'yes')})"
        # Traspaso directo entre hojas (F1 ↔ F2): la que se cierra no vuelve a
        # Campaña si otra hoja está abierta; la otra toma el foco desde ella. Así
        # no se anuncia «Campaña» entre las dos (run ad098774).
        closed = f'Not({opened})'
        source = FREE_FOCUS
        if self.focus_value == 'character':
            # 0.7.7: Intro sobre un protagonista de un evento abre F1, que toma el foco del evento.
            source = f"Or({source}, And(GetVariableSystem.HasValue('aac_campaign_focus', 'event'), {EVENT_INSPECTING}))"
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
            set_value(self.v('open_now'), f"Select_CString({self.opened}, 'yes', '')"),
            self.forget(),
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
        result = f'''widget = {{ name = {self.root_widget}_release size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(self.p + 'release', statements, '0.15')}
    }}'''
        if self.announces:
            if not session:
                raise ValueError('El aviso de teclas nativas necesita la sesión.')
            result += self.announcer(session)
        return result

    def pause_hud_widgets(self, session: str) -> str:
        """HUD de la hoja del menú de pausa: sin toma ni devolución del foco de campaña (0.6.1).

        Solo marca su apertura (la leen los diagnósticos) y olvida la identidad al cerrarse, para que
        cada apertura empiece en «Continuar». Las teclas nativas anunciadas salen por su aviso.
        """
        statements = [
            set_value(self.v('open_now'), f"Select_CString({self.opened}, 'yes', '')"),
            set_value(self.v('char'), f"Select_CString({self.opened}, {self.g('char')}, '')")]
        if not self.submenu:
            # 0.6.2: al cerrarse una ventana hija (guardar, cargar, configuración) el menú relee el elemento
            # en el que estaba, como Alt+V: «sub» recuerda si había una ventana encima en el pulso anterior.
            under = PAUSE_UNDER
            back = self.v('back')
            statements += [
                set_value(back, f"Select_CString(And({self.has('sub', 'yes')}, Not({under})), 'yes', '')"),
                set_value(self.v('sub'), f"Select_CString({under}, 'yes', '')"),
                self.guarded([*self.quiet(), ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"),
                              ('aac_revision', "'r'")], back)]
        statements = '\n'.join(statements)
        result = f'''widget = {{ name = {self.root_widget}_release size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick(self.p + 'release', statements, '0.15')}
    }}'''
        if self.announces:
            result += self.announcer(session)
        return result

    def check_shortcuts(self, tree) -> None:
        for shortcut in SHORTCUTS:
            if any(p.key == 'shortcut' and p.value.strip('"') == shortcut for b in tree.descendants() for p in b.properties):
                raise ValueError(f'La ventana nativa ya usa el atajo {shortcut}.')

    # --- atajos nativos: auditoría con herencia de tipos y aviso de teclas peligrosas ---
    def own_shortcuts(self) -> set[str]:
        """Nombres de atajo de los receptores que genera la hoja."""
        from gui_source import parse
        return {p.value for b in parse(self.window_widgets('audit')).descendants() if b.kind == 'button'
                for p in b.properties if p.key == 'shortcut'}

    def audit(self, source: str, gui: Path, bindings: dict[str, str]) -> list[str]:
        """Receptores nativos de la ventana que comparten tecla física con la hoja.

        check_shortcuts solo veía propiedades literales; F3 tiene un button_primary
        que hereda confirm (Intro) de shared/buttons.gui. Cada conflicto debe estar
        declarado: como tecla compartida (shared_keys) o como tecla anunciada
        (native_keys, siempre que la hoja no use esa tecla). Devuelve los no
        declarados; build los rechaza.
        """
        from gui_source import parse
        own = {bindings.get(name, name) for name in self.own_shortcuts()}
        announced = {(k.onclick, bindings.get(k.shortcut, k.shortcut)) for k in self.native_keys}
        clash = {key for _, key in announced} & own
        if clash:
            raise ValueError(f'Tecla nativa anunciada que la hoja también usa: {sorted(clash)}')
        problems = []
        for block, name in native_receivers(parse(source), gui_types(gui), source):
            key = bindings.get(name, name)
            if name in self.shared_keys or self.in_foreign_root(block, source):
                continue
            clicks = [p.value for p in block.properties if p.key == 'onclick']
            ceded = [c for c, marker in self.ceded_controls()
                     if marker is None or any((p.key, p.value) == marker for p in block.properties)]
            if any((click, key) in announced for click in clicks) or any(click in ceded for click in clicks):
                continue
            if key in own:
                problems.append(f'{name} ({key}) en {block.get("name") or block.kind}: {", ".join(clicks) or "sin onclick"}')
        return problems

    def in_foreign_root(self, block, source: str = '') -> bool:
        """El bloque está en una raíz ajena (por name o widgetid) o en un tipo del archivo con ese nombre (0.9.0).

        CK3 1.21 llevó la construcción de edificios a tipos instanciados dentro de holding_view: sus receptores
        pertenecen a otra hoja aunque ya no cuelguen de holding_tracks_view.
        """
        while block is not None:
            if block.get('name') in self.foreign_roots or block.get('widgetid') in self.foreign_roots:
                return True
            if source and block.opening > 0:
                head = re.search(r'\btype\s+(\w+)\s*=\s*[\w.]+\s*$', source[max(0, block.opening - 200):block.opening])
                if head and head.group(1) in self.foreign_roots:
                    return True
            block = block.parent
        return False

    def native_guard(self) -> str:
        """El control nativo de una tecla anunciada solo actúa si ninguna otra hoja ni un evento tienen el foco.

        Con F1 o el panel encima de F3, su Intro es suyo; el botón primario nativo lo
        habría recibido (run 2b0c6604). Con foco Campaña o «native» (ventana del juego
        sin lectura encima, p. ej. la Corte real) se conserva el comportamiento original.
        """
        if self.pause:
            # 0.6.1: los atajos del menú de pausa (1, 2, 3, 0, Escape) actúan siempre; solo se anuncian.
            return YES
        foreign = [f"GetVariableSystem.HasValue('aac_campaign_focus', '{focus}')" for focus, _ in self.peers]
        foreign.append("GetVariableSystem.HasValue('aac_campaign_focus', 'event')")
        # 0.4.4: el modo de acantonar usa Intro para su lista sin que ninguna hoja tenga el foco
        # (foco «native»); con F3 debajo, el Intro de «Reclutar ejércitos» no debe actuar.
        foreign.append(campaign_sheets.STATION_PROBE_MODE)
        return f'Or(Not({ACTIVE}), Not({any_of(foreign)}))'

    def ceded_controls(self) -> list[tuple[str, tuple[str, str] | None]]:
        """(onclick, propiedad que también debe tener) de cada control nativo cedido."""
        return [(c, None) if isinstance(c, str) else (c[0], (c[1], c[2])) for c in self.ceded]

    def cede_guard(self, click: str) -> str:
        """Condición que se añade al enabled de un control cedido; una subclase puede dar otra a un control concreto."""
        return self.ceded_guard()

    def ceded_guard(self) -> str:
        """Un control nativo cedido solo actúa sin hoja ni evento con el foco (Campaña o «native»)."""
        foreign = [f"GetVariableSystem.HasValue('aac_campaign_focus', '{focus}')" for focus, _ in self.peers]
        foreign += [self.focus, "GetVariableSystem.HasValue('aac_campaign_focus', 'event')"]
        foreign.append(campaign_sheets.STATION_PROBE_MODE)   # 0.4.4: ver native_guard
        return f'Or(Not({ACTIVE}), Not({any_of(foreign)}))'

    @staticmethod
    def guard_enabled(control, guard: str, label: str) -> tuple[int, int, str] | str:
        """Edición que añade «guard» al enabled nativo, o el enabled que hay que insertar."""
        enabled = [p for p in control.properties if p.key == 'enabled']
        if not enabled:
            return f'enabled = "[{guard}]"\n'
        value = enabled[0].value
        if value == 'no':   # 0.9.0 (CK3 1.21): un control siempre apagado (Crear título de una república) no necesita guardia
            return (enabled[0].start, enabled[0].end, 'enabled = no')
        if not (value.startswith('[') and value.endswith(']')):
            raise ValueError(f'Habilitación nativa no reconocida: {label}')
        return (enabled[0].start, enabled[0].end, f'enabled = "[And({value[1:-1]}, {guard})]"')

    def announce_native(self, source: str, gui: Path, bindings: dict[str, str]) -> str:
        """Añade a cada control de NativeKey su aviso antes del onclick y la protección de enabled.

        0.3.6: los controles cedidos (ceded) se deshabilitan mientras la hoja tiene el foco;
        su acción la hace la hoja con Ctrl+Intro (confirm).
        """
        from gui_source import apply_edits, parse
        tree = parse(source)
        receivers = native_receivers(tree, gui_types(gui), source)
        edits = []
        for click, marker in self.ceded_controls():
            # Run 8311c665: el Ctrl+Intro de la hoja lleva el mismo onclick y también quedaba
            # deshabilitado (no se podía nombrar). Solo se ceden controles nativos.
            controls = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                        and any(p.key == 'onclick' and p.value == click for p in b.properties)
                        and (marker is None or any((p.key, p.value) == marker for p in b.properties))]
            if not controls:
                raise ValueError(f'Control nativo cedido no encontrado: {click}')
            for control in controls:
                edit = self.guard_enabled(control, self.cede_guard(click), click)
                if isinstance(edit, str):
                    first = next(p for p in control.properties if p.key == 'onclick')
                    edits.append((first.start, first.start, edit))
                else:
                    edits.append(edit)
        guard = self.native_guard()
        for k in self.native_keys:
            key = bindings.get(k.shortcut, k.shortcut)
            matches = [b for b, name in receivers if bindings.get(name, name) == key
                       and any(p.key == 'onclick' and p.value == k.onclick for p in b.properties)]
            if len({b.opening for b in matches}) != 1:
                raise ValueError(f'Control nativo de la tecla anunciada no único: {k.key}')
            control = matches[0]
            first = next(p for p in control.properties if p.key == 'onclick')
            said = f"Select_CString({self.live}, {k.label}, {self.g('said')})"
            inserted = set_value(self.v('said'), said, 'onclick') + '\n'
            enabled = [p for p in control.properties if p.key == 'enabled']
            if enabled:
                value = enabled[0].value
                if not (value.startswith('[') and value.endswith(']')):
                    raise ValueError(f'Habilitación nativa no reconocida en la tecla anunciada: {k.key}')
                inner = value[1:-1]
                edits.append((enabled[0].start, enabled[0].end, f'enabled = "[And({inner}, {guard})]"'))
            else:
                inserted += f'enabled = "[{guard}]"\n'
            edits.append((first.start, first.start, inserted))
        return apply_edits(source, edits) if edits else source


def window_output(sheet: Sheet, game: Path, relative: str, adapt, session: str,
                  bindings: dict[str, str]) -> dict[str, str]:
    """Ventana nativa adaptada: auditoría de atajos, adaptación y avisos de teclas nativas."""
    source = (game / relative).read_text(encoding='utf-8-sig')
    gui = game / 'game/gui'
    problems = sheet.audit(source, gui, bindings)
    if problems:
        raise ValueError(f'Atajos nativos sin declarar en {relative}: {problems}')
    adapted = sheet.announce_native(adapt(source, session), gui, bindings)
    return {relative.removeprefix('game/'): adapted}


TYPE = re.compile(r'\btype\s+(\w+)\s*=\s*(\w+)\s*\{')
_TYPES: dict[str, dict[str, tuple[str, str]]] = {}


def gui_types(gui: Path) -> dict[str, tuple[str, str]]:
    """Tipos de game/gui: nombre → (base, cuerpo). Se leen una vez por instalación."""
    cached = _TYPES.get(str(gui))
    if cached is not None:
        return cached
    types: dict[str, tuple[str, str]] = {}
    for path in sorted(gui.rglob('*.gui')):
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        for match in TYPE.finditer(text):
            depth, end = 1, match.end()
            while depth and end < len(text):
                depth += (text[end] == '{') - (text[end] == '}')
                end += 1
            types.setdefault(match.group(1), (match.group(2), text[match.end():end]))
    _TYPES[str(gui)] = types
    return types


def shortcut_names(value: str) -> list[str]:
    """Nombres de un atajo literal o de las ramas de uno dinámico ('[Select_CString(…, 'tab_3', 'tab_2')]')."""
    value = value.strip('"')
    return re.findall(r"'(\w+)'", value) if value.startswith('[') else [value]


def type_shortcuts(types: dict[str, tuple[str, str]], kind: str, seen: frozenset[str] = frozenset()) -> list[str]:
    """Atajos que un tipo lleva en su cuerpo o hereda de su base."""
    if kind not in types or kind in seen:
        return []
    base, body = types[kind]
    own = [name for value in re.findall(r'\bshortcut\s*=\s*("[^"]*"|\S+)', body) for name in shortcut_names(value)]
    return own + type_shortcuts(types, base, seen | {kind})


def native_receivers(tree, types: dict[str, tuple[str, str]], source: str = '') -> list[tuple[object, str]]:
    """(bloque, nombre de atajo) de cada receptor nativo, literal o heredado de su tipo.

    Un tipo definido en el mismo archivo ya aporta sus receptores literales (p. ej.
    las acciones en masa de la Prisión en window_court.gui); no se cuentan dos veces.
    Aproximación: se sigue la cadena de bases, no los tipos anidados en un cuerpo.
    """
    result = []
    for block in tree.descendants():
        if (block.get('name') or '').startswith('aac_'):
            continue
        names = [n for p in block.properties if p.key == 'shortcut' for n in shortcut_names(p.value)]
        if block.kind in types and types[block.kind][1] not in source:
            names += type_shortcuts(types, block.kind)
        result.extend((block, name) for name in dict.fromkeys(names))
    return result


def key_bindings(shortcuts: str) -> dict[str, str]:
    """Nombre de atajo → tecla física normalizada (game/gui/shortcuts.shortcuts)."""
    result = {}
    for name, key in re.findall(r'^\s*(\w+)\s*=\s*"([^"]+)"', shortcuts, re.MULTILINE):
        parts = key.lower().split('+')
        result[name] = '+'.join(sorted(parts[:-1]) + parts[-1:])
    return result
