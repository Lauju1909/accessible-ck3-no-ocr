# Guardar y cargar partida desde el menú de pausa — 0.6.2

Pedido del jugador (23 de octubre de 2026): tras leer el menú de pausa (0.6.1), **Intro debe abrir y leer las vistas de
guardar y de cargar partida**.

Estado: **implementado y comprobado técnicamente** (`tests/test_pause_save_load.py`, 17 pruebas, más los módulos del
motor y del menú). **Sin probar en el juego**; ver «Qué revisar en el registro» y «Riesgos».

## Qué hace

- **Intro sobre «Guardar partida» o «Cargar partida»** en el menú de pausa hace el clic nativo (`PauseMenu.Save`,
  `PauseMenu.LoadIngame`) con la misma condición que el botón (Ironman oculta guardar; cargar bloqueado dice el
  motivo de `PauseMenu.LoadIngameTooltip`). La fila no se relee: la ventana que se abre se anuncia sola. Las teclas 1 y 2
  siguen funcionando y ya no dicen «esta ventana aún no tiene lectura».
- **Dos hojas nuevas**, de la capa `pause` (`AACPS1` guardar, `AACPL1` cargar). Su apertura es el valor de
  `pause_submenu` (`save`, `load`), que el propio juego fija al terminar el `_show` de su ventana y borra al terminar
  el `_hide`: no hay ciclos de vida inventados.
- **Al cerrar una ventana hija el menú relee la fila** en la que estaba (pendiente de 0.6.1): el HUD de la hoja del menú
  recuerda si había `pause_submenu` en el pulso anterior y, al desaparecer, hace lo mismo que Alt+V.

## Guardar partida (`save_game_window`, `pause_save_sheet.py`)

Orden de la ventana: nombre propuesto, nombre no válido (solo si lo es), aviso de sobrescritura, «Guardar en la nube»
(solo si hay nube), las partidas existentes (Mayús+V: casa, título, fechas, versión), «Mostrar no válidos» (Intro alterna),
Cancelar (Intro cancela) y Guardar. **Ctrl+Intro guarda** desde cualquier fila (decisión del jugador, 23 de octubre); el
Intro nativo del botón Guardar cede.

**Primera prueba (sesión del 23 de octubre)**: el campo del nombre tenía el foco nada más abrirse y **Arriba/Abajo no
llegaban a la hoja**; además, al volver del menú la compañera **no leía el menú** (la hoja de cargar y la del menú tenían la
misma generación y `Focus.accept` rechaza un cambio de ventana sin generación nueva: el menú ahora sube la generación al
cerrarse la ventana hija).

**Edición del nombre, como el nombre de un hijo (0.5.17)**: al campo nativo se le quita `focus_on_visible`; **Intro sobre
el nombre** muestra un segundo campo, copia del nativo, que toma el foco al hacerse visible y llama a `UpdateSaveName`. Dice
«Escribe el nombre. Intro o Escape terminan. Control Intro guarda». Mientras se escribe la hoja aparta Arriba/Abajo, Re/Av
Pág, Alt+V y Mayús+V (`Sheet.typing`), Escape solo termina la edición (los dos botones nativos de cerrar se deshabilitan) y la
compañera **dice cada tecla** (`companion/keyboard_trace.py`, `ToUnicodeEx`): letras, mayúsculas avisadas, signos por su nombre,
borrar, suprimir y las flechas. Intro, Escape o perder el foco terminan y se dice «Edición terminada». **Limitaciones**: el
juego no da el texto escrito (`SaveGameWindow` solo tiene `GetDefaultSaveName`), así que no se puede releer el nombre
completo; no se puede cancelar la edición (lo escrito se queda); el campo nativo sigue mostrando el nombre propuesto aunque
se haya escrito otro (la visibilidad solo cambia el campo mientras se escribe).

**Anuncio del guardado**: un widget dentro de la ventana mira `SaveGameWindow.IsSaving` y dice «Guardando partida» una vez
por guardado, con el aviso de la propia hoja de guardar. Las partidas no válidas salen aunque la casilla las oculte (el juego
las filtra con el `visible` del elemento) y dicen «no válida».

## Cargar partida (`ingame_load_ingame`, `pause_load_sheet.py`)

Orden de la ventana: las partidas (Intro **elige**, no carga; «elegida» si lo está), «Mostrar partidas no válidas»
(Intro alterna), Volver (Escape), Borrar todas (solo se lee), la **partida elegida** con sus datos, Borrar partida (solo
se lee) y Cargar.

- **Cargar es Ctrl+Intro** (decisión del 11 de octubre: lo irreversible va con Ctrl+Intro). El botón nativo es un
  `button_primary` con Intro y Alt+C; la hoja le **cede** el atajo (`ceded`) y conserva su condición nativa
  (`Not(SaveGameItem.HasMissingDLCs)`, que el `enabled` de la cesión habría sustituido; `keep_native_enabled`). Ctrl+Intro
  solo actúa con una partida elegida y cargable (`aac_pl_ready`), y dice «Cargando partida»; sin ella dice el motivo.
- **Seguridad frente a nulos** (clase del cierre de 0.6): `LoadIngameWindow.GetSelectedSavegame` es nulo sin elección. Los
  datos de la elegida salen de un `Scalar` con `context` y `lazy`; la bandera `aac_pl_ready` se calcula en un widget con ese
  contexto, visible solo con elección, y otro la borra sin ella. Ninguna expresión lee `SaveGameItem` fuera de su contexto.
- **Borrar y Borrar todas no tienen tecla**: borran archivos. Se leen y dicen que solo se hacen con el ratón.
- La vista compartida con el menú principal (`widget_load_game`, contexto `FrontEndLoadView`) **no se toca**: solo se
  edita la raíz `ingame_load_ingame`. Sus filas usan `SubTabShortcut` (Alt+1…): elegir, sin conflicto con la hoja.

## Diseño

- **Motor**: `Sheet(pause=True, submenu='save'|'load'|None)`. Con submenú, el foco y la vida de la hoja son
  `And(IsPauseMenuShown, HasValue('pause_submenu', …))`; la hoja del menú sigue viva solo sin `pause_submenu`.
  `SheetSpec.submenu` lo declara en el registro.
- **Archivo compartido**: `frontend_ingame_menu.gui` contiene el menú y la ventana de cargar; `pause_menu_sheet.build`
  audita ambas hojas, compone las dos ediciones y avisa las teclas nativas de ambas (como `county_view`).
  `pause_load_sheet.build` solo aporta el HUD.
- **Textos**: `tools/save_games.py`. Los de `SaveGameItem` son `CUTF8String` y pasan por `GetString_CUTF8String`
  (Concatenate los descartaría en silencio, sonda 0.3.2). No se usan las claves `LOAD_SAVE_ITEM_*` (plantillas con
  `SaveGameItem`): se montan con sus funciones.

## Qué revisar en el registro

`reader.jsonl`: `pause_save_sheet` / `pause_load_sheet` al abrirse («Guardar partida. Nombre propuesto: …»,
«Cargar partida. …»); tras Intro sobre Guardar o Cargar no debe haber relectura de la fila; al cerrar con Escape, el menú
relee su fila; «Guardando partida» al guardar. `error.log` sin errores de `SaveGameWindow.`, `LoadIngameWindow.`,
`SaveGameItem.` ni `Localize`. Ningún `console.cpp:1245`.

## Riesgos (sin comprobar en vivo)

1. **Segunda apertura** de cada ventana: abrir, cerrar y volver a abrir (los ciclos dentro de ventanas creadas antes
   fallaron en Configuración, `docs/sonda-menu-pausa-0.3.2.md`). La apertura es la variable nativa, pero los ciclos de
   publicación viven dentro de las ventanas.
2. **Edición del nombre**: que el segundo campo tome el foco al mostrarse (funcionó en el evento), que el eco de teclas hable
   (la dispersión de `ToUnicodeEx` con otras distribuciones) y que Escape solo termine la edición.
3. **Retardo de `pause_submenu`**: se fija al terminar la animación `_show`; entre el clic y ese momento no habla ninguna
   hoja (el menú ya calló), y puede notarse un breve silencio.
4. **Anuncio del guardado por la hoja del menú**: el aviso lleva la ventana `pause_menu_sheet` mientras la de guardar está
   abierta; la compañera podría tratarlo como cambio de ventana.
5. El `ceded` del botón cargar también lo deshabilita para el ratón mientras la hoja está activa (como en las demás hojas).

## Pendiente

- Eco por letras del nombre y selección de una partida existente para sobrescribir (con Intro, tras decidir cómo evitar que
  guarde a la vez).
- Borrar y Borrar todas, con confirmación.
- Ventana de Configuración (tecla 0) y los demás botones del menú (Continuar, Cuenta, Logros, Reglas, Salir).
- La vista de cargar del menú principal (`FrontEndLoadView`) sigue sin lectura.
