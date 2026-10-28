# Mi señorío (F2): pestañas Sucesión y Súbditos — 0.6.15

Pedido del jugador (28 de octubre de 2026, tras la prueba de Leyes en 0.6.14): continuar con el resto de las vistas de F2. Ctrl+4 (Sucesión) y
Ctrl+2 (Súbditos) dejan de decir «Lectura pendiente»; con ellas las cuatro pestañas de Mi señorío tienen lectura (fases C y D de
[plan-mi-senorio-f2-pestanas.md](plan-mi-senorio-f2-pestanas.md)). El plan preveía una entrega y una prueba por fase; el jugador pidió ambas a la vez,
así que van en la misma versión, en dos módulos independientes.

Estado: **implementado y comprobado técnicamente; primera prueba del jugador revisada (ver más abajo)**. `tests/test_realm_sheet.py` (44 pruebas, 16 nuevas), `test_sheet_engine`,
`test_main_tab_sheets`, `test_suggestions_panel`, `test_courtier_item`, `test_title_sheet`, `test_county_sheet`, `test_marriage_sheet`, `test_court_sheet`,
`test_character_sheet` y las tres pruebas de versión con generación completa. Código: `tools/realm_succession.py`, `tools/realm_subjects.py`; una opción
nueva del motor, `NestedRows(child_lazy=True)`. GUI de F2: 1,08 MB → 1,95 MB.

## Revisión previa (registro de la prueba de 0.6.14)

`reader.jsonl` (sesión 5be88b0f) y `error.log`: sin errores del mod ni `console.cpp:1245`; los únicos errores son del juego (escena de corte con un personaje
sin id). En esa sesión Ctrl+4 y Ctrl+2 decían «Pestaña Sucesión/Súbditos. Lectura pendiente.» (el último «Súbditos 1» era la ficha F1 del alcalde de Corcaigh,
otra hoja).

## Sucesión (Ctrl+4)

Orden de la ventana nativa (`vbox_my_realm_succession_body_top`, `vbox_succession_content_default` y `vbox_succession_content_kurultai`). Una categoría por
bloque (Re Pág/Av Pág):

| Categoría | Filas | Mayús+V | Intro |
|---|---|---|---|
| **Heredero** | «Al morir, pasarás a controlar a tu heredero jugable»; el heredero («Heredero jugable: Brian, 20 años, Tu hijo, opinión +40. Preferido por Conservadores»); «Nombrar heredero» (con su disponibilidad); aviso «X no es tu heredero principal» (solo vasallos que no son de mérito, con la condición exacta de la ventana); sin heredero, «No tienes heredero. La partida terminará cuando mueras» | Relación, opinión desglosada, iconos del retrato y quién lo prefiere; en «Nombrar heredero», `GetDesignateTooltip` | Ficha del heredero (Mayús+Intro, su menú). Nombrar heredero **no abre nada** (ver Riesgos) |
| **Títulos de la sucesión** | «Títulos heredados de <ley> del reino» y cada título; «Títulos perdidos en la sucesión: N», cada heredero con sus títulos de reparto como hijos, «Condados perdidos por el tipo de posesión» (con la advertencia del juego) y sus condados; «Títulos con sus propias leyes de sucesión», cada excepción con su ley y su heredero | Tooltip del escudo del título | Abre la vista del título (`DefaultOnCoatOfArmsClick`, hoja `title`) |
| **Línea de sucesión** | Cada persona de la línea (nombre, edad, relación, opinión, iconos del retrato y «Preferido por …»); solo con `HasSingleHeir` | Orden, relación, opinión desglosada y tooltips de los iconos | Ficha |
| **Kurultái** (gobernantes nómadas) | «Sucesión estable/caótica», «Tu sucesor preferido», «¡Sucederá una consecuencia al azar!», «Nombrar heredero», votos; los electores en la categoría «Kurultái» | `GetStatusTooltip` y los textos de cabecera y pie del tooltip del juego | Ficha del sucesor o del elector |

Con kurultái (`KurultaiSuccession.IsValid`) la ventana oculta el bloque normal del heredero y el contenido por defecto; la hoja hace lo mismo (las filas normales
de Heredero, la línea de sucesión y los títulos perdidos exigen `Not(IsValid)`).

### Nulos (lo que puede cerrar el juego)

El heredero, el titular de un reparto y el heredero de una excepción pueden ser nulos. Todo dato suyo se lee dentro de un `datacontext` que solo existe con ellos:
`Scalar(context=GetPlayerHeir, lazy=True)` condicionado a `HasHeir`; los repartos con `visible='Character.IsValid'` (un heredero sin ficha válida no tiene fila: la cabecera
sigue contando todos los títulos perdidos con `GetNumTitlesLost`); las excepciones con dos `Variant` (con y sin `Title.GetHeir.IsValid`). La condición de «no es tu
heredero principal» llama a `GetPrimaryTitle.GetHeir` solo como condición, como la ventana. `test_without_an_heir_nothing_about_them_is_evaluated` usa un heredero
nulo que solo tiene `IsValid` y `Self`: cualquier otro acceso es un error de la prueba.

### Decisión: «Nombrar heredero» solo se anuncia

`window_succession_designate_heir.gui` tiene un `button_primary` que hereda Intro (`shared/buttons.gui`) y se habilita con `DesignateHeirWindow.CanDesignate`. La
ventana es una `CharacterSelectionList` con selección (`is_selected`) y no se ha podido descartar que `CanDesignate` sea verdadero al abrirla. F2 no cede el foco
ante ventanas sin hoja, así que una segunda pulsación de Intro podría designar a alguien sin que el jugador lo sepa: el mismo riesgo que el presupuesto del tesoro
(0.6.14). La fila dice «Nombrar heredero. No disponible» o «Se puede, pero su ventana aún no tiene lectura y la hoja no la abre», con el tooltip del juego en Mayús+V.
**Siguiente paso razonable**: una hoja propia para `designate_heir` (lista de candidatos con selección y «Designar» con Ctrl+Intro).

### Lo que no se lee

- Rasgos de cada persona de la línea de sucesión (`GetTraitArrays`): Intro abre su ficha.
- Los títulos de excepción y de gobierno requerido de cada heredero se resumen: las excepciones salen completas en su propia lista; los de gobierno requerido, como hijos de su fila.
- Retratos y el desplegable de «Títulos perdidos» (siempre desplegado).

## Súbditos (Ctrl+2)

Orden de la ventana nativa (`vbox_my_realm_subjects_top` y `vbox_my_realm_subjects_body`; tarjeta `widget_vassal_list_item` de `shared/lists.gui`). Cuatro categorías,
y **Ingresos** (el pie nativo, compartido con Dominio) sigue después de ellas:

| Categoría | Contenido |
|---|---|
| **Súbditos** | «No tienes súbditos» (si no hay); «Opinión de vasallos: N» (Mayús+V: la explicación y el desglose); «Temor: N» (desglose); «Límite de vasallos: A de B» con «Superado» (tooltip del límite); «Posturas de los vasallos» y una fila por postura que tenga vasallos («Leal: 2»; Mayús+V: su opinión, el número y las fuentes); aviso del filtro de gobierno activo |
| **Vasallos poderosos: N**, **Tributarios: N**, **Vasallos: N** | Cada súbdito en **tres líneas siempre desplegadas** (decisión del jugador), con «n de m» al final de la primera |

Las tres líneas de un súbdito:

| Línea | Texto | Mayús+V | Ctrl+Intro |
|---|---|---|---|
| 1 | Nombre, relación, postura (solo vasallos), obediente o desobediente, opinión e iconos del retrato (sin los que repite la categoría), directiva vigente | Relación, opinión desglosada, tooltips de los iconos, postura, directiva y su tooltip | **Dar directiva** (`give_vassal_directive_interaction`), solo vasallos; si no se puede, dice el motivo del juego |
| 2 | Señorío: título principal, tamaño (no barones), y lo que te paga (oro, levas, piedad, rebaño, trueque, según las razones del contrato); aviso si no eres su señor de iure | `REALM_WINDOW_SIZE_TT` rearmado y el aviso | **Liberar tributario** (`release_tributary_interaction`), solo tributarios |
| 3 | Contrato: su grupo; en feudales, las obligaciones de impuestos y levas; en tributarios, la posición y la probabilidad de dejar de pagar; la lealtad del título; en clanes, la circunscripción fiscal | Tooltips de la posición, del cese de pago y de la lealtad | **Modificar el contrato** (feudal, administrativo, nómada o de tributario, la primera interacción válida) |

Intro abre la ficha desde cualquier línea; Mayús+Intro, el menú. Las tres interacciones del juego abren sus ventanas (la hoja de interacciones y la de contratos ya
existen). **No cubierto**: la asignación de circunscripción fiscal del clan (`tax_slot_assign_vassal`, sin hoja: solo se dice si está asignada), el desglose de cada
impuesto del súbdito (`GetTaxBreakdown`; los orígenes por vasallo están en el desglose de Ingresos), la legitimidad esperada, las directivas masivas y la lista
compacta (fuera por decisión del jugador).

### Filtros de gobierno y de postura

Son desplegables propios (`MyRealmWindow.GetGovernmentTypeFilters`, `GetVassalStanceFilters`) cuyo único evento es `onselectionchanged`
(`SelectActiveGovernmentTypeFilter` no recibe argumento): a diferencia de los `CharacterListFilter` no existe función de datos que elija una opción, así que la hoja
**no puede cambiarlos**. Solo avisa del filtro de gobierno activo («Filtrando por gobierno: …»), que es el único que la ventana escribe en texto; `HasActiveVassalStanceFilter`
y `GetActiveVassalStanceFilter` figuran en `data_types` pero ningún `.gui` los usa (lección de `IsHeldBy`) y no se leen.

### Mecanismo

- Las tres listas son `NestedRows` sobre `MyRealmWindow.GetPowerfulVassals/GetTributaries/GetRegularVassals .GetList`, disponibles con `Not(IsBuildingList)`. El contexto de
  cada fila repite los tres `datacontext` de la ventana en un mismo widget: `CharacterListItem.GetCharacter`, `MyRealmWindow.GetVassalInfo( Character.Self )` y
  `MyRealmWindowVassalItem.GetContract`. Los hijos (las líneas 2 y 3) son `GetNullCharacterDataModel('(int32)2')`, como los cortesanos, y reenlazan `Character`.
- **Motor**: `NestedRows(child_lazy=True)` cuelga el productor de cada variante de línea de un contenedor visible solo con su condición (como `Rows.lazy`). La línea 3
  tiene cinco variantes (tributario; feudal o no, con y sin lealtad de título) porque las obligaciones feudales y el título de lealtad no existen en todos los contratos.
- Los tributarios no consultan postura ni directiva (`line_one(vassal=False)`).
- `test_realm_sheet.walk` admite varios `datacontext` por widget.

## Tamaño de la GUI de F2

La ventana generada pasó de 1,08 MB (0.6.14) a 1,43 MB con Sucesión y a **1,95 MB** con Súbditos (las tres listas repiten las tres líneas con sus variantes y el retrato). F1 llegó a 1,9 MB con los filtros sin problemas conocidos, pero conviene vigilar el tiempo de la primera apertura de F2; si pesara, las tres listas podrían compartir sus textos o reducirse los iconos del retrato.

## Prueba del jugador (28 de octubre de 2026, sesión fe85fce9) y correcciones

Revisado el registro (`reader.jsonl`, `error.log`, `debug.log`; sin `console.cpp:1245` ni errores del mod: solo los del juego al cargar, y los de localización de «Crear título» de la vista del título) y las dos capturas de F2. **Confirmado**: Ctrl+2 y Ctrl+4, la cabecera de Súbditos con los tooltips del juego (opinión, temor, límite, postura), el vasallo poderoso en sus tres líneas con Mayús+V, el heredero con su retrato y sus tooltips, Intro sobre el título heredado (abre la vista y Escape vuelve a la fila) y las pestañas compartiendo Ingresos. **Corregido por fidelidad a la ventana** (sin repetir la prueba):

- «Preferido por Refinado, Cazador de gloria, Provinciano,, y»: la compañera solo conocía tres iconos de postura; añadidos Fervoroso, Minoritario, Beligerante y Terrateniente menor (`companion/collection_model.py`; hace falta reiniciar la compañera).
- «Preferido por» del heredero pasa a «Preferida por» (la ventana: «Preferida por posturas vasallas»); la línea de sucesión conserva «Preferido por».
- «Títulos heredados de … del reino» → «del señorío» (el concepto del juego es *señorío*).
- Cabecera de Súbditos: «Límite de vasallaje» y «Posturas vasallas», como la ventana.
- «Nombrar heredero», Mayús+V: antepone el título del tooltip del juego, «Cambiar heredero designado».
- Línea 1 de cada súbdito: añade las cinco habilidades de la tarjeta (con sus tooltips en Mayús+V) y, en Mayús+V, la descripción de su postura (`vassal_stance_tooltip`).
- Línea 2, Mayús+V: el tamaño del señorío solo se lee si no es barón (la ventana oculta ese texto con `GetTierFrame == 2`; el vasallo de la prueba es una ciudad).
- Línea 3: sin «Contrato» como único contenido de Mayús+V (no hay tooltip en un contrato sin lealtad ni tributo: dice «Sin información adicional»).

**Sin causa en el mod**: un Mayús+V pulsado menos de 0,3 s antes de la tecla siguiente no se oyó (la revisión 21 se pisó en el buzón único del emisor, que espera 0,2 s entre mensajes); es el comportamiento conocido del transporte, no un fallo de la hoja. Los `realm_sheet_stale_rejected` son reenvíos duplicados descartados a propósito.

**Sin comprobar todavía**: Ctrl+Intro de las tres líneas, tributarios, vasallos con lealtad de título, el kurultái, la lista de excepciones y de títulos perdidos (el jugador no tiene repartos).

## Segunda y tercera prueba (28 de octubre de 2026)

Sesiones 26dd96c8, 45e6fbef y 98f9a67a: sin errores del mod. Confirmado además **Intro y Escape en las tres líneas de un súbdito** (abre la ficha y vuelve a la línea), **Ctrl+Intro sin acción** (línea 3 de una república: «No puedes modificar su contrato ahora»), el heredero con su ficha, la lista de iconos de postura sin el punto
antes de la «y» y la apertura de la ventana de la diarquía desde F2 (que en 0.6.16 tiene hoja propia, [diarquia-0.6.16.md](diarquia-0.6.16.md)).

## Riesgos y pendiente de la prueba del jugador

- Sin comprobar en el juego: la lectura de los textos con marcado (`#bold`, `@icon!`) del tooltip del kurultái y de `vassal_directive_text_and_icon`; los gobiernos nómada, de mérito y
  de aventurero; que `Character.GetVassalStance` no dé errores en vasallos poderosos de otro tipo; que `Title.GetHeir.IsValid` sea seguro en títulos sin titular.
- Ctrl+Intro sobre dar directiva, modificar contrato y liberar tributario abre la ventana de interacción del juego: comprobar que la hoja de interacciones la lee y que
  Escape devuelve a F2 en la misma línea.
- Mirar `error.log` por errores de localización del mod al abrir Ctrl+4 y Ctrl+2 por primera vez (cada fila de las listas evalúa su texto una vez al crearse).
- Los datos de nulos están cubiertos por pruebas, pero los nulos reales del juego no se han simulado más allá de `IsValid`/`Self`.
