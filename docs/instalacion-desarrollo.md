# Instalación de desarrollo

## Estado actual (0.9.1, 6 de diciembre de 2026)

Hay dos formas de instalar. Los pasos para el jugador están en [ESTADO.md](../ESTADO.md#instalar-jugar-y-desinstalar).

- **Desde el código fuente** (esta página): `dev_install.bat`, `dev_start.bat`, `start.bat` y `dev_uninstall.bat`, en la raíz del proyecto. Requieren el `python` del PATH, probado con 3.12, con numpy y Pillow. `dev_install.bat` genera el mod a partir de la copia de CK3 del jugador (unos 80 s, más la copia) y lo instala.
- **Con el paquete de una release**: `install.bat`, `start.bat` y `uninstall.bat` usan los mismos scripts en modo release, con su propio Python y el mod ya generado. `install.bat` comprueba la versión y los archivos contratados del juego y copia; no genera. Detalle en [release-local-0.9.1.md](release-local-0.9.1.md).

Cambios de 0.9.1 que afectan a los dos caminos:

- El juego se busca primero en las bibliotecas que declara Steam (registro y `steamapps\libraryfolders.vdf`) y después en `C:\Program Files (x86)\Steam\…` y `D:\SteamLibrary\…`. `-GameRoot` sigue sirviendo para otra carpeta.
- En modo release, los errores se dicen en una línea («Error: …») y los mensajes nombran `install.bat`.
- `tests/test-dev-install.ps1` pasa el primer caso (instalar, actualizar y desinstalar) y se detiene en el segundo («actualizar la sonda 0.3.8»: «Inventario de instalación incompatible»), un fallo previo a 0.9.1.

Lo que sigue es el historial de la instalación de desarrollo desde 0.1.x. Las versiones y recuentos de pruebas que cita son de su fecha; la sección «Archivos gestionados» sigue vigente.

**Actualización posterior: 0.1.8 instalada.** Corrige la navegación de colecciones y conserva las protecciones anteriores. [Pruebas, instalación y pendientes](navegacion-colecciones-0.1.8.md). Los estados de versión siguientes son históricos.

Los puntos de entrada son `dev_install.bat`, `dev_uninstall.bat` y `dev_start.bat`, en la raíz del proyecto. Se revisaron los scripts de Battle Brothers y Kenshi como referencia funcional; esta implementación es propia y usa las rutas y el formato de mods de CK3.

**Estado al 2026-09-29:** instalada **0.1.6 experimental** en el perfil habitual. El jugador confirmó con lector el cierre por Intro, resumen y retorno; Escape no fue probado en esa sesión. Los once archivos gestionados coinciden con el recibo. Véanse [entrega 0.1.6](cesion-atajos-0.1.6.md), [estado actual](estado-y-herramientas-2026-09-29.md) y [tutorial](tutorial-bienvenida.md). Los resultados anteriores se conservan como historial.

**Arranque separado de la instalación (2026-10-06).** `dev_start.bat` no genera, copia ni instala el mod. Ejecutar `dev_install.bat` una vez y después de actualizar el código. Para Alt+D, instalar con `dev_install.bat -CharacterProbe` antes de usar su iniciador. El arranque rechaza una variante distinta, archivos ausentes/modificados, cambios del contrato del juego o un mod desactivado, antes de reiniciar registros.

La identidad `session` del payload permanece estable entre arranques; `run_id` en `session.json` identifica cada ejecución. Los registros se vacían con CK3 cerrado y acceso exclusivo antes de lanzar procesos nuevos. No se regeneran GUI para cambiar la identidad. El resumen del manifiesto se lee con Python para evitar convertir sus 46,5 MB completos a objetos PowerShell.

Verificación: `powershell -NoProfile -File tests/test-dev-start.ps1` cubre 11 casos con procesos simulados y archivos reales aislados, incluidos dos arranques, conservación del payload y rechazos sin truncar logs. No equivale a una prueba física con NVDA. La comprobación de manifiesto y hashes del juego instalado tardó 0,85 s; no es el tiempo total del iniciador.
**Arranque real revisado el 2026-10-06.** A las 11:24 JST, `run_id` `06fd519f-e2ad-470e-aee2-61a97d1a7e37` abrió CK3 (PID 8944) y la compañera (PID 2712), conservando el payload `11bb04ed` de 0.1.51. La compañera empezó con offset cero, detectó NVDA y recibió el control Continuar del menú. `reader.stderr.txt` y `gui_warnings.log` están vacíos; no hay errores de protocolo/lector registrados. El juego perdió primer plano antes de publicar Continuar: este tramo no acredita un anuncio hablado ni navegación física. `error.log` repite el error de localización nativo `FRONTEND_CONTINUE_TT`, ya documentado en la revisión anterior de 0.1.51; no es un fallo nuevo del iniciador. Las 11 pruebas de arranque, 6 de registros y 25 de instalación pasan.
## Uso

Con CK3 cerrado:

```powershell
.\dev_install.bat
.\dev_start.bat
.\dev_uninstall.bat
```

Para ejecutar la sonda instalable de identidades y colecciones, con CK3 cerrado:

```powershell
.\dev_install.bat -CollectionProbe
.\dev_start_collection_probe.bat
```

Entrar en Nueva partida con el teclado y cerrar la bienvenida si aparece. La sonda publica una primera generación de grupos, escenarios y personajes, cambia una sola vez de escenario mediante el callback original y publica la colección reconstruida. No habilita Empezar ni llama a ninguna acción de inicio de campaña. Tras cerrar CK3, comprobar el resultado con:

```powershell
.\check_collection_probe.bat
```

El comprobador exige identidades visibles inequívocas, una única selección por generación, cambio real de escenario y ausencia de identidades de personaje arrastradas. El lanzador específico equivale a `dev_start.bat -CollectionProbe`. Para volver a la variante normal, ejecutar `dev_install.bat` y después `dev_start.bat`.

Si el comprobador indica que el mod instalado no contiene la sonda, se ha instalado la variante normal. Ejecutar `dev_install.bat -CollectionProbe` con CK3 cerrado instala la sonda; después `dev_start_collection_probe.bat` arranca el juego con el lector. El instalador de la sonda muestra ahora este mismo lanzador; antes recomendaba incorrectamente el arranque normal, que sustituía la sonda.

Son acciones alternativas según lo que necesites, no una secuencia para ejecutar seguida:

- `dev_install.bat`: verifica los hashes de la versión del juego, genera el mod desde la GUI local, copia la compañera y las dos DLL existentes y registra el descriptor en `dlc_load.json`. Repetirlo actualiza la instalación sin duplicar la entrada.
- `start.bat`: igual que `dev_start.bat`, pero arranca CK3 sin `-debug_mode` (sin las interacciones de depuración ni el modo depuración del juego). Comprobado en el run 8ff6b27b: el mod funciona igual.
- `dev_start.bat`: verifica la instalación existente y arranca CK3 directamente con `-debug_mode` y la compañera del lector. Usa el perfil habitual y sus partidas. NVDA debe estar abierto. No requiere pasar por el launcher.
- `dev_uninstall.bat`: retira los archivos que instaló y revierte su cambio de activación. Repetirlo cuando no existe una instalación gestionada no modifica nada.

Los tres rechazan la operación mientras hay un proceso CK3 abierto; no lo cierran. No necesitan elevación administrativa para una carpeta Documentos accesible al usuario. Los BAT propagan argumentos y códigos de salida; ante error mantienen la ventana abierta. `ExecutionPolicy Bypass` se aplica solamente al proceso PowerShell del BAT, sin cambiar la política guardada del sistema.

Rutas alternativas, por ejemplo para un perfil de desarrollo separado:

```powershell
.\dev_install.bat -GameRoot "D:\SteamLibrary\steamapps\common\Crusader Kings III" -UserDir "D:\pruebas\ck3"
.\dev_start.bat -GameRoot "D:\SteamLibrary\steamapps\common\Crusader Kings III" -UserDir "D:\pruebas\ck3"
.\dev_uninstall.bat -UserDir "D:\pruebas\ck3"
```

Usa el mismo `UserDir` para las tres acciones. Sin `UserDir`, instalación y arranque priorizan el perfil habitual de OneDrive si contiene un recibo gestionado; en otro caso Windows resuelve Documentos mediante su API. La desinstalación conserva su resolución por Documentos: indicar `UserDir` si corresponde al perfil alternativo. Las primeras pruebas solo comprobaron esa ruta en lectura; posteriormente se instaló allí el mod en el perfil habitual, verificado de nuevo el 2026-09-29.

## Archivos gestionados

Dentro de `Documentos\Paradox Interactive\Crusader Kings III`:

- `mod/alfreds-accessible-ck3/`: GUI generada, descriptor interno, contrato semántico, compañera y DLL locales bajo `aac-runtime/`.
- `mod/alfreds-accessible-ck3.mod`: descriptor de registro, con ruta absoluta al payload.
- `mod/alfreds-accessible-ck3/.aac-dev-install.json`: propietario, inventario SHA-256, ruta del perfil y datos necesarios para restaurar la configuración.
- `dlc_load.json`: se añade exclusivamente `mod/alfreds-accessible-ck3.mod` a `enabled_mods`, preservando los demás mods, DLC deshabilitados y campos adicionales.

El juego base queda en solo lectura. No se copian las DLL a sus binarios, no se modifica Steam ni la base de datos del launcher y no se editan partidas o preferencias. El launcher puede regenerar `dlc_load.json` al arrancar desde Steam: `dev_start.bat` comprueba que el mod siga activado y arranca directamente con los argumentos y la compañera necesarios. Si está desactivado, pide ejecutar `dev_install.bat`. Una instalación copiada no implica que arrancar por Steam vaya a iniciar esa compañera.

La desinstalación restaura exactamente los bytes previos de `dlc_load.json` si no hubo cambios ajenos. Si el jugador modificó después la lista, retira solo la entrada propia que añadió, conservando esos cambios, incluso después de reinstalar. Si el archivo no existía, lo retira cuando sigue siendo exclusivamente el creado por el instalador.

Se rechazan destinos ocupados sin manifiesto propio, inventarios desconocidos y archivos gestionados cuyo hash haya cambiado. No se sobrescriben ni borran modificaciones manuales. Los archivos ajenos dentro de la carpeta del mod se conservan. No hay borrados recursivos: únicamente se eliminan archivos del inventario y directorios conocidos que estén vacíos. Los enlaces/junctions se rechazan; las etiquetas de archivos de nube de OneDrive se admiten mediante consulta de metadatos del sistema.

Los errores de escritura activan una reversión de los archivos afectados. Si el sistema impide esa reversión se informa expresamente; no se promete recuperación automática ante apagados o terminación forzosa del instalador.

Los diagnósticos del arranque quedan en `aac-dev-logs/current/` dentro del perfil. Antes de iniciar CK3, `dev_start.bat` vacía `logs/debug.log`, `error.log`, `game.log`, `system.log` y `gui_warnings.log`, además de `current/reader.jsonl`, `reader.stderr.txt` y `session.json`. Solo se reinician esos archivos conocidos, con CK3 cerrado y tras obtener acceso exclusivo; una ruta enlazada o un archivo aún bloqueado impide arrancar. No se leen los logs completos en memoria. Las antiguas carpetas por identidad se conservan como evidencia, pero los nuevos arranques reutilizan `current` y no generan otra carpeta por sesión. Los payloads de construcción quedan en `out/dev-builds/` del proyecto. La desinstalación conserva ambos como evidencia. Python se inicia con `-B` para no generar cachés dentro del payload instalado.

## Verificación

Comprobado técnicamente el 2026-09-23 con Windows PowerShell 5.1, Python local y payload generado desde CK3 1.19.0.6. Pruebas en perfiles desechables dentro del proyecto:

```powershell
powershell -NoProfile -File tests/test-dev-install.ps1
```

Ocho casos aprobados: instalación/actualización/reversión exacta, perfil nuevo, cambios posteriores del jugador, archivos gestionados editados, destino ajeno/JSON inválido, inventario manipulado, reversión de una escritura fallida y rechazo de junctions. Incluye rutas con espacios y caracteres españoles. Evidencia del conjunto de pruebas en `runtime/dev-install-tests/` (una carpeta por ejecución).

Se comprobó también la sintaxis de los cuatro scripts PowerShell y un recorrido real de `dev_install.bat` → `dev_uninstall.bat` con una ruta que contiene espacios (`runtime/dev-entry-tests/0246f508-1e2a-415a-b1cd-b52d2e67ebc4`). Esa prueba detectó un conflicto de módulos al heredar el entorno de PowerShell 7; se corrigió cargando explícitamente la utilidad del host Windows PowerShell. Los scripts contienen BOM UTF-8 para conservar el español en PowerShell 5.1. La validación inicial se limitó a perfiles aislados; después se ejecutaron `dev_install.bat` y `dev_start.bat` con el perfil real y el jugador confirmó el arranque con lector.

**El instalador está implementado y comprobado técnicamente.** El menú mantiene la navegación/voz confirmadas en 0.1.1. Después se implementaron la entrada en Nueva partida y el recorrido de la bienvenida; 0.1.6 tiene cierre y retorno por Intro confirmados por el jugador. Escape y los casos de robustez siguen pendientes. Véanse [corrección del menú](correccion-recorrido-menu.md) y [tutorial](tutorial-bienvenida.md).

Actualización posterior: se aplicó la corrección de carga de Tolk al perfil real mediante `dev_install.bat` y se verificó el hash instalado; véase `diagnostico-tolk.md`. Una nueva sesión mediante `dev_start.bat` confirmó el anuncio automático inicial y las once opciones. La ausencia de instalación real descrita en la validación inicial del instalador es un dato histórico.

## Registros por arranque

Para diagnosticar navegación y voz, empezar por `aac-dev-logs/current/reader.jsonl` y `session.json`. El primero conserva mensajes semánticos y resultados de Tolk sin el relleno del transporte. Leer su cola; consultar fragmentos de `logs/error.log` y `logs/debug.log` solo cuando se necesite información del motor. El reinicio se realiza desde `dev_start.bat`; no se añade un monitor para alterar registros de arranques externos mediante Steam.

`Probar-menu.cmd` ya crea un perfil nuevo por ejecución, de modo que sus registros nacen separados. `dev_install.bat` no vacía logs por sí solo. La gestión del arranque normal se comprueba con:

```powershell
powershell -NoProfile -File tests/test-dev-logs.ps1
```

Seis casos aprobados en Windows PowerShell 5.1: creación, dos reinicios consecutivos con conservación de otros datos, rechazo con CK3 abierto, archivo bloqueado, ruta que es un directorio y junctions en ambas carpetas de logs. Los archivos de prueba están bajo `runtime/dev-log-tests/83beeea6-064b-4952-b842-1ccb73510d30`. La prueba del guard de procesos usa una simulación; los archivos, bloqueos y junctions son reales en ese perfil desechable.

Actualización 0.1.2: el payload añade `gui/frontend_bookmarks.gui` para proteger Empezar frente a Intro. La actualización acepta el inventario 0.1.1 validado y conserva archivos ajenos; la desinstalación solo retira las entradas del manifiesto instalado. Diez pruebas del instalador aprobadas, incluidas migración y colisión con un archivo ajeno. Intro sobre Nueva partida está implementado e instalado; la prueba física y la navegación del destino siguen pendientes.


Actualización 0.1.3: implementados lectura del título, introducción y recomendación, cierre, resumen de escenario/fecha y Atrás. La sonda interna comprobó callbacks y retorno; **la prueba física posterior falló al cerrar con Intro/Escape**. Las fichas y el inicio del tutorial siguen pendientes. Véanse [controles y evidencia](tutorial-bienvenida.md#implementación-013-primer-recorrido-por-teclado). El inventario de archivos del instalador no cambia respecto de 0.1.2; se actualizan GUI, manifiesto y compañera con la misma reversión acotada.


Actualización 0.1.4: el inventario añade `aac-runtime/companion/keyboard_trace.py`. Se admiten exclusivamente los inventarios conocidos 0.1.1, 0.1.2/0.1.3 y el actual; una ruta nueva ocupada por un archivo ajeno bloquea la actualización y se conserva en la desinstalación. Las teclas diagnosticadas van al mismo `reader.jsonl`, que se reinicia al arrancar. No cambia el cierre del tutorial; el fallo real sigue en investigación.
