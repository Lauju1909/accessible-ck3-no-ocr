# Corrección de apertura de mansión: 0.5.10.1

## Fallo observado

Dos cierres del juego con C0000005 (violación de acceso, sin símbolos) al pulsar Intro sobre Residencia en la hoja de Casa, sin ninguna emisión AACDM1 previa:

- 0.5.10: sesión `d0a7c1d0-c3e6-4cd4-a46c-1dde3dab7f6c`, run `a6ee61cf-74d7-4ccd-9e43-82bae59256a5`, 17/10/2026 22:12:08 Japón (`crashes/ck3_20261017_221208`).
- Primera 0.5.10.1 (solo ámbitos con `visible`): sesión `1fc12c10-25fd-4836-a712-d33fa9fc775b`, 22:28:02 (`crashes/ck3_20261017_222802`). El volcado solo contiene la pila del gestor de fallos.

Los errores de culturas de corte del `error.log` son anteriores y no prueban la causa.

## Causa

La navegación precalculaba presencia y final de todas las listas aunque sus categorías estuvieran ocultas, y el modo y Volver usaban And/Select_CString con datos de la selección (no cortocircuitan). La primera corrección (`domicile_guard.ScopedSheet`: contenedores anidados con `visible`) no bastaba: **un widget oculto ejecuta su ciclo una vez al crearse** (`trigger_on_create`), así que los lectores internos (p. ej. `GetDataModelSize(DomicileWindow.GetSelectedBuildingSlot.GetPotentialInternalUpgrades)`) se evaluaban a los ~0,06 s de crear la ventana, sin edificio seleccionado.

## Corrección

- `domicile_guard.guarded()` sustituye `trigger_on_create = yes` del contenido por `trigger_when = "[<primer predicado>]"`. El primer predicado solo lee variables de la GUI (`show_building_panel`, `bookmark_overview`…); los predicados siguientes siguen anidados por `visible` y `_show` reanuda el ciclo al mostrarse el ámbito.
- `DomicileSheet.g('cat_label')` deriva la etiqueta de la categoría vigente: `go()` fija la categoría sin tocar `cat_label`, y el anuncio salía con la etiqueta anterior.
- `Sheet.jump_unless` (motor; vacío por defecto, sin efecto en otras hojas): la mansión suprime el salto por cambio de modo cuando el modo es `scene` u `overview`, porque abrir/cerrar el resumen y volver del panel ya se anuncian con `go()`. El salto sigue corrigiendo la entrada en un panel (casilla vacía frente a edificio).

## Verificación

- Pruebas nuevas: `test_no_cycle_with_selection_queries_starts_on_creation` (falla sin el cambio), `test_category_label_follows_the_category_when_opening_and_closing_the_overview` y `test_jump_does_not_repeat_what_go_already_announced`. Las simulaciones de `GuiEvaluator` no reproducen el ciclo de creación de widgets ocultos: la prueba del crash es estática.
- Jugador, sesión `ae2ee9df-c3c8-418b-be9f-3ead8d997757` (registro): la mansión abre y se recorre sin crash, sin errores de GUI ni `console.cpp:1245`. Se vieron los dos fallos de lectura anteriores; con la sesión `9f0f853f-d466-4d37-ab5a-c03057ff217d` el resumen se abre y se cierra con un solo anuncio.
- Suite completa: 736 pruebas, 731 aprobadas a la primera; las 5 restantes eran expectativas obsoletas por la hoja de mansión (versión 0.5.9 y orden de hojas), actualizadas y aprobadas por separado. `test-dev-install.ps1`: 37 pruebas de instalación aprobadas.
- Sin confirmar con lector: que Escape desde el panel de un edificio anuncie una sola vez (la sesión 9f0f853f lo repetía; la supresión se añadió después y solo tiene prueba estática).
