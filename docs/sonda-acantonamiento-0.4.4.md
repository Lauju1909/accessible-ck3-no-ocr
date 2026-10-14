# Sonda de acantonamiento — 0.4.4

Estado: **el clic en el centro acantona (run 08f148ef: Huscarles en Carisbrooke, Mangoneles
en Lunden). El juego no expone qué provincia hay bajo el puntero (run c7324dfe); decisión del
jugador: verificar después del clic. Cuarta iteración implementada y comprobada técnicamente;
pendiente de instalar y de prueba física.**

## Prueba del jugador: run 95116d0d (vista definitiva)

- Arriba/Abajo e Intro funcionan; Mangoneles acantonados en Winchester («Mangoneles: acantonado en
  Winchester»). Lunden (ocupada por Huscarles) abrió la confirmación del juego «Sustituir
  regimiento acantonado», que game_dialog leyó; pero la lista seguía recibiendo Arriba/Abajo/Intro
  y cada Intro repetía el clic (tres veces) en vez de confirmar. **Corregido**: la lista solo
  responde sin hoja ni evento con el foco (`FREE_FOCUS`). La confirmación se acepta con
  **Ctrl+Intro** (decisión de 0.3.6 para las confirmaciones del juego) y se cancela con Escape.
- Sin `console.cpp:1245` ni errores del mod.

## Prueba del jugador: run d56f145d (cuarta iteración) y vista definitiva

- **Acantona lo que el jugador elige**: Huscarles en Lunden y después en Winchester, Mangoneles
  en Carisbrooke; un clic cada vez y «…: acantonado en …» en menos de un segundo; el cursor
  vuelve a su sitio. Sin errores del mod ni `console.cpp:1245`.
- **Vista definitiva** (decisión del jugador): en el modo, **Arriba/Abajo** recorren las
  baronías e **Intro** acantona (o dice por qué no); las no cedidas van primero
  (`is_leased_out` en el orden de la lista). Mientras dura el modo, el Intro nativo de
  «Reclutar ejércitos» y de cualquier botón anunciado o cedido no actúa
  (`native_guard`/`ceded_guard` del motor). Se retira el diagnóstico del puntero.
- Sin probar: rechazo de un templo con Intro, confirmación «Sustituir», Ctrl+Intro de
  «Reclutar ejércitos». Pendiente: lectura completa de la vista del regimiento (comprar,
  vender, destruir, quitar el acantonamiento) y retirar `map_icon_layer.gui` del inventario.

## Prueba del jugador: run c7324dfe (tercera iteración)

- Ningún acantonamiento: las marcas de «bajo el ratón» (`Holding.IsHovered`,
  `IsHoldingOrNonCapitalHoldingHovered`, `Title.IsHovered` de la baronía) siguieron a 0 en
  Lunden, Christchurch y Brentford, aunque las capturas muestran en el centro el tooltip del
  juego «Haz clic para acantonar aquí a Huscarles» (o «Christchurch no está en tu dominio»).
  Sin verificación la compañera no hizo clic. Con el puntero sobre un icono de acantonamiento
  el juego muestra sus estadísticas («Persecución extra: 0», «Pantalla extra: 0»).
- Tipo, cesión y titular de las baronías: los seis castillos (Lunden, Winchester, Carisbrooke,
  Reading, Oxford, Salisbury) no están cedidos y el jugador es el arrendatario; los cuatro
  templos (Brentford, Christchurch, Abingdon, Ramsbury) están cedidos (`IsLeasedOut` = 1,
  arrendatario distinto). **La wiki de doctrinas** (Tradición clerical): «Teocrática», los
  templos se ceden; «Clero laico», los gobernantes adultos pueden tener templos. Harold es
  católico (teocrática): sus templos cedidos no son de su dominio y no admiten regimientos.
  El dato del juego (cesión y arrendatario) ya refleja la doctrina, sin reproducirla.
- error.log: solo errores del juego; sin `console.cpp:1245`.

## Cuarta iteración

- **Verificación después del clic** (decisión del jugador; excepción de AGENTS.md
  actualizada): un solo clic en el centro de la ventana tras `PanCameraTo` y 1,2 s, solo en
  baronías válidas. El resultado se lee del acantonamiento del regimiento (mensaje «maa» de
  su vista al volver): «Huscarles: acantonado en Oxford.» o, a los 4 s, «No se confirmó el
  acantonamiento en …» con el acantonamiento que sigue y el aviso de responder si el juego
  pidió confirmar la sustitución. Se retira la búsqueda en anillos.
- **Baronías válidas**: `IN_DOMAIN` = título no cedido y el jugador es el arrendatario o
  titular de la posesión. La lista dice de las demás «No está en tu dominio: la posesión está
  cedida. No se puede acantonar aquí.» y Ctrl+Mayús+Intro no mueve nada: dice el motivo
  (también «ya está acantonado allí»). Se registra además el controlador de la provincia
  (ocupación) para el diagnóstico.
- Las marcas de «bajo el ratón» (más `Title.IsHovered` del condado) se siguen registrando sin
  decidir nada.

## Prueba del jugador: run 08f148ef (segunda iteración)

- El puntero se aparcó en el centro al entrar en el modo y volvió a la esquina al salir
  (`station_pointer_parked` / `station_pointer_restored`, mensaje «end»): el mapa ya no se
  desliza. Las capturas muestran Inglaterra centrada en la baronía elegida.
- **`PanCameraTo` deja la baronía en el centro y el clic allí acantona**: Huscarles en
  Carisbrooke (captura de la vista: «Acantonado en: Carisbrooke») y Mangoneles en Lunden;
  F3 dejó de decir «Desacantonado» para los dos y la lista de los Mangoneles dijo
  «Carisbrooke… Ya hay acantonado: Huscarles».
- **La verificación no valía**: el icono de acantonamiento aparece a la vez en todas las
  posesiones válidas (captura: «Acantonado en: Oxford / Lunden / Reading / Salisbury /
  Winchester / Carisbrooke», previsiones de cada una) y la variable lo recogía del último
  icono que se dibujaba; Carisbrooke y Lunden se «verificaron» por coincidencia con la
  baronía del centro. En Salisbury la «verificación» llegó a los 11 s con el puntero a
  (-64, 64) del centro: el clic no acantonó.
- **Cuatro baronías de la lista no son válidas**: con el puntero en Christchurch el juego
  dice «Christchurch no está en tu dominio» (captura); Brentford, Abingdon y Ramsbury tampoco
  tienen icono. Seis válidas: Oxford, Lunden, Reading, Salisbury, Winchester y Carisbrooke.
- El aviso del acantonamiento nuevo («Huscarles~Carisbrooke», «Mangoneles~Lunden») salió del
  juego pero la compañera no lo dijo: el motivo del botón trae un salto de línea y el
  mensaje ocupaba dos líneas de debug.log.
- error.log: solo errores del juego; sin `console.cpp:1245`. Evaluar el nombre de una
  provincia nula (ocupante de una posesión sin regimiento) no da error.

## Tercera iteración

- Verificación con **`Holding.IsHovered`** de la baronía elegida: es lo que usa la barra
  lateral del juego para resaltar la posesión que el ratón tiene encima en el mapa
  (`hud_outliner.gui`). El modo publica «id~HSI» al cambiar (H `Holding.IsHovered`, S
  `IsHoldingOrNonCapitalHoldingHovered`, I `Title.IsHovered`); la compañera hace clic con H o
  I (S también se enciende con otra posesión del condado). Se retira el widget del icono
  (`map_icon_layer.gui` queda como copia sin cambios hasta la entrega definitiva).
- La compañera reconstruye mensajes partidos en varias líneas o en dos bloques del log.
- Cada baronía dice su tipo de posesión («Christchurch (Templo)…») y el mensaje lleva si el
  título está cedido (`Title.IsLeasedOut`) y si el jugador es el titular o el arrendatario de
  la posesión: con eso se decidirá cómo filtrar las no válidas.
- F3 dice dónde está acantonado un regimiento («Huscarles: 400, No reclutados, Acantonado en
  Carisbrooke»).

## Prueba del jugador: run f6cb41d3 (dos tandas, 16:33 y 16:47 UTC)

- F3: Intro sobre un regimiento abre su vista y se oye su estado. Ctrl+Intro de «Reclutar
  ejércitos» no se probó.
- Ctrl+Mayús+S entra en el modo. **El modo saca la interfaz del modo normal** (AACZ1:
  `modo=normal0`, clase central C1, sin derecha ni izquierda): sin `MODE_WINDOWS` el mod habría
  quedado mudo, como Ver guerra en 0.4.1. La vista del regimiento se cierra al entrar
  (`MAA=0`); F3 quedó abierta una vez (`F3=1`) y cerrada las demás.
- **Lista**: las diez baronías del dominio, sin repetir, con sus bonificaciones (Brentford
  +8 / +5,2; Lunden +12 / +7,8; Christchurch y Abingdon +4 / +2,6; Winchester, Reading,
  Oxford y Salisbury +6 / +3,9; Ramsbury +4 / +2,6; Carisbrooke 0).
- **Fase 1 descartada**: Ctrl+Mayús+E (`DefaultOnCoatOfArmsClick` de la baronía) abre la
  ventana del título de su condado (Salisbury → Earldom de Wiltshire; AACZ1 `L1`) y cancela
  el modo, sin acantonar. La barra lateral no existe en el modo: el modo oculta el HUD y
  Ctrl+Mayús+Q no hace nada. Además, la petición de la fase 1 quedaba pendiente y se
  publicaba al volver a entrar en el modo (corregido: el vigilante la descarta al salir).
- **Fase 2 sin verificar** (cinco intentos): el icono de acantonamiento solo informó de
  Oxford y luego de nada. Capturas del jugador: la cámara estaba en el Atlántico, junto a
  Irlanda y luego a Islandia, y el tooltip de provincia en el centro decía «Atlantic no
  está en tu dominio». **Causa**: el cursor del jugador estaba en la esquina (0,0) y el
  juego desplaza el mapa por el borde de la pantalla (`screen_edge_scroll_mode_free` en
  `pdx_settings.txt`); el modo oculta el HUD, el cursor queda sobre el mapa y la cámara
  se desliza al noroeste (Oxford es la baronía del dominio que pasaba bajo la esquina).
  El tooltip en el centro confirma que el cursor real mueve el puntero del juego.
- El motivo del juego del botón de acantonar llegaba con códigos de formato sin limpiar
  (ahora `clean_sheet_text`).
- error.log: solo errores del juego (`FRONTEND_CONTINUE_TT`; `map_icon_layer.gui:1299`, una
  línea nativa del icono de acantonamiento cada vez que se crea). Sin `console.cpp:1245` ni
  errores de las expresiones de la sonda.

## Segunda iteración

- La compañera **aparca el puntero en el centro** de la ventana al oír «mode» y lo devuelve a
  su sitio al oír «end» (nuevo: el vigilante de `meta_info` lo publica al terminar el modo).
  Se retiran los mensajes de ventana (`PostMessage`): solo el cursor real
  (`SetCursorPos`, clic con `SendInput`).
- Clic: tras `PanCameraTo` y 1,2 s, si el icono ya confirma la baronía en el centro se hace
  clic; si no, se espera 1,5 s y se recorren dos anillos de ocho puntos (40 y 90 píxeles,
  0,7 s cada uno). Clic solo donde el icono confirme la baronía. Cada informe del icono
  queda en `samples` con su desplazamiento: el registro dirá dónde cae la baronía
  respecto al centro.
- Retirada la fase 1 (Ctrl+Mayús+E).


## Por qué una sonda

Investigación del 15 de octubre de 2026 (CK3 1.20.0.3):

- Acantonar un regimiento de hombres de armas se hace en su vista
  (`window_menatarms.gui`): el botón «Cambiar posesión de acantonamiento»
  (`MenAtArmsView.OpenOriginProvinceSelect`) abre un modo de mapa
  (`window_select_men_at_arms_origin.gui`, «Elegir un lugar del mapa. Clic para elegir
  posición») y **el clic en una provincia verde** lo termina.
- Ninguna función de la interfaz elige esa provincia: el volcado de tipos
  (`runtime/probe/logs/data_types/`) no tiene clic de provincia; los iconos del modo
  (`MAAOriginMapIcon`) no tienen clic (a diferencia de `MigrationMapIcon.SetTarget` de la
  migración nómada); `UnitOrders` solo ofrece `GetHalt`.
- No hay efecto de script para acantonar (wiki de efectos y archivos del juego). Para
  mover ejércitos solo existe `set_army_location`, que teletransporta: descartado por
  fidelidad.
- Lo que sí se puede leer: la bonificación de cada posesión para un regimiento
  (`MenAtArmsType.GetProvinceStat(GetPlayer, provincia, título, 'damage' | 'toughness' |
  'pursuit' | 'screen' | 'siege_value')`, la función de la vista del juego) y los motivos
  de rechazo del juego (`SELECT_REGIMENT_ORIGIN_*`: reclutado, fuera del dominio, ocupada
  por el enemigo, ya acantonado allí). Si la posesión tiene otro regimiento, el juego pide
  confirmar («Sustituir»). No se encontró espera entre cambios.

Decisión del jugador (15 de octubre de 2026): **excepción a la regla del ratón** —un clic
sintético solo como sustituto del clic de mapa, dirigido y verificado por datos del juego,
nunca por imagen— y sonda en **dos fases** antes de la vista definitiva (lista de
provincias con Arriba/Abajo e Intro que acantona). Si funciona, el mismo mecanismo servirá
para mover ejércitos y para los puntos de reunión.

## Cómo se prueba (recorrido del jugador)

1. **F3**, Av Pág hasta «Hombres de armas», un regimiento con Arriba/Abajo e **Intro**:
   abre su vista (cambio de 0.4.4, decisión 2: «Reclutar ejércitos» pasa a **Ctrl+Intro**
   sobre su fila del Resumen). La compañera dice «Lanceros: sin acantonar. Ctrl+Mayús+S:
   elegir dónde acantonarlo» o el motivo del juego si no se puede.
2. **Ctrl+Mayús+S** entra en el modo con el botón nativo. Se oye «Modo acantonar: …
   Baronías del dominio: N…» y la primera baronía con lo que ganaría el regimiento.
3. **Ctrl+Mayús+Arriba/Abajo** recorren las baronías del dominio («2 de 6: Baronía de
   Dover, Condado de Kent. Daño +1,0, resistencia +0,5, … Ya hay acantonado: Arqueros»).
4. **Acantonar**: **Ctrl+Mayús+Intro**. En una baronía válida la cámara se centra en ella
   (`Province.PanCameraTo`), la compañera dice «Acantonando en …», hace un clic en el centro
   y anuncia el resultado. En una no válida dice el motivo. Al entrar en el modo el puntero
   ya se aparcó en el centro.
5. **Escape** cancela el modo (botón nativo «Volver») y el cursor vuelve a su sitio.

No pulsar Intro solo con la vista del regimiento abierta: si F3 cede el foco a esa
ventana, el Intro del botón nativo de reclutar sigue activo (comportamiento de siempre con
ventanas sin lectura encima).

## Diseño

- `tools/station_probe.py` (AACSP1, prefijo `aac_sp_`, buzón `aac_sp_outbox` en el emisor
  único). Sin hojas ni registro en `campaign_sheets` (es una sonda), con tres piezas:
  - **Modo** (`window_select_men_at_arms_origin.gui`, ya salida de eventos): latido
    (`aac_sp_mode`, vigilante en `meta_info` con dos pulsos de margen, que publica «end» al
    terminar y descarta las peticiones pendientes), teclas
    Ctrl+Mayús+Arriba/Abajo/Intro y productores que solo existen el pulso en que
    publican (lección de 0.4.2). El modo cuenta en `campaign_sheets.MODE_WINDOWS`: si sacara
    la interfaz del modo normal, `meta_info` (emisor) seguiría visible (lección de 0.4.1).
  - **Vista del regimiento** (`window_menatarms.gui`, archivo nuevo): publica el
    acantonamiento al abrir y al cambiar (con el contexto `Regiment.GetOriginProvince` de la
    vista nativa, solo si es válido) y Ctrl+Mayús+S (`OpenOriginProvinceSelect`, o el motivo
    con `CanChangeOriginProvince` falso).
  - **Icono del mapa** (`map_icon_layer.gui`, archivo nuevo): hasta la segunda iteración,
    `men_at_arms_origin_widget` escribía la provincia de su icono. El run 08f148ef mostró que
    hay un icono por cada posesión válida a la vez, así que no indica el puntero; desde la
    tercera iteración el archivo es una copia sin cambios y la verificación usa
    `Holding.IsHovered` de la baronía elegida, calculada en la raíz del modo.
- Lista: localización personalizable de tipo character en los archivos de provincias
  (sin cambio de inventario para ellos), `AAC_SP_K1…K21` con `ordered_held_title` de
  baronías por desarrollo del condado y `AAC_SP_N` (cuántas, «20+»); la clave da la
  baronía con `GetTitleByKey(clave).GetProvince`. Comprobación de colisiones de hash con
  las del juego y del mod, como los vecinos.
- `companion/station_model.py`: dice cada mensaje y hace el clic con el cursor real
  (`SetCursorPos`, clic con `SendInput`), aparcado en el centro mientras dura el modo y
  devuelto a su sitio con «end». Búsqueda en el centro y dos anillos; sin confirmación del
  icono no hay clic, ni con CK3 en segundo plano. Coordenadas físicas
  (`SetThreadDpiAwarenessContext`).
- F3 (`military_sheet.py`): «Reclutar ejércitos: Ctrl+Intro» (`Act` en su fila; el botón
  nativo se cede, `ceded`, en vez de la `NativeKey` de 0.3.5) e Intro sobre un regimiento
  abre su vista (`Regiment.ToggleMaaView`).
- Inventario: paso nuevo `$script:StationFiles` (`window_menatarms.gui`,
  `map_icon_layer.gui`, `aac-runtime/companion/station_model.py`), copia sin adaptar en
  `build_mod.py` sin hojas y prueba de actualización desde 0.4.3. El rastreador registra E y S.

## Qué debe decir la prueba

En `reader.jsonl` (eventos `station_probe`, `station_pointer`, `station_click`,
`station_click_aborted`) y la cola de `debug.log` (AACSP1, AACZ1):

Respondido: el modo sale del modo normal (normal0); la lista sale completa y sin
repetir; la fase 1 no sirve (f6cb41d3); el puntero aparcado evita el deslizamiento y el clic
en el centro acantona (08f148ef); no hay marca legible de la provincia bajo el puntero y las
no válidas son templos cedidos (c7324dfe). Para la cuarta iteración:

1. Que un castillo libre (Oxford, Reading, Salisbury, Winchester) acantone con un solo clic y
   se oiga «…: acantonado en …».
2. Que un templo cedido se rechace sin mover la cámara ni hacer clic.
3. Una posesión ocupada (Carisbrooke o Lunden): si aparece y se lee la confirmación
   «Sustituir».
4. error.log y `console.cpp:1245`.

## Pendiente

- La vista definitiva (lista con Arriba/Abajo e Intro que acantona, hoja del motor) y el
  resto de F3 se diseñan con el resultado de la sonda.
- Colateral conocido sin corregir: la ventana del ejército fija `county_view_open` al
  abrirse y la navegación de provincias (Alt+X, Ctrl+Mayús+1…0) lo toma por la vista del
  condado (`province_navigation.py`, `capital = Not(VIEW_OPEN)`): con un ejército
  seleccionado se quedarían mudas. Deducido del código, sin probar.
