# Evaluación: menú de interacciones y barra lateral (Q) — 12 de octubre de 2026

Estado: **investigado**, sin código. Base: CK3 1.20.0.3 (`.gui`, definiciones de
interacciones, `shortcuts.shortcuts`, localización española), los commits de
0.3.4 a 0.3.7 y la wiki (ck3.paradoxwikis.com/Interactions: confirma que las
interacciones se abren con el clic secundario sobre un retrato y que van por
categorías, pero no describe el menú ni la barra lateral; lo técnico sale de los
archivos del juego).

> **Actualización (14 de octubre de 2026):** esta evaluación es anterior a 0.3.8.
> Lo que aquí figura como pendiente ya está hecho: el menú de interacciones y la
> barra lateral (0.3.8), memorias (0.3.9), **declarar guerra** y Ver guerra /
> Ofrecer paz (0.4.1, docs/guerra-0.4.1.md) y **llamar a la guerra e intervenir en
> una guerra** (0.4.2, docs/llamar-intervenir-guerra-0.4.2.md). El estado vigente de
> las ventanas pendientes está en docs/ventanas-sin-accesibilidad-2026-10-12.md.

## Punto de partida

0.3.7 ya lee la **ventana** de una interacción (genérica, AACB1) y el matrimonio
(AACH1), pero solo se llega a ellas desde una pista. Falta la puerta: el **menú de
interacciones** de un personaje (enviar propuesta de matrimonio, influir, declarar
guerra…).

«Ver memoria» **no es una interacción**: es el botón `open_memories` de la
cabecera de F1 (`window_character.gui:158`, `ToggleGameViewData('memories',
Character.GetID)`), que abre `window_memories.gui` («Memorias de …»): lista
`MemoriesWindow.GetFilteredMemories` con fecha (`CharacterMemory.GetCreationDate`)
y descripción (`MEMORIES_WINDOW_ENTRY`), orden (`ToggleListOrder`), fijar
(`TogglePinned`) y «no tiene recuerdos» (`CHARACTER_HAS_NO_MEMORIES`). Hoja
sencilla, aparte.

## Decisiones del jugador (12 de octubre de 2026)

1. El menú de interacciones se abre con la **tecla Aplicaciones y con Mayús+Intro**
   sobre un personaje.
2. **Ctrl+Mayús+Q enfoca la barra lateral**; si está oculta, primero la muestra y
   luego la enfoca. (Primero se eligió Mayús+Q; al ver que es un modo de mapa del
   juego, y Ctrl+Q y Alt+Q también, el jugador eligió Ctrl+Mayús+Q, libre.)
3. **Fidelidad al juego** en los textos: «Jugadores fijados» se lee tal cual,
   aunque el grupo contiene personajes fijados (traducción del juego para
   `OUTLINER_PINNED_CHARACTERS`).
4. **La vista de títeres entra ya** en el menú de interacciones.

## 1. Menú de interacciones

### El juego

- Ventana `character_interaction_menu_window` (`interaction_menu_window.gui`),
  contexto `CharacterInteractionMenuWindow`, vista `character_interaction_menu`,
  capa `top`, posición calculada por código junto al retrato.
- Apertura: clic secundario en cualquier retrato →
  `DefaultOnCharacterRightClick(Character.GetID)` (función global). Variante
  filtrada: `ToggleFilteredCharacterInteractionMenu(Character.Self, '<filtro>')`
  (prisión de F5, Fe, Consejo celestial, administración…). Comprobación:
  `IsInteractionMenuOpenForCharacter(id)`.
- Cabecera (`character_info`, contexto `GetCharacter`): nombre
  (`GetNameNoTooltip`) o «Eres tú» (`FRAME_RELATION_ME`); botones Fijar
  (`ToggleCharacterPinned`), Personalizar retrato, Renombrar (scripted GUI
  `rename_character_after_birth`) e Ir a su ubicación (`PanCameraTo`).
- «Fuera del alcance diplomático» (`OutsideDiplomaticRange`, tooltip
  `OUT_OF_DIPLOMACY_RANGE_TOOLTIP`); descripción del filtro (`IsFiltered`,
  `GetFilterDescription`).
- Lista de dos niveles: categorías (`GetCategoryItems`, `InteractionCategoryItem`:
  `GetName`, `IsVisible`, `GetInteractions`, `HasMoreInteractions`,
  `ShowMoreInteractions`) → interacciones (`InteractionItem`). Categorías del
  juego: favoritas, diplomacia, amistosas, LAAMP, religión, hostiles, vasallos,
  sucesión, diarquía, prisión, sin categoría (más las de depuración).
- `InteractionItem`: `GetName` (con marcas, p. ej. «Influencia #weak
  (conjura)#!»), `IsValid` (desactivada), `GetTooltip` (requisitos, aceptación),
  `IsPotentialAccept` (si no, cruz: «no aceptará»), `GetSchemeType` +
  `HasPreviewSchemeOdds`/`GetPreviewSchemeOdds` (conjura personal, política u
  hostil y probabilidad), `HasWarningIcon`/`GetWarningTooltipDesc`,
  `ShouldUseExtraIcon`/`GetExtraIcon`/`GetExtraIconText`, `IsHighlighted`,
  `IsFavorite`/`ToggleFavorite`, `IsMore` (fila «Más…»), `IsMarriageSetting`
  (casilla «Se le permite casarse»: `GetCheckboxFrame`, `CheckboxEnabled`,
  `GetCheckboxTooltip`, `OnClickCheckbox`), `OnClick`.
- «Más interacciones»: contenedor aparte (`AreMoreInteractionsVisisble`,
  `GetMoreInteractions`), con las mismas filas.
- **Vista de títeres** (1.20): pestañas `GetAvailablePuppets`
  (`PuppetInteractionsFilter.GetPuppetType`, `GetPuppet`), selección
  `SelectPuppet(tipo)`, estado `IsPuppetViewActive`/`GetSelectedPuppetType`,
  recuento `GetAvailableActionsForPuppetType(tipo)`, tooltip
  `puppet_interaction_filter_tt`; cabecera `puppet_info` («Interactuar como …»,
  `puppet_interact_as_title`, contexto `GetCurrentPuppetCharacter`) con cierre
  `ClearPuppetFilter`. Las interacciones de títere se marcan con
  `InteractionItem.IsPuppetInteraction`.
- Cierre: botón oculto con `close_window` (Escape) → `CharacterInteractionMenuWindow.Close`.

### Qué abre `OnClick`

De ~558 interacciones, **solo una** declara `needs_confirmation`
(`00_tributary_interactions.txt:79`): podría ejecutarse sin ventana. Todas las
demás abren una ventana, así que **Intro sobre una interacción abre, no envía**, y
el envío sigue siendo Ctrl+Intro en la ventana. La tributaria hay que
identificarla y tratarla aparte (anunciar o pasar a Ctrl+Intro).

Ventanas de destino:

- Genérica (`character_interaction_confirmation_window`, **ya leída**): la gran
  mayoría, incluida **Influir** (`sway_interaction`, «Influencia (conjura)»).
- Matrimonio (`marriage`, **ya leído**).
- Propias, **sin lectura**: `modify_vassal_contract` (8), `call_ally` (6),
  `interfere_in_war` (6), `revoke_title` (3), `transfer_vassal` (3), `blackmail`,
  `concubine_list`, `council_task_interaction`, `court_task_interaction`,
  `create_claimant_faction_against`, `grant_titles`, `offer_peace` (2 cada una),
  **`declare_war`** (1) y `migration` (1). Se anuncian como «lectura pendiente» y
  la hoja cede, como hoy. (Actualización: `declare_war` y `offer_peace` se leen
  desde 0.4.1; `call_ally` e `interfere_in_war`, desde 0.4.2.)
- **Declarar guerra** (`interaction_declare_war.gui`, `DeclareWarInteractionWindow`):
  fuerzas y oro comparados, posible intervención del señor superior, casus belli
  (`GetCasusBelliItems`, `CasusBelliItem.OnClick`), títulos objetivo
  (`GetTitleItems`), pestañas de efectos (victoria, paz blanca, derrota). Entrega
  propia.

### Propuesta

- **Apertura** con Aplicaciones y Mayús+Intro desde F1 (el personaje mostrado) y
  desde cualquier fila de personaje de las hojas (`character_list`, Consejo,
  Corte, facciones, situaciones, barra lateral). Llama a
  `DefaultOnCharacterRightClick(Character.GetID)`, lo mismo que el clic
  secundario.
- **Hoja nueva en la capa `dialog`** (encima de F1), con latido y `_show`/`_hide`
  como la interacción de 0.3.7:
  1. Cabecera: «Interacciones con Bjorn» o «Eres tú»; «Fuera del alcance
     diplomático»; descripción del filtro.
  2. Títeres (si hay): una fila por tipo, «Interactuar como …, N acciones»;
     Intro selecciona (`SelectPuppet`) y el cursor va a la lista; con la vista
     activa, «Interactuar como …: Intro vuelve» (`ClearPuppetFilter`).
  3. Categorías plegables (como F8 y Situaciones) y una fila por interacción:
     «Declarar guerra», «Influencia (conjura), probabilidad alta», «Pedir
     alianza, no aceptará», «…, no disponible». Mayús+V: `GetTooltip` (motivo,
     aceptación) y el aviso.
  4. Intro: `OnClick`. El menú se cierra y toma el foco la ventana abierta (o se
     anuncia «lectura pendiente»).
  5. «Más…»: Intro despliega.
  6. Casilla «Se le permite casarse»: Intro alterna.
  7. Acciones de cabecera: Fijar/Dejar de fijar (alimenta la barra lateral), Ir a
     su ubicación, Renombrar. Favorita: tecla por decidir sobre la fila.
  8. Escape cierra y vuelve a la hoja de origen y al mismo elemento.

### Riesgos e incógnitas

- **Tecla Aplicaciones:** `shortcuts.shortcuts` no define ningún nombre para ella
  (sí `shift+return`). Hay que probar si el motor acepta un nombre como `apps`,
  `application` o `menu`; si no, Mayús+Intro queda como única tecla dentro del
  juego y Aplicaciones solo sería posible desde la compañera (su gancho de
  teclado), lo que exige otra decisión porque hoy la compañera no envía teclas
  al juego.
- **Mayús+Intro** no tiene uso nativo ni del mod (solo existe el nombre genérico
  `_shift_return`). Comprobar que la auditoría de atajos no lo choque con Intro y
  Ctrl+Intro de las hojas (`IsShiftDown`).
- Clase de ventana que activa el menú: **desconocida**; sonda AACZ1 antes de
  registrar la hoja.
- El volcado de `runtime/probe/logs/data_types` (23 de septiembre) es anterior a
  1.20 y no tiene las funciones de títeres; **el de
  `runtime/api-1.20.0.3-research/logs/data_types` (3 de octubre) sí**: usar ese.
- Comprobar que `DefaultOnCharacterRightClick` abre el menú (y no otra acción
  según la configuración) y que `OnClick` sobre «Más…» despliega.

## 2. Barra lateral (outliner)

### El juego

- `hud_outliner.gui`, raíz `outliner_window` (capa `windows_layer`), contexto
  `Outliner`, vista `outliner`. Botón `outliner_button` en `hud.gui:288`
  (`ToggleGameView('outliner')`, atajo `outliner = "q"`, texto «Mostrar/ocultar
  la barra lateral»).
- **Visible por defecto**; se oculta con cualquier ventana derecha
  (`Not(IsRightWindowOpen)`, es decir, F2…F8), con el menú de pausa, la barbería
  y fuera del modo GUI por defecto. Variable de script `hide_ui_outliner`.
- Grupos plegables (`Outliner.ToggleCategory`/`IsCategoryShown`, recuento
  `GetCategoryItemsCount`; el estado lo guarda el juego):

| Grupo (texto del juego) | Contenido | Clic del juego |
|---|---|---|
| «Jugadores fijados» (`pinned_character`) | «Nombre, edad», opinión, en guerra, relación, fuerza militar; Dejar de fijar | `DefaultOnCharacterClick` → F1 |
| «Jugadores» (`players`, solo multijugador) | nombre y estado de conexión | F1 |
| «Ejércitos» (`unit`) | nombre, soldados actuales/máximos, comandante, estado (`GetStatusDescription`), aviso (`GetOutlinerWarning`) | `SelectAndPanUnit`; secundario `PanToUnit` |
| «Posesiones de dominios» (`holding`) | provincia, construcción, impuestos, levas, fertilidad o rebaño, asedio, saqueo | `OutlinerHoldingItem.OnClick` |
| Residencia (`domicile`, nómadas/administración) | nivel, balance de oro, influencia, prestigio y piedad, construcción | ventana de la residencia |
| «Posesiones fijadas» (`pinned_holdings`) | como posesiones | idem |
| «Títulos fijados» (`pinned_titles`) | título y titular | `DefaultOnCoatOfArmsClick` → ventana del título |

- Vacíos: «Ninguno fijado», «Ninguno reclutado».
- Teclas nativas mientras se ve: **Ctrl+1…5** pliegan los grupos
  (fijados, ejércitos, posesiones, posesiones fijadas, títulos fijados) y
  **Alt+N** selecciona el ejército N (`SubTabShortcut`).

### Propuesta

- **Ctrl+Mayús+Q**: si la barra está oculta, `ToggleGameView('outliner')` y después el
  foco; si está visible, el foco directamente. Q conserva su función nativa
  (mostrar/ocultar), anunciada.
- Hoja con el motor actual: grupos con total («Ejércitos, 3») que Intro pliega
  con el `ToggleCategory` nativo; filas legibles y Mayús+V con el detalle; Intro
  hace lo que el clic del juego (personaje → F1, título → su ventana, ejército →
  «Ejército seleccionado; ventana del ejército: lectura pendiente», posesión →
  lectura pendiente); «Dejar de fijar» como acción de fila; Mayús+Intro o
  Aplicaciones sobre un personaje abre su menú de interacciones.
- La hoja se cierra o cede al abrirse F2…F8, que ocultan la barra.

### Riesgos e incógnitas

- **Mayús+Q ya es del juego**: `map_mode_9 = "shift+Q"` (mapa de **ducados de
  iure**), usado en `hud.gui:6106`, `mapmodes.gui:291` y `:1128` y
  `window_ledger.gui:96`. Para usarla hay que ceder esos receptores con
  `enabled`, y el jugador pierde ese modo de mapa por teclado (los modos de mapa
  aún no se leen). **Descartada**: el jugador eligió Ctrl+Mayús+Q.
  Alternativas evaluadas: **Ctrl+Q** es `map_mode_5` (mapa de gobiernos,
  `hud.gui:6151`, `mapmodes.gui:792`); **Alt+Q** es `pin` (fijar o dejar de fijar
  el personaje, condado o título mostrado: `shared/buttons.gui:1237`,
  `window_title.gui:312`, `window_county_view.gui:1127`), útil para la propia
  barra lateral y que conviene conservar y anunciar. Libres en el juego y en el
  mod: Ctrl+Mayús+Q, Alt+Mayús+Q y Ctrl+Alt+Q (esta última equivale a AltGr+Q en
  teclados españoles; no recomendada).
- Conflicto probable Ctrl+1…4 entre la barra y las pestañas de F1 (izquierda; no
  oculta la barra): comprobar en el registro qué receptor gana y, si hace falta,
  ceder los de la barra con `enabled` mientras F1 tenga el foco.
- Cómo se instancia `outliner_window` (raíz por nombre desde C++, como las de
  `hud.gui`) y su lado frente a F1 y las Pistas: sonda AACZ1.

## Orden propuesto

1. Sonda: clases de ventana del menú y de la barra, nombre de la tecla
   Aplicaciones, `DefaultOnCharacterRightClick`, Ctrl+Mayús+Q
   ([sonda-interacciones-0.3.8.md](sonda-interacciones-0.3.8.md)).
2. **0.3.8**: menú de interacciones (con títeres) y barra lateral.
3. **0.3.9**: declarar guerra y memorias.
4. Después: el resto de ventanas propias de interacción.

Hecho: el menú y la barra en 0.3.8, memorias en 0.3.9, declarar guerra en 0.4.1, llamar a la guerra e intervenir en 0.4.2.
