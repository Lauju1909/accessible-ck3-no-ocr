# Evaluación de accesibilidad de CK3 sin OCR

Fecha: 23 de septiembre de 2026. Alcance: investigación, lectura de la instalación y definición del trabajo; todavía no se ha implementado ni probado un mod accesible.

Actualización posterior: nombre confirmado **Alfred's Accessible CK3**. La [evaluación del menú inicial](menu-inicial.md) documenta una auditoría viva con Computer Use e Inspect: UIA/MSAA no exponen los botones del menú en la configuración probada. Esa evidencia posterior resuelve la auditoría pendiente descrita en la investigación inicial de este documento; siguen pendientes la integración interna y el recorrido con lector.

## 1. Recomendación

Desarrollar un **puente semántico hacia la interfaz real de CK3**: obtener sus controles y textos evaluados, ofrecer foco y navegación por teclado, ejecutar las acciones originales y comunicar su resultado al lector. El objetivo incluye la información narrativa, los tooltips, el mapa y las confirmaciones; no basta con leer los botones.

La arquitectura objetivo está definida, pero su conexión con el motor sigue pendiente de una prueba. La [comparación posterior de Battle Brothers y Kenshi](comparacion-battle-brothers-kenshi.md) actualiza la elección de implementación: adoptar un cursor lógico vinculado a controles originales; verificar primero las capacidades de GUI/script y recurrir a integración nativa x64 para las que no estén expuestas. UIA/MSAA ya resultó insuficiente en el menú auditado; esto no obliga por sí solo a una DLL. Un log puede transportar mensajes semánticos propios, aunque leer logs ordinarios no reconstruye la GUI. No hay evidencia suficiente para prometer que un mod exclusivamente de scripts resuelva todo el acceso. Esta actualización prevalece sobre la preferencia nativa inicial expuesta más adelante.

**OCR está excluido**, también como respaldo. La captura aportada ayuda a entender las secciones de la pantalla; no se utilizará como fuente de datos del mod. Tampoco se propone lectura visual mediante IA, reconocimiento de plantillas o clics fijos por coordenadas.

Este informe distingue la petición del usuario de las sugerencias del [documento anterior](consejos-accesibilidad-ck3.md). Se conservan sus ideas útiles sobre foco, voz, identidad y validación, pero sus propuestas no son autorizaciones ni requisitos. No se ha vuelto a auditar el proyecto de Kenshi ni se da por reutilizable su integración binaria.

## 2. Evidencia local actualizada

La instalación examinada es `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`. Las rutas de la tabla son relativas a ella.

| Comprobación | Resultado observado |
|---|---|
| Versión declarada en `launcher/launcher-settings.json` | **1.19.0.6 (Scribe)**, coincidente con la captura del usuario. |
| Manifiesto de Steam `appmanifest_1158310.acf`¹ | AppID 1158310, build **23530548**, rama **public**. |
| Arquitectura de `binaries/ck3.exe` | PE `0x8664`, x64. La información de versión de archivo de Windows estaba vacía; se usó la configuración del launcher. |
| Archivos bajo `game/gui` | **373 archivos `.gui`**, no 373 pantallas ni una cifra de cobertura. |
| Estado del proyecto al comenzar | `docs/consejos-accesibilidad-ck3.md` y dos DLL en `mod/`; sin descriptor, código, compilación, pruebas o repositorio Git. |
| Lector local | `C:\Program Files (x86)\NVDA\nvda.exe` declara **2025.3.2**. Se observaron procesos de NVDA y CK3. |
| Prueba viva de CK3 | Durante esta investigación no se auditó el árbol UIA/MSAA, no se activaron controles ni se probó la salida al lector dentro de CK3. El usuario confirmó después que ambas DLL funcionan correctamente en otros proyectos. |

¹ Ruta exacta del manifiesto: `C:\Program Files (x86)\Steam\steamapps\appmanifest_1158310.acf`.

El documento anterior describe otra instalación: 1.16.1, build 18358489 y 344 archivos GUI. Esos valores y su hash anterior no se deben usar para el desarrollo actual. No se modificó el documento histórico.

Huellas SHA-256 calculadas en esta revisión:

```text
ck3.exe
2D00FF3101EF70B566F2FCBAE292F09263199C80E9DC8F139B82D7D96F83DB86
mod/Tolk.dll
E09C215AC957B7693D6A57508A4BD5A701F12DF6E846674774C87D672F04FFF4
mod/nvdaControllerClient64.dll
41C1F5DF5997E798FCFBF7C8F2589DE811E768B069A60710600CF57CB23A0B09
```

Las dos DLL son x64. `dumpbin /exports` confirmó las funciones públicas de Tolk y solo cuatro funciones en la DLL local de NVDA: `nvdaController_testIfRunning`, `nvdaController_speakText`, `nvdaController_cancelSpeech` y `nvdaController_brailleMessage`. **El usuario confirma que ambas DLL funcionan correctamente y las ha utilizado en otros proyectos sin problemas.** Se acepta esa experiencia como validación de su funcionamiento general y se reutilizarán los binarios existentes; no hace falta repetir una prueba aislada para demostrarlo. Sigue pendiente su integración en CK3. Su procedencia no se auditó en esta revisión. No asumir `speakSsml`, `getProcessId` o `isSpeaking` porque aparezcan en documentación más reciente: la API documenta requisitos de versión y errores cuando una función no está disponible. [Fuente: NV Access, controller client](https://raw.githubusercontent.com/nvaccess/nvda/master/extras/controllerClient/readme.md).

## 3. Qué permiten inferir los archivos del juego

| Archivo y líneas verificadas | Hallazgo y consecuencia |
|---|---|
| `game/gui/frontend_main.gui:777–816` | `new_game_button` usa `FrontEndMainView.OnNewGame`. Cargar tiene `load_game_button_disabled` y `load_game_button`, cuya visibilidad depende de `FrontEndLoadView.CanDoContinue`; la acción disponible es `FrontEndMainView.OnLoad`. Una lista estática no sabe cuál está vigente. |
| `game/gui/frontend_load.gui:77,125,260–275` | La lista usa `FrontEndLoadView.GetSaveGames`, la vuelta `OnBack`, y cada fila `SaveGameItem.Select`, `IsSelected` y `GetName`. Sirve para comprobar datos variables y foco. |
| `game/gui/shared/event_windows.gui:85–88,126,170` | Opciones con `EventOption.IsValid`, `Select`, `GetTooltip` y `Reasons`. Deben exponerse texto, requisitos, consecuencias y estado antes de elegir. |
| `game/gui/frontend_ingame_menu.gui:84–85` | Cierre por atajo y `PauseMenu.Resume`; requiere evitar que una misma pulsación active dos rutas. |
| `game/gui/interaction_confirmation.gui:253,406` | Descripción de efectos y acción `CharacterInteractionConfirmationWindow.Send`. Conservar la confirmación y distinguir envío de aceptación. |
| `game/gui/scripted_widgets/_scripted_widgets.info` | Permite declarar widgets adicionales mediante ruta y nombre; no describe salida de voz ni carga de plugins nativos. |
| `game/reader_export/_reader_export.info` | Procesa tokens al leer archivos. No es una exportación para lectores de pantalla. |
| `game/gui/shortcuts.shortcuts` | Tab abre la lista de acciones; números tienen usos de menú/velocidad, F1–F10 paneles, espacio pausa, Inicio capital y Re/Av Pág zoom. Es necesario diseñar los atajos por contexto. |

Las búsquedas acotadas en recursos de GUI de `game`, `jomini` y `clausewitz` no encontraron referencias a NVDA, Tolk o UI Automation. Esto **no prueba su ausencia en el ejecutable** ni sustituye una auditoría de Windows.

Paradox documenta GUI modificable y un sistema de interacciones en script sobre Jomini/Clausewitz. También explica que los widgets añadidos no reciben automáticamente los contextos especiales de las ventanas creadas desde código. Esto justifica estudiar las ventanas originales y limita la idea de construir una ventana universal que pueda llamar a cualquier acción. [Making Mods](https://forum.paradoxplaza.com/forum/developer-diary/ck3-dev-diary-37-making-mods.1410656/), [Royal Modding](https://www.paradoxinteractive.com/games/crusader-kings-iii/news/dev-diary-87-royal-modding).

Una expresión como `[SaveGameItem.GetName]` en un archivo es una receta que evalúa el juego, no el nombre actual de una partida ni una función exportada que podamos invocar desde C++. Esa conexión es el principal trabajo pendiente.

## 4. Elección de la vía de integración

| Vía | Ventaja | Condición para adoptarla |
|---|---|---|
| UI Automation/MSAA existentes | Puede proporcionar semántica y acciones sin adaptar internamente el motor. | Medir en CK3 nombres, roles, estados, foco, contenido dinámico y activación; que aparezca la ventana no basta. |
| GUI/script y puente comprobado | Reutiliza los mecanismos modificables del juego. | Demostrar información evaluada y comunicación bidireccional suficiente también en menú, pausa y modales. No se ha encontrado ese contrato todavía. |
| Adaptador nativo de la GUI | Es la vía que recomiendo investigar si las anteriores no cubren el recorrido; permite aspirar a reutilizar controles y acciones originales. | Identificar árbol/contextos reales, carga, ABI, ciclo de vida y ejecución segura en el hilo del juego. No hay un cargador o SDK de CK3 verificado en este proyecto. |
| Lectura de guardados o logs como fuente principal | Puede ayudar a diagnóstico o análisis estático. | No satisface por sí sola pantalla activa, tooltip, modalidad, edición y activación. No adoptarla como interfaz accesible general. |

Un hook del dibujo que solo encuentre cadenas tampoco resuelve roles, identidades o acciones. Si hace falta investigación binaria, debe orientarse a widgets, contextos, localización evaluada y despacho de comandos, no a reconstruir la pantalla a partir de píxeles o glifos.

UIA es tanto una fuente posible como una salida futura: un proveedor implementado por el mod podría exponer los elementos del juego a lectores. Crear ese proveedor no obtiene mágicamente los datos. Microsoft describe proveedores para controles personalizados y fragmentos alojados en ventanas. [UI Automation Providers Overview](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-providersoverview).

### Componentes propuestos

1. **Adaptador CK3.** Lee instantáneas semánticas de la ventana activa y ejecuta acciones originales. Solo este componente conoce el motor y sus particularidades por versión.
2. **Modelo y navegación.** Identidad por sesión/ventana/generación, secciones, rol, nombre, valor, estados, descripción, relaciones, acciones y procedencia. Gestiona foco, modales, listas y retorno.
3. **Texto y lector.** Conserva texto ya evaluado, estructura narrativa y significado de iconos. Salida intercambiable mediante Tolk o controller client; historial, prioridades, repetición y lectura por partes.
4. **Exposición UIA, si procede.** Nombres y roles separados, propiedades, patrones de acción/valor/selección/texto según el control y eventos de foco/cambio. Facilita revisión y braille estructurado más allá de frases enviadas a la voz. Su compatibilidad deberá probarse por lector.
5. **Diagnóstico e instalación.** Registros acotados, identificación de versión, cobertura por pantalla, carga/desactivación reproducible y conservación de preferencias.

Propongo C++ para el adaptador nativo y el núcleo inicial, con MSVC x64 y CMake. Una compañera C# es opcional para diagnóstico o configuración, si aporta una ventaja demostrable; no es requisito inicial ni debe obligar a abandonar la GUI del juego. No copiar estructuras STL del motor a través de una ABI desconocida.

Si se separan procesos, el puente deberá identificar sesión, revisión, elemento y solicitud; comprobar antigüedad y duplicados; devolver rechazo o resultado observado; y tolerar desconexiones sin volver a ejecutar órdenes. La aplicación externa no deberá obtener control del juego mediante coordenadas. Sin productor dentro de CK3 o API semántica utilizable, el transporte sigue sin resolver la integración.

Tolk permite voz y braille con varios lectores, pero su proyecto declara que no está en desarrollo activo y no es seguro para llamadas concurrentes. Mantenerlo encapsulado y usar un solo hilo para sus llamadas. NVDA directo es otra salida posible; se elegirá un único canal por ejecución para evitar duplicados. [Repositorio original de Tolk](https://github.com/dkager/tolk).

## 5. Herramientas necesarias y estado comprobado

| Herramienta | Para qué | Estado y decisión |
|---|---|---|
| NVDA y sus herramientas de diagnóstico | Probar voz, foco, lectura y revisión. | NVDA 2025.3.2 presente. Registrar configuración y validación auditiva; el visor de voz complementa, no sustituye, escuchar. |
| Inspect.exe del Windows SDK | Auditar UIA y MSAA. | Disponible en SDK **10.0.26100.0**, x64; también hay SDK 10.0.19041.0. Es suficiente para empezar. [Documentación de Microsoft](https://learn.microsoft.com/en-us/windows/win32/winauto/inspect-objects). |
| Accessibility Insights for Windows | Inspección UIA y comprobaciones complementarias. | Alternativa opcional; no encontrada en la ruta habitual examinada. Su ausencia allí no es un inventario completo del equipo. [Live Inspect](https://accessibilityinsights.io/docs/windows/getstarted/inspect/). |
| Visual Studio / Build Tools, C++ x64 y Windows SDK | Compilar y depurar el puente si se necesita integración nativa. | `vswhere` detectó Community y Build Tools 18 con herramientas C++. Community contiene **MSVC 14.50.35717**, `cl`, `link` y `dumpbin` x64. |
| CMake y Ninja | Compilación reproducible y pruebas del núcleo futuro. | Incluidos en Visual Studio: **CMake 4.1.1-msvc1** y **Ninja 1.12.1**, ambos ejecutados con `--version`. No están en PATH de esta sesión. |
| VS Code, ripgrep y Git | Editar, buscar contratos y registrar cambios. | Ejecutables presentes. El proyecto todavía no está inicializado como repositorio Git. |
| CWTools | Ayuda de edición y validación de scripts de Paradox. | Opcional. No encontrado entre las extensiones de la carpeta estándar inspeccionada. Confirmar reglas para 1.19; no sustituye pruebas del juego. [Proyecto del autor](https://github.com/cwtools/cwtools-vscode). |
| Tolk / NVDA controller client | Enviar texto al lector una vez obtenido. | DLL x64 con exports y hashes registrados; funcionamiento confirmado por el usuario en otros proyectos. Reutilizarlas. Preparar el enlace o carga dinámica para CK3 y verificar el recorrido integrado; documentar procedencia y licencias para distribución. |
| Ghidra y x64dbg | Análisis estático y depuración de contratos nativos si hace falta. | No localizados en PATH; instalación no verificada. Incorporarlos solo si UIA/script no cubren la prueba. Usar requisitos de la versión elegida. [Ghidra](https://github.com/NationalSecurityAgency/ghidra), [x64dbg](https://x64dbg.com/). |
| MinHook | Instrumentación de funciones nativas identificadas, si se justifica. | Dependencia condicional; no es un cargador de mods ni descubre funciones de CK3. [Repositorio del autor](https://github.com/TsudaKageyu/minhook). |
| .NET SDK | Posible herramienta externa en C#. | SDK **8.0.425** presente. No es necesario para el núcleo C++ ni motivo para elegir una compañera ahora. |

Rutas útiles comprobadas:

```text
C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\inspect.exe
C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe
C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.50.35717\bin\Hostx64\x64\dumpbin.exe
C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe
C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe
```

No se necesita comprar un sintetizador, contratar una API de IA ni instalar herramientas OCR. Tampoco conviene instalar todas las opciones de análisis nativo antes de saber qué contrato falta. El conjunto existente permite comenzar la auditoría y preparar un diagnóstico de voz.

## 6. Experiencia fiel a la GUI

La pantalla aportada contiene grupos distintos: partida individual, multijugador, utilidades/configuración, personaje de la semana y DLC. La navegación debe respetar esa organización y las ventanas que se abran, con acceso también al texto no interactivo. No mezclar la biografía del personaje de la semana con la selección principal ni omitir acciones porque sean iconos.

- **Foco y teclado:** recorrer por grupos; conservar el foco al volver; mantener selección/edición/ajuste según el control; bloquear las acciones de fondo durante un modal. Teclas configurables tras la auditoría de conflictos, incluida la configuración de NVDA.
- **Lectura extensa:** título, cuerpo por párrafos, opciones y consecuencias por separado; acceso a términos, personajes y tooltips anidados con retorno al punto anterior. No resumir obligatoriamente ni descartar probabilidades y signos.
- **Listas:** informar filtro, orden y posición; cargar páginas o filas virtualizadas cuando corresponda. Mantener el elemento por identidad ante cambios. Distinguir ausencia de datos de lista vacía.
- **Mapa:** selección y consulta por provincia/título/personaje, relaciones territoriales, modo del mapa y búsqueda nativa. Para ejércitos, comunicar ruta, restricciones y llegada del juego. Listas jerárquicas y sonificación opcional complementan la selección original; la vecindad geográfica no basta para inferir movimiento permitido.
- **Notificaciones:** avisos relevantes con prioridad e historial independiente de la cola de voz. Interrumpir una lectura no elimina una decisión pendiente. Establecer una línea base al cargar, sin anunciar todo el estado como nuevo.
- **Acciones y tiempo:** conservar costes, requisitos, destinatarios y confirmaciones; observar resultado antes de anunciar éxito. Respetar pausa, velocidad y propiedad de la pausa; no reanudar por cerrar una ayuda.
- **Información permitida:** leer lo que la GUI muestra o permite consultar al jugador, incluidos detalles accesibles por tooltip; no exponer secretos o datos de depuración adicionales. Una versión accesible no debe cambiar el desafío.

La primera validación puede limitarse a un jugador, NVDA y español, con comprobaciones en inglés para detectar identidades dependientes de traducciones. Esa delimitación ordena el trabajo, no reduce el objetivo de accesibilidad completa. Otros lectores, braille, DLC y multijugador tendrán cobertura y pruebas explícitas.

## 7. Primer experimento que decide la arquitectura

**Resultado exigido:** con el juego en su menú real, recorrer un control identificado, oír su etiqueta y estado actuales, activarlo por la ruta nativa, leer un dato de la ventana resultante y volver recuperando el foco.

1. Registrar versión/hash, idioma real, DLC y mods activos, lector, resolución y escala. El idioma del manifiesto de Steam no basta: la captura es española aunque el manifiesto indique inglés. Auditar launcher y CK3 por separado.
2. Con Inspect, revisar UIA y MSAA de la ventana de CK3: nombres, roles, hijos, visibilidad, disponibilidad, selección y patrones. Registrar resultados y limitaciones; no concluir fallo del juego si lo que falla es el acceso de la herramienta a la sesión.
3. Inventariar `frontend_main` y `frontend_load`, siguiendo plantillas, datamodels y contextos. Comprobar el control activo de Cargar y su tooltip; no asumir disponibilidad por la captura.
4. Si existe superficie suficiente, probarla. Si no, documentar las capacidades ausentes y realizar un experimento nativo acotado: carga reversible, reconocimiento de versión, lectura de un control, texto evaluado y dispatch en el hilo correcto. No ampliar decenas de pantallas antes de resolverlo.
5. Conectar la salida al lector y demostrar **Cargar → dato vivo de una fila/ventana → Volver**. En un perfil sin partidas, leer la indisponibilidad y usar una acción reversible disponible para completar la prueba; nunca forzar Cargar.
6. Repetir apertura/cierre, perder y recuperar foco, cambiar escala, provocar un modal y comprobar control deshabilitado. La pérdida de foco debe liberar el teclado. Una captura visual o un saludo de voz no cuentan como prueba del circuito.
7. Guardar registro de texto/estado/acción/resultado y pedir validación auditiva del recorrido implementado. La aceptación de `Tolk_Output` o un código 0 del controller client son pruebas de llamada, no de audición.

La decisión debe quedar en una nota de arquitectura: vía elegida, evidencia, contratos pendientes y criterio para abandonar un experimento fallido. Si no se obtiene semántica suficiente, reconocerlo y evaluar colaboración técnica con Paradox como vía adicional; no rellenar el vacío con OCR o una API inventada.

## 8. Desarrollo posterior y criterios de cobertura

| Hito | Resultado verificable |
|---|---|
| Entrada autónoma | Activar el mod mediante un procedimiento accesible, abrir CK3, configurar, cargar o iniciar una partida y alcanzar una campaña pausada; cancelar y regresar. |
| Partida básica | Leer fecha, velocidad, gobernante y recursos; abrir fichas y tooltips; recuperar foco tras avisos y cambios de ventana. |
| Ciclo jugable | Leer un evento completo, consultar todas sus opciones y efectos visibles, elegir por la acción original, observar resultado, guardar y cargar. |
| Gestión | Buscar personas, familia/corte/consejo, decisiones e interacciones con requisitos, destinatarios y confirmaciones. |
| Territorio y guerra | Seleccionar territorios y ejércitos, consultar rutas, ordenar acciones y seguir asedios/batallas con datos permitidos al jugador. |
| Cobertura ampliada | Completar las restantes pantallas y variantes de DLC; probar lectores, braille, configuraciones e interacciones entre mods por alcance declarado. |

Mantener una matriz por pantalla: texto, navegación, estado, activación, tooltips, listas, modales, retorno y validación humana. Diferenciar **investigado**, **implementado**, **comprobado técnicamente** y **confirmado por el jugador**. No equiparar un porcentaje de archivos adaptados con un porcentaje de jugabilidad.

Probar especialmente referencias invalidadas al cerrar/cargar, controles sustituidos, ordenación, filtros, reconexión, teclado retenido y versiones incompatibles. El adaptador nativo debe desactivar acciones cuando no reconoce el contrato; no intentar adivinar offsets tras una actualización.

## 9. Instalación, mantenimiento y AGENTS.md

Mantener el juego base en solo lectura. Preparar el mod de GUI con su descriptor cuando exista contenido; si se necesita componente nativo, documentar por separado su carga, archivos, versiones y retirada. Una carpeta con Tolk no es un mod de CK3 instalado. Resolver Documentos mediante Windows, conservar partidas y preferencias y usar un manifiesto que permita retirar solo los archivos propios.

Antes de distribuir, verificar procedencia y licencias de DLL y código reutilizado. No copiar archivos completos del juego al proyecto como documentación. Los cambios de GUI deben ser mínimos, con registro de conflictos; logros, Ironman, multijugador y compatibilidad con otros mods quedan pendientes de pruebas específicas.

Se ha creado [AGENTS.md](../AGENTS.md) en la raíz con las restricciones duraderas, el orden de investigación, la separación entre evidencia y propuestas, y los criterios de fidelidad y verificación. La documentación oficial indica que Codex descubre `AGENTS.md` desde la raíz del proyecto hacia el directorio de trabajo; sin raíz identificable comprueba el directorio actual. Mientras esta carpeta no sea un repositorio Git, iniciar las tareas en `D:\repos\ck3` evita depender del descubrimiento desde un subdirectorio. [OpenAI: instrucciones con AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

**Estado actualizado:** investigación inicial, auditoría UIA/MSAA del menú y comparación de los proyectos locales completadas; funcionamiento general de las DLL confirmado por el usuario. Pendientes: integración con la GUI viva y prueba auditiva del recorrido dentro de CK3. No se modificó la instalación de CK3 ni se implementó aún navegación en el juego.
