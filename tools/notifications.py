"""Anuncio de los avisos del juego: toasts y entradas del feed de mensajes (0.3.10, AACNT1).

Evaluación en docs/evaluacion-notificaciones-2026-10-12.md. Los avisos no son ventanas: no
toman el foco ni pasan por la sonda de ventanas, y sus contextos solo existen en sus raíces
de hud.gui (ToastMessageHandler en notifications_toasts, MessageFeedHandler en
notifications_message_feed; PlayerMessageItem solo dentro del toast o de cada entrada).
Los productores van dentro de esas raíces: fuera, sus expresiones fallarían en silencio
(docs/lecciones-cartas-0.3.9.md).

Decisiones del jugador (12 de octubre de 2026): se anuncian los dos, con título y
descripción, sin interrumpir lo que se está leyendo (la compañera habla con
interrupt=False). Para releer está la ventana de la tecla M (messages_sheet).

- Toast: uno cada vez (11 s en pantalla). Se publica cuando cambia su firma
  (título|descripción) y el buzón está libre. Run 70cfe571: al retirarse, el toast aún
  se dibujaba (animación de salida) con un mensaje vacío y se publicaba sin texto; el
  productor exige HasMessage y algún texto.
- Feed: cada entrada se publica una vez. La entrada no tiene identificador: su clave es
  la época, la fecha de llegada, el título, la descripción y el número de mensajes
  agrupados (un mensaje agrupado que crece se anuncia de nuevo), y la entrada ya
  anunciada se marca con una variable de nombre dinámico (aac_nt_k_<clave>).
- Calentamiento: al empezar la partida, al cargar y al cerrar el menú de pausa, las
  entradas que ya estaban se marcan sin anunciarlas durante un segundo
  (aac_nt_warm) y la época cambia, para que un mensaje repetido tras recargar se oiga.
- Comprobación: el feed solo se anuncia si una variable de nombre dinámico se puede
  escribir (aac_nt_dyn_ok); si no, nada se repite sin fin. La sonda AACZ1 lo registra.

Ambos comparten buzón (aac_notification_outbox), el último del emisor único antes de la
sonda: navegar tiene prioridad. Cada productor espera a que el buzón esté libre.
"""
from __future__ import annotations

from pathlib import Path

from gui_expr import ACTIVE, PAD, tick
from gui_source import apply_edits, parse
from shortcut_diagnostics import get, join, set_value

PROTOCOL = 'AACNT1'
OUTBOX = 'aac_notification_outbox'
KINDS = ('toast', 'feed')
MESSAGE = 'PlayerMessageItem'
SEQ = 'aac_nt_seq'
SEQ_LIMIT = 64
EPOCH = 'aac_nt_epoch'
WARM = "GetVariableSystem.HasValue('aac_nt_warm', 'yes')"
DYNAMIC = "GetVariableSystem.HasValue('aac_nt_dyn_ok', 'yes')"
EMPTY = f"EqualTo_string({get(OUTBOX)}, '')"
KEY = get('aac_nt_key')
# La época no se borra al volver al menú: las claves dinámicas de partidas anteriores siguen
# existiendo y una época reiniciada volvería a encontrarlas.
VARIABLES = (OUTBOX, SEQ, 'aac_nt_toast', 'aac_nt_toast_now', 'aac_nt_toast_go', 'aac_nt_key', 'aac_nt_feed_go',
             'aac_nt_warm', 'aac_nt_dyn_name', 'aac_nt_dyn', 'aac_nt_dyn_ok')
TEMPLATE_MARKERS = (
    'type notifications_toasts = widget', 'visible = "[And( Not(IsGameViewOpen(\'barbershop\')), And( ToastMessageHandler.HasMessage',
    'datacontext = "[ToastMessageHandler.GetMessage]"', 'type notifications_message_feed = flowcontainer',
    'datamodel = "[MessageFeedHandler.GetItems]"', 'datacontext = "[FeedMessageItem.GetPlayerMessageItem]"',
    'trigger_when = "[FeedMessageItem.IsSetToDelete]"', f'text = "[{MESSAGE}.GetTitle]"',
    f'text = "[{MESSAGE}.GetDescription]"', f'text = "[{MESSAGE}.GetArrivalDate.GetStringShortNoYear]"')


def wire(session: str, kind: str) -> str:
    """AACNT1|sesión|tipo|secuencia|AAC_TITLE|título|AAC_TEXT|descripción, evaluado en el mensaje."""
    return join([f"'help help {PROTOCOL}|{session}|{kind}|'", get(SEQ), "'|AAC_TITLE|'", f'{MESSAGE}.GetTitle',
                 "'|AAC_TEXT|'", f'{MESSAGE}.GetDescription', "'|AAC_END| '", PAD])


def advance(go: str) -> str:
    """La secuencia avanza con cada publicación (la compañera descarta el reenvío del emisor)."""
    rolled = f"Select_CString(EqualTo_string({get(SEQ)}, '{'n' * SEQ_LIMIT}'), 'n', Concatenate({get(SEQ)}, 'n'))"
    return set_value(SEQ, f'Select_CString({go}, {rolled}, {get(SEQ)})')


def toast_widgets(session: str) -> str:
    """Productor del toast visible, dentro de la raíz notifications_toasts (visible solo con mensaje)."""
    go = "GetVariableSystem.HasValue('aac_nt_toast_go', 'yes')"
    statements = '\n'.join((
        set_value('aac_nt_toast_now', join([f'{MESSAGE}.GetTitle', "'|'", f'{MESSAGE}.GetDescription'])),
        set_value('aac_nt_toast_go', f"Select_CString(And(Not(EqualTo_string({get('aac_nt_toast_now')}, "
                                     f"{get('aac_nt_toast')})), And({EMPTY}, Not(EqualTo_string({get('aac_nt_toast_now')}, '|')))), "
                                     f"'yes', '')"),
        advance(go),
        set_value(OUTBOX, f'Select_CString({go}, {wire(session, "toast")}, {get(OUTBOX)})'),
        set_value('aac_nt_toast', f"Select_CString({go}, {get('aac_nt_toast_now')}, {get('aac_nt_toast')})")))
    return f'''widget = {{ name = aac_nt_toast size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, ToastMessageHandler.HasMessage)]"
        datacontext = "[ToastMessageHandler.GetMessage]"
        {tick('aac_nt_toast', statements, '0.25')}
    }}'''


def feed_key() -> str:
    """Clave de una entrada del feed: época, llegada, título, descripción y mensajes agrupados."""
    return join(["'aac_nt_k_'", get(EPOCH), "'|'", f'{MESSAGE}.GetArrivalDate.GetString', "'|'", f'{MESSAGE}.GetTitle',
                 "'|'", f'{MESSAGE}.GetDescription', "'|'", f'IntToString({MESSAGE}.GetConsolidationCount)'])


def feed_widgets(session: str) -> str:
    """Productor de cada entrada del feed (su propio modelo), dentro de notifications_message_feed."""
    go = "GetVariableSystem.HasValue('aac_nt_feed_go', 'yes')"
    known = f"GetVariableSystem.HasValue({KEY}, 'yes')"
    statements = '\n'.join((
        set_value('aac_nt_key', feed_key()),
        set_value('aac_nt_feed_go', f"Select_CString(And({WARM}, And(Not({known}), {EMPTY})), 'yes', '')"),
        advance(go),
        set_value(OUTBOX, f'Select_CString({go}, {wire(session, "feed")}, {get(OUTBOX)})'),
        # Publicada, o presente durante el calentamiento: ya conocida. Ocupado el buzón, se reintenta.
        f'on_finish = "[GetVariableSystem.Set({KEY}, Select_CString(Or({go}, Not({WARM})), \'yes\', '
        f'GetVariableSystem.Get({KEY})))]"'))
    return f'''widget = {{ name = aac_nt_feed size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, {DYNAMIC})]"
        datamodel = "[MessageFeedHandler.GetItems]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            visible = "[Not(FeedMessageItem.IsSetToDelete)]"
            widget = {{ name = aac_nt_feed_item size = {{ 1 1 }} alwaystransparent = yes
                datacontext = "[FeedMessageItem.GetPlayerMessageItem]"
                {tick('aac_nt_feed_item', statements, '0.25')}
            }}
        }} }}
    }}'''


def warm_widget() -> str:
    """En el HUD: al crearse la partida y al cerrar el menú de pausa, época nueva y un segundo de calentamiento."""
    epoch = f"Select_CString(EqualTo_string({get(EPOCH)}, '{'e' * SEQ_LIMIT}'), 'e', Concatenate({get(EPOCH)}, 'e'))"
    reset = '\n'.join((
        set_value('aac_nt_warm', "''"),
        set_value(EPOCH, epoch),
        # Misma forma que la marca de las entradas: nombre leído de otra variable.
        set_value('aac_nt_dyn_name', "'aac_nt_dyn'"),
        f'''on_finish = "[GetVariableSystem.Set({get('aac_nt_dyn_name')}, 'yes')]"''',
        set_value('aac_nt_dyn_ok', "Select_CString(GetVariableSystem.HasValue('aac_nt_dyn', 'yes'), 'yes', '')")))
    return f'''widget = {{ name = aac_nt_warm size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, Not(IsPauseMenuShown))]"
        state = {{ name = aac_nt_warm_reset trigger_on_create = yes duration = 0.01 next = aac_nt_warm_wait
            {reset}
        }}
        state = {{ name = _show duration = 0.01 next = aac_nt_warm_reset on_finish = "[NOP]" }}
        state = {{ name = aac_nt_warm_wait duration = 1 {set_value('aac_nt_warm', "'yes'")} }}
    }}'''


def adapt_hud(source: str, session: str) -> str:
    """Productores en las raíces del toast y del feed; calentamiento en meta_info."""
    tree = parse(source)
    toasts = [b for b in tree.children if b.kind == 'notifications_toasts']
    feeds = [b for b in tree.children if b.kind == 'notifications_message_feed']
    meta = [b for b in tree.children if b.get('name') == 'meta_info']
    if len(toasts) != 1 or len(feeds) != 1 or len(meta) != 1:
        raise ValueError('Raíces nativas del toast y del feed de mensajes no reconocidas.')
    return apply_edits(source, [
        (toasts[0].closing, toasts[0].closing, '\n' + toast_widgets(session)),
        (feeds[0].closing, feeds[0].closing, '\n' + feed_widgets(session)),
        (meta[0].closing, meta[0].closing, '\n' + warm_widget())])


def verify_templates(source: str) -> None:
    """Contrato con hud_notification_templates.gui: contextos que los productores usan."""
    for marker in TEMPLATE_MARKERS:
        if marker not in source:
            raise ValueError(f'Avisos nativos no reconocidos: {marker}')


def build(game: Path, hud: str, session: str) -> str:
    verify_templates((game / 'game/gui/hud_notification_templates.gui').read_text(encoding='utf-8-sig'))
    return adapt_hud(hud, session)


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol=PROTOCOL, kinds=list(KINDS), interrupt=False,
                sources={'toast': 'notifications_toasts (ToastMessageHandler)',
                         'feed': 'notifications_message_feed (MessageFeedHandler.GetItems)'},
                reread='messages_sheet (tecla M, Registro de mensajes)')
