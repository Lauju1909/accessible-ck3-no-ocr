"""Registro de las hojas de campaña (F1, F2, Pistas…) y relaciones derivadas.

Una hoja nueva añade aquí una línea y su módulo. De este registro salen las
condiciones de apertura, los traspasos directos entre hojas (peers), la cesión
ante ventanas nativas, la ventana de la pila (window_navigation.PARENTS), el
buzón del emisor único (event_accessibility.OUTBOXES), la limpieza al volver al
menú, la generación en build_mod y la entrada «sheets» del manifiesto que lee la
compañera. Antes cada hoja se registraba a mano en unos diez archivos
(docs/evaluacion-reutilizacion-2026-10-10.md).

Capas, de abajo arriba:
- maintab: pestañas principales del HUD (F2…F8); comparten hueco. Si hubiera
  dos abiertas, gana la registrada antes.
- sidebar: ficha lateral (F1), encima de las pestañas principales.
- panel: panel de Pistas; encima de todo cuando es lo último abierto
  (aac_sg_top, por flancos en suggestions_panel.order_widget).

Módulo de solo datos: no importa los módulos de las hojas, para que
window_navigation y event_accessibility lo lean sin ciclos.
"""
from __future__ import annotations

from dataclasses import dataclass
import importlib

from gui_expr import any_of

LAYERS = ('maintab', 'sidebar', 'panel')
# Foco «native»: una hoja cedió a una ventana del juego sin lectura. No anuncia «Campaña»
# (run 8fbe4763: lo decía encima del aviso) y las hojas pueden tomarlo como de Campaña.
FREE_FOCUS = ("Or(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), "
              "GetVariableSystem.HasValue('aac_campaign_focus', 'native'))")


@dataclass(frozen=True)
class SheetSpec:
    focus: str                  # valor de aac_campaign_focus y nombre del buzón en el emisor
    window: str                 # ventana de la pila y superficie de la compañera
    prefix: str                 # variables de la hoja ('aac_cs_')
    protocol: str               # 'AACF1'
    outbox: str
    raw: str                    # ventana nativa abierta, observable desde meta_info
    layer: str
    module: str                 # módulo del generador (build, contract, VARIABLES)
    manifest: str               # clave de su contrato en aac-manifest.json
    source: str                 # procedencia en reader.jsonl
    # Con una ventana nativa sin lectura encima (NATIVE_BLOCKER) cede el foco y avisa.
    yields: bool = False
    # Lado en que el motor clasifica la ventana nativa; se excluye de ese lado en
    # NATIVE_BLOCKER. F2 se comporta como izquierda (run 8fbe4763).
    side: str = 'left'
    extra_outboxes: tuple[tuple[str, str], ...] = ()

    @property
    def tag(self) -> str:
        """'cs' de 'aac_cs_': nombre corto en las variables de otras hojas (aac_sg_cs_was)."""
        return self.prefix[len('aac_'):-1]

    def load(self):
        return importlib.import_module(self.module)


class Registry:
    """Relaciones entre las hojas registradas; todo se deriva del orden y de la capa."""

    def __init__(self, sheets: tuple[SheetSpec, ...]) -> None:
        for name in ('focus', 'window', 'prefix', 'protocol', 'outbox', 'module', 'manifest'):
            values = [getattr(s, name) for s in sheets]
            if len(values) != len(set(values)):
                raise ValueError(f'Hojas con {name} repetido.')
        if any(s.layer not in LAYERS or s.side not in ('left', 'right') for s in sheets):
            raise ValueError('Capa o lado de hoja desconocido.')
        if [s.layer for s in sheets].count('panel') != 1:
            raise ValueError('El registro necesita exactamente un panel.')
        if not any(s.layer != 'panel' for s in sheets):
            raise ValueError('El registro necesita alguna hoja además del panel.')
        self.sheets = sheets
        self.panel = self.layer('panel')[0]
        self.panel_top = f"And({self.panel.raw}, GetVariableSystem.HasValue('{self.panel.prefix}top', 'yes'))"
        under = [s for s in sheets if s.layer != 'panel']
        # Hojas bajo el panel (fichas y pestañas principales), en orden de registro.
        self.sheets_raw = any_of([s.raw for s in under])
        left = any_of([s.raw for s in under if s.side == 'left'] or ["'(bool)no'"])
        right = [s.raw for s in under if s.side == 'right']

        def side(check: str) -> str:
            return f'And({check}, Not({any_of(right)}))' if right else check
        # Run 2b0c6604: Intro sobre una pista abrió «Negociar alianza» (ventana central sin
        # accesibilidad); el panel conservó el foco y el siguiente Intro lo recibió el botón
        # primario nativo (shortcut confirm) mientras el mod leía el panel. Con una ventana
        # central o de confirmación de interacción abierta, la hoja cede el foco y sus teclas.
        # Run 8fbe4763: «Nombrar médico personal» con la Corte (ventana derecha) no era central.
        # Las izquierdas cuentan salvo las hojas registradas, que tienen su propia lectura.
        self.native_blocker = (
            f"Or(IsCenterWindowOpen, Or(IsInteractionConfirmationWindowOpen, Or(IsMapInteractionConfirmationWindowOpen, "
            f"Or({side('IsRightWindowOpen')}, Or({side('IsRightSubwindowOpen')}, Or({side('IsRightWindowNoSidebarOpen')}, "
            f"Or(IsFullScreenWindowOpen, And(IsLeftWindowOpen, Not({left})))))))))")

    def spec(self, focus: str) -> SheetSpec:
        return next(s for s in self.sheets if s.focus == focus)

    def layer(self, name: str) -> tuple[SheetSpec, ...]:
        return tuple(s for s in self.sheets if s.layer == name)

    def opened(self, sheet: SheetSpec) -> str:
        """Apertura efectiva: la ventana está abierta y nada de su capa o superior la tapa."""
        if sheet.layer == 'panel':
            return (f"And({sheet.raw}, And(Not({self.native_blocker}), Or(GetVariableSystem.HasValue('{sheet.prefix}top', 'yes'), "
                    f"Not({self.sheets_raw}))))")
        same = self.layer(sheet.layer)
        earlier = [s.raw for s in same[:same.index(sheet)]]
        sidebars = [s.raw for s in self.layer('sidebar')]
        rest = f'Not({self.panel_top})'
        if sheet.layer == 'maintab' and sidebars:
            rest = f'And(Not({any_of(sidebars)}), {rest})'
        if earlier:
            rest = f'And(Not({any_of(earlier)}), {rest})'
        if sheet.yields:
            rest = f'And(Not({self.native_blocker}), {rest})'
        return f'And({sheet.raw}, {rest})'

    def peers(self, sheet: SheetSpec) -> tuple[tuple[str, str], ...]:
        """(foco, apertura) de las demás hojas: traspaso directo sin «Campaña» intermedia."""
        return tuple((s.focus, self.opened(s)) for s in self.sheets if s is not sheet)

    def any_opened(self) -> str:
        """Alguna hoja tiene la ventana abierta y efectiva (el panel primero)."""
        return any_of([self.opened(self.panel), *(self.opened(s) for s in self.sheets if s is not self.panel)])

    def parents(self) -> dict[str, list[str]]:
        return {s.window: ['campaign'] for s in self.sheets}

    def outboxes(self) -> tuple[tuple[str, str], ...]:
        return tuple(box for s in self.sheets for box in ((s.focus, s.outbox), *s.extra_outboxes))


SHEETS = (
    SheetSpec('character', 'character_sheet', 'aac_cs_', 'AACF1', 'aac_character_outbox',
              "GetVariableSystem.HasValue('aac_cs_open', 'yes')", 'sidebar', 'character_sheet', 'character_sheet',
              'native-character-window/'),
    SheetSpec('realm', 'realm_sheet', 'aac_mr_', 'AACR1', 'aac_realm_outbox',
              "IsGameViewOpen('my_realm')", 'maintab', 'realm_sheet', 'realm_sheet', 'native-my-realm-window/'),
    SheetSpec('suggestions', 'suggestions', 'aac_sg_', 'AACA1', 'aac_suggestions_outbox',
              "GetVariableSystem.HasValue('aac_sg_open', 'yes')", 'panel', 'suggestions_panel', 'suggestions_panel',
              'native-suggestions-panel/', yields=True, extra_outboxes=(('notify', 'aac_suggestions_notify'),)),
)
REGISTRY = Registry(SHEETS)
PANEL = REGISTRY.panel
PANEL_RAW = PANEL.raw
PANEL_TOP = REGISTRY.panel_top
NATIVE_BLOCKER = REGISTRY.native_blocker
spec = REGISTRY.spec
layer = REGISTRY.layer
opened = REGISTRY.opened
peers = REGISTRY.peers
any_opened = REGISTRY.any_opened
parents = REGISTRY.parents
outboxes = REGISTRY.outboxes


def variables() -> tuple[str, ...]:
    """Variables de todas las hojas, que se limpian al volver al menú principal."""
    return tuple(name for s in SHEETS for name in s.load().VARIABLES)


def manifest_entry(sheet: SheetSpec, contract: dict) -> dict[str, object]:
    """Lo que la compañera necesita para analizar y apilar la hoja sin código propio."""
    return dict(protocol=sheet.protocol, focus=sheet.focus, contract=sheet.manifest, source=sheet.source,
                categories=contract.get('categories', {}), notices=list(contract.get('notices', [])))
