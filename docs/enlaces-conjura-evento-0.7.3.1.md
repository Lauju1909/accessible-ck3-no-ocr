# Opción de evento bloqueada por el enlace a una conjura — 0.7.3.1

Pedido del jugador (6 de noviembre de 2026, captura del evento «Una conjura en la corte»): «Hay un bug que me impide avanzar en el
juego. No puedo elegir una opción del evento».

## Causa (run 258d1d40)

La única opción del evento traía en su tooltip un enlace a la conjura descubierta:
`\x15L; \x15TOOLTIP:SCHEME,16777772 \x15TOOLTIP:SCHEME,16777772 Asesinato\x15! Cacique Cathalán`. `collection_model._clean_description`
solo retiraba los enlaces de personaje, cultura, título, provincia y rito; el `\x15` de `TOOLTIP:SCHEME` quedaba y la compañera rechazaba el
mensaje AACE1 («Descripción de colección con caracteres de control»). Se oía «No se pudo leer este elemento del evento» en cada flecha.

El bloqueo lo produce una protección deliberada: en un evento, `EventKeyGuard` absorbe Intro si el elemento enfocado no se pudo leer
(`can_activate` es falso con `event_read_error`), para que el jugador no elija una opción sin oírla. La opción nunca se leyó, así que ningún
Intro llegó al juego.

## Corrección

`collection_model._clean_description` retira los enlaces con id numérico de conjura (`SCHEME`) y, por si aparecen en otros eventos, de
artefacto, actividad y guerra (`ARTIFACT`, `ACTIVITY`, `WAR`), además de los que ya retiraba. Un tipo desconocido o un id 0 o no numérico
siguen siendo un error (`test_lobby_text`), para que un enlace nuevo se vea en el registro. Solo cambia la compañera; la GUI generada es la
misma.

## Pruebas

* `test_description_icons`: el texto real del evento se limpia a «• Se destapa la existencia de la conjura Asesinato Cacique Cathalán»; un
  artefacto con id se limpia; `SCHEME` con id 0 o no numérico sigue rechazándose. También `test_lobby_text`, `test_geography_text` y
  `test_events`.
* **Confirmado por el jugador (run cfee2bd9)**: el evento se lee entero («Opción 1 de 1. ¡Debemos detener a quien esté maquinando esto!» y
  «Consecuencias de la opción 1. • Se destapa la existencia de la conjura Asesinato Cacique Cathalán») e Intro eligió la opción (vuelta a
  Campaña). Sin errores del mod ni `console.cpp:1245`. El evento llegó durante la carga con CK3 en segundo plano y se leyó al volver
  (Alt+E), sin anuncio propio al aparecer.
