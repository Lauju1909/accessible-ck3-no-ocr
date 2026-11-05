# Escape en las propuestas recibidas (0.7.1)

Pedido del jugador (6 de noviembre de 2026, run cc6994f8): al recibir una llamada a la guerra es muy fácil pulsar Escape
para volver a la campaña sin saber dónde se está, y Escape **rechaza** la llamada. Decisión del jugador: proteger las
cuatro ventanas de propuesta recibida, no solo la llamada a la guerra.

## Causa

Escape no es una tecla de la ventana: es la X de la cabecera (`header_pattern_interaction`, `button_close` de
`shared/buttons.gui`, `shortcut = "close_window"`). Su `onclick` es `CallAllyInteractionNotificationWindow.Close` en la
llamada a la guerra y `CharacterInteractionNotificationWindow.Close` en las otras tres (genérica, matrimonio, intervenir en
una guerra). En la llamada a la guerra cerrar cuenta como rechazar (lo comprobó el jugador). En las otras tres está **sin
comprobar** desde 0.3.9 («qué hace Escape (`Close`) en una propuesta sin responder»); se protegen igual.

## Comportamiento

- Mientras la propuesta espera respuesta, **Escape no cierra la ventana**: la hoja dice «Escape no cierra esta propuesta,
  para no rechazarla sin querer. Responde con Control Intro sobre Aceptar o Rechazar» (con los textos de respuesta del
  juego). El cursor no se mueve; Alt+V repite el elemento. Cada Escape repite el aviso.
- Responder sigue siendo Ctrl+Intro sobre Aceptar o Rechazar, como desde 0.3.9.
- Las propuestas que el juego acepta solas (**«Enterado»**, `IsAutoAcceptNotification`) no rechazan nada al cerrarse:
  Escape cierra como en el juego.
- La X nativa queda deshabilitada **tenga quien tenga el foco** mientras la propuesta espera respuesta y el mod está
  activo (partida de un jugador): el peligro es justo cuando el jugador no sabe dónde está. Con «Enterado» actúa salvo si
  otra hoja o un evento tienen el foco (`Sheet.native_guard`).
- Si la hoja de la propuesta no tiene el foco (otra hoja encima), Escape es de esa hoja; se espera que al cerrarla el
  foco vuelva a la propuesta, como hasta ahora (por comprobar). Sin ninguna hoja con el foco, nadie toma Escape en la
  ventana: la propuesta tampoco se cierra.

## Implementación

- `tools/proposal_parts.py`: `ProposalSheet` (las tres hojas de propuesta la usan). `extra_keys` añade el receptor
  `aac_<prefijo>escape` (`close_window`, `And(live, Not(IsAutoAcceptNotification))`) que deja el aviso en `<prefijo>said`;
  `cede_guard` da a la X la condición `And(Or(Not(ACTIVE), IsAutoAcceptNotification), native_guard)`.
- `tools/sheet_engine.py`: `Sheet.cede_guard(click)`, por defecto `ceded_guard()`; `announce_native` lo usa para cada
  control cedido.
- `proposal_sheet.py`, `marriage_proposal_sheet.py`, `call_ally_proposal_sheet.py`: la X se añade a los controles cedidos
  y a las marcas de cada ventana. Ceder la X es también lo que permite a la auditoría que la hoja use `close_window`.
- Precedentes de un Escape propio con el nativo deshabilitado: el nombre de un hijo en eventos (confirmado, sesión
  8a024325) y la edición del nombre al guardar partida.

## Además

- La carta de la propuesta se oía «…de los hijos de Lodbrok!. Firmado…»: la compañera quita el punto que sigue a «!» o
  «?» (`character_sheet_model.tidy_stops`, que sustituye a los usos de `DOUBLE_STOP` en las hojas).

## Prueba del jugador (run 91d64775, 6 de noviembre de 2026)

**Escape en la llamada a la guerra: funciona.** Escape dijo el aviso, la ventana siguió abierta y las flechas siguieron
leyendo la hoja (no se abrió el menú de pausa). Ctrl+Intro sobre Aceptar envió la respuesta y llegó «Te uniste a una
guerra». La carta ya se lee «…Lodbrok! Firmado…». Sin `console.cpp:1245`. Sin probar: F1 encima de la propuesta y una
propuesta con «Enterado».

Defectos encontrados en la vista de título («Puedes crear Ducado de Ulster» desde Pistas), corregidos en esta versión:

- «L; 50% de los condados de iure…»: el juego encadena dos formatos (`\x15V;L;`, `$PERCENTAGE|0%VL$` de
  `TITLE_VIEW_COUNTIES`) y el limpiador de las hojas (`character_sheet_model.FORMAT`) solo quitaba el primero. Es el
  mismo fallo que se corrigió en eventos en 0.6.23 (`collection_model`).
- «, cumplido» sin texto: el requisito de títulos de su nivel se leía siempre; el juego solo lo muestra mientras no se
  cumple (`Not(HasTitlesOfTier)`), y cumplido su texto viene vacío. Ahora sigue la visibilidad del juego.
- «Sucesión. Sin texto.» en un título sin crear: sin descripción de sucesión, la regla ya no se ofrece y la categoría vacía
  dice «Sin sucesión que mostrar».

**Confirmado en el run 9891f339** (mismo recorrido desde Pistas): «50% de los condados de iure: 2 (tienes 2), cumplido»,
sin el requisito vacío, y «Sucesión. Sin sucesión que mostrar». Sin `console.cpp:1245`; los errores de script de error.log
salen de archivos del juego que el mod no sustituye (complots, escena de la corte, ciclo dinástico).

**Pendiente (anterior a 0.7.1): falso aviso de Pistas al cerrar una vista lateral.** En el run 9891f339, al cerrar la
vista de título con Escape, Pistas dijo «Ventana del juego sin lectura todavía…» sin ventana nativa (AACZ1 con todas las
clases a 0); el jugador pulsó Escape, cerró Pistas y abrió el menú de pausa. En el run cc6994f8 el mismo recorrido volvió
bien. Causa probable: el `_hide` de la vista borra `aac_ti_open` al empezar el desvanecimiento (`main_tab_sheet.lifecycle`)
mientras `IsLeftWindowOpen` sigue verdadero hasta que acaba, y `NATIVE_BLOCKER` (`And(IsLeftWindowOpen, Not(left))`) es
verdadero durante ese instante. Arreglo propuesto: que la ventana izquierda solo cuente como nativa si persiste más que
la animación (un retardo de dos pulsos en el HUD); afecta a todas las hojas que ceden (`yields`).

Otros avisos del registro: iconos sin traducir (`court_physician_icon`, `war_icon`, `duchy_icon`, `titles_icon`,
`hostage`); dos errores de localización del propio juego (`CAN_CREATE_TITLE_PIETY_LEVEL`, `CREATE_TITLE_TOOLTIP_GAIN`)
y los de la escena de la corte al cargar.

## Pruebas

`tests/test_proposals_memories.py`: el aviso de Escape en la llamada a la guerra (dos veces, sin respuesta enviada), la
carta sin «!.», Escape sin receptor propio con «Enterado» y la X generada de las cuatro ventanas con su condición y el
receptor de la hoja.

## Por comprobar en el juego

1. Con una llamada a la guerra: Escape dice el aviso y la ventana sigue abierta (la llamada no se rechaza); Ctrl+Intro
   sobre Aceptar o Rechazar responde.
2. Que Escape no abra además el menú de pausa ni llegue a otra ventana.
3. Con F1 abierta encima de la propuesta: Escape cierra F1 y el foco vuelve a la propuesta.
4. Una propuesta con «Enterado»: Escape la cierra.
