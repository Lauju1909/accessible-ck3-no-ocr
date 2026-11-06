# Ubicación del personaje en F1: rumbo, distancia, Intro y Ctrl+Intro — 0.7.5

Pedido del jugador (6 de noviembre de 2026, tres capturas del mapa con la ventana de personaje): poder saber desde F1 hacia dónde y a qué
distancia está un personaje, y poder ir al lugar donde se encuentra. No siempre está en su capital: puede estar dirigiendo un ejército.

El diseño está en [diseno-ubicacion-personaje-2026-11-06.md](diseno-ubicacion-personaje-2026-11-06.md). **CK3 no expone ni rumbo ni
distancia a la interfaz**: `squared_distance` solo existe en el guion del juego. Por eso la compañera los calcula con el mapa que ya
genera el mod, como hace el menú de vecinos (AACNB1).

## Decisiones del jugador (7 de noviembre de 2026)

1. **Origen**: tu capital si la tienes; si no, tu ubicación actual.
2. **Teclas**: Intro abre la vista de la propiedad. Ctrl+Intro enfoca el lugar y cierra F1.
3. **Encarcelados**: también dicen y enfocan su ubicación, que es la de su carcelero.
4. **Alcance**: solo la ficha F1 de un personaje.

La unidad de distancia quedó sin respuesta del jugador, así que se aplicó la recomendada en el diseño: **condados de distancia** por
tierra o estrecho.

## Qué se oye

- **Fila Ubicación** de Identidad: «Ubicación: Halifax. Este, a 5 condados de tu capital. Intro para ver la propiedad, Control Intro para
  ir al mapa». El texto añadido varía según el caso:

  | Caso | Texto |
  |---|---|
  | Misma provincia | «En tu capital» (o «En tu ubicación») |
  | Mismo condado | «Sureste, en el condado de tu capital» |
  | Condado vecino | «Oeste, condado vecino de tu capital» |
  | Más lejos | «Noreste, a 3 condados de tu capital» |
  | En el mar | «En el mar, sur de tu capital» |

- **Sin camino por tierra ni estrecho.** El canal de la Mancha no tiene estrecho en el juego, así que desde Irlanda el continente queda
  sin camino. Se dice «Sureste de tu capital, por mar, muy lejos». La banda sale de los umbrales del juego en
  `common/script_values/00_distance_values.txt`, medidos en línea recta:
  - hasta 150 píxeles, cerca;
  - hasta 250, a media distancia;
  - hasta 650, lejos;
  - más, muy lejos.
- **Encarcelado**: «Encarcelamiento por X, en Ailech. …».
- **Mayús+V** lee el tooltip del enlace de la ubicación (`ProvinceTooltip` sobre `Province.GetCoATitle`):
  - el título con lo que tiene debajo;
  - el rango («Baronía título»: `TV_TIER_INFO`, compuesto con `GetRankConcept` porque `Localize` pierde el título) o la descripción
    especial del título;
  - `GetCOADefaultTooltip`;
  - «Intro para ver la propiedad».

## Teclas

- **Intro** (es el clic del enlace en el juego): `PanCameraTo` sobre la ubicación. El foco de Alt+X y de las vecinas
  (`aac_province_focus`) pasa a la baronía, y se abre `holding_view`, que lee la hoja de condado.
- **Ctrl+Intro**:
  - mueve la cámara y cambia el mismo foco;
  - pide `aac_province_request = 'locate'` y cierra F1 (`CharacterWindow.Close`);
  - al volver a Campaña, el productor nuevo `aac_province_locate` (`province_navigation`, visible solo con el foco Campaña) publica el
    condado, y la compañera dice «Cámara en <condado>. Cultura… Rito… Gobernante…».
- **En el mar** las dos teclas solo mueven la cámara y dicen «En el mar: cámara movida». F1 no se cierra.

## Implementación

- **`tools/province_navigation.py`**:
  - `ProvinceMap.provinces` guarda el centro de cada provincia y su condado (vacío en el mar);
  - `CACHE_VERSION` pasa a `province-map-3`;
  - hay un productor nuevo, `locate`.
- **`tools/build_mod.py`**: `neighbors_map` del manifiesto gana `provinces` (ID → x, y, condado; 11 768 provincias) y `links` (vecinos
  de cada condado por tierra o estrecho).
- **`tools/character_sheet.py`**: la fila se divide en cuatro variantes perezosas (`location`, `location_away`, `location_sea`,
  `location_sea_away`), según haya capital o no y la provincia sea de tierra (`GetCurrentLocation.GetTitle.IsValid`) o de mar.
  - **Por qué cuatro:** `Select_CString` no cortocircuita, y la capital de un jugador sin tierras y el título de una provincia de mar
    serían objetos nulos.
  - **Qué publica:** el texto lleva la cola técnica `AACLOC~c|u~provincia origen~provincia~texto~ayuda`.
- **`companion/province_model.py`**:
  - `LocationMap` busca en anchura los condados de distancia;
  - `location_text` compone la voz; sin datos del mapa queda el texto del juego.
  - El tipo `locate` se anuncia «Cámara en …».
- **`companion/main.py`**: convierte las filas `AACLOC~` y repite en cola «Cámara en …» detrás de «Campaña.» cuando este llega como el
  mensaje inmediatamente siguiente. Es la corrección de la primera prueba, abajo.

## Pruebas

- **Pruebas automáticas** (todas en `tests/`):
  - `test_character_sheet`: cola técnica, Intro, Ctrl+Intro, encarcelado sin capital y mar. El límite de tamaño del pulso sube a
    9728 bytes, porque las cuatro variantes lo dejan en 9369.
  - `test_province_navigation`: `locate` espera al foco Campaña. El texto de la compañera se prueba con el mapa real: Úlster → Ailech da
    oeste y condado vecino; Londres, a N condados; Aquisgrán, por mar y muy lejos; además del mar y de un mapa sin datos.
  - `test_interaction_sheets.LocateTests`: la compañera completa, con «locate» seguido de «Campaña».
  - `test_neighbors_sheet`: el manifiesto generado.
  - Las pruebas de versión.
- **Primera prueba (sesión 1e2b6fb0)**:
  - **Comprobado:**
    - Cathalán, con su ejército, en «Halifax. Este, a 5 condados de tu capital»;
    - Ivar en «Lothian. Noreste, a 3 condados»;
    - Intro abrió la vista de Lothian y la hoja de condado la leyó;
    - Ctrl+Intro dejó Alt+X y las vecinas en el Riding Oeste.
  - **Fallo:** «Campaña.», al cerrarse F1, cortaba «Cámara en …» medio segundo después.
- **Segunda prueba (sesión cf26df54)**:
  - **Fallo:** la compañera se cerraba al entrar en campaña con `AttributeError: 'Item' object has no attribute 'kind'`. La repetición
    leía el tipo después de convertir el mensaje de evento en `Item`.
  - **Corrección:** se guarda antes (`to_campaign`). La repetición se dice al final del ciclo, después del anuncio del foco.
- **Tercera prueba (run d5561b1e)**:
  - **Confirmado:** «Campaña.» y después «Cámara en Earldom de el Riding Oeste. …» completo.
  - **Registros:** `reader.stderr.txt` vacío y sin `console.cpp:1245`.

## Sin probar y detalles

- Escape tras abrir la propiedad con Intro, y la ubicación de un personaje en el mar.
- Mayús+V en una baronía sin crear dice «No creado» seguido de dos saltos de línea antes de «. Intro para ver la propiedad»: es el texto
  del juego. Es cosmético y no se ha corregido.
