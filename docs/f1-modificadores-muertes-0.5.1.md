# F1: «Modificadores y muertes» — 0.5

Petición del jugador (16 de octubre de 2026), tras comparar F1 con la captura de la ficha del
rey Harold: dos datos de la ficha nativa no se leían.

## Qué cambia

Categoría nueva `modifiers` en `tools/character_sheet.py`, **segunda** (tras Identidad); Rasgos pasa a
tercera. Se cambia con Re Pág/Av Pág como las demás y existe siempre: vacía dice «Sin modificadores ni
muertes.».

- **Modificadores**: una fila por modificador temporal del cuadro de la cabecera
  (`CharacterWindow.GetTimedModifiers`, `ModifierItem.GetName`). Mayús+V da la descripción con efectos
  (`ModifierItem.GetStaticModifier.GetDescWithEffects`).
- **Muertes**: «Muertes: N. Intro para abrir la lista», solo si `HasKillsKnownTo(GetPlayer)`, con la
  cuenta de `GetNumberOfKillsKnownTo(GetPlayer)`. Intro abre la ventana nativa (`ToggleGameViewData('kill_list', id)`,
  el botón de la calavera). Run a2fd7666: **sin hoja la ventana se abría sin lectura** («Intro para abrir la
  lista» parecía no hacer nada) y un segundo Intro la cerraba (`ToggleGameViewData` alterna).

## Hoja de la lista de muertes (AACKL1)

`tools/kill_list_sheet.py` (`aac_kl_`, capa de diálogos tras las memorias, apertura por latido porque la
instancia `kill_list` no tiene `_show`/`_hide`; estos están en la plantilla). Cabecera «Muertes de Harold: N»
y una fila por muerte con la plantilla de listas de personajes (`character_list`): nombre, edad, relación,
opinión y la causa (`GetDeathReasonHideKiller`); Mayús+V da habilidades, relación y fecha; Intro abre la ficha F1;
Escape cierra. «Cargando la lista» mientras `CharacterSelectionList.IsBuildingList`. La ventana de víctimas de
un artefacto (`artifact_kill_list`) sigue sin lectura. Inventario nuevo del instalador: `KillListFiles`
(`gui/window_kill_list.gui`) en `dev-common.ps1` y `test-dev-install.ps1`.

## Pruebas

`tests/test_character_sheet.py`: orden de categorías, filas y elemento de muertes, y el nuevo orden de
Re Pág. La prueba del pulso ligero sube su límite de 8192 a 9216 bytes (el encadenado de categorías
mide 8250). Comprobado técnicamente; **pendiente de instalar y probar**. Sin comprobar en el juego:
el texto de `GetDescWithEffects` y si `GetTimedModifiers` incluye todos los iconos del cuadro.

## Sin hacer

Víctimas de un artefacto; inventario de artefactos, personalización del retrato y corte real
(botones de la cabecera de F1 que tampoco se leen).

## Intro sobre una persona de la lista (run 724e1864)

Intro abrió la ficha del personaje (el registro marca `character_window_opened`) pero nadie la leyó: la hoja de muertes está en la capa de diálogos, sobre F1, y conservaba el foco. Ahora Intro abre la ficha y cierra la lista (`KillListWindow.Close`, opción `person_then` de `Rows`, solo para Intro; Mayús+Intro abre el menú y la deja abierta). Para volver a la lista hay que volver a abrirla desde F1.
