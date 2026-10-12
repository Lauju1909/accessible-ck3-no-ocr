# Investigación: ventana de memorias (recuerdos) — 12 de octubre de 2026

Estado: **investigado**, sin código. CK3 1.20.0.3; funciones comprobadas en el volcado
`runtime/api-1.20.0.3-research/logs/data_types` (3 de octubre de 2026). Candidata para
0.3.9 junto a declarar guerra (docs/ventanas-sin-accesibilidad-2026-10-12.md).

## Qué es

La lista de recuerdos de un personaje: cosas significativas que le han pasado
(bodas, muertes de familiares, guerras, viajes…), con su fecha. El juego tiene
**398 tipos de recuerdo** en 22 archivos (`common/character_memory_types`), agrupados
por categorías (positivo 238, negativo 132, importante 75, relaciones 60, marcial 45,
familia 45, muerte 42, infancia 40, menor 33, guerra 33, viaje 29…). Los recuerdos
también los consultan los eventos: algunos solo ocurren si el personaje recuerda algo.

«Ver memoria» **no es una interacción** del menú: es un botón de la ficha.

## Cómo se abre en el juego

- Botón `open_memories` de la cabecera de F1 (`window_character.gui:158`), con el
  tooltip «Ver los recuerdos de este personaje»:
  `onclick = "[ToggleGameViewData( 'memories', Character.GetID  )]"`.
  En el juego ese grupo de botones solo aparece al pasar el ratón por el retrato
  (`show_character_buttons`); el mod llamaría a la función directamente.
- No hay atajo del juego ni otra entrada (el tipo `button_open_memories` de
  `shared/buttons_icons.gui` no se usa en ninguna ventana; el botón parecido de
  `window_dynasty_house.gui` abre el historial de relaciones de la casa, no las
  memorias).
- Funciona también con personajes muertos: el juego muestra la causa y la fecha de la
  muerte y, si no hay recuerdos, «Estos recuerdos se han perdido en el tiempo…».

## La ventana

`gui/window_memories.gui` (315 líneas, 5 acciones, 1 lista). Raíz `memories_window`,
`layer = top`, movible, centrada; contexto `MemoriesWindow` y, en la raíz,
`datacontext = "[MemoriesWindow.GetCharacter]"` (Character). Sin `_show`/`_hide`
propios (`using = Animation_ShowHide_Standard`), como el menú de interacciones: la
apertura se seguiría con un latido.

De arriba abajo:

| Parte | Qué muestra | Función |
|---|---|---|
| Cabecera | «Memorias de Harold» | `MEMORIES_WINDOW_HEADING`, con `MemoriesWindow.GetCharacter.GetShortUINameNoTooltip` |
| Copiar | Copia todas las memorias al portapapeles, con fecha («[fecha]\n[descripción].») | `MemoriesWindow.CopyMemoriesToClipboard` |
| Fijar | «Fija esta ventana para impedir que salte a otros personajes» | `MemoriesWindow.TogglePinned`, `IsPinned` |
| Cerrar | Botón de la cabecera (Escape) | `MemoriesWindow.Close` |
| Texto de introducción | «Estos son recuerdos significativos de …» | `MEMORY_INFO` |
| Muerte | Causa y fecha, si ha muerto | `CHARACTER_DEAD_TOOLTIP` |
| Orden | Cambiar el orden (más antiguos o más recientes primero) | `MemoriesWindow.ToggleListOrder`, `IsListOrderDescending` |
| Lista | Una fila por recuerdo: icono del tipo (tooltip: su nombre), descripción y fecha | `MemoriesWindow.GetFilteredMemories` (`CharacterMemory`) |
| Vacía | «Aún no ha pasado nada reseñable…» o, si ha muerto, «Estos recuerdos se han perdido en el tiempo…» | `CHARACTER_HAS_NO_MEMORIES` |

Cada fila (`CharacterMemory`):
- `GetDescription` en `MEMORIES_WINDOW_ENTRY` («[descripción|U].»): según el
  estándar del juego, en primera persona y en pasado.
- `GetCreationDate.GetString`: la fecha.
- `GetType.GetIcon` con el tooltip `GetName`: el tipo, sin perspectiva.
- Un botón de depuración (`AddWatchWindow`) que no interesa.

Funciones que el juego tiene pero esta ventana no usa:
- `MemoriesWindow.HasRequiredCategory(cat)` y `ToggleRequiredCategory(cat)`: un
  **filtro por categoría** (positivos, negativos, guerra…) que la interfaz del juego no
  ofrece. De ahí el nombre `GetFilteredMemories`.
- `CharacterMemory.GetEndDate`, `HasDuration`: algunos recuerdos caducan.
- `CharacterMemory.GetSecondPerspectiveDescription`, `GetThirdPerspectiveDescription`,
  `GetOwner`, `Custom(…)`.
- `CharacterMemoryType.GetName(arg)`, `HasCategory(arg)`.

## Propuesta de lectura

Hoja nueva en la capa de diálogos (encima de F1), apertura por latido, con un
protocolo de dos letras (p. ej. `AACME1`):

1. «Memorias de Harold». Mayús+V: el texto de introducción.
2. Si ha muerto: la causa y la fecha.
3. «Orden: más antiguos primero. Intro: invertir» (`ToggleListOrder`; el cursor
   vuelve al primer recuerdo).
4. Los recuerdos, con la fecha delante y «N de M» (ejemplo inventado: «15 de
   septiembre de 1066: Me casé con Ealdgyth»; el texto real es el del juego, en
   primera persona). Mayús+V: el tipo y, si caduca, la fecha de fin.
5. Vacía: el texto del juego.
6. «Fijar la ventana» o «Dejar de fijar» (Intro), si se quiere conservar.
7. Escape cierra (nativo) y vuelve a F1.

Para abrirla, la opción más sencilla es un elemento de F1, por ejemplo «Memorias:
Intro para abrir» en la categoría Identidad, que llame a
`ToggleGameViewData('memories', CharacterWindow.GetCharacter.GetID)`. Otra opción es
un atajo propio de F1, que habría que auditar.

## Riesgos e incógnitas

- **Clase de ventana sin comprobar.** Basta con abrirla una vez con el mod instalado:
  la sonda AACZ1 la registra en debug.log. Como el menú, probablemente ninguna.
- **«Saltar a otros personajes».** Sin fijar, la ventana probablemente cambia de
  personaje al abrir otra ficha. Hay que comprobarlo: la identidad de la hoja (el
  personaje) cambiaría con ella.
- **Textos largos y muchos recuerdos**: un personaje viejo puede tener decenas. La
  lista se recorre de uno en uno; el orden nativo decide cuál sale primero.
- **Contextos de la localización**: `MEMORIES_WINDOW_HEADING` y `MEMORY_INFO` usan
  `MemoriesWindow`; por la lección de las cabeceras («no pasan por Localize con
  contexto»), conviene montarlos con sus funciones y no con `Localize`.
- **Copiar al portapapeles** puede ser útil para leer todas las memorias seguidas en
  un editor de texto con el lector de pantalla, pero cambia el portapapeles del
  jugador sin avisar. Mejor como acción explícita y anunciada.

## Decisiones para el jugador

1. ¿Cómo se abre: un elemento en F1 (Intro) o una tecla propia?
2. ¿Orden por defecto: el del juego, o siempre los más recientes primero?
3. ¿Se ofrece «Copiar al portapapeles»?
4. ¿Se ofrece el filtro por categoría (positivos, negativos, guerra…)? El juego tiene
   la función, pero su interfaz no la muestra: sería una ayuda propia del mod.
