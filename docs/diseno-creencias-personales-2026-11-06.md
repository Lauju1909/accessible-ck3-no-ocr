# Diseño de Creencias personales (Ctrl+Alt+R): dogmas personales — 6 de noviembre de 2026

Pedido del jugador (6 de noviembre de 2026, una captura): investigar cómo hacer accesible la vista de dogmas, el diseño y el acceso a lo que
expone el juego. El orden debe ser el de la imagen y el texto, incluidos los tooltips, lo más fiel posible a lo que se ve. **Este documento
es solo el diseño** (implementado en 0.7.2: [creencias-personales-0.7.2.md](creencias-personales-0.7.2.md)). Se investigaron `window_personal_beliefs.gui` (1131 líneas), los tipos que usa (`shared/cooltip.gui`,
`shared/lists.gui`, `shared/progressbars.gui`, `window_faith.gui`, `hud.gui`), la localización española
(`gui/personal_beliefs_window_l_spanish.yml`, `faith_view_l_spanish.yml`), el volcado `runtime/api-1.20.0.3-research` y las hojas de fe,
cultura y crear rito. No hay nada implementado ni comprobado en el juego.

La captura: Uí Maine, insularismo (rito separado de la fe calcedonia), un dogma personal de dos (Aislamiento pastoral), realización
espiritual 100 («En gracia») y la pestaña Dogmas ordenada por nombre, con «Dogmas conocidos» desplegado (Adaptabilidad +62, Aislamiento
pastoral +25, Aniconismo…).

## Cómo la abre el juego

- **Ctrl+Alt+R**: atajo nativo `hud_personal_beliefs` (`shortcuts.shortcuts:53`) en un botón invisible de `hud.gui:3859`,
  `onclick = ToggleGameViewData('personal_beliefs_window', GetPlayer.Self)`. Hoy funciona y abre la ventana sin lectura.
- El botón redondo del HUD (`hud.gui:3814`) solo se ve con la ventana abierta, al pasar el ratón o durante unos segundos tras un cambio
  de realización espiritual (`spiritual_fulfillment_changed`). Su tooltip (`hud_personal_beliefs_tooltip_container`) dice el nivel
  y su posición («En gracia N/M»), «Realización espiritual: 100/100» y «Haz clic para ver tus dogmas personales».
- En la ventana de la fe, `button_personal_beliefs` (`window_faith.gui:906`, mismo `onclick`). La hoja de fe todavía no lo lee.
- Raíz `window_personal_beliefs` (contexto `PersonalBeliefsWindow`; `Rite` = `PersonalBeliefsWindow.GetRite`, `Faith` = `Rite.GetFaith`),
  `_show`/`_hide` propios, `Window_Size_MainTab` (1110×910, en la posición de las pestañas principales). Al crearse, `default_tab` activa
  `tab_tenets`. La X de la cabecera llama a `PersonalBeliefsWindow.Close`.
- **El mod ya toca este archivo**: es una salida de la capa de eventos (`event_contract.json`), que deshabilita tres botones durante un
  evento. La hoja nueva se compone sobre esa adaptación, como la de fe.

**Propuesta de acceso**: Ctrl+Alt+R sigue siendo el nativo (la hoja toma el foco con los `_show`/`_hide` de la raíz, venga de donde
venga). Además, Intro sobre la fila de realización espiritual de la hoja de fe y una fila «Creencias personales. Intro: abrir» en su
categoría Rito (el botón de `window_faith.gui:906`).

## Estructura de la ventana (en el orden de la imagen)

Lado izquierdo, de arriba abajo:

1. **Rito y fe**: icono del rito (tooltip `rite_tooltip`), «Sigues el insularismo» (`PERSONAL_BELIEFS_VIEW_FOLLOWING`) y «Parte de la fe
   calcedonia» (`PERSONAL_BELIEFS_VIEW_PARENT_FAITH`).
2. **Cabecera de casillas**: «Tus dogmas personales» y, a la derecha, «(1/2)» (`PersonalBeliefsWindow.GetPersonalTenetsTitle`, tooltip
   `Character.GetPersonalTenetSlotsBreakdown`: «Casillas de dogmas personales: Base: …»).
3. **Casillas** (`PersonalBeliefsWindow.GetPersonalTenets`, tipo `hbox_personal_tenet_slot`). Cada una es:
   - **ocupada**: estandarte (icono de popularidad arriba a la derecha y la realización espiritual abajo), nombre, descripción corta
     (`TenetType.GetPersonalTenetDescriptionShort(Character.Self)`, las viñetas de la imagen) y dos botones de icono: **X** (quitar,
     `RemovePersonalTenet`) y **cambiar** (`StartSwapPersonalTenet`). Ambos están deshabilitados durante la espera
     (`Character.IsPersonalTenetChangeOnCooldown`). El tooltip de la casilla es `personal_tenet_tooltip`.
   - **vacía**: botón «Adoptar Dogma personal» (`StartAddPersonalTenet`, tooltip «Adopta un nuevo dogma personal. Haz clic para ver
     dogmas»).
4. **Realización espiritual**: «Realización espiritual: 100» y «Eres: En gracia» (tooltip `fulfillment_tooltip`: nombre del nivel y sus
   efectos), y la barra con siete marcas (−95, −65, −30, 0, 30, 65, 95; cada marca con el tooltip de su nivel).

Lado derecho:

5. **Pestañas** «Dogmas» y «Doctrinas» (`button_tab` con los atajos nativos `tab_1`/`tab_2` = **Ctrl+1/Ctrl+2**). Se ocultan en el modo
   de selección.
6. **Pestaña Dogmas**: «Ordenar por: Nombre» (desplegable) y el botón de invertir el orden (tooltip «Orden: ascendente. Haz clic para
   cambiar»). Debajo, grupos plegables (`GetTenetGroupItems`: «Dogmas conocidos», «Dogmas conocidos por ti», «Dogmas desconocidos»,
   «permitidos», «prohibidos»…) y cada dogma con estandarte, nombre y descripción corta. El tooltip es `personal_tenet_tooltip`.
7. **Pestaña Doctrinas**: cabecera «Doctrinas del insularismo» | «Tu conocimiento religioso». Debajo, categorías plegables (primero las
   `main`/`special`, después las demás) y cada grupo con sus doctrinas y su estado: «Doctrina principal», «Doctrina de rito», «Conocida» o
   «No conocida». El tooltip es `doctrine_type_tooltip`.

**Modo de selección** (`IsAddingPersonalTenet` o `IsSwappingPersonalTenet`): las pestañas se sustituyen por la cabecera «Elige un dogma
personal que adoptar» o «Elige un dogma personal para sustituir el aislamiento pastoral», con un botón cancelar (`StopPickingTenet`).
La lista solo muestra los grupos con `TenetGroupItem.CanPick` y cada dogma pasa a ser un botón (`SelectNewPersonalTenet`), habilitado con
`And(Not(TenetItem.IsPersonalTenet), Character.CanPickAsPersonalTenet(TenetType.Self))`. El tooltip añade un pie: «Haz clic para
adoptar», «Haz clic para intercambiar», «Ya practicas este dogma central» o el motivo de `GetCannotPickAsPersonalTenetReason`. En el modo
cambio, la casilla que se sustituye brilla y su botón cambiar pasa a ser «dejar de seleccionar», **con `shortcut = close_window`**: Escape
cancela la selección en vez de cerrar la ventana.

## Diseño de la hoja

Hoja nueva `personal_beliefs` (`tools/personal_beliefs_sheet.py`, protocolo propuesto **`AACPB1`**, prefijo **`aac_pb_`**, libres), capa
`dialog`, abierta por `_show`/`_hide` (`main_tab_sheet.adapt_dialog`), con `section_edges=True` (Ctrl+Inicio/Ctrl+Fin). Categorías con Re
Pág/Av Pág en el orden de la imagen: primero el lado izquierdo y después la pestaña activa. Arriba/Abajo recorren las filas, Mayús+V lee
el tooltip del juego, Intro ejecuta lo reversible e Intro sobre un grupo lo pliega (`NestedRows` con `toggle`, como las doctrinas de la
fe).

| # | Categoría | Filas (texto que se oye) | Mayús+V (tooltip del juego) | Intro / Ctrl+Intro |
|---|---|---|---|---|
| 1 | **Creencias personales** (título de la ventana) | «Sigues el insularismo»; «Parte de la fe calcedonia» | El tooltip del rito: nombre, «Rito de fe calcedonia» o «Rito principal de fe…», «Tu rito», divergencia, descripción, «Cabeza del rito: …» o «nadie»; de la fe, su nombre y familia | — |
| 2 | **Tus dogmas personales (1/2)** | Cabecera «Tus dogmas personales (1/2)»; por casilla ocupada: «Aislamiento pastoral. Realización espiritual +25. Popular» y las viñetas de su descripción corta; debajo, «Rechazar dogma personal» y «Cambiar dogma personal» (con «no disponible» durante la espera); por casilla vacía: «Adoptar Dogma personal» | Cabecera: desglose de casillas. Casilla: `personal_tenet_tooltip` completo. Rechazar: «Cambio de realización espiritual: −25. Haz clic para rechazar Aislamiento pastoral» y, en espera, «Puedes cambiar tus dogmas personales de nuevo en …». Cambiar: «Realización espiritual actual: +25…». Adoptar: «Adopta un nuevo dogma personal. Haz clic para ver dogmas» | Adoptar y Cambiar: Intro (entra en el modo de selección, reversible). Rechazar: **Ctrl+Intro** (decisión del jugador) |
| 3 | **Realización espiritual** | «Realización espiritual: 100»; «Eres: En gracia»; una fila por marca de la barra, de izquierda a derecha: «−95, <nombre del nivel>»… «95, <nombre del nivel>», con «actual» en la activa (los nombres de los siete niveles no se han visto todavía) | «Eres»: nombre del nivel y `GetSpiritualFulfillmentLevelEffects`. Cada marca: el tooltip de su nivel | — |
| 4 | **Dogmas** (pestaña; en el modo de selección, la cabecera de selección) | «Ordenar por: Nombre»; «Invertir orden»; grupos plegables («Dogmas conocidos, 12»); cada dogma: «Adaptabilidad. Realización espiritual +62. Popular» y su descripción corta. En el modo de selección, primero «Elige un dogma personal que adoptar» y «Dejar de seleccionar», y cada dogma añade «no disponible» si el botón está deshabilitado | Dogma: `personal_tenet_tooltip` (en el modo de selección, con su pie). Invertir: «Orden: ascendente. Haz clic para cambiar» | Grupo: plegar. Invertir: `RevertSortOrder`. Dogma en el modo de selección: elegir con **Ctrl+Intro** (decisión del jugador). Dejar de seleccionar: Intro |
| 5 | **Doctrinas** (pestaña) | «Doctrinas del insularismo. Tu conocimiento religioso»; categorías plegables; «Grupo: doctrina, Doctrina principal» (o «de rito», «Conocida», «No conocida») | `doctrine_type_tooltip`: nombre descriptivo, glosario histórico, efectos y descripción | Categoría: plegar |

Notas del diseño:

- **Pestañas sincronizadas** (lección de la fe, donde Ctrl+1…3 nativos cambian la pantalla sin que la hoja se entere): Dogmas y Doctrinas
  son `Tab` del motor ligados a `PersonalBeliefsWindow.IsActiveTab('tab_tenets'|'tab_doctrines')`. Al entrar en una categoría con Re
  Pág/Av Pág, la hoja llama a `SetActiveTab`, para que lo que se oye coincida con la pantalla. Ctrl+1/Ctrl+2 nativos siguen
  funcionando y la hoja anuncia la pestaña nueva.
- **Ordenar por**: `TenetSortController.OnOrderBySelectionChanged` es el evento del desplegable y no recibe índice, así que no hay función
  de datos que elija una opción. Como en Mi señorío (`realm_subjects.py`), la fila dice el criterio activo
  (`TenetSortOption.GetName` del índice seleccionado) y no lo cambia. «Invertir orden» sí funciona (`RevertSortOrder`).
- **Estandarte**: la imagen solo muestra iconos y un número. La fila los dice con palabras: la realización espiritual
  (`TenetItem.GetSpiritualFulfillmentCurrent`, «+62») y el nivel de popularidad (Muy popular, Popular, Neutral o Impopular, el texto de
  su tooltip `FAITH_TENET_ITEM_POPULARITY_TT`).
- **Al volver del modo de selección**, ya sea porque se eligió, se canceló o se pulsó Escape, el cursor vuelve a la casilla y la hoja
  relee la categoría 2. Elegir se anuncia con el `said` de la acción («Adoptado: Adaptabilidad»), pero solo si el cambio se observa.

## Textos: claves → composición

Ninguna clave con `[Funciones]` pasa por `Localize`, porque pierde el contexto (lecciones de 0.6.22, 0.6.17 y 0.6). Se montan con sus
getters y los literales de la clave. Solo las claves sin funciones pueden ir con `Localize` (`PERSONAL_BELIEFS_VIEW_TITLE`,
`PERSONAL_BELIEFS_VIEW_TAB_*`, `doctrine_status_*`, `tenet_popularity_tier_*`, `game_concept_*`, `SORT_BY`).

| Clave | Composición |
|---|---|
| `PERSONAL_BELIEFS_VIEW_FOLLOWING` | `'Sigues el '` + `Rite.GetNameNoTooltip` |
| `PERSONAL_BELIEFS_VIEW_PARENT_FAITH` | `'Parte de la fe '` + `Rite.GetFaith.GetAdjectiveNoTooltip` |
| `PERSONAL_BELIEFS_PERSONAL_TENETS_HEADING` + título | `'Tus dogmas personales '` + `PersonalBeliefsWindow.GetPersonalTenetsTitle` |
| `PERSONAL_TENET_BANNER_FULFILLMENT` | `'Realización espiritual '` + `TenetItem.GetSpiritualFulfillmentCurrent` |
| `PERSONAL_BELIEFS_VIEW_TENETS_REMOVE_TT` | literales + `TenetItem.GetSpiritualFulfillmentOnLoss` + `TenetType.GetNameNoTooltip(Character.GetRite)` + cola de espera |
| `PERSONAL_BELIEFS_VIEW_TENETS_SWAP_TT` | literales + `TenetItem.GetSpiritualFulfillmentCurrent` + nombre + cola de espera |
| `PERSONAL_BELIEFS_VIEW_TENETS_CHANGE_COOLDOWN` | solo con `IsPersonalTenetChangeOnCooldown`: `'Puedes cambiar tus dogmas personales de nuevo en '` + `Character.GetPersonalTenetChangeCooldownEnd.GetTimeToDate` |
| `PERSONAL_BELIEFS_VIEW_TENETS_BROWSE_ADD_FOOTER` / `…SWAP_FOOTER` | `Select_CString` de «Haz clic para adoptar» o «intercambiar», «Ya practicas este dogma central» y `Character.GetCannotPickAsPersonalTenetReason(TenetType.Self)` |
| `PERSONAL_BELIEFS_VIEW_PICKING_HEADER_SWAP` | `'Elige un dogma personal para sustituir el '` + `GetTenetBeingSwapped.GetNameNoTooltip(GetPlayer.GetRite)` (solo en un contexto `lazy` con `IsSwappingPersonalTenet`) |
| `PERSONAL_BELIEFS_VIEW_FULFILLMENT_METER_VALUE` | `'Realización espiritual: '` + `whole(PersonalBeliefsWindow.GetCurrentSpiritualFulfillment)` |
| `PERSONAL_BELIEFS_VIEW_FULFILLMENT_METER_LEVEL` | `'Eres: '` + `Character.GetSpiritualFulfillmentLevel.GetName` |
| `PERSONAL_BELIEFS_VIEW_FULFILLMENT_METER_MARKER` | `GetSpiritualFulfillmentLevelByIndex(ComplexBarItem.GetIndex).GetThreshold` y `.GetName`; activa con `IsSpiritualFulfillmentLevelIndexActive` |
| `PERSONAL_TENET_COOLTIP_*` (tooltip) | `TenetType.GetBaseNameNoTooltip`, `GetHistoricalGlossary(Rite.Self)`, «Dogma personal», popularidad (`FAITH_TENET_ITEM_POPULARITY_SHORT`, solo con la condición del juego), `TenetType.GetTenetStatus(Rite.Self)`, `GetPersonalTenetDescription(Character.Self)`, «Efectos como dogma de rito», `TenetType.GetDescription(Rite.Self)` |
| `FAITH_TENET_ITEM_POPULARITY_SHORT` | `'Popularidad del dogma: '` + nivel (`TenetPopularityIsVeryPopular/IsPopular/IsNeutral/IsUnpopular(TenetType, Faith)`) + `Faith.GetTenetPopularityScore(TenetType.Self)` |
| `TENET_SORT_ORDER` | `'Orden: '` + `Select_CString(TenetSortController.GetSortOrder, 'ascendente', 'descendente')` + «Haz clic para cambiar» |
| `FAITH_VIEW_SUB_WINDOW_DOCTRINES_HEADER` / `FAITH_VIEW_YOUR_KNOWLEDGE` | `'Doctrinas del '` + `Rite.GetNameNoTooltip` en minúscula, como `\|l`; `'Tu conocimiento religioso'` |
| estado de doctrina | `doctrine_status_rite_mainline/rite/mainline` según `Rite.HasDoctrine` y `Rite.GetFaith.GetMainRite.HasDoctrine`; si no, `GetPlayer.KnowsDoctrine` → «Conocida» o «No conocida» |

**Pendiente de comprobar en el juego**: el texto exacto de `GetPersonalTenetsTitle` (la imagen muestra «(1/2)»), la forma de
`GetTimeToDate` y si `GetSpiritualFulfillmentCurrent` ya trae el signo «+».

**Compañera**: las descripciones cortas llevan iconos de habilidad, oro y desarrollo (`collection_model.DESCRIPTION_ICONS`; hay que
revisar que estén todos). `@tenet_popularity:N!` debe ir en silencio, porque el nivel ya se dice con palabras. `@divergence_icon!` y
`@warning_icon!` ya tienen nombre.

## Riesgos de cierre del juego (lecciones de 0.4.1, 0.5.2 y 0.6)

- **Casilla vacía**: con `TenetItem.IsEmpty`, `TenetType` es nulo. El nombre, la descripción, el estandarte, los tooltips y los dos botones
  van en variantes `lazy` de la casilla ocupada. «Adoptar Dogma personal» va en la variante vacía. Nunca se elige entre los dos con un
  `Select_CString`.
- `GetTenetBeingSwapped` es nulo fuera del modo cambio: solo se lee en un contexto que exista con `IsSwappingPersonalTenet`.
- Los widgets de la hoja corren su ciclo al crearse aunque no se vean. Las filas del modo de selección y la acción de elegir comprueban
  `Or(IsAddingPersonalTenet, IsSwappingPersonalTenet)` dentro de sus sentencias. Las de cada pestaña comprueban `IsActiveTab`.
- **Funciones que no se pueden usar**: `GetExpectedFulfillmentChangeOnPersonalTenetGain/Loss`, `GetPersonalTenetGainDesc/LossDesc`,
  `PersonalBeliefsWindow.GetFulfillmentValueBreakdown`, `IsActiveLevel` y `TenetItem.GetSpiritualFulfillmentValue` figuran en el volcado
  1.20.0.3, pero no en ninguna GUI ni localización de la 1.20.1.2 instalada, así que `test_uses_only_gui_functions` las rechazaría. Se
  queda fuera, por tanto, el desglose de la ganancia o pérdida antes de elegir. El juego lo da en su confirmación.

## Confirmaciones del juego

La localización tiene `confirm_add/remove/swap_personal_tenet_*` («Adoptar dogma personal… tendrá estos efectos», con el aviso «No
podrás quitar ni cambiar un dogma personal de nuevo durante N días»), pero ningún `.gui` los usa: los abre C++. Lo más probable es un
`base_dialog`, que ya lee la hoja de confirmaciones (`AACG1`, aceptar con Ctrl+Intro). **No está comprobado.** Es lo primero que hay que
mirar en la prueba: si al elegir o rechazar aparece una confirmación (sonda AACZ1 y `reader.jsonl` de `game_dialog`) o si el cambio se
aplica en el acto.

## Registro y pruebas

- `SheetSpec('personal_beliefs', 'personal_beliefs_sheet', 'aac_pb_', 'AACPB1', 'aac_personal_beliefs_outbox', "…HasValue('aac_pb_open',
  'yes')", 'dialog', …, yields=True, side='any', classes=DECLARABLE, gui_mode=True)`: las clases y el modo se declaran desde el principio
  (lección de 0.4.1), porque `Window_Size_MainTab` sugiere el lado derecho, como F2…F8. Va antes que `faith`, porque se abre encima de
  la fe. La sonda AACZ1 es lo primero que hay que mirar en la prueba.
- `tests/test_personal_beliefs_sheet.py`: adaptación de la ventana real y auditoría de atajos (`tab_1`, `tab_2`, `close_window` del botón
  de cancelar el cambio); que no haya funciones fuera de la GUI ni de la localización; `Localize` sin claves con contexto; casilla vacía y
  ocupada con `GuiEvaluator`; modo de selección. Hay que importar `generate` desde `tests/generation_cache.py`.
- Corrección de fidelidad aparte en la hoja de fe: la fila `fulfilment` dice «Cumplimiento espiritual», pero el juego dice **«Realización
  espiritual»** (`game_concept_spiritual_fulfillment`).

## Orden de implementación propuesto

1. Lectura: categorías 1, 2, 3, 4 (sin el modo de selección) y 5, más Mayús+V. Intro solo pliega grupos e invierte el orden. Primera
   prueba con la sonda AACZ1.
2. Acciones: Adoptar y Cambiar (modo de selección), elegir, cancelar y Escape; rechazar. Prueba de la confirmación del juego.
3. Accesos: la fila de la hoja de fe y la corrección de «Realización espiritual».

## Preguntas para el jugador

1. ~~Elegir un dogma y rechazar uno~~ **Decidido por el jugador (6 de noviembre de 2026): Ctrl+Intro** en la hoja, como lo irreversible,
   haya o no confirmación del juego (si la hay, se acepta también con Ctrl+Intro en su hoja `AACG1`). Intro sobre un dogma del modo de
   selección o sobre «Rechazar dogma personal» no hace nada y dice «Ctrl+Intro para elegir» o «Ctrl+Intro para rechazar». Adoptar y
   Cambiar, que solo abren el modo de selección, van con Intro.
2. ~~Escape en el modo cambio~~ **Decidido por el jugador (6 de noviembre de 2026): sí**, cancela la selección como el juego y se anuncia
   «Selección cancelada».
3. **Pestañas** (implementado en 0.7.2 como pestañas del motor: Ctrl+1/Ctrl+2 nativos y una primera fila con Intro; sin respuesta del
   jugador todavía): ¿como categorías con Re Pág/Av Pág que cambian también la pestaña en pantalla (propuesta), además de Ctrl+1/Ctrl+2
   nativos?
4. **La barra de realización** (implementado en 0.7.2 con una fila por marca; sin respuesta del jugador todavía): ¿una fila por marca (siete filas, como se ve) o una sola fila con el nivel actual y los umbrales vecinos?
