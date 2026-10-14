# 0.4.2: llamar a la guerra e intervenir en una guerra

Estado: **comprobado técnicamente**; instalada (runs 34c20461 y ef0bbca9) pero **sin probar en
partida**: lo pendiente está en «Sin probar en partida», al final.

Inventario en docs/ventanas-sin-accesibilidad-2026-10-12.md (sección 1, actualizado tras
0.4.1). Hasta ahora, «Llamar a la guerra», «Ofrecer unirse a la guerra» y las demás
interacciones de estas dos ventanas se anunciaban como «Ventana del juego sin lectura»,
también desde las alertas de Pistas que el juego da al empezar una guerra.

## Decisiones del jugador (14 de octubre de 2026)

1. Versión **0.4.2**, las dos ventanas juntas.
2. Al elegir una guerra **el cursor se queda** en ella (la lista no se oculta, a
   diferencia de los casus belli de declarar guerra).
3. Mayús+V sobre una guerra: **solo el tooltip del juego**.
4. Las clases de ventana y el modo de la interfaz de declarar guerra **se declaran desde
   el principio** (en 0.4.1 se perdieron dos pruebas, runs 81c11cf2 y 6c496b86, por la
   clase M y por el modo).

## Las dos ventanas

| | Llamar a la guerra | Intervenir en una guerra |
|---|---|---|
| Archivo y raíz | `interaction_call_ally.gui`, `call_ally_interaction_window` | `interaction_interfere_in_war.gui`, `interfere_in_war_interaction_window` |
| Contexto propio | `CallAllyInteractionWindow` | `InterfereInWarInteractionWindow` |
| Interacciones (6 y 6) | Llamar a la guerra, a seguidor, a miembro de la dinastía, a miembro de la casa, Pedir asistencia militar, `bargain_fealty_interaction` | Ofrecer unirse a la guerra, Proteger vasallo, Detener guerra de vasallos (dos), Ofrecer asistencia militar, Imponer tregua |
| Alertas de Pistas | llamar a un aliado, a un miembro de la dinastía, de la casa, a un tributario | la gran campaña (`join_war_interaction`) |
| Opciones | sí (`vbox_interaction_options`) | no las muestra (ninguna de sus seis interacciones tiene) |

Las dos tienen la raíz en `CharacterInteractionConfirmationWindow` y una lista de guerras
con el mismo tipo de elemento (`GetWar`, `IsSelected`, `IsEnabled`, `GetTooltip`,
`OnClick`; volcado de tipos de 1.20).

## Hoja (`tools/war_choice_sheet.py`, protocolo AACCW1)

**Una hoja para las dos ventanas**: un solo `SheetSpec` (`war_choice`, prefijo `aac_cw_`) y
una variante por ventana con las mismas claves y las expresiones de su contexto. Así la
hoja entra una vez en el HUD y no dos. `hud.gui` pasa de 2,68 a 2,81 MB (+135 KB): unos
54 KB son la hoja y unos 58 KB su apertura, repetida 1096 veces en la cesión ante ventanas
nativas de las demás hojas (la mejora pendiente desde 0.3.9: calcularla una vez por
pulso; con cada hoja nueva pesa más). Capa de diálogos, latido
y marca de `_show`/`_hide`, como la interacción genérica; va **antes que Ver guerra** en el
registro (desde sus participantes, el menú de interacciones abre estas ventanas encima).

Orden, el de la ventana:

1. La interacción y a quién («Llamar a la guerra, a Bjorn»; Mayús+V: la descripción).
2. La descripción: `GetCallAllyDescription` en llamar a la guerra. En intervenir,
   `INTERFERE_IN_WAR_DESCRIPTION` tiene el contexto Character del destinatario y fuera de
   él fallaría: se rehace («Selecciona una de las guerras de Bjorn»), como los avisos de fe
   de declarar guerra.
3. Las guerras: «Guerra por Viken», «…, elegida», «…, no disponible»; Mayús+V, el tooltip
   del juego. Intro hace el clic y **relee la guerra** (no se anuncia «Elegida», que daría
   por supuesto qué hace el clic sobre la ya elegida); en una guerra no disponible dice el
   motivo y no hace nada. Sin guerras, el texto del juego («Sin guerras para seleccionar»).
4. Los efectos, con Ctrl+1…3 nativos (la misma plantilla que la interacción genérica).
5. Las opciones, solo en llamar a la guerra (Intro alterna).
6. La respuesta («Aceptará, puntuación +12»; Mayús+V: el motivo y lo que pasa si rechaza).
7. «Llamar a la guerra: Ctrl+Intro» o «… No disponible: motivo» (`CanSendOffer` y
   `GetSendOfferTooltip`). Ctrl+Intro funciona desde cualquier elemento y se anuncia en
   curso («Enviando: …»), por si el juego pide confirmar. El botón nativo
   (`send_offer_button`) cede Intro mientras la hoja, otra hoja o un evento tienen el foco.

Escape cierra (nativo). La sonda AACZ1 dirá qué clases activa cada ventana y si salen del
modo normal de la interfaz; la hoja declara `ALL_CLASSES` y `gui_mode`, que no cambian nada
si no hacen falta.

## Reutilización

Lo nuevo es la lista de guerras (unas 20 líneas). El resto ya existía:

- `interaction_parts`: cabecera, efectos y su salto, opciones, respuesta y enviar.
  `send()` y `send_act()` aceptan ahora la condición y el motivo del botón nativo (antes
  fijaban `CanSend`).
- `main_tab_sheet.build_windows`: una hoja para varias ventanas con una variante por
  ventana (comprueba que tengan las mismas claves). Las propuestas de 0.3.9
  (`proposal_parts.build`) pasan a usarla.
- Latido, `_show`/`_hide`, auditoría de atajos y cesión del botón primario: motor.
- Compañera: sin código (la hoja sale del manifiesto).

## Instalador

Las dos ventanas no eran salidas de eventos (sí lo eran declarar guerra y Ver guerra):
paso nuevo de inventario `$script:WarChoiceFiles` en `tools/dev-common.ps1`, aceptado el
inventario anterior (`BeforeWarChoiceFiles`); sin hojas, `build_mod.py` las copia sin
adaptar. `tests/test-dev-install.ps1` prueba la actualización desde 0.4.1.

## Simulador

`'(bool)no'` es falso en la GUI del juego (lo usa el generador en muchos sitios), pero el
evaluador de las pruebas lo trataba como una cadena verdadera: la variante de intervenir
leía unas opciones que la ventana no muestra. `test_gui_diagnostics.literal` lo evalúa como
falso en el evaluador y en el simulador de hojas.

## Pruebas

`tests/test_war_choice_sheet.py`: el orden de lectura en las dos variantes, guerra no
disponible con su motivo, elegir (relee y el cursor se queda), enviar sin guerra y con
ella, sin guerras, el primer ciclo de creación sin mover el cursor (lección de 0.4.1), las
dos ventanas generadas (latido, marca, cesión de «Enviar», el `_show` nativo de intervenir
conservado), las mismas claves en las dos variantes, el manifiesto, las clases y el modo,
y el inventario del instalador.

Suite completa: 599 pruebas aprobadas; instalación: 28 aprobadas. Compilación de
referencia en `out/dev-builds/final-0.4.2`.

## Run 34c20461 (14 de octubre de 2026, sin modo depuración)

Aún sin guerra: las dos ventanas no llegaron a abrirse. Se probaron alianzas, consejo,
matrimonio, F1, vecinos y mensajes, sin fallos de lectura. Las tres alianzas formadas son con
vasallos (hijo, hermano, madre) y el juego no deja llamar a un vasallo como aliado: el menú dice
«Llamar a la guerra, no disponible» y Mayús+V el motivo. Para probar, hace falta un aliado que
no sea vasallo o la alerta de Pistas en guerra. Sin `console.cpp:1245`.

Dos fallos del motor (no de esta hoja, pero la afectan), corregidos:

1. **error.log inundado.** Mayús+V sobre «Llamar a la guerra» en el menú de interacciones dejó
   el detalle activo; su tooltip usa `I_CANNOT_CALL_A_VASSAL_AS_ALLY`, una clave del juego sin
   el personaje (`[CHARACTER…]`: el texto sale sin sujeto también en el juego) que da un error
   en cada evaluación. El productor del elemento enfocado latía cada 0,05 s y evaluaba su texto
   en cada pulso, aunque solo publica cuando cambia la firma (cursor, generación, detalle):
   23 440 líneas, unas 27 por segundo desde las 20:03:43 hasta cerrar el juego a las 20:17. Ahora
   el productor solo se ve con una publicación pendiente (`Sheet.producer`): publica y se oculta;
   un cambio de firma lo vuelve a mostrar y su `_show` reanuda el ciclo, como ya hacía al moverse
   el cursor. Afecta a todas las hojas y les quita trabajo en cada pulso.
2. **«Ventana del juego sin lectura todavía» sin ventana nueva.** A las 19:57:54, con «Negociar
   alianza» abierta, la sonda AACZ1 dio las mismas clases antes y después y el foco siguió en la
   interacción; Ctrl+Intro funcionó justo después. El latido de la ventana corre cada 0,06 s y el
   vigilante del HUD cada 0,16 s: con un fotograma atascado, un pulso sin latido borraba la
   apertura y, en ese pulso, la propia ventana contaba en la cesión ante ventanas nativas. El
   foco no se perdía (soltarlo exige dos pulsos), pero el aviso salía. `main_tab_sheet.watch`
   exige ahora dos pulsos seguidos sin latido (el primero deja `seen = 'miss'`); cerrar tarda un
   pulso más (0,15 s). Afecta a todas las hojas con latido.

«La ficha de personaje no respondió» (20:00:50): F1 y Escape pulsados con 16 ms de diferencia;
la ficha se abrió y se cerró antes de leerse. Sin cambio.

Pruebas nuevas en `tests/test_war_choice_sheet.py`: el detalle se evalúa una vez con el cursor
quieto (sin la corrección, 12 evaluaciones en cinco pulsos) y el vigilante (un latido perdido no
cierra, dos sí; la identidad de «fresh» se borra después). `hud.gui` +5,7 KB. Suite: 603
pruebas aprobadas; instalación: 28.

## Run ef0bbca9 (14 de octubre de 2026, sin modo depuración)

Instaladas las dos correcciones de 34c20461 (el `hud.gui` del perfil las lleva). Sesión corta
(22:19–22:28): matrimonio, F1 de otros gobernantes, vecinos, el menú de interacciones y la
barra lateral, sin fallos de lectura, sin `console.cpp:1245` y **sin avisos falsos de «Ventana
del juego sin lectura»**. Mayús+V sobre la respuesta del matrimonio leyó el desglose una vez y
error.log no recibió ninguna avalancha del detalle. Llamar a la guerra e intervenir siguen sin
abrirse: estando en guerra, el jugador no puede conseguir con facilidad un aliado que no sea
vasallo (el matrimonio con Gwynedd lo rechaza, «Tú estás en guerra: -50»).

Observado, sin corregir: en el menú principal error.log recibe unas 8 líneas por segundo de
`FRONTEND_CONTINUE_TT` (146 en 18 s; 19 en el run 34c20461). Es la misma familia del fallo del
detalle, pero en la capa del menú principal (no en el motor de hojas): algo evalúa el tooltip
de «Continuar» en cada pulso.

## Sin probar en partida

Comprobado técnicamente (pruebas con el simulador) pero no visto en una partida real, **por
falta de la situación en el juego**: el jugador no ha podido conseguir un aliado al que llamar
(sus aliados son vasallos y, en guerra, nadie acepta una alianza nueva). La confirmación queda
a la espera de una partida en que se dé.

- **Llamar a la guerra** (todo): que la ventana toma el foco desde el menú de interacciones y
  desde las alertas de Pistas (llamar a un aliado, a la dinastía, a la casa, a un tributario);
  el orden de lectura, la descripción, la lista de guerras, elegir con Intro (y qué hace el clic
  sobre la ya elegida, o si alguna llega elegida), el tooltip de una guerra disponible, las
  opciones, la respuesta y «Llamar a la guerra: Ctrl+Intro» (si el juego pide confirmación).
- **Intervenir en una guerra** (todo): lo mismo con «Ofrecer unirse a la guerra», proteger
  vasallo, detener una guerra de vasallos, asistencia militar o imponer tregua; la descripción
  rehecha («Selecciona una de las guerras de …») y que no se lee ninguna opción.
- **Clases de ventana y modo** de las dos ventanas en la sonda AACZ1 (se declararon
  `ALL_CLASSES` y `gui_mode` por precaución; quitar lo que no haga falta).
- error.log al abrirlas (descripción rehecha, efectos).
- **Corrección del vigilante** (dos pulsos sin latido): no se repitió el aviso falso en
  ef0bbca9, pero el fallo era ocasional; no se puede dar por confirmada hasta varias sesiones.
