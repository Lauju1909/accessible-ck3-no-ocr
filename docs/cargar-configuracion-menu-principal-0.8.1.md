# Cargar y Configuración desde el menú principal (0.8.1)

Estado: **confirmado por el jugador (sesión 03540657)**; quedan sin probar el cambio de ajustes desde el menú principal y el caso sin partidas guardadas.

Pedido del jugador (14 de noviembre de 2026, captura del menú principal): «Implementa el menú de cargar y de configuración.
Son menús que ya están accesibilizados, pero están bloqueados desde el menú inicial.» Las dos ventanas tenían hoja solo
desde el menú de pausa (0.6.2 y 0.6.24); en el menú principal, Intro sobre «Cargar» y «Configuración» lo absorbía
`aac_block_confirm` y las teclas nativas 2 y 0 abrían ventanas mudas.

## Teclas

| Dónde | Tecla | Acción |
|---|---|---|
| Menú principal, «Cargar» | Intro (o la tecla 2 nativa) | Abre la vista de cargar. Dice «Cargar partida. <primera partida>. 1 de N». Sin partidas guardadas el botón no existe e Intro sigue bloqueado. |
| Vista de cargar | Arriba / Abajo | Partidas, «Mostrar partidas no válidas», Volver, Borrar todas, la partida elegida, Borrar y Cargar: el mismo recorrido que desde la pausa. |
| | Intro | Elige la partida (como el clic; no carga) o alterna «mostrar no válidas». |
| | **Ctrl+Intro** | Carga la partida elegida («Cargando partida»); sin elegir o con DLC ausentes dice el motivo. |
| | Mayús+V / Alt+V | Detalle de la partida / repetir. |
| | Escape | Nativo: vuelve al menú principal, con el cursor en «Cargar». |
| Menú principal, «Configuración» | Intro (o la tecla 0 nativa) | Abre Configuración. Dice «Configuración. Partida. Idioma. …». |
| Configuración | las de 0.6.24 | Arriba/Abajo, Re Pág/Av Pág, Inicio/Fin, Izquierda/Derecha, Ctrl+Espacio, Ctrl+Intro, Alt+V, Mayús+V, 1/2/3 y Escape. Ver [configuracion-0.6.24.md](configuracion-0.6.24.md). |
| | Escape o Ctrl+Intro | Guarda y cierra. El menú relee su fila: «Configuración guardada. [aviso de reinicio] Configuración». |

Borrar partidas sigue sin tecla (borra archivos del disco), como en la pausa.

## Por qué no bastaba con desbloquear Intro

Las hojas de la partida dependen de `meta_info` (hud.gui): allí viven el emisor único, el aviso de acciones, el conductor de
Configuración y la toma del foco, todos condicionados a `HasGameStartedForTheFirstTime`. En el menú principal nada de eso
existe. Lo nuevo es llevar esas piezas a la superficie de cada ventana, sin tocar las de la partida:

- **`tools/front_sheet.py`**: `FrontSheet`, una hoja del motor cuyo «foco» es una marca de apertura (sin foco de campaña), y
  `transport`, el emisor único de una superficie del menú principal: el mismo método que el de campaña (un reloj de 0,05 s
  cuenta cuatro pasos de enfriamiento y un hijo, visible solo con mensaje y sin enfriamiento, llama a la consola en su
  `_show`; al menos 0,24 s entre comandos). Al mostrarse reinicia el enfriamiento para que el `_show` del hijo vuelva a
  correr (lección de 0.6.22.1).
- **`tools/front_load_sheet.py`**: la vista `mainmenu_load` de `frontend_load.gui`. Mismos segmentos, textos y protocolo
  (`AACPL1`) que `pause_load_sheet` (ahora `pause_load_sheet.segments(ventana, acción, marca)`), con el contexto
  `FrontEndLoadView` y la acción `OnLoadSavedGameButton`. Prefijo `aac_fl_`, buzón `aac_front_load_outbox`.
- **`settings_sheet.front_widgets`**: conductor de la ronda de recogida, aviso y emisor de Configuración (`AACST1`), alojados
  en la raíz del menú principal.

La compañera no cambia: los mensajes llegan con los protocolos de las hojas de la pausa y se apilan como
`campaign > pause_load_sheet` o `campaign > pause_settings_sheet`; al volver, el menú sube la generación y la pila vuelve a `main`.

### Vista de cargar

- **Marca de apertura `aac_fl_open`.** No se sabe si el juego crea la vista en cada uso o la muestra y oculta, así que se fija
  de tres maneras: un estado `trigger_on_create` de la raíz, el `_show` (la apaga al empezar y la enciende al terminar, para
  que los ciclos de la hoja se reanuden con su propio `_show`) y el `_hide`. Cada apertura borra identidad, cursor, firma,
  avisos y buzón.
- **Intro de «Cargar».** El botón nativo es primario (Intro): su `enabled` del tipo compartido `widget_load_game` pasa a
  `And(Not(SaveGameItem.HasMissingDLCs), Not(aac_fl_open))`. En la partida ese `enabled` lo sustituye el bloque de
  `frontend_ingame_menu.gui`, que no cambia.
- **Vuelta.** El botón Volver (Escape) deja `aac_return_sub = 'load'` antes de `OnBack`. El `_show` del menú principal (o su
  creación) sube la generación, limpia su buzón y conserva el cursor en «Cargar». Por si el juego dejara el menú a la vista
  debajo de la vista (ni `_show` ni creación), `main_menu.return_watch` hace lo mismo a los 0,6 s si la marca sigue puesta.
- `frontend_load.gui` ya era salida de la capa de eventos: **sin cambio de inventario del instalador**.

### Configuración

- La ventana es una capa de confirmación a pantalla completa sobre el menú, que sigue vivo debajo (por eso el conductor y el
  emisor van en la raíz del menú, donde los ciclos corren; dentro de la ventana nunca corrieron).
- **Marca `aac_cfg_front`.** La pone el propio botón del menú (su Intro, la tecla 0 o el clic), junto al `Clear('aac_active')`
  que ya suspendía el cursor del menú; la borra el `_hide` de la ventana. `CFG_BASE` pasa a
  `And(Or(And(ACTIVE, IsPauseMenuShown), aac_cfg_front), aac_cfg_open)`: todos los receptores, productores y la cesión del
  Intro de «Vale» sirven en los dos contextos y siguen apagados en cualquier otro.
- **Un solo emisor a la vez.** Con Configuración abierta el menú no tiene cursor (`aac_active`), así que su emisor calla. Al
  cerrar, el `_hide` deja `aac_cfg_back`; el menú espera 0,25 s (el enfriamiento del emisor de Configuración), sube la
  generación y recupera el cursor.
- **«Configuración guardada».** La fila «Configuración» del menú antepone `aac_cfg_saved`, como la del menú de pausa; se borra
  al mover el cursor (Arriba, Abajo, Re Pág, Av Pág).
- El `_show` de la ventana limpia además `aac_cfg_collect`: una ronda cortada al cerrar ya no deja la siguiente sin flanco.

### Menú principal

- `main_menu.navigation(test, confirmable)`: `aac_block_confirm` deja pasar Intro en «Cargar» (solo con partidas:
  `FrontEndLoadView.CanDoContinue`) y «Configuración». Sin hojas (sondas) sigue bloqueado como antes.
- `new_game.confirm_receiver('load' | 'settings')`: receptores fijos hijos del botón original, habilitados por foco.

## Riesgos y qué mirar en los registros

Nada de esto se ha visto en el juego. Hipótesis sin comprobar, de más a menos probable que fallen:

1. **Que el menú principal siga evaluando sus widgets con Configuración encima** (se deduce de que es una capa de
   confirmación, no una vista). Si no, no habrá ningún `AACST1` tras abrir Configuración desde el menú.
2. **Que los ciclos de la hoja arranquen en `mainmenu_load`** (creación o `_show`). Si no, no habrá ningún `AACPL1`.
3. **Que el `_hide` de Configuración corra en el menú principal** (en la partida corre). Si no, el menú se queda mudo al
   cerrar: se arregla saliendo y entrando en otra vista.
4. **Regresión de 0.3.3:** Intro en Continuar y Nueva partida, y Ctrl+Intro en Empezar. No se ha añadido ningún atajo a
   controles nativos de Configuración, pero hay que comprobarlo.

Tras la prueba: `reader.jsonl` (`pause_load_sheet`, `pause_settings_sheet`, `background_snapshot_rejected`, `protocol_error`),
`debug.log` (`console.cpp:1245`) y `error.log` (errores de datos en `frontend_load.gui` o `frontend_main.gui`).

## Primera prueba del jugador (14 de noviembre de 2026, sesión 45e62499)

Sin `console.cpp:1245`; `error.log` vacío (arranque sin modo depuración).

- **Configuración se lee desde el menú principal** (abierta con la tecla 0): «Configuración. Partida. Idioma…», Abajo y
  Arriba, seis `AACST1` aceptados. Confirma la hipótesis 1 (el menú sigue evaluando sus widgets debajo) y que el conductor,
  el reloj y el emisor funcionan en la raíz del menú.
- **Fallo 1: al cerrarla el menú quedó mudo.** La generación no subió entre las dos aperturas (`ggg` → `gggg`): la vuelta
  nunca corrió. Dependía de una variable escrita en el `_hide` de la ventana (`aac_cfg_back`) y de un `trigger_when` en un
  widget siempre visible del menú; no se sabe cuál de los dos falló. **Corregido** sin depender de ninguno:
  `aac_front_settings_watch`, visible con la marca, lleva un ciclo de 0,1 s que anota cuándo el juego fija
  `pause_submenu = 'settings'` (`aac_cfg_seen`) y un hijo, visible cuando esa variable nativa desaparece, que en su `_show`
  (0,25 s) sube la generación, devuelve el cursor al menú y borra la marca. El `_hide` ya no borra `aac_cfg_front`.
- **Fallo 2: Intro en «Cargar» no abrió nada.** `main_confirm_guard` pasó de 0 a 1: lo absorbió `aac_block_confirm`. Su
  condición para el caso sin partidas (`FrontEndLoadView.CanDoContinue`) no existe en la raíz del menú y valía falso.
  **Corregido:** el bloqueo solo lee variables; sin partidas, el botón apagado (`load_game_button_disabled`) lleva su
  propio Intro inerte (`main_menu.block_receiver`). **Regla:** en la raíz de `frontend_main.gui` solo `FrontEndMainView`.
- **Sin explicar:** en la segunda apertura el primer ajuste leído fue «Enviar datos de telemetría» y el segundo «Idioma»
  (en la primera, «Idioma» era el primero). La ronda de recogida numeró en otro orden; pendiente de ver si se repite.
- **Sin probar todavía:** la vista de cargar (nunca llegó a abrirse) e Intro en «Configuración» (se abrió con 0).

## Segunda prueba del jugador (14 de noviembre de 2026, sesión 03540657): confirmado

Sin `console.cpp:1245`, sin `protocol_error` y sin ninguna línea del mod en `error.log`.

- **Cargar:** Intro dijo «Cargar partida. autosave_exit, Gran cacique Cathalán. 1 de 4»; Abajo recorrió las partidas; Mayús+V
  leyó jugador, casa, título, fecha y versión; Escape volvió a «Cargar» del menú (tres aperturas seguidas). Ctrl+Intro sin
  elegir dijo «Elige primero una partida»; Intro dijo «…, elegida»; Ctrl+Intro dijo «Cargando partida» y la partida cargó
  («Campaña.»).
- **Configuración:** Intro la abrió («Idioma, Español, requiere reiniciar»; la apertura dice solo el ajuste, como desde la
  pausa), Abajo anunció las categorías y Escape dijo «Configuración guardada. Configuración»; el menú siguió leyéndose
  entero después.
- **Sin regresión:** Intro en Continuar cargó la partida; menú de pausa, salir al menú principal, reloj y Alt+X funcionan.
- **Sin probar:** cambiar un ajuste, las páginas 2 y 3 y una segunda apertura de Configuración desde el menú principal
  (el orden raro de la primera prueba no se ha vuelto a mirar), y el menú sin partidas guardadas.

## Tercera revisión (misma sesión 03540657, 06:07): varias aperturas y páginas 1, 2 y 3

Sin `console.cpp:1245` ni errores del mod. Tres aperturas seguidas con la tecla 0 (generaciones 23, 25 y 27), todas leídas
y todas devueltas al menú con Escape («Cargar», la fila enfocada). Las teclas 1, 2 y 3 dicen «Pestaña Partida…», «Pestaña
Gráficos. Pantalla. Modo de visualización…» y «Pestaña Audio. General. General, 100%»; la ventana recuerda la página al
reabrirse («Configuración. Audio. General»).

- **Fallo abierto: «Enviar datos de telemetría opcionales» fuera de sitio.** Es el último ajuste de la página Partida
  (`telemetry_consent`, categoría Cuenta de `settings_layout.txt`). Al volver a Partida con la tecla 1 se lee el primero,
  bajo la categoría «Idioma», y «Idioma» pasa a ser el segundo; al abrir la ventana, «Idioma» es el primero (Arriba no pasa
  de él). La ronda de recogida numera los ajustes en el orden en que sus widgets reaccionan, no en el de la ventana, y ese
  ajuste se adelanta. No se sabe si desde el menú de pausa ocurre igual. Sin corregir.
- **Hueco:** abierta con la tecla 0 desde otra fila, al cerrar no se dice «Configuración guardada» (solo lo antepone la
  fila «Configuración»).
- **Sin probar:** cambiar un ajuste desde el menú principal y el menú sin partidas guardadas.

## Pruebas

`tests/test_front_menus.py` (18): la hoja de cargar fuera de la partida (recorrido, Intro, Ctrl+Intro, silencio sin marca),
la vista adaptada (marcas, cesión, marca de retorno, un solo emisor), el emisor (envío, enfriamiento, reanudación), el
desbloqueo de Intro, los receptores, la vuelta al menú, Configuración fuera de la partida y la generación completa.
Actualizadas `test_core` y `test_new_game_enter` (afirmaban que Intro solo existía para Continuar y Nueva partida) y las
pruebas de versión. Módulos afectados ejecutados: `test_front_menus`, `test_main_menu`, `test_new_game_enter`, `test_core`,
`test_settings_sheet`, `test_pause_save_load`, `test_pause_menu_sheet`, `test_events`, `test_expression_budget`,
`test_gui_diagnostics`, `test_shortcut_handoff`. No se ha ejecutado la suite completa ni `tests/test-dev-install.ps1`.

## Prueba para el jugador

1. En el menú principal, **Abajo** hasta «Cargar» e **Intro**: «Cargar partida. …, 1 de N».
2. **Abajo** por las partidas; **Mayús+V** en una; **Intro** («…, elegida»); **Abajo** hasta «Cargar, tecla Control Intro».
3. **Escape**: debe oírse «Cargar» del menú principal. Volver a entrar con Intro (segunda apertura).
4. **Abajo** hasta «Configuración» e **Intro**: «Configuración. Partida. …». Recorrer, **2** y **3**, cambiar una casilla con
   **Ctrl+Espacio**.
5. **Escape**: «Configuración guardada. Configuración». Abrirla y cerrarla otra vez.
6. **Intro** en Continuar y en Nueva partida siguen funcionando.
7. Por último, en la vista de cargar, elegir una partida y **Ctrl+Intro**: «Cargando partida» y la partida se carga.
