# Resumen de campaña (Alt+Z) — 0.2.10

Estado: **confirmado por el jugador en la run b08952f1** (Alt+Z, recorrido
completo, borde, Escape). Tras esa prueba se añaden Mayús+V (tooltip) y Alt+V
(repetir), **confirmados por el jugador en la run d29b1d49**.

## Petición del jugador

Un menú pequeño con los valores que se ven en la pantalla de campaña: los de la
barra superior (oro, prestigio, piedad, renombre, soldados y su calidad,
límite de dominio) y los del reloj, que ya se leían con Mayús+Z (fecha,
velocidad, pausa). Alt+Z abre la vista; Arriba/Abajo recorren los elementos.

## Uso

| Tecla | Acción |
|---|---|
| Alt+Z | Abre el resumen y lee el primer valor (Oro). Si ya está abierto, lo cierra y dice «Resumen cerrado». |
| Arriba / Abajo | Valor anterior o siguiente. En el borde se queda y lo repite. |
| Alt+V | Repite el valor actual. |
| Mayús+V | Lee el tooltip nativo del valor actual («Sin información adicional» si no tiene). |
| Escape | Cierra el resumen («Resumen cerrado»). Pendiente de comprobar que no abre además el menú de pausa (ver Riesgos). |

Solo funciona en el foco Campaña y en partidas de un jugador. Cada apertura
empieza de nuevo en el Oro. El resumen se cierra en silencio si otro foco
toma el teclado (evento, ficha F1), si aparece el menú de pausa o si la barra
superior nativa se oculta; al volver a Campaña está cerrado.

## Valores, en el orden de la pantalla

La barra superior de izquierda a derecha y después el reloj. Los valores
condicionados aparecen solo cuando el juego muestra su casilla y Arriba/Abajo
se los saltan si no.

| Clave | Texto (ejemplo) | Fuente nativa (`hud.gui`, `resources_top_right_bar`) | Condición |
|---|---|---|---|
| gold | «Oro: 378, +9,7 al mes» | `GetPlayer.GetGold`, `InGameTopbar.GetGoldBalance` | siempre |
| treasury | «Tesoro: 50, +0,0 al mes» | `GetPlayer.GetTreasury`, `InGameTopbar.GetTreasuryBalance` | `GetPlayer.HasTreasury` |
| barter | «Bienes de trueque: …» | `GetCurrency('barter_goods')`, `GetBarterGoodsBalance` | `HasBarterGoods` |
| prestige | «Prestigio: 1200, +4,7 al mes. Nivel de fama: …» | `GetPrestige`, `GetPrestigeItem.GetBalance/GetCurrentLevelName` | siempre |
| piety | «Piedad: 200, +1,5 al mes. Nivel de devoción: …» | `GetPiety`, `GetPietyItem` | siempre |
| provisions | «Provisiones: N de M. Nivel bajo» | `GetDomicile.GetProvisions/GetProvisionsMax` | `IsLandlessAdventurer` |
| influence | «Influencia: …. Nivel de influencia: …» | `GetInfluence`, `GetInfluenceItem` | gobierno administrativo |
| renown | «Renombre: 475, +1,2 al mes. Nivel de renombre: …» | `GetDynasty.GetPrestige`, `GetDynastyPrestigeItem` | siempre |
| herd | «Grey: N. Por encima del límite» | `GetDomicile.GetHerd/IsAboveHerdLimit` | `IsNomad` |
| soldiers | «Soldados: 3140 de 3200. Calidad del ejército: …, nivel 2» | `InGameTopbar.GetCurrentTroopsCount`, `GetPlayerArmyComposition.GetMaxNumberOfSoldiers/GetArmyQualityName/CalcQualityLevel` | siempre |
| domain | «Límite de dominio: 6 de 6. Superado» | `GetDomainSize/GetDomainLimit` | sin aventurero |
| date | «Fecha: 15º de septiembre de 1066 d. C.» | `GetCurrentDate.GetStringLong` | siempre |
| speed | «Velocidad 3» | `GetCurrentGameSpeed` (misma expresión que el reloj) | siempre |
| pause | «En pausa», «Corriendo», «En pausa por evento. …», «En pausa por la sucesión» | `IsManuallyPaused`, `IsPausedByEvent`, `IsPausedBySuccession`, `GetPausedByEventReason` | siempre |

Términos tomados de la localización española del juego (`game_concept_*`):
«Renombre» (no «reputación»), «Grey» (rebaño), «Nivel de fama», «Nivel de
devoción», «Nivel de influencia». Los rombos junto a los soldados son la
calidad del ejército (`army_quality_icon`, cuadro `CalcQualityLevel`); se lee su
nombre nativo (tooltip `GetArmyQualityName`) y el nivel numérico.

**Formato numérico.** Las cantidades se redondean como el formato nativo `|0`
(sin «-0») y los balances llevan signo y un decimal con coma, como `|=1`
(«+9,7»). Se calculan con `FixedPointToInt(Multiply_CFixedPoint(x, 10))`; si
`FixedPointToInt` redondea en lugar de truncar, puede haber una décima de
diferencia con la pantalla en algún caso límite.

## Tooltips (Mayús+V)

Solo se evalúan al pedirlos, con un productor por valor (`aac_summary_publish_detail_<clave>`)
y el tipo AACS1 `detail`.

| Valor | Texto leído | Origen |
|---|---|---|
| Oro, tesoro, bienes de trueque | `GetPlayer.Get…TooltipWithBalance` | La barra usa un widget de desglose de ingresos y gastos (`widget_gold_breakdown_tooltip`) sin texto único; se lee el tooltip equivalente de la ficha de personaje, ya confirmado en F1. |
| Prestigio, piedad, influencia | `Get…TooltipWithBalance` + progreso hacia el siguiente nivel (`GetProgressTowardNextLevelLabel` si `HasNextLevel`) + nivel máximo no estándar (`GetMaxLevel`) | Partes de `widget_resource_value_tooltip` (`value_breakdown.gui`). |
| Renombre | `GetDynasty.GetPrestigeBreakdown` + las mismas partes de nivel de `GetDynastyPrestigeItem` | Ídem. |
| Provisiones / grey | `Domicile.GetProvisionsBreakdown` / `Domicile.GetHerdBreakdown` | Tooltip de la casilla. |
| Soldados | `InGameTopbar.GetMilitaryTooltip` | Tooltip del botón militar. |
| Límite de dominio | `GetPlayer.GetDomainLimitTooltip` | Tooltip de la casilla. |
| Fecha, velocidad, pausa | «Sin información adicional» | El tooltip de la fecha solo repite fecha, causa de pausa e «clic para pausar». |

Pendiente de observar: si `Get…TooltipWithBalance` ya incluye el nivel, la
parte de progreso podría repetirse.

## Revisión de la run b08952f1

- 11 AACS1 aceptados, sin errores de protocolo ni `console.cpp:1245`;
  `error.log` sin entradas de la partida. Los 11 `summary_stale_rejected` son
  el reenvío único del emisor, esperado.
- Escape cerró el resumen y `debug.log` no registra nada más (sin indicio del
  menú de pausa).
- Iconos sin catalogar en los nombres de nivel: `dynasty_prestige_icon_0` y
  `army_quality_icon_2`. Preceden a su nombre («Desconocido», «Calidad
  decente»); ahora se omiten sin registrarse como desconocidos.
- El jugador pulsó Alt+V dos veces sin respuesta: se añade la repetición.

## Revisión de la run d29b1d49

- 16 AACS1 aceptados (7 tooltips), sin errores de protocolo ni
  `console.cpp:1245`; `error.log` sin entradas de la partida.
- **Fallo corregido:** el tooltip del dominio leía
  «:DOMAIN_LIMIT_GRACE_PERIOD_SINGULAR_LIST 1 posesión recién adquirida…». El
  juego usa un enlace de tooltip sin argumentos (`#TOOLTIP:CLAVE `) y el
  limpiador de la compañera (`LINK` en `character_sheet_model.py`, compartido
  con F1) solo retiraba enlaces con coma. Comprobado con la réplica de los
  mensajes reales de la run.
- El nivel no se repite: `Get…TooltipWithBalance` ya trae «Nivel de fama:
  Consolidado» y el mod solo añade el progreso («Progreso a: Nivel de fama.
  Distinguido»; «Nivel de fama» es el icono del nivel).
- Iconos de tipos de hombres de armas sin catalogar en el tooltip militar
  (`danish_huskarls_icon`, `mangonel_icon`): se omiten porque les sigue su
  nombre («Huscarles», «Mangoneles»); solo quedan registrados.
- Los decimales con punto («+11.2/mes») y los dobles dos puntos del renombre
  son texto nativo del juego.

## Revisión de la run 64df34ac

- Confirmada la corrección del tooltip del dominio («1 posesión recién
  adquirida no cuenta para el límite aún»). 24 AACS1, sin errores de
  protocolo ni `console.cpp:1245`.
- Escape cerró el resumen y después Z, X, Alt+X y la ficha F1 respondieron
  con normalidad: sin indicio del menú de pausa.
- `error.log` solo trae errores ajenos al resumen: escena de corte durante la
  carga y el contexto `Character`/`GOVERNMENT_ADJECTIVE_ICON` de F1, ya
  pendiente en docs/plan-mi-senorio-f2.md.

## Diseño técnico

- **Módulo:** `tools/campaign_summary.py`; se aplica a `hud.gui` después del
  reloj, provincias y ficha (`build_mod.py`).
- **Raíz:** `InGameTopbar` es un tipo, no una función global
  (`runtime/probe/logs/data_types`), y solo existe en la raíz nativa
  `ingame_topbar`. Atajos y productores van ahí; el vigilante de cierre va en
  `meta_info`, que late siempre.
- **Capa del foco Campaña, no foco propio.** `aac_campaign_focus` sigue en
  `campaign`: los eventos, la ficha F1 y las provincias solo toman el foco
  desde `campaign`, y un foco nuevo los habría bloqueado. El estado es
  `aac_summary_open`; el vigilante lo borra si el foco deja de ser `campaign`,
  si aparece el menú de pausa o si faltan dos latidos seguidos de la barra.
- **Atajos:** `_alt_z`, `_up`, `_down` y `close_window`, con `enabled` según
  foco, apertura y modificadores exactos. `_alt_z` no tiene receptor en la GUI
  del juego (prueba `test_alt_z_is_free_in_the_game_gui`) y las flechas no
  tienen receptores GUI en campaña (auditado en 0.2.9).
- **Cesión de Z:** los receptores nativos de `decrease_speed_2` (Z) ya cedían
  con Mayús; ahora también con solo Alt, para que Alt+Z no baje la velocidad.
- **Productores:** uno por valor, visible solo con el valor enfocado y una
  solicitud pendiente (`open`/`move`), más uno de cierre. `Select_CString` no
  cortocircuita: una cadena con todos los textos evaluaría `GetDomicile` de un
  jugador sin domicilio en cada pulsación. El relleno de 8 KB se guarda una vez
  en `aac_summary_pad` al pulsar Alt+Z.
- **Transporte:** `AACS1|sesión|g…|r…|open/move/close|clave|AAC_TEXT|texto|AAC_END|`
  en el buzón `aac_summary_outbox`, entre provincias y ficha en la prioridad
  del emisor único. Sello propio `aac_summary_generation/revision`.
- **Compañera:** `protocol.parse_summary` (en `protocol.py`, sin módulo nuevo
  ni cambio de inventario del instalador) valida sesión, secuencia, solicitud
  y clave contra `manifest.campaign_summary.entries`, y limpia formato e
  iconos con el limpiador de la ficha. `main.py` descarta sellos repetidos o
  antiguos, registra `campaign_summary` en `reader.jsonl` y habla sin tocar la
  pila de ventanas. `keyboard_trace` registra `alt_z`.
- **Limpieza:** las variables `aac_summary_*` se borran al volver al menú
  principal, como las de la ficha y las provincias.

## Riesgos y pendientes de la prueba física

1. **Escape:** el menú de pausa lo abre el motor (no hay receptor en la GUI).
   Se espera que el receptor GUI `close_window` del resumen lo consuma, como
   hacen las ventanas nativas; si además se abre el menú de pausa, el resumen
   se cierra igualmente por el vigilante. Comprobar en `debug.log`/`reader.jsonl`.
2. **Alt+Z y la Z nativa:** comprobar que Alt+Z no anuncia «Velocidad N» ni
   baja la velocidad (no debe haber AACT1 `speed_down` tras `alt_z`).
3. **Flechas:** comprobar que Arriba/Abajo no mueven además la cámara del mapa
   (no cambia el estado de la partida, pero conviene saberlo).
4. **Nombres de nivel y calidad:** `GetCurrentLevelName` y
   `GetArmyQualityName` no se han observado nunca en el motor; si llegan vacíos
   o con claves sin traducir, se verá en `reader.jsonl`.
5. **Barra oculta:** con ventanas que ocultan la barra superior nativa
   (`InGameTopbar.ShouldBeVisible` falso), Alt+Z no responde y el resumen
   abierto se cierra en silencio.

## Verificación técnica

- `tests/test_campaign_summary.py` (19 pruebas, con Mayús+V, Alt+V, iconos de nivel y enlaces sin argumentos): apertura en Oro, recorrido
  completo con saltos de valores ocultos, bordes, redondeo y negativos,
  causas de pausa, cierre con Alt+Z y Escape, modificadores y foco, cierre
  silencioso por foco o barra parada, evaluación solo del valor enfocado,
  emisor único y limpieza al menú, inserción en el `hud.gui` real conservando
  los receptores nativos, cesión de la Z nativa, Alt+Z libre en la GUI del
  juego, validación AACS1 de la compañera y registro de `alt_z`.
- Generación completa en `out/dev-builds/resumen-0.2.10`.
