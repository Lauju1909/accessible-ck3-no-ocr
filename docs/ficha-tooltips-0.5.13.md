# Ficha F1: información y tooltips que faltaban (0.5.13)

Origen: el jugador comparó la ventana del personaje con F1 (capturas del 20 de octubre de 2026) y pidió lo que la ventana muestra con iconos y
tooltips y F1 no leía. Todo está en `tools/character_sheet.py`; `tools/sheet_engine.py` gana `Rows.person_when`.

| Elemento de la ventana | Antes | Ahora |
|---|---|---|
| Aliados de Diplomacia | solo el tooltip; Mayús+V mudo | `DIPLOMACY_ROWS`: Mayús+V con nombre, edad, título, fuerza militar, relación, opiniones y desglose, fe, cultura y casa; Intro abre la ficha (`person_when = Character.IsValid`) |
| Icono de estrés (`PLAYER_STRESS_TOOLTIP`) | mudo | `stress` (Identidad, solo el jugador); Mayús+V: efectos y progreso |
| Icono de idiomas (`KNOWN_LANGUAGES_TOOLTIP`) | mudo | `languages` (más de un idioma); Mayús+V: límite |
| Encontrar cónyuge | mudo | `find_spouse` (Personas clave); Intro abre `marry_off_interaction`; Mayús+V: tooltip con los bloqueos |
| Legitimidad (`legitimacy_hud_tooltip`) | sin detalle | nombre del nivel y puntos |
| Cultura (`culture_tooltip_click`) | sin detalle | etos, herencia, idioma, tradición marcial y personajes |
| Fe (`rite_tooltip_click`) | sin detalle | rito, si es principal y de qué fe, si es el tuyo, cabeza del rito, descripción |
| Gobierno | sin detalle | `GetGovernment.GetDescription` |
| Título del señorío (escudo) | solo texto | tooltip del escudo; Intro abre la ventana del título |
| Filas de Títulos | solo texto | `Title.GetCOADefaultTooltip`; Intro abre el título |
| Opinión de cada persona | solo el número | causas (`GetOpinionHeadingText` + `GetOpinionBreakdownText`) en personas clave, familia, relaciones, cortesanos, súbditos y aliados |
| Efecto del temor del señor y del anfitrión | mudo | `GetDreadEffectTooltipFor` en el detalle |
| Icono del tipo de matrimonio | mudo | `GetMarriageIconTooltip` en el detalle del cónyuge |
| Iconos de sucesión (`player_succession_` y `title_succession_result_type_tooltip`) | mudos | `succession_player` y `succession_title` (Señorío y recursos), con el heredero de reserva |

## Decisiones y errores aprendidos

- El texto de la fila de un aliado es el tooltip del juego; `DiplomacyItem.GetInfo` lo repetía y se quitó del detalle.
- `GetPlayer.GetOpinionOf(Character)` falla en el juego («Could not find data system function 'Character'»); el argumento es `Character.Self`.
- `PERSONS` sobrescribía el detalle de todos sus elementos con `<persona>.GetRelationToStringExtended`; sin persona dejaba `None.…` y un error único
  al cargar. Ahora solo lo hace con los elementos que tienen persona.
- La ventana del título no tiene hoja: Intro la abre muda. Se avisa «Abriendo el título. Su ventana aún no tiene lectura; Escape la cierra».
- «Rito» es el nombre de esta versión para la fe; sus funciones solo están en la GUI y la localización, no en el volcado de `data_types`
  (`test_member_names_exist_in_engine_or_native_gui` lee ahora también `cooltip.gui` y `succession_laws_l_spanish.yml`).

## Verificación

Pruebas: `test_character_sheet` (aliados, estrés/idiomas/legitimidad/cultura/cónyuge, opinión/sucesión/matrimonio, fe/gobierno/títulos).
Confirmado por el registro del jugador en cinco sesiones sin errores de script. Sin comprobar en vivo: idiomas, tipo de matrimonio, efecto del
temor del señor, detalle de Gobierno.

## Pendiente

Hoja propia para la ventana del título; divergencia del rito; variante «realm» de la sucesión (`GetRealmSuccessionResultType*`);
orientación sexual (su tooltip repite el texto ya leído); casos puntuales: jefe religioso, organización, arrendamiento teocrático, corte real,
diarquía y radiancia.
