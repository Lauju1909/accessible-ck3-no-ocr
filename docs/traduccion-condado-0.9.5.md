# 0.9.5: traducción de la vista de condado

Pedido del jugador (6 de diciembre de 2026, «Si. Haslo así.»): traducir ya la vista de condado y dejar para otra tarea la reducción de las dos expresiones gigantes de su cursor. Sigue a [traduccion-hojas-0.9.4.md](traduccion-hojas-0.9.4.md) con el mismo mecanismo: frases traducidas al final de la generación.

## Por qué esperaba y por qué ya no

En 0.9.3 la vista de condado se dejó fuera (`gui_text.UNTRANSLATED_OUTPUTS`) por el fallo de `test_expression_budget`: dos `onclick` de su cursor miden 478.066 y 447.619 caracteres, con un límite de 128 KB. El límite viene de 0.7.14, cuando dos expresiones de 1,1 MB en el HUD llevaron la memoria de arranque de CK3 a 28,8 GB.

Medido en la generación de 0.9.4, antes de traducir:

- Las dos expresiones no llevan ni un texto. Sus unos 3.400 literales son técnicos: la variable del cursor, claves de fila, números con tipo y `'no_buildings'`, que aparece 1.204 veces en la mayor.
- Su tamaño viene de Distritos (0.9.0). Las 8 casillas fijas de distrito tienen 6 estados cada una (48 filas, [county_sheet.py](../tools/county_sheet.py) `DISTRICTS`). Cada condición de visibilidad repite las de la posesión (`WITH_DISTRICTS`, `NO_BUILDINGS`), y el cursor, para saltar a la siguiente fila visible, encadena las condiciones de todas las que vienen detrás: crece con el cuadrado del número de filas.
- Con las frases que ya existían, el paso final cambia 41 frases del archivo. El archivo crece 1 KB y las dos expresiones no cambian.
- Las dos expresiones están en el juego desde 0.9.0 y el jugador ha usado la vista de condado desde entonces sin quedarse sin memoria. La memoria de arranque no se ha vuelto a medir.

Traducir no las agranda, así que la traducción no tiene que esperar a reducirlas. Reducirlas sigue pendiente: el fallo de `test_expression_budget` no cambia.

## Qué se traduce

177 frases nuevas en `tools/gui_phrases_english_county.py` (total 1915), de las tres hojas que viven en `window_county_view.gui`:

- **Condado** (`county_sheet`, AACCO1): categorías, resumen (relación con el condado, de iure, asaltos, ocupación, rebaño), estadísticas y modificadores (control, opinión popular, facciones, cultura y fe, fertilidad, invierno, peste, estación de la estepa, límite de suministros, lugar sagrado, leyenda, acantonamiento), baronías, posesión seleccionada (titular, arrendatario, fijar en la barra lateral, capitales, arrendamiento, impuesto, fuerte, arrasar, posesión en construcción) y las casillas de distrito.
- **Construcción** (`county_building_sheet`, AACCB1): distrito, edificio, distritos y edificios posibles, costes, tiempos, construir, poner en cola, mejorar, cancelar, reconstruir y reemplazar.
- **Tipo de posesión** (`holding_type_sheet`, AACHY1).

Los términos salen de la localización inglesa del juego (`tests/translation.game_texts`): Holding District, Resource District, Trade Post, Duchy District, Special District, Great District, Entrepôt District, Lessee, De Jure, Holy Site, Winter Severity, Plague Resistance, Steppe Season, Supply Limit, Popular Opinion, Holding Type. Las teclas siguen `KEYS.md`: Enter y Ctrl+Enter. «Edificio especial» y «Gran edificio», que el mod decía para las casillas especial y grande, pasan a los conceptos del juego (Special District, Great District).

## Cambios de código

- `tools/gui_phrases_english_county.py`: el diccionario nuevo, fusionado por `gui_phrases_english._merge`.
- `tools/gui_text.py`: `UNTRANSLATED_OUTPUTS` queda vacío; el mecanismo se conserva.
- `tests/test_translation.py`: la vista de condado entra en `TRANSLATED_OUTPUTS`, y la prueba que exigía que no tuviera frases pasa a exigir que las tenga y que las dos expresiones gigantes sigan sin ninguna (`test_county_view_is_translated_and_its_cursor_does_not_grow`). El módulo nuevo queda exento de la guarda de fuentes.
- `tests/translation_pending.json`: de 461 a 325 textos. Quedan en los módulos del condado las piezas con que se montan las frases (por ejemplo, «Distrito de recursos» antes de `': '`) y las descripciones de atajos del manifiesto.
- Versión 0.9.5.

## Comprobaciones previas

- **Comparaciones**: en la vista de condado, las frases solo aparecen dentro de `EqualTo_string(…, '')`, que comprueba si un detalle está vacío para decir «Sin información adicional». Traducido, el detalle sigue sin estar vacío.
- **Compañera**: no reconoce ninguna de estas frases ni lee de forma especial AACCO1, AACCB1 o AACHY1.
- **Otras ventanas**: leen variables de la vista de condado (cursores, buzones), pero ninguna compara su texto (ya comprobado en 0.9.4).
- `translate_gui.py` sobre la vista de condado no deja ninguna frase sin traducir.

## Pruebas

- Módulos afectados: `test_translation`, `test_county_sheet`, `test_county_building_sheet`, `test_expression_budget`, `test_front_menus`, `test_interaction_menu_outliner`, `test_neighbors_sheet` y `test_station_probe` (127 pruebas, 191 s). Solo falla `test_expression_budget`, con el fallo previo y los mismos tamaños que antes de traducir (447.619 y 478.066).
- Las pruebas de las hojas del condado siguen leyendo en español: el entorno de `GuiEvaluator` resuelve las claves `AAC_` en español por defecto.
- Sin ejecutar: la suite completa y `test-dev-install.ps1`.

## Prueba del jugador (sesión 9e007f78)

Con el juego en inglés, la vista de condado y la construcción hablaron en inglés: resumen, de iure, estadísticas y modificadores, baronías, posesión seleccionada, distritos, edificio, niveles, costes («Next level cost: Gold. 100 (you cannot afford it)»), poner en cola y reemplazar. Sin errores de transporte ni claves sin resolver; `error.log` solo con líneas del juego. No se probaron el tipo de posesión, arrasar, las capitales ni una obra real.

## Corrección: los nombres de los atajos

0.9.3 y 0.9.4 daban como pendientes «los nombres de los atajos y las instrucciones del manifiesto, que lee la compañera». No es así: son el campo `shortcuts` del contrato de cada hoja en `aac-manifest.json` (por ejemplo, «Izquierda/Derecha (baronía anterior o siguiente)»), una descripción interna que la compañera no lee. El jugador no los encontró en el juego. Lo que queda en `translation_pending.json` tampoco llega a la voz: descripciones de contrato, mensajes de diagnóstico que van a `reader.jsonl` y piezas de frases ya traducidas.

## Pendiente

- Reducir las dos expresiones del cursor de la vista de condado por debajo de 128 KB (por ejemplo, calculando una vez la visibilidad de cada fila en una variable). Las dos del cursor de la construcción están justo por debajo (126.846 y 121.894).
- El instalador en inglés.
- La prueba de la vista de condado con el juego en español, y en inglés el tipo de posesión, arrasar, las capitales y una obra real.
