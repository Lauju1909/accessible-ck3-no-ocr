# 0.4.1: declarar guerra, Ver guerra / Ofrecer paz y la lista de guerras

Estado: **confirmado por el jugador** en lo esencial (runs e1ac1d96 a 79329546); lo no
probado está en «Sin probar en partida», al final.

Las dos ventanas llevaban aplazadas desde 0.3.9 (inventario en
docs/ventanas-sin-accesibilidad-2026-10-12.md, prioridad 2). Hasta ahora, «Declarar
guerra» desde el menú de interacciones (Mayús+Intro) y Alt+W se anunciaban como
«Ventana del juego sin lectura».

## Decisiones del jugador (14 de octubre de 2026)

1. **Sin sonda.** El reconocimiento de las dos ventanas
   (`tools/survey_window.py`) y el volcado de tipos de 1.20
   (`runtime/api-1.20.0.3-research`) bastan: no hay ningún mecanismo nuevo. Declarar
   guerra es una ventana de interacción más (como el matrimonio de 0.3.7) y Ver guerra,
   una ventana que el juego crea, como Configuración de mensajes (0.3.10). Lo que no se
   sabe leyendo los archivos se comprueba en la primera prueba física.
2. **Para llegar a Ver guerra, la forma más completa**: Alt+W (del juego), el menú de
   interacciones sobre el enemigo («Ver guerra», «Ofrecer paz») y una **lista de guerras
   propia** (Ctrl+Mayús+W).
3. **Pestañas de efectos con Ctrl+1…3** también en declarar guerra.
4. **Todo en una entrega**, con la lista de aliados y los cautivos.
5. **Las dos ventanas van en 0.4.1.**

## Declarar guerra (`tools/declare_war_sheet.py`, protocolo AACDW1)

Ventana `declare_war_window` (`interaction_declare_war.gui`), contextos
`DeclareWarInteractionWindow` y `CharacterInteractionConfirmationWindow` en la raíz. Hoja
de la capa de diálogos con latido (la ventana se crea en cada uso) y la marca de sus
`_show`/`_hide`. Una sola categoría, en el orden de la ventana:

1. La interacción y a quién («Declarar guerra, a Bjorn»; Mayús+V: la descripción).
2. **Soldados** de los dos lados y la comparación del juego («Su fuerza militar es baja
   respecto a la nuestra»; Mayús+V: el desglose de `GuiMilitaryStrength`). **Oro** de los
   dos lados.
3. **Aliados de cada lado** («Aliados de Harold: 1. Intro: ver la lista»): Intro hace lo
   que el botón «Aliados (n)» (`ShowAlliesForCharacter`) y la lista del juego
   (`character_ally_list_subview`, en la misma ventana) se lee en la misma hoja: su
   cabecera («Atacantes: 3»), cada aliado con su fuerza militar (Intro, su ficha) y
   «Cerrar la lista de aliados: Intro». Al abrirse y al cerrarse, el cursor salta.
4. El **soberano del defensor** que puede intervenir, cuando la ventana lo muestra:
   relación, si se unirá o no (con el valor; Mayús+V: el desglose), soldados y oro;
   Intro, su ficha. `liege_will_join_war_message` tiene contexto Character: se rehace con
   sus datos.
5. **Casus belli**: mientras no hay uno elegido, la indicación («Elegir un casus belli»;
   «Sin casus belli para elegir» si no hay ninguno válido) y la lista. Los no válidos
   dicen «no válido» y su motivo en Mayús+V; Intro elige igual que el clic (el botón
   nativo no se deshabilita). Elegido, la lista se oculta y el cursor va a «Casus belli:
   … Intro: cambiar» (el mismo clic lo suelta).
6. **Objetivos**: la indicación y los títulos («Condado de Viken, elegido»; Mayús+V: lo
   que lo bloquea). Intro elige o quita, como el clic.
7. **Efectos**: «Efectos: Si ganas», el efecto principal y los demás (la ventana los
   pliega; la hoja los lee siempre). **Ctrl+1 rendición, Ctrl+2 paz blanca, Ctrl+3
   imponer exigencias**, con las teclas y el orden de las pestañas nativas de Ver guerra;
   si el casus belli no admite paz blanca, Ctrl+2 es imponer exigencias. La ventana no
   tiene atajos de pestaña: son de la hoja, llevan el cursor a «Efectos» y lo releen.
8. El **pretendiente**, si la guerra es por un pretendiente (Intro, su ficha).
9. **Opciones** («Usar anzuelo, desactivada»): Intro hace los dos onclick de la casilla
   nativa, `OptionItem.OnClick` y `ToggleHookCheckbox` (nuevo `Act.then` del motor).
10. **Avisos**: ley de guerras fronterizas del soberano del defensor, fe del atacante o
    del defensor que puede unirse (`WAR_DEFENDER_FAITH_MIGHT_JOIN` tiene contexto
    Character: se rehace), aviso adicional del juego y excomunión si pierdes.
11. **Defensores que se unirán** («Se unirán al defensor: 2» y cada uno con su fuerza;
    Mayús+V: el motivo de la alianza; Intro, su ficha).
12. **Coste** («Coste: Prestigio 100, Oro 50» o «Sin coste»; «No te lo puedes permitir»
    si es el caso; Mayús+V: la descripción del coste).
13. «**Declarar guerra: Ctrl+Intro**» o «… No disponible: motivo» (el tooltip del botón;
    con tregua o alianza rota o sin poder pagar, «Con advertencias: Mayús+V»).
    Ctrl+Intro funciona desde cualquier elemento y se anuncia en curso («Enviando:
    Declarar guerra»), porque el juego aún puede pedir confirmación (hoja de
    confirmaciones de 0.3.6). El botón nativo (`shortcut = confirm`) cede Intro mientras
    la hoja, otra hoja o un evento tienen el foco.

Escape cierra (nativo). No se lee el retador patrocinado de la Iglesia (PAM).

## Ver guerra / Ofrecer paz (`tools/war_overview_sheet.py`, protocolo AACWO1)

Ventana `war_overview_window` (`window_war_overview.gui`), contexto `WarOverviewWindow`
sin datacontext en la raíz. Se abre con Alt+W, con la lista de guerras y con «Ver guerra»
u «Ofrecer paz» del menú de interacciones (las dos interacciones tienen
`interface = offer_peace`). Hoja de la capa de diálogos con latido y la marca de sus
`_show`/`_hide`; su identidad es la guerra. El juego no consulta
`IsGameViewOpen('war_overview')` en ningún sitio (solo `IsGameViewDataShown` en el Libro de
cuentas): no se usa (run 40fddfa9). Categorías (Re Pág/Av Pág):

- **La guerra**: nombre, casus belli y duración (Mayús+V: la fecha de inicio);
  comparación de fuerzas; puntuación bélica y sus partes (marcando, batallas —«¡Máximo!»
  si tiene tope—, ocupación, encarcelamiento), cada una con su desglose en Mayús+V; bajas
  de cada bando (en batalla, por desgaste, personajes); tu contribución bélica y tu
  puesto; en una gran guerra santa, tu beneficiario (Intro abre su elección).
- **Cada bando** (con el nombre que da la ventana): su líder y su postura («Harold,
  Defensor»; Mayús+V: la descripción y el tooltip del líder), el total de soldados y sus
  participantes («Tostig, 800 soldados, contribución 10 %»). Intro abre la ficha y
  Mayús+Intro el menú de interacciones (así se llega a «Ofrecer paz» o a pedir la
  rendición desde Ver guerra).
- **Condiciones de la paz**, solo si la ventana las muestra: «Condiciones: Paz blanca»
  (Ctrl+1…3 nativas: rendición, paz blanca, imponer exigencias; sin paz blanca, Ctrl+2 es
  imponer exigencias; el cursor salta a la pestaña al cambiarla), los efectos, los
  **cautivos** que ofrecer o exigir (no en la rendición; si la guerra o el gobierno no los
  admiten, se dice), la respuesta (Mayús+V: el motivo) y «Proponer paz blanca:
  Ctrl+Intro» (o el motivo). Intro sobre un cautivo abre la elección del juego
  (`window_exchange_hostages`, en la misma raíz), que se lee en la misma categoría: su
  cabecera, los candidatos («Edith, 28 años, … lo aceptaría»; Mayús+V: habilidades y el
  valor del cautivo), «Quitar la elección», «Confirmar: Ctrl+Intro» y «Cerrar la elección
  de cautivos: Intro».

Los dos botones primarios nativos (enviar y confirmar el cautivo) heredan Intro y Alt+C:
ceden mientras la hoja, otra hoja o un evento tienen el foco. Escape cierra (nativo). No
se leen las peticiones de paz al Papa (`request_white_peace_interaction`, PAM).

## Lista de guerras (`tools/wars_sheet.py`, protocolo AACWL1)

Alt+W (`war_view`) está en cada estandarte de guerra del HUD: con varias guerras abre
una sola. **Ctrl+Mayús+W**, con Campaña, abre la lista de los estandartes
(`InGameBottomBar.GetWarItems`): el nombre de cada guerra, «guerra de tu señor» si no
participas (el estandarte `war_icon_liege`) y «puedes imponer tus exigencias» (el brillo
del estandarte); Mayús+V, el tooltip del estandarte. Intro hace lo que su clic
(`WarItem.OnClick`): abre Ver guerra encima; al cerrarla se vuelve a la lista. Escape o
Ctrl+Mayús+W devuelven el foco a Campaña. Sin guerras: «No estás en ninguna guerra».
No incluye las grandes guerras santas ni los saqueos, que tienen estandartes propios.

`InGameBottomBar` solo existe en la raíz `bottom_bar` de `hud.gui`: la tecla, el latido y
la hoja van al final de esa raíz; el vigilante y la toma del foco, en `meta_info` (patrón
del menú de vecinos de 0.4). La lista es la última pestaña principal antes de la barra
lateral: las ventanas de la capa de diálogos (Ver guerra) la tapan. En `bottom_bar` hay
un botón primario nativo, «Patrocinar inspiración», con Intro y Alt+C: cede mientras una
hoja o un evento tienen el foco.

## Inventario, tamaño y verificación

- Las dos ventanas ya eran salidas de la capa de eventos (`event_contract.json`): no
  cambia el inventario del instalador.
- Registro: declarar guerra y Ver guerra van tras el menú de interacciones (Mayús+Intro
  sobre un participante abre el menú encima) y el de vecinos; la lista, antes de la barra
  lateral.
- `hud.gui` pasa de 2,17 a 2,66 MB: unos 51 KB de HUD por hoja nueva y la lista en
  `bottom_bar` (55 KB); el resto es la condición de cesión ante ventanas nativas, que se
  repite en cada hoja y crece con cada hoja con clases propias (ya señalado en 0.3.9).
  **Vigilar la respuesta**; la mejora pendiente es calcularla una vez por pulso en una
  variable.
- Pruebas: `tests/test_war_sheets.py` (15) con el simulador del motor; suite completa (580) y 27 pruebas de instalación aprobadas; generación de
  referencia en `out/dev-builds/final-0.4.1`.

## Por comprobar en la prueba física

1. Que las dos ventanas toman el foco (latido) y su clase de ventana (sonda AACZ1).
2. Que `ShowAlliesForCharacter(GetAttackerCharacter.Self)` abre la lista de aliados
   desde la raíz (la ventana lo llama desde el contexto `CharacterItem`).
3. Qué hace Escape con la lista de aliados o la elección de cautivos abiertas (sus
   cabeceras tienen su propio cerrar; la hoja ofrece un elemento «Cerrar»).
4. Si Ver guerra abierta con Alt+W, con «Ver guerra» y con «Ofrecer paz» muestra las
   condiciones de la paz (`IsPeaceTermsOpen`).
5. Que Ctrl+1…3 en declarar guerra no los toma F1, abierta debajo.
6. Que la etiqueta de la pestaña cambia en el mismo pulso que la acción (la hoja la
   relee enseguida).
7. Ctrl+Mayús+W: que la lista se abre con Campaña y que Intro abre la guerra elegida.
8. error.log sin errores del mod y debug.log sin `console.cpp:1245`.

Declarar guerra cambia la partida: conviene guardar antes de probar el envío.

## Run 81c11cf2: ninguna de las dos ventanas se pudo usar

Partida sin modo depuración, Harold en 1066 (en guerra con Normandía) y Áed de Connacht.

- **Declarar guerra** (desde el menú de interacciones, contra Malcolm III): la sonda AACZ1
  vio la ventana con **C1 y M1**. M (`IsMapInteractionConfirmationWindowOpen`) contaba
  siempre como ventana del juego sin lectura: la hoja de declarar guerra cedía ante su
  propia ventana y el menú anunció «Ventana del juego sin lectura todavía». Corregido: M es
  una clase declarable (`campaign_sheets.MAP_CLASS`, `ALL_CLASSES`) y declarar guerra la
  declara. Prueba de regresión con C1 y M1 activos.
- **Ver guerra** (Alt+W): la hoja tomó el foco y leyó «Conquista normanda de Inglaterra.
  Casus belli: Invasión. Iniciada hace 23 días», pero 4–8 s después de abrirse la ventana y
  siempre entre 50 y 100 ms después de una pulsación; esa pulsación era Escape, que la
  cerraba enseguida. Lo mismo con declarar guerra (Intro a las 02:40:47, nada hasta el
  Escape de las 02:40:50). En esos segundos no avanzó nada del mod: ni la sonda de
  ventanas ni el vigilante del menú, que debería haber notado su cierre en 0,3 s; no hubo
  `console.cpp:1245`.
- **Hipótesis**: `adaptive_framerate` está activada en pdx_settings.txt. Con la partida en
  pausa y sin pulsaciones, el juego daría muy pocos fotogramas, y los estados de la GUI
  (latidos, vigilantes, emisor) solo avanzan con cada fotograma. Una pulsación normal
  necesita unos seis pasos y le basta el margen que da la tecla; abrir una de estas
  ventanas necesita una docena y crear 440–530 KB de GUI gasta ese margen. Explicaría
  también los retrasos de 7 y 15 s vistos en entregas anteriores. **Por comprobar**:
  repetir con la opción desactivada; si se confirma, buscar una forma de mantener los
  fotogramas o acortar la cadena de apertura.
- **Lista de guerras**: tomaba el foco un instante al cargar cada partida (AACZ1
  «foco=wars»): el latido corre una vez al crearse `bottom_bar` aunque no sea visible.
  Ahora solo marca con la lista pedida (como el menú de vecinos, run f8564bb1).
- El rastreador de teclado no registraba la W: Alt+W y Ctrl+Mayús+W no quedaban en
  reader.jsonl. Ahora sí.

## Run 6c496b86: la causa era el modo de la interfaz

Con `adaptive_framerate` desactivada pasó lo mismo: Alt+W y 12 s de silencio (Abajo y Arriba
sin efecto) y la lectura llegó 125 ms después de Escape; declarar guerra no dijo nada. La
frecuencia de fotogramas no era la causa (la copia del pdx_settings.txt original quedó en el
área temporal de la sesión).

**Causa**: la raíz `meta_info` de `hud.gui` tiene `visible = "[IsDefaultGUIMode]"` y en ella
viven el emisor único, la sonda AACZ1, el estado de foco de campaña y la toma y devolución del
foco de todas las hojas. Ver guerra y declarar guerra sacan la interfaz del modo normal (la
barra inferior, `bottom_bar`, también depende de él): mientras estaban abiertas nada del mod
avanzaba ni salía a la consola, y al cerrarlas se ponía al día de golpe. Por eso en el run
81c11cf2 la sonda que salió tras Escape ya decía «war_overview=1 foco=war_overview»: la hoja
había preparado su lectura, pero el emisor estaba parado.

**Corrección** (`main_tab_sheet.keep_meta_info`, al final de la generación del HUD):
`meta_info` se ve con `Or(IsDefaultGUIMode, <una hoja de gui_mode abierta>)`. Las hojas que
cambian el modo se marcan en el registro (`SheetSpec.gui_mode`: declarar guerra y Ver guerra;
`campaign_sheets.MODE_WINDOWS`). Las cuatro piezas nativas de `meta_info` (estado de
observador, versión, aviso de beta y el recordatorio de reclutar ejércitos) llevan
`IsDefaultGUIMode` en su propio visible: el juego no muestra nada distinto, salvo que ya no se
funden al cambiar de modo. La sonda AACZ1 añade `|modo=normal0/1`.

Consecuencia: con Ver guerra abierta desde la lista de guerras, `bottom_bar` (donde vive la
lista) se oculta; al cerrarla la lista vuelve a abrirse desde su primera guerra.

## Runs e1ac1d96 y 1db2f766: las dos vistas se leen; queda la primera apertura

- **Ver guerra** (Alt+W y desde la lista de guerras) y **declarar guerra** se leen, con el modo
  fuera del normal confirmado por AACZ1 (`normal0`). En 1db2f766 se declaró la guerra a
  Malcolm III con Ctrl+Intro y se leyó el aviso «Guerra declarada».
- Corregidos «Aliados de tú» («Tus aliados») y el líder del bando sin postura («Líder: tú»).
- **Primera apertura de declarar guerra** (reproducible en los dos runs): la hoja toma el foco y
  lee el encabezado, pero ninguna tecla publica nada hasta Escape; la segunda apertura, por el
  mismo camino, funciona. La lógica de la hoja es la misma las dos veces; no hay tutorial
  (las lecciones de guerra solo existen en la partida tutorial). AACZ1 lleva ahora el cursor de
  la hoja enfocada (`|cursor=`) para saber si las teclas llegan y no se publica, o no llegan.
- **Tras declarar** no se abrió ninguna ventana: AACZ1 vio el modo normal, ninguna clase y el
  foco en Campaña. La captura del jugador es el mapa político en pausa con el tooltip que el
  ratón deja sobre Normandía. Las flechas no anuncian nada en Campaña. El rastreador registra
  ahora F1, para saber si el juego responde después.

## Run ba389d0a: causa de la primera apertura

- La sonda AACZ1 con el cursor de la hoja enfocada mostró, en la primera apertura de declarar
  guerra, el cursor en `options/0/b` justo después de leer el encabezado; en la segunda, en
  `heading`. Los widgets de una hoja se crean la primera vez que su raíz se hace visible y su
  ciclo (`trigger_on_create`) corre una vez **aunque no sean visibles**. El resolutor de la
  marca `options/last` escribía el cursor sin que se cumpliera su condición; la lista de
  opciones está oculta mientras no hay casus belli y nunca resolvía la marca, y las flechas
  solo actúan con el cursor sobre un elemento.
- **Corrección general** (`sheet_engine.resolver`): cada resolutor calcula su condición en
  `<prefijo>resolve` y solo escribe si se cumple. Igual el salto de acciones de fila ocultas y
  los resolutores propios del menú de vecinos. Las demás hojas no lo notaban porque sus listas
  están visibles y la marca se resolvía sola. Prueba de regresión: tras abrir, todos los
  resolutores fuera de listas corren una vez y el cursor sigue en el encabezado (con el
  resolutor antiguo falla).
- **Ver guerra**: las condiciones de paz solo aparecen al elegir una pestaña (Ctrl+1…3, cuyos
  botones están siempre visibles). Con ellas cerradas, la categoría Guerra termina en
  «Condiciones de la paz: Ctrl+1: Rendición. Ctrl+2: Paz blanca. Ctrl+3: Imponer exigencias».
  El salto de pestaña cambia ahora también de categoría y la anuncia (`jumps` admite un tercer
  elemento, la categoría como expresión). La primera categoría se llama «Guerra»: antes era el
  nombre de la guerra y Re Pág lo decía dos veces.
- Leídos en la prueba: la segunda guerra declarada, la lista de guerras con tres guerras, las
  condiciones de paz, los cautivos («Ofrecer: nadie. Intro: elegir»), la respuesta («No
  aceptará») e «Imponer exigencias. No disponible: Rey Malcolm III no aceptará esto».

## Sin probar en partida

Comprobado técnicamente (pruebas con el simulador) pero no visto en una partida real, por
falta de la situación en el juego:

- **Lista de aliados de declarar guerra** (Intro sobre «Tus aliados» o «Aliados de …»): que
  `ShowAlliesForCharacter(…Self)` la abre desde la raíz, la lectura de los aliados y el
  elemento «Cerrar la lista de aliados»; qué hace Escape con ella abierta.
- **Defensores que se unirán**, el **soberano del defensor** que puede intervenir, el
  **pretendiente** y la opción **Usar anzuelo** (con su segundo onclick, `ToggleHookCheckbox`).
- **Avisos** de declarar guerra: guerras fronterizas, fe del atacante o del defensor, aviso
  adicional y excomunión; «Con advertencias: Mayús+V» al romper una tregua o una alianza.
- **Elección de cautivos** en Ver guerra (Intro sobre «Ofrecer» o «Exigir»): candidatos,
  «Quitar la elección», «Confirmar: Ctrl+Intro», «Cerrar la elección de cautivos» y Escape.
- **Enviar condiciones de paz** con Ctrl+Intro (solo se vio «No disponible»).
- **Participantes de cada bando** (en las guerras probadas no había aliados), tu contribución
  y el beneficiario de una gran guerra santa.
- **Ver guerra desde el menú de interacciones** («Ver guerra» y «Ofrecer paz»).
- **Pestañas de efectos de declarar guerra** con Ctrl+1…3, con F1 abierta debajo.
- El salto a las condiciones de paz con cambio de categoría y el elemento «Condiciones de la
  paz: Ctrl+1…» (añadidos en ba389d0a; en 79329546 no se abrió Ver guerra).

Conocido y menor: «Elegido: …» puede perderse cuando un salto publica en el mismo instante
(el productor pisa el buzón del aviso); el elemento siguiente dice lo elegido.
