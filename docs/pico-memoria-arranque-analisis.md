# Pico de memoria al arrancar CK3 con el mod: análisis (8 de noviembre de 2026)

Documento de traspaso para futuras sesiones. Resume qué se midió, cómo, qué se concluye y qué falta. Parte del trabajo de 0.7.12 (vestíbulo) y 0.7.13 (resumen de batalla); los detalles de esas dos entregas están en `docs/memoria-vestibulo-0.7.12.md` y `docs/memoria-resumen-batalla-0.7.13.md`.

## Resumen

- Al arrancar CK3 con el mod, `ck3.exe` llega a un **pico transitorio de memoria reservada de unos 27-28 GB** (0.7.11, 0.7.12 y 0.7.13) y luego baja a unos 11,6 GB. Sin cargar ninguna partida, solo con el menú principal.
- **El pico crece de forma gradual con cada versión**, no hay un commit causante. Sigue de cerca el tamaño de `gui/hud.gui`: entre 0.5.15 y 0.7.11 sube unos **4-5 GB por cada MB de `hud.gui`**.
- Ni el vestíbulo (35 MB en 0.7.11, 2 MB desde 0.7.12) ni la hoja del resumen de batalla (unos 0,4 GB) lo explican.
- **Sin comprobar**: que acortar las expresiones largas de `hud.gui` baje el pico. Es la hipótesis más fuerte y el siguiente paso.

## Por qué importa

- El jugador tiene 31,3 GB de RAM y un límite de memoria reservada de 39,1 GB (archivo de paginación de 8 GB en D:), y el pico no le ha dado problemas.
- Un equipo de 16 GB, o con poco archivo de paginación, podría quedarse sin memoria al arrancar. El mod está pensado para otros jugadores ciegos. Es una inferencia, no se ha probado en otro equipo.
- Precedente: el primer arranque de 0.7.11 con la hoja de batalla se cayó con 31,5 GB de memoria virtual (`docs/resumen-batalla-0.7.11.md`).

## Método de medida

- **Métrica:** `PeakPagedMemorySize64` de `ck3.exe` en PowerShell («pico de memoria reservada», el máximo de memoria comprometida). Se informa también de la memoria reservada y física actuales.
- **Estado:** menú principal cargado, sin pulsar nada ni cargar partida, 95 s después de lanzar `ck3.exe`.
- **Una ejecución por punto.** No se ha medido la variación entre ejecuciones (la 0.7.11 dio 28,5 GB las dos veces que se midió, una con el instalador y otra desde un worktree).
- **Mod sin compañera.** Cada versión se carga como un mod aparte (`mod/aac-probe-<versión>` y su `.mod`, con `dlc_load.json` apuntando a él), sin tocar el mod instalado. Los paquetes anteriores a 0.5.15 son los de `out/` (el instalador los rechaza, por eso se montan a mano). Desde 0.5.15 el generador de cada commit construye con CK3 1.20.1.2.
- **Trampa:** la referencia «sin mod» de 10,5 GB (7,6 GB físicos) se tomó con una partida cargada (`CGameState::InitPostRead` a los 18 s). No es comparable con las ejecuciones en menú. **No hay medida de CK3 sin mod en el menú.**
- **Scripts** en `tools/memoria-pico/`: `medir_versiones.ps1` mide una lista de paquetes de `out/` (`-Names a,b,c`) y `bisecar.ps1` genera y mide commits entre dos extremos (`-Good`, `-Bad`, `-Umbral`). Ambos cierran CK3 entre medidas, escriben `dlc_load.json` y borran los mods de prueba; `bisecar.ps1` restaura `dlc_load.json` al final. Antes de usarlos, comprobar las rutas del jugador, que CK3 esté cerrado y que no esté la compañera. Si se cortan a mitad, restaurar `dlc_load.json` a mano (`{"enabled_mods":["mod/alfreds-accessible-ck3.mod"],"disabled_dlcs":[]}`).

## Mediciones

Pico de memoria reservada con el menú cargado (los MB son 10^6 bytes):

| Versión | Pico | `hud.gui` | `frontend_bookmarks.gui` | `gui/` total |
|---|---|---|---|---|
| 0.1.0 (`out/probe`) | 7,8 GB | 0 | 0 | 0,2 MB |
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
| 0.7.13 con la hoja de batalla (en partida, instalado) | 27,5 GB | 9,0 MB | 9,2 MB | 58 MB |

Otras medidas (menú principal salvo que se indique):

| Ejecución | Pico | Reservada | Física |
|---|---|---|---|
| Mod 0.7.12 sin la hoja de batalla | 27,1 GB | 11,6 GB | 8,9 GB |
| Mod 0.7.11 sin la hoja | 28,5 GB | 11,7 GB | 9,4 GB (máx. 10,7) |
| Mod 0.7.13 con la hoja, en partida | 27,5 GB | 11,9 GB | 9,0 GB |
| CK3 sin mod, con una partida cargada | 10,5 GB | 10,4 GB | 7,6 GB |
| Mod 0.1.0 | 7,8 GB | 7,7 GB | 5,5 GB (máx. 6,7) |

Memoria en partida con la misma partida guardada (de `docs/memoria-vestibulo-0.7.12.md`): sin mod 7,8 GB físicos; 0.7.11 13,2 GB; 0.7.12 9,1 GB. Ese coste en régimen sí lo causaba el vestíbulo y se corrigió en 0.7.12. El pico de arranque es otra cosa.

## Análisis

1. **No es el tamaño total de la interfaz.** 0.2 tiene 48 MB de `gui/` y da 11,7 GB; 0.7.12 baja `gui/` de 92 a 57 MB (por el vestíbulo) y el pico solo baja de 28,5 a 27,1 GB.
2. **Sí sigue a `hud.gui`.** Pendiente entre 0.5.15 y 0.7.11: de 6,0 a 8,7 MB (+2,7 MB) el pico va de 15,1 a 28,5 GB (+13,4 GB). Por tramos: 0.6.6 a 0.6.8 unos 4,5 GB/MB, 0.6.10 a 0.6.21 unos 4,9 GB/MB, 0.6.21 a 0.7.11 unos 5,2 GB/MB. La pendiente sube un poco: es algo más que proporcional.
3. **`hud.gui` es el archivo de las expresiones largas.** En 0.7.11, unas 195 cadenas de más de 10 KB suman 5,9 MB de sus 8,7 MB, y dos de ellas, `aac_sg_native_return` (el retorno del foco del panel), miden 1,1 MB cada una. Según `docs/resumen-batalla-0.7.11.md` repiten la apertura de cada hoja unas 19.000 veces y crecen con el cuadrado del número de hojas (cada `opened` niega las hojas anteriores). Con cada hoja nueva de campaña crecen las dos y también el HUD.
4. **Antes de que existiera `hud.gui` (0.1.x), el pico ya subía de 7,8 a 11,7 GB.** Esa parte la explican otras ventanas adaptadas (`frontend_bookmarks.gui` de 9 MB desde 0.1.32 y las de 0.1.42, 46 MB de `gui/`). Entre 0.1.42, 0.1.50 y 0.2 el pico no tiene tendencia (11,7; 10,9; 11,7): ahí hay ruido de unos 0,8 GB o más.
5. **Cada MB de GUI cuesta mucho más en `hud.gui` que en las demás ventanas.** Pasar de 0,2 a 92 MB de `gui/` (con 8,7 MB de `hud.gui` incluidos) cuesta 20,7 GB; solo los 8,7 MB del HUD parecen explicar 13-17 GB. Hipótesis sin comprobar: el coste del arranque no depende de los bytes sino de las expresiones anidadas (`Select_CString` con cientos de niveles) que CK3 analiza al cargar el HUD, y el HUD se carga siempre.
6. **Lo que no cuenta:** la hoja de batalla (0,4 GB), el vestíbulo (en el menú 11,7 GB reservados con el de 35 MB y 11,6 con el de 2 MB), la compañera (unos 150 MB).

## Siguientes pasos (por orden)

1. **Comprobar la hipótesis del HUD.** Generar un paquete de 0.7.13 donde `aac_sg_native_return` (las dos expresiones de 1,1 MB) se sustituya por una forma corta, y medir el pico con `tools/memoria-pico/`. Una forma corta posible: que cada hoja, al abrirse, escriba una variable `aac_sg_return_to` con su propio nombre y que el retorno la lea, en vez de recorrer todas las hojas en una expresión. Hay que conservar el comportamiento (el foco vuelve al panel Tab al cerrar la hoja) y las pruebas de `test_suggestions_panel`.
2. **Si baja mucho, buscar el resto de cadenas de más de 10 KB** de `hud.gui` (195 en 0.7.11) y las equivalentes de las ventanas grandes (`window_my_realm.gui`, `interaction_marriage.gui`, `window_character.gui`).
3. **Medir una medida base en el menú:** CK3 sin ningún mod en el menú principal, sin cargar partida. Es la única referencia que falta.
4. **Repetir** las medidas clave dos o tres veces para conocer el ruido (hoy una ejecución por punto).
5. Vigilar el pico en cada entrega nueva, no solo la memoria en partida: añadir su medida al informe de cada versión.

## Estado del experimento (cierre de la sesión)

- Código: la hoja del resumen de batalla está activa y commiteada en 0.7.13 (`d39322b`). Nada del análisis del pico cambia el código del mod.
- Instalado: la versión de ese commit (0.7.13); `dlc_load.json` con solo `mod/alfreds-accessible-ck3.mod`; los mods y paquetes de prueba están borrados.
- Sin commit: este documento, `tools/memoria-pico/` y las secciones de medidas de `docs/memoria-resumen-batalla-0.7.13.md`.
