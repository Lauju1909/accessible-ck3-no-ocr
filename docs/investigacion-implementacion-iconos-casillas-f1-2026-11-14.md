# Investigación: implementación de los iconos de estado y las casillas «+» de F1 (14 de noviembre de 2026)

Continúa [investigacion-ficha-f1-2026-11-14.md](investigacion-ficha-f1-2026-11-14.md), puntos 1 y 2.

**Estado: investigado.** No se cambió código ni se probó en partida. Método: lectura de `tools/character_sheet.py`,
`tools/courtier_item.py`, `tools/sheet_engine.py`, `game/gui/window_character.gui` y `shared/portraits.gui`.

## Punto 1: iconos de estado en las filas de personajes

**Dónde se arregla.** `row_person()` (`character_sheet.py:89`) es la única fuente del texto de las filas de Familia, Relación, Súbditos
y Subordinados. `ROW_DETAIL` (`character_sheet.py:69`) es la única fuente de su Mayús+V.

**Qué se reutiliza.**
- `courtier_item.STATUS` (`courtier_item.py:54`) ya tiene 17 entradas (etiqueta, condición, tooltip), probadas en Cortesanos.
- Falta una función que devuelva solo las etiquetas de iconos: `portrait()` mezcla también la opinión, que `row_person` ya pone con otro
  formato.

**Cambio propuesto.**
- En `courtier_item`, una función `status_labels(skip=())`.
- `row_person` añade esas etiquetas y `ROW_DETAIL` añade el tooltip de cada icono, como hace `portrait_detail()`.
- Las filas pasarían de «Ana, 12 años. Opinión hacia ti: +10» a «Ana, 12 años, rehén, con ganchos. Opinión…».

**Personas clave (`PERSONS`).**
- Son `Scalar` que usan `W` o `CharacterWindow.…`, no `Character.`.
- Dos opciones: enlazar un `context` por escalar, o una función que sustituya `Character.` por la expresión del escalar. La segunda es
  textual y más simple.
- Saltar «heredero jugable» en la fila «Heredero jugable» para no decirlo dos veces; evaluar si «pariente» y «parentesco» aportan algo en
  el cónyuge.

**Diferencias de `STATUS` con el juego** (corregido tras la revisión del 14 de noviembre).
- El icono de viaje nativo exige `Character.IsTraveling` y `GetTravelPlan.IsInTransit` (en los dos tipos de retrato); `STATUS` solo usa
  `IsTraveling`.
- Hay **dos tipos** de iconos de estado. Las filas de Familia, Relación, Súbditos, Cortesanos y los retratos pequeños de Personas clave
  usan `portrait_status_icons_small` (`portraits.gui:2363`), que es el que copia `STATUS`. Ese tipo **no tiene** «lejos de casa» ni «tu
  señor»: no hay que añadirlos a `STATUS`, o F1 diría lo que la ventana no muestra.
- `not_at_home_icon` (`CHARACTER_AWAY_TOOLTIP`), `liege_icon` (`FRAME_RELATION_MY_LIEGE`) y `favorite_child`
  (`IsFavoriteChildOf(GetPlayer)`, `SUCCESSION_IS_FAVORITE_CHILD_TT`) solo están en el retrato grande (`portrait_status_icons`, 2651), que
  en F1 llevan el personaje principal y el cónyuge (`portrait_character_view_main` y `_spouse`). Si se leen, van solo en esas dos filas.
- Etiquetas que ya dice la fila y hay que saltar (`skip`): «heredero jugable» en la fila Heredero jugable y «vasallo poderoso» en
  Súbditos y Subordinados (`subject_rows` ya dice «Vasallo poderoso»).

**Riesgos.**
- Las condiciones se evalúan en cada fila de 19 listas (6 de Familia, 11 de Relación, Súbditos y Subordinados). `Select_CString` no
  cortocircuita, pero `STATUS` ya corre en Cortesanos sin problema y cada fila de una lista tiene un `Character` válido.
- **Personas clave no cumple eso**: sus `Scalar` no son perezosos y se evalúan aunque no haya cónyuge, heredero o señor. `HookTooltip`,
  el nombre del carcelero o el título principal sobre un objeto nulo es el patrón que cerró el juego en 0.6. Los escalares de `PERSONS`
  que ganen iconos deben llevar `lazy=True` (`Scalar.lazy`, `sheet_engine.py:147`).
- `window_character.gui` mide 2,8 MB y su expresión más larga, 64 KB (medido en `out/dev-builds/ed46ba8d…`). Cada fila añadiría un par
  de KB, lejos de los 128 KB de `test_expression_budget`. Contexto: [pico-memoria-arranque-0.7.14.md](pico-memoria-arranque-0.7.14.md).
- Hay que actualizar `tests/test_character_sheet.py`, que comprueba el texto de varias filas (p. ej. `fam_children_rows/0`).

## Punto 2: casillas «+»

**Qué hay hoy.** `Category.empty` dice «Ninguno. Huecos libres: N» solo con la sección vacía (`character_sheet.py:531` y `537`). Ninguna
fila lleva Intro ni tooltip.

**Modelo a seguir.** `find_spouse` (`character_sheet.py:190`) ya es un `Scalar` con
`Act(OpenPlayerInteraction, enabled=IsPlayerInteractionValid, reason=GetPlayerInteractionTooltip)`.

**Casillas nativas** (`window_character.gui`; todas visibles con `Character.IsPlayerInteractionShown(...)`).

| Categoría | Interacción | Cuántas | Tooltip nativo | Línea |
|---|---|---|---|---|
| Cónyuges secundarios | `marry_off_interaction` | `CalcUnusedSecondarySpouseSlots` | `CHARACTER_WINDOW_FIND_SPOUSE` o `_SELF` (según seas tú) | 2345 |
| Concubinato | `find_concubine` | 3 menos los actuales, o 1 si hay 3 o más | `GetPlayerInteractionTooltip` | 2437, 2498 |
| Pupilos | `educate_child_interaction` y `offer_ward_interaction` | `CalcUnusedRelationSlots(ward, 2)` | `GetPlayerInteractionTooltip` | 2760 |
| Tutor | `educate_child_interaction` y `offer_guardianship_interaction` | `CalcUnusedRelationSlots(guardian, 1)` | `GetPlayerInteractionTooltip` | 2985 |

`offer_*` y `find_concubine` también exigen `IsPlayerInteractionValid` en `enabled`.

**Qué haría falta.**
- Un `Scalar` por interacción, al final de su categoría (después de `Rows`), con `available = IsShown Y huecos > 0`.
- Texto del tipo «Casilla libre: buscar cónyuge secundario. Huecos libres: N. Intro para buscar».
- Detalle con el tooltip nativo e Intro con `Act`.
- Pupilos y tutor llevan dos escalares cada uno, porque `educate_child` y `offer_*` son botones distintos que pueden mostrarse a la vez.
- El de cónyuge secundario: `CHARACTER_WINDOW_FIND_SPOUSE` usa `Character` dentro de su texto y `Localize` lo pierde en la hoja. Usar
  `GetPlayerInteractionTooltip('marry_off_interaction')`, como `find_spouse`, o componerlo con `GetPlayerInteractionValidBlockers`.

**Obstáculos.**
- `category_first` (`sheet_engine.py:829`) elige el primer segmento presente. Con la casilla como escalar, «Ninguno. Huecos libres: N»
  dejaría de salir con la sección vacía: hay que dejar «Ninguno.» solo para cuando no hay casilla, o integrar el aviso en el escalar.
- `concubines` y `secondary_spouses` tienen `available` propio (`GetMaxConsorts > 0`, `GetMaxSpouses > 1`); los escalares deben
  respetarlo.
- `GetPlayerInteractionTooltip` funciona en `find_spouse`, pero hay que comprobar que no da error de localización cuando la
  interacción no aplica; por eso la disponibilidad incluye `IsPlayerInteractionShown`, como el juego.
- Las pruebas de `test_character_sheet.py` (p. ej. el recorrido de `empty:fam_parents`) asumen el orden actual de segmentos.

## Presupuesto de 128 KB y memoria (medido el 14 de noviembre)

Medido generando la hoja en Python con los dos cambios simulados, sin tocar el repositorio (ventana y HUD de F1, 91 segmentos):

| Variante | Mayor expresión | Segunda | Total | Suma de cuadrados |
|---|---|---|---|---|
| Actual | 64,3 KB (`aac_cs_down`) | 48,5 KB (`aac_cs_up`) | 2,05 MB | 11,24e9 |
| Punto 1 (iconos) | 64,3 KB | 48,5 KB | 2,25 MB | 12,97e9 |
| Punto 2 (6 casillas) | 66,0 KB | 51,7 KB | 2,11 MB | 11,91e9 |
| Los dos | 66,0 KB | 51,7 KB | 2,32 MB | 13,64e9 |

- **Ninguno se acerca a 128 KB.** Las mayores expresiones son la navegación del cursor (Abajo y Arriba), que crece con el número de
  segmentos, no con el texto de las filas: los iconos no la tocan y cada casilla añade unos 280 caracteres a Abajo y 540 a Arriba.
- Ninguna expresión de fila entra entre las seis mayores (todas por debajo de 18 KB). No se midió la de una fila concreta.
- Lo que sí sube es la **suma de cuadrados**, la métrica que sigue el pico de memoria (0.7.14): +21 % en esta ventana con los dos
  cambios, casi todo del punto 1 (los 17 iconos y sus tooltips repetidos en 19 listas y en Personas clave).

**Medida de las opciones de contención** (15 de noviembre, misma simulación; Personas clave con `lazy=True`):

| Variante | Suma de cuadrados | Sobre la actual |
|---|---|---|
| Actual | 11,24e9 | — |
| Iconos completos (etiquetas y tooltips en cada fila) | 12,96e9 | +15 % |
| Opción 1: sin iconos de vasallo en Familia, Relación y Personas clave | 12,36e9 | +10 % |
| Opción 2: etiquetas en la fila, sin tooltips por fila | 11,55e9 | +3 % |
| Opciones 1 y 2 | 11,44e9 | +2 % |
| Seis casillas | 11,91e9 | +6 % |
| Opción 3: cuatro casillas | 11,64e9 | +4 % |
| Opciones 1, 2 y 3 juntas | 11,84e9 | +5 % |

- Lo que pesa son los **tooltips repetidos en el detalle de cada fila**, no las etiquetas: la opción 2 sola deja los iconos en +3 %.
- La medida de la opción 2 no incluye el lector de tooltips de la fila enfocada (una expresión más, de unos pocos KB), que hay que
  escribir; es una cota inferior.
- La mayor expresión queda en 65,3 KB con todo; el presupuesto de 128 KB no se toca en ningún caso.

**Formas de contenerlo:**
1. Limitar los iconos por lista: en Familia y Relación no pueden darse «vasallo poderoso», «tributario» ni las familias poderosa y
   dominante con sentido; pasar `skip` por tipo de lista recorta condiciones y tooltips.
2. Dejar los tooltips de los iconos solo en Mayús+V de la fila enfocada, con `list_text` como hace Pestes, en vez de en el detalle de
   cada fila.
3. Las casillas: un escalar por categoría en lugar de dos en Pupilos y Tutor (cuatro segmentos en vez de seis) si se acepta elegir la
   interacción con Intro y Ctrl+Intro.
4. Añadir a `test_expression_budget` (o a `test_character_sheet`) un tope de la suma de cuadrados de `window_character.gui`, para que
   el crecimiento falle en las pruebas y no en el arranque.

**Decisión al implementar (0.8.2).** No se aplicó ninguna opción de contención. Medido sobre la generación `ed46ba8d`, la hoja F1 es el
2 % de la suma de cuadrados del mod (11,2e9 de 564,5e9); los iconos completos añaden un 0,3 % del total. La opción 1 partía de un
supuesto falso: un hijo o un hermano con tierras sí puede ser tu vasallo poderoso o tu tributario. La opción 2 no encaja con el motor:
el texto y el Mayús+V de una fila ya son dos expresiones separadas, una por lista. Ver
[iconos-casillas-ficha-0.8.2.md](iconos-casillas-ficha-0.8.2.md).

## Orden sugerido

1. Punto 1: cambio de dos funciones y sus pruebas.
2. Punto 2.
3. Ambos en la misma versión, porque tocan `character_sheet.py` y su suite.
