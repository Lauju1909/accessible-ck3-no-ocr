# Campaña 0.2.5: foco de campaña, reloj sincronizado y liberación del teclado

Estado: **implementado y comprobado técnicamente; pendiente de instalación y
prueba física.** CK3 seguía abierto (PID 37852); no se cerró, no se instaló y
no se reiniciaron registros.

## Prueba del jugador con 0.2.4

Sesión instalada `a3ab8baa-e7c6-4536-b115-2059ce4644b3`, run
`021e45a9-1c11-4691-9d50-85e1fa8e5e4e`. Dos partidas de 1066 en el mismo proceso.

**Transporte confirmado:** cero errores `console.cpp:1245` (16 en 0.2.3). Cada
mensaje aparece dos veces en `debug.log` por el reenvío previsto; la compañera
descarta el duplicado.

**Partida 1, sin evento (23:51:07–23:51:33):**
- El jugador confirma que Z, X, Shift+Z y Espacio se anuncian.
- Los valores llegan con un paso de retraso: tras X, `AACT1` revisión 2
  (`speed_up`) informa velocidad 3 y la siguiente Z informa 4. Las pausas
  alternan igual (revisiones 10–13). La lectura fija a 0,05 s del callback
  ocurría antes de que el motor aplicara el cambio.
- No se publicó «Campaña».

**Partida 2, con La Contienda ibérica (23:53:07):**
- `campaign>event`, título, descripción y opción leídos correctamente.
- Intro sobre «¡Asumir el destino!» a las 23:53:19. Después no llega ningún
  mensaje del juego. La compañera siguió en modo evento y absorbió Shift+Z,
  Espacio, R y 1 (`blocked_event_background`, `event_key_blocked`): bloqueo
  total percibido por el jugador.
- Al revisar, CK3 respondía, pero ocupaba unos 19,6 GB de memoria privada. No se ha
  atribuido a ninguna causa; vigilar en la próxima prueba.

## Causas

1. **«Campaña» no se ha publicado nunca (0.2.1–0.2.4).** El ciclo de foco en
   `meta_info` exigía `TimelineWidget.ShouldBeVisible`. El volcado
   `runtime/probe/logs/data_types/data_types_uncategorized.txt` registra
   `TimelineWidget` como **tipo**, no como función global (a diferencia de
   `GetCurrentGameSpeed` o `IsManuallyPaused`); solo existe en el contexto de
   la raíz nativa `timeline_widget`. En `meta_info` la condición nunca era
   cierta: no había foco inicial, no se limpiaban `aac_event_seen_*` y no se
   volvía tras un evento. La hipótesis de 0.2.4 (widget compartido con el
   emisor) no era la causa.
2. **Reloj desfasado:** la publicación leía velocidad y pausa a tiempo fijo.
3. **Bloqueo total:** la protección de teclado de la compañera dependía de un
   «Campaña» que nunca llegaba.

## Cambios

- `tools/campaign_clock.py`
  - Latido `aac_timeline_alive` desde el contexto del reloj (dentro de
    `timeline_widget`), solo cuando `TimelineWidget.ShouldBeVisible`.
  - Cada receptor captura antes de la acción nativa la velocidad y la pausa
    manual (`aac_clock_before_*`); la acción original se conserva intacta.
  - La publicación sondea cada ~0,06 s y publica cuando el estado observado
    cambia; en los extremos (velocidad 5 al subir, 1 al bajar) y en Shift+Z,
    de inmediato; si no cambia (por ejemplo, pausa por evento), tras unas 16
    comprobaciones (~1 s).
- `tools/event_accessibility.py`: el ciclo de foco convierte el latido en
  `aac_campaign_owner` y lo consume; `meta_info` ya no usa `TimelineWidget`.
  El menú principal limpia también estas variables.
- `companion/event_model.py` y `companion/main.py`: `EventActivationWatch`.
  Tras Intro sin modificadores sobre una opción activable, si en 3 s no llega
  ningún mensaje más reciente, la compañera deja de absorber teclas, registra
  `event_activation_unconfirmed` y anuncia «No se confirmó el regreso a la
  campaña. El teclado queda libre.». Cualquier mensaje nuevo restablece la
  protección. El bloqueo del fondo en la GUI sigue gobernado por
  `aac_campaign_focus`.
- Versión 0.2.5-experimental.

## Pruebas

- Reloj: espera hasta que cambien la velocidad y la pausa, publica de inmediato
  en los extremos, publica tras la espera máxima si el estado no cambia, y el latido solo
  se emite con la línea de tiempo visible. El orden de las acciones queda así:
  primero la captura, luego la acción nativa y después la solicitud.
- Campaña: sin latido no hay foco y `meta_info` no contiene `TimelineWidget`;
  con latido se publica «Campaña»; un evento cerrado vuelve a «Campaña» con
  nueva generación; un evento abierto conserva el foco.
- Compañera: liberación tras 3 s sin mensajes, restablecimiento con mensaje
  nuevo y prueba integrada con `main.run`.

Resultado: 321 pruebas Python aprobadas; 25 de instalación aislada aprobadas
(`runtime/dev-install-tests/45472c9e-0ca4-41f4-9ec3-452c7937d271`). Generación
en `out/dev-builds/transport-0.2.5`: `hud.gui` tiene una sola llamada a consola
y `TimelineWidget` solo aparece dentro de `timeline_widget`.

## Criterio de la próxima prueba

1. Al empezar sin evento se oye «Campaña».
2. X tras velocidad 3 dice «Velocidad 4»; Espacio dice el estado resultante.
3. Con La Contienda ibérica, Intro sobre la opción devuelve «Campaña» y
   Shift+Z responde. Si se oye «No se confirmó el regreso…», revisar el registro.
4. Sin `console.cpp:1245` en `error.log`. Anotar la memoria de CK3.

## Prueba del jugador (run 976f5313, sesión 4ce9b386)

El jugador no encontró fallos. Registro: «Campaña» al empezar sin evento; X/Z
y Shift+Z con el valor ya aplicado; con la Contienda ibérica, tras Intro llega
«Campaña» en 3 s y Shift+Z responde; sin `event_activation_unconfirmed` ni
errores de protocolo.

En observación: de cuatro Espacios rápidos (15:25:54–15:26:08 UTC), uno no
se anunció y otro llegó 7 s tarde. El jugador lo atribuye a un retraso de CK3;
no se ha confirmado la causa (sin marcadores de entrada no se sabe si el
callback llegó). También: 11 errores «Ventana AACD1 inválida» al volver al
menú desde la campaña (solo diagnóstico) y un error console.cpp:1245 en Nueva
partida (emisores del menú, sin mensaje perdido observado).
