# Diseño de la corte real (Mayús+F2) — 30 de octubre de 2026

Pedido del jugador: hacer accesible la **corte real** (no la Corte de F5, que ya es navegable desde 0.3.5), con un diseño muy fiel a
lo que se ve. Este documento es solo el diseño: se investigó el código del juego (`window_royal_court.gui`,
`window_court_amenities.gui`, `window_court_types.gui`, `window_inventory.gui`, localización española, `data_types` de la sonda) y
tres capturas de pantalla del jugador (Alba, rey Causantín II, nivel 3 de grandeza). No hay nada implementado ni comprobado en el
juego.

## Cómo la abre el juego

- Botón `royal_court` del HUD (`hud.gui`, `widget_hud_main_tab` «royal_court_button_tutorial_uses_this»): atajo nativo
  **Mayús+F2** (`shortcuts.shortcuts`), `onclick = Character.OpenRoyalCourtView('throne')`. También la abren la ficha
  (`window_character.gui`, `'throne'`), el inventario (`'artifacts'`) y la vista de idioma (`'grandeur'`).
- Visible solo con `Character.HasRoyalCourt`, `HasDlcFeature('court_room_view')`, `IsDefaultGUIMode` y sin ser aventurero sin
  tierras. La corte real exige rango de rey o superior; un gran cacique no la tiene.
- Raíz `royal_court_window` (contexto `RoyalCourtWindow`, creada por C++, sin `IsGameViewOpen` conocido). `_show` fija
  `hide_bottom_left_HUD`, `court_scene = yes`, `active_royal_court_tab = throne_tab`, borra `court_type`, quita el artefacto
  seleccionado y cierra `inventory`. Escape (`close_window`) → `RoyalCourtWindow.Close`.
- **El mod ya toca este archivo**: `event_accessibility.py` le aplica `observe_parent(…, 'royal_court_window',
  'aac_court_window_active')` para leer los eventos de corte. La hoja nueva debe componerse con esa adaptación, no sustituirla.

## Riesgo previo: ¿sigue vivo el mod dentro de la corte?

`meta_info` (emisor único, sonda AACZ1, foco de las hojas) solo se ve con `IsDefaultGUIMode`. La escena 3D podría cambiar el modo
de interfaz como Ver guerra. **No consta ninguna prueba** de que los eventos de corte se hayan leído dentro de la corte real.
Primer paso de la implementación: sonda que, con la corte abierta, emita algo verificable en `reader.jsonl`. Si el modo cambia,
marcar la hoja con `SheetSpec.gui_mode` (`main_tab_sheet.keep_meta_info`), como Ver guerra.

## Elementos de la pantalla (comunes a todas las pestañas)

Arriba a la izquierda (`top_left_info`, oculto en modo foto y mientras se coloca un artefacto):

1. **Nivel de grandeza** en grande: `CourtGrandeurData.GetCurrentLevel` («3»).
2. **Título**: `ROYAL_COURT_WINDOW_HEADER` = «Corte real de [título primario]» («Corte real de Alba»).
3. **Subtítulo**: `ROYAL_COURT_WINDOW_GRANDEUR_SUMMERY` = nombre del modificador del nivel («Nivel 3 de grandeza de la corte»).
   Tooltip del bloque: `court_grandeur_level_header_tooltip` (`COURT_GRANDEUR_CURRENT_LEVEL_TITLE` +
   `COURT_GRANDEUR_CURRENT_LEVEL_TOOLTIP`).
4. **Cuatro pestañas solo con icono** (`button_royal_court_tab`); el nombre está en el tooltip (`container_royal_court_tab_tooltip`):

| Pestaña | Atajo nativo | Nombre (tooltip) | Insignia | Párrafos del tooltip |
|---|---|---|---|---|
| Trono | Ctrl+1 (`tab_1`) | `ROYAL_COURT_TAB_THRONE` «Salón del Trono» | `GetNumberCourtEvents + GetNumPendingCourtEvents` | `ROYAL_COURT_STATUS_PENDING_EVENTS`, `ROYAL_COURT_STATUS_CURRENT_EVENTS` |
| Artefactos | Ctrl+2 (`tab_2`) | `ROYAL_COURT_TAB_COURT_ARTIFACTS` «Artefactos de la corte» | `LocalPlayerNewArtifacts.GetNumNewArtifactsOfCategory('court')` (el «4» rojo de la captura) | `ROYAL_COURT_STATUS_NEW_COURT_ARTIFACTS` |
| Grandeza | Ctrl+3 (`tab_3`), solo con el DLC | `ROYAL_COURT_TAB_COURT_GRANDEUR` «Grandeza de la corte» | sin número; marca si nivel < esperado | `ROYAL_COURT_STATUS_CGV_EXPECTATIONS` |
| Visuales | ninguno; visible con `ShouldShowCourtVisualsTab` | `ROYAL_COURT_TAB_COURT_VISUALS` «Elementos visuales de la corte» | — | — |

Arriba a la derecha: la barra de recursos (ya leída fuera de la corte) y la X de cerrar.

## Propuesta de lectura

Hoja del motor común (`sheet_engine`), raíz `RoyalCourtWindow`, pestañas nativas con `Tab(…, 'RoyalCourtWindow.IsActive…Tab', …)`.
Flechas recorren las filas en el orden de la pantalla (arriba-izquierda → escena → abajo-derecha); Intro activa; Mayús+V lee el
tooltip nativo; Escape es el nativo.

- **Al abrir** (Mayús+F2 hoy no anuncia nada): «Corte real de Alba, nivel 3 de grandeza de la corte. Salón del Trono».
- **Fila 1, encabezado** (común): «3. Corte real de Alba. Nivel 3 de grandeza de la corte». Mayús+V: tooltip del nivel.
- **Fila 2, pestañas** (común): «Salón del Trono, activa. Artefactos de la corte, 4. Grandeza de la corte. Elementos visuales de la
  corte». La insignia se dice como número tras el nombre; Grandeza dice «por debajo de lo esperado» cuando se marca. Mayús+V: los
  párrafos de tooltip de cada pestaña. Ctrl+1…3 nativos; **Ctrl+4 para Visuales** lo añadiría el mod (no hay atajo nativo).
- Al cambiar de pestaña se anuncia su nombre y su primera fila, como en las demás hojas.

### Ctrl+1, Salón del Trono

Lo que se ve (captura 1): la sala 3D con el gobernante en el trono y personajes; abajo a la derecha el botón grande «Celebrar
corte» y, encima, un botón redondo de modo foto.

3. **Situaciones de corte** (`CourtEventWindow.GetCourtEventItems`, iconos sobre los personajes): una fila por evento,
   «[tooltip del evento], quedan N días» (`CourtEventItem.GetTooltip`, `COURT_EVENT_DAYS_REMAINING`). Intro →
   `CourtEventWindow.OpenEvent(CourtEventItem.Self)`; el evento ya lo lee `event_accessibility` (`court_event`, `foldout=True`).
   Solo si hay alguno.
4. **Inspiraciones** (`flowcontainer_inspirations_list`, `InspirationsWindow`, visible con
   `HasPotentialOrSponsoredInspirations` y sin evento abierto): una fila por inspiración. Falta hacer el reconocimiento de su tipo;
   no salía en las capturas.
5. **«Celebrar corte»** (`button_hold_court`, decisión `hold_court_decision`, texto `Decision.GetTitleForPlayer`): Intro →
   `RoyalCourtWindow.OpenDecisionDetailView(GetDecisionWithKey('hold_court_decision'))`, que abre el detalle de decisión ya
   accesible (AACQ1). Desactivado si `Not(Decision.IsPossibleForPlayer)` o hay un evento de corte abierto: decir el motivo.
   Mayús+V: tooltip de la decisión. En la corte del señor la misma fila es **«Pedir audiencia»** (`button_petition_liege`,
   `petition_liege_decision`, con `SetPetitionerCharacter(GetPlayer)` y `show_decision_step_two`).

Fuera: **modo foto** (`ROYAL_COURT_SCREENSHOT_BUTTON_TT`, cámara y capturas, solo visual) y **personajes de la escena**: el juego
los muestra con tooltip («Rey Causantín II MacCináed de Alba / Eres tú / 25 años / Clic para ver / Clic secundario para
interactuar», captura 3) pero solo por ratón (`HoverRoyalCourt`/`ClickRoyalCourt` con coordenadas). `RoyalCourtWindow` no
expone ninguna lista de quién está en la sala; reconstruirla desde los puestos de la corte sería inventar.

### Ctrl+2, Artefactos de la corte

Lo que se ve (captura 2): la sala con **casillas** superpuestas en la escena (cuadrados con «+» cuando hay artefactos para
ellas; cuadrados oscuros cuando no) y abajo a la derecha dos botones: **«Todos tus artefactos 4»** y **«Derechos 0»**.

Casillas (`Inventory.GetSlots` del inventario del gobernante; solo si es el jugador):

- Nombre: `InventorySlot.GetName` (tipo: `GetSlotTypeString`; descripción: `GetDesc`).
- Estado: vacía con artefactos disponibles («+», `HasUnequippedArtifactsInSlotType`), vacía sin artefactos (oscura, desactivada:
  `ROYAL_COURT_SLOT_TOOLTIP_NO_ARTIFACTS`), u ocupada (`InventorySlot.GetArtifact`: nombre, durabilidad baja con su tooltip).
- Lectura propuesta por fila: «Tapiz: vacía, hay artefactos» / «Pedestal: vacía, ningún artefacto disponible» /
  «Trono: [artefacto], durabilidad baja». Mayús+V: `ROYAT_COURT_SLOT_TOOLTIP` (sí, con la errata del juego).
- Intro en casilla vacía → `RoyalCourtWindow.OnClickArtifactSlot(InventorySlot.Self)`: la casilla queda seleccionada y aparece la
  lista **«Artefactos [casilla]»** (`ROYAL_COURT_ARTIFACT_STORAGE_EQUIPABLE_HEADER`, `GetSortedArtifactForSelectedSlot`), donde
  Intro en un artefacto lo exhibe (`MOVE_COURT_ARTIFACT_TO_DISPLAY`/`REMOVE_COURT_ARTIFACT_FROM_DISPLAY`) y «Cerrar»
  (`deselect_slot`, Escape nativo) vuelve.
- **Casilla ocupada: por resolver.** Con nada seleccionado el juego no pone botón sobre ella (solo la escena 3D responde al
  clic). Antes de ofrecer Intro hay que comprobar qué hace el clic de escena sobre un artefacto exhibido; si no hay equivalente
  sin ratón, la fila solo informa y se gestiona desde «Todos tus artefactos».

Orden de filas: casillas en el orden del modelo (el juego las coloca por la escena con `GetCourtScenePositionForSlot`; no hay
orden visual explotable), después los dos botones:

- **«Todos tus artefactos, 4»** (`ARTIFACT_STORAGE` + `Inventory.GetNumOfArtifactInCategory('court')`, atajo nativo **Alt+A**):
  Intro despliega el almacén (`artifacts_tab = artifacts`): cabecera, invertir orden (`ToggleArtifactSortOrder`), ordenación
  (`GetArtifactSortOptions`) y la lista `GetSortedArtifacts`. Cada artefacto como la fila nativa (`widget_artifact_entry`):
  «Nuevo» si lo es, «Exhibido N de M» (`EQUIPPED_ARTIFACT`), rareza y tipo (`GetRarityAndSlotType`), nombre, categoría, años
  hasta deteriorarse, efectos (`ARTIFACT_EFFECT`, `ARTIFACT_FALLBACK_EFFECT`). Intro → `OnClickArtifact` (exhibir o almacenar;
  si exhibir exige elegir casilla, el juego entra en `IsPlacingArtifact` con «Haz clic en una casilla para poner allí el
  artefacto» y el botón «Cancelar»: entonces las filas de casillas pasan a ser destinos con
  `ROYAL_COURT_SLOT_TOOLTIP_DISPLAY_ARTIFACT`). Acciones de la fila: reforjar/reparar, destruir, detalles (`artifact_details`,
  sin lectura todavía). Vacío: `CHARACTER_HAS_NO_ARTIFACTS`.
- **«Derechos, 0»** (`INVENTORY_TAB_CLAIMS` + tamaño de `GetArtifactClaimsList.GetClaims`): Intro despliega
  «Derechos sobre artefacto» con su ordenación y la lista (dueño, casa con derecho inminente); acciones nativas recuperar
  robando, declarar guerra (ya accesible) y desafiar. Vacío: `CHARACTER_HAS_NO_CLAIMED_ARTIFACTS`.

La ficha de artefacto se reutilizará en el inventario de F1 (pendiente desde 0.5.1): conviene hacerla como módulo propio.

### Ctrl+3, Grandeza de la corte

Lo que se ve (captura 3), de arriba abajo:

6. **Barra de grandeza**: «Grandeza de la corte 25 (Valor de referencia 0)», la barra de 0 a 100 con los niveles 1…10 encima
   (el actual resaltado, el esperado marcado) y a la derecha «Puesto 11.º del mundo».
   - Lectura: «Grandeza de la corte 25, valor de referencia 0. Nivel 3 de 10; esperado: N. Puesto 11.º del mundo».
     Fuentes: `COURT_GRANDEUR_LABEL`, `CourtGrandeurData.GetCurrent`, `COURT_GRANDEUR_PROGRESS_TOOLTIP_BASELINE_SIMPLE`
     (`GetBase`), `GetCurrentLevel`, `GetMinimumExpectedLevel`, `ROYAL_COURT_WINDOW_WORLD_RANK`; con cambios sin aplicar, nueva
     referencia `CourtAmenitiesWindow.GetNewGrandeurBaseline`.
   - Mayús+V: `court_grandeur_progress_bar_tooltip`, desglose de la referencia (`GetBaseBreakdownTooltip`) y
     `GetWorldRankTooltip`.
   - **Niveles**: fila desplegable (Intro) con un subnivel por nivel (`CourtGrandeurWindow.GetLevels`, `ShouldShow`):
     «Nivel 4», «actual», «esperado», y Mayús+V con `court_grandeur_level_tooltip` (`GetModifierDescForLevel`).
7. **«Tipo de corte: Corte tribal»** (`COURT_TYPE_LEVEL_MODIFIER`, `CourtTypeWindow.GetActiveCourtTypeItem.GetNameNoTooltip`).
   Mayús+V: `TT_COURT_TYPE_BUTTON`. Intro → `CourtTypeWindow.ToggleShowHideCourtTypeWindow`, que muestra
   `change_court_type_window` (raíz propia en `window_court_types.gui`): «Cambiar tipo de corte», tipos para la ética
   (`GetCourtTypes`: nombre, actual, elegido, inválido con `CannotSelectTooltip`), descripción del elegido, aviso
   `CHANGE_COURT_TYPE_WARNING`, coste `CHANGE_COURT_TYPE_COST`, «Cancelar» y «Cambiar tipo de corte» (Intro y Alt+C nativos:
   **cederlos** o anunciarlos, chocan con las teclas de las hojas). Es un diálogo: `adapt_dialog`.
8. **«Idioma de la corte: goidélico»** (`COURT_LANGUAGE_LABEL`, `Character.GetCourtLanguage` → `CulturePillar.GetNameNoTooltip`).
   Mayús+V: `COURT_LANGUAGE_OPEN_VIEW_TOOLTIP`. Intro → `RoyalCourtWindow.CloseToLanguageWindow` + `ToggleGameViewData('language',
   …)`: cierra la corte y abre la vista de idioma, **que el mod aún no lee** (anunciarlo o dejarla para otra entrega).
9. **Comodidades cortesanas**, en el centro: «Comodidades cortesanas: 0.40 al mes» (`COURT_AMENITIES_LABEL`, `GetMonthlyCost`;
   con cambios, «Nuevo coste: …»). Mayús+V: `GetMonthlyCostBreakdown`.
10. **Cuatro comodidades**, en el orden de la imagen (izquierda-arriba, derecha-arriba, izquierda-abajo, derecha-abajo):
    moda (`court_fashion`), alojamientos (`court_lodging_standards`), comida (`court_food_quality`) y sirvientes
    (`court_servants`), cada una con `CourtAmenitiesWindow.GetCategory('…')`.
    - Lectura: «Moda anticuada, nivel 2 de 6» (`GetCurrentSettingName`, `GetCurrentSettingLevel + 1`, número de ajustes).
      Si está en espera: `IsCategoryOnCooldown`.
    - Intro despliega los ajustes (`AccessPossibleSettings`), como los círculos de la imagen: «Nivel 3: [nombre]», con «actual»
      o «elegido», desactivado con `GetSettingBlockerTooltip`; Intro → `CourtAmenitiesWindow.SelectSetting(…AccessSelf)`.
      Mayús+V: `court_amenity_setting_tooltip_contents`.
11. Solo con cambios (`HasChangedAnyAmenity`): aviso «Una vez aplicada, las comodidades modificadas estarán bloqueadas durante
    12 meses», **«Aplicar»** (`OpenApplySettingsConfirmation`, abre una confirmación del juego, que ya lee `game_dialog_sheet`;
    Mayús+V `AMENITIES_APPLY_TOOLTIP`) y **«Restablecer»** (`ResetSettings`).

Fuera: decoración de fondo e ilustraciones; los personajes de la escena, como en el trono.

### Visuales (Ctrl+4 propuesto)

Solo escenario y decoración de la sala (`CourtVisualsWindow`, `window_court_visuals.gui`). No hay captura. Propuesta: anunciar
la pestaña y su contenido mínimo, y dejar su reconocimiento para otra entrega.

## Notas para implementar

- Reconocimiento: `python -B tools/survey_window.py --game "<CK3>" window_royal_court.gui` (con `--game` y la ruta relativa a
  `game/gui`; `window_court_amenities.gui` y `window_court_events.gui` no tienen raíz y el script falla con ellos).
- Archivos: una hoja nueva (`royal_court_sheet.py`) registrada en `campaign_sheets.py`, con protocolo y prefijo propios (elegir
  uno libre; `AACRC1` ya es crear rito); la ficha de artefacto como módulo reutilizable; el diálogo de tipo de corte con
  `adapt_dialog`. Hashes y marcadores de los archivos adaptados en `build_mod.py`.
- Los ciclos corren al crear el widget aunque no se vea: cada estado que escriba variables comprueba su condición dentro de las
  sentencias. Objetos que pueden ser nulos (`InventorySlot.GetArtifact`, `GetSelectedArtifact`, `GetPetitionCharacter`): no
  leerlos sin guarda (`domicile_guard.guarded`).
- Los tres contextos que piden datos de la grandeza dentro de la vista (`GetCourtGrandeurWindow`, `AccessCourtAmenitiesWindow`,
  `GetCharacter`) son los de `widget_court_grandeur_view`; leerlos desde la raíz con esos getters.

## Preguntas abiertas para el jugador

1. ¿Ctrl+4 para Visuales, o se omite la pestaña?
2. Casillas ocupadas: si no hay forma sin ratón de seleccionarlas, ¿basta con gestionarlas desde «Todos tus artefactos»?
3. ¿La vista de idioma entra en esta entrega o se anuncia como pendiente?

## Orden de trabajo sugerido

1. Sonda de modo de interfaz con la corte abierta (riesgo anterior).
2. Encabezado, pestañas y Salón del Trono (eventos, Celebrar corte o Pedir audiencia).
3. Grandeza (barra, niveles, comodidades, aplicar), tipo de corte e idioma.
4. Artefactos (casillas, almacén, derechos y ficha de artefacto).
5. Visuales.
