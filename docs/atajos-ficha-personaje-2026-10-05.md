# Alternativas a Alt+D para la ficha — 5 de octubre de 2026

**Continuación:** el jugador autorizó después implementar la lectura.
[0.1.25 utiliza Alt+I](ficha-personaje-0.1.25.md); su prueba física sigue pendiente.
La auditoría siguiente conserva el estado anterior a esa implementación.

El jugador pidió investigar **Ctrl+D, Alt+I y Ctrl+I antes de implementar**
el cambio. Resultado: **Alt+I es la candidata recomendada**. No se encontró
una acción asociada en los archivos revisados de CK3 1.20.0.3 (Crozier).
La elección no se ha aplicado a la sonda ni al mod instalado.

Estado: **investigado mediante archivos locales**. No hay comprobación viva
ni confirmación del jugador para las nuevas combinaciones. La confirmación
anterior de Alt+D conserva su alcance y no se transfiere a Alt+I.

## Resultado por combinación

| Combinación | Hallazgo | Conclusión |
| --- | --- | --- |
| Ctrl+D | `map_mode_13`, modo de mapa de desarrollo; además, acciones en editores del motor. | Ocupada en campaña; descartarla para este uso. |
| Alt+I | Solo la declaración genérica `_alt_i = "alt+i"`; ningún receptor GUI ni otra acción encontrada. | Mejor candidata en esta instalación. |
| Ctrl+I | `create_infobox_node` en el editor de nodos; también existe el alias genérico `_ctrl_i`. | Sin uso normal de campaña encontrado, pero no está libre en todos los contextos del motor. |

Las rutas siguientes son relativas a la instalación
`C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`.

- **Ctrl+D:** `game/gui/shortcuts.shortcuts:80` declara `map_mode_13`.
  `game/gui/hud.gui:6200–6201` vincula el botón a
  `SetMapMode('county_development')` y a ese atajo. Otro receptor aparece en
  `game/gui/shared/mapmodes.gui:852`. El alias genérico `_ctrl_d` de la línea
  420 no elimina esas asignaciones.
- **Alt+I:** `game/gui/shortcuts.shortcuts:609` declara `_alt_i`. La presencia
  de este nombre permite referenciar la combinación desde una GUI; por sí sola
  no demuestra que haya un control que la capture. No se encontraron usos del
  alias ni receptores con la combinación literal.
- **Ctrl+I:** `clausewitz/gui/node_editor/shortcuts.shortcuts:15` declara
  `create_infobox_node`. `clausewitz/gui/node_editor/graph_panel.gui:370–371`
  lo conecta con `GraphPanel.CreateInfoBoxNode`, un cuadro de información
  comentable. El alias genérico del juego está en
  `game/gui/shortcuts.shortcuts:425`.

Ctrl+D también aparece como `selection_clear` en el editor de nodos y como
`mapobjects_tool_deselect`, `selection_clear` y `mask_painter_clone` en el
editor de mapas. Son usos adicionales; el conflicto del mapa de desarrollo
ya basta para descartarla en una ficha reutilizable en campaña.

## Alcance de la revisión

Se buscaron las combinaciones y sus alias sin distinguir mayúsculas, en los
**ocho catálogos `.shortcuts`** y los **558 archivos `.gui`** encontrados bajo
la instalación, incluidos `game`, `clausewitz` y `jomini`. Se comprobaron los
receptores de las acciones encontradas. La versión procede de
`launcher/launcher-settings.json`.

En el perfil habitual de OneDrive, `dlc_load.json` declara únicamente
`mod/alfreds-accessible-ck3.mod` como mod habilitado. No se encontraron las tres
combinaciones ni sus alias en los archivos GUI/shortcuts de los mods del perfil.

También se revisó **NVDA 2025.3.2**, configuración de teclado `desktop` e idioma
de interfaz `en`: listas de órdenes instaladas en inglés y español, gestos
personalizados, perfiles y fuentes de complementos consultadas. No se encontró
una asignación global a Alt+I. Las coincidencias de Ctrl+D/Ctrl+I en los gestos
españoles corresponden a contextos de aplicaciones ofimáticas; la coincidencia
Ctrl+I de Audiocinemateca es un manejador de su propia ventana. No son evidencia
de que NVDA capture esas teclas mientras CK3 tiene el foco.

Esto es una auditoría estática de los archivos disponibles, no una prueba de
despacho físico ni una garantía sobre atajos internos del ejecutable, otros
programas, complementos compilados o futuras versiones y configuraciones.

SHA-256 de los catálogos con los hallazgos:

- `game/gui/shortcuts.shortcuts`:
  `D2AA3A6F3A9DE9729D778E240920E5A15F724D1F5B0ADEE5861EF6831797CD66`.
- `clausewitz/gui/node_editor/shortcuts.shortcuts`:
  `A04CAFA8B5D7D9075D8D0C1C5CCDE047D1CE05D57EAB341BBC93C21CA9F91F84`.
- `jomini/gui/map_editor/mapeditor.shortcuts`:
  `3E5DD769B8DA5D904C59C6C46AFB01AB80B06D3D360214F13267D5FF892CEEC7`.

## Antes de dar el cambio por validado

La recomendación es mover el diagnóstico y la futura ficha a **Alt+I**.
Al implementar el cambio, habrá que verificar con la sonda la pulsación física,
un callback por pulsación y el anuncio oído por el jugador. La reutilización
en campaña necesitará su propia prueba de contexto y competencia de atajos.
Si aparecen receptores competidores, ceder mediante `enabled`, manteniendo
atajos fijos; no recurrir a cambiar dinámicamente `shortcut` a `tab_14`.

Esta revisión no cambia código, payloads, instalación ni registros de CK3.
No se ejecutó el juego ni se repitieron pruebas funcionales por estos cambios
de documentación. Antecedentes: [investigación de la ficha](ficha-personaje-investigacion-2026-10-03.md)
y [sonda de carga y callback](sonda-carga-personaje-2026-10-03.md).
