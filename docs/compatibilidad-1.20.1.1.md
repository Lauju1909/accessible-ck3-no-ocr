# Contrato migrado a CK3 1.20.1.1 — 0.5

Steam actualizó CK3 a **1.20.1.1** (Crozier, parche 1.20.1 del 13 de octubre de 2026) y el generador, que solo
admitía 1.20.0.3, dejó de instalar. Se actualizaron por revisión de hashes exactos, sin cambiar la lógica:

- `tools/build_mod.py`: `GAME_VERSION` y los hashes de `hud.gui`, `shared/portraits.gui`, `shared/cooltip.gui`,
  `multiplayer_lobby.gui`, `multiplayer_types.gui`, `shared/buttons.gui`, `ck3.exe`, `frontend_main.gui` y `shortcuts.shortcuts`.
- `tools/new_game.py`: hash de `frontend_bookmarks.gui`.
- `tools/geography_contract.json` y `tools/province_navigation.py`: `00_landed_titles.txt` y `geographical_region.txt`.
- `tools/event_contract.json`: 41 archivos GUI (entre ellos `window_character`, `window_military`, `window_intrigue`, `big_event_window`).

Comparados a mano (frente a la salida anterior): `hud.gui` (atajos nuevos `royal_court`, `increase_speed_2`, `decrease_speed_2`),
`frontend_main.gui` (el menú espera a `ShouldHoldForCharacters`) y `frontend_bookmarks.gui`. **Sin comparar** el resto: la
generación completa pasa porque los marcadores estructurales de cada hoja siguen presentes. La evidencia de
`docs/evidencia/funcion-personajes-1.20.0.3.json` es histórica y no se reescribe (la prueba fija su versión).
