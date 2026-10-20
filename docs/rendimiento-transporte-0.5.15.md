# Rendimiento del transporte en 0.5.15

El jugador pidió más fluidez («menos lagging»). La investigación del 21 de octubre de 2026 midió la compañera y la sesión de campaña c8ccdfbc (20 de octubre):

- **La compañera no es el cuello de botella.** Una vuelta de sondeo sin datos cuesta 0,3 ms; decodificar un mensaje de ~8 KB, 0,05 ms; la espera media entre sondeos (`sleep(0.025)`) es 12,5 ms.
- **De la pulsación a la voz**: entre 46 y 515 ms (flecha arriba en F1, 46 ms; flecha abajo, 110 y 422 ms; Escape → «Campaña.», 515 ms). Casi todo el tiempo se va antes de que el mensaje llegue a `debug.log`.
- **Cada mensaje llevaba 8.192 «x» de relleno** (43 mensajes ocuparon 354 KB), y el reenvío automático lo duplicaba. Peor: cada productor concatenaba el relleno en cada latido aunque no tuviera nada que enviar, porque `Select_CString` no cortocircuita.

La sincronización de OneDrive del perfil queda fuera por decisión del jugador.

## Cambios

### 1. Emisor con enfriamiento (`event_accessibility.campaign_emitter`)

Antes, el emisor solo podía emitir dentro de una ventana de 100 ms de cada pulso de 200 ms (de 0 a 200 ms de espera por mensaje, más en ráfagas). Ahora:

- Un reloj libre de 0,05 s (`aac_console_clock_wait`/`aac_console_clock_step`) cuenta los pasos desde el último comando en `aac_console_age` (letras «c», saturado en 10).
- Con 5 pasos, `aac_console_ready` = `yes`: han pasado al menos 0,2 s desde el último comando (el primer paso tras emitir llega entre 0 y 0,05 s después), la separación que evita `console.cpp:1245`. El emisor se ve en cuanto hay un buzón lleno y emite al instante.
- Al emitir se vacían `aac_console_age`, `aac_console_ready` y `aac_console_quiet`: el enfriamiento empieza con el comando.
- El reloj nunca se detiene: ningún estado del emisor puede quedarse bloqueado (no hay bandera que dependa de un `_show` para borrarse).

### 2. Relleno añadido solo al emitir

Los productores de campaña (reloj, eventos y transición a evento, provincias, resumen, avisos, sonda AACZ1, sonda de acantonamiento, avisos de Pistas y todas las hojas de `sheet_engine`) terminan ahora en `|AAC_END|`. El emisor llama a `ExecuteConsoleCommand(Concatenate(wire, CONSOLE_PAD))`, así que el texto de 8 KB se construye una vez por comando y no en cada latido de cada productor. Se eliminan las variables que guardaban el relleno (`<prefijo>pad` de las hojas, `aac_summary_pad`); `aac_sg_npad` pasa a `aac_sg_nready` (`yes`), porque los avisos de Pistas la usaban como marca de constantes listas.

`CONSOLE_PAD` sigue en 8.192 bytes. Reducirlo es el siguiente experimento: el relleno es lo que obliga a CK3 a volcar la línea al archivo, y uno demasiado corto retrasaría los mensajes en vez de acelerarlos. Con la medición del punto 4 se puede probar 4.096 y comparar la latencia «juego».

El menú (`shortcut_diagnostics.transport()`, lobby, partidas guardadas) conserva su emisor y su relleno: no se ha tocado.

### 3. Reenvío diferido

El último mensaje se reenvía una vez (la consola no informa del rechazo), pero solo tras 0,5 s de silencio (`aac_console_quiet`, 10 pasos). Antes salía en el pulso siguiente y una pulsación inmediata esperaba otro pulso. Un mensaje nuevo siempre tiene prioridad sobre el reenvío.

### 4. Medición por etapas

- `Recorder.write` añade `perf` (`time.perf_counter`, submilisegundo) a cada registro de `reader.jsonl`; `monotonic` solo distingue 15,6 ms en Windows.
- El hook de teclado añade `input_perf` a cada `key_input`.
- Cada bloque leído de `debug.log` con mensajes produce `log_chunk` (`read_perf`, `bytes`, `messages`, `decode_ms`, que incluye todos los receptores).
- `tools/latency_report.py <reader.jsonl> [--debug-log <debug.log>] [--rows]` cruza cada pulsación con el primer bloque y la primera voz antes de la pulsación siguiente: latencia «juego» (pulsación → debug.log), «compañera» (debug.log → voz) y total, con mediana, p90 y máximo. Con `--debug-log` cuenta los mensajes AAC, sus bytes y los `console.cpp:1245`.

## Verificación

- **Comprobado técnicamente**: `CampaignTransportTests` (prioridad, enfriamiento de 5 pasos, reloj saturado, reenvío tras 10 pasos, relleno solo en el emisor) y `test_latency_report`. Módulos afectados ejecutados; la suite completa no se ha ejecutado (el jugador lo pidió así).
- **Pendiente del jugador**: una sesión normal de campaña (F1, eventos, Escape, reloj). Revisar `latency_report.py` contra la sesión c8ccdfbc y buscar `console.cpp:1245` en `debug.log`. Si aparece algún rechazo, subir `CONSOLE_READY` a 6 pasos.

## Primera sesión del jugador (c3a2fd22, 21 de octubre de 2026)

`latency_report.py` sobre F1 con flechas, Shift+Z y Escape:

- Juego (pulsación → debug.log): 19 medidas, mediana 260 ms, p90 378 ms, máximo 478 ms.
- Compañera (debug.log → voz): mediana 1 ms, máximo 4 ms.
- `console.cpp:1245`: 0. Ningún error de GUI del mod; `error.log` solo trae errores de script del juego (intrigas de la IA).
- 58 mensajes AAC: 26 de la sonda de ventanas (AACZ1) y 16 de F1.

**Causa encontrada**: la sonda de ventanas (`main_tab_sheet.window_probe`, diagnóstico que no se oye) incluye el cursor de la hoja y su latido lo veía antes de que F1 tuviera listo su mensaje. Salía primera en casi cada pulsación, y F1 esperaba detrás los 0,2 s de enfriamiento. **Corrección**: los buzones de `QUIET_OUTBOXES` (la sonda) solo salen tras 0,5 s de silencio, igual que el reenvío, y por delante de él. Prueba `test_window_probe_waits_for_silence_and_never_takes_the_navigation_turn`. **Pendiente**: reinstalar y repetir la medición.

## Segunda sesión, con la sonda en silencio (42901441, 21 de octubre de 2026)

- Juego: 66 medidas, mediana 179 ms (antes 260), p90 375 ms, máximo 733 ms (Escape → «Campaña»). Compañera: mediana 1 ms. `console.cpp:1245`: 0.
- 108 mensajes AAC: 64 de F1 y 23 de la sonda, que ya no se intercala entre las pulsaciones (solo sale en los silencios).
- Muchas flechas y cambios de categoría responden en 40–110 ms. Un tramo de flechas (05:32:40–05:32:50) se queda en 320–385 ms con mensajes de F1 separados 0,4–0,5 s, sin sonda ni reenvío delante: ese tiempo es de la ficha (cadena de estados y latidos de `sheet_engine`) antes del buzón, no del emisor.
- Sin errores de GUI del mod ni bloqueos; cierre normal («Quit from inside game»). `FRONTEND_CONTINUE_TT` (54 veces en el menú principal) y `court_scene_manager` ya aparecían antes y no dependen del transporte.

**Siguiente paso**: medir dentro de la GUI cuánto tarda la ficha en llenar su buzón (por ejemplo, la edad del reloj del emisor cuando llega un mensaje) para separar el trabajo de la ficha del de los fotogramas.
