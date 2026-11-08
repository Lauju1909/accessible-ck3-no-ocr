# Planificador de actividades (0.7.16)

Pedido del jugador (9 de noviembre de 2026, captura del planificador de la cacería): tras «Planificar Cacería» el mod
se quedó mudo y Escape no cerraba la ventana. **Causa (sesión f7cca971)**: la última sonda AACZ1 salió a las
00:28:34, justo antes de Control Intro, y no hubo ninguna más: el planificador cambia el modo de la interfaz y
oculta `meta_info` (emisor, sonda y foco de todas las hojas). Por qué Escape no cerró la ventana queda sin explicar
(su botón «Dejar de planificar» tiene `close_window`). Decisión del jugador: hacer el planificador accesible.

## Implementado

Hoja `activity_planner` (`activity_planner_sheet.py`, `aac_pn_`, `AACPN1`) sobre `window_activity_planner.gui`,
con apertura por `_show`/`_hide` (`aac_pn_open`), `gui_mode` y lado «any». Sigue las etapas del juego
(`ActivityPlanner.IsPlanningStage`):

- **Siempre, primera fila**: «Dejar de planificar la actividad»; Intro llama a `ActivityPlanner.Close`.
- **Tipo especial** (`special_option_category`, la captura): el tipo elegido con su requisito y descripción, y las
  tarjetas («Cacería, seleccionada», «Legendaria, no disponible»). Intro elige; Mayús+V lee su tooltip
  (`ACTIVITY_OPTION_TOOLTIP`).
- **Lugar** (`location`): la guía del juego y los lugares del mapa. El juego no tiene lista de lugares: cada icono de
  `map_icon_layer.gui` (`ActivityPlannerMapIcon`, hasta cinco) se apunta en una casilla libre (`aac_pn_li_N`) con
  su nombre, su tooltip y si está elegido. Intro escribe el lugar en `aac_pn_pick` y el propio icono llama a su
  `OnClick` nativo. Sin ratón.
- **Opciones** (`options`): destino y días de viaje, intención e invitados (Intro abre sus ventanas, todavía sin
  lectura), cada categoría de opción (Intro abre sus tarjetas; «Cerrar las tarjetas de esta opción» vuelve) y el coste.
- **Control Intro** pulsa el botón de la etapa desde cualquier fila («Confirmar» o «Empezar …»), o dice por qué no
  se puede. Los botones nativos con Intro y Alt+C se ceden. Al cambiar de etapa el cursor salta a su primera fila.
- El multidestino de la gira se anuncia como sin lectura.

Además corrige la invitación de 0.7.15: el texto del invitado especial usaba `Concatenate` con tres argumentos y CK3
rechazaba todo el productor (`error.log` de la sesión f7cca971).

## Comprobado técnicamente

`tests/test_activity_sheets.py` (10 pruebas: tarjetas, Control Intro, salir, casillas de los iconos y su clic),
`test_sheet_engine`, `test_war_sheets`, `test_main_tab_sheets`, `test_station_probe` y la generación completa.

## Sin comprobar

- Que la hoja hable dentro del planificador (con `gui_mode` debería, como Ver guerra).
- Que los iconos del mapa existan aunque estén fuera de la vista y que su `OnClick` elija el lugar.
- Cómo pasa el juego de la etapa de lugar a la de opciones tras elegirlo.
- Las ventanas de intención e invitados (sin lectura) y el resto del panel de opciones (viaje, dogmas).
- Memoria de arranque. Prueba del jugador.

## Primera prueba del jugador (sesión 76832965)

**Confirmado**: el planificador habla (cacería, gran gira y festín); se leen el tipo elegido y sus tarjetas, Intro
elige, «Legendaria / Festín asesino, no disponible» dice su motivo, Control Intro confirma y en la etapa de lugar
dice «Debes elegir una ubicación de destino»; Escape abre «Descartar plan…» y «Dejar de planificar» sale. Sin
`console.cpp:1245`.

**Fallos y corrección** (sin probar aún en el juego):
1. En la etapa de lugar Abajo no salía de la guía. El recorrido de la hoja evaluaba el tamaño de
   `ActivityPlanner.GetEditingOption.GetCategory.GetOptions` y en esa etapa no hay opción en edición: el onclick
   fallaba entero. Las tarjetas cuelgan ahora del datacontext de la opción en edición (como en el juego) y su
   presencia es solo `IsEditingOption`. No se pudo saber si los iconos del mapa llegaron a apuntarse.
2. El coste usaba `CostBreakdown.GetDescription` sin su argumento (error.log): ahora una cifra por recurso
   (`GetCost('gold')`…) y «no puedes pagarlo» con `CanAffordCosts(GetPlayer)`.

## Pruebas siguientes (sesión d6a5b723)

- Tercera prueba: diagnóstico «iconos vivos sí, seleccionables sí, último no»: `Province.GetID` es `uint32` e
  `IntToString` fallaba en silencio. Con `UIntToString` (**confirmado por el jugador**) se leen seis lugares con su
  tooltip en Mayús+V.
- **Confirmado por el jugador**: Intro sobre Fathain la elige («Elegido: Fathain») y pasa a las opciones; se leen
  destino y días de viaje, intención, invitados, cada opción, sus tarjetas (Intro elige; Mayús+V su descripción;
  «Cerrar las tarjetas» vuelve), el coste que cambia con las opciones (38, 91, 129 de oro) y Control Intro sobre
  «Empezar Cacería» dice su motivo. Sin errores del mod ni `console.cpp:1245`.
- Corregido sin probar: la categoría del tipo especial salía como «special_type: Cacería» (el juego la oculta en la
  lista y la muestra arriba con «Cambiar tipo de actividad»: fila propia); la capital salía «Úlster» (nombre de la
  provincia): ahora el de la baronía (`GetBaronyNameExplicitlyNoTooltip`).
- Pendiente: las ventanas de invitados (`window_activity_guest_list.gui`) e intención
  (`window_activity_intent_selection.gui`) se abren sin lectura; el panel Viaje (destino, séquito, jefe de la
  caravana, opciones de viaje, velocidad, tiempo, seguridad, peligros, personalizar ruta) no se lee; Mayús+V sobre el
  coste y el botón no dijo nada.

## Memoria de arranque (9 de noviembre de 2026)

`tools/memoria-pico/medir_versiones.ps1`, paquete instalado de 0.7.16 (con Actividades, celebrar, invitación y
planificador), sin compañera, menú a los 95 s, dos arranques: pico de memoria reservada **8,98 y 9,00 GB** (física
6,35 GB; pico físico 7,8 GB). 0.7.14 dio 8,61 y 8,93 GB con el mismo método: las cuatro hojas nuevas añaden como
mucho unos 0,1–0,4 GB, dentro de la variación entre arranques. Mod restaurado en `dlc_load.json`.
