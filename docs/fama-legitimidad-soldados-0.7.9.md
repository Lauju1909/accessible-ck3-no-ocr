# Nivel de fama y devoción, legitimidad completa y soldados en F1 — 0.7.9

Pedido del jugador (7 de noviembre de 2026, captura de la ficha de Cacique Cathalán de Úlster): «¿Se ve en F1 el nivel de fama?
¿Cómo sabe el jugador cuánto falta para llegar a Ilustre? ¿La legitimidad se muestra como en la imagen y su tooltip es correcto?
¿Se muestra la cantidad de soldados?». La decisión que estaba mirando pedía fama Ilustre (nivel 3) o legitimidad 4 o más.

Estado: **implementado y comprobado técnicamente** (`test_character_sheet`, `test_campaign_summary`, `test_county_sheet`,
`test_faith_culture_sheets`, `test_county_building_sheet`) y **confirmado por el jugador** (sesiones 57eedcc7 y
2912bec7), con un fallo de lectura corregido entre ambas (ver al final).

## Lo que faltaba (registro de la sesión 22854134)

| Dato de la ventana | F1 antes | Qué faltaba |
| --- | --- | --- |
| Prestigio (icono con el nivel de fama, `GetPrestigeLevelTexture`) | «Prestigio: 905»; Mayús+V «Nivel de fama: Consolidado» | el nivel en la fila y cuánto falta para el siguiente |
| Piedad (icono con el nivel de devoción) | «Piedad: 1332» | lo mismo |
| Legitimidad «3/5» (`legitimacy_hud_tooltip`) | «Legitimidad: nivel 3 de 5»; Mayús+V «Legítimo gobernante. Legitimidad: 377.» | casi todo el tooltip |
| Soldados «1270» y su barra (`soldiers_max`) | «Fuerza militar: 1270» | la barra de soldados actuales sobre el máximo |

El progreso al siguiente nivel de fama **no está en la ventana de personaje**: solo en el tooltip de la barra superior
(`widget_resource_value_tooltip`, `PlayerValueItem` de `InGameTopbar`). El resumen Alt+Z leía de él solo
`GetProgressTowardNextLevelLabel`, que es «Progreso a: Distinguido» (el nombre del nivel, no la distancia). La cifra está en el
tooltip de la barra de progreso, `GetProgressTooltip` (`PRESTIGE_PROGRESS_TOOLTIP`: «Progreso: X/Y para el siguiente nivel de
fama»). La fama no depende del prestigio actual: progresa con todo el prestigio que se gana.

## Cambios

### Fama, devoción e influencia

- La fila dice el nivel que la ventana muestra con el icono: «Prestigio: 905. Nivel de fama: Consolidado»
  (`GetPrestigeLevelName(Character.GetPrestigeLevel)`), «Piedad: 1332. Nivel de devoción: …» (`GetPietyLevelName`) y, en los
  gobiernos con influencia, «Nivel de influencia: …» (`GetInfluenceLevelName`).
- **Alt+Z, Mayús+V** sobre Prestigio, Piedad, Influencia y Renombre añade la cifra: «Progreso a: Ilustre. Progreso: 600/1000
  para el siguiente nivel de fama» (`campaign_summary.levels`).
- **F1, Mayús+V** sobre Prestigio y Piedad añade ese mismo progreso cuando la ficha es la tuya. F1 no tiene el contexto
  `InGameTopbar`; un widget de la barra superior (`aac_level_relay`, `campaign_summary.relay_widgets`) escribe cada medio segundo,
  solo mientras F1 está abierta (`aac_cs_open`), las variables `aac_level_prestige` y `aac_level_piety`, y F1 las lee. Para otros
  personajes no hay progreso: el juego no lo da.

### Legitimidad: el tooltip completo

Mayús+V sigue el tooltip del juego, con el valor y la distancia al nivel siguiente primero (la voz es lineal):

«Legítimo gobernante, 3 de 5. Nivel de legitimidad para Rango de conde. Legitimidad: 377 de 1000. Cambio mensual: …. Siguiente
nivel: Auténtico, 4 de 5, necesita al menos 480 de legitimidad; faltan 103. El nivel actual necesita al menos 240. Efectos: ….
Efectos del siguiente nivel: …. Legitimidad esperada media: vasallos poderosos: …; vasallos: …. Por debajo de la legitimidad
esperada por todos los vasallos.»

| Parte | Origen nativo |
| --- | --- |
| título y subtítulo | `legitimacy_hud_tt`, `legitimacy_hud_tt_subheading` |
| «Legitimidad: X de máximo» | `LEGITIMACY_TRACK_TITLE` (`GetMaxLegitimacy`) |
| cambio mensual (omitido con legitimidad 0, como el juego) | `Character.GetMonthlyLegitimacy` |
| umbral del siguiente nivel y del actual | marcadores de la pista, `LEGITIMACY_TRACK_TOOLTIP` (`LegitimacyLevel.GetThreshold`) |
| «faltan N» | diferencia entre ese umbral y la legitimidad (añadido del mod; el juego da el umbral) |
| efectos del nivel y lo que pasa al entrar en él | `LEGITIMACY_EFFECTS` (`GetModifierDesc`, `GetOnLevelEnteredDesc`) |
| efectos del siguiente nivel | tooltip de su marcador |
| expectativas de los vasallos y aviso | `LEGITIMACY_AVERAGE_EXPECTATIONS(_NO_POWERFUL_VASSALS)`, `LEGITIMACY_BELOW_AVERAGE_EXPECTATIONS` (solo con vasallos) |

El nivel siguiente es un elemento de `LegitimacyType.GetLevels`. Una expresión GUI no puede indexar un modelo; el juego usa
`datacontext_from_model` en cada marcador. El motor de hojas lo admite ahora como contexto de un dato (`sheet_engine.FromModel`):
el dato de legitimidad cuelga de `datacontext_from_model` con el índice `Min(actual + 1, último)`, siempre dentro del modelo, y su
detalle llama `LegitimacyLevel` al nivel siguiente (el actual se lee como `CharacterWindow.GetCharacter.GetLegitimacyLevel`). El
dato es perezoso (`lazy`): sus widgets solo se crean con legitimidad visible. En el nivel más alto dice «Es el nivel más alto».

No se lee el desglose del cambio mensual (`GetMonthlyLegitimacyTooltip`, un segundo tooltip sobre esa línea), igual que F1 no
despliega los desgloses de oro, prestigio o piedad.

### Soldados

- La fila añade la barra: «Fuerza militar: 1270. Soldados: X de Y» (`CharacterWindow.GetCurrentSoldiers`/`GetMaxSoldiers`, solo
  con máximo distinto de 0, como la barra).
- Mayús+V añade, si existe, la parte de `CHARACTER_WINDOW_MILITARY_STRENGTH_TOOLTIP` que F1 omitía: «Proporcionará acceso a
  hombres de armas nuevos si fuera tributario o vasallo tuyo: …» (`GetMenAtArmsSubjectRecruitmentPotentialTooltip`).

## Qué comprobar en el juego

1. F1 sobre tu personaje: Prestigio y Piedad dicen su nivel; Mayús+V en Prestigio termina en «Progreso: X/Y para el siguiente
   nivel de fama». Comparar con Alt+Z, Prestigio, Mayús+V.
2. Legitimidad, Mayús+V: los umbrales y el «faltan» cuadran con la legitimidad (377 en la sesión 22854134).
3. Fuerza militar: «Soldados: X de Y».
4. F1 sobre otro personaje con legitimidad (y uno sin ella): sin progreso de fama, sin errores nuevos del mod en `error.log`.

## Riesgos

- `GetProgressTooltip` y `GetMonthlyLegitimacy` no se han visto en el registro: su texto exacto se comprobará en la prueba.
- El relevo escribe dos variables cada medio segundo con F1 abierta; no llama a la consola.

## Probado en el juego (sesión 57eedcc7, run 8dc15956)

- Prestigio: «Prestigio: 905. Nivel de fama: Consolidado.»; Mayús+V «… Progreso: 685/1000 para el siguiente nivel de fama», igual
  en F1 y en Alt+Z. Piedad: «Nivel de devoción: Obediente», «Progreso: 365/500 para el siguiente nivel de devoción».
- Legitimidad: «Legítimo gobernante, 3 de 5. Nivel de legitimidad para Grado de conde. Legitimidad: 377 de 700. Cambio mensual:
  0.00/mes. Siguiente nivel: Auténtico, 4 de 5, necesita al menos 400 de legitimidad; faltan 23. El nivel actual necesita al menos
  240. Efectos: …», con los efectos del nivel actual y del siguiente.
- Fuerza militar: «Fuerza militar: 1270. Soldados: 1270 de 1272.»
- Sin `protocol_error`, sin `console.cpp:1245`; `error.log` sin errores de GUI del mod (solo errores de script del juego).

**Fallo corregido**: el icono de nivel delante del nombre se decía: «Progreso a: Nivel de fama. Distinguido» (y, en los requisitos
de decisiones, «Tu nivel de fama es Nivel de fama. Ilustre (3)»). La compañera trata ahora `prestige_level_N_icon*` y
`piety_level_N_icon*` como iconos silenciosos, como los de renombre y calidad del ejército (`character_sheet_model.SILENT_ICONS`);
prueba con el texto real en `test_real_tooltips_with_faith_and_level_icons`. Comprobado técnicamente (217 pruebas de los módulos que
usan la limpieza).

Observado, del juego: el renombre dice «Progreso a: Desconocido. Progreso: 236/300 para el siguiente nivel de esplendor»; el nombre
del nivel lo pone el propio tooltip nativo (`GAME_CONCEPT,dynasty_prestige_level_1 Desconocido`).

## Confirmado en el juego (sesión 2912bec7, run 553e8e4f)

Con la corrección instalada: «Nivel de fama: Consolidado. Progreso a: Distinguido. Progreso: 986/1000 para el siguiente nivel de
fama» (F1 y Alt+Z), «Progreso a: Fiel. Progreso: 368/500 para el siguiente nivel de devoción», legitimidad «402 de 1000 …
necesita al menos 600 de legitimidad; faltan 198» (ya como duque) y «Fuerza militar: 1306. Soldados: 1306 de 1306». Sin errores de
protocolo, sin `console.cpp:1245` y sin errores del mod en `error.log`.
