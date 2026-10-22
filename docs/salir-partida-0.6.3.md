# Salir de la partida desde el menú de pausa — 0.6.3

Pedido del jugador (23 de octubre de 2026), tras confirmar guardar y cargar (registro: tres aperturas del menú, guardar y cargar
recorridos y cerrados con Escape, sin `console.cpp:1245`): hacer accesible la vista de salir de la partida.

Estado: **implementado y comprobado técnicamente** (`tests/test_pause_exit.py`, 7 pruebas, más motor, menú y guardar/cargar).
**Sin probar en el juego.**

## Qué hace

- **Intro sobre «Salir de la partida»** (fila del menú) hace el clic nativo `PauseMenu.ExitGame( '(bool)yes' )` y abre la
  confirmación `ingame_resign_confirmation` (`window_resign_confirmation.gui`, contexto `ResignConfirmationWindow`).
- **Hoja `pause_exit_sheet.py`** (`AACPX1`, capa `pause`): «Salir de la partida» y la pregunta («¿Seguro que quieres salir…?
  Se perderá todo el progreso no guardado»); la casilla «Guardar la partida como <autoguardado>: sí/no» (Intro alterna; con
  Ironman dice «Se guardará la partida como…» y no alterna); **Salir al menú principal** y **Salir a escritorio**, cada uno con
  **Ctrl+Intro** (lo irreversible va con Ctrl+Intro, decisión del jugador); Cancelar (Intro o Escape).
- Al cerrarse la confirmación el menú vuelve a leer su fila (mecanismo de 0.6.2).

## 0.6.4: también con Alt+F4 desde la partida

La misma ventana se abre con **Alt+F4** en la partida, sin el menú de pausa (capturas del jugador, 23 de octubre). La
apertura de la hoja ya no exige `IsPauseMenuShown`: es solo `aac_px_open`. Desde la partida sin ficha ni evento abiertos
funciona igual; con una ficha F1 o un evento enfocados debajo, sus teclas no se apartan (sus hojas solo ceden ante
`IsPauseMenuShown`): sin comprobar. Cancelar con Escape no relee nada (no hay menú debajo).

## Diseño

- A diferencia de guardar y cargar, esta ventana **no fija `pause_submenu`**. Se crea para cada uso, así que su apertura es la
  de las confirmaciones del juego: estados `_show`/`_hide` explícitos (sustituyen `using = Animation_ShowHide_Quick`, mismo
  efecto), latido (`main_tab_sheet.beat`) y vigilante (`watch`) con la marca `aac_px_open`, que es la apertura de la hoja.
- `Sheet(pause=True, submenu=…)`: el foco de una hija es su apertura del registro, no una condición fija sobre `pause_submenu`.
  `PAUSE_UNDER` (hija con `pause_submenu` o `aac_px_open`) es lo que silencia y devuelve la lectura a la hoja del menú.
- El botón Intro nativo: sus botones son `button_standard` sin atajo; la auditoría no encontró conflictos.

## Qué revisar en el registro

`pause_exit_sheet` al pulsar Intro sobre Salir («Salir de la partida. ¿Seguro…»), recorrido, el menú releyendo su fila al
cancelar, y `error.log` sin errores de `ResignConfirmationWindow.` ni `GetAutosaveName`. **No** probar Ctrl+Intro sobre
salir si no se quiere salir.

## Riesgos (sin comprobar)

1. **Apertura por latido**: la ventana puede existir creada y oculta; si el latido arranca al crearse, la hoja se abriría
   antes de tiempo (la misma incógnita que las confirmaciones del juego, que funcionan).
2. `GetAutosaveName` se supone `CString`; `GetText` puede traer saltos de línea.
3. Salir a escritorio cierra el juego: la compañera termina con él.
