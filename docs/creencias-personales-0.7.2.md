# Creencias personales (Ctrl+Alt+R) — 0.7.2

Pedido del jugador (6 de noviembre de 2026, una captura): hacer accesible la vista de dogmas personales, en el orden de la imagen y con el
texto de la pantalla y de sus tooltips lo más fiel posible. Diseño previo en
[diseno-creencias-personales-2026-11-06.md](diseno-creencias-personales-2026-11-06.md). Decisiones del jugador: **elegir y rechazar un dogma
van con Ctrl+Intro**; **Escape en el modo cambio deja de seleccionar** (como el juego) y se anuncia «Selección cancelada».

Estado: **dos pruebas del jugador revisadas (runs 18e48e80 y 06b720bd); sin fallos pendientes.** Sin ver todavía: rechazar, la espera, la pestaña Doctrinas y la apertura desde la vista de fe.

## Cómo se abre

* **Ctrl+Alt+R** (nativo, `hud_personal_beliefs`), el botón del HUD o, nuevo, **Intro sobre «Realización espiritual» en la vista de fe**
  (`button_personal_beliefs` de `window_faith.gui:906`). La hoja toma el foco con los `_show`/`_hide` de `window_personal_beliefs`
  (`main_tab_sheet.adapt_dialog`), venga de donde venga. Escape cierra la ventana (nativo).
* Registro: `personal_beliefs` (`tools/personal_beliefs_sheet.py`, `AACPB1`, prefijo `aac_pb_`), capa `dialog`, justo antes de `faith`
  (se abre encima de la fe y gana el foco), `side='any'`, `classes=DECLARABLE` y `gui_mode=True` declarados desde el principio (lección de
  0.4.1): la sonda AACZ1 de la primera prueba dirá qué clase activa `Window_Size_MainTab`.

## Lectura (Re Pág/Av Pág entre categorías, Ctrl+Inicio/Ctrl+Fin a sus extremos)

| Categoría | Filas | Mayús+V | Intro / Ctrl+Intro |
|---|---|---|---|
| **Creencias personales** | «Sigues el Insularismo», «Parte de la fe calcedonia» | Tooltip del rito (nombre, «Rito de fe …» o «Rito principal de fe …», «Tu rito», divergencia, descripción, «Cabeza del rito: …» o «nadie»); de la fe, nombre y familia | — |
| **Tus dogmas personales** | «Casillas de dogmas personales (1/2)»; cada dogma adoptado: «Aislamiento pastoral. Realización espiritual +25. Popular. Diplomacia: -2…»; bajo él «Rechazar dogma personal. Control Intro: rechazar» y «Cambiar dogma personal. Intro: elegir otro» (o «No disponible» en la espera; en el modo cambio, «Dejar de seleccionar. Intro o Escape»); cada casilla libre: «Adoptar Dogma personal. Intro: ver dogmas» | Desglose de casillas; tooltip del dogma (nombre, glosario, «Dogma personal», «Popularidad dogmática: Popular (62)», descripción completa, «Efectos como dogma de rito: …», descripción); tooltips de rechazar («Cambio de realización espiritual: -25. Haz clic para rechazar …») y cambiar, con la fecha de la espera | Rechazar: **Ctrl+Intro** (Intro dice «Control Intro para rechazar»; en espera, la fecha). Cambiar y Adoptar: Intro (pasan a la pestaña Dogmas y abren la selección) |
| **Realización espiritual** | «Realización espiritual: 100», «Eres: En gracia», una fila por marca de la barra («65, En gracia, activo») | Descripción del concepto; nombre y efectos del nivel | — |
| **Dogmas** (pestaña) | «Ir a la pestaña Doctrinas: Intro o Control 2»; en el modo de selección, la cabecera («Elige un dogma personal que adoptar» o «… para sustituir el Aislamiento pastoral») y «Dejar de seleccionar»; «Ordenar por: Nombre»; «Orden: ascendente. Intro: cambiar»; grupos plegables («Dogmas conocidos (12)») y cada dogma con su estandarte y su descripción corta | Tooltip del dogma; en el modo de selección, con su pie («Haz clic para adoptar», «Ya practicas este dogma central» o el motivo del juego) | Grupo: plegar. Dogma en el modo de selección: **Ctrl+Intro** elige (Intro dice «Control Intro para adoptar»); fuera de él, Ctrl+Intro explica cómo empezar |
| **Doctrinas** (pestaña) | «Ir a la pestaña Dogmas: Intro o Control 1», «Doctrinas del Insularismo. Tu conocimiento religioso», categorías plegables (primero las principales y especiales, como la ventana) y «Matrimonio: Monogamia, Doctrina de rito» | Tooltip de la doctrina (nombre descriptivo, glosario, efectos y descripción) | Categoría: plegar |

* **Pestañas**: son pestañas del motor ligadas a `IsActiveTab`: Ctrl+1/Ctrl+2 nativos y la primera fila de cada pestaña las cambian, y la
  hoja anuncia la pestaña nueva («Pestaña Doctrinas»).
* **Saltos**: al entrar en el modo de selección el cursor va a su cabecera; al salir (elegido, cancelado o Escape) y al cambiar el
  recuento de casillas, a «Casillas de dogmas personales».
* **Escape en el modo cambio**: el botón de la casilla que se sustituye tiene `shortcut = close_window`; la hoja lo deja actuar y anuncia
  «Selección cancelada» (`NativeKey`). En el modo adoptar, Escape cierra la ventana, como el juego.

## Límites conocidos

* **Ordenar por**: `OnOrderBySelectionChanged` es el evento del desplegable, sin función de datos que elija una opción; la fila dice el
  criterio activo (espejo con `GetY_CVector2i(GetOrderBySelectedIndex)`, el método comprobado en Configuración) y no lo cambia.
* **Doctrinas**: por grupo solo se lee la doctrina del rito (`GetSelectedDoctrineItem`) con su estado; las demás doctrinas del grupo que
  muestra la ventana (conocidas o no) necesitan un tercer nivel que el motor no tiene.
* El estado del dogma en su tooltip («Conocido», `TenetType.GetTenetStatus`, un promote) no se lee: lo dice el título del grupo.
* El desglose de ganancia o pérdida antes de elegir usa funciones que no están en la versión instalada; lo da la confirmación del juego,
  si la hay (los textos `confirm_*_personal_tenet_*` los abre C++: **por comprobar** si es un `base_dialog` que lee la hoja `AACG1`).
* Los iconos `@tenet_popularity:N!` no se leen en la hoja (la popularidad se dice con palabras).

## Otros cambios

* Vista de fe: la fila de la realización espiritual decía «Cumplimiento espiritual»; ahora «Realización espiritual», como el juego, e Intro
  abre las creencias personales.

## Pruebas

`tests/test_personal_beliefs_sheet.py` (12): lectura en orden, tooltips, Ctrl+Intro para rechazar y elegir, rechazar sin leer el dogma nulo de la casilla que queda vacía, la espera, la barra, las
pestañas, el modo de selección y el modo cambio, la adaptación de la ventana real con la auditoría de atajos y el aviso de Escape, que cada
función de datos figure en la GUI, la localización o `data_binding` del juego, que `Localize` solo reciba claves sin funciones y el
registro. También `test_sheet_engine` (orden del registro), `test_war_sheets` (hojas con `gui_mode`; ya fallaba desde 0.6.18 y se corrige), `test_faith_culture_sheets` y las pruebas con generación completa
(`test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe`, `test_main_tab_sheets`, `test_events`,
`test_proposals_memories`).

## Qué mirar en la primera prueba

1. Sonda AACZ1 con la ventana abierta (clases y modo) y que la hoja toma el foco con Ctrl+Alt+R y desde la vista de fe.
2. Si al rechazar o elegir aparece una confirmación del juego (y si la lee `game_dialog`) o si el cambio se aplica en el acto.
3. Que «Ordenar por» dice el criterio que se ve y que las marcas de la barra coinciden con la imagen (−95…95).
4. `error.log` sin «Data error» ni errores de la hoja; ningún `console.cpp:1245`.

## Primera prueba (run 18e48e80, 6 de noviembre de 2026)

Abierta con Intro sobre la alerta «Puedes seleccionar un nuevo dogma personal» de Pistas. `error.log` sin errores de la hoja (solo errores de
guion del juego y dos «Data error» de `OPINION_REASON_HOUSE_RELATION` al abrir F1, ajenos a esta hoja); ningún `console.cpp:1245`.

**Confirmado**: lectura en el orden de la ventana («Sigues el Insularismo», «Parte de la fe calcedonia», «Casillas de dogmas personales
(1/2)», el dogma con «Realización espiritual +25. Neutral» y sus efectos, Rechazar, Cambiar y «Adoptar Dogma personal»); las siete marcas de
la barra con sus nombres (Condenado −95, Desamparado −65, Afligido −30, Penitente 0, Absuelto 30, Estable 65, En gracia 95) y sus efectos
con Mayús+V; «Ordenar por: Nombre» (el eje Y del índice es el correcto) y «Orden: ascendente»; «Dogmas conocidos (19)» y cada dogma; el
tooltip completo del dogma (la descripción del juego trae la ganancia al adoptar y «Efectos:»); el modo de selección (Intro en «Adoptar»
salta a «Elige un dogma personal que adoptar») y **Ctrl+Intro elige: el juego abre una confirmación (`base_dialog`) que lee la hoja de
confirmaciones** («Adoptar dogma personal», «Estás a punto de adoptar Peregrinaciones armadas…», «Adoptar: Ctrl+Intro»); aceptarla adoptó el
dogma (aviso «Realización espiritual cambiada… 75») y las casillas pasaron a 2/2. En el modo adoptar, Escape cerró la ventana y volvió a
Pistas, como estaba previsto.

**Fallo corregido** (`suggestions_panel.order_widget`): al aceptar la confirmación, **Pistas recuperó el foco durante nueve segundos**
(«Puedes seleccionar un nuevo dogma personal» con cada flecha) aunque las creencias seguían abiertas. El panel volvía encima al cerrarse
cualquier hoja; ahora solo al cerrarse una que se abrió con el panel encima (`aac_sg_<hoja>_over`). Prueba nueva en `test_suggestions_panel`
(falla con el código anterior).

**Mejoras**: Intro sobre un dogma fuera del modo de selección no decía nada; ahora explica cómo adoptar. En la barra, «activo» marcaba
todas las marcas del lado lleno (0, 30, 65 y 95 con 100 de realización); el nivel en que estás se dice además con «tu nivel».

**Sin ver**: rechazar, cambiar (modo cambio y su Escape), la espera, la pestaña Doctrinas y la apertura desde la vista de fe y con
Ctrl+Alt+R. La sonda AACZ1 no aparece en `reader.jsonl` de esta sesión (arrancada sin `-debug_mode`): la clase de ventana sigue sin comprobar, aunque la hoja tomó y devolvió el foco sin avisos de ventana nativa.

## Segunda prueba (run 06b720bd, 6 de noviembre de 2026)

`error.log` sin errores del mod (solo uno del juego en la escena de la corte); ningún `console.cpp:1245`.

**Confirmado**: **Ctrl+Alt+R** abre la ventana y la hoja toma el foco («Sigues el Insularismo»); las dos casillas ocupadas (2/2), cada una con
Rechazar y Cambiar; **Intro en «Cambiar dogma personal»** entra en el modo cambio («Dogmas. Elige un dogma personal para sustituir el
Peregrinaciones armadas») y los dogmas dicen «Control Intro: intercambiar»; **Ctrl+Intro** sobre Primitivismo natural abrió la confirmación
«Cambiar dogmas personales» (con el aviso de la espera), leída por la hoja de confirmaciones; **Escape la canceló y el foco volvió a las
creencias** («Casillas de dogmas personales (2/2)»), sin pasar por Pistas; la barra dice «95, En gracia, activo, tu nivel»; fuera del modo de
selección los dogmas ya no dicen «Control Intro». Escape cerró la ventana y volvió a Campaña.

**Detalle menor, sin corregir**: al pulsar Intro en «Cambiar dogma personal» se oye un instante «Dejar de seleccionar. Intro o Escape» (la
fila que sustituye a Cambiar en el modo cambio) antes de que el cursor salte a la cabecera de la selección.
