# Guerras de un personaje en F1: Ctrl+Intro para verlas (0.6)

Pedido del jugador (22 de octubre de 2026), con la ficha de Murchad (Gran duque de Munster, en guerra) abierta desde la barra lateral. Las guerras de un personaje se dibujan en la
ventana como elementos de Diplomacia (escudo del otro bando con la puntuación bélica, «+50 %»). F1 ya los leía con el tooltip del juego, pero Intro abría la ficha del otro bando y
nada llevaba a «Ver guerra» de una guerra ajena: el menú de interacciones solo ofrece «Ver guerra» contra tus enemigos (`view_war_interaction`, `00_war.txt:2149`), y Alt+W y la lista
(Ctrl+Mayús+W) solo muestran tus guerras.

## Investigación

- Ninguna función de interfaz lista las guerras de un personaje (solo `Character.IsAtWar`). `DiplomacyItem` no expone la guerra: `HasWarScore`, `GetWarScoreFraction`,
  `GetTargetCharacter`, `GetInfo`, `GetTooltip` y `OnClick`. `WarSide` no lista participantes. La fuente son los elementos de Diplomacia con `HasWarScore`; la única vía a
  «Ver guerra» desde ahí es el clic nativo del escudo, `DiplomacyItem.OnClick` (`window_character.gui:5139`).
- El tooltip de una guerra termina en «Clic para ver» (carga real del run 7ee7ae27: «Atacando a Rey Harold II en la Invasión noruega de Inglaterra. Puntuación bélica: 0.0 %. • Tú. Clic
  para ver»). Que ese clic abra `war_overview` es una **inferencia**: una búsqueda web no lo confirmó.
- La hoja de Ver guerra (`war_overview_sheet.py`) es genérica: paz y envío dependen de `IsPlayerParticipant` y `IsPeaceTermsOpen`, tu contribución de `ShowContribution`. F1 está en
  una capa inferior a la de diálogos (`campaign_sheets.LAYERS`), así que Escape en Ver guerra devuelve el foco a F1 si su ventana sigue abierta.
- Decisión del jugador: **Intro sigue abriendo la ficha** del otro bando y el clic de la guerra va con **Ctrl+Intro**, como lo sugiere el juego («Clic para ver»). `Rows.ctrl` ya existía
  (`_ctrl_return` solo es un alias en `shortcuts.shortcuts:468`, sin receptores nativos en la ventana del personaje ni en el HUD; F1 no declara `confirm`), así que no se tocó el motor.

## Qué hace el mod

En la categoría Diplomacia de F1 (`character_sheet.DIPLOMACY_ROWS`):

- **Ctrl+Intro** sobre un elemento con puntuación bélica (`DiplomacyItem.HasWarScore`) hace `DiplomacyItem.OnClick`, sin releer la fila (la ventana que se abra se anuncia sola). Sobre alianzas, lucha
  por la hegemonía y confederaciones no hace nada.
- El texto de la fila de guerra añade «. Ctrl+Intro: ver la guerra» tras el tooltip del juego, y el detalle (Mayús+V) lo añade tras «Intro para abrir su ficha».
- Intro, Mayús+Intro (menú) y Alt+V no cambian.

## Comprobado y pendiente

- **Comprobado técnicamente**: `test_war_in_diplomacy_opens_the_war_view_with_ctrl_enter_and_the_enemy_with_enter` (texto y detalle, Intro abre la ficha, Ctrl+Intro hace el clic y Intro
  con Ctrl no abre la ficha, sin Ctrl no hay clic, una alianza no ofrece ni hace nada); módulos `test_character_sheet`, `test_war_sheets` y los que comprueban la versión.
- **Confirmado en el juego** (22 de octubre, tras corregir el crash): el clic nativo de una guerra **sí abre Ver guerra** (`war_overview` en AACZ1, clase central activa) y **cierra la ventana del personaje**: Escape en Ver guerra vuelve al esquema (Ctrl+Mayús+Q) desde el que se abrió la ficha, no a F1, que hay que reabrir (posible mejora: devolver el foco a la ficha);
  `HasWarScore` valía en las dos guerras vistas (la de Murchad y la de Diarmait, atacante y defensor). Sin ver: guerras con 0 % o como aliado, y con la ficha propia en una guerra en la que participas.
  La alternativa del Libro de cuentas (`LedgerWindow.OpenWarOverview`, sin hoja) no hizo falta.

## Crash del primer Ctrl+Intro (22 de octubre de 2026, 08:40:38)

Primera prueba del jugador: Ctrl+Intro sobre «Atacando a Earl Diarmait … Guerra de avasallamiento de origen munsteriano-leinsteriano» (la guerra de Murchad, en la que el jugador **no participa**)
cerró el juego (`crashes/ck3_20261022_084038`, C0000005). No hubo ningún AACWO1 en `debug.log` ni errores en `error.log`; el rastreador registró las dos pulsaciones de Ctrl+Intro y nada más.

- **Volcado** (`minidump.dmp`): lectura de un puntero nulo (acceso a la dirección 0x8; RAX y RCX a 0) en `ck3.exe`+0x1049793, y R9 apuntaba a la cadena `aac_wo_publish`, la variable que
  escriben los productores de la hoja de Ver guerra. El fallo está en la hoja del mod, no en el clic nativo. Sin símbolos no se sabe más.
- **Causa**: era la primera vez que Ver guerra se abría sin participar el jugador. `WarOverviewWindow.GetPlayerParticipantItem` es nulo y `ShowContribution` lo desreferencia. La
  disponibilidad de «Tu contribución» lo leía en cada ciclo, incluido el ciclo de 0,2 s (`aac_wo_work`) y los productores, y el ciclo de un widget corre una vez al crearse aunque no se vea
  (CLAUDE.md). La ventana nativa lo evita con `visible_at_creation = no` en ese contenedor. En las guerras del jugador siempre participaba, por eso no se vio antes.
- **Corrección** (`war_overview_sheet.py`): la disponibilidad pasa a `And(<variable aac_wo_mine>, IsPlayerParticipant)`, y esa variable la escribe un ciclo guardado con
  `domicile_guard.guarded` (arranca solo participando, `trigger_when`). Los productores de «Tu contribución» arrancan con `trigger_when` en vez de `trigger_on_create`.
- **Pruebas**: `test_no_cycle_with_the_participant_item_starts_on_creation` y `test_observer_never_reads_the_missing_participant_item` (fallan sin el cambio: `aac_wo_work` arrancaba
  al crearse leyendo al participante).
- **Confirmado en el juego** (sesiones de 09:12 y 09:29): sin participar, la hoja abre y se recorre entera, con las pestañas de la paz y los cautivos, sin crash. Las lecturas solo de participantes (respuesta, envío)
  no se ven sin participar y no dieron error; si vuelve a cerrarse, revisar `R9`/pila del volcado.

## Ver guerra: orden y tooltips de la ventana (pedido del jugador, 22 de octubre de 2026)

Con la ventana ya abierta (guerra de Murchad, sin participar), se contrastó la hoja con `window_war_overview.gui` y `waroverview_l_spanish.yml`. Cambios en `war_overview_sheet.py`:

**Guerra (centro de la ventana)**, en su orden: nombre; «Guerra iniciada: hace N» (el texto de `WAR_OVERVIEW_STARTED`, antes «Iniciada hace N» dentro del nombre); casus belli (el icono, con su tooltip, el nombre del
tipo); puntuación bélica con sus cuatro partes (cada una con su tooltip nativo); bajas; contribución y beneficiario; pestañas de la paz. Se quita «Iniciada el …» del detalle del nombre (no es un tooltip del juego).
**Bajas**: el detalle trae los tres tooltips de la ventana en orden, con el de desgaste (`ATTRITION_LOSSES_TT`), que faltaba.

**Cada bando**, en el orden de su panel: líder (tooltip del retrato, `GetLeaderTooltip`), postura (con su descripción como tooltip; antes iba en la fila del líder), **comparación de fuerzas solo en el panel
derecho** (donde está su icono; antes estaba en el centro), total de soldados (con la calidad del ejército, y el tooltip de la ventana: recuento, calidad y composición) y «Aliados (n)»
(el texto de `WAR_OVERVIEW_ALLIES_*`, tooltip «Mostrar aliados»). **Intro sobre «Aliados»** hace el clic nativo (`GetVariableSystem.Toggle('characterlist_left'/'right')`) y avisa «Aliados mostrados/ocultos», así quien
sigue la partida ve la lista. Los participantes siguen en filas debajo (la ventana enseña sus retratos con el tooltip del participante; la lista completa la da «Aliados»).

**Condiciones de la paz**: la ventana pone el intercambio de cautivos sobre el texto de las condiciones; la hoja lo imita: pestaña, aviso de cautivos, ofrecer, resumen («Intercambiar cautivos» y su
explicación, entre los dos retratos), exigir, texto de las condiciones, la elección de cautivos, respuesta y envío. Ofrecer y exigir llevan por tooltip `WAR_OVERVIEW_HOSTAGE_PICK_OFFER/DEMAND`, no la explicación.

**Tooltip de batallas** (companion, `character_sheet_model.BATTLE`): la línea de cada batalla de la puntuación bélica (`BATTLE_RESULT_POSTFIX`, con dos iconos de soldados y uno de guerra) se oía «-69 Levas. 915
657 Levas. -238». Ahora: «-69 bajas, 915 soldados contra 657 soldados, -238 bajas».

Sin cambios a propósito: la barra de progreso (-100…+100) no se lee aparte (es la puntuación bélica), la contribución propia no existe sin participar, y las peticiones de paz al Papa y las interacciones de
la ventana siguen sin lectura. **Comprobado técnicamente**: `test_war_sheets` (24; orden, tooltips, «Aliados», bajas, línea de batalla), `test_character_sheet`, `test_main_tab_sheets`, `test_war_choice_sheet` y
los módulos del motor. **Pendiente del jugador**: recorrer la guerra de otro gobernante y una propia (con participantes, contribución y paz), Intro sobre «Aliados» y si el juego muestra la lista, y revisar
`error.log`.

### Primera prueba del orden (sesión del 22 de octubre, 09:12–09:16)

Sin crash: Ctrl+Intro sobre la guerra desde la ficha de Murchad y la de Diarmait abre Ver guerra sin participar, y se recorrieron las categorías, los tooltips (casus belli, postura, calidad, comparación) y las pestañas Ctrl+1…3 con
cautivos. Fallo: `Localize` de `WAR_OVERVIEW_STARTED` y `WAR_OVERVIEW_ALLIES_LEFT/RIGHT` salía sin la función de la ventana («Guerra iniciada: hace.», «Aliados ().») y daba 26 «Data error in loc string» en `error.log`.
Corregido montando esos dos textos con `GetWarDuration` y el tamaño de la lista. El resto de `Localize` de la hoja se leyó bien. Quedan sin ver en el juego: el tooltip de bajas con desgaste, la línea de batalla nueva y si la lista de aliados se despliega.

### Segunda prueba (09:29) y observación pendiente

Sin crash ni errores de la hoja en `error.log` (el único error repetido, `FRONTEND_CONTINUE_TT`, es de la plantilla del menú inicial, ya conocido); «Guerra iniciada: hace 5 meses», «Aliados (0)», el tooltip de batallas («-69 bajas, 915 soldados contra
657 soldados, -238 bajas»), el de bajas con desgaste, la postura, la calidad y la composición se leyeron como en la ventana. Intro sobre «Aliados» anuncia «Aliados mostrados»; que el juego dibuje la lista no se ha visto.
**Observado**: en la primera apertura de la sesión las cuatro pulsaciones siguientes al primer mensaje (09:29:39–42) no leyeron nada, con el foco ya en la hoja (`foco=war_overview`, cursor `war_name`) y AACZ1 con
`modo=normal0` y luego `normal1`; la segunda apertura (09:29:58) respondió de inmediato, y en la primera prueba (23:54) también. Sin causa conocida; se parece a la primera apertura de declarar guerra (0.4.1, creación de la GUI).
Si se repite, revisar AACZ1 y el cursor durante los primeros segundos.
