# Cortesanos en tres líneas — 0.6.5

Pedido del jugador (23 de octubre de 2026): rediseñar la vista de cortesanos de F1 (Ctrl+3) con tres columnas por personaje, fiel a la
tarjeta de la ventana (captura del 23 de octubre) y con los tooltips del juego en Mayús+V. Decisiones del jugador: la casa va en la
línea 3; las habilidades son cinco, como la imagen; también la vista «Tus cortesanos» de la Corte (F5).

Estado: **implementado y comprobado técnicamente** (`tests/test_courtier_item.py`, 6 pruebas; `test_character_sheet`,
`test_main_tab_sheets`). **Sin probar en el juego.**

## Interpretación

«Tres columnas» se lee como **tres líneas por personaje** (como los candidatos de matrimonio, 0.5.12): con un lector de pantalla no
hay recorrido horizontal. Abajo y Arriba recorren las líneas de un cortesano y pasan al siguiente; las filas ya no dicen «N de M»
(`numbered=False`).

## Las tres líneas (`tools/courtier_item.py`, plantilla `widget_courtier_item` de `shared/lists.gui`)

| Línea | Texto | Mayús+V |
| --- | --- | --- |
| 1 | Nombre, edad, relación con el dueño de la corte («Tu invitado»), opinión, etiquetas de los iconos de estado del retrato, «quiere abandonar la corte» y «sin tutor» | Relación completa, opinión desglosada, tooltip de cada icono, motivo de la salida y tooltip de «sin tutor» |
| 2 | Las cinco habilidades de la ventana (`CharacterListItem.GetDiplomacySkill`…`GetLearningSkill`; sin Destreza) | Desglose y efectos de cada una (`SKILL_ITEM_TOOLTIP`) |
| 3 | Casa, rasgos (nombres), reclamaciones (solo si las hay), fe (rito) y cultura | Casa (cabeza, es tu casa), descripción de cada rasgo, títulos reclamados, rito (cabeza y descripción) y cultura (etos, herencia, idioma, tradición marcial) |

Intro abre la ficha desde cualquier línea; Mayús+Intro, el menú de interacciones.

Iconos de estado leídos (`STATUS`): pariente de tu dinastía, rehén, viajando, títere, incapaz, castigable, ganchos, vasallo poderoso,
tributario, caballero aclamado, jefe de familia poderosa o dominante, parentesco con el jefe de dinastía, heredero jugable,
encarcelado, con tierras y temor. Los tooltips del juego con clave de localización usan `Character`, que `Localize` pierde dentro de
la hoja: esos se escriben a mano. **Sin lectura todavía**: inspiración, obediencia, movimientos del ciclo dinástico y jugador
impredecible (su tooltip es un widget, no una función).

## Cómo está hecho

- `NestedRows` con hijos `GetNullCharacterDataModel('(int32)2')` y tres variantes (línea 2; línea 3 con y sin casa), como
  `marriage_sheet.py`. `Variant` gana `person` (Intro abre la ficha desde las líneas hijas).
- Los rasgos son una lista: `list_text.py` la recorre solo con la línea 3 enfocada (prefijo `aac_cs_cr` en F1, `aac_ct_cr` en la
  Corte). La línea 3 se publica cuando el lector termina; si falla dice «no se pudieron leer» a los 3 s.
- La relación se compara con `CharacterWindow.GetCourtOwner` en F1 y con `GetPlayer` en la Corte (run 71ff5cda: con el dueño de la
  corte el texto de F5 no se evaluó).
- `GetHouseRelationWith` no se lee: `Select_CString` no cortocircuita y sin relación entre casas es un nulo.
- La lista antigua de una línea desaparece de las dos hojas; `test_main_tab_sheets` perdió su prueba de una línea.

## Ordenar y filtrar (segunda entrega)

La barra de la lista de la ventana (filtros, «Ordenar por», dirección y cinco botones de habilidad) se añade como una categoría
propia, **«Ordenar y filtrar cortesanos»**, justo **después** de la lista (Av Pág desde los cortesanos), en F1 y en la Corte; así
Ctrl+3 sigue empezando por los personajes. Si se prefiere antes de la lista, basta cambiar el orden de las categorías.
Contiene «Invertir orden», «Ordenar por Diplomacia/Marcial/Administración/Intriga/Saber» (dice «activo» el vigente), los filtros de la
ventana nativa con sus opciones (Intro selecciona) y «Restablecer filtros» (`character_list_controls.py`, ya usado en matrimonio).
Filtros de F1 (`window_character.gui`): adulto, fe, cultura, ganchos, casado, género, salud, inspiración, sexualidad, dinastía y
rehén. Filtros de la Corte (`window_court.gui`): adulto, reclamación, rehén, fe, cultura, ganchos, casado, género, salud,
inspiración, tutor y dinastía. **Sin leer**: el desplegable «Ordenar por: Cautivo» (no hay función de datos para sus opciones) y el
cuadro de búsqueda por texto. El tamaño de la GUI de F1 crece de 1,18 a 1,9 MB (once filtros); vigilar el tiempo de apertura.

## Pendiente de confirmar en el juego

1. Que cada línea se publique sin errores de script (`error.log`) y que el lector de rasgos no retrase la línea 3 de forma apreciable
   (en matrimonio: 2,1 s la primera vez, 0–0,5 s después).
2. Que `CharacterListItem.GetXSkill` dé los cinco valores de la ventana y en su orden (Diplomacia, Marcial, Administración, Intriga, Saber).
3. Los textos largos de Mayús+V (línea 2 con cinco desgloses) y las etiquetas de los iconos de estado.
4. Que ordenar y filtrar actúen sobre la lista (la fila relee su estado) y que la lista se relea al cambiar el orden.
5. Que la lista de iconos de estado (condiciones sin cortocircuito, p. ej. `Character.GetHouse.IsPowerful` sin casa) no llene `error.log`.

Revisar `reader.jsonl` (textos publicados), `error.log` y `debug.log` (`console.cpp:1245`).
