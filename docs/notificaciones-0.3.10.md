# 0.3.10: avisos del juego (toasts y feed) y Registro de mensajes (tecla M)

Estado: **implementado y comprobado técnicamente**; pendiente de instalar y de la
prueba física del jugador.

Evaluación previa en docs/evaluacion-notificaciones-2026-10-12.md. Punto de partida:
una captura con dos avisos que el lector no anunció, «Grandeza de la corte aumentada»
(toast) y «Orden militar católica fundada, 10 oct» (feed de mensajes).

## Decisiones del jugador (12 de octubre de 2026)

1. Se anuncian **los toasts y las entradas del feed**.
2. Se lee **el título y la descripción**.
3. El anuncio va con **`interrupt=False`**: no corta lo que se está leyendo.
4. Para releer, se hace accesible **la ventana de la tecla M** (Registro de mensajes);
   no hay hoja propia del feed.

## Por qué no se anunciaban

Los avisos no son ventanas: no toman el foco, no aparecen en la sonda AACZ1 y nadie
publicaba su texto. Además, sus datos solo existen dentro de sus raíces de `hud.gui`
(`ToastMessageHandler` en `notifications_toasts`, `MessageFeedHandler` en
`notifications_message_feed`) y de cada entrada (`PlayerMessageItem`): un productor
colocado fuera fallaría en silencio, como el lector de las cartas de 0.3.9
(docs/lecciones-cartas-0.3.9.md).

## Anuncio de los avisos (`tools/notifications.py`, protocolo AACNT1)

Formato: `AACNT1|sesión|tipo|secuencia|AAC_TITLE|título|AAC_TEXT|descripción|AAC_END|`,
con tipo `toast` o `feed` y la secuencia en «n» repetidas (vuelve a «n» tras 64). Un
solo buzón, `aac_notification_outbox`, el último del emisor único antes de la sonda: la
navegación y los eventos salen antes. Cada productor espera a que el buzón esté libre.

- **Toast** (`aac_nt_toast`, dentro de la raíz del toast): cada 0,25 s compara la firma
  título|descripción con la del último anunciado; si cambia, publica. El toast dura
  11 s en pantalla y no se repite.
- **Feed** (`aac_nt_feed`, con su propio modelo de `MessageFeedHandler.GetItems`, sin las
  entradas que se están borrando): cada entrada se anuncia una vez. No tiene
  identificador, así que su clave es la época, la fecha de llegada, el título, la
  descripción y el número de mensajes agrupados; la entrada anunciada se marca con una
  variable de nombre dinámico (`aac_nt_k_<clave>`). Un mensaje agrupado que crece
  («combine_into_one») se anuncia otra vez.
- **Calentamiento** (`aac_nt_warm`, en `meta_info`): al crearse el HUD (empezar o cargar
  partida) y al cerrar el menú de pausa, la época cambia y durante un segundo las
  entradas que ya están en el feed se marcan sin anunciarse. La época nueva hace que
  un mensaje repetido tras recargar la partida vuelva a oírse.
- **Comprobación**: el feed solo se anuncia si una variable de nombre dinámico se puede
  escribir (`aac_nt_dyn_ok`). Si el motor no lo permitiera, el feed calla en vez de
  repetir sin fin. La sonda AACZ1 lleva ahora `|avisos=dinamica1 calentado1`.

La compañera (`protocol.NotificationMessage`) limpia enlaces, formato e iconos, dice
«Título. Descripción.» (solo el título si no hay descripción), registra `notification`
en `reader.jsonl`, descarta el reenvío del emisor (`notification_duplicate_rejected`) y
no toca la pila de ventanas ni el foco. `speech.Speech.say(texto, interrupt=False)`
encola el aviso detrás de lo que se está diciendo (`Tolk_Output(texto, False)`); si
llega navegación después, la navegación manda, como siempre. Un error de lectura de un
aviso se anuncia sin interrumpir y remite a la tecla M.

## Registro de mensajes (`tools/messages_sheet.py`, protocolo AACMS1)

Ventana `window_message_settings.gui` (tecla **M**, nativa), capa de diálogos, la última.
Apertura por latido y marca de sus `_show`/`_hide`, como las propuestas (el juego no
consulta `IsGameViewOpen('message_settings')`).

- Pestañas nativas **Ctrl+1** (Configuración, «Lectura pendiente») y **Ctrl+2**
  (Registro de mensajes). La ventana se abre en la pestaña que el juego recuerde.
- Cada mensaje se lee como se ve: «Título, fecha. Descripción» («Grandeza de la corte
  aumentada, 11 oct 1066. Tu corte real ahora tiene el nivel de grandeza de la corte
  3»). Mayús+V: su tooltip. Vacío: «Sin mensajes».
- El modelo va del más reciente al más antiguo y la hoja lo recorre en ese orden
  (run 70cfe571; la primera entrega lo invertía).
- Escape cierra (nativo).

`window_message_settings.gui` ya era una salida del generador de eventos: no cambia el
inventario del instalador.

## Tamaño

`hud.gui` pasa de 2,03 a 2,16 MB (la hoja nueva y los productores de avisos).

## Pruebas

Suite completa: 549 pruebas aprobadas (tras las correcciones del run 70cfe571); instalación: 27 aprobadas. Compilación de referencia en
`out/dev-builds/final-0.3.10`.

`tests/test_notifications.py`: toast anunciado una vez, buzón ocupado, secuencia; feed
en calentamiento, entrada nueva una sola vez, dos entradas por turnos, mensaje agrupado
que crece, recarga con época nueva, comprobación del nombre dinámico; productores
dentro de sus raíces nativas; orden del emisor y limpieza al volver al menú (sin la
época); protocolo AACNT1; voz sin interrumpir; hoja del registro (orden, Mayús+V,
vacía, pestaña pendiente, latido y registro). Se ajustan `test_sheet_engine` (orden de
los diálogos) y `test_interaction_menu_outliner` (versión).

## Comprobar en la prueba física

- Jugar hasta que salgan toasts y mensajes del feed: se oyen título y descripción sin
  cortar lo que se estaba leyendo; ninguno se repite.
- Recorrer una hoja (F1, F2…) mientras llegan avisos: la navegación no se retrasa.
- Pulsar **M**, Ctrl+2 si hace falta: el registro empieza por el mensaje más reciente
  (comprobar) e incluye también los toasts (comprobar: la evaluación lo daba por
  probable, sin confirmar).
- Escape cierra; el menú de pausa y volver: los mensajes que ya estaban no se repiten.
- `reader.jsonl`: eventos `notification`, ningún error AACNT1/AACMS1; AACZ1 con
  `avisos=dinamica1 calentado1` (si `dinamica0`, el feed no se anuncia); `error.log` sin
  errores del mod; buscar `console.cpp:1245` en `debug.log`.

## Pendiente

- Ventana emergente de mensajes (`window_message_popup.gui`): solo aparece si el jugador
  elige «ventana emergente» para un tipo de mensaje; no se lee todavía.
- Pestaña Configuración de la ventana M (aparición y pausa automática por tipo de mensaje).
- Declarar guerra y Ver guerra u Ofrecer paz pasan a la versión siguiente.

## Run 70cfe571 (primera prueba)

Funciona:
- Toast anunciado al aparecer, con título y descripción y sin interrumpir: «Grandeza de la
  corte aumentada. • Tu corte real ahora tiene el nivel de grandeza de la corte 3.»
- Entrada del feed anunciada una vez: «Orden militar católica fundada. Los Orden del Temple
  ha sido fundada por Papa Alexander II en Soana.» AACZ1: `avisos=dinamica1` (las variables
  de nombre dinámico se escriben) y `calentado0` → `calentado1` tras la carga.
- El reenvío del emisor se descartó (`notification_duplicate_rejected`).
- Tecla M: pestañas Ajustes y Registro de mensajes. **El registro incluye los toasts.**
- Sin errores del mod en `error.log` ni `console.cpp:1245`.

Fallos corregidos:
- **Toast vacío al retirarse**: durante la animación de salida, el productor vio un mensaje
  sin título ni descripción y lo publicó; la compañera lo rechazó («Texto AACNT1 inválido»)
  y se oyó dos veces «No se pudo leer un aviso del juego». El productor exige ahora
  `ToastMessageHandler.HasMessage` y algún texto.
- **Orden del registro**: se oyó primero el del 7 de octubre y después el del 10; el modelo
  ya va del más reciente al más antiguo. Se retira el orden invertido (y la opción del
  motor, que no usa nadie más).
- **«1066 .»**: la fecha corta del juego acaba en espacio duro (U+00A0). La limpieza de
  textos de la compañera quita ahora los espacios antes de un punto (no antes de «...»).

Mayús+V sobre la entrada del feed dijo «Sin información adicional.»: ese mensaje no tiene
tooltip propio.
