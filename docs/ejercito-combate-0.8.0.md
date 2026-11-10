# Hojas del ejército y del combate — 0.8.0

Fase 2 de `docs/diseno-vista-ejercito-2026-11-10.md`. Estado: **implementada y comprobada técnicamente; sin probar por el
jugador**. Solo lectura. La sonda de la fase 1 está en `docs/sonda-ejercito-2026-11-10.md`.

## Qué hace

- **Ejército** (`tools/army_sheet.py`, AACAR1, `aac_ar_`, `army_window`, `IsGameViewOpen('army')`). Orden de la ventana: cabecera
  («Ejército. 1º Ejército de Úlster. 1261 soldados. En movimiento…»), botín (asalto o trueque), desgaste, suministros, comandante
  («(tú)», ventaja, «comandado por el gobernante») o «Sin comandante», soldados con calidad y máximo, tropas especiales, una fila
  por tipo de tropa, caballeros aclamados, estado, ejército automático y «Siguiendo a …». Mayús+V lee el tooltip de cada dato.
  B y N son nativas y la hoja lee la cabecera del ejército nuevo.
- **Combate** (`tools/combat_sheet.py`, AACBT1, `aac_bt_`, `combat_window`, `IsGameViewOpen('combat')`). Cabecera (resultado,
  nombre de la batalla, fase), cada bando (comandante, estandarte, soldados, luchando y en desbandada, persecución, campeones),
  ventaja y tiradas (solo antes de la persecución), terreno, hombres de armas de cada bando con sus cifras, «Ir allí» y
  «Cerrar» (Intro). El comandante se lee solo con su datacontext y `lazy`; sin él, «Sin comandante».
- **Barra lateral**: seleccionar un ejército dice «Ejército seleccionado.» y la hoja de su ventana toma el foco.
- **Teclas nativas del ejército** (decisión del 10 de noviembre): J (disolver) **cedida** mientras la hoja tiene el foco
  (no hay acciones todavía); G, F, Alt+F y Alt+R actúan y se anuncian («Fusionar ejércitos», «Dividir el ejército por la mitad»,
  «Crear un ejército nuevo», «Separar tropas para el asedio»); H se anuncia solo en el botón de la fila de estado (el de
  varias selecciones comparte onclick con otro control y el motor exige un control único).

## Diferencias con el diseño

- **No anuncia por su cuenta los cambios de fase ni el final del combate** (decisión 2 del diseño): queda pendiente; esta
  entrega solo lee al recorrer la hoja. La transición de combate a ejército al terminar la batalla tampoco se anuncia salvo por
  el foco nuevo, sin comprobar.
- Sin tooltip de «Campeones» más allá del desglose de CK3 (el de «Tropas» se añadió en la revisión, abajo).
- Sin hoja de acciones (dividir, disolver, asaltar, trueque, unir…): fase 3.

## Comprobado y por comprobar

- Generación completa (auditoría de atajos, teclas nativas, `window_army.gui` y `window_combat.gui` en el inventario del
  instalador: `dev-common.ps1`, `build_mod.py`, `test-dev-install.ps1`).
- Pruebas pasadas (160): `test_sheet_engine`, `test_expression_budget`, `test_main_tab_sheets`, `test_army_sheet`, `test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe`, `test_war_sheets` y `test_gui_diagnostics`. `tests/test_army_sheet.py` (lectura en orden con el evaluador, comandante nulo, J cedida y teclas anunciadas).
- **Prueba del jugador (sesión 1fe2974e, 10 de noviembre de 2026, 22:42–22:46)**: combate y ejército recorridos con flechas y Mayús+V.
  - Combate (Batalla de Adragh, persecución): cabecera, comandantes, estandarte, soldados, campeones, terreno, hombres de armas de
    los dos bandos, «Ir allí» y «Cerrar» se leen bien; Mayús+V da el tooltip del comandante, el estandarte y los campeones.
  - Al terminar la batalla CK3 cambió a la ventana del ejército y **el foco de hojas pasó solo de `combat` a `army`**
    (AACZ1 22:43:58–22:44:00); la hoja leyó «Ejército. 1º Ejército de Úlster… Parado.» sin intervención.
  - Ejército: desgaste, suministros (con tendencia), comandante, soldados, tropas, caballeros, estado, ejército automático y su
    Mayús+V se leen. Escape cierra la ventana de una vez y el foco vuelve a `outliner`; la segunda pulsación cierra la barra.
  - `modo=normal1` todo el rato; **0 apariciones de `console.cpp:1245`**; `error.log` sin ningún error de `CombatWindow`,
    `ArmyWindow`, `TroopItem` ni `CombatMaaItem` (los 199 «Script system error» son del guion de IA del juego base).
  - Corregido tras la prueba: «1 campeones» pasa a «campeones: N».
- **Pico de memoria de arranque (sesión e018e5be, 0.8.0, una ejecución, hasta el menú)**: memoria reservada 8,7 GB y física 7,5 GB (6,3 GB estable
  después), frente a «menos de 9 GB» de 0.7.14: las dos hojas nuevas no lo aumentan.
- **Sin comprobar**: que
  la ventana de combate se reabra sola con la batalla en curso; los atajos nativos G, F, Alt+F, Alt+R, B y N con la hoja; la suite completa.

## Revisión del 10 de noviembre de 2026

Revisión contra el diseño tras la prueba del jugador. **Comprobado técnicamente** (`test_army_sheet`, con tres pruebas nuevas);
**sin probar en el juego**.

- **Desgaste**: `GetArmyAttritionPercentage` es una fracción (formato nativo `|%0`) y se leía siempre «0%». Ahora se multiplica
  por 100. Mayús+V lee el desgaste mensual, los soldados al mes y el desglose, o «Sin desgaste». Que sea una fracción se deduce
  del formato del juego y de las demás hojas; falta verlo con un ejército que sufra desgaste.
- **Cabecera del combate**: el resultado solo se lee en la persecución, como `combat_result`; antes, fuera de ella, la cabecera
  podía empezar con «. ». No se sabe qué devuelve `GetWonLostLabel` en la fase principal: falta probarlo.
- **Cifras**: botín, soldados luchando, en desbandada y estadísticas de hombres de armas se truncan como el `|0` del juego
  (lección de 0.7.13).
- **Bandos**: «Bando izquierdo tuyo(s), atacante» o «del enemigo», con `GetLeftSideRelation` y `GetRightSideRelation`; el texto
  exacto que devuelve el juego está sin comprobar. En la persecución, el bando que huye solo lee su total de soldados.
- **Suministros**: con el icono de tendencia, «subiendo» si `GetTruncatedSupplyChange` es positivo y «bajando» si no.
- **Soldados**: el máximo solo se lee con el ejército incompleto.
- **Tropas**: Mayús+V llama a `TroopItem.BuildTroopItemTooltip( Army.Self )`, la función de `ARMY_VIEW_TROOP_TT`.
- **Siguiendo a**: el ejército seguido se lee dentro de su datacontext y con `lazy`.
- **Sonda**: `combate_w` y `hudizq` salen de AACZ1; quedan `ejercito` y `combate`.

## Prueba del jugador de la revisión (sesión b46f2571, 10 de noviembre de 2026, 14:48–14:52)

Varios combates (Adragh y Breifne) y el ejército, con flechas y Mayús+V. 0 apariciones de `console.cpp:1245`; `error.log` sin
errores de `ArmyWindow`, `CombatWindow`, `TroopItem`, `CombatMaaItem` ni del mod; sin `protocol_error`.

**Confirmado en el registro**:

- Cabecera en fase principal, «Batalla de Adragh. Fase: batalla», sin punto suelto; en persecución, «Victoria. Batalla de
  Breifne. Fase: persecución». Al abrirse el combate y al volver al ejército, la hoja nueva se anuncia sola.
- Relación del bando: el juego devuelve «aliado» y «enemigo» («Bando izquierdo aliado, atacante», «Bando derecho enemigo,
  defensor»).
- Ventaja y tiradas («Ventaja: -2. Tiradas: 8 contra 5»), terreno, hombres de armas con cifras que cambian día a día,
  campeones y su Mayús+V, tooltip de la fase, «Ir allí» («Mapa en el combate»).
- Desgaste real: «Desgaste: 1%» y Mayús+V «Desgaste mensual: 1%, soldados al mes: -12. Sitiando: +1%»; sin desgaste, «Sin
  desgaste».
- Suministros con «bajando» (-7 y -10 al mes en su tooltip), máximo con el ejército incompleto, Mayús+V de las tropas
  (lista de campeones con su destreza), estado y ejército automático.

**Fallos vistos y corregidos después** (comprobados con el evaluador, sin probar en el juego):

- Fuera de la persecución los dos bandos decían «Persiguiendo»: la etiqueta solo se lee en la persecución.
- «3064 soldados, 3102 luchando»: el total de la composición no coincide con los que luchan. Como la ventana, el bando que
  lucha lee solo «N luchando, M en desbandada» y el que huye, su total.
- La fila de caballeros decía «Campeones: TOTAL: 8»: ahora «Campeones: 8», con el plural de la cultura del dueño.
- «calidad: Calidad decente»: el nombre de la calidad ya trae la palabra.

**Sin aclarar**: «Ventaja: -2» con el bando izquierdo en 31 de ventaja y tirada 8 contra 21 y 5; falta leer su Mayús+V
(`GetAdvantageDescription`) para saber de qué bando es el signo. **Sin probar**: la persecución recorrida entera (bando que
huye), B y N, G, F, Alt+F, Alt+R, botín y ejército seguido.

## `tests/test-dev-install.ps1` ya falla antes de 0.8.0

El segundo caso («actualizar la sonda 0.3.8 retira gui/aac.shortcuts…») termina con «Inventario de instalación incompatible» **también
en el commit 34f37b7 (0.7.16)**, comprobado en una copia limpia del commit. Sospecha, sin confirmar: `window_activity_planner.gui` y
`window_diarchy.gui` figuran en el contrato de eventos y por tanto en `ProbeShortcutFiles`, pero el caso los retira del recibo. Como el
script se detiene en ese caso, el caso nuevo de 0.8.0 («antes del ejército y el combate») no se ha ejecutado. Ojo: `window_army.gui`
también es salida del contrato de eventos, así que el bloque `ArmyFiles` duplica ese archivo en el inventario (se compara sin repetidos,
como el de la diarquía).
