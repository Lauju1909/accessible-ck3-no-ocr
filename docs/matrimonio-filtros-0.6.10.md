# Ordenar y filtrar en Concertar matrimonio (0.6.10)

Pedido del jugador (24 de octubre de 2026): la tercera sección debía reunir toda la ordenación y todos los filtros, y cada filtro
debía leerse en una sola línea, no con todas sus opciones una debajo de otra (Fe, Cultura y Alianza sumaban tres listas y obligaban
a recorrer mucho con Arriba y Abajo).

## Sección 3: «Ordenar y filtrar» (Av Pág)

Cabecera, «N de M personas» (o «Cargando candidatos»), Invertir orden y las cinco habilidades (movidas desde la sección 1,
que queda con participantes, candidatos y contador), los 15 filtros de `interaction_marriage.gui` y «Restablecer filtros».
Orden de los filtros: fe, cultura, alianza militar, edad, diferencia de edad, adulto, fertilidad, salud, rasgos, sexualidad,
género, prestigio, gobernante, dinastía y reclamación. `fertility_filter` está activo por defecto en el juego
(`GetFilterWithDefault`); ahora su valor se oye.

## Un filtro, una fila

Cada filtro dice su valor: «Cultura: francesa», «Fe: católica». Abajo pasa al filtro siguiente sin entrar en sus opciones.
Intro despliega sus opciones («Fe: católica. Opciones desplegadas»); solo hay un filtro desplegado a la vez (variable
`aac_mg_filter_open`). Dentro: Arriba/Abajo recorren las opciones (la activa dice «seleccionado»), Mayús+V da su descripción e Intro
la elige: se pliega, el cursor vuelve a la fila del filtro y se anuncia «Fe: protestante». Intro sobre el filtro desplegado lo pliega.
El anuncio usa el nombre de la opción pulsada, no el valor de la fila, porque el callback nativo se aplica un pulso después.
La fila no se vuelve a leer tras el aviso (la firma se ajusta al nuevo cursor).

## Mecanismo

`NestedRows(current=(condición, texto))`: un espejo oculto cuelga del padre con el modelo de opciones y, con
`trigger_on_create` y `trigger_when` sobre `IsSelected`, copia el nombre de la opción activa a `<prefijo><clave>_cur`. El texto
del padre lo lee de ahí. `toggle`/`expanded` usan la variable de filtro abierto. La pieza es común: `character_list_controls.filters`
(ahora con prefijo de la hoja) la comparten matrimonio, elección de heredero (10 filtros) y los cortesanos de F1 y de la Corte.
Se limpia al abrir y cerrar la ventana de matrimonio.

## «Ordenar por: Relevancia»

Sigue sin implementarse: la ventana nativa no declara datamodel ni callback (`dropdown_sort_characterlist` sin `datamodel`,
`CharacterListSortItem` solo tiene `GetName`; ver 0.6.5). Se ordena por habilidad y con Invertir orden.

## Comprobaciones

`test_interaction_sheets` (29), `test_vassal_election_sheets` (13), `test_courtier_item`, y `test_character_sheet`,
`test_sheet_engine`, `test_main_tab_sheets`, `test_game_contract`, `test_gui_diagnostics`, `test_house_sheet` aprobadas (129).
El arnés (`sheet_harness.settle`) ejecuta los espejos `_mir`. Sin suite completa. Pendiente de prueba física del jugador.

## Inicio, Fin y X (segunda parte, 24 de octubre de 2026)

Con tantas opciones (dinastías, rasgos, edades) el jugador pidió saltos y restablecer sin ir al botón. Prueba física anterior: sesión
`d13537e1`, sin errores de las hojas.

- **Inicio / Fin** (`Category.edges`): en ordenar y filtrar saltan al primer elemento (la cabecera) y al último (Restablecer). Con el cursor
  dentro de las opciones desplegadas de un filtro saltan a la primera y a la última opción (marcas `…/0/f` y `…/<n-1>/b`, que resuelven los
  widgets que tienen los datos).
- **X** (`Category.reset`): restablece los filtros desde cualquier elemento de la categoría y anuncia «Filtros restablecidos.» (también
  con el botón Predeterminados, que ahora dice «Intro. También X»). Fuera de esa categoría X no actúa en la hoja.
- **Cesión de teclas nativas** (`campaign_sheets.FILTER_VIEWS`, `filter_keys_gate`): mientras una hoja con ordenar y filtrar visible tiene el
  foco, se deshabilitan los receptores nativos `increase_speed_2` (X: subía la velocidad; `campaign_clock.adapt`) y `go_to_capital`
  (Inicio: llevaba la cámara a la capital; `province_navigation.adapt_hud`). Fin no tiene receptor nativo. Una prueba exige que toda
  categoría con `edges`/`reset` esté en la lista.
- **Dónde se aplica:** matrimonio, elección de heredero, cortesanos de F1 y cortesanos de la Corte (la pieza es común).

Pruebas: 259 aprobadas (matrimonio, elección, cortesanos, reloj, provincias, motor y contratos de las hojas), sin suite completa.

## Revisión de la prueba (sesión 513afd25) y corrección del aviso perdido

Inicio, Fin y X actuaron; la velocidad no cambió. Un fallo: la segunda vez que se pulsó X no se oyó «Filtros restablecidos» (la revisión 206
no llegó a `debug.log`) porque se pulsó Abajo 0,2 s después y el productor de la fila enfocada pisó el buzón antes de que el emisor enviara
el aviso. Corrección general del motor: mientras un aviso espera en el buzón (`<prefijo>said_hold`), los productores esperan; el aviso
suelta la retención al ver el buzón vacío. Prueba nueva con X y Abajo seguidos. Pruebas de hojas, reloj y provincias: 509 aprobadas.
