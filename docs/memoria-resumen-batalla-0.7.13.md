# 0.7.13: resumen de batalla otra vez en el registro, y dónde está el pico de memoria

Pedido del jugador (8 de noviembre de 2026): preparar la medición del resumen de batalla sobre 0.7.12.

**Estado:** commiteado; la hoja aporta unos 0,4 GB y el pico de arranque es del mod (secciones de mediciones más abajo).

## Qué se cambió

- `campaign_sheets.SHEETS` vuelve a llevar `battle_summary` tras `war_overview` (antes `BATTLE_SUMMARY`, fuera del registro).
- `battle_summary_sheet.REGISTRY` es el registro de campaña; ya no inserta la hoja por su cuenta.
- Pruebas: `test_sheet_engine` y `test_war_sheets` incluyen `battle_summary`; vuelve la prueba de foco de `test_suggestions_panel`.
- Paquete de referencia generado, sin instalar: `out/dev-builds/mem-0712-bs` (131 MB; `window_battle_summary.gui` de 646 KB frente a 56 KB del original; `hud.gui` de 9,0 MB frente a 8,3 MB).

## Medición prevista

Antes: 0.7.12 sin la hoja, 9,1 GB en partida; pico de arranque sin medir. Con la hoja en 0.7.11 el pico era de 26,2 GB (15,9 GB sin ella).

1. `dev_install.bat` y `start.bat`.
2. Registrar el pico de memoria física y reservada de `ck3.exe` durante el arranque y la memoria en partida.
3. Si arranca y el pico no se dispara, probar el resumen con una batalla real (lista de comprobación de `docs/resumen-batalla-0.7.11.md`).
4. Si vuelve a dispararse: volver a sacar la hoja del registro y bisecar con las variantes `mem-bs-*` y la prueba B (solo el HUD).

## Para revertir

Volver a `SHEETS` sin la entrada `battle_summary` (o `git checkout` de estos cinco archivos) y reinstalar.

## Resultado de la primera prueba (8 de noviembre, 03:17) y correcciones

Memoria: pico de memoria reservada de 28,7 GB en dos arranques seguidos; en partida 11,4-11,7 GB reservados y 8,7-9,0 GB físicos. Falta la referencia del pico de 0.7.12 sin la hoja. La hoja se leyó entera sin errores del mod.

Comparado con la ventana (capturas del jugador, Total, batalla de Breifne):

- **Redondeo.** Muertes y bajas salían 1 por encima en 6 de unas 12 cifras (249/3 frente a 2, 152 frente a 151, 62 frente a 61; campeones 6 frente a 5, 3 frente a 2). El `|0` del juego trunca; `gui_expr.whole` redondea. Nueva `gui_expr.truncated`, que pasa por milésimas exactas y no depende de cómo redondee `FixedPointToInt`, y la hoja la usa en todas sus cifras salvo la puntuación bélica (`|%0+=`, que coincidió). Hipótesis, no comprobada con los valores crudos: el resto de usos de `whole` en otras hojas podría tener el mismo desfase.
- **Nombre del campeón.** La ventana usa `Character.GetNameNoTooltip` («Bécc»); la hoja leía `GetUINameNoTooltip` («Bécc mag Airemón Dál Fiatach»).
- **Retrato del campeón.** Faltaban la opinión hacia el jugador (el número del retrato, «-66», «+31») y la calavera. Se añaden «, opinión +5» y «, muerto/muerta» (si no consta ya «Murió en esta batalla»). Domuel, el campeón enemigo de la captura, lleva calavera y la hoja no decía nada.
- **Caído.** La ventana consulta `IsKnightKilled(RegimentCombatStats.GetKnight)`; la hoja usaba `Character.Self`. Ahora se usa la misma expresión.

Pruebas: `test_battle_summary_sheet` (valores con medio punto, nombre corto, opinión y muerto), `test_sheet_engine`, `test_war_sheets`, `test_suggestions_panel` y `test_character_sheet`: 110 aprobadas. Paquete generado sin errores, sin instalar.

Sin comprobar: Eventos de Caballeros; lo que ocurre con Av Pág en la última categoría; los iconos de escudo del retrato.

## Comprobación de las correcciones (8 de noviembre, 03:45, sesión 8ee1b2b4)

Instalado con `dev_install` y arrancado con `start.bat`. Contra las capturas del jugador (batalla de Breifne):

- **Cifras de regimientos**: coinciden todas, las tuyas (Infantes ligeros 249/2, Levas 151/122, Vigmen 61/10, Campeones 31/0) y las enemigas (Arqueros 80/211, Campeones 27/0, Levas 27/282), y el orden de las filas.
- **Campeones**: Muertes y opinión coinciden con la ventana (Þegn 5 y -66, Tósti 4 y -31, Bárðr 2 y -31, Bécc 2 y +54, Guriant 12 y +31); nombres cortos. Domuel dice «opinión +11, muerto». El retrato de Domuel muestra la calavera y no un número: queda por decidir si se calla la opinión de un muerto.
- **Memoria**: pico de memoria reservada de 27,5 GB (28,7 GB en las dos sesiones anteriores); en partida 11,9 GB reservados y 9,0 GB físicos. Sin errores del mod en `error.log`, sin `console.cpp:1245` ni `protocol_error`, sin cierres.
- **Sin probar**: Eventos, Descartar, Av Pág en la última categoría, el desplegable de orden.

## Referencia sin la hoja (8 de noviembre, 03:55, sesión 77e19acf)

Instalado 0.7.12 con las versiones del último commit de `campaign_sheets.py` y `battle_summary_sheet.py` (ventana original de 56 KB) y arrancado con `start.bat`; medido con el menú principal cargado, sin cargar partida.

| Ejecución | Pico de memoria reservada | Memoria reservada | Memoria física |
|---|---|---|---|
| Sin la hoja (menú principal) | 27,1 GB | 11,6 GB | 8,9 GB (máximo 8,9) |
| Con la hoja, primera prueba (partida) | 28,7 GB | 11,4-11,7 GB | 8,7-9,0 GB |
| Con la hoja, tras las correcciones (partida) | 27,5 GB | 11,9 GB | 9,0 GB |

- **La hoja de batalla no es la causa del pico:** aporta unos 0,4 GB al pico y 0,3 GB en partida. El pico de unos 27 GB ya existe sin ella y se alcanza al arrancar, antes de cargar partida.
- **Lo de 0.7.11** (15,9 GB sin la hoja y 26,2 GB solo con su ventana) no se reproduce tras 0.7.12: probablemente la ventana, junto al `multiplayer_lobby.gui` de 36 MB, cruzaba un límite. Es una inferencia.
- **Sin medir:** el pico de CK3 sin ningún mod. No se sabe si esos 27 GB son del juego o del mod.

## Referencia de CK3 sin ningún mod (8 de noviembre, 03:59, pid 21284)

`dlc_load.json` con `enabled_mods` vacío, sin compañera; `debug.log` sin ninguna referencia al mod. Medido con el menú principal cargado, 2,5 minutos después de arrancar.

| Ejecución (menú principal) | Pico de memoria reservada | Memoria reservada | Memoria física |
|---|---|---|---|
| **Sin mod** | **10,5 GB** | 10,4 GB | 7,6 GB (máximo 7,6) |
| Mod 0.7.12 sin la hoja de batalla | 27,1 GB | 11,6 GB | 8,9 GB |
| Mod 0.7.12 con la hoja de batalla (en partida) | 27,5 GB | 11,9 GB | 9,0 GB |

- **El pico lo causa el mod, no el juego:** el juego sin mod no pasa de 10,5 GB y el mod lo lleva a 27 GB al arrancar, unos 16,6 GB transitorios que luego bajan. En régimen el mod cuesta unos 1,3 GB reservados y 1,3 GB físicos.
- **La hoja de batalla no es la causa** (unos 0,4 GB).
- **Una sola ejecución por caso.**
- **Sospecha sin comprobar:** en 0.7.11 el pico sin la hoja era de 15,9 GB y tras 0.7.12 es de 27,1 GB, así que 0.7.12 pudo subirlo (la tabla de localización de 38.709 claves por idioma, +16 MB) aunque redujo la memoria en partida. Para comprobarlo hay que instalar el paquete de 0.7.11 y medir con el mismo método.

## Referencia con el mod 0.7.11 (8 de noviembre, 04:14)

Paquete de 0.7.11 sin la hoja (`multiplayer_lobby.gui` de 35 MB) instalado con `Install-DevPayload` y arrancado con `dev-start.ps1 -NoDebug`; menú principal, sin cargar partida, unos 75 s después de arrancar.

| Ejecución (menú principal) | Pico de memoria reservada | Memoria reservada | Memoria física |
|---|---|---|---|
| Sin mod | 10,5 GB | 10,4 GB | 7,6 GB |
| **Mod 0.7.11 sin la hoja** | **28,5 GB** | 11,7 GB | 9,4 GB (máximo 10,7) |
| Mod 0.7.12 sin la hoja | 27,1 GB | 11,6 GB | 8,9 GB |

- **Se descarta la sospecha:** 0.7.12 no subió el pico; 0.7.11 ya llegaba a 28,5 GB. Los 15,9 GB anotados en la investigación de 0.7.11 no se reproducen con este método (probablemente era otra métrica).
- **El pico es del mod en su conjunto**, no de una ventana ni del vestíbulo: ni la hoja de batalla (0,4 GB) ni el cambio de 0.7.12 lo explican. Origen sin localizar.
- **En el menú el vestíbulo no cuesta:** 11,7 GB reservados con el de 35 MB y 11,6 GB con el de 2 MB. Su coste de unos 4 GB aparece al cargar la partida.

## Corrección de la referencia sin mod y medición con el mod 0.1.0 (8 de noviembre, 04:22)

**La ejecución sin mod no es comparable con las del mod en menú.** Su `debug.log` tiene `CGameState::InitPostRead` a los 18 s de arrancar: se cargó una partida (o la escena de fondo de una partida). Las ejecuciones con mod en menú (0.7.12 sin la hoja, 0.7.11) no cargaron ninguna. Con el menú sin cargar, los 10,5 GB de la tabla anterior no son un suelo del juego.

Mod 0.1.0 (`out/probe`, solo `gui/frontend_main.gui` de 207 KB), instalado a mano como mod aparte (`mod/aac-probe-010`, con `dlc_load.json` apuntando a él) y lanzado directamente, sin compañera. Menú principal, sin cargar partida:

| Ejecución (menú principal, sin cargar partida) | Pico de memoria reservada | Memoria reservada | Memoria física |
|---|---|---|---|
| **Mod 0.1.0** | **7,8 GB** | 7,7 GB | 5,5 GB (máximo 6,7) |
| Mod 0.7.11 sin la hoja | 28,5 GB | 11,7 GB | 9,4 GB |
| Mod 0.7.12 sin la hoja | 27,1 GB | 11,6 GB | 8,9 GB |

- **Con el menú, el pico crece unas 3,5 veces entre 0.1.0 (1 MB de interfaz) y 0.7.x (59 MB):** de 7,8 a 27-28 GB. Es el coste de cargar la interfaz adaptada, y se paga al arrancar aunque no se juegue.
- **Pendiente:** la curva intermedia (0.1.14 con 4 MB, 0.1.32 con 28 MB, 0.1.42 con 71 MB, 0.1.50 y 0.2 con 90 MB) para ver si el pico crece con el tamaño o salta en un punto.

## Curva de versiones y bisección del pico (8 de noviembre, 04:25-05:20)

Cada versión se carga como mod aparte (`aac-probe-*`, con `dlc_load.json` apuntando a él), sin compañera, y se mide el pico de memoria reservada de `ck3.exe` con el menú cargado (95 s). Las versiones desde 0.5.15 se generan con el generador de cada commit en un worktree (CK3 1.20.1.2); las anteriores son los paquetes de `out/`. Una ejecución por punto.

| Versión | Pico reservada | `hud.gui` | `frontend_bookmarks.gui` | `gui/` total |
|---|---|---|---|---|
| 0.1.0 | 7,8 GB | 0 | 0 | 0,2 MB |
| 0.1.14 | 7,8 GB | 0 | 3,0 MB | 3,6 MB |
| 0.1.32 | 8,4 GB | 0 | 8,2 MB | 25 MB |
| 0.1.42 | 11,7 GB | 0 | 9,1 MB | 46 MB |
| 0.1.50 | 10,9 GB | 0 | 9,2 MB | 47 MB |
| 0.2 | 11,7 GB | 0,24 MB | 9,2 MB | 48 MB |
| 0.5.15 | 15,1 GB | 6,0 MB | 9,2 MB | 77 MB |
| 0.6.6 | 15,8 GB | 6,0 MB | 9,2 MB | 80 MB |
| 0.6.8 | 17,8 GB | 6,4 MB | 9,2 MB | 81 MB |
| 0.6.9 | 18,4 GB | 6,7 MB | 9,2 MB | 82 MB |
| 0.6.10 | 18,3 GB | 6,7 MB | 9,2 MB | 83 MB |
| 0.6.21 | 23,9 GB | 7,8 MB | 9,2 MB | 89 MB |
| 0.7.11 | 28,5 GB | 8,7 MB | 9,2 MB | 92 MB |
| 0.7.12 | 27,1 GB | 8,7 MB | 9,2 MB | 57 MB |

- **No hay una versión causante:** el pico sube de forma gradual con cada ampliación (el umbral de 18 GB lo cruza 0.6.9, pero 0.6.8 ya daba 17,8 GB).
- **Sigue a `hud.gui`, no al tamaño total:** entre 0.5.15 y 0.7.11 el pico crece unos 4-5 GB por cada MB de `hud.gui` (6,0 a 8,7 MB: 15,1 a 28,5 GB). Quitar 35 MB del vestíbulo en 0.7.12 (`gui/` de 92 a 57 MB) solo lo bajó 1,4 GB.
- **`hud.gui` es el archivo con las expresiones largas** (cadenas de más de 10 KB: unas 195 con 5,9 MB de sus 8,7 MB; dos de 1,1 MB cada una, `aac_sg_native_return`, que crecen con el cuadrado del número de hojas). Con más hojas de campaña, el HUD crece y su coste de carga más que proporcional.
- **Correlación, no prueba:** falta quitar o acortar esas expresiones y medir.
