# Diagnóstico y corrección de Tolk — 2026-09-23

**Incidencia histórica resuelta; estado contextualizado el 2026-09-29.** La carga corregida y la lectura de las once opciones del menú fueron confirmadas posteriormente por el jugador, como se detalla al final. La integración de voz no es el bloqueo actual: se investiga el despacho de Intro/Escape en la bienvenida. Véase [estado actual](estado-y-herramientas-2026-09-29.md).

En la incidencia original, el jugador comunicó sonido de opción al pulsar Arriba/Abajo, sin voz. Se inspeccionó la sesión `aac-dev-logs/84090c4f-d42d-4cd5-a865-7aa9ad771487` del perfil real.

## Observación

- La compañera estaba ejecutándose y recibía datos del menú en primer plano: 21 instantáneas y 21 llamadas a `Tolk_Output`, todas con retorno `false`.
- La detección inicial de lector devolvió `null`; `reader.stderr.txt` estaba vacío.
- La lista de módulos del proceso de la compañera contenía `Tolk.dll`, pero no `nvdaControllerClient64.dll`. NVDA estaba abierto.
- Los hashes de ambas DLL instaladas coincidían con los binarios del proyecto ya validados por el usuario. No era una sustitución ni corrupción de esas DLL.
- Persisten los errores `console.cpp:1245` y las revisiones avanzan de dos en dos durante las entradas del usuario. El problema de duplicación de navegación es independiente de esta corrección de voz.

## Causa y cambio

La compañera cargaba Tolk por ruta absoluta dentro de `os.add_dll_directory`, pero esa operación no hizo que la carga interna del enlace NVDA llegase a completarse en el proceso observado.

Se reprodujo el caso sin enviar audio: con la carga anterior, `Tolk_DetectScreenReader` devolvió `null`; precargando `nvdaControllerClient64.dll` por su ruta absoluta antes de `Tolk_Load`, devolvió `NVDA`. Se utilizó el mismo par de binarios.

`companion/speech.py` ahora mantiene esa referencia durante el ciclo de vida de Tolk y registra `controller_loaded`. Detectar ningún lector y rechazar un anuncio generan diagnósticos explícitos. No se llama a las funciones de habla del controller client: toda la salida continúa exclusivamente a través de Tolk y SAPI sigue deshabilitado como alternativa automática.

## Verificación y despliegue

Pasan trece pruebas, incluidas dos nuevas: orden de carga/ciclo de vida en un único hilo y error explícito cuando falta el enlace. Además, el hilo real `Speech` detectó `NVDA` con las DLL locales y terminó correctamente, sin emitir un saludo de prueba.

La sesión del jugador ya había terminado cuando se iba a recargar la compañera; no se cerró su juego ni su lector. Se actualizó la instalación real mediante `dev_install.bat` y se verificó que el SHA-256 del `speech.py` instalado coincide con el del proyecto:

`F3F2E6D2458E83B05D3E8654175551C9A817461C1BCCAA2C298373F1E7FA32B3`

La detección y el despliegue quedaron comprobados técnicamente. Una sesión posterior confirmó llamadas aceptadas a Tolk desde navegación en vivo y la audición por el jugador.

La activación accesible sigue pendiente. Evidencia del diagnóstico original: `evidencia/diagnostico-tolk-2026-09-23.json`.

## Confirmación posterior del jugador

En la sesión `11344a0f-aa80-4566-9a8b-fbf30ee4a741` hubo 20 anuncios aceptados y ninguno rechazado. El jugador confirmó que oía varias opciones; esa sesión permitió aislar el salto sistemático del cursor. Tras corregirlo, la sesión `41a3011f-10ab-4926-9fcd-6d262e4e3632` produjo 32 anuncios aceptados y ninguno rechazado. El jugador confirmó las once opciones y el anuncio automático inicial. Evidencia: `evidencia/opciones-omitidas-2026-09-23.json` y `evidencia/validacion-jugador-menu-2026-09-23.json`.
