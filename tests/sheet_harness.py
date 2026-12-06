"""Simulador común de hojas de campaña (motor sheet_engine) para las pruebas.

Recorre los widgets generados con sus condiciones de visibilidad, modelos y
contextos, pulsa atajos (un único receptor habilitado por tecla), hace latir
observadores y marcas y decodifica lo publicado con la compañera. Sustituye a
los simuladores copiados en test_realm_sheet y test_suggestions_panel para las
hojas nuevas (F3…F8); no simula el despacho real de atajos de CK3.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from gui_source import parse  # noqa: E402
from protocol import Decoder  # noqa: E402
from test_gui_diagnostics import GuiEvaluator, literal  # noqa: E402

MARKERS = re.compile(r'_(forward|back|next|first|last|firstk|lastk|wait|skip)$')


def number(value):
    if isinstance(value, str):
        match = re.fullmatch(r'\((?:int32|CFixedPoint)\)(-?\d+)', value)
        return int(match.group(1)) if match else value
    return value


class Obj:
    def __init__(self, **values):
        self.__dict__.update(values)
        self.__dict__.setdefault('Self', self)

    def __getattr__(self, name):
        raise AttributeError(f'Atributo no simulado: {name}')


def base_environment() -> dict[str, object]:
    """Partida de un jugador, sin menú de pausa, ventanas nativas cerradas y aritmética de la GUI."""
    return dict(
        HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
        IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False, IsMapInteractionConfirmationWindowOpen=False,
        IsRightWindowOpen=False, IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
        IsFullScreenWindowOpen=False, IsLeftWindowOpen=False, IsGameViewOpen=lambda view: False,
        IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
        IntToString=lambda v: str(number(v)), UIntToString=str, FixedPointToInt=lambda v: int(round(number(v), 6)),
        Multiply_CFixedPoint=lambda a, b: number(a) * number(b), Abs_int32=lambda v: abs(number(v)),
        Add_CFixedPoint=lambda a, b: number(a) + number(b), NotZero_CFixedPoint=lambda v: number(v) != 0,
        Divide_int32=lambda a, b: number(a) // number(b), Modulo_int32=lambda a, b: number(a) % number(b),
        LessThan_int32=lambda a, b: number(a) < number(b), GreaterThan_int32=lambda a, b: number(a) > number(b),
        EqualTo_int32=lambda a, b: number(a) == number(b), Add_int32=lambda a, b: number(a) + number(b),
        Subtract_int32=lambda a, b: number(a) - number(b), GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b),
        GetDataModelSize=len, Localize=lambda key: key, GetNullCharacterDataModel=lambda n: [None] * min(5, number(n)),
        GetPlayer=Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0))))


class SheetHarness:
    """Una hoja generada, su HUD y la compañera que la escucha."""

    def __init__(self, test, sheet, session: str, contexts: dict[str, str], datacontexts: dict[str, str] | None = None,
                 environment: dict[str, object] | None = None, decoder: dict[str, object] | None = None) -> None:
        self.test, self.sheet, self.session = test, sheet, session
        self.optional_contexts = True
        self.contexts, self.datacontexts = contexts, datacontexts or {}
        self.e = GuiEvaluator()
        self.e.environment.update(base_environment())
        self.e.environment.update(environment or {})
        self.window = parse(sheet.window_widgets(session))
        self.hud = parse(sheet.hud_widgets(session))
        self.decoder_options = decoder or {'sheets': {sheet.window: dict(
            protocol=sheet.protocol, categories={c.key: c.tab or 'fixed' for c in sheet.categories},
            notices=list(sheet.notices), source='native-test/')}}

    # --- evaluación ---
    def evaluate(self, expression: str, **context):
        environment = self.e.environment.derive(context)
        return eval(literal(expression[1:-1] if expression.startswith('[') else expression), {'__builtins__': {}}, environment)

    def execute(self, block, event: str = 'on_finish', **context) -> None:
        saved = dict(self.e.environment)
        self.e.environment.update(context)
        try:
            self.e.run(block, event)
        finally:
            self.e.environment.clear()
            self.e.environment.update(saved)

    def walk(self, block, context):
        visible = block.get('visible')
        if visible is not None and not self.evaluate(visible, **context):
            return
        # 0.3.6: un widget puede llevar varios datacontext (fila de un puesto de la corte).
        for bound in [p.value for p in block.properties if p.key == 'datacontext']:
            # 0.6.5: un contexto sin simular (la barra de ordenar y filtrar de una lista) no se evalúa.
            if bound[1:-1] in self.datacontexts:
                context = {**context, self.datacontexts[bound[1:-1]]: self.evaluate(bound, **context)}
            elif not self.optional_contexts:
                raise KeyError(bound[1:-1])
        yield block, context
        model = block.get('datamodel')
        for child in block.children:
            if child.kind == 'item':
                for index, value in enumerate(self.evaluate(model, **context)):
                    inner = {**context, self.contexts[model[1:-1]]: value, 'PdxGuiWidget': Obj(GetIndexInDataModel=index)}
                    for grandchild in child.children:
                        yield from self.walk(grandchild, inner)
            elif child.kind in ('widget', 'button'):
                yield from self.walk(child, context)

    def live(self):
        return [pair for top in self.window.children if top.kind in ('widget', 'button') for pair in self.walk(top, {})]

    def step(self, block, context=None) -> None:
        state = next(b for b in block.children if (b.get('name') or '').endswith('_step'))
        self.execute(state, **(context or {}))

    def named(self, name: str):
        return [(b, c) for b, c in self.live() if b.get('name') == name]

    # --- latidos ---
    def settle(self) -> None:
        """Un pulso del observador, del ciclo de 0,2 s y de las marcas pendientes."""
        p = self.sheet.p
        # 0.6.10: los espejos del valor de una lista (filtros) copian la opción seleccionada a su variable.
        for block, context in self.live():
            for state in block.children:
                if state.kind == 'state' and (state.get('name') or '').endswith('_mir'):
                    self.execute(state, **context)
        for name in (self.sheet.root_widget, p + 'work', p + 'native', p + 'mine'):
            for block, context in self.named(name):
                self.step(block, context)
        for _ in range(40):
            markers = [(b, c) for b, c in self.live() if b.kind == 'widget' and MARKERS.search(b.get('name') or '')]
            if not markers:
                # 0.3.8: la persona enfocada deja su cursor para el Mayús+Intro por defecto.
                for block, context in self.live():
                    if block.kind == 'widget' and (block.get('name') or '').endswith('_person'):
                        self.step(block, context)
                return
            self.test.assertEqual(len(markers), 1, [b.get('name') for b, _ in markers])
            self.step(*markers[0])
        self.test.fail('Marca sin resolver.')

    def hud_pulse(self) -> None:
        for block in self.hud.children:
            if block.kind == 'widget' and self.evaluate(block.get('visible')):
                self.step(block)

    def claim(self) -> None:
        self.e.values.setdefault('aac_campaign_focus', 'campaign')
        self.hud_pulse()
        self.settle()

    def press(self, shortcut: str, **modifiers) -> None:
        keys = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        buttons = [(b, c) for b, c in self.live() if b.kind == 'button'
                   and any(p.key == 'shortcut' and p.value == shortcut for p in b.properties)
                   and self.evaluate(b.get('enabled'), **c, **keys)]
        self.test.assertEqual(len(buttons), 1, [b.get('name') for b, _ in buttons])
        block, context = buttons[0]
        self.execute(block, 'onclick', **context, **keys)
        self.settle()

    # --- publicación ---
    def decode(self, wire: str):
        decoder = Decoder(self.session, {}, **self.decoder_options)
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.test.assertEqual(decoder.errors, [])
        return items[0]

    def publish(self):
        p = self.sheet.p
        live = [(b, c) for b, c in self.live() if b.kind == 'widget' and
                ((b.get('name') or '').endswith('_publish') or (b.get('name') or '').startswith(p + 'empty_'))]
        self.test.assertLessEqual(len(live), 1, [b.get('name') for b, _ in live])
        if not live:
            return None
        before = self.e.values.get(self.sheet.outbox)
        self.step(*live[0])
        wire = self.e.values.get(self.sheet.outbox)
        if wire == before:
            return None
        self.e.values[self.sheet.outbox] = ''
        return self.decode(wire)

    def announce(self):
        """Un pulso del aviso del HUD (acciones y teclas nativas anunciadas) y lo que publica."""
        announcer = next(b for b in self.hud.children if b.get('name') == self.sheet.p + 'announcer')
        before = self.e.values.get(self.sheet.outbox)
        self.step(announcer)
        wire = self.e.values.get(self.sheet.outbox)
        if not wire or wire == before:
            return None
        self.e.values[self.sheet.outbox] = ''
        self.step(announcer)   # el emisor vació el buzón: el aviso suelta a los productores (said_hold)
        return self.decode(wire).speech

    def speak(self, shortcut: str | None = None, **modifiers):
        if shortcut:
            self.press(shortcut, **modifiers)
        item = self.publish()
        return item.speech if item else None
