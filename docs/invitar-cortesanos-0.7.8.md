# Invitar a la corte y descripción de invitado en Tus cortesanos — 0.7.8

Pedido del jugador (7 de noviembre de 2026, captura de la Corte en «Tus cortesanos»): revisar qué faltaba en la pestaña e
implementar los botones de invitar y la descripción de invitado.

Estado: **implementado y comprobado técnicamente** (`tests/test_courtier_item.py`, 7 pruebas; `test_main_tab_sheets`,
`test_character_sheet`, `test_realm_sheet`, `test_title_sheet`, `test_diarchy_sheet`: 173 pruebas). **Probado en parte por el
jugador (sesión bf8e3ebc)**: «Invitar a Campeones» se leyó como primera fila en las dos aperturas de la pestaña, sin errores de la
Corte ni `console.cpp:1245`. Sin comprobar: Intro y Mayús+V en el botón y la descripción de invitado (no había invitados).

## Qué cambia

1. **Botones de invitar** (`court_sheet.invite`). La cabecera de la pestaña de `window_court.gui` tiene dos `button_decision_entry`:
   `invite_knights_decision` («Invitar a Campeones») e `invite_claimants_decision` («Invitar a pretendientes»). Ahora son las
   primeras filas de la categoría de cortesanos, antes de la lista, en el orden de la ventana:
   - texto: título de la decisión, y «, no disponible» si `Decision.IsPossibleForPlayer` es falso;
   - Mayús+V: `Decision.GetDescriptionForPlayer` (el tooltip nativo es un widget, `decision_tooltip`, sin función que lo lea entero);
   - Intro: `OpenGameViewData('decision_detail', Decision.Self)`, el mismo clic de la ventana; el detalle de decisión ya es accesible;
   - visibles como en la ventana: con corte (`Not(IsDataModelEmpty(GetPlayer.GetCourt))`) y con `Decision.IsShownForPlayer`.
     Si no se muestra ninguna, la pestaña empieza por los cortesanos, como antes.
   Los widgets cuelgan de `datacontext = GetDecisionWithKey(...)` (`Scalar.context`), como el botón nativo.
2. **Descripción de invitado** (`courtier_item.line_one(guest=True)`, solo en la Corte). La fila nativa dice
   `SelectLocalization(Character.IsGuest, Character.GetRelationAndGuestDesc, Character.GetRelationToString(GetPlayer.Self))`;
   la línea 1 de un invitado usa ahora `GetRelationAndGuestDesc` en lugar de solo la relación. Los cortesanos de F1 (Ctrl+3)
   no cambian: su plantilla nativa (`widget_courtier_item`) no usa la descripción de invitado.

`court_sheet.MARKERS` vigila los dos `datacontext` de las decisiones y `Character.GetRelationAndGuestDesc` en `window_court.gui`.

## Sigue sin lectura en la pestaña

- El rótulo «Tus invitados y cortesanos» (`COUNCIL_WINDOW_GUESTS_AND_COURTIERS`): el nombre de la pestaña ya lo dice casi igual.
- El cuadro de búsqueda por nombre y el desplegable «Ordenar por» (sin función de datos para sus opciones; ver cortesanos-0.6.5.md).
- Iconos de estado: inspiración, obediencia, movimientos del ciclo dinástico y jugador impredecible.
- En Prisioneros: los botones por preso (rescate, liberar, ejecutar) y el candado de acciones en masa.

## Pendiente de confirmar en el juego

1. Que «Invitar a Campeones» se lea con su título real y que Intro abra su detalle con el foco en él.
2. Qué dice `GetRelationAndGuestDesc` con un invitado real (no se pudo ver su texto: es una función de C++ sin clave de
   localización a la vista) y que no deje restos de formato ni errores en `error.log`.
3. Que la pestaña siga empezando por los cortesanos cuando ninguna decisión se muestra.

Revisar `reader.jsonl` (textos AACK1), `error.log` y `debug.log` (`console.cpp:1245`).
