# Corrección del escaneo de selección — 0.1.10

## Evidencia del fallo

Sesión del jugador `b1ed1e3e-688d-4757-8598-3348a4d71bba`, versión instalada 0.1.9-experimental. Tres pulsaciones de Intro sobre grupos, dos sobre escenarios y una sobre Duque Bratislao alcanzaron `bookmarks_confirm_guard`. Los tres contadores `collection_activate_*` permanecieron en cero. Las filas recibidas conservaron 1066 y `bm_1066_rags_to_riches` seleccionados y ningún personaje seleccionado. El resumen posterior seguía siendo «Del arroyo al trono». Intro sobre resumen se bloqueó y Atrás regresó al menú.

## Causa y cambio

En `tools/bookmark_accessibility.py`, el callback de cada fila llenaba `aac_collection_pending` antes de actualizar `aac_col_seen`. Ambos usaban `row_gate`, que exige el buzón vacío. La primera escritura invalidaba la condición de la segunda: el contador permanecía en `c0`, no se resolvía una identidad enfocada y `aac_col_activation_ready` no se habilitaba.

0.1.10 actualiza primero las ranuras, validez, selección observada y contador; después publica el mensaje y avanza la fase. Se mantienen el atajo fijo y la cesión por `enabled`, los callbacks nativos y las protecciones de Empezar y Alt+C.

## Verificación técnica

Comprobación local: 74 pruebas Python y 19 pruebas de instalación aislada aprobadas; `git diff --check` sin errores de espacios.

Instalada mediante `dev_install.bat` con CK3 cerrado. Manifiesto: `0.1.10-experimental`, sesión de payload `dd66b5ce-a4b1-4c5c-96ea-cb6a31747dd5`. SHA256 de `frontend_bookmarks.gui` instalado, idéntico al generado: `0AB06E55259527F0B45FE67942AE38ACBF8ECD7F924EEE739F74AF6ECA23CB3B`. No se arrancó el juego durante esta corrección.

`tests/test_collection_scan.py` ejecuta secuencialmente las expresiones generadas por `scan`, usando las filas observadas de la sonda 51a70912. Sustituye las consultas nativas de datos por sus valores registrados; no simula el despacho físico de CK3. Falló con `c0 != c1` en grupos, escenarios y personajes antes del cambio y pasó después. Comprueba el escaneo completo, filas ocultas, identidad enfocada, habilitación exclusiva y ausencia de doble conteo al repetir un callback.

## Confirmación del jugador

El jugador confirmó «Funciona» en la sesión `f02d457e-d591-4afa-a468-a86eddf488b9`, con 0.1.10-experimental, teclado físico y lector. El registro contiene dos callbacks de `collection_activate_groups`, dos de `collection_activate_scenarios` y uno de `collection_activate_characters`; todos avanzan exactamente uno por pulsación. Las vistas posteriores del motor muestran la transición de no seleccionado a seleccionado para 867, 1178, «Espadas de la fe» y `bm_1178_swords_of_faith:c_harran`. El primer escenario confirmado ya había quedado seleccionado al cambiar de grupo, pero su callback nativo también se ejecutó una sola vez.

El resumen cambió de «Del arroyo al trono», 1066, a «Comienzos humildes», 867, y después a «Espadas de la fe», 1178. La captura aportada coincide con este último estado y muestra a Muzaffar al-Din Gökböri. `bookmarks_confirm_guard` recibió una sola llamada, exclusivamente sobre el resumen; ninguna activación de colección cayó en el bloqueador. Atrás regresó a Nueva partida en los dos recorridos y no se inició campaña.

Las 58 salidas Tolk fueron aceptadas, `reader.stderr.txt` quedó vacío y no aparecen errores del mod (AAC) en `error.log`. La evidencia estructurada está en [validacion-jugador-0.1.10.json](evidencia/validacion-jugador-0.1.10.json).

Límites: no se probó Escape, repetición automática manteniendo Intro ni el comienzo de campaña. La sesión confirma selección y protección de Empezar, no fichas de personaje ni pantallas posteriores.
