# Evaluación de reutilización para las acciones: F4, F5, matrimonio, F7, Situaciones y Pistas

Fecha: 11 de octubre de 2026, sobre `main` en 0.3.5 (commit f2d4528); plan
actualizado el 12 de octubre de 2026. Estado: **0.3.6 hecha y confirmada por el
jugador** (commit 55b745d, docs/acciones-consejo-corte-0.3.6.md); **0.3.7
confirmada por el jugador** (run 617bb9b5)
(docs/interacciones-situaciones-0.3.7.md). La investigación se hizo leyendo el
código del mod, los `.gui` y los scripts de CK3 1.20.0.3 con
`tools/survey_window.py`.

Petición del jugador: implementar varias superficies a la vez (consejeros y sus
tareas en F4, tareas de los puestos de la corte en F5, la ventana de
matrimonio, F7 Facciones) sin reinventar nada, y evaluar el panel de
Situaciones y lo que queda pendiente desde las Pistas. Contexto: capturas de
«Nombrar médico personal», «Declarar guerra», Pistas, «Caballeros y
galardones», «Concertar matrimonio» y «Elegir estilo de vida».

## Resumen

- Casi todo lo pedido se reduce a **cuatro familias de ventanas**: pestaña
  principal (ya resuelta en 0.3.5), **lista de personajes**, **ventana de
  interacción** y **fila con varias acciones**. Si cada familia se resuelve una
  vez en el motor, cada ventana nueva vuelve a ser sobre todo definiciones, como
  F3…F8 en 0.3.5.
- **Lista de personajes**: 45 archivos del juego usan la misma plantilla
  (`vbox_character_list` de `shared/lists.gui`, modelo
  `CharacterSelectionList.GetList`, fila `CharacterListItem`). Están entre ellos
  nombrar puesto de corte, nombrar consejero, matrimonio, declarar guerra
  (aliados), agentes de conjura, títeres, miembros de facción y participantes de
  una situación. El mod ya lee esa lista en F1 (Cortesanos) y en F5.
- **Ventana de interacción**: 514 de las 558 interacciones de personaje usan la
  ventana genérica (`character_interaction_confirmation_window`); solo 44
  declaran una ventana propia (`interface = …`). Las propias (matrimonio,
  declarar guerra, tareas de consejo y de corte, transferir vasallo…) reutilizan
  las mismas piezas: respuesta (`hbox_character_interaction_acceptance`),
  efectos, opciones, coste y enviar, todas sobre el contexto
  `CharacterInteractionConfirmationWindow`.
- **Pistas**: de 113 pistas que abren una interacción, 87 abren la genérica y 6
  la de matrimonio. Con esas dos hojas, unas 93 de 113 dejan de terminar en
  «Ventana del juego sin lectura».
- **Primero, el coste del HUD**: hoy cada hoja recalcula en cada pulso la
  apertura de todas las demás (9 × 8). Con las ventanas nuevas serían unas 16
  hojas (16 × 15). Hay que calcular cada apertura una sola vez antes de
  añadirlas.
- Lo que no se puede ahorrar: la sonda de clasificación de cada ventana nueva
  (lección del run 21999dba) y las decisiones del jugador sobre teclas y
  verbosidad (abajo).

## Las cuatro familias

### 1. Pestaña principal (ya resuelta)

`main_tab_sheet.py` de 0.3.5: F7 Facciones (`factions_window`, tecla F7) y
Situaciones (`window_situation_list`, vista `situations`, tecla 0) son pestañas
principales como F3…F8 (`Window_Size_MainTab`, `top|right`, abiertas con
`ToggleGameView`). Su lectura es una línea en `campaign_sheets.SHEETS` más
un módulo de datos.

### 2. Lista de personajes (nueva pieza común)

Plantilla nativa común: orden por (`dropdown_sort_characterlist`,
`SortBySkill`, `RevertSortOrder`), filtros (`OnToggleFilters`, otra ventana),
recuento («8 de 8 personajes», `CHARACTER_FINDER_COUNT`), lista vacía
(`NO_CHARACTERS_TO_SELECT`) y construcción tardía
(`CharacterSelectionList.IsBuildingList`, ya resuelta para Cortesanos).

Fila común en todas: nombre (`GetUINameNoTooltip`), edad, relación
(`GetRelationToString(GetPlayer)`), opinión y tooltips de estado (rehén, de
viaje, títere, incapaz, castigo, anzuelo, vasallo poderoso). Cada ventana añade
uno o dos datos propios:

| Ventana | Dato propio | Intro de la fila |
|---|---|---|
| Nombrar puesto de corte (`appoint_court_position_view`) | aptitud (`GetAptitudeTextFor`) | `CharacterListItem.OnClick('character')` elige; «Nombrar» confirma |
| Nombrar consejero (`potential_councillor_window`) | aptitud del puesto | botones de la fila: nombrar, cambiar de puesto, reclutar invitado |
| Matrimonio (`marriage_interaction_window`) | habilidades, fe, cultura, fuerza militar, alianza posible | `OnClick('character')` elige; «Enviar propuesta» confirma |
| Declarar guerra (aliados) | fuerza militar | — |
| Caballeros (`knight_view`, lista propia `MilitaryView.GetKnights`) | proeza | Obligar, Permitir, Prohibir |

Propuesta: un segmento `CharacterList` en el motor (un `Rows` con la fila común
ya escrita) con parámetros: dato propio, acción de Intro (abrir F1, elegir o
acción nativa) y Mayús+V. Más una fila «Ordenar por: Aptitud» que recorra las
opciones de orden con Intro. El filtro de texto queda fuera: escribir en un
campo de texto es otra investigación.

### 3. Ventana de interacción (nueva pieza común)

Piezas de `interaction_templates.gui`, iguales en la genérica y en las propias:

- Encabezado: interacción, quién la hace y a quién (`GetPuppetOrActor`,
  `GetRecipient`, `GetSecondaryRecipient`).
- Respuesta: `ShouldShowAnswer`, `IsAnswerPositive`, `IsForcedToAccept`,
  `GetAnswerReason`, `GetAcceptanceValue` y `GetAcceptanceBreakdown`
  (Mayús+V).
- Opciones: `GetOptionItems` con `OptionItem.OnClick` (usar anzuelo, gran boda…).
- Efectos: `vbox_character_interaction_effects`, con pestañas Ctrl+1…3
  nativas.
- Coste y enviar: `CanSend`, `GetCanSendDescription`, `GetSendName`, `Send`.
- Selecciones secundarias que algunas usan: título, artefacto, hombres de
  armas o un segundo personaje (`vbox_interaction_character_list`). Pueden
  quedar como «Lectura pendiente» en la primera entrega.

Propuesta: un módulo `interaction_parts.py` que devuelva esos segmentos para un
contexto dado. La hoja genérica los usa todos; matrimonio, declarar guerra y
las tareas los combinan con su lista o sus filas propias.

### 4. Fila con varias acciones (nueva pieza común)

Puesto del consejo (nombrar, tareas, destituir), puesto de la corte (tareas,
nombrar, sustituir, destituir, automatizar), caballero (obligar, permitir,
prohibir), facción (unirse, abandonar, exigir, ver miembros), conjura
(cancelar, agentes). Hoy una fila solo tiene un Intro.

Propuesta: Intro sobre la fila **despliega sus acciones como elementos hijos**
(igual que los grupos de F8 o las posesiones de F2, ya conocidos por el
jugador): «Canciller: Ragnar… Desplegado», Abajo «Nombrar otro», «Tarea:
Relaciones exteriores, activa», «Tarea: Integrar título», Intro ejecuta. Las
tareas del juego ya son una lista hija (`GetPotentialCouncilTasks`,
`CourtPositionItem.GetTasks`), así que `NestedRows` sirve casi tal cual; falta
admitir hijos fijos (acciones) mezclados con los del modelo, cada uno con su
condición de visibilidad y de habilitación (`CanSelect`, `IsValidCommand`).
Si una acción no está disponible, se dice el motivo
(`GetCannotSelectTooltip`).

## Problema común a todos los diálogos: Intro de confirmar

> **Resuelto en 0.3.6 de otra forma** (decisión del jugador): el botón nativo cede
> Intro mientras la hoja tiene el foco y su acción va con Ctrl+Intro desde
> cualquier elemento (`Sheet.confirm`, `Sheet.ceded`). Se conserva la propuesta
> original como antecedente.

Nombrar, Enviar propuesta, Declarar guerra y Enviar (interacción) son
`button_primary` o `button_primary_big`: heredan `confirm` (Intro) y
`confirm_2` (Alt+C). Pero en esas mismas ventanas Intro también tiene que
elegir el candidato de la lista. La auditoría de 0.3.5 prohíbe con razón que una
`NativeKey` comparta tecla con receptores propios de la hoja.

Propuesta (ya apuntada como opción para F3 en la evaluación del 10 de
octubre): `NativeKey` limitada a un elemento. El botón aparece como último
elemento de la hoja («Nombrar: Intro» o «Nombrar. No disponible: motivo») y su
control nativo solo está habilitado (`enabled`) cuando el cursor está en ese
elemento. En el resto de la hoja, Intro es de la hoja. Así hay un único
mecanismo para todos los diálogos, se conserva el botón original (regla de
fidelidad: requisitos, costes y confirmación nativos) y el jugador oye antes
qué va a pasar. Tras enviar se anuncia el resultado («Propuesta enviada»).
Alt+C seguiría el mismo control.

## Cambios en el motor y el registro

> **Hechos en 0.3.6**, con dos diferencias: no hizo falta una capa `dialog` (los
> diálogos van los primeros de las pestañas principales) y los diálogos no
> activan ninguna clase de ventana (sonda AACZ1), así que `NATIVE_BLOCKER` no
> cambió. `interaction_parts` queda para 0.3.7.

1. **Aperturas calculadas una sola vez.** Un widget del HUD calcula
   `NATIVE_BLOCKER` y la apertura de cada hoja (`aac_<tag>_open_now`) al
   principio del pulso, y todas las demás leen esas variables. El coste pasa de
   cuadrático a lineal. Hay que comprobar el orden de evaluación entre widgets
   (por eso 0.3.5 calculaba en cada hoja). Va primero: con 16 hojas el HUD de
   0.3.5 crecería mucho más que los 1,06 MB actuales.
2. **Capa `dialog` en el registro**, por encima de `maintab`, `sidebar` y
   `panel`. Al cerrarse un diálogo, el foco vuelve a la hoja de debajo con los
   `peers` actuales (F5 → Nombrar → F5; Pistas → Matrimonio → Pistas). La
   apertura se detecta con `_show`/`_hide` de la raíz, como F1 y el detalle de
   una decisión: **no** consultar `IsGameViewOpen` con nombres que el juego no
   use (run 40fddfa9).
3. **Clasificación de ventanas.** Estos diálogos son de capa `middle` y
   probablemente cuentan como ventana central o de confirmación de interacción
   (`IsCenterWindowOpen`, `IsInteractionConfirmationWindowOpen`). Para que no
   bloqueen a su propia hoja, `NATIVE_BLOCKER` debe excluir esas clases cuando
   la ventana abierta es una de las accesibles, igual que ya hace con las
   derechas. Se ampliaría la sonda AACZ1 con la apertura de cada diálogo para
   clasificarlos todos en **una sola prueba física**, antes de darlos por
   buenos.
4. `CharacterList`, `interaction_parts`, acciones de fila y `NativeKey`
   limitada a un elemento (secciones anteriores).
5. Auditoría: los diálogos traen teclas nuevas que hay que ceder o anunciar.
   Caballeros: `F` cambia los permisos y `Q` abre la ventana. Estilo de vida:
   `B`, Retroceso y `N` (atrás y siguiente), y Retroceso ya lo usa F1. En las
   interacciones, Ctrl+1…3 son las pestañas de efectos y Alt+F expande los
   títulos.

## Superficies pedidas

### F4 Consejo: consejeros y tareas

- Fila del puesto (ya leída en 0.3.5) con acciones desplegables:
  - **Nombrar o cambiar** (`GuiCouncilPosition.SelectCouncillor`) abre
    `potential_councillor_window`. Hoja de lista de personajes: aptitud del
    puesto, habilidades y, por fila, nombrar (`CharacterListItem.OnClick('set_position')`),
    cambiar de puesto (`'swap_position'`) o reclutar invitado
    (`recruit_guest_interaction`, abre una interacción). Destituir:
    `PotentialCouncillorWindow.FireCouncillor`. Lista vacía:
    `NO_POTENTIAL_COUNCILLORS`.
  - **Tareas**: lista hija `GuiCouncilPosition.GetPotentialCouncilTasks` con
    nombre, aptitud aplicada, si está activa (`IsActive`), si se puede elegir
    (`CanSelect`, `GetCannotSelectTooltip`) y su efecto en Mayús+V
    (`GetEffectDesc`). Intro: `GuiPotentialCouncilTask.SelectTaskType`.
  - Dejar el consejo del señor (`CouncilWindow.OnLeaveCouncil`).
- **Tareas con lugar** (desarrollar, aumentar el control, convertir…): al
  elegirlas se abre `potential_task_location_window`, que pide hacer clic en
  el mapa y solo tiene «Atrás» (Intro y Escape). Sin ratón no hay forma
  conocida de elegir el condado. Propuesta: avisar «Esta tarea se elige en el
  mapa; todavía no es accesible» y dejarla para una investigación propia
  junto a la navegación de provincias (0.2.6–0.2.7).
- Tamaño: la lista de candidatos es la pieza común; F4 solo añade
  definiciones.

### F5 Corte: puestos y sus tareas

- La pestaña Puestos está en la ventana de la Corte
  (`CourtWindow.AccessCourtPositionWindow` → `CourtPositionsWindow`): se
  sustituye el «Lectura pendiente» de `court_sheet.py`, sin hoja nueva.
- Listas: puestos que ocupas en otras cortes (`GetHeldPositions`), puestos
  disponibles (`GetCourtPositions`) y denegados (`GetDeniedCourtPositions`).
  Más el salario total (`TotalPaidSalaries`) y la decisión «Reclutar un puesto
  en la corte», que abre el detalle de decisión ya accesible.
- Fila: puesto, titular o «vacante», salario, aptitud. Acciones desplegables:
  - **Tareas del puesto** (`CourtPositionItem.GetTasks`, visibles con
    `IsShown`): activa o no (`CourtPosition.IsActiveTask`). Intro:
    `PostCommand(CourtPosition.ToggleTaskCmd(…))`, habilitada con
    `IsValidCommand`. Los efectos para el señor, para el titular, al empezar,
    al terminar y el coste están en su tooltip (`court_position_task_icon_tooltip_widget`)
    y se leen con Mayús+V.
  - **Nombrar** (`CourtPositionType.OpenAppointWindow`) abre
    `appoint_court_position_view`: hoja de lista de personajes con la
    aptitud y el botón «Nombrar» (`AppointSelectedCourtier`, Intro heredado:
    `NativeKey` limitada a un elemento), salario y efectos del puesto.
    Es la ventana de la captura 1 y la que abre la pista «No empleas a un
    Médico personal» (`open_appoint_court_position_window`).
  - Sustituir (`OpenReplaceWindow`, la misma ventana), destituir
    (`OpenRevokeConfirmation`, una confirmación por investigar) y automatizar
    (`ToggleAutomationCmd`).

### Matrimonio

- `marriage_interaction_window` (`interaction_marriage.gui`, 696 líneas),
  contexto `MatchmakerInteractionWindow` sobre
  `CharacterInteractionConfirmationWindow`.
- Partes: los cuatro personajes (remitente, tu cónyuge, el otro cónyuge y su
  responsable; `widget_character_interaction_four_characters`), lista de
  candidatos (`vbox_character_list`: «434 de 472 personajes», con filtros
  propios `vbox_filter_group`), casillas Matrilineal y Gran boda
  (`button_checkbox_label`), coste (`INTERACTION_COST_MARRIAGE`), respuesta y
  «Enviar propuesta» (`MatchmakerInteractionWindow.Send`, `CanSend`).
- Con `CharacterList` e `interaction_parts` se queda en definiciones. Fila del
  candidato: nombre, edad, relación, opinión; habilidades, fe, cultura y
  alianza en Mayús+V o al final (decisión de verbosidad).

### F7 Facciones

- `factions_window` (983 líneas), contexto `FactionsWindow`; pestañas por
  variables `targeting_factions` / `my_factions` (Ctrl+1…2), como F8.
- Contra ti: `GetTargetingFactions`, vasallos que no pueden unirse
  (`GetCantCreateOrJoinFactionVassals`). Tus facciones: `GetJoinedFactions`,
  `GetJoinableFactions`, crear (`GetCreateFactionItems`,
  `CreateFactionItem.CreateFaction`).
- Fila: nombre, líder (`GetSpecialCharacterTitle`), efecto
  (`GetShortEffectDescription`), poder militar (`GetPower`) y descontento
  (`GetDiscontent`, meses hasta el ultimátum). Hijos: miembros personajes
  (`GetCharacterMembers`) y condados (`GetCountyMembers`). Acciones: unirse,
  abandonar, exigir (`PressDemmands`), añadir miembros
  (`ShowPotentialMembers`, abre una lista de personajes).
- Lectura como 0.3.5; acciones con la fila de varias acciones.

## Situaciones (tecla 0)

- `window_situation_list` es una pestaña principal (vista `situations`,
  `Window_Size_MainTab`) con tres pestañas que son **tres vistas distintas**
  (`OpenGameView('situations' | 'legends' | 'epidemics')`): o tres hojas
  pequeñas, o una que observe las tres.
- Situaciones: grupos (`GetSituationGroupItems`, plegables con
  `PdxGuiFoldOut`, el mismo problema que F8, que ya se resolvió guardando el
  plegado por posición) con historias en curso (`Story.GetCustomString`,
  contadores, modificadores, personajes y títulos implicados), situaciones y
  luchas. Intro sobre una situación abre `window_situation`: regiones, fase
  actual y futuras, catalizadores con sus puntos y grupos de participantes
  (lista de personajes común).
- Es lectura con listas anidadas: `NestedRows`, `CharacterList` y el plegado de
  F8. Acciones pocas (fijar u ocultar, abrir el detalle de decisión ya
  accesible).

## Pistas: adónde llevan hoy

En `common/important_actions` (pistas y alertas definidas por script) hay unas
240 aperturas: 113 de interacción, 113 de vista con datos, 15 de vista y 2 de
nombramiento. Además están las sugerencias de `common/suggestions` y las del
propio juego (puestos vacíos, pocos caballeros…).

| Destino | Aperturas | Estado |
|---|---|---|
| Interacción genérica | 87 | sin lectura; **hoja de interacción** |
| Detalle de decisión | 17 | accesible (0.3.5) |
| Ficha de personaje (F1) | 15 | accesible |
| Vista de título (`title_view_window`) | 13 | sin lectura |
| Mi señorío (F2) | 8 | accesible |
| Estilo de vida (`lifestyle`) | 8 | sin lectura (captura 7) |
| Vista de posesión (`holding_view`) | 8 | sin lectura |
| Matrimonio | 6 | sin lectura; **hoja de matrimonio** |
| Intervenir en guerra o llamar aliado | 10 | sin lectura |
| Ejército (F3) | 5 | accesible |
| Aspiraciones de la casa | 5 | sin lectura |
| Corte real, gran proyecto, leyendas… | 1–4 cada una | sin lectura |
| Declarar guerra | 3 | sin lectura (captura 2) |
| Consejo (F4) | 2 | accesible, con acciones (0.3.6) |
| Nombrar puesto de corte | 2 | accesible (0.3.6) |
| Caballeros | 2 | sin lectura (captura 4) |

Las confirmaciones del juego (`base_dialog`) que abren algunas acciones se leen
desde 0.3.6. Con las hojas de interacción y matrimonio, más las ya
accesibles (F1, F2, F3, F4, F8 y el detalle de decisión: unas 50), unas 145 de las 240 aperturas llevarían a una ventana con lectura.
Las siguientes por número: vista de título, estilo de vida, vista de posesión,
guerra (intervenir y llamar aliado) y caballeros.

**Estilo de vida** (`character_lifestyle_window`, pantalla completa, 1620
líneas) es una lista de tres niveles: estilo (`OpenLifestyle`), enfoque
(`SelectFocus`) y árbol de ventajas (`GetPerkTrees` → `SelectPerk`). Encaja en
`NestedRows`; hay que ceder `B`, `N` y Retroceso. **Declarar guerra** es casus
belli (`GetCasusBelliItems`, `OnClick`, motivo si no es válido) → títulos
objetivo → defensores y aliados → enviar (Intro heredado): `Rows` más
`interaction_parts`. **Caballeros** es una lista propia con tres acciones por
fila y la tecla `F` de permisos.

## Plan por entregas

### 0.3.6: hecha (commit 55b745d)

Confirmada por el jugador el 12 de octubre de 2026, tras corregir los fallos de
tres pruebas físicas (docs/acciones-consejo-corte-0.3.6.md):

1. Aperturas lineales en el HUD (`<prefijo>open_now`).
2. Sin capa `dialog`: los diálogos van como el detalle de decisión, los primeros
   de las pestañas principales, de lado `any`. La sonda AACZ1 confirmó que no
   activan ninguna clase de ventana propia.
3. En vez de `NativeKey` limitada a un elemento, **Ctrl+Intro** (decisión del
   jugador): `Act`, `Sheet.confirm` y `Sheet.ceded`; acciones de fila
   (`RowAction`); `character_list.py`.
4. F4: Ficha, Nombrar o Cambiar consejero (`council_choice_sheet.py`), tareas
   sin lugar; las del mapa se anuncian.
5. F5: puestos con sus tareas, Nombrar y Sustituir (`court_appoint_sheet.py`)
   y la automatización.
6. Añadido sobre el plan: **confirmaciones del juego** (`game_dialog_sheet.py`,
   tipo `base_dialog`: «Despedir consejero», avisos, renombrar), detalle de
   Mayús+V evaluado solo al pedirlo y vuelta al mismo elemento al cerrar un
   diálogo o F1.

Lecciones que valen para lo que sigue:

- `GetNullCharacterDataModel` no da más de cinco elementos: listas fijas en
  grupos de cinco.
- `Select_CString` no cortocircuita y los productores laten cada 0,05 s: un
  tooltip caro o con errores debe ir en un productor aparte (ya lo hace el motor
  con el detalle).
- Las ventanas que el juego crea para cada uso (sus diálogos) no fijan una
  marca puesta en `_show`: hace falta un **latido** dentro de la ventana y un
  vigilante en el HUD (`game_dialog_sheet.beat`/`watch`). Conviene llevarlo al
  motor como opción de apertura.
- La cesión de un botón nativo no debe tocar los controles `aac_` con el mismo
  `onclick`; probarlo siempre sobre la ventana generada, no solo con la hoja.
- Los iconos pueden traer parámetros (`aptitude:4:inherit_color!`).
- Lo que el juego aún puede pedir confirmar se anuncia en curso
  («Asignando: …»), no como hecho.

### 0.3.7: interacciones, matrimonio, F7 Facciones y Situaciones

> **Implementada el 12 de octubre de 2026** (docs/interacciones-situaciones-0.3.7.md),
> pendiente de prueba física. Diferencias con la propuesta: la clase de ventana de la
> interacción no se pudo comprobar antes (no había prueba física con la sonda): la
> apertura usa el latido y `SheetSpec.classes` excluye C e I mientras la ventana es
> accesible; hizo falta una capa `dialog` encima de F1; Situaciones lee también la
> ventana de cada situación (cinco ventanas, una hoja) y las luchas avisan «lectura
> pendiente». Los arreglos pequeños de F5 están hechos; Alt+1…3 de la Prisión queda
> para la prueba física.

Propuesta de orden dentro de la entrega (cada paso se puede probar por
separado):

1. **Latido como opción del motor** (de `game_dialog_sheet` a
   `main_tab_sheet`), para las ventanas de interacción, que probablemente se
   crean para cada uso como los diálogos. Comprobar antes con la sonda si
   `IsInteractionConfirmationWindowOpen` (la clase I, que el juego sí usa)
   basta como apertura de la interacción genérica.
2. **`interaction_parts`** sobre `CharacterInteractionConfirmationWindow`:
   encabezado (quién, a quién), respuesta (`ShouldShowAnswer`,
   `IsAnswerPositive`, `IsForcedToAccept`, `GetAnswerReason`; desglose con
   Mayús+V), opciones (`GetOptionItems`, Intro activa o desactiva cada una:
   usar anzuelo, gran boda…), coste, efectos (Ctrl+1…3 nativos) y «Enviar:
   Ctrl+Intro» (`Send`, `CanSend`, `GetCanSendDescription`), con el botón
   nativo cedido como en el nombramiento. Las selecciones secundarias (título,
   artefacto, hombres de armas) quedan como «Lectura pendiente»; la de
   personaje usa `character_list`.
3. **Hoja de interacción genérica** (`character_interaction_confirmation_window`):
   514 de las 558 interacciones y 87 pistas. Al enviar se anuncia «Enviando: …»
   y la respuesta del juego llega por sus avisos o eventos, ya leídos.
4. **Matrimonio** (`marriage_interaction_window`): los cuatro personajes, la
   lista de candidatos (`character_list`, Intro elige con `OnClick('character')`),
   Matrilineal y Gran boda (Intro alterna), coste, respuesta y «Enviar
   propuesta: Ctrl+Intro» (`MatchmakerInteractionWindow.Send`). Seis pistas.
5. **F7 Facciones** (`factions_window`, pestaña principal): pestañas por
   `targeting_factions` / `my_factions`; cada facción como fila desplegable
   (`NestedRows` con `RowAction`): miembros, condados, Unirse y Abandonar
   (Intro), Exigir (`PressDemmands`: Ctrl+Intro, abre guerra) y Añadir miembros;
   crear facción con Ctrl+Intro.
6. **Situaciones** (tecla 0, `window_situation_list`): lectura de las tres
   vistas (situaciones, leyendas, epidemias); grupos plegables con el método de
   F8; historias en curso con sus contadores; Intro sobre una situación abre su
   ventana (lectura de fases y participantes en un paso posterior si no cabe).

Arreglos pequeños que encajan en 0.3.7 ahora que las confirmaciones se leen:

- Despedir de un puesto de la corte (`CourtPosition.OpenRevokeConfirmation`).
- Comprobar Alt+1…3 de la Prisión con presos (su confirmación debería leerse).
- «Reclutar un puesto en la corte» y el salario total en F5.

### Después

Por número de pistas: vista de título (13), estilo de vida (8, con `B`, `N` y
Retroceso que ceder), vista de posesión (8), intervenir en guerra y llamar
aliado (10), declarar guerra (3) y caballeros (2, con `F`). Las tareas del
Consejo que se eligen en el mapa, junto a la navegación de provincias.

## Decisiones del jugador

Tomadas el 11 de octubre de 2026 (vigentes):

1. y 2. Intro es de la hoja; lo que el juego confirma con Intro va con
   Ctrl+Intro y el botón nativo cede Intro.
3. Dos entregas: 0.3.6 (hecha) y 0.3.7.
4. Las tareas del mapa, para más adelante.
5. Fila de candidato: nombre, edad, relación, opinión y el dato propio; el
   resto con Mayús+V.
6. El «panel de situaciones» son la ventana Situaciones y las Pistas.

Tomadas el 12 de octubre de 2026 para 0.3.7:

7. Unirse y abandonar una facción con Intro; Presentar exigencias y crear, con
   Ctrl+Intro.
8. La respuesta de la interacción es un elemento propio justo antes de
   «Enviar», con el motivo en Mayús+V.
9. Interacción y matrimonio primero.
10. Situaciones: la lista y también la ventana de cada situación.
