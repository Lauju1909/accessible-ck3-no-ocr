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
