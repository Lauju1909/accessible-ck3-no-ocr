# Casa y dinastía, fase 2 (0.5.8)

Pedido del jugador (17 de octubre de 2026): continuar la fase 2 de casa y dinastía. **Estado: legados, relaciones de casa e historia probados con lector; la aspiración (ninguna casa probada la tiene) y el desbloqueo de un perk con su confirmación, sin probar. Suite completa y pruebas de instalación aprobadas.**

Alcance de la 0.5.8: tres ventanas que se abren desde la hoja de casa y dinastía (0.5.7). El resto de la fase 2 queda para la 0.5.9: árbol dinástico, personalización,
casa confederada, domicilio del jefe, orden de la lista de casas (el desplegable nativo no tiene una función que fije el orden) y filtros de la lista de miembros.

## Legados (`legacy_sheet.py`, AACLG1, `aac_lg_`)

Intro sobre «Coste del siguiente legado» en la categoría Dinastía abre `dynasty_legacy_window` (`OpenGameViewData('dynasty_legacy_window', Dynasty.GetID)`, el botón nativo).
Una categoría: «Legados dinásticos X. Renombre: N. Coste del siguiente legado: M» (Mayús+V: el progreso), legados desbloqueados, la explicación del juego (se compone a mano
según seas o no el dinasta: las claves nativas usan contexto) y los legados como lista de dos niveles (`NestedRows`): «Aventura: 1 de 3 desbloqueados» y sus perks
(«Exploradores, se puede desbloquear. Intro: desbloquear» / «desbloqueado» / «bloqueado»). Mayús+V sobre un perk da su efecto, el motivo si no se puede y su coste. Intro sobre un
perk desbloqueable llama a `DynastyView.SelectPerk`, y el juego abre su confirmación (la hoja de confirmaciones la lee; la elección del rasgo asociado queda sin hoja).
La ventana es a pantalla completa: se declararon `IsFullScreenWindowOpen` y el modo de la interfaz desde el principio (lección de 0.4.1); la sonda AACZ1 dirá cuáles activa.
La confirmación del perk es otra raíz del mismo archivo (`foreign_roots`).

## Aspiración de casa (`house_aspiration_sheet.py`, AACHA1, `aac_ha_`)

Intro sobre «Aspiración de casa» en la categoría Casa abre `house_aspiration_window` (`ToggleGameViewData`); solo el jefe de la casa puede: si no, la fila dice el motivo.
Las dos disposiciones de la ventana comparten datos, y la hoja los lee: aspiración actual y nivel, aviso de inactiva, enfriamiento, coste, las aspiraciones disponibles (Intro
elige; Mayús+V el efecto del cambio) y los niveles de la elegida (Intro elige el nivel; Mayús+V lo describe). **Ctrl+Intro** cambia o mejora la aspiración
(`CreateCommandPopup`, que abre la confirmación del juego, y la ventana se cierra); si el juego no lo permite, anuncia el motivo (`GetCommandDesc`). Los botones nativos
(Intro y Alt+C) quedan cedidos mientras la hoja tiene el foco.

## Historia de una relación (`house_relation_history_sheet.py`, AACHR1, `aac_hr_`)

Intro sobre una relación en «Relaciones de casa» abre la historia (`ToggleGameViewData('house_relation_history_window', …)`). Solo lectura: la relación actual
(Mayús+V: el tooltip del juego) y cada cambio con fecha, descripción, cuánto cambió y el nivel al que llegó. La ventana no tiene `_show`/`_hide`: apertura por latido.

## Cambios técnicos

- Tres hojas registradas (`campaign_sheets.py`, capa `dialog`, antes de los miembros y la casa).
- Instalador: `window_house_aspiration.gui` y `window_house_relation_history.gui` entran en el inventario gestionado (`dev-common.ps1`, nueva prueba en
  `test-dev-install.ps1`; las pruebas de versiones anteriores los retiran del recibo); `window_dynasty_legacy.gui` ya estaba en el de eventos.
- `build_mod.py` busca el juego también en `D:\SteamLibrary` (CK3 se movió de biblioteca el 17 de octubre de 2026) y `test-dev-install.ps1` usa `Resolve-DevGameRoot`.
- Pruebas: `tests/test_house_detail_sheets.py`.

## Prueba del jugador (17 de octubre de 2026, sesión del 20:25 UTC; casas Kimiko, Godwin, Yngling, Normandie y Clare)

**Confirmado:** Intro sobre «Coste del siguiente legado» abre los legados; se leen la cabecera, los desbloqueados, la explicación, los legados con «0 de 5 desbloqueados» y sus perks
(«bloqueado»), con Mayús+V (efecto, advertencias de legado anterior y coste). Escape vuelve a la casa. Sonda AACZ1: los legados activan solo `IsLeftWindowOpen` y no cambian el modo
de la interfaz (se retiraron `gui_mode` y `DECLARABLE`). Sin errores nuevos ni `console.cpp:1245`. Las casas probadas no tienen aspiración (la fila no aparece), como el juego.

**Fallo corregido:** en Godwin y Yngling, que tienen 2 relaciones de casa («Relaciones de casa 2» en el juego), la categoría Relaciones no decía nada: la fila no publicaba y las teclas
quedaban mudas. En Normandie y Clare (sin relaciones) el mensaje de vacío sí se leía. La fila usaba cadenas por `HouseRelationItem.GetRelation…`; ahora, como la fila nativa,
tiene la casa opuesta y la relación como datacontext (`Rows.context` admite varios) y usa `HouseRelation.GetLevel`, `GetLatestChangeDescription` y `GetTooltip`.
Eso no bastó: una versión de diagnóstico con una fila por expresión (sesión del 20:55 UTC) mostró que nivel, nombre de la casa, opinión, tooltip y `GetName` se leen y que
**`HouseRelation.GetLatestChangeDescription` es la que falla** (silencia la fila entera). La fila ya no la usa: el último cambio se lee en la historia (`HouseRelationChange.GetDescription`).
Prueba nueva en `test_house_sheet.py`.

**Confirmado tras el arreglo (sesión del 21:12 UTC):** en Godwin, «Neutral con la casa Dunkeld. Opinión: 0. Intro: ver la historia. 1 de 2»; Intro abre «Historia de la relación entre las
casas Godwin y Yngling. Relación actual: Neutral» con su cambio fechado y su nivel; Escape vuelve a la relación; Mayús+V da el tooltip. «1 cambio» se pluraliza bien.

## Incógnitas pendientes

1. `ToggleGameViewData('house_aspiration_window', DynastyHouse.Self)` y el resto de la ventana de aspiración (nunca abierta: ninguna casa probada la tiene).
2. Clases de ventana de la aspiración y de la historia (la sonda AACZ1 de la historia no se miró; la aspiración, sin abrir).
3. `GetLevelName`/`GetLevelDesc` con el índice de la fila y `IsSelectedLevelIndex` en la aspiración.
4. La elección del rasgo de la confirmación de un perk de legado y Intro sobre un perk desbloqueable.
(Confirmado: `OpenGameViewData` de legados, `ToggleGameViewData` de la historia con `HouseRelation.Self` y la lectura de `GetChangeAmount` con signo.)

## Acceso al domicilio del jefe (17 de octubre de 2026)

A petición del jugador se añade primero solo la entrada, para abrir la mansión japonesa y obtener una captura de su ventana antes de adaptar el interior. En la categoría Casa, después de Miembros vivos, aparece «Residencia: [nombre]. Ubicación: [baronía]. Intro: abrir» si el jefe de la casa mostrada tiene domicilio. Mayús+V lee `Domicile.GetMapPinTooltip(GetPlayer.Self)` e Intro llama al callback original `ToggleGameViewData('domicile', Domicile.Self)`, con el domicilio del jefe como datacontext y creación lazy. No se cierra la casa desde este callback.

Comprobación técnica: `python -B -m unittest discover -s tests -p test_house_sheet.py -v`, 10 pruebas aprobadas, incluida apertura del domicilio mostrado y tooltip. Por indicación expresa del jugador no se ejecuta la suite completa. El interior de la mansión y la apertura real con lector siguen pendientes de validación del jugador.