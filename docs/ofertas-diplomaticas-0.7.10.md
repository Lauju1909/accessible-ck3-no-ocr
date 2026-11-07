# Ofertas diplomáticas de la barra superior — 0.7.10

Pedido del jugador (7 de noviembre de 2026, dos capturas): «El juego reprodujo un sonido, pero no se anunció nada en el lector
de pantalla. Tampoco encontré nada en la vista de mensajes recientes». Tras la investigación: «Sí, añádelo».

Estado: **implementado y comprobado técnicamente** (`test_suggestions_panel`, 20 pruebas, y los módulos de hojas que comparten
la compañera); **probado en parte por el jugador** (sesión 20bae2bb, abajo).

## Investigación (sesión 2912bec7)

- El juego corrió del 7 al 18 de noviembre de 874 (05:40:58–05:41:04) y el jugador pausó. No llegó ningún toast ni entrada del
  feed: no hubo AACNT1, la sonda AACZ1 decía `avisos=dinamica1 calentado1` toda la sesión y el Registro de mensajes del juego
  estaba vacío (también en la captura).
- Las dos alertas (rombos) coincidían con las que leía el mod («Reclutar un puesto en la corte», «Heredero soltero»).
- En la barra superior había además un **círculo verde con espadas cruzadas**: un elemento de `InGameTopbar.GetDiplomaticItems`
  (comentario nativo «Diplomatic offers», plantilla `notifications_alerts` de `hud_notification_templates.gui`). Su estado
  `when_added` reproduce `sfx_ui_notifications_topbar_diplomacy`. No son mensajes, así que no salen en el registro, y el mod no
  los leía.
- No se pudo saber qué oferta era: `message.log` está en búfer y se corta a las 05:40:37. Las espadas cruzadas son el icono de
  guerra de `diplomatic_icons.dds`.
- Descartado: «A Spouse reached Lifestyle Rank 1» (05:41:01) es de cualquier cónyuge consejero del mundo; si fuera del jugador
  habría dejado un `msg_spouse_task_good` en el registro.

Tipos de oferta según la localización (`core_l_spanish.yml`):

| Tipo | Texto (GetTooltip) | Clic | Clic secundario |
| --- | --- | --- | --- |
| Respuesta pendiente a una interacción | `INTERACTION_REPLY_ITEM`: interacción y «Remitente: …» | abrir | **rechazar** o descartar |
| Compromiso que ya puede casarse | `BETROTHAL_ACTION_ITEM` | abrir | **romper el compromiso** |
| Fin de guerra | resumen | ver el resumen de guerra | descartar |
| Resultado de batalla | `END_OF_COMBAT_ACTION_ITEM`: «¡Victoria!»/«¡Derrota!» y la batalla | ver los resultados | descartar |

Por eso **Supr no hace nada** en esta categoría: el clic secundario no es un simple descarte.

## Cambios

- **Panel de Pistas (Tab): tercera categoría «Diplomacia, N»** (Av Pág desde Alertas), con los widgets en `ingame_topbar`
  (`suggestions_panel.diplomacy_widgets`), como las alertas. Cada fila: el tooltip del juego y, si quedan menos de 30 días (la
  cuenta atrás que dibuja el juego), «Quedan N días» / «Queda 1 día». Las ocultas (`IsVisible` falso) y las que salen
  (`IsRemoving`) se saltan. Sin ofertas: «Ningún aviso diplomático».
- **Mayús+V**: el tooltip y `GetTimeoutDesc` («Será rechazado automáticamente el …»).
- **Intro**: `DiplomaticItem.OnClick` («Activada»). Si abre una ventana sin lectura, el panel avisa como con las pistas.
- **«Nuevo aviso diplomático»** en Campaña al subir el número de ofertas (`notifier`, aviso `newdiplo`), con la misma calma,
  calentamiento de 4 s y buzón que «Nueva alerta».
- Compañera: las filas del panel con varias líneas se leen como frases («Llamada a las armas. Remitente: Jarl Ivar. Quedan 12
  días»; `character_sheet_model.LINES`).
- Contrato con la plantilla nativa (`verify_templates`): `GetDiplomaticItems`, `IsVisible`, `OnClick`, `IsRemoving` y
  `DIPLOMATIC_ITEM_TOOLTIP`.

## Qué comprobar en el juego

1. Con una oferta en la barra: Tab, Av Pág dos veces, «Diplomacia, N» y la oferta con su remitente; Mayús+V con la fecha.
2. Intro abre la oferta (una propuesta debería leerse con la hoja de propuestas).
3. Cuando llega una oferta nueva con el juego corriendo, se oye «Nuevo aviso diplomático».
4. Sin `protocol_error` ni `console.cpp:1245`; sin errores del mod en `error.log`.

## Riesgos

- Ningún texto de `GetTooltip` se ha visto aún en el registro: el formato real (saltos de línea, iconos) se comprobará en la
  prueba.
- El aviso cuenta ofertas: si una sale y otra entra entre dos pulsos de 0,5 s, no se anuncia (igual que las alertas).

## Prueba del jugador (sesión 20bae2bb, partidas de las 06:16 y las 23:40 del 7 de noviembre)

- La oferta era una batalla ganada. Tab y Av Pág dos veces dijeron «Diplomacia, 1. ¡Victoria! Batalla de Ailech.». El
  tooltip llega como `#T ¡Victoria!#!`, un salto de línea y la batalla, y la compañera lo limpia bien.
- Intro dijo «Activada.» y abrió el resumen de batalla del juego, que el mod no leía. Las flechas siguieron leyendo el panel.
  Se hace accesible en 0.7.11 ([resumen-batalla-0.7.11.md](resumen-batalla-0.7.11.md)).
- Sin `protocol_error` ni `console.cpp:1245`; sin errores del mod en `error.log`.
- Sin probar: «Nuevo aviso diplomático» (la partida estuvo en pausa) y una oferta con remitente y días.
- Las pruebas de versión (`test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe`) seguían en 0.7.9;
  se corrigen en 0.7.11.
