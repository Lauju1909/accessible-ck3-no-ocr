# 0.8.2: iconos de estado y casillas libres en la ficha (F1)

Pedido del jugador (14 de noviembre de 2026, captura de la ficha de Cathalán de Úlster, pestaña Familia): que F1 muestre todo lo de la
ventana. Investigación en [investigacion-ficha-f1-2026-11-14.md](investigacion-ficha-f1-2026-11-14.md) (seis huecos) y diseño en
[investigacion-implementacion-iconos-casillas-f1-2026-11-14.md](investigacion-implementacion-iconos-casillas-f1-2026-11-14.md). Esta
entrega cubre los huecos 1 y 2.

## Qué cambia para el jugador

- **Iconos de estado.** Las filas de Familia, Relación, Súbditos y Subordinados y las de Personas clave dicen los iconos que la ventana
  pone sobre el retrato, entre la edad y la opinión: «Hijo, 12 años, rehén, con ganchos. Opinión hacia ti: +10». Mayús+V añade el tooltip
  de cada icono tras la relación y el desglose de la opinión. Son los mismos 17 de Cortesanos: pariente, rehén, viajando, títere,
  incapaz, castigable, con ganchos, vasallo poderoso, tributario, caballero aclamado, jefe de familia poderosa o dominante, parentesco
  con el jefe de dinastía, heredero jugable, encarcelado, con tierras y temor.
- **Cónyuge.** Lleva el retrato grande, que tiene además «lejos de casa».
- **Casillas libres.** Los retratos vacíos con un «+» son filas al final de su sección: «Casilla libre: Encontrar cónyuge. Huecos
  libres: 3. Intro para abrir». Mayús+V lee el tooltip de la interacción con sus bloqueos; Intro la abre, o dice el motivo si no se puede.

| Sección | Fila | Interacción |
|---|---|---|
| Cónyuges secundarios | Encontrar cónyuge | `marry_off_interaction` |
| Concubinato | Encontrar concubina/o | `find_concubine` |
| Pupilos | Educar vástago y Ofrecer pupilo | `educate_child_interaction`, `offer_ward_interaction` |
| Tutor | Educar vástago y Ofrecer tutela | `educate_child_interaction`, `offer_guardianship_interaction` |

## Implementación

- `tools/courtier_item.py`: `status_labels(skip, who)` y `status_tooltips(skip, who)` sacan de `STATUS` las etiquetas y los tooltips;
  `who` reescribe `Character.` sobre otra expresión. `portrait()` y `portrait_detail()` las usan (Cortesanos no cambia).
- `tools/character_sheet.py`:
  - `row_person(skip=…)` y `ROW_DETAIL` añaden etiquetas y tooltips. Súbditos y Subordinados saltan la etiqueta «vasallo poderoso», que
    la fila ya dice.
  - `person(…, skip, more)` añade las etiquetas en Personas clave; `with_status` añade los tooltips y marca el dato **perezoso**
    (`lazy=True`): sin cónyuge, heredero o señor no se evalúan sus iconos sobre un objeto nulo (lección de 0.4.1 y 0.6). «Heredero
    jugable» no repite su icono.
  - `slot(key, interacción, huecos)`: un `Scalar` tras la lista de su sección, visible con `IsPlayerInteractionShown` y, donde la ventana
    crea una casilla por hueco, con huecos libres. Concubinato no lleva cuenta: la ventana enseña una casilla también con tres o más.
- `companion/character_sheet_model.py`: el detalle de una persona quita un «. » inicial y los puntos dobles (los tooltips escritos a mano
  acaban en punto).

## Decisiones

- **No se aplicaron las opciones de contención** medidas en el documento de diseño. La hoja F1 es el 2 % de la suma de cuadrados del mod
  (11,2e9 de 564,5e9; `frontend_bookmarks.gui` y `hud.gui` suman 321e9); los iconos completos le añaden 1,7e9, un 0,3 % del total.
  Recortar iconos por lista habría quitado información real (un hijo con tierras puede ser tu vasallo poderoso o tu tributario).
- La mayor expresión de la ventana sigue siendo la navegación del cursor (unos 66 KB con las seis casillas), lejos de los 128 KB de
  `test_expression_budget`.
- `not_at_home_icon`, `liege_icon` y `favorite_child` solo existen en el retrato grande: no se añaden a `STATUS`. Del grande solo se lee
  «lejos de casa» en el cónyuge.

## Verificación

- **Comprobado técnicamente**: `test_character_sheet` (45, con `test_status_icons_in_family_rows_and_key_persons` y
  `test_free_slots_open_their_interaction`) y `test_courtier_item` (8).
- **Probado en parte por el jugador (run 9f1f4a5f, 15 de noviembre)**: las filas de Familia dicen los iconos («Cummascach, 18 años, pariente, heredero jugable. Opinión hacia ti: +99», «Halfdan, 5 años, pariente, con ganchos», «Guðfrið, 32 años, caballero aclamado, con tierras») y Cónyuges secundarios lee «Casilla libre: Encontrar cónyuge. Huecos libres: 3. Intro para abrir»; fichas de otros personajes sin cónyuge o sin heredero abiertas sin errores del mod; sin `protocol_error` ni `console.cpp:1245`. **Segunda revisión del mismo run (03:31-03:34 UTC)**: iconos en Personas clave («Heredero jugable: Cummascach, 18 años, pariente» sin repetir «heredero jugable»; «Señor feudal: tú, 49 años, pariente, parentesco con el jefe de dinastía, con tierras»), la casilla de Pupilos («Casilla libre: Educar vástago. Huecos libres: 2») con su Mayús+V («Educar vástago, Nombrar pupilo y tutor en tu corte») y «Buscar cónyuge para esta persona» en la ficha de un hijo, cuyo Intro abrió Concertar matrimonio; sin errores del mod ni `console.cpp:1245`. Sin probar: Intro sobre una casilla, Mayús+V sobre una fila con iconos, y las casillas de Concubinato y Tutor. `error.log` tiene 28.519 «Object of type 'character' is not valid for 'ES_OA'», solo mientras estuvo abierta la ventana de memorias de Halfdan e Ivar (no con las tuyas ni las de Björn): viene del texto de una memoria, no de este cambio; por investigar si lo emite la ventana nativa o la hoja de memorias.

## Pendiente

- `STATUS` sigue usando `Character.IsTraveling`; el icono nativo exige también `GetTravelPlan.IsInTransit`.
- «Tu señor» e «hijo predilecto» del retrato grande.
- Los huecos 3 a 6 de la investigación: caducidad de los modificadores, puntuación de guerra en Diplomacia, botones de personalizar
  retrato y fijar, y tooltips menores.
