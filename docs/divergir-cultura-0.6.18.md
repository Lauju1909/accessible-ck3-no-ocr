# Divergir de la cultura (diverge_culture_window) — 0.6.18

Pedido del jugador (28 de octubre de 2026): «ha accesible la vista de divergir», con fidelidad en el orden y el texto. Hoja nueva `tools/diverge_culture_sheet.py`
(`AACDV1`, foco `diverge_culture`, prefijo `aac_dv_`, capa de diálogos, tras `culture` en el registro). Se abre con Intro sobre «Divergir cultura» de la vista de cultura
(`Culture.OpenDivergenceWindow`, que cierra la vista de cultura como el original). Apertura por los `_show`/`_hide` de la raíz (`adapt_dialog`). Clases de ventana y modo de la
interfaz declarados desde el principio (`DECLARABLE`, `gui_mode`): ventana central de 1220x950, sin comprobar con la sonda AACZ1.

Estado: **implementado y comprobado técnicamente; sin probar en el juego**. `tests/test_faith_culture_sheets.py` (18 pruebas, con la adaptación y auditoría de la ventana real y la
comprobación de que cada función figura en la GUI o la localización), `test_sheet_engine`, `test_character_sheet`, `test_main_tab_sheets` y las pruebas de versión con generación
completa.

## Qué se lee (Re Pág/Av Pág cambian de categoría)

| Categoría | Filas (orden de la ventana) | Mayús+V | Intro |
|---|---|---|---|
| **Pilares** | «Nombre: desmondiano» (o «Elegir nombre»); «Ética» y sus siete opciones; «Idioma»; «Herencia»; «Tradición marcial»; «Estética» — cada opción dice «elegido» y «no disponible» | por qué no se puede, efecto y descripción del pilar; la descripción de la estética | Elige el pilar o la estética (lo bloqueado dice el motivo) |
| **Tradiciones** | Nombre y cada tradición de tu cultura con su coste («Pastores, 10 de oro») | bloqueos, efecto, descripción y desglose del coste | Elige la que se sustituye y abre el panel de sustitución |
| **Resumen** | «No se puede crear cultura» y sus motivos, «Nueva cultura», «Aceptación», «Adopción de señorío» (vasallos que se convierten), «Coste», el aviso de enfriamiento y «Divergir cultura» | desglose del coste; tooltip del botón con los bloqueos | **Ctrl+Intro diverge** y cierra la ventana |
| **Sustituir tradición** (solo con el panel abierto) | «Tradiciones disponibles. Sustituye a X», las cinco categorías con su cantidad y la lista de la categoría elegida, y «Cancelar» | bloqueos y efectos | Elegir categoría; sustituir; cancelar |

Al abrirse o cerrarse el panel de sustitución el cursor salta a esa categoría o a la lista de tradiciones (`jumps`). El botón primario nativo «Divergir cultura» hereda Intro y Alt+C
(`shared/buttons.gui`): se cede mientras la hoja tiene el foco (`ceded`), y la acción es Ctrl+Intro (decisión del proyecto: lo irreversible va con Ctrl+Intro).

## Sin lectura todavía

Editar el nombre, el nombre colectivo y el prefijo (campos de texto: haría falta el patrón de edición de la partida guardada), el color del mapa y la lista de vasallos que se
convierten («Mostrar vasallos»). Mientras tanto la cultura nueva se queda con el nombre propuesto. Ctrl+1 y Ctrl+2 nativos cambian de pestaña sin que la hoja lo anuncie (la hoja lee
las dos aunque no se vean).

## Primera prueba (28 de octubre, sesión posterior a la instalación)

`error.log` sin errores del mod (solo los de la carga) ni `console.cpp:1245`. **Confirmado**: Intro sobre «Divergir cultura» abre la ventana con «Nombre: desmondiano»; la ética, el idioma, la
herencia, la tradición marcial (con «Igualdad» y «Solo mujeres» «no disponible») y la estética se leen en el orden de la ventana; Intro elige (Estoica y luego Belicosa pasaron a «elegido»);
Mayús+V da los efectos; las tradiciones con «Sin coste»; el panel de sustitución con «Sustituye a Poesía refinada», las cinco categorías con su cantidad («Señorío (31)», «Regional (1)») y los
costes en prestigio con «no disponible»; Escape cierra y devuelve a Campaña. **Sin ver**: la categoría Resumen, Ctrl+Intro, y sustituir de verdad una tradición.

## Por comprobar con el jugador

1. Que Intro sobre «Divergir cultura» en la vista de cultura abre la ventana y la hoja la lee desde «Nombre: …».
2. Elegir ética, idioma, herencia, marcialidad y estética, y que «elegido» se actualiza; el motivo en lo bloqueado.
3. Sustituir una tradición: Intro en la lista, el salto al panel, categorías, la sustitución y que el cursor vuelve a Tradiciones.
4. «Divergir cultura» con Ctrl+Intro cuando se puede (la ventana se cierra; el juego puede mostrar su propia confirmación o aviso).
5. Clase de ventana y modo en AACZ1; `error.log` limpio.
