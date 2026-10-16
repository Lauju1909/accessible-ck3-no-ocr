# Tareas de consejo de condado sin mapa — 0.5.4

Estado: **implementado, comprobado técnicamente y confirmado en el juego para Inventar derechos (16 de octubre de 2026).**
Pedido del jugador (16 de octubre de 2026): usar el condado enfocado con Alt+X como objetivo de las tareas del consejo que el juego
pide elegir en el mapa (Integrar título, Inventar derechos…), empezando por F4.

## Cómo elige el juego el objetivo

`GuiPotentialCouncilTask.SelectTaskType` abre `potential_task_location_window` (solo «Atrás»; el objetivo se elige con un clic en el
mapa). Pero el botón nativo de inventar derechos del panel de condado (`gui/shared/misc_components.gui`) llama directamente a
`GetPlayer.StartCouncilTaskIn('task_fabricate_claim', County.GetCapital)`, con validez `GetPlayer.IsCouncilTaskValid(clave, provincia)`
y motivo `GetPlayer.GetStartCouncilTaskInTooltip(clave, provincia)`. La misma llamada sirve para cualquier tarea de condado.

## Diseño

- En F4, tu consejo, las tareas `IsCountyTask` reconocidas se anuncian «Integrar título, en Condado de X» (y «, no disponible aquí»)
  con X = condado del foco de Alt+X (`province_navigation.FOCUS`, capital del jugador si no hay foco). Intro llama a
  `StartCouncilTaskIn(clave, capital del condado del foco)` y anuncia «Tarea elegida: … en X»; si no es válida, Intro dice el
  motivo del juego y Mayús+V lo añade al efecto. Cambias de objetivo con Alt+X, Ctrl+Mayús+1…0, Inicio o abriendo la vista.
- **Clave de la tarea**: `CouncilTaskType` no la expone. Se deduce comparando `GetName` con `Localize('<clave>')` para las ocho tareas
  de condado de los puestos normales (`council_sheet.COUNTY_TASKS`; una prueba comprueba que existen en el juego). Si ninguna coincide,
  la fila sigue diciendo «se elige en el mapa».
- Quedan fuera: las tareas de corte (`IsCourtTask`, objetivo un cortesano) y las del kurultái (veinte tareas con clave por puesto
  y nombre compartido): siguen diciendo «se elige en el mapa».
- Implementación: `NestedRows(child_variants=…)` con tres variantes (condado conocida, solo en mapa, general).

## Comprobado en el juego (16 de octubre de 2026)

- `GetName` coincide con `Localize(clave)` y `StartCouncilTaskIn` acepta la clave como expresión: Inventar derechos sobre Oriel se ordenó
  desde F4 con foco Alt+X; la fila pasó a «…, activa, en Earldom de Oriel» y el obispo mostró «En Earldom de Oriel, Quedan 19 meses».
- «Convertir fe del condado» salió «no disponible aquí» en un condado de la misma fe. Sin `console.cpp:1245`; los errores de `error.log`
  son de `task_organize_levies` (mariscal sin nombrar), nativos.

## Por comprobar

- El motivo con Mayús+V de una tarea no disponible y las demás tareas (Integrar título, Desarrollo, Control…).
- Al empezar la tarea no se anuncia que sustituye a la anterior del mismo consejero («Relaciones religiosas» pasó a inventar derechos).

## Pendiente

- Tareas de corte (cortesano objetivo) y kurultái.
- La misma entrada desde la vista de condado (acciones sobre el condado que muestra la vista).
