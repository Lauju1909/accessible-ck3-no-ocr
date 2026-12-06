# Evaluación de accesibilidad de CK3 sin OCR

**Actualización del 3 de octubre de 2026:** código revisado 0.1.16, commit `cc64223`. Las referencias siguientes a 0.1.4 y al fallo de cierre son históricas. Intro se corrigió en 0.1.6; ya existen selección de colecciones, controles y pila de ventanas. Consultar el [estado vigente](../README.md) y la [continuación de Reglas](nueva-partida.md#continuación-propuesta-reglas-editar-aplicar-y-reabrir).

Investigación inicial: 23 de septiembre de 2026. Estado actualizado: 29 de septiembre de 2026. Ya existe un mod experimental instalado, una compañera Python y navegación/lectura de once opciones del menú confirmadas por el jugador. Las propuestas iniciales se conservan donde se identifican como antecedentes.

**Estado vigente: Accessible CK3 (No OCR) 0.1.4 experimental.** UIA/MSAA resultó insuficiente para el menú, pero GUI/script, transporte semántico y Tolk/NVDA ya funcionan para su lectura y navegación. La entrada en Nueva partida está observada; Intro/Escape fallan al cerrar la bienvenida y la activación requiere diagnóstico. Véanse el [informe actualizado](estado-y-herramientas-2026-09-29.md), la [validación del menú](correccion-recorrido-menu.md) y la [incidencia del tutorial](tutorial-bienvenida.md).

## 1. Recomendación

Desarrollar un **puente semántico hacia la interfaz real de CK3**: obtener sus controles y textos evaluados, ofrecer foco y navegación por teclado, ejecutar las acciones originales y comunicar su resultado al lector. El objetivo incluye la información narrativa, los tooltips, el mapa y las confirmaciones; no basta con leer los botones.

La conexión de lectura con el motor está demostrada en el alcance del menú: productores en los controles originales, cursor lógico, mensajes propios y compañera Python con Tolk. La [comparación de Battle Brothers y Kenshi](comparacion-battle-brothers-kenshi.md) fundamenta esa separación. La siguiente investigación debe aislar el despacho de los atajos y ampliar cada pantalla con pruebas propias. La integración nativa x64 queda condicionada a una capacidad que GUI/script no proporcione; no se exige una DLL por la insuficiencia de UIA. El transporte por log sigue siendo experimental y no acredita acceso a todo CK3.

**OCR está excluido**, también como respaldo. La captura aportada ayuda a entender las secciones de la pantalla; no se utilizará como fuente de datos del mod. Tampoco se propone lectura visual mediante IA, reconocimiento de plantillas o clics fijos por coordenadas.

Este informe distingue la petición del usuario de las sugerencias del [documento anterior](consejos-accesibilidad-ck3.md). Se conservan sus ideas útiles sobre foco, voz, identidad y validación, pero sus propuestas no son autorizaciones ni requisitos. No se ha vuelto a auditar el proyecto de Kenshi ni se da por reutilizable su integración binaria.

## 2. Evidencia local y evolución

La instalación examinada es `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`. Las rutas de la tabla son relativas a ella.

| Comprobación | Resultado observado |
|---|---|
| Versión declarada en `launcher/launcher-settings.json` | **1.19.0.6 (Scribe)**, coincidente con la captura del usuario. |
| Manifiesto de Steam `appmanifest_1158310.acf`¹ | AppID 1158310, build **23530548**, rama **public**. |
| Arquitectura de `binaries/ck3.exe` | PE `0x8664`, x64. La información de versión de archivo de Windows estaba vacía; se usó la configuración del launcher. |
| Archivos bajo `game/gui` | **373 archivos `.gui`**, no 373 pantallas ni una cifra de cobertura. |
| Estado del proyecto al comenzar | `docs/consejos-accesibilidad-ck3.md` y dos DLL en `mod/`; sin descriptor, código, compilación, pruebas o repositorio Git. |
| Lector local | `C:\Program Files (x86)\NVDA\nvda.exe` declara **2025.3.2**. Se observaron procesos de NVDA y CK3. |
| Prueba viva de CK3 | La investigación inicial fue estática. Después se auditó UIA/MSAA y el jugador confirmó navegación/voz de las once opciones. La apertura de Nueva partida está observada; el cierre físico del tutorial falla. |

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

Las dos DLL son x64. `dumpbin /exports` confirmó las funciones públicas de Tolk y solo cuatro funciones en la DLL local de NVDA: `nvdaController_testIfRunning`, `nvdaController_speakText`, `nvdaController_cancelSpeech` y `nvdaController_brailleMessage`. **Se reutilizan los binarios validados por el usuario.** Su carga en la compañera y la lectura integrada del menú de CK3 ya se comprobaron; véase el [diagnóstico de Tolk y confirmación posterior](diagnostico-tolk.md). No hace falta repetir una prueba aislada de funcionamiento general. Procedencia y obligaciones de distribución siguen pendientes. No asumir `speakSsml`, `getProcessId` o `isSpeaking` por aparecer en documentación más reciente. [Fuente: NV Access, controller client](https://raw.githubusercontent.com/nvaccess/nvda/master/extras/controllerClient/readme.md).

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

Una expresión como `[SaveGameItem.GetName]` en un archivo es una receta que evalúa el juego, no el nombre actual de una partida ni una función exportada que podamos invocar desde C++. La evaluación viva ya está demostrada para los elementos adaptados del menú y del tutorial; las filas de Cargar necesitan su propia integración y prueba.

## 4. Elección de la vía de integración

| Vía | Ventaja | Condición para adoptarla |
|---|---|---|
| UI Automation/MSAA existentes | Puede proporcionar semántica y acciones si la superficie las expone. | Menú ya auditado: insuficiente. Reexaminar solo nuevas superficies o un cambio concreto de versión/configuración. |
| GUI/script y puente comprobado | Vía actual: expresiones nativas, navegación y mensajes propios hacia la compañera. | Lectura del menú confirmada; resolver activación física y validar cada nueva superficie. Las acciones siguen dentro del juego, sin necesitar órdenes desde Python. |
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

La implementación actual usa GUI/script y una compañera Python. C++ con MSVC x64 y CMake solo se propone para una necesidad nativa futura demostrada; migrar el núcleo o la compañera a C# no es un requisito para continuar. No copiar estructuras STL del motor a través de una ABI desconocida.

Si se separan procesos, el puente deberá identificar sesión, revisión, elemento y solicitud; comprobar antigüedad y duplicados; devolver rechazo o resultado observado; y tolerar desconexiones sin volver a ejecutar órdenes. La aplicación externa no deberá obtener control del juego mediante coordenadas. Sin productor dentro de CK3 o API semántica utilizable, el transporte sigue sin resolver la integración.

Tolk permite voz y braille con varios lectores, pero su proyecto declara que no está en desarrollo activo y no es seguro para llamadas concurrentes. Mantenerlo encapsulado y usar un solo hilo para sus llamadas. NVDA directo es otra salida posible; se elegirá un único canal por ejecución para evitar duplicados. [Repositorio original de Tolk](https://github.com/dkager/tolk).

## 5. Herramientas necesarias y estado comprobado

| Herramienta | Para qué | Estado y decisión |
|---|---|---|
| NVDA y sus herramientas de diagnóstico | Probar voz, foco, lectura y revisión. | NVDA 2025.3.2 presente. Registrar configuración y validación auditiva; el visor de voz complementa, no sustituye, escuchar. |
| Inspect.exe del Windows SDK | Auditar UIA y MSAA. | Disponible en SDK **10.0.26100.0**, x64; también hay SDK 10.0.19041.0. Es suficiente para empezar. [Documentación de Microsoft](https://learn.microsoft.com/en-us/windows/win32/winauto/inspect-objects). |
| Accessibility Insights for Windows | Inspección UIA y comprobaciones complementarias. | Instalación **1.1.2924.1** verificada el 2026-09-29 en `C:\Program Files (x86)\AccessibilityInsights\1.1\AccessibilityInsights.exe`. No consta uso previo en CK3. [Live Inspect](https://accessibilityinsights.io/docs/windows/getstarted/inspect/). |
| Visual Studio / Build Tools, C++ x64 y Windows SDK | Compilar y depurar el puente si se necesita integración nativa. | `vswhere` detectó Community y Build Tools 18 con herramientas C++. Community contiene **MSVC 14.50.35717**, `cl`, `link` y `dumpbin` x64. |
| CMake y Ninja | Compilación reproducible y pruebas del núcleo futuro. | Incluidos en Visual Studio: **CMake 4.1.1-msvc1** y **Ninja 1.12.1**, ambos ejecutados con `--version`. No están en PATH de esta sesión. |
| VS Code, ripgrep y Git | Editar, buscar contratos y registrar cambios. | Presentes; el proyecto ya es un repositorio Git. HEAD `9d46332`, con cambios posteriores de 0.1.2–0.1.4 sin commit al revisar. |
| CWTools | Ayuda de edición y validación de scripts de Paradox. | Opcional. No encontrado entre las extensiones de la carpeta estándar inspeccionada. Confirmar reglas para 1.19; no sustituye pruebas del juego. [Proyecto del autor](https://github.com/cwtools/cwtools-vscode). |
| Tolk / NVDA controller client | Enviar texto al lector una vez obtenido. | Carga integrada en la compañera y lectura del menú confirmadas. Reutilizar las DLL x64 existentes; documentar procedencia y licencias antes de distribuir. |
| Ghidra y x64dbg | Análisis estático y depuración de contratos nativos si hace falta. | No localizados en PATH; instalación no verificada. Incorporarlos solo si UIA/script no cubren la prueba. Usar requisitos de la versión elegida. [Ghidra](https://github.com/NationalSecurityAgency/ghidra), [x64dbg](https://x64dbg.com/). |
| MinHook | Instrumentación de funciones nativas identificadas, si se justifica. | Dependencia condicional; no es un cargador de mods ni descubre funciones de CK3. [Repositorio del autor](https://github.com/TsudaKageyu/minhook). |
| .NET SDK | Posible herramienta externa en C#. | SDK **8.0.425 y 10.0.401** verificados. La compañera actual usa Python; no se requiere migrarla. |
| Python | Generación, compañera y pruebas actuales. | **3.12.0 x64**; las 30 pruebas existentes aprobaron el 2026-09-29. |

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

## 7. Experimento inicial y criterios de avance

El plan inicial siguiente se conserva como referencia. La auditoría UIA y la lectura/navegación GUI → Tolk del menú ya se completaron. El trabajo inmediato es corregir Intro/Escape en el recorrido de Nueva partida, según [el diagnóstico actual](tutorial-bienvenida.md); después completar Cargar u otra acción reversible disponible. No repetir las fases ya demostradas.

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

Mantener el juego base en solo lectura. El mod ya dispone de generador, descriptor e instalación/reversión con manifiesto mediante los lanzadores de desarrollo. Documentos se resuelve mediante Windows. Véase [instalación de desarrollo](instalacion-desarrollo.md). Si se necesita un componente nativo, documentar por separado su carga, archivos, versiones y retirada.

Antes de distribuir, verificar procedencia y licencias de DLL y código reutilizado. No copiar archivos completos del juego al proyecto como documentación. Los cambios de GUI deben ser mínimos, con registro de conflictos; logros, Ironman, multijugador y compatibilidad con otros mods quedan pendientes de pruebas específicas.

[AGENTS.md](../AGENTS.md) conserva las restricciones duraderas y el orden de investigación. El proyecto ya está inicializado en Git; consultar el árbol de trabajo y la evidencia actual, porque el último commit no incluye todos los cambios posteriores.

**Estado al 2026-09-29:** integración GUI/script y Tolk instalada; lectura y navegación de once opciones confirmadas por el jugador. Bienvenida y retorno implementados parcialmente, con sonda interna aprobada pero fallo físico de cierre. Pendientes: diagnóstico de Intro/Escape, recorrido completo con teclado y lector y ampliación de pantallas. El [informe vigente](estado-y-herramientas-2026-09-29.md) reúne cobertura, herramientas y siguiente comprobación.
