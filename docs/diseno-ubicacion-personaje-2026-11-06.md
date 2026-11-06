# Diseño de la ubicación del personaje en F1: rumbo, distancia e Intro para ir — 6 de noviembre de 2026

Pedido del jugador (6 de noviembre de 2026, tres capturas del mapa con la ventana de personaje y el tooltip del condado de Úlster):

- Investigar si se puede anunciar en F1 la orientación y la distancia de la ubicación de un personaje. Por ejemplo, Áed, en Ailech.
- Intro sobre la ubicación debe mover la cámara y seleccionar el lugar donde está el personaje, que no siempre es su capital: puede estar
  dirigiendo un ejército.
- Evaluar qué muestra el tooltip de la ubicación.
- No escribir código todavía.

**Este documento es solo el diseño** (implementado en 0.7.5: [ubicacion-personaje-0.7.5.md](ubicacion-personaje-0.7.5.md)). Se investigó:

- la fila `location` de `tools/character_sheet.py`;
- `window_character.gui`, `shared/cooltip.gui` y `preload/tooltip.gui`;
- la localización española (`gui/common_l_spanish.yml`, `gui/map_l_spanish.yml`, `gui/title_view_l_spanish.yml`,
  `gui/holding_view_l_spanish.yml`);
- el volcado de tipos `runtime/probe/logs/data_types/`;
- `common/script_values/00_distance_values.txt`;
- la navegación de provincias del mod (`tools/province_navigation.py`) y el rumbo del menú de vecinos (AACNB1,
  `companion/province_model.py`).

No hay nada implementado ni comprobado en el juego.

## Respuesta corta: CK3 no expone rumbo ni distancia a la interfaz

- **Ninguna función de interfaz da distancia ni rumbo.** El volcado de tipos no tiene ninguna para `Province` ni para `Character`. Lo más
  parecido (`ActivityPlanner.GetTravelDaysForPhase`, `TravelPlanDestination.GetEstimatedArrivalDays`) solo existe dentro de un plan de
  viaje o de actividad.
- **La distancia solo existe en el guion del juego.** `squared_distance` es un disparador y un valor de guion que usan actividades e
  interacciones, en píxeles del mapa al cuadrado.
- **El juego tiene bandas de distancia con nombre** (`00_distance_values.txt`). Sus comentarios, en inglés y solo para quien programa,
  dicen:
  - `squared_distance_small`: 150 píxeles, «más o menos una Gales».
  - `squared_distance_medium`: 250, «una Irlanda».
  - `squared_distance_large`: 650, «una Francia».
  - `squared_distance_huge`: 850, «un Sacro Imperio de lado a lado».
  - Después vienen 1200, 1550 y 3000 píxeles.

  **El jugador no ve nunca estos nombres.**
- **Unidad del mapa:** `provinces.png` mide 9216 × 4608 píxeles. No hay kilómetros en ninguna parte del juego. Con los comentarios
  anteriores, un píxel sale entre 1,4 km (Gales) y 1,9 km (Irlanda), según la latitud. Por eso una cifra en kilómetros sería una
  invención con un error de un tercio.

**Cómo se puede hacer, porque el mod ya lo hace.** El menú de vecinos del señorío (Ctrl+Mayús+G en F1, protocolo AACNB1) no le pide el
rumbo al juego:

- La interfaz publica claves técnicas (`AACNB~capital~…`).
- La compañera calcula el rumbo con los centros de los condados. El generador los obtiene de `provinces.png` y `definition.csv` y los
  guarda en el manifiesto (`neighbors_map.centers`).
- La navegación con Ctrl+Mayús+números usa el mismo mapa y los mismos ocho rumbos (`province_navigation.direction`).

La ubicación de F1 puede seguir el mismo camino. No usa guion ni efectos, y no cambia la partida.

Ejemplo real con los datos del mapa: de Úlster (capital de Cathalán) a Ailech hay 286°, es decir, **oeste**. Son 83 píxeles, por debajo
de la banda «pequeña» del juego. Ailech es **vecino directo**: es la casilla «oeste» de Ctrl+Mayús+números desde Úlster.

## Qué muestra hoy F1 y qué muestra el juego

- **F1, categoría Identidad:** la fila `location` (`character_sheet.py:133`) dice «Ubicación: Ailech» o «Encarcelamiento por X». Se lee
  con `IsAlive` y no tiene detalle ni acción: hoy Intro no hace nada en esa fila.
- **El texto nativo no está en la ventana de personaje.** Está en la tarjeta emergente del personaje, la que sale al pasar el ratón por
  su nombre o su retrato (`shared/cooltip.gui:1294`):
  - `CHARACTER_LOCATION_TOOLTIP`: «Ubicación: [Character.GetCurrentLocation.GetName]», si está vivo y libre;
  - `CHARACTER_IMPRISONED_TOOLTIP`, si está encarcelado.

  La fila de F1 ya es fiel a ese texto.
- **El nombre de la provincia es un enlace.** `Province.GetName` lleva `ONCLICK:PROVINCE` y `TOOLTIP:PROVINCE`; la compañera ya retira
  esas marcas. **Al hacer clic se abre la vista de la propiedad**: es lo que dice el propio tooltip, «Haz clic para ver la propiedad».
  Intro debe hacer lo mismo.

## Evaluación del tooltip de la ubicación

Hay dos tooltips distintos, y conviene no confundirlos.

### A. Tooltip del enlace de la ubicación (el de «Ailech»)

`ProvinceTooltip` (`shared/cooltip.gui:4245`) es un `LandedTitleTooltipBase` sobre `Province.GetCoATitle`. En el orden en que se ve:

1. **Escudo** del título: es solo imagen.
2. **Título:** `[Title.GetNameWithUnderlyingNoTooltip|U]`, el nombre con el título que tiene debajo.
3. **Subtítulo:** `TV_TIER_INFO` («[Title.GetRankConcept] [title|lE]», p. ej. «Baronía título»), o bien `Title.GetSpecialDescription`
   si el título tiene una descripción especial.
4. **Descripción:** `Title.GetCOADefaultTooltip`, el texto estándar del título: titular, señorío y similares.
5. **Concepto:** enlace a «título».
6. **Instrucción:** `CLICK_TO_VIEW_HOLDING`, «Haz clic para ver la propiedad».

**Propuesta: Mayús+V sobre la fila lee 2, 3 y 4** y cambia la instrucción del ratón por la del mod («Intro para ir»), como las demás
filas.

Hay dos riesgos que comprobar en el juego:

- **`TV_TIER_INFO` lleva `[Title.GetRankConcept]`.** `Localize` pierde el contexto (lección de 0.5 y 0.7.2), así que se compone desde
  `{título}.GetRankConcept` y no con `Localize`.
- **Falta comprobar qué devuelve cada función.** No se sabe si `Province.GetCoATitle` devuelve la baronía o el condado, ni qué contiene
  exactamente `GetCOADefaultTooltip` en una baronía. Se verá en el primer registro, con la fila leída en voz.

### B. Tooltips del mapa (los de las capturas)

Lo que se ve en las tres capturas sobre Úlster no es el tooltip de la ubicación. Es el tooltip de pasar el ratón por el mapa, que el
motor genera según el modo de mapa y la selección (`gui/map_l_spanish.yml`):

- **Modo político, con un personaje seleccionado:**
  - «Earldom de Úlster»;
  - la relación de ese señorío con el personaje seleccionado, p. ej. «Señorío independiente» (`MAP_REALM_TT_RELATION_OTHER`), que solo
    aparece con la ventana de Áed abierta;
  - «Gobernante: Tú»;
  - «Botón secundario para seleccionar al titular del condado» (`MAP_COUNTY_HOLDER_RIGHT_CLICK`).
- **Modo diplomático:**
  - «Seleccionado: Earldom de Úlster» (`DIPLOMATIC_RELATION_ME_TOOLTIP`);
  - «Gobernante: tú»;
  - el bloque de diplomacia;
  - «Haz clic para seleccionar y ver sus relaciones diplomáticas».

Son textos de ratón sobre una posición del mapa, sin un widget al que adaptar. Lo que cubren ya lo tiene el mod:

- **Alt+X** dice el condado enfocado, con su cultura, su rito y el gobernante.
- **La hoja de la vista de condado (county_sheet)** lee el titular, el señorío y lo demás.
- **La relación con el personaje seleccionado** («Señorío independiente», «Gobernante vecino») ya está en F1, en la fila de relación.

**Propuesta: no reproducir los tooltips del mapa.** Llevar al jugador a la vista de condado (Intro) le da la misma información, y más
completa.

## Diseño propuesto

### 1. Texto de la fila (lectura automática al llegar a ella)

```
Ubicación: Ailech. Oeste, condado vecino de tu capital. Intro para ir
```

- La primera parte sigue siendo la del juego («Ubicación: …»).
- Lo añadido lo calcula la compañera y va después, como en el menú de vecinos.
- La compañera traduce los rumbos (norte, noreste… noroeste), igual que en Ctrl+Mayús+números.

Casos:

| Caso | Texto añadido |
|---|---|
| Mismo condado que el origen | «en tu capital» (o «en el mismo condado que tú», según el origen elegido) |
| Condado vecino | «oeste, condado vecino de tu capital» |
| A N condados por tierra o estrecho | «noreste, a 4 condados de tu capital» |
| Sin camino por tierra (otra isla sin estrecho) | «noreste, por mar» |
| En el mar (ejército embarcado, viaje) | «en el mar, oeste de tu capital» |
| Sin origen (jugador sin capital ni ubicación) | solo el texto del juego |

### 2. Unidad de distancia: condados de distancia (recomendada)

**Recomendación: contar condados de distancia.** Es el número mínimo de saltos entre condados por tierra o estrecho, sobre la misma
vecindad que usa Ctrl+Mayús+números.

- **Se puede usar directamente:** «a 4 condados» son cuatro pulsaciones de vecina.
- **No inventa una unidad** que el juego no tiene.
- **Se calcula al generar.** El generador ya construye la vecindad (`ProvinceMap.neighbors`). La compañera solo necesita la lista de
  vecinos de cada condado, sin las zonas de mar, para hacer una búsqueda en anchura.
- **Su punto débil:** los condados no miden lo mismo (los de la estepa son enormes). «A 4 condados» en Irlanda y en Mongolia no son la
  misma distancia.

Hay dos alternativas, para que el jugador elija o las combine:

- **Bandas del juego en línea recta:** «cerca», «media», «lejos», «muy lejos», con los umbrales de `00_distance_values.txt`. Son los
  números de los diseñadores, pero sus nombres no se ven en el juego y no dicen cuántos pasos hay.
- **Kilómetros aproximados** («unos 150 km»): se entienden al momento, pero no existen en el juego y fallan hasta un tercio según la
  latitud. **No se recomiendan.**

### 3. Precisión: por provincia (baronía), no por condado

El mapa del generador ya calcula el centro de cada provincia, incluidas las zonas de mar (`_compute_map`), pero el manifiesto solo guarda
los centros de los condados. Para la ubicación conviene trabajar por provincia:

- **La interfaz publica el ID de la provincia:** `UIntToString(GetCurrentLocation.GetID)`, que siempre es válido para un personaje vivo.
  - La cadena `GetCurrentLocation.GetCounty.GetTitle.GetKey` no sirve en el mar.
  - `Select_CString` y `And` no cortocircuitan (lección de 0.4.1 y 0.6), así que habría que protegerla.
  - El volcado no tiene ningún `Province.IsSea`.
- **El manifiesto gana una tabla `provincia → (x, y, condado)`:**
  - 13 269 provincias, unos 260 KB de JSON;
  - las zonas de mar llevan el condado vacío;
  - se sube `CACHE_VERSION` de `province_map` (hoy `province-map-2`), porque cambia lo que guarda la caché.
- **El rumbo sale de los centros de las provincias.** Un ejército en una baronía del borde de un condado grande se orienta mejor así.
- **La distancia en condados sale del condado de cada provincia.**

### 4. Origen del rumbo: decisión del jugador

Hay tres candidatos:

- **Tu capital** (`GetPlayer.GetCapitalLocation`): es fija y sirve de mapa mental de «casa».
- **Tu ubicación actual** (`GetPlayer.GetCurrentLocation`): cambia cuando diriges un ejército o viajas. En tu propia F1 daría siempre
  «aquí».
- **El foco de Alt+X** (`aac_province_focus`): el último lugar visitado con Alt+X o con las vecinas. Es útil para ir de un sitio a otro,
  pero cambia sin que se note.

**Propuesta:**

- **Por defecto, tu capital.** Si no tienes capital (aventurero), tu ubicación actual.
- **En tu propia F1**, lo útil es de tu capital a tu ubicación («Ubicación: Ailech. Oeste, condado vecino de tu capital»), que dice lo
  lejos que estás de casa. Con el mismo origen sale solo.

**Diferencia con el menú de vecinos:** allí el origen es la capital del personaje de la ficha, no la tuya. Son preguntas distintas («dónde
está respecto a mí» frente a «dónde están sus vecinos respecto a él»). El texto debe decir siempre el origen («de tu capital») para que no
se confundan.

### 5. Intro: ir a la ubicación, que es el clic nativo del enlace

Intro sobre la fila hace lo que hace el clic del enlace de la ubicación, y deja el foco del mod en ese lugar:

1. `OpenGameViewData('holding_view', {W}.GetCurrentLocation.Self)` abre la vista de la propiedad. La hoja de la vista de condado
   (county_sheet) la lee y toma el foco.
2. `{W}.GetCurrentLocation.PanCameraTo` mueve la cámara.
3. `aac_province_focus` pasa a la baronía de la ubicación (`GetCurrentLocation.GetTitle.GetKey`). Alt+X y Ctrl+Mayús+números siguen desde
   allí, como tras abrir una vecina.

Es el mismo par de llamadas que la navegación de vecinas (`province_navigation.py:576-577`), confirmado en las sesiones 6accfbbe y
0eaa2311. La acción no recarga la fila (`reread=False`), como las otras filas que abren una ventana.

**En el mar no hay propiedad que abrir.**

- **Qué hace la acción:** solo `PanCameraTo`, sin cambiar el foco de Alt+X, y anuncia «En el mar: cámara movida».
- **Cómo se decide en la interfaz:** con una condición segura, que hay que comprobar. Las candidatas son
  `GetCurrentLocation.GetHolding.IsValid` y `GetCurrentLocation.GetTerrainKey`; la compañera sabe por el ID si la provincia es de mar,
  pero la acción se decide en la interfaz.

**Alternativa a valorar:** `Character.ZoomCameraTo`, el clic del outliner sobre un personaje. Centra la cámara en el personaje o en su
ejército sin abrir nada. Podría ir en Ctrl+Intro si el jugador quiere solo mover la cámara y quedarse en F1.

### 6. Detalle (Mayús+V)

El tooltip del enlace (sección A): el título con lo que tiene debajo, el subtítulo de rango y el texto estándar del título, seguido de
«Intro para ir a la propiedad». Va con la misma puerta que la fila (`IsAlive`) y `lazy=True`. Así se evita repetir la lección de 0.7.2, en
la que unas acciones se leyeron fuera de la puerta perezosa.

### 7. Encarcelados

Ser fiel al juego significa seguir diciendo «Encarcelamiento por X», porque la tarjeta del juego no dice la ubicación en ese caso. Pero el
personaje sí tiene ubicación: la de su carcelero.

Pregunta: ¿se añade «, en Ailech, oeste…» y se permite Intro también para los encarcelados?

## Transporte

La fila sigue saliendo por AACF1. Como en AACNB1, el texto lleva una cola técnica que la compañera convierte en voz y retira antes de
hablar, por ejemplo `Ubicación: Ailech|AACLOC~<id provincia>~<id provincia origen>`. Si la compañera no tiene el mapa (manifiesto viejo),
dice solo el texto del juego.

El origen se publica también como ID de provincia: capital o ubicación del jugador, según la decisión del punto 4.

**El texto cambia cuando el personaje se mueve.** La fila ya se vuelve a evaluar mientras está a la vista. La ubicación de un ejército
cambia cada pocos días, así que hay que comprobar que no repite la lectura en cada movimiento si el jugador no ha pulsado nada.

## Pendiente de comprobar en el juego

- Si abrir `holding_view` desde F1 cierra la ventana de personaje (comparten el lado izquierdo), y adónde lleva Escape después: ¿al mapa
  o de vuelta a F1?
- Si `GetCurrentLocation` sigue al ejército de un comandante y a un personaje que viaja (en el registro, con la fila leída en dos fechas
  distintas).
- Qué título devuelve `Province.GetCoATitle` y el texto de `GetCOADefaultTooltip` en una baronía.
- Qué condición distingue sin errores una provincia de mar en la interfaz.

## Pruebas previstas

- Generador:
  - la tabla de provincias del manifiesto;
  - el rumbo y los condados de distancia con datos reales: Úlster → Ailech da oeste y condado vecino; otro caso con estrecho; otro por
    mar (Islandia);
  - `CACHE_VERSION`.
- Compañera: la conversión de la cola técnica en voz, con todos los casos de la tabla del punto 1, y la ausencia de mapa.
- Interfaz (`GuiEvaluator`):
  - Intro abre la vista, mueve la cámara y fija el foco;
  - en el mar solo mueve la cámara;
  - la fila no lee objetos nulos fuera de su puerta.

## Preguntas para el jugador

1. **Unidad de distancia:** ¿condados de distancia (recomendada), bandas del juego (cerca/media/lejos) o las dos?
2. **Origen:** ¿tu capital (recomendada; tu ubicación si no tienes capital), tu ubicación actual o el foco de Alt+X?
3. **Intro:** ¿abrir la vista de la propiedad y mover la cámara, como el clic del enlace (recomendada)? ¿Y Ctrl+Intro para solo centrar
   la cámara en el personaje o su ejército, sin salir de F1?
4. **Encarcelados:** ¿añadir también su ubicación y permitir Intro?
5. **Alcance:** ¿solo la fila de F1, o también las demás listas de personajes (familia, corte, consejo), con Intro en una fila de persona
   reservado ya para abrir su F1?
