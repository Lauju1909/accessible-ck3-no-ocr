# Menú principal por secciones, con tooltips en Mayús+V — 0.6.22

Pedido del jugador (28 de octubre de 2026, con una captura de la pantalla de inicio): el lector solo recibía las once
opciones de la columna izquierda. Había que leer **todo lo demás**, dividido en secciones que se alternan con **Re Pág y
Av Pág**, con los tooltips en **Mayús+V** y en el orden y con el texto de la imagen.

Estado: **probado por el jugador en tres sesiones (53b7eda8, ad760b7b, cb691950); la última sin errores** (`error.log` vacío). Resultado de la
prueba: ver «Primera prueba» más abajo. Antes de ella: **implementado y comprobado técnicamente** (`tests/test_main_menu.py`, 34 pruebas; `test_core`,
`test_gui_diagnostics`, `test_shortcut_handoff`, `test_new_game_enter`, `test_dlc_ironman`). **Sin ver en el juego**: Mayús+V sobre un logro, un DLC, el
escudo, el señorío y Reglas de juego tras las correcciones.

## Teclas

| Tecla | Efecto |
|---|---|
| Arriba / Abajo | Recorren la sección actual y se paran en los extremos (no dan la vuelta). |
| Re Pág / Av Pág | Saltan al **primer elemento** de la sección anterior o siguiente que exista y dicen su nombre. |
| Mayús+V | Repite el elemento con el texto de su tooltip en el juego («Sin información adicional» si no tiene). |
| Intro | Como hasta ahora: solo actúa en Continuar y Nueva partida. **Los elementos nuevos solo se leen.** |

Al cambiar de sección se antepone su nombre al primer elemento: «Personaje de la semana. Conde Renaud, 47». Lo mismo
con «Un jugador» y «Multijugador», los dos rótulos de la columna izquierda que tampoco se leían («Multijugador.
Organizar partida»). El primer anuncio del menú no lleva encabezado y la sección Versión tampoco (su texto ya empieza por
«Versión del juego»).

## Secciones y orden (el de la pantalla, de izquierda a derecha y de arriba abajo)

1. **Menú**: Continuar, Nueva partida, Cargar, Organizar partida, Unirse a partida, Salir a escritorio, Logros,
   Enciclopedia, Créditos, Cuenta, Configuración y, **nuevo**, el botón de suscripción («Suscripción disponible»,
   `FrontEndMainView.GetSubscriptionStatusText`; solo con Steam).
2. **Personaje de la semana** (solo si el juego lo muestra: `ShouldShowChallengeCharacter`):

   | Elemento | Texto | Mayús+V |
   |---|---|---|
   | Nombre y edad | `CHALLENGE_CHARACTER_INFO` («Conde Renaud, 47») | |
   | Fecha | `ChallengeCharacter.GetStartDate.GetStringLong` («1º de octubre de 1178 d. C.») | |
   | Escudo | «Escudo de la dinastía» o «Escudo del señorío» | el de la ventana: dinastía o casa, o el señorío |
   | Cultura | `BOOKMARK_CHARACTER_CULTURE` («Cultura: francesa») | |
   | Rito | `BOOKMARK_CHARACTER_RELIGION` («Rito: Rito romano») | |
   | Gobierno | `BOOKMARK_CHARACTER_GOVERNMENT` («Feudal») | |
   | Señorío | `BOOKMARK_CHARACTER_REALM` («Señorío: kerak») | su propio texto, como en el juego |
   | Dificultad | `BOOKMARK_CHARACTER_DIFFICULTY` («Dificultad: Avanzada») | |
   | Logros | uno por logro: «Logro: Nombre, bloqueado» | `CHALLENGE_ACHIEVEMENT_TOOLTIP` (estado, nombre y descripción) |
   | Historia | `BookmarkCharacter.GetDescription`, en un solo flujo | |
   | Empezar | `START` | |
   | Reglas de juego | `GAME_RULES` | el tooltip del icono de logros: disponibles o no |

   **Cultura y rito, después gobierno y señorío**: el orden de las dos columnas de la pantalla es el del archivo (primero
   la columna izquierda). Para leer por filas basta reordenar `WEEK` en `tools/main_menu.py`.
3. **Redes sociales**: YouTube y Discord, con los tooltips `youtube_tooltip` y `discord_tooltip`.
4. **DLC**: una fila por DLC, en el orden de la barra («Nombre del DLC», más «, no habilitado» si lo está oscurecido);
   Mayús+V: `DLC_BUTTON_TOOLTIP` (nombre, descripción, estado). Arriba y Abajo recorren la barra entera.
5. **Versión**: `TOP_BAR_VERSION` («Versión del juego: Crozier (1.20.1.2). Suma de verificación MJ: a858 (modificado)»);
   Mayús+V: la descripción de la compilación (`GetBuildVersionDescriptionWithClickToCopy`).

**Continuar** gana su tooltip en Mayús+V: la partida guardada (`FRONTEND_CONTINUE_TT`: nombre, jugador, título, fecha y si
es de la nube) y, a continuación, lo que dicen los iconos del botón en el orden de la pantalla: partida Ironman, DLC
que faltan, logros desactivados por reglas o por otras causas (el trofeo con la cruz roja de la captura). Si falta algún
DLC, ese texto es ahora también el motivo que se lee solo al enfocar el botón deshabilitado (antes repetía el tooltip del
botón sin los DLC).

Las demás opciones usan como Mayús+V el tooltip de su botón (`FRONTEND_NO_CONTINUE_TT` en Continuar y Cargar sin
partidas, `JominiGetMultiplayerAccessibleString` en Organizar y Unirse, `GetAchievementsAvailableString` en Logros). Lo
deshabilitado **sigue leyendo su motivo al enfocarlo** (comportamiento confirmado de 0.1.x; el menú de pausa, en cambio, lo
deja para Mayús+V).

## Cómo funciona

Mismo mecanismo que las once opciones (no se usa el motor de hojas, que depende del HUD y del emisor de campaña):

- **Generador** (`tools/main_menu.py`, nuevo): el cursor es `aac_focus`; cada elemento nuevo cuelga de un widget original
  de `frontend_main.gui` (hereda su visibilidad y su contexto de datos) con un resaltado y un publicador AAC1 que solo
  construye el mensaje con el cursor encima (cada mensaje lleva 8 KB de relleno y `Select_CString` no cortocircuita). Las
  once opciones conservan su publicador (`legacy`). El `frontend_main.gui` generado mide ~0,96 MB (el original, 49 KB; la
  mayor parte son los rellenos de 8 KB de los mensajes y la instrumentación de diagnóstico).
- **Navegación**: los estados `aac_move_up/down` calculan el destino dentro de la sección con las condiciones globales del
  juego (`ShouldShowChallengeCharacter`, `ShouldHoldForCharacters`, `IsSteamAvailable`); `aac_page_up/down` saltan de
  sección; `aac_tooltip` activa `aac_tip`, que cambia el estado del mensaje a `tooltip` y su descripción por el texto del
  tooltip. Los receptores usan `zoom_out` (Re Pág), `zoom_in` (Av Pág) y `_shift_v`, que ningún control de las GUI del juego
  tiene en el menú principal (solo el mapa y el salón de belleza); Mayús+V se limita con `IsShiftDown`.
- **Listas** (logros y DLC): desde la raíz no se puede conocer el último elemento, así que el widget de cada fila escribe el
  recuento (`aac_ach_n`, `aac_dlc_n`) y mueve su propio cursor (`aac_ach_i`, `aac_dlc_i`) con estados `trigger_when`,
  como las filas de la lista de DLC de Nueva partida. Entrar desde abajo en los logros usa el centinela `last`.
- **Compañera** (`companion/protocol.py`): el estado `tooltip` de AAC1 lee solo el texto del tooltip; los textos del juego se
  limpian como los de las hojas (marcas, iconos, estilos encadenados como `#high;bold`) y los saltos de línea se
  convierten en pausas; `announcement` antepone el nombre de la sección cuando cambia (`HEADINGS`, duplicado en
  `main_menu.HEADINGS` y vigilado por una prueba). `Item.tooltip` es un campo nuevo.
- **Manifiesto**: 16 controles nuevos (`aac_main_*`, secciones `subscription`, `week`, `socials`, `dlc`, `version`).

## Sin hacer (decisiones y límites)

- **Ningún elemento nuevo se activa con Intro** (Empezar, Reglas de juego, Suscripción, YouTube, Discord, la versión, los DLC
  y los logros): Intro sigue bloqueado salvo en Continuar y Nueva partida (`aac_block_confirm`). Empezar arranca una campaña
  directamente con el personaje de la semana y Reglas de juego abre una ventana que hoy no se lee desde el menú; ambas
  necesitan su propio diseño (¿Intro o Ctrl+Intro?).
- Sin tooltip propio: gobierno (el juego muestra el del tipo de gobierno al pasar el ratón, pero ninguna función de la GUI
  lo devuelve) y dificultad.
- La escena de fondo (los personajes en 3D) es decoración y no se lee. El punto verde de Cuenta tampoco.
- El icono de mods cargados y el caballo de errores solo existen fuera del modo de lanzamiento («release»).

## Qué revisar en el registro tras la prueba

- `error.log`: **textos vacíos o errores de localización** en cualquiera de los 16 elementos nuevos. `Localize()` con claves
  que llevan funciones de datos (`[BookmarkCharacter…]`, `[GUIAchievement…]`, `[DlcItem…]`) solo funciona si el publicador
  se evalúa dentro del contexto del widget del juego; está así hecho, pero no se había probado.
- `reader.jsonl`: eventos `snapshot` con `identity` `aac_main_*`, `protocol_error` (buscar «Campos de protocolo inválidos»:
  un `|` dentro de un texto del juego rompe el mensaje) y `tolk_output`.
- Que Intro sobre Continuar y Nueva partida siga funcionando (regla del hallazgo del 10 de octubre) y que Re Pág y Av Pág
  no muevan nada fuera del menú.
- `console.cpp:1245` en `debug.log` (dos comandos seguidos).
- Que la barra de DLC y los logros se recorran entera y que Abajo en el último DLC no cambie de elemento (la fila bumpea
  la revisión también en el extremo, así que lo repite; si se oyen dos anuncios al mover dentro de la lista, la causa es
  una carrera entre el cursor de la raíz y el de la fila).
- **Nueva partida** usa las mismas teclas (`zoom_out`, `zoom_in`, `_shift_v`) en la ficha del personaje, la lista de DLC y
  Reglas: los receptores nuevos solo existen con `aac_active` (menú principal visible) y deberían estar inertes, pero hay
  que confirmar que Re Pág, Av Pág y Mayús+V siguen funcionando allí.
- Mayús+V sobre una opción deshabilitada (Cargar sin partidas, Organizar sin servicio): sigue diciendo «No disponible» en el
  registro (`enabled: false`) y Intro después no anuncia nada.

## Primera prueba (sesión 53b7eda8, 28 de octubre de 2026) y correcciones

Funcionó: Intro en Continuar, las secciones y los saltos de Re Pág/Av Pág con su encabezado, Mayús+V, la suscripción, las
redes, la barra de DLC entera (con «no habilitado»), la fecha, el escudo, la historia, empezar, reglas y la versión.

| Fallo | Causa (registro) | Corrección |
|---|---|---|
| «Conde Renaud, 47» salía «,»; «Cultura:», «Rito:», «Señorío:» y «Dificultad:» vacíos; el gobierno no se anunciaba | `Localize()` de claves con `[BookmarkCharacter…]` no usa el contexto del widget: «Data error in loc string» | Textos armados con `BookmarkCharacter.GetName`, `ChallengeCharacter.GetAge`, `GetCultureName`, `GetReligionName`, `GetGovernmentType.GetName`, `GetTitleName` y `GetDifficulty` |
| Mayús+V en Continuar: ««»» vacío | Igual con `FRONTEND_CONTINUE_TT` (`SaveGameItem`) | Armado con `SaveGameItem.GetName/GetPlayerName/GetTitleName/GetDate.GetString/IsCloudSave` |
| Mayús+V en un DLC: solo «Haz clic para visitar la tienda» | Igual con `DLC_BUTTON_TOOLTIP` | `Dlc.GetName`, `Dlc.GetDesc`, estado y el texto de la tienda |
| ~16 errores por segundo en `error.log` | Las once opciones evaluaban su mensaje en cada pulso aunque no estuvieran enfocadas | Su publicador solo es visible con el cursor |
| Los logros no se leyeron nunca | `aac_ach_n` no se escribió | Se sincroniza también con un estado `trigger_when` |
| Dos Mayús+V seguidos en Cargar, sin respuesta | Sin causa conocida: la revisión no avanzó mientras Organizar partida pasaba de «Verificando archivos de juego» a habilitado | Objetivos de diagnóstico `main_tooltip` y `main_page_down` (AACD1) para ver si la pulsación llega |

Lección: **`Localize()` solo sirve con claves sin datos (o con datos globales, como `VERSION_SHORT`)**; las que llevan funciones
de un tipo hay que armarlas con esas funciones, y `error.log` lo delata («Data error in loc string»).
Los extremos de la sección repiten el último elemento al pulsar Abajo (Discord, Reglas de juego, el último DLC, la versión).

## Segunda prueba

Textos del panel, suscripción, redes, DLC y versión correctos. **Continuar no se leía** (ni al entrar ni con Mayús+V) y
`error.log` estaba vacío: el tooltip nuevo concatenaba `SaveGameItem.GetName`, `GetPlayerName` y `GetTitleName`, que son
`CUTF8String`, y `Concatenate` descarta la expresión entera en silencio (el mismo fallo de 0.6.4). Ahora pasan por
`GetString_CUTF8String`, igual que los textos de los logros. **Lección: una opción muda sin errores = tipo de dato; mirar el
tipo de retorno en `runtime/api-1.20.0.3-research/logs/data_types/`.**

## Tercera prueba (sesión cb691950)

Confirmado, sin errores en `error.log` ni `console.cpp:1245`: Continuar y su tooltip («Continuar partida guardada. «autosave_exit».
Earl Muiredach. Earldom de Desmond. 16 mayo 1069. Advertencia. Logros no disponibles…»), el panel completo con el logro
(«Logro: ¡Por la fe!, desbloqueado»), la suscripción, las redes, los DLC, la versión (Mayús+V: «Haz clic para copiar al
portapapeles», el tooltip del juego) y «Sin información adicional» donde el juego no tiene tooltip (Salir, Logros, Enciclopedia,
Suscripción, Cultura, Rito). Pendiente de diseño: la activación de Empezar y Reglas de juego.
