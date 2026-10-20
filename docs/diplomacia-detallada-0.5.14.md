# Vista detallada de Diplomacia en F1 (0.5.14)

Pedido del jugador (20 de octubre de 2026): una vista detallada de Diplomacia al margen de lo que ya lea la categoría de F1, porque en la ventana
el detalle de cada aliado solo aparece pasando el ratón sobre las banderas. La partida debe ser también fiel visualmente (el jugador es ciego y
puede retransmitir), así que el atajo reproduce el botón nativo en vez de solo leer.

## Qué hace el juego

El botón «Diplomacia» (`vbox_diplomacy_box`, `window_character.gui:5031`) tiene dos `onclick`:

1. `SetMapMode( Select_CString( CharacterWindow.AreDiplomacyExpanded, 'realms', 'diplomatic_relations' ) )`
2. `CharacterWindow.ToggleExpandedDiplomacy`

Con la vista expandida (`diplomacy_expanded`, línea 4030) la ventana oculta las pestañas y lista cada elemento con su escudo o icono, la
puntuación de guerra (`DiplomacyItem.GetWarScoreFraction`), el texto `DiplomacyItem.GetInfo` visible sin ratón y los dos retratos del motivo. El mapa
pasa al modo de relaciones diplomáticas. El botón solo existe con elementos (`GetDataModelSize(CharacterWindow.GetDiplomacyItems) > 0`).

## Qué hace el mod

- **Alt+D** (`_alt_d`) en F1: un botón invisible que ejecuta esos dos clics, en el mismo orden y conservando el callback nativo. Anuncia, con el estado
  previo, «Vista detallada de diplomacia abierta, N elementos. Mapa de relaciones diplomáticas. Alt+D la cierra.» o «Vista detallada de diplomacia
  cerrada.». Sin elementos, un segundo botón dice «Este personaje no tiene elementos de diplomacia.» y no hace clic.
- Solo actúa con el foco de F1 y Alt sin Ctrl ni Mayús (`CharacterSheet.diplomacy_key`).

## Auditoría del atajo

Alt+D es `domicile`, `faith_details`, `holy_site_inventory` y `mass_directives` en `game/gui/shortcuts.shortcuts` (líneas 184, 205, 206, 214), más el alias
`_alt_d`. En `window_character.gui` no hay ningún receptor. De los cuatro:

| Atajo | Dónde | Tratamiento |
|---|---|---|
| `domicile` | `hud.gui:3553`, `hud_camp_button` (solo nómadas y aventureros) | cede con `enabled = Not(And(foco F1, Alt))` en `character_sheet.adapt_hud`; se rechaza la generación si el botón cambia |
| `faith_details` | `window_faith.gui:413` | ventana propia, sin hoja; no se cede |
| `holy_site_inventory` | `window_holy_site.gui:254` | ídem |
| `mass_directives` | `window_my_realm.gui:3487` | ventana del reino; no se cede |

Las tres últimas solo chocan si su ventana está abierta a la vez que F1 con el foco; con una ventana nativa encima el foco pasa a `native` y la hoja no actúa.

## Comprobado y pendiente

- **Comprobado técnicamente**: `test_alt_d_toggles_the_native_diplomacy_view` (clics, orden, anuncio previo, motivo sin elementos, modificadores) y
  `test_hud_camp_button_cedes_alt_d_to_the_sheet`.
- **Pendiente del jugador**: abrir F1 con aliados, Alt+D dos veces, y revisar `reader.jsonl` (aviso `nativekey`) y `error.log`. Sin comprobar en vivo: qué pasa
  con las categorías de pestaña de F1 mientras la vista está abierta (las pestañas se ocultan, pero los modelos de datos siguen existiendo), si cambiar de
  personaje conserva la vista, y el aspecto del mapa de relaciones.
