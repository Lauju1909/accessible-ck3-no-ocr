# Vista del título completa: retratos, guerras fronterizas e interacciones — 0.6.13

Pedido del jugador (24 de octubre de 2026, capturas de las vistas del Gran ducado de Munster y del Earldom de Desmond):
implementar lo que faltaba en las dos vistas tras comparar la ventana con la hoja `title`.

Estado: **implementado y comprobado técnicamente** (`tests/test_title_sheet.py` 18, `test_courtier_item`, `test_realm_sheet`).
**Probado por el jugador (sesión 1cfdb5b4, 24 de octubre de 2026)**: «Earldom de Desmond. Condado título», «Tu título»,
«Gran ducado de Munster. Ducado título», «Titular: Gran duque Murchad…, Gobernante vecino, opinión -14», «No tienes derechos
sobre este título» y «Política de guerras fronterizas de Gran ducado: Protección garantizada»; los pretendientes y Escape de
vuelta a «5 pretendientes». En F2, confirmados los tooltips de desarrollo, control, posesión (impuestos y capital), límite de
dominio y posesiones vacías desplegadas. `error.log` sin errores del mod; ningún `console.cpp:1245`. **Sin comprobar**: la línea
de sucesión con opiniones, las interacciones con el titular y «Tu personaje» (no se llegó a Acciones de Munster), y los
desgloses con Intro.

## Revisión de la prueba de 0.6.12 (sesión db407083)

Confirmado en `reader.jsonl`: «Dominio. Gran ducado de Munster, de iure, no es tuyo. 1 de 1»; el ducado habla al subir y
bajar; «1 título» en lugar de «Sin texto»; Escape en los pretendientes vuelve a «5 pretendientes»; los pretendientes con su
tarjeta completa; el tooltip de la ley del señorío; Ctrl+1…4. `error.log` sin errores nuevos del mod (solo los de
localización de «Crear título» al crear la ventana, ya conocidos) y ningún `console.cpp:1245`. Dos esperas del juego: el primer
Mayús+V sobre el ducado y, a las 09:45:04, Abajo, Arriba y Escape no generaron ningún mensaje (el juego no atendió la GUI
unos 2 s, como en pausas anteriores).

## Qué cambia en la vista del título

| Elemento de la ventana | Antes | Ahora |
|---|---|---|
| Rango bajo el nombre (`TV_TIER_INFO` o la descripción especial) | — | «Gran ducado de Munster. Ducado título» |
| «Tu título» / «No tienes derechos sobre este título» | «Es tu título» / «No tienes reclamaciones…» | Los textos del juego (`TV_MY_TITLE`, `TV_NO_CLAIM`) |
| Política de guerras fronterizas del señor supremo del titular | — | «Política de guerras fronterizas de gran ducado: protección garantizada» |
| Titular actual: retrato con opinión e iconos | «Titular: Gran duque Murchad…, Gobernante vecino» | Añade la opinión hacia ti y los iconos de estado (sin «con tierras»); Mayús+V da la relación, la opinión desglosada y el tooltip de cada icono. Si el titular eres tú, solo «Titular: Tú» |
| Títulos de iure por debajo | «Intro: abrir Earldom de Ennis» | «Earldom de Ennis. Intro: abrir» |
| Línea de sucesión: retratos con opinión e iconos | Nombre y parentesco | Añade la opinión y los iconos de estado; Mayús+V como el titular |
| Botón «Yo» de la cabecera | — | «Tu personaje. Intro: abrir tu ficha» en Acciones (`CV_TOOLTIP_ME_BUTTON` en Mayús+V) |
| Botones redondos junto a la capital de iure (interacciones con el titular) | — | En Acciones, las que el juego muestra: Conceder título, Exigir la sucesión de la Iglesia, Decretar la sucesión de la Iglesia y Comprar derechos. Intro abre la interacción; si no está disponible, «No disponible» y el motivo en Mayús+V |

La tarjeta del retrato es ahora una pieza común (`courtier_item.portrait` y `portrait_detail`): la usan los cortesanos, los
pretendientes, el titular y la línea de sucesión.

## Cómo está hecho

- La política fronteriza y las interacciones preguntan al titular, que no existe en un título sin crear. And y Select_CString
  no cortocircuitan y la disponibilidad de un dato se evalúa siempre. Un widget que solo existe con titular
  (`TitleSheet.extra_keys`, datacontext del titular, ciclo con `trigger_when` sobre `HasHolder`) deja una marca por dato
  (`aac_ti_g_*`), y la disponibilidad lee la marca junto a `HasHolder`.
- Comprar derechos usa la variante con título (`IsPlayerInteractionShownAndCanPickTitle`, `OpenPlayerInteractionWithTargetTitle`).

## Sin lectura

- «Pedir un título sin formar» (se pregunta al arzobispo o al cabeza de la fe, `container_single_interaction`).
- El cambio de modo del mapa al abrir la vista («Mostrando: Ducados, de iure»).
- El grupo de baronías cuyo «propiedad de» está vacío sigue diciendo «1 título» como cabecera.

## Pendiente de confirmar en el juego

1. El texto real de la política fronteriza (`GetLawGroup('border_wars_laws').GetName`, `GetLaw(...).GetName`).
2. La opinión y los iconos del titular y de la línea de sucesión de Munster y Desmond.
3. Que las interacciones aparezcan cuando el juego las muestra (Comprar derechos en Munster) y abran su ventana.
4. `error.log` sin errores de las expresiones nuevas, también al abrir un título sin crear.
