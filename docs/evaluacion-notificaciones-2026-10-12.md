# Evaluación: notificaciones del juego (toasts, mensajes y registro), 12 de octubre de 2026

Punto de partida: una captura del jugador con dos avisos que el lector no anunció:

- **«Grandeza de la corte aumentada»** (arriba, en el centro): es un *toast*.
- **«Orden militar católica fundada», 10 oct** (abajo a la derecha): es una entrada
  del *feed de mensajes*.

Solo investigación; no hay código. Fuentes: `game/common/messages/_messages.info`,
`common/message_filter_types`, `common/defines/graphic/00_graphics.txt`,
`gui/hud.gui`, `gui/hud_notification_templates.gui`, `gui/window_message_settings.gui`,
`gui/window_message_popup.gui`, `gui/shortcuts.shortcuts` y el volcado de tipos
`runtime/api-1.20.0.3-research/logs/data_types`.

## Cómo funcionan los mensajes en CK3

Un mensaje (`PlayerMessageItem`) se define en `common/messages` y lo lanza el guion
con `send_interface_message`. Cada **filtro** (`message_filter_types`) decide dónde
se muestra: `feed`, `toast` o `hidden`; el jugador lo cambia en Configuración de
mensajes (tecla **M**), donde también puede elegir **ventana emergente** y **pausa
automática** por filtro.

Todo mensaje expone lo mismo: `GetTitle`, `GetDescription`, `GetTooltip`,
`GetArrivalDate`/`GetDate`, `GetType` (`IsGood`/`IsBad`/`IsNeutral`, `HasFlag`),
`GetConsolidationCount`/`GetConsolidationNames` (mensajes agrupados) y los
iconos izquierdo/derecho (`GetLeftCharacter`, `GetRightTitle`…).

Hay cuatro superficies:

| Superficie | Dónde vive | Contexto | ¿Persiste? |
|---|---|---|---|
| **Toast** | raíz `notifications_toasts` de `hud.gui` | `ToastMessageHandler` (`HasMessage`, `GetMessage`, `DismissMessage`, `DismissAllMessages`) | **No.** Uno cada vez, cola interna; desaparece a los 11 s (`TOAST_MESSAGE_TIME_SHOWN`). El ratón encima lo retiene. |
| **Feed** | raíz `notifications_message_feed` | `MessageFeedHandler.GetItems` → `FeedMessageItem` | **Sí, temporal.** Cada entrada dura 120 días de juego (`MESSAGE_FEED_DAYS_SHOWN`) o hasta descartarla (clic derecho, Ctrl+Mayús+F todas). Entra una por segundo como mucho (`MESSAGE_FEED_DELAY`). |
| **Registro de mensajes** | `window_message_settings`, pestaña 2 «Registro de mensajes» (M) | `MessageSettingsWindow.GetMessageLogHistoryItems` → `MessageLogHistoryItem.GetMessage` | **Sí.** Los últimos 75 (`MESSAGE_HISTORY_LOG_MAX_MESSAGES`), con fecha, título y descripción; se pueden borrar uno a uno. |
| **Ventana emergente** | `window_message_popup` | `MessagePopup.GetMessage`, `Close` | Hasta cerrarla. Solo si el jugador asigna «ventana emergente» a un filtro. |

Las **alertas** de arriba (iconos «?», árbol, «10» de la captura) y las Pistas ya
están cubiertas (`suggestions_panel.py`, 0.3.1).

**Respuesta a la pregunta:** los toasts solo aparecen y desaparecen; el feed se
queda un tiempo; y el juego **sí guarda un historial** (el Registro de mensajes, 75
entradas). Por comprobar con una sonda: si el registro incluye los toasts y los
ocultos (lo esperable, pero no está escrito) y si sobrevive a guardar y cargar.

## Por qué el lector no los anunció

Es el mismo patrón que la carta de 0.3.9 (docs/lecciones-cartas-0.3.9.md), en
versión más extrema:

1. **No son ventanas.** No activan ninguna clase de ventana: no hay `AACW1` ni
   aparecen en la sonda AACZ1. No toman el foco ni existe ningún productor que
   escriba en un buzón. El emisor no tiene nada que enviar, así que no hay
   anuncio: silencio total, no un fallo.
2. **Sus contextos son locales.** `ToastMessageHandler` y `MessageFeedHandler` solo
   existen en sus raíces de `hud.gui` (como `ActionItemHandler` en Pistas), y
   `PlayerMessageItem`/`FeedMessageItem` solo dentro del `datacontext` del toast o
   del `item` del feed. Un lector colocado fuera evaluaría expresiones inválidas
   que, según la lección de 0.3.9, **se saltan en silencio**. Los productores
   tienen que ir dentro de esas raíces y de esos elementos.
3. **Visibilidad.** La raíz del toast solo es visible con `HasMessage` (y no en la
   barbería ni durante la sucesión pausada); la del feed, solo con
   `IsDefaultGUIMode` y sin menú de pausa. Un productor dentro no anima mientras
   la raíz está oculta: el feed se recupera al volver (sus entradas persisten),
   pero un toast mostrado con la raíz oculta se perdería. Hay que comprobarlo con
   una sonda.

## Propuesta (para decidir)

Cuatro piezas, de menos a más coste:

1. **Anuncio de toasts.** Productor en la raíz `notifications_toasts`: al cambiar la
   huella (título|descripción|fecha) escribe en un buzón propio; la compañera lo
   anuncia como aviso de Campaña sin mover el foco (como «Nueva pista»). El ritmo
   nativo ya lo limita (un toast cada vez, 11 s).
2. **Anuncio de entradas del feed.** Productor por `item` del feed, en un estado
   propio con el mismo disparador que la animación de llegada
   (`FeedMessageItem.ShouldShow`), sin tocar los estados nativos. Huella con
   `GetConsolidationCount` para anunciar también un mensaje agrupado que crece. La
   compañera descarta duplicados (los `item` se recrean al reaparecer la raíz).
3. **Hoja del feed** (navegable): título, fecha y descripción; Intro despliega
   (`Expand`), Supr descarta (`MarkToDelete`); Ctrl+Mayús+F (nativo) los descarta
   todos. Necesita un atajo de apertura.
4. **Hoja del Registro de mensajes** (M, pestaña 2): el historial completo para
   releer lo que se perdió, incluidos los toasts si la sonda lo confirma. La pestaña
   de ajustes (aparición y pausa automática por filtro) puede venir después: la
   **pausa automática** es útil para un jugador ciego.

Restricciones que aplican:

- Un **único emisor** (`campaign_emitter`): toasts y feed necesitan buzones
  propios en `OUTBOXES`. Pueden coincidir en el mismo pulso; el emisor envía uno y
  el otro espera, y no se pierde porque cada productor solo sobrescribe su propio
  buzón cuando cambia.
- El texto lleva enlaces y formato (`Los Orden del Temple`, `Papa Alexander II`):
  la limpieza de la compañera ya lo trata.
- `hud.gui` pesa ya 2,03 MB; dos productores pequeños no deberían notarse, pero una
  hoja más sí (unos 45 KB).

## Sonda previa recomendada

Antes de implementar, una sonda barata (AACZ1 o un buzón propio, retirada después)
que anote:

- la huella del toast visible y si la raíz está visible al llegar;
- el número de entradas del feed (`MessageFeedHandler.GetItems`) y si
  `HasQueuedMessages`;
- con M abierta en la pestaña de registro, si los toasts aparecen en él.

## Decisiones del jugador (12 de octubre de 2026)

1. Se anuncian **los dos**: toasts y entradas del feed.
2. Se lee **el título y la descripción**.
3. El anuncio va con **`interrupt=False`**: no corta lo que se está leyendo.
4. Para releer, se hace accesible **la ventana de la tecla M** (Registro de mensajes).
   No hay hoja propia del feed.

## Preguntas para el jugador (ya respondidas)

1. ¿Anunciar **toasts y feed automáticamente**, o solo uno de los dos?
2. ¿Qué se dice al llegar: **solo el título**, o título y descripción?
3. ¿El anuncio **espera** a que termine lo que se está leyendo, o lo **interrumpe**?
4. ¿Para releer: **hoja del feed**, **hoja del Registro de mensajes (M)**, o ambas?
   ¿Qué atajo para la del feed?
