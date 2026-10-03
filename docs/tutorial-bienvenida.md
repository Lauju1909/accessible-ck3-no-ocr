# Bienvenida al tutorial en Nueva partida

**Alcance vigente, 3 de octubre de 2026:** código revisado 0.1.16. Intro tiene confirmación histórica en 0.1.6; 0.1.14 cambió el arbitraje a atajos fijos con `enabled`. Escape solo se ofrece sobre Cerrar; las pruebas de Reglas/DLC no confirman por extensión Escape del tutorial. Las fichas e inicio del tutorial siguen pendientes. La selección y descripciones de personajes destacados del fondo y la pila de ventanas ya están implementadas. El resto conserva el historial.

**0.1.6 instalada y confirmada por el jugador:** Intro ejecutó el cierre original, desapareció el modal, se anunció escenario/fecha y Atrás recuperó Nueva partida. La protección de Intro sobre el resumen también quedó comprobada. Escape no aparece en la sesión y sigue pendiente. [Entrega, regla aprendida y evidencia](cesion-atajos-0.1.6.md).

Actualización viva de **0.1.5**, sesión `e4398166`: la prueba del jugador acredita que Intro sobre Cerrar ejecuta `bookmarks_confirm_guard` y Escape ejecuta `bookmarks_escape_guard`. El contexto del callback confirma selección Cerrar para Intro; `tutorial_close` sigue en 0 y el modal permanece abierto tanto en el motor como en la captura. Falta aislar por qué las asignaciones condicionales no ceden y comprobar la corrección. Véase [diagnóstico de despacho](diagnostico-despacho-0.1.5.md). Las secciones siguientes conservan la evolución anterior.

Investigación iniciada el 2026-09-23; este párrafo conserva el estado histórico de **0.1.4**: la sonda interna cerraba y retornaba, pero las teclas físicas no cerraban. 0.1.5 identificó los bloqueadores receptores y 0.1.6 confirmó la corrección por Intro. Véanse el encabezado, la sección final y [el estado actual](estado-y-herramientas-2026-09-29.md). Las secciones iniciales conservan el análisis anterior a 0.1.3.

## Evidencia y alcance

La captura aportada por el jugador después de probar Intro muestra `frontend_bookmarks` con el diálogo de bienvenida encima. Corrobora visualmente que se alcanzó Nueva partida; no registra por sí sola la pulsación, la repetición de tecla, el retorno ni la lectura del diálogo. En esa investigación inicial estaba instalada `0.1.2-experimental` y no se modificó el payload. Las implementaciones y pruebas posteriores se documentan más abajo.

El primer objetivo debe ser **leer el diálogo y poder cerrarlo, conservando el foco en Nueva partida**. Fechas, escenarios, reglas y personajes del fondo se adaptarán después; no deben recibir navegación mientras este modal sea la ventana efectiva. Reutilizar el productor dentro de la GUI y el transporte probado del menú inicial. No hace falta otra auditoría UIA, OCR ni una DLL nueva para este experimento.

## Contrato nativo localizado

Referencias a `game/gui/frontend_bookmarks.gui` de la instalación verificada:

| Elemento | Fuente real | Adaptación propuesta |
|---|---|---|
| Presencia del modal | `tutorial_prompt_overlay`, `GameSetup.ShouldShowTutorialPrompt`, líneas 2443–2446 | Publicar entrada/salida de ventana y una generación nueva; suspender foco y anuncios del fondo. |
| Título | `GAMESETUP_TUTORIAL_PROMPT_HEADER`, línea 4067 | Anunciar al abrir y permitir repetirlo. |
| Introducción y recomendación | `GAMESETUP_TUTORIAL_PROMPT_INTRO` y `GAMESETUP_TUTORIAL_PROMPT_RECOMMEND`, líneas 4107 y 4116 | Lectura por párrafos, accesible también desde el recorrido. |
| Personajes de tutorial | `GameSetup.GetTutorialCharacters`, línea 4139 | Recorrer la colección viva y observar cambios; no fijar cantidad ni nombres. |
| Visibilidad de cada ficha | Contexto `BookmarkCharacter.GetBookmark` y `Bookmark.HasRequiredDLC`, líneas 4144–4145 | Conservar el filtro original. Distinguir colección vacía de error de lectura. |
| Nombre | `BookmarkCharacter.GetName`, línea 4237 | Leer el resultado localizado en la fila correspondiente. |
| Descripción | `GAMESETUP_TUTORIAL_PROMPT_ABOUT_RULER`, línea 4255 | Evaluar en el contexto de esa misma fila; conservar párrafos y nombres/títulos dinámicos. |
| Iniciar tutorial | Texto `GAMESETUP_TUTORIAL_PROMPT_PLAY_TUTORIAL`; acción `GameSetup.OnPlayTutorial(BookmarkCharacter.Self)`, líneas 4268–4269 | Vincular Intro al botón original solo cuando esté enfocado y vigente. No sustituirlo por `StartGame`. |
| Cerrar | `header_pattern`, override `button_close`, acción `GameSetup.OnSkipTutorial`, línea 4075 | Reutilizar el cierre nativo. Observar desaparición antes de anunciar el resultado. |

El fondo del overlay también llama a `OnSkipTutorial` al pulsarlo (línea 2464). No necesita convertirse en un segundo botón accesible redundante. La plantilla heredada `header_pattern`, en `game/gui/shared/buttons.gui:1279`, asigna al cierre `CLOSE_TOOLTIP` y `close_window`; `game/gui/shortcuts.shortcuts:3` define este último como Escape. El botón Atrás del diálogo está oculto. El fondo de Nueva partida tiene otro Escape (`OnBack`): falta comprobar la precedencia real y que una pulsación no cierre ambos niveles.

Las claves de localización `GAMESETUP_TUTORIAL_PROMPT_DISABLE` («Puede que luego») y `...ASK` existen, pero la búsqueda en `game/gui` no encontró usos. No crear botones basándose únicamente en esas traducciones.

## Texto e identidad de los personajes

La localización española de `frontend_gamesetup_l_spanish.yml` resuelve `ABOUT_RULER` mediante `ABOUT_RULER_EXTRA`, que usa `SelectLocalization` y `BookmarkCharacter.GetGovernmentType.IsType('celestial_government')`. Selecciona la descripción irlandesa o china e inserta el nombre y, cuando corresponde, el título del personaje. Exportar el texto evaluado en esa fila; no enviar las claves, expresiones ni sustituciones `$...$` al lector.

En los archivos examinados hay dos entradas `tutorial = yes` en `common/bookmarks/bookmarks/00_bookmarks.txt`: Murchad, bajo `bm_1066_rags_to_riches` (línea 1504), y Qin Guan, bajo `bm_1066_china` (línea 3160). Este segundo escenario requiere `all_under_heaven`. La captura solo muestra Murchad; eso no acredita la colección completa en otras configuraciones.

El contrato exportado de `BookmarkCharacter` no proporciona un identificador estable demostrado. No usar el nombre traducido ni `GetIndexInDataModel` como identidad: aquí los índices se usan para fondos decorativos. Una candidata para esta versión es identidad del escenario más rol de personaje de tutorial, porque las dos definiciones examinadas tienen uno por escenario. Antes de adoptarla hay que demostrar la comparación del objeto vivo con `GetBookmark(clave)` mediante `ObjectsEqual`, validar unicidad y rechazar una colección ambigua. La sesión, ventana y generación siguen siendo obligatorias; la candidata no resuelve personajes generales ni compatibilidad con otros mods.

## Cambios planteados antes de 0.1.3

Lectura básica, roles, historial y adaptación de atajos se implementaron después. La pila general de ventanas y las fichas siguen pendientes; el cierre físico por Intro quedó confirmado en 0.1.6. La lista conserva el razonamiento inicial; no es un inventario actualizado de cambios por hacer.

1. **Ventana efectiva y foco.** Añadir el modal al modelo y conservar una pila de contexto. Al aparecer, enfocar su título y anunciarlo; permitir recorrer introducción, recomendación, cada ficha y sus acciones, y Cerrar. Enfocar un elemento no selecciona ni inicia un tutorial. Al cerrar, invalidar filas y recuperar el contexto de Nueva partida; si todavía no existe foco válido allí, anunciar esa limitación en vez de anunciar una opción antigua del menú principal.
2. **Productor y transporte.** Publicar desde el contexto nativo del modal/fila. Mantener callbacks `on_finish`, duración explícita, revalidación y emisor exclusivo, ya probados. La emisión actual del menú principal no demuestra emisión después de salir de él. Separar actualización del modelo, foco y lectura por partes para que el último mensaje no descarte el resto de una biografía. Versionar el protocolo y definir escape o encuadre de delimitadores y saltos de línea; no truncar texto narrativo silenciosamente.
3. **Teclado.** Reutilizar el atajo condicional sobre el control original empleado en Nueva partida. El `aac_bookmarks_block_confirm` de 0.1.2 consume actualmente Intro y Alt+C: deberá ceder Intro únicamente a la acción modal enfocada y conservar la protección del botón Empezar. Revalidar ventana, generación, visibilidad y disponibilidad antes de actuar. No basta con añadir otro `confirm` que compita con el bloqueador. Resolver liberación de tecla y un solo cierre por Escape, incluidos pérdida de primer plano y modificadores.
4. **Lectura.** Ampliar el receptor actual, centrado en `main_menu` y botones, con roles de texto y descripciones repetibles. La cola de voz de navegación no debe ser el almacén de contenido. Mantener Tolk serializado y el historial separado; no cambiar la integración NVDA que el jugador ya validó.

## Primer experimento acotado

Preparar instrumentación diferenciada y serializada para **ventana mostrada → título evaluado publicado → cierre observado**. La sonda anterior de Nueva partida no aisló esos puntos: no repetirla sin esos marcadores. Usar el registro compacto de la sesión; mantener el reinicio de logs al arrancar y el relleno del transporte hasta validar una alternativa.

Recorrido de aceptación: menú inicial → Nueva partida con Intro → anuncio del título y lectura de sus párrafos → enfocar Cerrar → activar su botón nativo → observar `ShouldShowTutorialPrompt = false` y anunciar el contexto de destino. Repetir apertura/cierre cuando el estado nativo permita volver a mostrar la bienvenida, sin alterar preferencias para forzarlo. Comprobar Escape por separado, tecla mantenida, Alt+Tab, nueva sesión y ausencia del modal. No iniciar una campaña en este primer experimento.

Después, demostrar nombre y biografía evaluados de las filas disponibles, identidad inequívoca y condiciones de DLC. Solo entonces habilitar la acción de inicio sobre el personaje anunciado. Su validación funcional iniciará el tutorial como decisión explícita del jugador; no hace falta ejecutarla para investigar el cierre y la lectura.

## Fuentes y estados de la investigación inicial

- [Investigación general, protocolo y sonda anterior](nueva-partida.md).
- [Evidencia de esta revisión y hashes](evidencia/tutorial-bienvenida-2026-09-23.json).
- **Investigado:** estructura, contextos, localización, cierre heredado, candidatos de tutorial y conflictos de teclado.
- **Implementado:** únicamente la entrada de 0.1.2 ya entregada; ningún cambio funcional nuevo en esta revisión.
- **Comprobado técnicamente:** inspección de los contratos y hashes; no recorrido vivo del modal.
- **Confirmado por el jugador con lector:** menú inicial, previamente. La nueva captura acredita visualmente la pantalla de destino, no su accesibilidad.


## Implementación 0.1.3: primer recorrido por teclado

La lista siguiente describe el comportamiento que se implementó y se comprobó con callbacks internos. La prueba física posterior refutó el cierre por Intro/Escape; véase 0.1.4. No debe leerse como un recorrido por teclado ya operativo.

El proyecto lo desarrolla una persona ciega para jugadores ciegos. El ratón no es una opción ni un criterio de validación. Esta regla queda explícita en `AGENTS.md`.

Se implementó el alcance inicial recomendado, no toda la pantalla:

- Al aparecer el modal, título e indicación de navegación. Arriba/Abajo recorren título, introducción, recomendación y Cerrar, con límites sin vuelta circular.
- Intro solo activa el botón original de cierre cuando Cerrar tiene foco. Escape conserva el cierre nativo del modal. Intro sobre un párrafo no inicia el tutorial ni una campaña.
- Al desaparecer el modal se publica el escenario y la fecha nativos, más la limitación de cobertura. Abajo enfoca Atrás; Intro activa el botón original y recupera Nueva partida en el menú principal. Escape en el fondo exige enfocar Atrás antes, evitando encadenar los dos cierres al desaparecer el modal.
- Los atajos nuevos se desasignan con Alt/Ctrl/Mayús. Se conserva el bloqueo de Alt+C. No se sustituyen las condiciones ni callbacks originales.
- Repetir: volver a enfocar un elemento, o pulsar Arriba en el título/Abajo en el último elemento. Cada intención tiene una revisión nueva. No hay todavía un comando para navegar el historial.

`tools/tutorial.py` separa esta adaptación del generador principal. Los productores de párrafos usan localización evaluada, no texto extraído de capturas. Sus seis identidades de lectura tienen ventana, rol y procedencia en el manifiesto. El protocolo AAC2 encuadra nombre y descripción por separado y conserva barras verticales y párrafos; las expresiones o sustituciones sin resolver se rechazan con diagnóstico. AAC1 sigue funcionando para el menú inicial. Un historial acotado independiente de la cola de voz conserva instantáneas aceptadas; los mensajes de una ventana anterior se rechazan tras cambiar de generación.

No se anuncia la ficha de Murchad ni otros personajes como accesible: lectura de fichas, identidad de filas y activación de Iniciar tutorial permanecen pendientes. Tampoco se permite elegir fechas, escenarios o reglas con este alcance.

### Comprobación y límites

Se ejecutaron 26 pruebas de código y 10 del instalador. Los casos nuevos verifican fragmentación UTF-8, párrafos y delimitadores, versiones de protocolo mezcladas, identidades/roles incorrectos, ventanas caducadas, etiquetas de la instalación, acciones nativas y ausencia de activación de campaña en las nuevas vinculaciones de Intro y la sonda.

Computer Use falló al inicializar (`trusted Node process exited unexpectedly; kernel reset`). No se atribuye una prueba de teclas físicas ni audición a esa herramienta. La comprobación del motor usa un perfil nuevo mediante `tools/probe_tutorial.py`, separado de la instalación del jugador, sin iniciar campaña y sin salida Tolk. Reutiliza las animaciones de navegación y los callbacks de apertura/cierre; esto no prueba el despacho de los atajos.

La primera sonda recibió menú inicial, título, introducción, recomendación, Cerrar y el escenario/fecha después de cerrar. Cero errores de protocolo y `error.log` vacío. Evidencia: [lectura y cierre](evidencia/tutorial-sonda-a98e7e37-c47b-4317-89e6-8945adff54a8.json). No repetir la sonda antigua de Nueva partida sin instrumentación: esta diferencia callback de apertura, lecturas y callback de cierre, y espera la carga completa del motor.

Comandos ejecutables para la prueba interna: `python -B tools/probe_tutorial.py` prepara el perfil y payload; el arranque debe usar el `-userdir` devuelto y guardar su PID y rutas en `out/tutorial-probe-current.json`. `python -B tools/check_tutorial_probe.py` comprueba el recorrido completo, exige cero errores y guarda evidencia compacta. El payload instalado se genera por la ruta normal y no contiene acciones automáticas de la sonda.

Criterio de aceptación del recorrido, pendiente tras corregir el fallo ya observado: desde `dev_start.bat`, entrar en Nueva partida, escuchar título, introducción y recomendación, enfocar Cerrar y activar su botón nativo. Se espera escenario/fecha y retorno mediante Atrás al menú, recuperando Nueva partida. Comprobar también Escape, repetición de lectura, Alt+Tab y tecla mantenida. Si el estado nativo no muestra el diálogo, se espera directamente el resumen. No cambiar preferencias para forzarlo ni pedir repetir la misma prueba fallida sin diagnóstico adicional.

### Resultado final e instalación

La sonda final `9bbd072a-d157-467d-98c0-c8cb12489a32` superó el criterio estricto: **Continuar → título → introducción → recomendación → Cerrar → escenario/fecha → Atrás → Nueva partida**, sin duplicados, instantáneas rechazadas ni errores de protocolo; `error.log` vacío. [Evidencia del recorrido completo](evidencia/tutorial-sonda-9bbd072a-d157-467d-98c0-c8cb12489a32.json).

La prueba intermedia `849ab8fc-40cc-465c-a0f4-9560c163dec8` detectó un Continuar duplicado al inicializar y mostrar el menú. Se corrigió sin rebajar el criterio del verificador: `_show` cambia la generación solo al regresar desde Nueva partida; el transporte descarta pendientes vacíos. La sesión `e581a419-5b97-4723-842c-28426b4e0a0e` se interrumpió para incluir esta última protección antes de la comprobación final.

Instalada **0.1.3-experimental** en el perfil habitual mediante `tools/dev-install.ps1`. Se verificaron los hashes del recibo, las seis identidades de lectura y la ausencia de sonda o navegación automática en los archivos instalados. [Evidencia de instalación](evidencia/tutorial-instalacion-0.1.3.json). La primera instalación esperó al cierre efectivo del proceso propio de prueba; no se cerró ninguna sesión del jugador. El juego base y las partidas no se modificaron.

Estado al terminar la sonda 0.1.3: **investigado e implementado** el primer recorrido y **comprobado técnicamente** mediante animaciones/callbacks internos. La prueba física posterior falló al cerrar, como se documenta a continuación. Pulsación mantenida, cambio de primer plano, reapertura y variantes sin diálogo conservan comprobaciones pendientes; el recorrido completo no está confirmado por el jugador con teclado y lector.


## Incidencia real y diagnóstico de teclas — 0.1.4

El jugador confirma que pulsó Intro, flechas y Escape, sin notar cierre ni retorno. La sesión `03b53d0a-d0c2-441e-886e-d41a6cdac230` contiene 32 instantáneas y 32 salidas Tolk, ocho posiciones Cerrar y ninguna ventana `bookmarks`; cero errores del lector. [Resumen conservado](evidencia/revision-log-tutorial-teclas-2026-09-23.json). Esto prevalece sobre cualquier interpretación de la sonda como validación del teclado. La causa concreta del fallo de despacho todavía no está demostrada; no se atribuye a falta de pulsaciones del jugador.

Se implementó un observador `WH_KEYBOARD_LL` en `companion/keyboard_trace.py`, separado del acceso al motor. Registra únicamente cuatro flechas, Intro y Escape cuando el PID de CK3 tiene el primer plano. No registra escritura ni teclas de otras aplicaciones, no envía entrada y siempre continúa la cadena de hooks. El callback encola; la compañera escribe el JSONL fuera del callback. La cola está acotada y cualquier desbordamiento produce un diagnóstico explícito.

En `aac-dev-logs/current/reader.jsonl`:

- `keyboard_trace_started`: observador instalado para el PID indicado.
- `key_input`: `key` (`up`, `down`, `left`, `right`, `enter`, `escape`), `phase` (`down`, `up`), `repeat`, secuencia, modificadores y marca de entrada inyectada de Windows.
- `input_monotonic`: hora de observación de la tecla, comparable con `monotonic` de las instantáneas; `monotonic` del registro es la hora de escritura, que puede ser posterior.
- `last_snapshot`: sesión, ventana, foco, generación y revisión más recientes que había recibido la compañera al observar la tecla. Puede estar atrasada y no acredita el foco exacto dentro del motor.
- `keyboard_trace_error`, `keyboard_trace_overflow` o `keyboard_trace_shutdown_timeout`: fallo de diagnóstico explícito, sin afirmar que se registraron todas las teclas.
- `keyboard_trace_stopped`: final del observador. El reinicio de registros por arranque se conserva.

La lectura de estas trazas permitirá contrastar tecla observada, cambio de foco recibido y cambio de ventana. No demuestra por sí sola que el motor haya ejecutado un callback. Esta versión no modifica los atajos ni declara corregido el cierre.

Comprobación de 0.1.4: 30 pruebas de código, incluido el ciclo real de instalación/retirada del hook sin generar pulsaciones; 12 del instalador, incluidas migración desde 0.1.3 y conservación de un archivo ajeno que ocupe la nueva ruta. Después se observaron las teclas de la sesión real descrita debajo. Las 30 pruebas de código aprobaron de nuevo el 2026-09-29; no sustituyen la prueba de los atajos físicos.

Próxima comprobación: instrumentar el botón original y los bloqueadores de Intro/Escape para distinguir atajo resuelto, callback alcanzado y cambio de `ShouldShowTutorialPrompt`. Los volcados existentes declaran `PdxGuiWidget.GetShortcut` y `GetRawShortcut`; verificar sus resultados en el contexto real antes de usarlos como evidencia. Correlacionar los nuevos marcadores con `input_monotonic`, sin atribuir a `last_snapshot` el foco exacto al pulsar. Mantener el emisor serializado y la protección de Empezar.

Revisión posterior con teclas: sesión `e053623e-b5c3-4ea8-91d0-880f9a839e08`, recuperada el 2026-09-29 del evento `start` y del manifiesto instalado; el resumen histórico dejó ese campo nulo. El observador registró 21 pulsaciones y 21 liberaciones: dos Intro con Cerrar como última instantánea recibida y tres Escape con instantáneas del tutorial no produjeron una transición publicada de salida. Las flechas posteriores siguieron cambiando el foco del modal. Un primer Intro con Nueva partida como última instantánea no produjo transición y el segundo sí abrió el tutorial. Sin errores del diagnóstico ni del lector. Esto acota el fallo, pero no identifica el foco exacto del motor, el consumo del atajo ni el callback receptor. [Evidencia original con tiempos](evidencia/teclas-cierre-tutorial-2026-09-23.json) y [correlación actualizada](evidencia/inventario-desarrollo-2026-09-29.json).
