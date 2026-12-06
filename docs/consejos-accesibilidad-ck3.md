# Empezar la accesibilidad de Crusader Kings III a partir de Kenshi

**Documento histórico, contextualizado el 2026-09-29.** La instalación 1.16.1, la ausencia de código y las pruebas pendientes descritas debajo corresponden a la investigación inicial. El proyecto actual es **Accessible CK3 (No OCR) 0.1.4 experimental**, sobre CK3 1.19.0.6: existe repositorio, instalación de desarrollo y navegación/lectura del menú confirmadas por el jugador. Intro/Escape en la bienvenida siguen fallando. Consultar [estado actual y herramientas](estado-y-herramientas-2026-09-29.md) antes de retomar los planes iniciales. OCR está excluido del proyecto, también donde el texto histórico lo admita.

Investigación original del 23 de septiembre de 2026. Dirigida al desarrollo en Windows con NVDA y al jugador ciego que verificará el resultado.

La recomendación es reutilizar el diseño de accesibilidad de **Walking Through the Black**, empezando por voz, navegación, identidad y verificación, y construir una integración propia para CK3. El primer objetivo útil es poder abrir una pantalla real, recorrer sus controles, ejecutar una acción y oír su resultado. Un saludo de Tolk demuestra la salida de voz; todavía no demuestra acceso al juego.

## 1. Qué se ha comprobado

Se han revisado documentación y código de Kenshi, los archivos del proyecto de CK3 y parte de la instalación local de este último, en solo lectura. También se han consultado fuentes originales de Paradox y Tolk. No se ha arrancado CK3 ni probado su interfaz con NVDA durante esta investigación.

| Elemento | Evidencia local |
|---|---|
| Proyecto de origen | `D:\repos\Kenshi accessible`. HEAD `3791845328666db0b33e3d4f73a8a5dedfc2bb35`, con cambios posteriores sin commit, principalmente radares por planta y filtro de audio. Se estudió el árbol de trabajo actual. |
| Proyecto de destino antes de este documento | `D:\repos\ck3`: `docs` vacía y `mod` con `Tolk.dll` y `nvdaControllerClient64.dll`. No había código, descriptor de mod ni instrucciones `AGENTS.md` en el destino. |
| DLL de voz | Ambas tienen cabecera PE `machine=0x8664`, x64. Esto acredita su arquitectura, no que CK3 las cargue ni que se hayan oído. |
| Instalación de CK3 | `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`. AppID `1158310`, build de Steam `18358489`. |
| Versión local | El manifiesto de Steam selecciona la rama `1.16.1`; `launcher\launcher-settings.json` declara `1.16.1 (Chamfron)`. No se ha tomado la versión más reciente de Internet como versión instalada. |
| Interfaz disponible para investigar | 344 archivos `.gui` bajo `game\gui`, más recursos de Jomini y Clausewitz. Son archivos, no 344 pantallas independientes. |

Huella del ejecutable inspeccionado, `binaries\ck3.exe`, SHA-256: `192C50423971627876795E213D4EA263F772FA9CDB00810C8627DF7783F342EB`. Conviene volver a comprobarla antes de cualquier investigación binaria posterior.

La documentación de Kenshi mezcla crónica, propuestas antiguas y correcciones recientes. Se debe priorizar código actual y evidencia fechada. Por ejemplo, hay funcionalidades confirmadas por el jugador y otras pendientes de NVDA; el mod no debe describirse como si todo Kenshi estuviera ya adaptado y verificado.

## 2. Cómo se consiguió la accesibilidad en Kenshi

### 2.1. Primero se cerró la conexión entre juego y lector

Kenshi dispone en este proyecto de una cadena concreta: el cargador de Ogre inicia RE_Kenshi; RE_Kenshi carga el plugin del mod, que utiliza KenshiLib para integrarse con el juego y MyGUI para leer y accionar la interfaz. El plugin envía texto a Tolk y este a NVDA, con SAPI como alternativa.

El primer hito fue oír nombre y versión al arrancar, y comprobar que al retirar el mod desaparecía el anuncio. Después se vinculó el saludo a la aparición del menú. Esto resolvió una incidencia real: `Tolk_Output` devolvía éxito, pero el anuncio de la ventana por NVDA podía interrumpir el saludo. **Una llamada aceptada no equivale a una frase oída.** La prueba y su evolución están en [primer-mod.md](<D:/repos/Kenshi accessible/docs/primer-mod.md>) y [Plugin.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Plugin.cpp>).

Esta cadena es específica de Kenshi. RE_Kenshi, KenshiLib, MyGUI, el punto de entrada `startPlugin` y el compilador v100 no constituyen una solución para CK3. En Kenshi v100 y la CRT compartida responden al contrato binario de sus dependencias; copiar esa configuración a CK3 carecería de justificación.

### 2.2. Se separó leer, navegar y ejecutar

El núcleo de las pantallas está dividido en cuatro responsabilidades:

| Pieza de Kenshi | Responsabilidad | Lección para CK3 |
|---|---|---|
| `Hooks` | Detecta pantallas y registra sus raíces y prioridades. | Saber qué ventana manda antes de leer o accionar algo. |
| `Widgets` | Produce elementos con rol, etiqueta, valor, estado, descripción y sección. | Convertir la interfaz en información estructurada, no en una cadena de texto suelta. |
| `Cursor` | Conserva la posición, gestiona edición y activa controles nativos. | La navegación necesita memoria del foco y reglas para volver. |
| `Keys` | Traduce teclas configurables a intenciones. | La lógica de navegación no debe depender de teclas concretas. |

Se inventariaron primero los layouts estáticos; después se contrastaron con el árbol vivo. Los archivos indicaban dónde mirar, pero no contenían todas las filas creadas durante la partida. En pantallas con columnas se aprendió a recorrer secciones completas: ordenar todos los elementos por su altura entrelazaba estadísticas y controles de aspecto.

Los controles deshabilitados siguen siendo información útil. Se leen con su estado, aunque no se ejecuten. Los iconos necesitan etiqueta, valor o descripción; descartarlos porque no tienen texto pierde funciones. Véanse [Widgets.h](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Widgets.h>), [Widgets.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Widgets.cpp>) y [Cursor.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Cursor.cpp>).

### 2.3. Se hizo alcanzable cada función antes de ampliarla

En Kenshi la secuencia fue percibir el entorno, desplazarse, identificar un objetivo e interactuar. El sonar enumera entidades; el explorador permite inspeccionar el mundo; selección y órdenes hacen alcanzables conversación, comercio, inventarios y construcción. Leer una conversación que el jugador no podía abrir no habría resuelto el bloqueo anterior.

Para CK3 la secuencia equivalente propuesta es:

**arrancar → orientarse en la pantalla → encontrar una persona o territorio → abrir su información → entender las acciones y requisitos → ejecutar → comprobar el resultado.**

El mapa y los personajes son necesarios, pero no requieren comenzar por un radar espacial. Una lista navegable de personajes, títulos y relaciones puede abrir antes el acceso a la partida.

### 2.4. Las acciones se apoyaron en el juego y se revalidaron

Kenshi activa botones mediante su mecanismo nativo y reutiliza órdenes, menús y callbacks del juego. No basta con escribir una variable que parezca representar el resultado. Inventario, construcción y selección enseñaron que el mismo nombre de función puede ocultar contratos distintos.

Cada acción necesita volver a comprobar objetivo, contexto y disponibilidad al confirmar. También debe observar su efecto: solicitud enviada, ventana abierta, cambio aplicado o rechazo son estados diferentes. La clasificación se apoya en identidad y capacidades nativas, no en nombres traducidos. La corrección de los recursos minerales es un ejemplo documentado en [identidad-nativa.md](<D:/repos/Kenshi accessible/docs/identidad-nativa.md>); las órdenes se estudian en [DefaultAction.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/DefaultAction.cpp>) y [menu-contextual-nativo.md](<D:/repos/Kenshi accessible/docs/menu-contextual-nativo.md>).

En CK3 esto significa conservar la selección de destinatario, requisitos, coste, opciones y confirmación de la interacción original. Un efecto de script que imponga un matrimonio no sustituye al envío normal de una propuesta matrimonial.

### 2.5. La voz tiene política propia y un historial separado

`Speech` centraliza limpieza, deduplicación y envío; `L10n` proporciona los mensajes propios traducidos antes de enviarlos. Navegación usa interrupción; eventos usan cola. Tolk se carga y utiliza desde un único hilo de voz y los hooks no esperan al lector. Se registran tanto la aceptación de la frase como el resultado posterior de Tolk. Véanse [Speech.h](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Speech.h>) y [Speech.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Speech.cpp>).

Hay un matiz que importa al reutilizarlo: la interrupción vacía la cola y existe un límite de tamaño. La cola de voz no es un archivo de sucesos. `Journal` conserva un historial acotado, y `Watcher` registra cambios aunque no todos se hablen inmediatamente. El historial fija una copia al abrirse para que nuevas entradas no desplacen la fila que se está leyendo. Véanse [Journal.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Journal.cpp>) y [Watcher.cpp](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Watcher.cpp>).

CK3 necesitará consultas a petición y avisos espontáneos. Un evento con decisión pendiente debe seguir localizable después de interrumpir su voz. No conviene anunciar cada cambio numérico ni cada fotograma. Al cargar, establecer una línea base; distinguir sucesos nuevos de avisos pendientes que siguen exigiendo respuesta.

## 3. Lo que CK3 ofrece y lo que aún falta demostrar

Paradox describe la interfaz y las interacciones como áreas modificables mediante su sistema de scripts, basado en Jomini sobre Clausewitz. Eso justifica investigar primero los recursos y las acciones expuestas del juego. No acredita por sí solo acceso a un lector de pantalla. Fuente: [Dev Diary #37, Making Mods](https://forum.paradoxplaza.com/forum/developer-diary/ck3-dev-diary-37-making-mods.1410656/).

Desde la versión 1.5 se documentan `scripted widgets` para añadir ventanas, con limitaciones de contexto: una ventana añadida no recibe automáticamente el contexto especial de todas las ventanas nativas. Fuente: [Dev Diary #87, Royal Modding](https://www.paradoxinteractive.com/games/crusader-kings-iii/news/dev-diary-87-royal-modding). La instalación local conserva instrucciones de ese mecanismo en `game\gui\scripted_widgets\_scripted_widgets.info`.

Estas son las pistas concretas comprobadas en los archivos instalados:

| Archivo bajo la instalación de CK3 | Lo observado | Uso para la investigación |
|---|---|---|
| `game\gui\frontend_main.gui` | Acciones `FrontEndMainView.OnNewGame` y `FrontEndMainView.OnLoad`. | Primer recorrido: localizar y activar Nueva partida o Cargar. |
| `game\gui\frontend_ingame_menu.gui` | `PauseMenu.Resume` y atajo de cierre. | Investigar prioridad del menú y recuperación del control. |
| `game\gui\shared\event_windows.gui` | `EventOption.IsValid`, `Select`, `GetTooltip` y `Reasons`. | Opciones, disponibilidad, explicación y acción deben viajar juntas. |
| `game\gui\interaction_menu_window.gui` | Contexto de personaje, nombre y acción de fijarlo. | Separar identidad de etiqueta y ofrecer navegación entre personas. |
| `game\gui\interaction_confirmation.gui` | Texto evaluable de la interacción y acciones de cierre. | Mantener la confirmación original y su contexto. |
| `game\gui\shortcuts.shortcuts` | Teclas nativas por función. | Auditar conflictos antes de diseñar el teclado del mod. |
| `game\common\scripted_guis\00_character.txt` | Una GUI de script con contexto de personaje y efecto. | Estudiar el enlace entre interfaz y script; no confundirlo con una API de DLL. |

**Encontrar una expresión en un `.gui` no significa que ya sepamos evaluarla desde fuera del juego.** Tampoco significa que podamos llamar a ese método desde una ventana distinta: depende de su contexto. La primera investigación debe obtener texto ya resuelto, estado actual y una ruta de activación válida.

En particular, no se ha acreditado un equivalente de KenshiLib, una API nativa de plugins, acceso arbitrario a DLL desde script ni un canal IPC utilizable por un mod de CK3. Poner `Tolk.dll` en `mod` no crea ninguno de ellos. El directorio `reader_export` tampoco prueba una salida para NVDA: su archivo explicativo describe transformaciones del flujo de tokens durante la lectura de archivos.

## 4. Decidir la arquitectura mediante una prueba pequeña

Antes de desarrollar muchas pantallas, resolver una sola conexión completa: **dato vivo de CK3 → representación accesible → voz → orden del jugador → acción nativa → resultado observado**.

| Vía a investigar | Qué debe demostrar | Cuándo elegirla |
|---|---|---|
| Accesibilidad nativa de Windows, si se expone | Texto, estados, identidad y acciones suficientes en la ventana real, diferenciando launcher y juego. | Si el inventario con NVDA/UI Automation encuentra una superficie útil. Todavía no se ha probado. |
| Mod de GUI/script con aplicación compañera | Acceso a datos y comandos necesarios, más un canal real y medido de comunicación con la compañera. | Si una prueba demuestra ambos sentidos y funciona también en los estados necesarios del menú y la pausa. |
| Integración nativa en el proceso | Carga reproducible, lectura del contexto vivo, ejecución en el hilo correcto y compatibilidad con la versión instalada. | Si las vías anteriores no proporcionan el recorrido y se justifica la investigación adicional. |

La preferencia inicial es explorar la GUI y los scripts existentes. La elección definitiva queda pendiente de esa prueba. Una aplicación compañera puede cargar Tolk con facilidad, pero no obtiene por ello la información de CK3. Un named pipe necesita un extremo dentro del juego o un productor verificado; dibujarlo en la arquitectura no lo implementa.

Si se ensaya un puente por registros, medir primero si puede emitir **el texto evaluado necesario**, cuándo se vacía a disco y si funciona en menú y pausa. Una salida de depuración parcial o retrasada no debe convertirse por suposición en la API del mod. Un canal solo de salida tampoco resuelve la entrada.

Para cualquier puente propuesto, definir versión de protocolo, sesión de partida, secuencia, identidad del elemento, estado de conexión y respuesta a órdenes. Rechazar comandos de una pantalla o sesión anterior. Si se pierde el enlace, anunciarlo y conservar una salida accesible; evitar repetir acciones pendientes al reconectar.

OCR y clics por coordenadas pueden ayudar a investigar una pantalla. Su uso como base del mod necesitaría resolver errores de lectura, escala, ventanas superpuestas y confirmación del objetivo. La prioridad es conseguir información semántica y acciones identificables.

## 5. Qué reutilizar del código y qué rediseñar

| Componente de Kenshi | Reutilización aconsejada |
|---|---|
| `Speech`, `L10n`, `KeyValues`, `Log`, parte de `Config` | Candidatos a portar, revisando rutas, ciclo de vida, dependencias y política de voz. Empezar con un programa mínimo de diagnóstico. |
| `Text` | Aprovechar Unicode y normalización; sustituir la interpretación del marcado de MyGUI por la que requieran los textos reales de CK3. |
| `Ring` y el modelo de elementos/secciones de `Widgets` | Reutilizar el comportamiento de navegación; crear un adaptador para los datos de CK3. |
| `Cursor`, `GameplayInput`, `Modal` | Reutilizar sus responsabilidades. La captura, liberación, foco y pausa requieren implementación y pruebas propias de CK3. |
| `Journal` y patrones de `Watcher` | Portar historial, prioridad, detección de cambios y presupuesto de voz; rediseñar las fuentes y la relevancia de los avisos. |
| `Hooks`, `Game.h`, llamadas MyGUI/OIS y offsets | Específicos de Kenshi. Reemplazar la integración completa. |
| Sonar, explorador, cámara, sonidos y filtros por planta | Referencias para una fase posterior. Primero diseñar navegación política, familiar y territorial. |
| Instalación y empaquetado | Reutilizar manifiesto, conservación de preferencias, versiones y comprobación de archivos. Adaptar ubicaciones y activación al sistema de CK3. |

Tolk documenta salida de voz y braille, API de C y compatibilidad x86/x64; también advierte que no es seguro para acceso concurrente. Su repositorio indica que no está en desarrollo activo. Puede usarse para el primer prototipo porque ya está disponible aquí, manteniendo una interfaz de voz que permita sustituirlo. Fuente: [repositorio original de Tolk](https://github.com/dkager/tolk).

Si se copia código de Kenshi, conservar sus avisos y licencia GPL-3.0-or-later; incorporar también las licencias y procedencia de las dependencias. No tratar los binarios presentes como un paquete listo para distribuir. El proyecto de CK3 aún debe documentar de dónde vienen y cómo se reproducen.

## 6. Diseño recomendado para la experiencia de CK3

### Elementos y contexto

Proponer un modelo independiente del motor con estos campos: identificador estable, sesión, ventana propietaria, sección, rol, etiqueta, valor, estado, descripción, acciones disponibles y origen de los datos. Los identificadores no deben ser el nombre traducido, el índice de una fila ni un puntero persistente sin validación.

Cada lectura debe distinguir `completa`, `parcial`, `no disponible` y `vacía`. «No tengo datos» no significa «no hay vasallos». Si una lista se pagina, filtra o limita, decirlo y permitir continuar. Mantener el foco por identidad al reordenar; si el elemento desaparece, explicarlo y elegir una posición predecible.

Los personajes necesitan contexto para desambiguar: título, relación con el jugador y otra información visible pertinente. Los territorios necesitan distinguir provincia, condado, título y poseedor cuando el juego los distinga. Un cambio de gobernante no debe dejar fijadas todas las consultas al personaje anterior.

La lectura debe respetar la información disponible para el jugador. Un volcado de depuración puede incluir datos ocultos que la interfaz normal no revela; no convertirlo directamente en una ficha hablada sin comprobar ese límite. Distinguir un dato desconocido de uno igual a cero.

### Teclado y lectura

Adoptar intenciones sencillas: elemento anterior/siguiente, sección anterior/siguiente, activar, ajustar, describir, repetir y volver. Hacer las teclas configurables tras inventariar las nativas.

Hay conflictos ya comprobados en la instalación local: Re/Av Pág controla zoom; Inicio va a la capital; Retroceso es una forma de volver; Escape cierra ventanas y tooltips; Intro confirma; espacio pausa; F1–F10 abre distintos paneles. Por tanto, no copiar directamente el teclado de Kenshi. En un campo de texto, permitir edición normal; fuera de la ventana del juego, dejar de consumir entrada y cancelar teclas retenidas.

CK3 necesita lectura extensa desde el principio. Dar acceso separado a título, cuerpo, opciones, consecuencias y requisitos; permitir releer por párrafos. Mantener una pila de descripciones para entrar en un término o personaje y volver al punto anterior. Traducir iconos con significado a etiquetas, conservando signos, cantidades y probabilidades. No borrar indiscriminadamente todo lo que aparezca entre corchetes: puede ser una expresión aún sin resolver que deba diagnosticarse.

Los nombres y frases del juego deben proceder del texto evaluado para el idioma activo. Reservar `L10n` para las instrucciones y mensajes añadidos por el mod. No reconstruir a mano la gramática de los eventos ni sus resultados desde claves estáticas.

### Pausa, ventanas y acciones

En una primera versión, acotar el uso a un jugador. Registrar si la pausa fue del usuario, del juego o del mod, y restaurar únicamente lo que el mod cambió cuando siga siendo válido hacerlo. Una ventana de evento puede exigir su propia pausa; cerrar una lista accesible no debe deshacerla. Multijugador necesita otro diseño y validación.

El foco debe pasar a la ventana que esté realmente delante. Un diálogo de confirmación impide activar el menú inferior. Revalidar existencia, contexto y disponibilidad antes de ejecutar; después esperar la actualización del juego y volver a leer. Distinguir «propuesta enviada» de «propuesta aceptada» y «orden solicitada» de «acción terminada».

### Personas y mapa

La primera alternativa al ratón debería recorrer gobernante, familia, corte, vasallos, señor y personajes encontrados mediante las búsquedas del juego, según la información que la integración consiga exponer. Añadir títulos propios, capital y territorios vecinos como listas con acciones de abrir, fijar y regresar.

Una orientación territorial útil expresa relaciones: pertenece a, limita con, está ocupado por, forma parte de. Para ejércitos, separar vecindad geográfica de movimiento permitido, ruta, llegada y coste. Una frontera compartida no prueba que un ejército pueda cruzarla. La sonificación espacial puede complementar estas listas después de validar selección y movimiento.

## 7. Orden de trabajo propuesto y criterios de salida

Cada fase debe dejar algo que el jugador pueda alcanzar desde lo ya accesible. Los siguientes hitos son propuestas, no trabajo ya implementado.

| Fase | Entregable | Para darla por verificada |
|---|---|---|
| 0. Línea base | Ficha de versión, idioma, DLC activos, mods, resolución, escala y comportamiento de NVDA desde Steam. | Saber qué lee el launcher, cómo se activa el mod y en qué punto deja de poder avanzar el jugador. |
| 1. Voz e integración mínima | Diagnóstico de Tolk y una pantalla real conectada a voz y teclado. | Oír nombre/versión, un texto vivo y un cambio; abrir/cerrar una ventana mediante su acción normal sin dejar entrada bloqueada. |
| 2. Entrada autónoma | Menú, carga y selección mínima de una nueva partida, cuadros iniciales y confirmaciones. | Llegar a una campaña pausada sin intervención visual y poder cancelar el proceso. |
| 3. Lectura básica de partida | Pausa/velocidad, fecha, gobernante, recursos visibles y apertura/cierre de su ficha. | Oír valores actuales, cambiar de sección y recuperar el foco después de un popup. |
| 4. Ciclo jugable mínimo | Evento con todas sus opciones, requisitos y consecuencias; acción nativa y resultado. Guardar y cargar desde teclado. | Elegir con información suficiente, avanzar el tiempo, revisar lo ocurrido y recuperar una partida de prueba. |
| 5. Gestión y relaciones | Familia, corte, consejo, vasallos, decisiones e interacciones. | Encontrar al destinatario, entender disponibilidad, completar/cancelar y comprobar el estado posterior. |
| 6. Territorio y guerra | Títulos, vecindad, ejércitos, rutas, asedios y avisos. | Seleccionar destino y ordenar usando las reglas del juego; conocer resultado, cambio de situación y alertas pertinentes. |

La fase 2 puede empezar investigando una partida preparada, pero eso es una herramienta de desarrollo: no sustituye a hacer alcanzable el inicio. Guardar y cargar entran pronto porque permiten ensayar sin repetir todo el recorrido.

Primeras tareas concretas para la próxima sesión de desarrollo:

1. Crear una ficha de entorno con la versión local indicada arriba y una auditoría real con NVDA; tratar launcher y juego como superficies separadas.
2. Inventariar los controles de `frontend_main`, `frontend_load`, selección inicial y menú de pausa, siguiendo sus plantillas y enlaces; guardar solo referencias necesarias en el repo.
3. Preparar un diagnóstico de voz x64 que registre carga, lector detectado y resultado. Comprobar nombre/versión audibles sin confundir esta prueba con integración de CK3.
4. Investigar la fuente de texto evaluado, visibilidad y activación de un control concreto de la pantalla inicial. Resolver la comunicación con la voz, si hace falta compañera.
5. Demostrar abrir Cargar y volver, con foco correcto, teclado liberado y repetición del recorrido. Si falla la vía, documentar qué capacidad falta antes de ampliarla.
6. Registrar la decisión de arquitectura y la evidencia de esa prueba; entonces implementar el modelo compartido de elementos y navegación.
7. Hacer una instalación y retirada reproducibles del prototipo y comprobar que se conserva la configuración del usuario.

## 8. Errores reales de Kenshi que conviene convertir en pruebas de CK3

| Incidencia de origen | Comprobación que conviene preparar |
|---|---|
| El saludo tenía retorno correcto de Tolk pero no se oía. | Escuchar desde el arranque, probar repetir y registrar cada tramo de la cadena. |
| Escape era procesado por dos rutas y cerraba dos niveles. | Una pulsación produce una intención; comprobar también suelta, repetición y Alt+Tab. |
| Prospección confundía una raíz existente con una ventana abierta. | Contrastar visibilidad efectiva y ventana activa, no solo existencia del objeto. |
| El lector buscaba `BountyText` como nombre de panel, pero el panel era `BountyPanel`; la prueba simulada repetía el error. | Obtener el contrato del juego real antes de construir la simulación; comparar con una pantalla y log reales. |
| El callback de una pantalla podía crear o destruir widgets durante la llamada. | Invalidar referencias y reconstruir después de la acción; probar cierre, carga y sustitución de ventana. |
| Un muro detectado por el explorador quedaba fuera del sonar por el filtro de categorías. | Auditar incluidos y descartados; ausencia de una categoría no prueba ausencia del objeto. |
| La comprobación genérica de espacio rechazaba una ranura válida de equipamiento. | Probar la misma ruta que usa la acción nativa; no inventar una condición previa por el nombre de una función. |
| Un cierre de construcción provocó recursión al consultar de nuevo un método interceptado. | Probar reentrada y ciclo de vida real del hook, además de lógica aislada. |

Evidencia: [prospeccion.md](<D:/repos/Kenshi accessible/docs/prospeccion.md>), [estadisticas-objetivo-fidelidad.md](<D:/repos/Kenshi accessible/docs/estadisticas-objetivo-fidelidad.md>), [construccion-accesibilidad.md](<D:/repos/Kenshi accessible/docs/construccion-accesibilidad.md>) e [inventario-movimiento.md](<D:/repos/Kenshi accessible/docs/inventario-movimiento.md>).

## 9. Verificación, diagnóstico y entrega

Mantener cuatro estados distintos: investigado, implementado, comprobado técnicamente y confirmado por el jugador con NVDA. Las comprobaciones aisladas pueden cubrir navegación, traducciones, invalidez de referencias y protocolo; no acreditan que se lea la pantalla correcta ni que la acción nativa funcione.

Cada cambio debe tener una prueba breve reproducible desde una pantalla alcanzable. Registrar versión y hash del artefacto instalado, recorrido, resultado esperado, resultado observado y qué queda pendiente. Pedir confirmación auditiva del comportamiento nuevo antes de declararlo utilizable; una frase general de aprobación no verifica todos los escenarios posibles.

El log debe contar lo que se observa: pantalla, contexto, identificador, rol, etiqueta evaluada, valor, disponibilidad, causa del descarte, acción solicitada y resultado. Separar fallos de lectura, entrada, comunicación y voz. No llenar cada fotograma con el mismo estado. Al informar un problema, debe bastar la hora y lo que oyó el jugador para localizar la evidencia.

Para el primer recorrido, comprobar al menos: abrir y cerrar varias veces, ventana superpuesta, elemento deshabilitado, lista vacía, texto sin resolver, pérdida de foco, pulsación mantenida, carga de otra partida y restauración de pausa. Inglés y español son especialmente útiles para detectar identidades basadas por error en etiquetas.

La instalación de desarrollo debe ser explícita y reversible. El archivo local del launcher declara la carpeta de datos bajo Documentos de Windows; resolver esa carpeta con el sistema, porque puede estar redirigida. Mantener separados código fuente, payload del mod, compañera si existe y datos del jugador. Probar manifiesto, reinstalación y conservación de preferencias en una carpeta de prueba, sin lanzar instaladores ajenos contra rutas supuestas.

No copiar el instalador de Kenshi cambiando tres constantes: CK3 tiene su propio descriptor, activación de mods y launcher. Comprobar cómo se realiza la activación en esta versión y que el usuario puede hacerlo. Evitar editar archivos originales y no asumir que hacen falta privilegios de administrador para un mod instalado en la carpeta del usuario. La compatibilidad con otros mods, logros, Ironman, DLC y multijugador debe constar como pendiente hasta comprobar cada alcance pertinente.

## 10. Referencias de trabajo

Además de los enlaces junto a cada conclusión, estas son las entradas recomendadas para continuar:

- [Kenshi: pasos iniciales](<D:/repos/Kenshi accessible/docs/pasos-iniciales.md>): decisiones, fases, instalación y correcciones históricas. Leer las notas recientes antes de aplicar una propuesta antigua.
- [Kenshi: Hooks](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Hooks.cpp>) y [Game.h](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Game.h>): integración con el motor y separación de dependencias.
- [Kenshi: Modal](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Modal.cpp>) y [GameplayInput](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/GameplayInput.cpp>): propiedad de pausa y teclado.
- [Kenshi: Text](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/Text.cpp>) y [L10n](<D:/repos/Kenshi accessible/src/WalkingThroughTheBlack/L10n.cpp>): tratamiento central del texto y mensajes propios traducibles.
- [Kenshi: instalación de desarrollo](<D:/repos/Kenshi accessible/tools/dev-install.ps1>): payload y conservación de archivos personalizados.
- [CK3 local: ajustes del launcher](<C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III/launcher/launcher-settings.json>): versión y ubicación de datos declaradas.
- [CK3 local: menú principal](<C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III/game/gui/frontend_main.gui>) y [opciones de eventos](<C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III/game/gui/shared/event_windows.gui>): dos puntos de entrada para contrastar texto, estado y acción.
- [CK3 local: atajos](<C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III/game/gui/shortcuts.shortcuts>) y [scripted widgets](<C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III/game/gui/scripted_widgets/_scripted_widgets.info>): contratos presentes en la versión instalada.

Las fuentes de Paradox citadas son documentos históricos sobre capacidades del motor. Las expresiones y rutas locales corresponden a 1.16.1. Cualquier portado a otra versión debe volver a contrastar los archivos y el comportamiento vivo antes de declararse compatible.
