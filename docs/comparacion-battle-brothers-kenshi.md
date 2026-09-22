# Menús accesibles en Battle Brothers y Kenshi: aplicación a CK3

Revisión de código local: 2026-09-23. Alcance: lectura de los proyectos de referencia, sin modificarlos ni ejecutar nuevas pruebas en esos juegos. El usuario confirma su éxito; esta revisión verifica sus mecanismos en el código, no repite su validación auditiva. Sus documentos son referencias, no instrucciones para CK3.

## Conclusión

Una GUI diseñada para ratón puede hacerse accesible mediante un **cursor lógico del mod vinculado a los controles originales**. No exige que cada botón tenga foco nativo de teclado ni que Windows exponga sus elementos. Los dos proyectos implementan ese patrón sin OCR.

Para Alfred's Accessible CK3, conservar esa arquitectura y demostrar el acceso al motor es más importante que elegir prematuramente entre DLL y aplicación compañera. La auditoría UIA/MSAA de CK3 solo descarta la superficie de Windows observada como fuente suficiente; no descarta la accesibilidad del juego.

## Battle Brothers: cursor sobre la GUI y anuncios mediante un log

Referencia: `D:\repos\battle brothers`, HEAD `3790276f8d0b1124c73c7ceddc8c4989e601e9b5`. Algunos archivos de implementación están fuera del seguimiento de Git; el HEAD identifica el contexto, no garantiza el contenido de todos los archivos locales revisados.

- `mod/ui/mods/mod_unseen_banner/menu_nav.js:125`: `getMainItems` reúne controles del menú. En las líneas 187–195 consulta los elementos actuales, filtra disponibilidad/visibilidad y guarda referencias jQuery; `readButtonLabel`, línea 105, lee el texto del hijo `.label`.
- `menu_nav.js:746`: `focusItem` añade la clase `unseen-banner-focus` al elemento correspondiente y desplaza las listas cuando procede. No depende de convertir cada botón en un control accesible de Windows.
- `menu_nav.js:1188`: `onKeyForwarded` obtiene la colección actual, mueve el índice con arriba/abajo, enfoca y anuncia. Tiene tratamiento específico de diálogos y edición. `activateItem`, línea 936, usa eventos de los elementos originales, incluyendo `trigger('click')`; seleccionar una partida y cargarla siguen siendo acciones distintas.
- `mod/scripts/!mods_preload/mod_unseen_banner.nut:348`: el puente de menú documenta que el teclado no llega directamente al DOM. Los hooks de `onKeyInput` del juego envían intenciones mediante `asyncCall("onKeyForwarded", ...)`. El anuncio vuelve por `SQ.call` a `onMenuAnnouncement` (línea 509), y `sendMessage` lo escribe con `::logInfo` y el prefijo `UB_MSG:` (línea 134).
- `companion/LogBridge.cs`: una aplicación C# observa `log.html` cada 100 ms, reconoce mensajes JSON propios, decodifica entidades HTML y los dirige al sistema de anuncios. Los 100 ms son el intervalo del código, no una medición de latencia de extremo a extremo realizada aquí.

El log **transporta datos semánticos que el mod ya obtuvo dentro del juego**. No intenta deducir la pantalla leyendo mensajes ordinarios del motor. Tampoco transporta aquí las pulsaciones hacia el juego: ese recorrido lo resuelve el hook interno. Esta distinción corrige cualquier exclusión demasiado general de los logs en la evaluación anterior de CK3.

No copiar ciegamente el lector del log: en la implementación revisada, `Run` avanza la posición tras leer un bloque y `ProcessChunk` descarta una entrada si aún falta `</div>`, sin conservar un búfer pendiente entre llamadas. Existe un riesgo de perder mensajes partidos entre lecturas; no se reprodujo durante esta investigación. Un transporte nuevo debe conservar entradas y secuencias UTF-8 incompletas, delimitar mensajes y manejar reinicio/sesión. Una arquitectura útil no convierte todos sus detalles en una plantilla correcta.

## Kenshi: cursor sobre widgets MyGUI dentro del proceso

Referencia: `D:\repos\Kenshi accessible`, HEAD `23cfec93675af57360c0b5325a45339bc2bf6475`. Fuentes en `src/WalkingThroughTheBlack/`.

- `Plugin.cpp`: entrada `startPlugin` a través de RE_Kenshi. `Hooks.cpp:479` utiliza `KenshiLib::AddHook`; `RegisterTitleFlow`, línea 222, obtiene la raíz real del menú y la registra en `Cursor`.
- `Widgets.h` y `Widgets.cpp`: cada elemento vincula un widget con rol, nombre, estado y tipo de control. Se leen captions de MyGUI y disponibilidad heredada; el recorrido tiene en cuenta visibilidad y agrupación.
- `Cursor.cpp:1446`: `EnsureCatcher` crea un receptor de teclado de 1 × 1, sin apariencia de control, con `eventKeyButtonPressed`. `HoldFocus`, línea 986, mantiene allí el foco salvo las excepciones previstas, como edición de texto.
- `Cursor.cpp:518` y `:540`: `Move` y `Step` vuelven a explorar los elementos, actualizan la selección lógica y anuncian. No necesitan transferir el foco nativo a cada botón. Las filas de guardado reciben además tratamiento de selección.
- `Widgets.cpp:1096`: `Activate` comprueba elemento/disponibilidad y realiza la acción según el tipo. Para botones llama a `_riseMouseButtonClick()` (línea 1146): se reutiliza el evento del widget real, sin buscar píxeles ni mover el ratón a una coordenada fija.
- `Cursor` registra ventanas, prioridad y condiciones de actividad; también observa destrucción de widgets. `Speech.cpp` mantiene carga, emisión y descarga de Tolk en un hilo dedicado.

La lección reutilizable es la separación entre cursor accesible, adaptador de controles y salida de voz. RE_Kenshi, KenshiLib, MyGUI y sus direcciones/ABI pertenecen a Kenshi; no son un cargador o API de CK3.

## Decisión para CK3

| Necesidad | Battle Brothers | Kenshi | Estado de CK3 |
|---|---|---|---|
| Obtener opciones reales | DOM y etiquetas actuales | Árbol MyGUI y captions | `.gui` identifica estructuras; falta demostrar lectura de instancias y texto evaluado |
| Recibir flechas | Hook de entrada Squirrel → JS | Receptor de teclado MyGUI | Falta demostrar captura/consumo en el contexto del menú |
| Mantener foco accesible | Cursor propio y clase visual | Cursor propio sobre widgets | Adoptar el mismo concepto; no exigir foco de Windows |
| Confirmar | Evento del elemento original | Evento del widget original | Identificados callbacks declarados; falta ruta ejecutable validada |
| Anunciar | JSON por log → compañera → lector | Tolk dentro del proceso | DLL confirmadas por el usuario; falta conectar el productor de datos |

La primera prueba debe ser **Configuración → leer un dato vivo → volver**, además de mover y anunciar opciones del menú. Es una acción reversible disponible sin depender de guardados. Conservar después el recorrido de Cargar previsto en el proyecto. No activar Salir ni cargar una campaña para probar navegación.

1. Comprobar si la GUI/script de CK3 puede resolver, en el contexto real de `frontend_main`, etiqueta, visibilidad y disponibilidad; recibir flechas; dirigir confirmación a la acción original; y emitir un anuncio estructurado. Las cuatro capacidades deben estar demostradas. Una función de consola o portapapeles observada en otro contexto no basta.
2. Si esas capacidades están expuestas, usar un mod de GUI/script y, si necesita transporte al lector, una compañera mínima. Un log deliberadamente producido por el mod es admisible si funciona también en el menú y en pausa, conserva mensajes y ofrece latencia aceptable. No hace falta un canal de comandos externo cuando las acciones permanecen dentro del juego.
3. Si faltan capacidades, identificar exactamente cuáles y desarrollar el adaptador C++ x64 necesario, siguiendo la separación de Kenshi. Antes de escribir hooks, demostrar cargador, versión, acceso a raíz/widgets, ciclo de vida y dispatch en el hilo correcto. No inventar un equivalente de KenshiLib.

En ambos casos, arriba/abajo mueve una identidad ligada al control activo, lee su nombre localizado y anuncia disponibilidad. El resaltado visual es deseable para que acompañantes puedan seguir la selección, pero el foco semántico no depende de `SetFocus` ni del movimiento del ratón. Intro debe ejecutar únicamente el control anunciado: en CK3 hay que resolver expresamente su asignación original a Continuar. Los modales suspenden la navegación del menú inferior; edición y pérdida de primer plano liberan la entrada.

## Reutilización y estado

Se consultaron las licencias locales: Battle Brothers incluye MIT y Kenshi incluye GPL versión 3, con avisos en fuentes que deben revisarse al reutilizarlas. No se copió código. Adaptar conceptos no establece compatibilidad binaria ni decide la licencia del nuevo proyecto.

**Completado:** comparación de implementaciones y revisión del diseño de CK3. **Pendiente:** la prueba de acceso al menú vivo de CK3 y su integración con Tolk. Esta investigación no instala ni implementa todavía la navegación dentro de CK3.
