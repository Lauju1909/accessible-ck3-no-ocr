# Casa y dinastía (0.5.7, fase 1)

Pedido del jugador (17 de octubre de 2026): hacer accesible la vista de casa y dinastía; al pulsar Intro sobre la casa en F1 se abre la ventana detallada de la casa.
Diseño aprobado el mismo día. **Estado: probado con lector con la casa propia (ver «Prueba del jugador»); suite completa y pruebas de instalación aprobadas.**

## Cómo funciona el juego

La ventana `dynasty_house_view` (`window_dynasty_house.gui`, barra lateral) se abre con `DefaultOnHouseCoatOfArmsClick(<casa>.GetID)`: el clic del
escudo de la ficha (F1), del botón de casa del HUD y de cada casa de la lista de la dinastía. Tiene una raíz con el contexto `DynastyHouse` y
`Dynasty` y tres pestañas nativas (atajos `tab_1…3`): **Dinastía**, **Unidad de la casa** (solo gobiernos de clan, `HasHouseUnity`) y **Relaciones
de casa**. Desde ella se abren otras ventanas: la lista de miembros (`dynasty_house_members_view`, `ToggleMembersWindow('house'|'dynasty')`), el árbol
dinástico (`dynasty_tree_view`), los legados (`dynasty_legacy_window`), la aspiración de casa (`house_aspiration_window`), la historia de una relación
(`house_relation_history_window`) y la personalización. Al cambiar de casa desde la lista de casas la ventana no se cierra: cambia su contexto
(`house_view_refresh`).

## Lo que lee la hoja (`house_sheet.py`, AACHO1, `aac_ho_`)

La hoja lee los modelos de `DynastyHouseView` directamente y **no cambia la pestaña nativa**. Cinco categorías (Re Pág/Av Pág):

| Categoría | Elementos | Mayús+V | Intro |
|---|---|---|---|
| Casa | nombre, fundación y si es tuya; casa muerta; lema; jefe; fuerza militar máxima del jefe; heredero del jefe; relación con tu casa; miembros vivos; modificadores; aspiración (solo lectura) | relación completa con el jugador; relación entre casas; efecto del modificador; bono de la aspiración | jefe y heredero abren su ficha F1 (y cierran la ventana); «miembros» abre la lista |
| Dinastía | nombre; dinasta; esplendor; renombre; miembros vivos; casas; modificadores; coste y lista de legados | quién reemplaza al dinasta y con cuánta fuerza; progreso del esplendor; tooltip del legado | dinasta abre su ficha; «miembros» abre la lista |
| Casas de la dinastía | una fila por casa fundada (las no fundadas no se muestran, como en el juego) | fundación y fuerza militar del jefe | cambia a esa casa |
| Unidad de la casa (solo con `HasHouseUnity`) | valor y etapa, efectos, instrucciones, modificadores, etapas, decisiones, cambios recientes | descripción de la etapa o de la decisión | abre la decisión (`OnDecisionClick`) |
| Relaciones de casa | una fila por relación: nivel, con qué casa, opinión y último cambio; vacío dicho | tooltip de la relación del juego | — |

La lista de miembros (`house_members_sheet.py`, AACHM1, `aac_hm_`) lee `CharacterSelectionList` con el filtro de vivos que aplica el juego; Intro abre la
ficha F1 y cierra la lista (como la lista de muertes, run 724e1864).

**F1** gana: Intro sobre «Casa» (y la fila nueva «Dinastía») abre la ventana; la fila de casa dice además «cabeza de la dinastía» y «no es miembro
legítimo» (los iconos junto al escudo) y Mayús+V da la relación entre la casa y la tuya.

## Tooltips

| Tooltip del juego | Dónde se lee |
|---|---|
| `dynasty_house_tooltip` (escudo) | repartido entre las filas de Casa (jefe, miembros, relación, dinastía, esplendor) |
| `GetDynastyHeadTooltip`, `CV_TT_BASTARD` | fila de casa de F1 |
| `house_relation_item_tooltip` | relación con tu casa y Relaciones de casa (Mayús+V) |
| `GetPrestigeLevelProgressTooltip` | Esplendor |
| `DYNASTY_VIEW_BECOME_DYNAST` | Dinasta (Mayús+V; se compone sin Localize: usa el contexto) |
| modificadores de casa y dinastía | filas con `GetDescWithEffects` |
| `house_unity_stage_tooltip`, `house_unity_recent_changes_tooltip`, `decision_tooltip` | etapas, cambios y decisiones de Unidad |
| `DynastyLegacyItem.GetTooltip` | legados |
| `DYNASTY_VIEW_MEMBERS_TT` | miembros vivos |
| botones de la ventana (`HOUSES_TT`, `TREE_TT`) | no se leen: la fila dice qué hace Intro |

## Cambios técnicos

- Dos hojas registradas (`campaign_sheets.py`, capa `dialog`, `yields`, `side='any'`, sin modo de interfaz propio y con `IsCenterWindowOpen` solo en los miembros; los miembros antes que la casa).
  Apertura por los `_show`/`_hide` nativos de cada raíz (`adapt_dialog`).
- `Scalar.person_then` (motor): onclick que siguen a la apertura de la ficha desde un elemento suelto, como `Rows.person_then`.
- Instalador: `window_dynasty_house.gui` ya estaba en el inventario de la capa de eventos (la hoja se adapta sobre ella); `window_dynasty_house_members.gui`
  entra en el inventario gestionado (`dev-common.ps1`, nueva prueba en `tests/test-dev-install.ps1`) y el generador la copia sin adaptar cuando no hay hojas
  (`build_mod.py`).
- Pruebas: `tests/test_house_sheet.py` (casa, dinastía, casas, unidad, relaciones, miembros, registro y auditoría de la generación) y una nueva en `test_character_sheet.py`.

## Prueba del jugador (17 de octubre de 2026, sesión 89f4b260, `reader.jsonl` y `debug.log`)

**Confirmado:** Intro sobre «Casa» y sobre «Dinastía» en F1 abre la ventana y la hoja toma el foco (`DefaultOnHouseCoatOfArmsClick` funciona desde una hoja);
Casa, Dinastía (con los 11 legados), Casas de la dinastía y Relaciones de casa se leen, con Mayús+V; «Miembros vivos» abre la lista (la cabecera dice «Miembros de
la dinastía av Vedrafjord: 2») y Escape cierra todo. Dos sesiones (Vedrafjord y Kimiko). Sonda AACZ1: la casa activa solo `IsLeftWindowOpen`, la lista de miembros
además `IsCenterWindowOpen`; ninguna cambia el modo de la interfaz (se retiró `gui_mode`). Sin `console.cpp:1245`.

**Segunda prueba (sesión 305dd203):** sin errores de localización; la fila de casas dice «Página abajo: ver las casas».

**Corregido tras la primera prueba:** `error.log` tenía errores de datos en `DYNASTY_VIEW_MEMBERS_TT` y `DYNASTY_VIEW_LEGACY_EXPLANATION`: usan contexto y no pueden pasar por
`Localize`; los detalles se componen ahora a mano. Al cerrar con Escape se oye «Campaña», no F1: la ventana de casa sustituye a la ficha en la barra lateral.

**Sin probar:** Intro sobre el jefe, el heredero o el dinasta (abrir ficha), cambiar de casa con varias casas, Unidad de la casa (gobiernos de clan), una relación de
casa, miembros con filtros y la fila «relación con tu casa» (casas ajenas).

## Fase 2 (pendiente)

Aspiración de casa (cambio y mejora), compra de legados, árbol dinástico (como lista de ascendientes y descendientes), historia de una relación, personalización,
casa confederada, domicilio del jefe, orden de la lista de casas y filtros de la lista de miembros.
