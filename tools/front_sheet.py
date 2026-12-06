"""Hojas del motor fuera de la partida: Cargar y Configuración desde el menú principal (0.8.1).

Las hojas de campaña dependen de `meta_info` (hud.gui): allí viven su aviso, la toma del foco y el emisor único. En el
menú principal nada de eso existe, así que cada superficie lleva lo suyo dentro de su propia raíz:

- `FrontSheet`: una hoja cuyo «foco» es una marca de apertura que fija la raíz de su ventana (creación, `_show` y `_hide`),
  sin foco de campaña ni `HasGameStartedForTheFirstTime`.
- `transport`: el emisor único de esa superficie. Mismo método que el de campaña (event_accessibility.campaign_emitter):
  un reloj cuenta el enfriamiento y un hijo, visible solo con mensaje y sin enfriamiento, llama a la consola en su
  `_show`. Entre dos comandos pasan al menos 0,24 s (console.cpp:1245).

Los mensajes usan los protocolos de las hojas de la pausa (AACPL1, AACST1): la compañera no distingue el origen.
"""
from __future__ import annotations

from gui_expr import ACTIVE
from gui_text import language_pad
from sheet_engine import Sheet
from shortcut_diagnostics import get, set_value

# Mismo relleno que el emisor de campaña: fuerza el volcado de debug.log.
PAD = "' " + 'x' * 8192 + "'"
COOLDOWN = 'cccc'
TICK = '0.05'


def transport(prefix: str, live: str, outbox: str) -> str:
    """Emisor único de una superficie del menú principal: vacía «outbox» en la consola, con enfriamiento."""
    cool, wire = prefix + 'cool', prefix + 'wire'
    step = get(cool)
    for length in range(1, len(COOLDOWN) + 1):
        step = f"Select_CString(GetVariableSystem.HasValue('{cool}', '{'c' * length}'), '{'c' * (length - 1)}', {step})"
    ready = f"And(EqualTo_string({get(cool)}, ''), Not(EqualTo_string({get(outbox)}, '')))"
    emit = '\n'.join((
        set_value(wire, get(outbox)), set_value(outbox, "''"), set_value(cool, f"'{COOLDOWN}'"),
        f'on_finish = "[ExecuteConsoleCommand(Concatenate(GetVariableSystem.Get(\'{wire}\'), {language_pad(PAD)}))]"'))
    # Al mostrarse se descarta lo que quedara a medias: un _show del emisor cortado al cerrar dejaría al hijo visible
    # sin transición y no volvería a disparar (lección de 0.6.22.1).
    return f'''widget = {{ name = {prefix}transport size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{live}]"
        state = {{ name = {prefix}clock_wait trigger_on_create = yes duration = {TICK} next = {prefix}clock_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = {prefix}clock_step
            {set_value(cool, f"'{COOLDOWN}'")}
        }}
        state = {{ name = {prefix}clock_step duration = 0.01 next = {prefix}clock_wait
            {set_value(cool, step)}
        }}
        widget = {{ name = {prefix}emitter size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{ready}]"
            state = {{ name = _show duration = 0.01
                {emit}
            }}
        }}
    }}'''


class FrontSheet(Sheet):
    """Hoja de una vista del menú principal: viva mientras su marca de apertura valga «yes»."""

    def __init__(self, *, shown: str, **options) -> None:
        super().__init__(pause=True, submenu='front', peers=(), **options)
        self.focus = shown
        self.live = shown

    def hud_widgets(self, session: str = '') -> str:
        """Lo que en la partida va en meta_info: aquí solo el aviso de acciones, dentro de la propia raíz."""
        if not self.announces:
            return ''
        return self.announcer(session).replace(f'visible = "[{ACTIVE}]"', f'visible = "[{self.live}]"')

    def ceded_guard(self) -> str:
        """Un control nativo cedido (Intro de «Cargar») no actúa mientras la hoja está viva."""
        return f'Not({self.live})'

    def reset(self, event: str = 'on_start') -> list[str]:
        """Cada apertura empieza de nuevo: sin identidad, firma, avisos ni mensaje pendientes."""
        names = [self.v(n) for n in ('char', 'cursor', 'sig', 'notice', 'detail')] + [self.outbox]
        if self.announces:
            names += [self.v('said'), self.v('said_hold')]
        return [set_value(name, "''", event) for name in names]
