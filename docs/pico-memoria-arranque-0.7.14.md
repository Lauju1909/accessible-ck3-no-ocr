# 0.7.14: el pico de memoria de arranque baja de 28,8 a menos de 9 GB

Pedido del jugador (8 de noviembre de 2026): investigar por qué `hud.gui` llevaba a CK3 a un pico de unos 28 GB al arrancar
(análisis previo en [pico-memoria-arranque-analisis.md](pico-memoria-arranque-analisis.md)) y corregirlo.

## Causa

Unos 7,5 de los 9,0 MB de `hud.gui` crecían con el cuadrado del número de hojas (58): cada hoja repetía en su latido del HUD
comprobaciones sobre todas las demás. Lo peor, dos expresiones de 1,14 MB y unas 43.000 llamadas cada una
(`aac_sg_native_back` y `aac_sg_native_free`, el retorno del foco «native» de `suggestions_panel.native_widget`): llamaban a
`campaign_sheets.any_opened()`, que repetía la apertura completa de cada hoja (`NATIVE_BLOCKER` y las hojas anteriores en
cada una). En 0.3.6 ya se había resuelto lo mismo para `peers()` con `<prefijo>open_now`; `any_opened()` no se migró.

Desglose del `hud.gui` de 0.7.13 (lo que crece con el cuadrado del número de hojas):

| Origen | Tamaño | Generador |
|---|---|---|
| `aac_sg_native_back` y `aac_sg_native_free` | 2,29 MB | `campaign_sheets.any_opened()` (**corregido en 0.7.14**) |
| `aac_campaign_focus` y `<prefijo>char` al devolver el foco | 2,49 MB | `sheet_engine.release_changes` (`waiting`) |
| `<prefijo>open_now` | 1,13 MB | `campaign_sheets.Registry.opened` |
| `claim`, `blocked`, `release`, `closing` | 1,33 MB | bucle de `peers` en `sheet_engine.hud_widgets` |
| literal `ROLLOVER` de 4 KB repetido 62 veces | 0,26 MB | `sheet_engine.claim_changes` |

Contraste con la curva de versiones (hud.gui regenerado de 0.5.15 a 0.7.12 y métricas de estructura frente al pico medido):
en toda la serie el pico sigue a la suma de los cuadrados de la longitud de cada expresión (R² 0,97) y no a los bytes de la
interfaz (R² 0,47). Desde 0.5.15 todas las métricas del HUD crecen juntas; era una correlación hasta la medida de abajo.

## Cambio

- `campaign_sheets.Registry.any_opened()` lee `<prefijo>open_now` de cada hoja (el panel primero, sin la capa de pausa) en
  vez de recalcular su apertura. Su único uso es `native_widget`, que ya exige dos pulsos seguidos (`native_free` y luego
  `native_back`) antes de devolver el foco a Campaña: el desfase de un pulso de `open_now` queda dentro de ese margen.
- `hud.gui` pasa de 8,98 a 6,73 MB (el generado por 0.7.14 es idéntico en tamaño a la copia medida); la expresión más
  larga, de 1,1 MB a 20,7 KB (las dos del retorno: `any_opened` mide 3,6 KB y el resto es `NATIVE_BLOCKER`).
- Pruebas: `test_expression_budget` (nueva) genera el mod y falla si una expresión de `hud.gui` pasa de 64 KB o una de otra
  ventana de 128 KB (la mayor hoy, 123 KB en `interaction_marriage.gui`), y comprueba que `any_opened` es una lectura por
  hoja; `test_suggestions_panel.test_native_return_waits_while_another_sheet_is_open`. Versión en las pruebas de
  manifiesto (seguían en 0.7.12).

## Medida (8 de noviembre de 2026, 22:25-22:31)

Antes de cambiar el generador: el paquete de 0.7.13 y una copia con solo `hud.gui` sustituido por la forma nueva (mismo
reemplazo de texto que hace el cambio), montados como mods aparte con `tools/memoria-pico/medir_versiones.ps1`, sin
compañera, menú principal cargado a los 95 s, alternando:

| Ejecución | Pico reservada | Reservada | Física (máx.) |
|---|---|---|---|
| 0.7.13 (1.ª) | CK3 se cerró antes de medir (código 0xC0000409, sin carpeta en `crashes`) | — | — |
| **0.7.13 corregido (1.ª)** | **8,61 GB** | 8,52 GB | 6,28 GB (7,50) |
| 0.7.13 (2.ª) | 28,82 GB | 8,84 GB | 6,50 GB (7,80) |
| **0.7.13 corregido (2.ª)** | **8,93 GB** | 8,55 GB | 6,31 GB (7,75) |

- Unos 20 GB del pico eran esas dos expresiones. La versión corregida llegó al menú sin errores en `error.log`.
- El coste de una expresión crece mucho más que su longitud: con el HUD aún en 6,7 MB y sus ~195 expresiones de 20 KB, el
  pico ya es menor que el de 0.2 (11,7 GB). Las otras cuatro filas de la tabla de causas son ahora una mejora de
  crecimiento (lineal por hoja nueva), no urgente para la memoria.
- El cierre del primer arranque de 0.7.13 no está explicado (un solo caso).

## Sin comprobar

- El paquete generado por el generador de 0.7.14 (no la copia) en el juego, con la compañera.
- El retorno del foco «native» en la partida: abrir una ventana del juego sin lectura con el panel Tab abierto y cerrarla
  (debe volver a «Campaña»); y con F1 debajo (debe tomar el foco F1, sin «Campaña»).

## Siguiente (opcional)

Coordinador de foco: un único widget que en su pulso calcule `NATIVE_BLOCKER`, las ventanas abiertas y cada `open_now` en
orden, para que la devolución del foco y la toma de cada hoja sean comprobaciones de tamaño fijo (HUD de unos 2 MB, lineal).
