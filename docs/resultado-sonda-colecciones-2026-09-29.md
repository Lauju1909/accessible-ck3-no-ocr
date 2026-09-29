# Primera ejecución de la sonda instalable

**Resultado vigente: revisión `.4` comprobada en ejecución**, sesión `51a70912-4884-4f6c-8748-0fc113745437`. El recorrido histórico y sus fallos se conservan debajo. Véase [informe completo](evidencia/colecciones-51a70912-revision4.json).

Sesión `4c1cc81e-875a-43e0-9f97-f70a5bf80ced`, ejecutada por el jugador. El comprobador encontró cero filas y cero eventos. No se acredita ninguna identidad ni reconstrucción de colección.

El registro del motor contiene:

```
[pdx_data_factory.cpp:1437]: Could not find data system function 'GetLandedTitleTemplate' in 'BookmarkCharacter.GetLandedTitleTemplate'.
```

También rechaza los callbacks de identidad y estado en `frontend_bookmarks.gui`, líneas 326, 327, 338 y 339 de esta generación. El volcado estático sí declara ese nombre como `Promote`, con retorno `LandedTitpleTemplate`; su presencia no acredita que pueda utilizarse en la expresión generada. No se ha identificado todavía una expresión alternativa válida.

El diagnóstico de Escape al final de la sesión muestra `bookmarks_active=true`, `tutorial_prompt=false` y `window` vacío. La condición de inicio de la sonda requiere `window=bookmarks`, por lo que tampoco está acreditada su entrada. No atribuir todos los síntomas exclusivamente al getter sin una nueva comprobación.

El comprobador anterior solo filtraba `console.cpp:1245`: su lista `console_errors` vacía omitía los errores de carga. Ahora informa también de errores relevantes de `pdx_data_factory` y `pdx_gui_factory`, y explica la ausencia total de mensajes. Se conserva el fallo cerrado y la protección de Empezar. Pendiente: resolver la evaluación de identidad y verificar la entrada y publicación en el motor antes de pedir repetir el recorrido.

## Revisión de la expresión

La revisión `0.1.6-collections-probe.2` termina la cadena en `BookmarkCharacter.GetLandedTitleTemplate.Self`. El volcado declara el primer acceso únicamente como `Promote`, mientras que `LandedTitpleTemplate.Self` sí es `Function`. La GUI original usa ese acceso como paso intermedio en `shared/coat_of_arms.gui:2006`; hay comparaciones `ObjectsEqual` terminadas en `.Self` en `event_window_widgets/event_window_widget_situation_info_dynastic_cycle.gui:47`. Esto fundamenta la corrección, pero no sustituye su prueba viva.

La revisión añade trazas `AAC_COLLECTION_TRACE1` de entrada e inicialización, con fase, ventana, actividad y modal. Son diagnóstico separado de las filas y del evento de reconstrucción; no cuentan como éxito de la sonda. Se mantiene la condición de ventana efectiva antes de recorrer la colección.

Comprobación del motor en perfil aislado `runtime/bookmark-collections-probe/93c4fa58-843a-401e-b07a-bfb50c4c412d`: la GUI corregida terminó de cargarse a las 07:53:50, con `error.log` vacío. Ese payload contenía el cambio `.Self`, anterior a las nuevas trazas. Se recibieron diagnósticos del menú, pero no se observó entrada a Nueva partida ni filas de colección. El proceso de prueba se cerró sin iniciar campaña; no se modificó el perfil habitual. Este resultado acredita la carga sin el error previo, no el funcionamiento de la colección ni la recuperación de la ventana accesible.

Validación técnica: 56 pruebas Python y 17 pruebas del instalador aprobadas; 11 pruebas específicas de la sonda repetidas tras añadir las comprobaciones de trazas. La revisión está preparada para otro recorrido del jugador mediante `dev_start_collection_probe.bat`, seguido de `check_collection_probe.bat`. La condición de entrada sigue pendiente de evidencia viva; las nuevas trazas permiten localizarla sin interpretar un resultado vacío como éxito.

## Segunda ejecución del jugador y revisión 3

Sesión `31b493e6-fb87-48bc-afa9-50eebc58d55d`: inicialización con `window=bookmarks`, actividad y ausencia de modal. Publicados tres grupos y cinco escenarios, todos con identidad `known`, índices consecutivos y visibilidad afirmativa. Grupo seleccionado `bm_group_1066`; escenario seleccionado `bm_1066_rags_to_riches`. Sin errores de carga ni de consola. No se publicaron personajes ni reconstrucción. La última traza indica `scenario_5`.

La GUI original oculta con `Bookmark.HasRequiredDLC` el control de cada escenario, mientras que el modelo contiene también entradas de DLC no disponibles. La sonda esperaba la animación de esas filas ocultas. La revisión `0.1.6-collections-probe.3` mueve la observación de escenarios y personajes a widgets diagnósticos sin ese filtro visual, vinculados a los mismos modelos vivos. Así puede registrar `visible=no`, activación deshabilitada y nombre vacío para filas ocultas. No añade controles visuales ni atajos. El callback de cambio sigue exclusivamente en el receptor nativo; el observador solo avanza sobre filas ocultas. También se incluyen tamaños de modelos en las trazas. Es una corrección implementada pendiente de ejecución viva, no evidencia de identidades de personajes resueltas.

## Ejecución de la revisión 3 y corrección del transporte

Sesión `69bb2bf3-a73d-4658-bd01-6271d1716077`: 27 filas publicadas (3 grupos, 7 escenarios y 5 personajes iniciales, después 7 escenarios y 5 personajes nuevos). Todos los candidatos publicados tienen identidad conocida; los dos escenarios ocultos se registran deshabilitados y con nombre vacío. Cambio observado de `bm_1066_rags_to_riches` a `bm_1066_hastings`, sin identidades de personaje arrastradas. Se recibió `collection_rebuilt_after_scenario_change` en generación `gg`. No hay errores de carga de GUI.

La comprobación global sigue fallando: el motor registró dos errores `You can't add new commands while the console is still running commands.` a las 08:08:37. No se ignoran aunque las filas esperadas estén presentes. La revisión `.4` elimina las llamadas directas a consola de los productores de sonda. Estos dejan mensajes en buzones separados para filas/eventos y las dos trazas; el único emisor de Nueva partida los alterna con voz y diagnóstico. Cada fila y transición de colección espera al vaciado del buzón anterior. No se cambia el transporte de la instalación normal. Pendiente de prueba viva de ausencia de colisiones.

## Revisión 4: comprobación satisfactoria

El jugador ejecutó `0.1.6-collections-probe.4`, sesión `51a70912-4884-4f6c-8748-0fc113745437`. El comprobador devuelve `passed=true`, sin fallos, errores de consola ni errores de carga GUI. Se recibieron 27 filas: 3 grupos, 7 escenarios y 5 personajes en `g`; 7 escenarios y 5 personajes en `gg`. Los índices son consecutivos en esas colecciones y todas las identidades publicadas son conocidas. Los dos escenarios ocultos se registran deshabilitados y con nombre vacío en ambas generaciones.

El escenario seleccionado cambia de `bm_1066_rags_to_riches` a `bm_1066_hastings`. Las cinco identidades de personaje se sustituyen por cinco del nuevo escenario, sin arrastre. Se recibe un único evento `collection_rebuilt_after_scenario_change` en `gg`. La entrada queda acreditada con ventana `bookmarks`, actividad afirmativa y sin modal.

Alcance: sonda interna comprobada técnicamente durante una ejecución del jugador. Acredita identidad, índice y visibilidad para las filas observadas y reconstrucción en ese cambio de escenario. No acredita todas las fechas, escenarios, DLC o mods, ni navegación/activación accesible de fichas, voz o braille de las colecciones. Los casos desconocido/ambiguo están protegidos por implementación y pruebas aisladas; esta ejecución no los provocó. Empezar permanece protegido y la sonda no contiene acciones de inicio de campaña. No hace falta repetir este mismo recorrido para cerrar la comprobación de la sonda.
