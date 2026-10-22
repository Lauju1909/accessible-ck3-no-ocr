# Menú de pausa (Escape) — 0.6.1

Pedido del jugador (23 de octubre de 2026): en el menú de pausa no se anunciaba nada. Arriba y Abajo deben
recorrer todo lo que muestra la ventana, lo bloqueado se dice «no disponible», y hay que anunciar qué hacen las
teclas 1, 2, 3 y 0. **Por ahora solo se anuncia: Intro no activa nada.**

Estado: **implementado y comprobado técnicamente** (`tests/test_pause_menu_sheet.py`, 12 pruebas, más los módulos
del motor y del registro). **Pendiente de la prueba del jugador**; ver «Qué revisar en el registro».

## Qué se lee (orden de la ventana `ingame_pausemenu`)

Al abrirse: «Menú de pausa. Continuar, tecla Escape.» Cada fila lleva su tecla cuando el juego tiene una.

| Fila | Texto | Notas |
|---|---|---|
| Continuar | `RESUME`, «tecla Escape» | |
| Ironman | `IRONMAN_ENABLED` y su explicación | solo con Ironman |
| Guardar partida | «…, tecla 1» | oculta con Ironman |
| Cargar partida | «…, tecla 2», «, no disponible» si `PauseMenu.CanLoadIngame` es falso | Mayús+V: `PauseMenu.LoadIngameTooltip` |
| Abrir para multijugador | `OPEN_LOBBY` | dos variantes de la ventana (la de sin sesión de Paradox abre el inicio de sesión y no está bloqueada); Mayús+V da `GetOpenLobbyTooltip` |
| Cambiar personaje | «…, tecla 3» | oculta con Ironman o con el lobby abierto |
| Salir | `PauseMenu.GetExitName` | el texto cambia según el contexto |
| Cuenta | `ACCOUNT` | |
| Configuración | «…, tecla 0» | |
| Logros | `ACHIEVEMENTS_LABEL`, «no disponible» | Mayús+V: `GetAchievementsAvailableString` |
| Reglas de juego | `GAME_RULES` | |
| Estado | «Ironman desactivado. Logros disponibles» | los dos iconos de la fila de reglas; Mayús+V: su tooltip |
| Versión | `VERSION_SHORT` | |

Arriba/Abajo se detienen en los extremos y repiten; Alt+V repite; Mayús+V da el motivo o el tooltip. No se lee el
bloque de multijugador (estado de pausa, jugadores, invitación): con varios jugadores el emisor de campaña está
apagado.

## Teclas del juego anunciadas

Las teclas nativas siguen actuando; el mod añade antes de su `onclick` un aviso (`NativeKey`, aviso `nativekey`):

- **Escape / Continuar**: «Menú de pausa cerrado.»
- **1**: «Guardar partida. Esta ventana aún no tiene lectura; Escape vuelve al menú de pausa.»
- **2**: lo mismo con «Cargar partida».
- **3**: «Cambiar personaje.»
- **0**: «Configuración. Esta ventana aún no tiene lectura; Escape vuelve al menú de pausa.»

Si el botón está deshabilitado (p. ej. no se puede cargar) la tecla no actúa y no dice nada: el estado se lee en la fila.
Mientras haya una ventana encima (`pause_submenu`: guardar, cargar, configuración) la hoja cede y calla.

## Diseño: la bandera `pause`

- **Registro** (`campaign_sheets.py`): capa nueva `pause`, protocolo `AACPA1`, prefijo `aac_pa_`, buzón
  `aac_pause_menu_outbox`, apertura `IsPauseMenuShown`. Queda fuera de las relaciones del resto (`peers`, capas,
  `NATIVE_BLOCKER`, `any_opened`, el panel de Pistas): el menú es modal y todas las demás hojas ya llevan
  `Not(IsPauseMenuShown)`.
- **Motor** (`sheet_engine.Sheet(pause=True)`, `sheet_options` lo deduce de la capa): «tener el foco» es que el menú
  esté a la vista y no haya `pause_submenu`; **no toma ni devuelve `aac_campaign_focus`**, de modo que una ficha
  F1 o un evento debajo recuperan su foco intactos al cerrar. Su HUD solo marca `open_now` y borra la identidad al
  cerrar (cada apertura empieza en Continuar); la apertura anuncia con la categoría («Menú de pausa. …»). La guarda
  de las teclas nativas es siempre verdadera: la hoja nunca desactiva una tecla del juego.
- **Hoja** (`tools/pause_menu_sheet.py`): datos en `Scalar`, comprobación de la estructura nativa por marcas,
  edición de `frontend_ingame_menu.gui` al final de su raíz y entrada en el manifiesto; la compañera la lee sin
  código propio.
- **Evento debajo del menú** (`event_accessibility.block_background`): la capa de eventos añadía a toda tecla del
  archivo `Not(foco evento)`, de modo que con un evento enfocado Escape, 1, 2, 3 y 0 del menú de pausa quedaban
  deshabilitadas. Ahora el menú de pausa lleva `Or(IsPauseMenuShown, …)`: sus teclas no son de fondo. Era un caso
  previo, sin comprobar en vivo.

## De la rama retirada (`trabajo/menu-pausa-0.3.3`)

Se aprovechan sus sondas (docs de esa rama): el emisor de campaña sigue vivo con el menú abierto (`meta_info` visible,
`IsDefaultGUIMode` verdadero); `pause_submenu` toma `save`, `load` y `settings`; los atajos 1, 2 y 3 abrían ventanas sin
aviso; la sonda vio que los ciclos dentro de este menú solo funcionaban en su primera apertura (la ventana se crea con el
primer Escape). **Esta hoja sí pone ciclos dentro de la ventana** (`tick` con `trigger_on_create` y `_show`, visibles con
`IsPauseMenuShown`): el arnés no puede demostrar que la segunda apertura funcione, y es el fallo más probable en vivo. **No se reutiliza su código**: era anterior al motor de hojas, y su problema
(Intro dejaba de responder en el menú principal) venía de atajos en controles de Configuración, que esta entrega no toca.

## Resultado de la primera prueba (sesión 8253983d, 23 de octubre de 2026)

Tres aperturas seguidas: todas con generación nueva y «Menú de pausa. Continuar, tecla Escape.»; recorrido completo hacia abajo y hacia arriba con repetición en los extremos; Escape dijo «Menú de pausa cerrado.» y después «Campaña.», sin cortarse. Sin `console.cpp:1245`; los `stale_rejected` son el reenvío único del emisor. Los `FRONTEND_CONTINUE_TT` de `error.log` son de la carga y no son de la hoja. «Logros no disponibles» es el estado real de esta instalación (juego modificado). El mapa no se movió con Arriba/Abajo (captura del jugador). Sin probar: teclas 1, 2, 3 y 0, Cargar bloqueado, Ironman y un evento debajo. Los riesgos 1 y 3 de abajo quedan resueltos (segunda apertura y doble voz: funcionan).

## Riesgos conocidos

1. **Segunda apertura** (la primera prueba): abrir, cerrar y volver a abrir. En `reader.jsonl` la segunda apertura debe traer
   un `pause_menu_sheet` con generación nueva. Si calla, los ciclos de la hoja no se reanudaron con `_show`.
2. **Pila de la compañera tras el menú sobre un evento.** La compañera absorbe teclas solo si el último mensaje leído es de la
   ventana `event` (`keyboard_trace`: `context.window == 'event'`). La hoja de pausa deja como último mensaje el suyo y
   nada emite una transición al cerrar: con un evento debajo, hasta que el evento vuelva a publicar, la compañera no
   protege sus teclas (Shift+Z, Espacio…) y Arriba/Abajo no se absorben. Al abrir el menú con el evento enfocado sí pasan
   las flechas. Sin comprobar en vivo; no se ha tocado.
3. **Doble voz al cerrar.** La firma de cada productor incluye `aac_generation`, que la hoja sube al abrirse: al cerrar,
   «Menú de pausa cerrado.» puede ir seguido de la relectura del elemento de la hoja de debajo (F1, evento o «Campaña»), y una puede
   cortar a la otra. Si resulta redundante, el aviso de cierre (`NativeKey('resume')`) es el candidato a quitar.
4. **Escape con un evento enfocado**: la compañera bloquea Escape en el evento (salvo opciones expandidas), así que el menú no
   se abre con ese atajo en ese estado; el arreglo de `block_background` cubre el caso del menú ya abierto cuando llega un evento.

## Qué revisar en el registro

En `reader.jsonl`: eventos `pause_menu_sheet` al abrir (generación nueva, «Menú de pausa. Continuar…») y con cada
flecha; aviso `nativekey` al pulsar 1, 2, 3, 0 o Escape; que **no aparezca** `pause_menu_sheet_stale_rejected` ni
`_background_rejected` en la apertura; `error.log` sin errores de `PauseMenu.`, `GetOpenLobbyTooltip` ni `Localize`
(el tooltip de Cambiar personaje y `VERSION_SHORT` usan `Localize` con funciones: si salen vacíos o con errores, son
ellos); ningún `console.cpp:1245`.

## Pendiente

- Prueba física: apertura, recorrido, Ironman sí/no, Cargar bloqueado, teclas 1, 2, 3, 0 y Escape; Escape con un
  evento debajo; que Arriba/Abajo no muevan además la cámara del mapa (riesgo 3 de resumen-campana-0.2.10, sin medir).
- Intro: activar Continuar, Cargar, Configuración, Cuenta, Logros, Reglas y Salir. Guardar, cargar y Configuración
  abren ventanas sin lectura (la de Configuración tiene sonda y diseño en la rama retirada).
- Tras cerrar una ventana hija (`pause_submenu`) la hoja no repite el elemento actual.
- Bloque multijugador del menú.
