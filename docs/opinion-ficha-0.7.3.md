# Opinión hacia ti en la ficha de personaje (F1) — 0.7.3

Pedido del jugador (6 de noviembre de 2026, una captura de la ficha de Jarl Ivar «el Deshuesado»): «¿Tiene en algún lugar la opinión
hacia mí? En el mod no la encuentro».

Estado: **probado por el jugador (run 258d1d40, 6 de noviembre de 2026); sin errores del mod.**

## Lo que muestra el juego

* La ventana de personaje dibuja bajo el retrato principal (`portrait_character_view_main`, `game/gui/shared/portraits.gui:1456`, bloque
  `opinion_box`) el recuadro `portrait_opinion`: la opinión del personaje hacia el jugador (`GetOpinionOf( GetPlayer )`, −29 en la captura),
  visible solo si el personaje es válido, está vivo y no es el jugador. Su tooltip es el desglose (`GetOpinionHeadingText`,
  `GetOpinionBreakdownText`) y lleva el icono de temor (`ShouldShowDreadEffectIcon`, `GetPlayerDreadEffectTooltip`).
  `window_character.gui:411` solo añade el icono de postura de vasallo dentro de ese recuadro.
* El mismo número sale en el tooltip del nombre y en el panel de jugadores fijados.

## Lo que leía el mod

La hoja F1 (`tools/character_sheet.py`) daba «Opinión hacia ti» y su desglose para cada persona de sus filas (cónyuge, herederos, señor,
familia, relaciones, súbditos, cortesanos, Diplomacia), pero nunca para el personaje de la ficha: la Identidad de Ivar decía «Jarl Ivar
«el/la Deshuesado» de las Suðreyjar. 23 años» (reader.jsonl de la sesión 46df2348).

## Cambio

* El primer elemento de Identidad (`name`) termina en «. Opinión hacia ti: -29» cuando el personaje está vivo y no eres tú, la condición
  del recuadro nativo (`OWN_OPINION`, con el mismo `opinion()` de las demás personas). Al abrir la ficha se oye «Identidad. Jarl Ivar …
  23 años. Opinión hacia ti: -29».
* Mayús+V en ese elemento: la fecha de nacimiento o muerte, como antes, más el desglose del juego («Opinión de Ivar sobre ti: …» con sus
  causas, `breakdown()`) y, si hay icono de temor, su tooltip (`OWN_DREAD`).
* Tu propia ficha y la de un muerto no cambian.

## Comprobación

* `test_character_sheet.SheetTests.test_other_character_says_opinion_of_you_with_breakdown_and_dread`: texto, desglose, temor y personaje
  muerto. Módulo `test_character_sheet` (39) y las pruebas de versión (`test_neighbors_sheet`, `test_station_probe`,
  `test_interaction_menu_outliner`).

## Prueba del jugador (run 258d1d40)

* Ficha de Jarl Ivar: «Jarl Ivar «el/la Deshuesado» de las Suðreyjar. 23 años. Opinión hacia ti: -29», el mismo valor que Jugadores fijados.
  Mayús+V: «Nacimiento el 7 feb 845. Opinión de Jarl Ivar sobre ti: asuntos exteriores: +5 / Aceptación cultural: -15 / Insularismo es
  Hostil: -20 / Diplomacia personal: +1 / Ferviente (virtud): +10 / Indulgente (pecado): -10».
* Ficha de Jarl Halfdan, abierta desde la Diplomacia del jugador: «… 40 años. Opinión hacia ti: -29» y su desglose con Mayús+V.
* Ficha propia (Cacique Cathalán): «… 41 años.», sin opinión; Mayús+V solo la fecha.
* Sin `console.cpp:1245` ni errores del mod en `error.log`. Los ocho `Data error in loc string 'OPINION_REASON_HOUSE_RELATION'` salen del
  desglose de Halfdan (en la fila de familia, que ya existía, y en Identidad) y son del juego: la traducción española usa
  `[HOUSE_RELATION_LEVEL.GetName]`, que no existe en ese contexto (la inglesa, `[HOUSE_RELATION.GetLevel.GetName]`), y por eso se oye
  «Dál Fiatach-Hvitserk es (relación de casa): 0» sin el nivel. El tooltip nativo da el mismo error.
* Las repeticiones de «Pistas, 3 sin leer…» de las 22:02:36 son once Re Pág seguidos en la primera categoría: comportamiento esperado.

## Cierre de CK3 al arrancar (no es del mod de 0.7.3)

Antes de esta prueba CK3 se cerró tres veces seguidas al cargar (06:32–06:35, excepción `0xc0000409`) y la compañera murió con
`MemoryError` en `stream.read`. Windows registró «low virtual memory» (evento 2004) con ck3.exe en 12,6, 19,8 y 26,0 GB de memoria
comprometida; el archivo de paginación es fijo de 8 GB (`D:\pagefile.sys`) y el límite de 40 GB. No es nuevo: hay eventos iguales con
CK3 desde el 22 de octubre (unos 15 GB) y desde el 30 de octubre (23–26 GB), con cierres `0xc0000409` el 18, 23, 28 y 30 de octubre y el 5 de
noviembre (0.7.2). El GUI generado de 0.7.3 solo crece 1,5 KB respecto a 0.7.2. Por investigar: si el aumento de memoria de CK3 entre el
22 y el 30 de octubre sigue al tamaño del GUI generado (93 MB en 0.7.2).
