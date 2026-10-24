# Rediseño de Mi señorío (F2): análisis de diseño

Estado: **investigado**. Nada está implementado ni comprobado. Es un plan para que el jugador decida, como
[plan-mi-senorio-f2.md](plan-mi-senorio-f2.md) en 0.3.0.

Fuentes: la captura del 24 de octubre de 2026 (Earldom de Desmond, pestaña Dominio, en pausa);
`game/gui/window_my_realm.gui` y `shared/lists.gui` de la versión instalada (1.20.1.2); la localización española;
`reader.jsonl` de la sesión bfb078f1 (24 de octubre de 2026); y `tools/realm_sheet.py`, que no cambia desde 0.3.4.

## 1. Situación de partida

F2 es la hoja más antigua del motor (0.3.0). Usa un `Custom` propio (`DomainTree`) anterior a `Rows`, `NestedRows`, `Act`,
`Variant`, `breakdown_parts`, las acciones con Ctrl+Intro, Inicio/Fin y ordenar y filtrar. **Tres de sus cuatro pestañas
siguen diciendo «Lectura pendiente».** Las hojas más recientes han fijado unas convenciones que F2 todavía no sigue:
vista de condado (0.6.6), vista de título (0.6.7), cortesanos (0.6.5), candidatos y filtros de matrimonio (0.5.12, 0.6.10)
y la ficha F1 (0.5.13).

Esto es lo que dijo F2 en la sesión bfb078f1 sobre la pantalla de la captura:

| Tecla | Lectura |
|---|---|
| F2 | «Earldom de Desmond» |
| Abajo | «Condado Feudal. Tamaño del señorío: 1» |
| Abajo | «No compartiendo poder» |
| Av Pág | «Dominio. Gran ducado de Munster. 1 de 1.» |
| Ctrl+2, 3, 4 | «Pestaña Súbditos. Lectura pendiente.» (lo mismo con Leyes y Sucesión) |
| Av Pág | «Ingresos. Oro: 3,9. Vasallos 0,6. Dominio 3,3.» |

En esa sesión no se bajó hasta el condado ni hasta la posesión. Según el código, dirían «Earldom de Desmond: desarrollo 9,
Control: 100 %» y «Tralee, Castillo, capital. Oro 3,0, levas 226. Se puede construir edificio».

**No son fallos.** «Earldom de» es la localización nativa de los condados ingleses e irlandeses. La barra superior marca
+3,2 de oro y el pie 3,9 porque una es el balance (ingresos menos gastos) y la otra el ingreso bruto. El balance ya se lee
con Mayús+V sobre «Oro».

## 2. Cómo se puede leer cada tooltip

Que un tooltip pueda leerse «tal como en el juego» depende de cómo lo construye la ventana. Hay cuatro tipos:

| Tipo | Lectura posible | Ejemplos en Mi señorío |
|---|---|---|
| **A. Función que devuelve texto** | Literal, sin pérdida | `Holding.GetTaxTooltip`, `Holding.GetLeviesTooltip`, `Holding.GetBarterGoodsIncomeTooltip`, `Character.GetDomainLimitTooltip`, `Title.GetCOADefaultTooltip`, `Character.GetVassalLimitTooltip`, `GetPlayer.GetDreadBreakdown`, `GuiLawGroup.GetCanChangeTooltip`, `Title.GetTitleLawsTooltip`, `GetPlayerInteractionTooltip(…)` |
| **B. Clave de localización con contexto** | `Localize` pierde `Character` o `HoldingItem`: hay que rearmar la clave con sus funciones (lección 4 de 0.3.0) | `REALM_WINDOW_SIZE_TT` (ya se rearma), `MY_REALM_WINDOW_BUILDING_CONSTRUCTION_TT` (usa `HoldingItem`), `MY_REALM_WINDOW_SUBJECT_STANDING_TT`, `EXTENDED_RELATIONS_TOOLTIP` |
| **B′. Clave estática o con `GetPlayer`** | Probablemente con `Localize` directo (**a comprobar**) | `MY_REALM_WINDOW_BOOKMARK_*_TT` (las cuatro pestañas), `REALM_CAPITAL_TOOLTIP`, `DIARCHY_WINDOW_OPEN_TOOLTIP`, `MY_REALM_WINDOW_TAXES`/`LEVIES` |
| **C. `tooltipwidget`** | Hay que reconstruirlo desde su `.gui`, función a función | `general_law_tooltip` (ley del señorío), `holding_tooltip_click`, `widget_gold_breakdown_tooltip` (celdas del pie), `county_control_tooltip_container`, `county_development_tooltip_container`, `widget_obedience_tooltip`, `LandedTitleTooltip` (escudos), `pass_law_tooltip`, `widget_kurultai_succession_tooltip` |
| **D. `ValueBreakdown`** | Lista con segundo nivel. Ya existe la pieza `breakdown_parts` (Intro despliega), usada en la vista de condado | Cambio de control y de desarrollo (`CountyGroup.AccessBreakdowns`), cada celda del pie de ingresos |

En los escudos, F1 y la vista de título ya resuelven el tipo C con `Title.GetCOADefaultTooltip`. En el control y el
desarrollo, `county_sheet.py` ya despliega `AccessControl` y `AccessDevelopmentChange`.

## 3. Comparación elemento a elemento (pestaña Dominio)

### Cabecera

| Elemento visible | Tooltip o clic nativo | F2 hoy | Falta |
|---|---|---|---|
| Escudo grande del título principal | `LandedTitleTooltip` (C). Clic: vista del título | Nada | Mayús+V con `GetCOADefaultTooltip` en la fila del título. Intro abre la vista del título (hoja `title`, 0.6.7), como en F1 |
| «Earldom de Desmond» | — | Lo lee | — |
| Icono de autoridad antes de «Condado Feudal» | Ley del señorío (`GetActiveLawInGroupWithFlag('realm_law')`) con `general_law_tooltip` (C) | **No se lee en ningún sitio** | Nombre de la ley en la fila del rango. Su tooltip va en Mayús+V |
| «Condado Feudal», con «Feudal» subrayado | «Feudal» es un enlace de concepto: el tooltip del gobierno | Lo lee sin detalle | Mayús+V añade la descripción del gobierno, la misma que F1 ya lee en «Gobierno» (`GetGovernment.GetDescription`) |
| «Tamaño del señorío: 1» | `REALM_WINDOW_SIZE_TT` (B) | Mayús+V rearmado: «Condados en tu dominio: 1. En señoríos vasallos: 0» | Casi fiel. Le falta la primera línea del juego, «Tamaño del señorío: 1 condados» |
| Señor feudal o soberano (no sale en la captura) | Icono de su ley con `general_law_tooltip` y escudo pequeño de su señorío | Nombre, Intro abre F1 y Mayús+V da la relación | La ley y el señorío del señor en Mayús+V |
| Balanza y «No compartiendo poder» | Botón que abre la ventana de diarquía (`ToggleGameViewData('diarchy')`) con `DIARCHY_WINDOW_OPEN_TOOLTIP` (B′) | Solo el texto | Mayús+V con el tooltip. Intro abre la ventana, que **no tiene hoja**: hay que avisar «Su ventana aún no tiene lectura», como hizo F1 en 0.5.13 |
| Pestañas Dominio, Súbditos, Leyes y Sucesión | `MY_REALM_WINDOW_BOOKMARK_*_TT` (B′): «Tus posesiones y domicilios», etc. | «Pestaña X» | Poco valor. Como mucho, la descripción en Mayús+V justo tras cambiar de pestaña |

### Cuerpo del Dominio

| Elemento visible | Tooltip o clic nativo | F2 hoy | Falta |
|---|---|---|---|
| Texto del domicilio y botón (aventureros y nómadas) | `vbox_domicile_button` | Solo el texto | Intro abre el domicilio (hoja `domicile`) |
| Escudo y nombre del ducado («Gran ducado de Munster») | `LandedTitleTooltip` (C). Clic: vista del título | Solo el nombre | Intro abre la vista del título y Mayús+V lee el tooltip del escudo. **Aquí el ducado es de iure y el jugador no lo posee.** El juego solo lo indica con el marco «sin titular» del escudo. El tooltip del escudo dice quién es el titular |
| Escudo y nombre del condado | Igual que el ducado | Nombre, sin Intro | Intro abre la vista del título o la vista de condado (**a comprobar** qué hace `DefaultOnCoatOfArmsClick` con un condado) |
| «Desarrollo: 9» | `county_development_tooltip_container` (C): cabecera, efectos o «no afecta a tu gobierno», progreso y **desglose del cambio** (D) | Mayús+V: efectos y progreso | El desglose del cambio y el caso «el desarrollo no afecta a este gobierno» (`COUNTY_DEVELOPMENT_IGNORED_DESC`) |
| «Control: 100 %» | `county_control_tooltip_container` (C): cabecera, efectos y **desglose del cambio mensual** (D) | Mayús+V: nivel y efectos | El desglose del cambio |
| Tarjeta de la posesión: «Tralee - Castillo», con imagen de fondo decorativa | `holding_tooltip_click` (C). Clic: vista de la posesión | Lo lee e Intro abre la vista | — |
| Corona de capital | `REALM_CAPITAL_TOOLTIP` (B′): concepto de capital del señorío | «capital» | La descripción del concepto, como mucho en Mayús+V |
| Oro 3,0 | `Holding.GetTaxTooltip` (A) | «Oro 3,0» | **Su tooltip.** Hoy Mayús+V da `Holding.GetTooltip`, que es otro texto y no el que muestra el juego sobre la cifra |
| Levas 226 | `Holding.GetLeviesTooltip` (A) | «levas 226» | Su tooltip |
| Trueque (si lo hay) | `Holding.GetBarterGoodsIncomeTooltip` (A) | La cifra | Su tooltip |
| Construcción en curso | `MY_REALM_WINDOW_BUILDING_CONSTRUCTION_TT` (B): edificio, efectos, tiempo restante y descripción | `GetStatusText` | Su tooltip, rearmado con `HoldingItem.GetConstructionBuilding` |
| «Se puede construir edificio» | — | Lo lee | Ningún atajo lleva a construir: Intro abre la vista de condado, y allí sí hay construcción (0.5.2) |
| «Posesiones vacías: 2» y sus filas | Plegable. Cada fila con `holding_tooltip_click` | Completo, con terreno | — |

### Pie «Tus ingresos»

| Elemento visible | Tooltip nativo | F2 hoy | Falta |
|---|---|---|---|
| Cabeceras Vasallos, Tributarios y Dominio | **Dominio** tiene `Character.GetDomainLimitTooltip` (A): «Límite de dominio: N de M» y sus causas | Solo «Límite de dominio superado» cuando se supera | Una fila propia, «Límite de dominio: 1 de N», con su tooltip en Mayús+V. Es información de primera para decidir si conquistar o conceder |
| Iconos de oro y levas | `MY_REALM_WINDOW_TAXES`/`LEVIES` (B′): solo el nombre | — | No hace falta |
| Cada celda (0,6 · 0,0 · 3,3 · 8 · 0,0 · 226) | `widget_gold_breakdown_tooltip` sobre su `ValueBreakdown` (C + D): de dónde sale cada cifra | Mayús+V sobre Oro da el balance del tesoro, no el desglose de la ventana. Levas no tiene detalle | El desglose de cada origen (vasallo a vasallo, posesión a posesión) |
| «Al señor feudal: …» (con señor) | `tooltip_my_realm_to_liege` (C): «Impuestos a tu señor» con desglose y la nota del arrendamiento teocrático | Las cifras | El desglose |
| Botones de contrato (con señor o soberano): modificar el contrato, contrato administrativo, contrato tributario y dejar de pagar tributo | `GetPlayerInteractionTooltip(…)` (A). Clic: la interacción | **Nada** | Filas con Intro o Ctrl+Intro. Si no están disponibles, «No disponible» y el motivo en Mayús+V (convención de 0.6.8). Ya existe la hoja `vassal_contract` (`interaction_modify_vassal_window.gui`). **A comprobar** si cubre la variante que se abre desde el vasallo |

## 4. Pestañas sin lectura

### Súbditos

Contenido nativo (`vbox_my_realm_subjects_top` y `_body`):

- **Cabecera**: opinión media de los vasallos (`MY_REALM_WINDOW_VASSAL_OPINION` con su tooltip), temor (con
  `GetDreadBreakdown`), límite de vasallos («N/M», aviso si se supera y `GetVassalLimitTooltip`), y número de vasallos por
  postura (`GetAllVassalStances`, con un tooltip por postura).
- **Filtros** de gobierno y de postura (`GetGovernmentTypeFilters`, `GetVassalStanceFilters`) y el interruptor de lista
  compacta. Las directivas masivas tienen `visible = no` y el texto «WORK IN PROGRESS» en el juego: se dejan fuera.
- **Tres listas**: vasallos poderosos, tributarios y el resto de vasallos (`CharacterSelectionList`, que se construye tarde:
  `IsBuildingList`). Si no hay ninguno, `MY_REALM_WINDOW_SUBJECTS_NO_SUBJECTS`.
- **Tarjeta** `widget_vassal_list_item` (`shared/lists.gui`): nombre, relación (`EXTENDED_RELATIONS_TOOLTIP`), obediente o
  desobediente (`widget_obedience_tooltip`), tamaño del señorío (`REALM_WINDOW_SIZE_TT`), directiva (interacción e icono, cada
  uno con su tooltip), «vasallo poderoso», lealtad del título (`MRW_TITLE_ALLEGIANCE`), posición (`SUBJECT_STANDING` y su
  tooltip) y grupo de contrato. Botones: modificar el contrato (y su variante administrativa), asignar a una circunscripción
  fiscal (administrativos) y, en tributarios, probabilidad de dejar de pagar y liberar tributario.

Propuesta, con el patrón de tres líneas de `courtier_item` (0.6.5) y de los candidatos de matrimonio (0.5.12):

| Línea | Texto | Mayús+V |
|---|---|---|
| 1 | Nombre, relación, opinión, obediente o desobediente, «vasallo poderoso», directiva vigente | Relación completa, opinión desglosada (como F1), tooltip de obediencia y de la directiva |
| 2 | Señorío: título principal, tamaño, impuestos y levas que te aporta (`GetVassalInfo`) | Tamaño del señorío y desglose de lo que aporta |
| 3 | Contrato: grupo, posición y lealtad del título. En tributarios, la probabilidad de dejar de pagar | Tooltips de posición, lealtad y probabilidad |

Intro abre F1 desde cualquier línea y Mayús+Intro el menú de interacciones (ya existen). Ctrl+Intro modifica el contrato,
que abre la hoja `vassal_contract`. Las acciones que no se pueden usar dicen el motivo. Categorías: «Súbditos» (cabecera y
posturas), una por lista no vacía y «Ordenar y filtrar», con un filtro por línea como en 0.6.10. **A comprobar**: los
filtros de gobierno y postura son desplegables propios de esta ventana. No hay que dar por hecho que encajen en
`character_list_controls.filters` sin comparar su tipo de datos.

### Leyes

Contenido nativo (`vbox_my_realm_laws_body`):

- **Barra de votos** de los vasallos poderosos (a favor y en contra) o del kurultai (nómadas), con su descripción.
- **Leyes del señorío** (`GetRealmLaws`, un grupo por ley): ley vigente (`MY_REALM_WINDOW_LAW_NAME_AND_LEVEL`) y sus niveles,
  cada uno como botón `GuiLaw.Enact` con `pass_law_tooltip` (coste, efectos y requisitos). Los nómadas usan otra variante
  (`mandala_laws`, dominio nómada).
- **Leyes de sucesión** (orden, género, política imperial y eclesiástica) con «Cambiar», que abre `succession_law_change`
  (**sin hoja**), o `GetCanChangeTooltip` si está deshabilitado.
- **Votar** en tu título principal y **leyes de sucesión por título** (`GetTitlesCanVote`), que abren `title_election` (con
  hoja desde 0.5.9).
- **Leyes provinciales** (administrativos) y **presupuesto del tesoro** (`treasury_budget_change`, **sin hoja**).

Propuesta, con el patrón de filtros de 0.6.10: cada grupo en una línea, «Autoridad de la corona: limitada», y Mayús+V con el
tooltip de la ley vigente. Intro despliega los niveles; cada uno dice si es el vigente, si se puede promulgar y su coste.
Mayús+V da `pass_law_tooltip`. Promulgar va con Ctrl+Intro, porque gasta recursos y cambia el estado: antes de ejecutar
`GuiLaw.Enact`, comprobar si el juego pide confirmación (y si la hoja `game_dialog` la lee) o la aplica directamente.
Votar y las leyes por título abren la hoja de elección. «Cambiar» la ley de sucesión y el presupuesto avisan que su ventana
no tiene lectura.

### Sucesión

Contenido nativo (`vbox_my_realm_succession_body_top` y `vbox_succession_content_default`):

- **Heredero jugable** (`MRW_YOUR_PLAYER_HEIR`), o el texto de sin heredero; quién lo prefiere por postura de vasallo; y
  **Designar heredero** (`OpenGameView('designate_heir')`, **sin hoja**, con `MRW_DESIGNATE_HEIR_TT`).
- Aviso «tu heredero jugable no es el heredero de tu título principal».
- **Títulos que heredará** el heredero (`GetMyPartitionShare`).
- **Títulos que se perderán** (desplegable `GetTitleSuccession`): por heredero, «no es de tu dinastía», títulos repartidos,
  excepciones y títulos que exige el gobierno, cada escudo con su tooltip.
- **Excepciones** (`GetSuccessionExceptions`): título, sus leyes (`GetTitleLawsTooltip`) y su heredero.
- **Línea de sucesión** (`GetLineOfSuccession`): nombre ordenado, relación con `EXTENDED_RELATIONS_TOOLTIP`, rasgos y
  «preferido por».
- **Kurultai** (nómadas): estable o caótico con su tooltip, electores, votos y el heredero preferido.

Propuesta: categoría «Heredero» (heredero, quién lo prefiere, aviso, Designar), «Títulos» (heredados, perdidos agrupados por
heredero y excepciones; Intro sobre un título abre su vista) y «Línea de sucesión» (personas: Intro abre F1, Mayús+Intro el
menú, Mayús+V la relación y la opinión). El kurultai sustituye a «Heredero» cuando existe. Son listas de un solo nivel, salvo
los títulos perdidos, que son dos (heredero y títulos): encajan en `Rows` y `NestedRows` del motor sin piezas nuevas.

## 5. Convenciones de las hojas recientes que F2 debería adoptar

1. **Mayús+V lee los tooltips del juego, no un texto propio.** Si una línea muestra varios valores con tooltip, se leen
   todos, en el orden de la línea (cortesanos, 0.6.5). Esto afecta a la posesión (oro, levas, trueque, construcción), a
   las celdas del pie y al rango (gobierno y ley).
2. **Intro hace lo mismo que el clic nativo.** Escudo: vista del título. Posesión: su vista. Persona: F1. Botón: su
   callback. Hoy el ducado, el condado, el título principal y la diarquía no tienen Intro.
3. **Ctrl+Intro para las acciones que cambian el estado o tienen coste**, con la confirmación del juego cuando la hay:
   promulgar leyes, modificar contratos, dejar de pagar tributo.
4. **«No disponible» con el motivo en Mayús+V** (0.6.8), en botones de contrato, leyes y Designar heredero.
5. **Desgloses con Intro** (`breakdown_parts`, 0.5.2 y 0.6.6) para control, desarrollo y cada origen de ingresos.
6. **Ventana sin hoja**: avisar «Su ventana aún no tiene lectura; Escape la cierra» (F1, 0.5.13) en diarquía, Designar
   heredero, cambiar la ley de sucesión y presupuesto.
7. **Listas de personas en tres líneas** (0.5.12, 0.6.5) y **ordenar y filtrar** en una categoría, con un filtro por línea,
   Inicio/Fin y X para restablecer (0.6.10).
8. **Poca verbosidad**: el primer elemento ya identifica la ventana; las pistas de acción («Intro: abrir el título») solo
   donde Intro no es evidente, como hace la vista de título.

## 6. Riesgos técnicos

- **El Dominio tiene tres niveles y `NestedRows` solo dos.** `DomainTree` ya admite `action_button` en cada fila, así que
  Intro sobre el escudo del ducado o del condado es barato. Lo difícil son los desgloses. Desplegar uno con Intro dentro del
  árbol exigiría un cuarto nivel en `DomainTree`, con sus marcas `/last` y `/next`. La alternativa barata es leerlo
  **aplanado en Mayús+V** (la lista entera del desglose seguida). Es una decisión del jugador (punto 1 de la sección 8).
- **Objetos nulos y `Select_CString` sin cortocircuito**: el heredero (sin heredero), el señor (independiente), la construcción
  (sin obra en curso), `GetHouseRelationWith`, la ley del señor. Cada dato que pueda faltar necesita su `Variant` o su
  contenedor perezoso (`lazy`), no un `Select_CString`. En 0.6 un nulo cerró el juego.
- **Listas diferidas** (`IsBuildingList`) en Súbditos: el mismo rellenado diferido que Cortesanos.
- **Contextos de localización**: lo que use `Character` o `HoldingItem` se rearma con funciones (tipo B).
- **Tamaño de la GUI**: F1 pasó de 1,18 a 1,9 MB con los filtros. Tres pestañas nuevas con listas de tres líneas y filtros
  pueden alargar la apertura de F2. Medirlo en cada fase.
- **Pestañas por la variable `bookmark`**: las categorías nuevas deben llevar `tab=` y no tomar el foco al crearse (regla de
  0.4.1: el ciclo corre una vez al crearse aunque no sea visible).
- **Promulgar leyes** tiene efectos de juego reales e inmediatos: no ejecutarlo sin saber si hay confirmación.

## 7. Fases propuestas

| Fase | Contenido | Tamaño |
|---|---|---|
| **A. Dominio fiel** | Escudos con Intro y Mayús+V (título principal, ducado, condado). Ley del señorío y gobierno en Resumen. Tooltips de oro, levas, trueque, capital y construcción en la posesión. Control y desarrollo completos (aplanados o desplegables). Fila del límite de dominio. Desglose de las celdas del pie y del pago al señor. Botones de contrato del pie. Diarquía con Intro y aviso. | Pequeño o mediano, sin piezas nuevas del motor |
| **B. Leyes** | Grupos en una línea, niveles desplegables, `pass_law_tooltip`, votos, Votar y leyes por título hacia la hoja de elección, y Ctrl+Intro para promulgar (tras comprobar la confirmación) | Mediano |
| **C. Sucesión** | Heredero, títulos heredados y perdidos, excepciones, línea de sucesión con F1, kurultai | Mediano |
| **D. Súbditos** | Cabecera, posturas, tres listas en tres líneas, acciones de contrato y ordenar y filtrar | Grande (como cortesanos más filtros) |
| **E. Ventanas hijas sin hoja** | Designar heredero, cambiar la ley de sucesión, diarquía y presupuesto | Una entrega por ventana |

Cada fase se prueba en el juego antes de pasar a la siguiente: `reader.jsonl`, `error.log` y `console.cpp:1245` en
`debug.log`.

## 8. Decisiones del jugador

1. **Desgloses dentro del Dominio** (control, desarrollo): ¿aplanados en Mayús+V (barato, fiel al tooltip) o desplegables con
   Intro como en la vista de condado (coherente, más caro: un cuarto nivel en el árbol)?
2. **Intro sobre el condado**: ¿vista del título del condado (lo que hace el escudo) o vista de condado (lo que hace la
   posesión capital)?
3. **¿Decir que un ducado del Dominio no es tuyo?** Por ejemplo, «Gran ducado de Munster, de iure». El juego solo lo muestra
   con el marco del escudo.
4. **Orden de las fases**: la recomendada es A, B, C y D. Súbditos es la más útil con vasallos, pero también la más grande.
5. **Súbditos**: ¿tres líneas por vasallo, como cortesanos, o una sola línea con el resto en Mayús+V?
6. **Leyes**: ¿promulgar desde F2 con Ctrl+Intro, o de momento solo leer?
7. **Tooltips de las pestañas** («Tus posesiones y domicilios»): ¿leerlos o dejarlos fuera por verbosidad?
8. **Límite de dominio**: ¿fila propia en Ingresos o dentro de la fila de oro?
