# Primera versión experimental del menú

Registro histórico de la primera iteración, contextualizado el 2026-09-29. Sus fallos y pruebas pendientes no describen la versión instalada. El recorrido por flechas y el anuncio inicial se corrigieron en 0.1.1 y fueron confirmados por el jugador; véase [corrección del recorrido](correccion-recorrido-menu.md). En 0.1.4 existe entrada a Nueva partida y lectura básica del tutorial, pero Intro/Escape fallan al cerrar. Consultar [estado actual](estado-y-herramientas-2026-09-29.md).

Fecha: 2026-09-23. Trabajo derivado de la petición del usuario y de `AGENTS.md`. La comparación técnica se ha utilizado como evidencia de diseño; no como autorización para copiar código o trasladar APIs de otros juegos.

## Decisión

Continuar la vía GUI con un adaptador específico del menú, antes de elegir hooks nativos. El experimento demostró que un callback añadido al `frontend_main` original puede ejecutar `dump_data_types`, evaluar localización y estados del contexto real y producir mensajes identificados por sesión. La API exportada de `PdxGuiWidget` no contiene un `GetText`/`IsEnabled` genérico: el generador utiliza las mismas expresiones de `text`, `enabled` y tooltip del control, insertando el productor como hijo suyo. Así conserva contexto y visibilidad heredados, y no basa la lectura en una lista externa de traducciones.

Las dos variantes de Continuar y Cargar, y las ramas conectada/desconectada de multijugador, tienen productores distintos dentro de sus controles reales. El cursor conserva un identificador lógico; el mensaje identifica además la variante activa. No se copió código de Battle Brothers ni Kenshi.

No se requiere DLL de integración en esta prueba de lectura. Tolk se utiliza desde una compañera Python que únicamente recibe texto; no obtiene controles ni envía teclas. La activación sigue pendiente: mantener los callbacks originales en el archivo no acredita que se puedan invocar accesiblemente. Intro/Alt+C se retiran de Continuar y se consumen con un callback inerte durante el modo del menú.

## Archivos

- `tools/gui_source.py`: bloques y posiciones del archivo original; rechaza estructura incompleta y ediciones solapadas.
- `tools/build_mod.py`: verificación de hashes, inventario de 15 variantes para 11 opciones y generación local del payload. Se niega a generar contra otros archivos/versiones.
- `companion/protocol.py`: mensajes versionados, sesión, ventana, generación y revisión; validación de identidad, texto y disponibilidad. Conserva fragmentos entre lecturas, incluidas secuencias UTF-8.
- `companion/main.py`: seguimiento del proceso, lectura incremental, historial independiente y filtro por primer plano. Nunca controla el juego.
- `companion/speech.py`: carga, detección, emisión y descarga de Tolk en un único hilo; navegación reemplaza anuncios pendientes. No llama simultáneamente al controller client.
- `tools/start-menu.ps1` y `Probar-menu.cmd`: sesión aislada y reversible; rechazan arrancar mientras existe otro CK3. No cierran procesos del jugador.

Los atajos utilizan las entradas nativas `_up`, `_down`, `confirm` y `confirm_2`. No se modifica globalmente `shortcuts.shortcuts`. Las combinaciones con modificadores y el comportamiento físico del teclado requieren validación en el juego.

## Evidencia del desarrollo

1. Revalidado SHA-256 de `ck3.exe`: `2D00FF3101EF70B566F2FCBAE292F09263199C80E9DC8F139B82D7D96F83DB86`; CK3 1.19.0.6, build de referencia 23530548. La instalación base se mantuvo en solo lectura.
2. Se verificó el argumento `-userdir=D:/repos/ck3/runtime/probe`: el juego montó exclusivamente el mod de prueba de ese perfil y escribió allí sus archivos.
3. `dump_data_types` se ejecutó desde la animación añadida al menú real. Los volcados quedan en el perfil de desarrollo, no se redistribuyen como código propio.
4. `effect debug_log = AAC_EFFECT_V1` devolvió `No game state` en el menú. No se adoptó como transporte.
5. Un comando desconocido produjo un rastro con `New Game`, evaluado por el motor, pero se descartó como transporte. El comando `version` también se descartó: copia información al portapapeles; esa sonda cambió el contenido del portapapeles durante la investigación.
6. Se probó `AccessLogViewer.FlushLog`. Después dejó de observarse progreso de la sonda; la causa no se aisló. Se retiró y se reinició solo el proceso de prueba. No se afirma que el método sea seguro o que la causa del bloqueo esté demostrada.
7. `help help` con un marcador propio conserva el texto evaluado en el rastro de consola. Se añadió relleno de 8 KiB para hacer visible el mensaje completo sin depender de llenar el búfer con actividad ajena. El receptor termina en `AAC_END`, sin esperar un salto de línea que todavía pudiera estar en el búfer.
8. La primera emisión directa produjo colisiones de comandos. Véase `evidencia/sonda-gui-primera.json`. Las recargas también conservaron actividad de pruebas anteriores; `evidencia/sonda-gui-recarga.json` documenta ese resultado, no una prueba de aceptación.
9. Se centralizó la emisión y se añadió un bloqueo de reentrada, retirando el mensaje pendiente antes de llamar a la consola. No se usa un `scripted_widget` externo como si heredase `FrontEndMainView`.
10. Se detectaron y corrigieron dos incompatibilidades: `manifest.json` interfiere con el manifiesto de máscaras del motor; se renombró a `aac-manifest.json`. Las entradas nuevas de atajos no se registraron en la prueba; se reutilizan los nombres nativos existentes.

## Resultado final de esta iteración

**Investigado e implementado parcialmente; no supera la comprobación técnica del recorrido. No confirmado por el jugador con lector.**

Los dos arranques limpios finales refutan que las colisiones se deban únicamente a recargas antiguas:

- Con bloqueo de reentrada: 11 posiciones recibidas frente a las 21 esperadas. Registro `evidencia/sonda-gui-bloqueo-reentrada.json`; comprobación `evidencia/resultado-recorrido-reentrada.json`.
- Inicializando desde `_show`: 16 posiciones frente a 21; también colisiones. Registro `evidencia/sonda-gui-inicio-visible.json`; comprobación `evidencia/resultado-recorrido-inicio-visible.json`. Se retiró esta variante al no corregir el problema.

Ambas pruebas emitieron `You can't add new commands while the console is still running commands.` La causa exacta de la duplicación no quedó aislada. No se puede concluir que una flecha física avance correctamente usando estas animaciones como sustituto.

La fuente entregada en aquella iteración conservaba el primer enfoque con bloqueo de reentrada como experimento reproducible, **no como corrección eficaz**. Ese resultado fue superado por 0.1.1. La investigación histórica aislaba duplicación de callbacks y transporte; no debe retomarse como bloqueo actual de navegación. Se mantiene la lección: una cola en la compañera no arregla saltos que ya se producen antes de recibir los mensajes.

Pasan once pruebas de lógica/inventario/generación. También se comprobó la sintaxis Python y PowerShell. Esas comprobaciones no compensan el fallo de integración. Se detuvieron solo los procesos de prueba identificados por su perfil aislado; el proceso original del jugador se mantuvo abierto.

## Validación planteada en la primera iteración

Pantalla inicial: menú real del perfil vacío español, NVDA abierto. Esperado: recorrer las once opciones con Arriba/Abajo, escuchar nombres actuales y «no disponible» con el motivo en Continuar/Cargar; detenerse en los extremos. Intro y Alt+C no deben iniciar una partida. Perder primer plano debe impedir anuncios de la compañera; regresar y navegar debe recuperar la opción conservada. La navegación nunca activa Salir.

La automatización de ventanas no pudo iniciarse: `windows sandbox failed: helper_unknown_error: setup refresh had errors`, reproducido tras reinicializarla. No se reemplazó por OCR, reconocimiento visual, coordenadas ni entradas a ciegas. La prueba automática interna ejercita callbacks de navegación; no acredita captura de flechas, resaltado, audición o comportamiento de modales.

El siguiente hito funcional es habilitar la activación nativa del control enfocado con revalidación y demostrar Configuración → dato vivo → volver, además de Cargar cuando exista una partida válida. No entregar esa parte como completada por conservar su callback en el archivo.

## Dependencias

Se reutilizan `mod/Tolk.dll` y `mod/nvdaControllerClient64.dll` validadas previamente por el usuario. No se solicitó ni ejecutó un saludo aislado para volver a acreditar su funcionamiento general. La cabecera original de Tolk documenta `__cdecl`, booleanos C++ y ciclo de vida en el mismo hilo: https://raw.githubusercontent.com/dkager/tolk/master/src/Tolk.h. Declara LGPLv3, pero el origen y versión exactos de estos binarios locales siguen pendientes antes de distribuirlos. No se distribuye Python ni se instala ninguna dependencia nueva.
