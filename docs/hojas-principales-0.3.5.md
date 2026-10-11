# Ejército, Consejo, Corte, Intriga y Decisiones — 0.3.5

Estado: **las cinco hojas funcionan en la prueba física (run 2f0b0095)**, tras
el fallo del run 21999dba; corregidos el anuncio doble y el coste de los
hombres de armas, pendientes de nueva prueba junto con lo no probado (abajo). Solo lectura de F3, F4, F5, F6 y F8, más el
detalle de una decisión para poder tomarla. Motor y receta en
[motor-hojas-0.3.4.md](motor-hojas-0.3.4.md); comparación previa en
[evaluacion-reutilizacion-2026-10-10.md](evaluacion-reutilizacion-2026-10-10.md).

## Prueba del jugador: run 21999dba (sesión b4c3d417)

**Fallo: ninguna de las hojas nuevas funcionó**; F1, F2, Pistas, Alt+Z, reloj y
provincias sí. En `debug.log` no hay ningún mensaje AACM1, AACC1, AACK1, AACN1,
AACO1 ni AACQ1 (F2 sí publicó AACR1); sin errores de GUI ni `console.cpp:1245`.

Causa más probable: las hojas nuevas ceden ante ventanas nativas (`yields`) y se
registraron como izquierdas, copiando a F2. Esa clasificación de F2 nunca se
comprobó: F2 no cede, así que no importaba (en 0.3.1 se escribió «las
izquierdas salvo F1 y F2» sin observarlo, y Tab sobre F2 no se probó nunca).
Las pestañas principales están ancladas arriba a la derecha; si el juego las
cuenta como ventana derecha, cada hoja nueva se veía a sí misma como ventana
ajena en `NATIVE_BLOCKER` y no tomaba nunca el foco. Explica que fallaran las
cinco a la vez y que F2 siguiera funcionando.

Corrección: todas las pestañas principales (F2…F8) se declaran de lado `any`
(`MAIN_TAB_SIDE` en `campaign_sheets.py`): no cuentan como ventana ajena en
ningún lado. Contrapartida: con una pestaña principal abierta, otra ventana
lateral del juego no se detecta como ventana sin lectura (caso del run
8fbe4763: «Nombrar médico personal» con la Corte). Prueba nueva
`test_main_tabs_open_whichever_side_the_game_reports`.

Para no volver a suponerlo, **sonda de ventanas** (`main_tab_sheet.window_probe`,
widget `aac_window_probe` en el HUD): cuando cambia algo, escribe en
`debug.log` una línea `AACZ1|sesión|C0 I0 M0 R1 S0 N0 F0 L0|character=0 …
military=1 …|foco=military` con las clases de ventana del motor (centro,
interacción, interacción de mapa, derecha, subventana derecha, derecha sin
barra, pantalla completa, izquierda), qué hojas tienen su ventana abierta y el
foco. La compañera la ignora; se lee en `debug.log`. Con ella se ajustará el
lado de cada pestaña y se recuperará la detección de ventanas laterales.

## Prueba del jugador: run a658fd02

Sin fallos: el detalle de varias decisiones se abrió y cerró con Escape sin
volcado nuevo; Tus cortesanos y F8 correctos; sin `console.cpp:1245` ni
errores del mod. Única corrección: «Cumple, opción no necesaria» se oía en
requisitos normales; ahora «Cumple». Commit autorizado por el jugador.

## Prueba del jugador: run 40fddfa9 (sesión 55cfbdcd)

Funcionó: **Tus cortesanos** («Hereweard, Tu Invitado, opinión +10. 1 de
15», recorrido y Mayús+V); **detalle de una decisión** con título,
descripción, efectos, requisitos, coste y botón («Reunir el señorío. No
disponible. …», con el motivo); Escape vuelve a F8 sin «Campaña» (dos veces).

**CK3 falló** (volcado `crashes/ck3_20261011_194041`, acceso a memoria
inválida en `ck3.exe+0x372b4f3` leyendo la dirección `0xFFFFFFFFFFFFFFFF`, sin
símbolos para nombrar la función): exactamente al pulsar Escape para cerrar
el detalle de «Fundar un imperio nuevo», abierto 1,5 s antes por segunda vez.
Las pulsaciones siguientes ya no tuvieron respuesta (el juego estaba
bloqueado); no hay rastro de la ventana de tradiciones en el registro. No se
puede demostrar la causa, pero el fallo coincide con lo nuevo de esta versión:
- El HUD consultaba `IsGameViewOpen('decision_detail')`, que el juego no usa
  nunca, varias veces por segundo en todas las hojas, también mientras la vista
  se destruye. **Retirado**: el detalle se detecta solo con sus `_show`/`_hide`
  (método de F1).
- Los widgets de la hoja del detalle evaluaban `DecisionDetailView` aunque la
  ventana hubiera perdido su decisión. Ahora la hoja tiene `valid =
  DecisionDetailView.GetDecision.IsValid` (parámetro nuevo de `Sheet`): sin
  decisión no late ni evalúa nada.

También: los requisitos no decían si se cumplen (iconos `trigger_fail`,
`trigger_pass_inactive` sin significado). La compañera dice ahora «Cumple.»,
«No cumple.» (run a658fd02: la variante inactiva del icono también marca
requisitos normales, así que se lee igual); `fervor_icon` es «Fervor».

Observado sin cambio: «500 Renombre. de renombre» (icono y texto repetidos, del
juego); «Coste:1200 Oro» sin espacio (texto del juego).

## Prueba del jugador: run 71ff5cda (sesión 05fa7179)

Funcionó: **Intro en F3 anuncia «Reclutar ejércitos» y recluta** (el ejército
aparece reuniéndose); hombres de armas con el coste al final; F8 con grupos,
plegado («Plegado» / «Desplegado») y Mayús+V de una decisión; sin anuncio
doble al abrir; sin `console.cpp:1245` ni errores del mod.

Fallos y correcciones:
- **El detalle de una decisión no se instaló**: `window_decisions_detail.gui`
  no estaba en el inventario de `tools/dev-common.ps1` (las otras cinco
  ventanas ya eran salidas de la pasada de eventos). La sonda mostró
  `decision_detail=0` con el detalle en pantalla. Añadido al inventario, con
  migración del inventario anterior; prueba nueva: toda ventana que genera una
  hoja debe estar en el inventario del instalador. La apertura del detalle mira
  ahora su `_show`/`_hide` **o** `IsGameViewOpen('decision_detail')`.
- **Tus cortesanos callaba** (y al volver a Ctrl+1 se oía «Puestos en la
  corte»): la hoja consumió una revisión sin enviar mensaje, señal de que el
  texto de la fila no se evaluó. Usaba
  `GetRelationToString(CourtWindow.GetCourtOwner)`, con un tipo no registrado
  como argumento; ahora `GetRelationToString(GetPlayer)` (la Corte muestra tu
  corte).
- Tras Intro sobre una decisión se releía el tooltip del Mayús+V anterior;
  ahora se relee la fila.

Pendiente: detalle de decisión y Tus cortesanos tras reinstalar; Alt+1…3 con
presos (el jugador lo deja para más adelante).

## Prueba del jugador: run 2f0b0095 (sesión 33696002)

**Funcionan las cinco hojas.** Mensajes AACM1 71, AACC1 30, AACK1 20, AACN1
41 y AACO1 28; sin `console.cpp:1245`, sin errores del mod. Recorridos
oídos: Resumen de F3 completo con Mayús+V del límite de hombres de armas,
hombres de armas, subpestaña Mercenarios (26 compañías); Consejo con Reina,
Príncipe-arzobispo, Administrador, Mariscal y Jefe de espías y el efecto de su
tarea con Mayús+V; Puestos «Lectura pendiente» y Prisión vacía; Conjuras
vacías, anzuelos que posees con Intro a F1 y vuelta a F6 sin «Campaña»;
Títeres pendiente; Decisiones con grupos y decisiones.

**Sonda de ventanas**: las pestañas principales activan solo
`IsRightWindowOpen` (`C0 I0 M0 R1 S0 N0 F0 L0`); F1 activa `IsLeftWindowOpen`
(L1) junto a F6. Confirma la causa del run 21999dba. Se declaran derechas
(`MAIN_TAB_SIDE = 'right'`) y solo se excluyen de `IsRightWindowOpen`: las
subventanas derechas y las derechas sin barra vuelven a contar como ventana sin
lectura. El detalle de una decisión sigue de lado `any` (no se abrió).

Corregido:
- **Apertura anunciada dos veces** (F4, F5, F6 y también F1, desde 0.2.9): el
  ciclo de 0,2 s veía la pestaña guardada de la apertura anterior antes que el
  observador y anunciaba «Pestaña …» con una generación propia; en F6 decía
  primero «Ninguno». Ahora solo cuenta un cambio de pestaña de la hoja ya
  registrada (`<prefijo>char` igual a su identidad).
- **Hombres de armas**: el coste trae su icono («2.04 Oro.») y se oía «Oro. al
  mes» a mitad de la fila; ahora va al final: «…, Desacantonado. Coste mensual:
  2.04 Oro.».

Observado, sin cambio: «Ventana del juego sin lectura» con F8 abierta sin
ninguna tecla del mod en los 24 s anteriores; F8 se cerró y quedó otra ventana
derecha (probablemente F7 o F9, que no se leen): aviso correcto. Mayús+V sobre
soldados y levas no tiene tooltip («Sin información adicional»). Los nombres de
los consejeros incluyen su título («Reina: Reina Ældgyth…»), como en F1.

No probado aún: Cortesanos, Intro sobre una decisión y su detalle, Intro
«Reclutar ejércitos» y Alt+1…3 de la Prisión con presos.

## Decisiones del jugador (11 de octubre de 2026)

- Las cinco ventanas en una sola entrega.
- Primero solo lectura; Intro sobre personas abre su ficha F1 y desplegar o
  plegar se admite.
- Las teclas peligrosas del juego se anuncian, no se desactivan: Intro y Alt+C
  «Reclutar ejércitos» en F3, Alt+1…3 de la Prisión en F5, Intro que toma la
  decisión en su detalle.
- Poca verbosidad, como en F2.
- Puestos de la corte (F5): «Lectura pendiente».
- Corregir «1 años» y «Eres tú..».

## Teclas comunes

Arriba/Abajo recorren, Re Pág/Av Pág cambian de categoría, Alt+V repite,
Mayús+V lee el tooltip nativo del elemento, Ctrl+1…3 cambian de pestaña
(nativo) y Escape cierra (nativo). Las hojas sin zona fija (F4, F5, F6, F8)
abren en la primera categoría de la pestaña visible y anuncian la pestaña
(«Pestaña Tu consejo. Cónyuge: …»). F3 abre en su Resumen.

## Contenido

**F3 Ejército** (`tools/military_sheet.py`, `military_view`, AACM1):
- Resumen (fijo): soldados totales y no reclutados, levas y su mantenimiento,
  caballeros N de máximo, hombres de armas, mantenimiento mensual (cada recurso
  distinto de cero y el máximo con todo reclutado), refuerzo mensual
  (activado/desactivado) y «Reclutar ejércitos: Intro» o «no disponible ahora».
  El botón se llama así en el juego en español (RAISE_ALL), no «Levantar todos».
- Tus tropas: hombres de armas («Lanceros: 500, tamaño 3 de 5, 2,5 al mes»,
  más «No reclutados» o «Desacantonado»), tropas especiales y mercenarios y
  órdenes contratados (solo si existen).
- Ejércitos provinciales (gobierno administrativo): «Lectura pendiente».
- Mercenarios: sus subpestañas nativas (Alt+1…3, variable
  `military_view_mercenaries`) son pestañas de la hoja: Mercenarios,
  Mercenarios especiales (con coste) y Órdenes militares; fila «nombre, N
  soldados, Disponibles / Bajo tu mando / Ya contratadas».
- Ninguna fila tiene Intro propio: Intro es del botón nativo.

**F4 Consejo** (`tools/council_sheet.py`, `council_window`, AACC1): una
categoría por pestaña (tu consejo, el de tu señor, el de tu señor principal)
con un dato por puesto en el orden de `vbox_council_layout`: visir o cónyuge,
capellán, canciller, mayordomo, mariscal y maestro espía; con gobierno nómada
el maestro espía sube y aparecen los cuatro del kurultái; con ministerios, los
nueve ministerios. Fila: «Canciller: Ragnar, Diplomacia 12. Tarea: …,
objetivo, tiempo» o «sin nombrar». Intro abre F1 del consejero; Mayús+V lee el
efecto de la tarea. La lista de tareas posibles queda para cuando se puedan
elegir.

**F5 Corte** (`tools/court_sheet.py`, `court_window`, AACK1): Puestos de la
corte «Lectura pendiente»; Cortesanos («Ragnar, Cortesano, opinión +5»; sin
parentesco para los rehenes, como la fila nativa); Prisión: primero «Acciones
masivas: Alt+1 Rescate en masa, Alt+2 Liberación en masa, Alt+3 Ejecución en
masa» (Mayús+V lee sus tooltips) y después cada preso («Sven, En la mazmorra,
2 años»). Intro sobre una persona abre F1. Lista vacía: texto nativo.

**F6 Intriga** (`tools/intrigue_sheet.py`, `intrigue_window`, AACN1): el juego
en español las llama Conjuras y Anzuelos.
- Conjuras: «Tus conjuras» (contrato, hostiles, personales y políticas, en el
  orden de la ventana): «Asesinar a Ylva, éxito 45 %, secreto 80 %. 60 días
  hasta la fase siguiente», con «descubierta» o «En pausa: motivo». Después las
  conjuras descubiertas («Bjorn: Asesinarte, éxito 20 %»). Intro abre la ficha
  del objetivo o del dueño.
- Anzuelos y secretos, en el orden aceptado: anzuelos que posees, anzuelos
  sobre ti (con su vencimiento), tus secretos y secretos conocidos por mí
  (persona y, debajo, cada secreto con «anzuelo fuerte/débil»).
- Cambio respecto a la propuesta: la ventana nativa no puede mostrar quién
  conoce tus secretos (la lista `GetKnownBy` existe pero nada la despliega);
  Mayús+V lee el tooltip nativo del secreto.
- Títeres: «Lectura pendiente».

**F8 Decisiones** (`tools/decisions_sheet.py`, `decisions_view`, AACO1):
grupos y decisiones en una lista de dos niveles; «no disponible» cuando no se
puede tomar. Intro sobre un grupo lo pliega o despliega («Plegado» /
«Desplegado»); el plegado nativo es un `PdxGuiFoldOut` inaccesible, así que el
mod guarda el suyo por posición (`aac_dc_fold_N`) y la ventana no cambia.
Intro sobre una decisión llama a `DecisionsViewItem.OnSelect` y abre su
detalle. Grandes proyectos: «Lectura pendiente».

**Detalle de la decisión** (`tools/decision_detail_sheet.py`,
`decisiondetail_view`, AACQ1): título (al abrir), descripción, efectos,
requisitos, coste y el botón: «Tomar decisión: Intro» o «Tomar decisión. No
disponible. motivo». Las decisiones con opciones propias (elegir personaje,
título…) avisan «Esta decisión tiene opciones sin lectura todavía» y su botón
es el del paso siguiente. Intro es nativo y se anuncia: «Decisión tomada:
título» o el nombre del paso siguiente. La raíz fija `aac_dd_open` en sus
`_show`/`_hide` (como F1): `decision_detail` no aparece en ningún
`IsGameViewOpen` del juego.

## Cambios en el motor

1. **Hojas sin zona fija** (`Sheet.opening`): abren en la primera categoría de
   la pestaña visible con el aviso «tab».
2. **Teclas nativas anunciadas**:
   - El texto del aviso se evalúa en el control al pulsarlo y lo publica un
     widget del HUD: tomar una decisión cierra el detalle y con él la ventana
     de su hoja.
   - **Protección añadida por seguridad** (no estaba en la propuesta): mientras
     otra hoja (F1, Pistas, otra pestaña) o un evento tienen el foco, el
     control nativo se deshabilita con `enabled` (regla del proyecto para ceder
     atajos). Si no, el Intro dirigido a F1 o al panel podía reclutar los
     ejércitos o tomar la decisión sin aviso (run 2b0c6604: el botón primario
     nativo ganó el Intro al panel). Con foco Campaña, «native» (ventana del
     juego sin lectura, como la Corte real) o fuera de la partida de un jugador
     se conserva el comportamiento original.
3. **Raíces ajenas en la auditoría** (`foreign_roots`): la ventana de ubicación
   de una tarea del Consejo (`potential_task_location_window`, botón «Atrás»
   con Intro) es otra raíz del mismo archivo.
4. **HUD más ligero**: cada pulso evalúa una vez la apertura propia y la de las
   demás hojas (`<prefijo>open_now`, `<prefijo>peer_<foco>`) y las decisiones
   leen esas variables. Antes cada condición se repetía cuatro veces; con nueve
   hojas el HUD de cada una pasa de unos 50 KB a unos 30 KB. Misma lógica (mismo
   pulso, mismos datos).
5. **Registro**: seis hojas nuevas. El detalle va el primero de las pestañas
   principales (se abre encima de ellas y desde las Pistas) y se declara de
   lado `any` (excluido de las ventanas izquierdas y derechas en
   `NATIVE_BLOCKER`): su clasificación no está comprobada y no debe bloquearse
   a sí mismo. Cambian a propósito los `peers` de F1, F2 y Pistas.
6. `tools/main_tab_sheet.py`: comprobación de la estructura nativa, inserción
   en la raíz, HUD y contrato comunes a las hojas nuevas.
7. `gui_expr.years` («1 año») y `gui_expr.listing` (partes condicionales con
   comas, sin coma inicial).
8. Menú: se retiran los observadores de ventana de las hojas de campaña en la
   pantalla de partidas (`window_navigation.controller`); nunca podían
   activarse y se evaluaban en cada fotograma.

## Pendientes menores corregidos

- «1 años»: F1, ficha del lobby y fichas de las partidas dicen «1 año».
- «Eres tú..»: la compañera quita el punto final antes de añadir el suyo al unir
  la relación detallada (Mayús+V sobre uno mismo).

## Sin cambios en lo confirmado

Compilación con la sesión de referencia
(`00000000-0000-4000-8000-000000000034`) frente a `out/dev-builds/final-0.3.4`:
`window_my_realm.gui` idéntico; `window_character.gui`, `multiplayer_lobby.gui`
y `frontend_bookmarks.gui` solo cambian en «año» (comprobado generando con el
texto antiguo: mismas expresiones salvo el anidamiento de `Concatenate`);
`frontend_bookmarks.gui` pierde además los observadores inertes; `hud.gui`
cambia por las hojas nuevas y el cálculo único por pulso; `frontend_main.gui`
limpia las variables nuevas. Las cinco ventanas ya salían en 0.3.4 por el
bloqueo de teclas durante los eventos; ahora llevan además su hoja, y ese
bloqueo también cubre los receptores de las hojas.

## Comprobar en la prueba física

- Cada pestaña (F3, F4, F5, F6, F8) se abre y se lee. En `debug.log`, las
  líneas AACZ1 dicen qué clase de ventana declara el juego para cada una.
- Si F2…F8 se excluyen entre sí.
- El detalle de una decisión se lee abierto desde F8 y desde una pista;
  Escape vuelve a F8 sin «Campaña»; Intro dice «Decisión tomada: …».
- F3: «Reclutar ejércitos» con Intro se anuncia; con F1 o las Pistas encima,
  Intro no recluta.
- F5: Alt+1…3 en Prisión se anuncian (abren la confirmación del juego, que aún
  no se lee).
- Porcentajes de las conjuras (formato nativo `|%/0`: valor ya en tanto por
  ciento) y textos de coste de mercenarios y decisiones.
- `reader.jsonl` sin errores AACM1, AACC1, AACK1, AACN1, AACO1 ni AACQ1;
  `debug.log` sin `console.cpp:1245`; `error.log` sin errores del mod.

## Pendiente para decidir

- Al cerrar el detalle, F8 vuelve al principio de la lista (como F2 al volver
  de F1). Se puede conservar la decisión en la que se estaba.
- Lectura de puestos de la corte, ejércitos provinciales, títeres y grandes
  proyectos; acciones (contratar, asignar tareas, elegir consejero…).

## Verificación técnica

`tests/test_main_tab_sheets.py` (24 pruebas): apertura por pestaña, orden y
texto de los puestos con visir, cónyuge y pestaña del señor; Intro solo con
consejero; corte con rehén, prisión vacía y aviso de las acciones en masa con
la ventana real; conjuras con éxito, secreto, pausa y fase; anzuelos y secretos
anidados; decisiones lineales, plegado e Intro; detalle con botón disponible,
no disponible y paso siguiente, y aviso de «Decisión tomada» con la ventana ya
cerrada; resumen, hombres de armas, contratados y subpestañas de F3 sin Intro
propio; ventanas reales adaptadas, auditadas y analizadas; contratos del
manifiesto decodificados por la compañera; «1 año» y «Eres tú.».
`tests/test_sheet_engine.py` (16): registro de 0.3.5 y protección de la tecla
nativa según el foco. Suite completa: 458 pruebas aprobadas;
`tests/test-dev-install.ps1`: 25 pruebas de instalación aprobadas.
Compilación de referencia en `out/dev-builds/final-0.3.5` (misma sesión que
`final-0.3.4`); `hud.gui` pasa de 0,82 a 1,06 MB (1,24 MB antes del cálculo
único por pulso). En las cinco ventanas se conserva el bloqueo de teclas
durante los eventos de 0.3.4, combinado con la protección nueva en los botones
de la Prisión.
