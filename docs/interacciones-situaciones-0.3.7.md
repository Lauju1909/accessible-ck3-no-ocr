# Interacciones, matrimonio, Facciones y Situaciones — 0.3.7

Estado: **confirmado por el jugador** (runs 7cfbfa4b y 3a16f2cf con fallos corregidos; run 617bb9b5 sin fallos).
Segunda entrega de acciones, según
[evaluacion-acciones-2026-10-11.md](evaluacion-acciones-2026-10-11.md) (plan
«0.3.7»). Compilación de referencia en `out/dev-builds/final-0.3.7` (sesión
`00000000-0000-4000-8000-000000000034`).

## Decisiones del jugador (12 de octubre de 2026)

Vigentes de 0.3.6: Intro es de la hoja; lo que el juego confirma con Intro va con
Ctrl+Intro y el botón nativo cede Intro; fila de candidato con nombre, edad,
relación, opinión y el dato propio; lo que el juego aún puede pedir confirmar se
anuncia en curso («Enviando: …»); poca verbosidad.

Nuevas:

1. **Unirse y abandonar una facción con Intro** (se pueden deshacer); Presentar
   exigencias y crear una facción, con Ctrl+Intro.
2. **La respuesta de la interacción** es un elemento propio justo antes de
   «Enviar»; el motivo, con Mayús+V.
3. Orden: interacción y matrimonio primero, después F7 y Situaciones (todo en
   esta entrega).
4. **Situaciones: la lista y también la ventana de cada situación.**

## Teclas

| Tecla | Dónde | Qué hace |
|---|---|---|
| Intro | candidato de una interacción o del matrimonio | lo elige («Elegido: …»); la lista se oculta y el cursor vuelve al principio |
| Intro | personaje elegido («Cónyuge: Ylva. Intro: cambiar») | vuelve a la lista («Elige de nuevo») |
| Intro | opción de la interacción («Usar anzuelo, desactivada») | la alterna («Activada: …») o dice el motivo |
| Intro | Matrilineal, Gran boda | los alterna (Matrilineal filtra la lista) |
| Ctrl+Intro | cualquier elemento de la interacción o del matrimonio | envía («Enviando: …»); sin poder enviar, dice el motivo |
| Ctrl+1…3 | interacción | pestañas nativas de efectos (al aceptar, bajo veto, al rechazar); el cursor va a «Efectos: …» |
| Intro | facción | la despliega o pliega |
| Intro | «Líder: …», miembro de una facción, participante de una situación | ficha F1 |
| Intro | Unirse, Abandonar | se une o abandona («Te unes a …», «Abandonas …») |
| Ctrl+Intro | Presentar exigencias, facción para crear | exige o crea («Presentando exigencias», «Creando») |
| Intro | Añadir miembros | abre la ventana del juego (aún sin lectura) |
| Intro | grupo de Situaciones | lo pliega o despliega |
| Intro | situación | abre su ventana |
| Intro | lucha | abre su ventana («Ventana de la lucha: lectura pendiente») |
| Ctrl+2, Ctrl+3 | Situaciones | leyendas y epidemias (nativas, anunciadas: «lectura pendiente») |
| Intro | «Despedir a …» en F5 | abre la confirmación del juego (Ctrl+Intro acepta) |
| Intro | «Reclutar un puesto en la corte» en F5 | abre el detalle de la decisión |

## Interacción genérica

`tools/interaction_sheet.py` (AACB1), ventana
`character_interaction_confirmation_window` (514 de 558 interacciones, 87
pistas). Las piezas están en `tools/interaction_parts.py`, sobre el contexto
`CharacterInteractionConfirmationWindow`, y las comparte el matrimonio:

1. «Pedir alianza, a Bjorn» (y «de …» si no actúas tú). Mayús+V: descripción.
2. Personajes ya elegidos («Cónyuge: Ylva. Intro: cambiar»).
3. Indicación del juego y lista de candidatos (`character_list`).
4. Título, artefacto u hombres de armas elegidos: «Elegir otro: lectura
   pendiente». Detalles de una conjura: lectura pendiente.
5. Efectos: «Efectos: Al aceptar» (si hay pestañas; Mayús+V dice las teclas),
   «Sobre ti: …», «Sobre Bjorn: …», sobre el intermediario y los demás efectos.
6. Opciones (`GetOptionItems`; se saltan las ocultas).
7. Respuesta: «Aceptará, puntuación +12» (o «Aceptará» a la fuerza). Mayús+V: el
   motivo y lo que pasa si rechaza.
8. Coste.
9. «Pedir alianza: Ctrl+Intro» o «… No disponible: motivo».

Los dos botones nativos de enviar (`button_primary_big`, Intro y Alt+C) se
deshabilitan mientras haya una hoja o un evento con el foco; el Ctrl+Intro de la
hoja no se cede (lección del run 8311c665, comprobado en la ventana generada).

## Concertar matrimonio

`tools/marriage_sheet.py` (AACH1), ventana `marriage_interaction_window`:
la interacción; «Tu lado: Énna»; «Otro lado: Ylva» (Intro cambia cada uno);
mientras se elige, Matrilineal, Gran boda, la indicación y los candidatos
(«Ylva, 18 años, Tu prima, opinión +5, alianza posible»; Mayús+V: habilidades,
relación, fe, cultura y fuerza militar). Con la pareja elegida: «Matrimonio» o
«Compromiso» (Mayús+V: casa de los hijos, probabilidad de hijos,
consanguinidad), efectos, opciones, respuesta, coste y «Enviar propuesta:
Ctrl+Intro». El botón nativo está en el tipo `vbox_arrangement_interaction_send_offer`
de `interaction_templates.gui`: se cede allí (también en los concubinatos, que
usan el mismo tipo; sin hoja con el foco sigue igual).

## Cambios en el motor y el registro

1. **Latido como opción del motor** (`main_tab_sheet.beat`, `watch`,
   `adapt_beating`, `build(beating=True)`): las ventanas que el juego crea para
   cada uso. `game_dialog_sheet` lo usa con la misma salida. La interacción y el
   matrimonio usan el latido y además `_show`/`_hide`.
2. **Capa `dialog`** en el registro, encima de F1 y debajo del panel:
   confirmaciones del juego (antes las tapaba F1), interacción y matrimonio. Run
   2b0c6604: Intro sobre una pista abrió F1 y «Negociar alianza» a la vez.
3. **`SheetSpec.classes`**: clases centrales que la ventana puede activar
   (`IsCenterWindowOpen`, `IsInteractionConfirmationWindowOpen`). Mientras la
   interacción o el matrimonio están abiertos no cuentan en `NATIVE_BLOCKER`;
   otra interacción sin lectura (declarar guerra…) sigue cediendo.
   Run 7cfbfa4b: las dos activan `IsInteractionConfirmationWindowOpen` (I1),
   nunca `IsCenterWindowOpen`.
4. **`Sheet.jumps`**: si la ventana cambia de estado sin que la hoja se mueva
   (elegir un candidato oculta la lista; Ctrl+3 cambia los efectos), el ciclo de
   0,2 s lleva el cursor a un destino y lo lee.
5. **`NestedRows` sin hijos** (`children=None`): lista de un nivel con filas
   ocultas (opciones de la interacción, facciones para crear, regiones).
6. **`Variant`**: hijos de una lista anidada según su tipo (historia, situación,
   lucha), cada uno con su productor y su Intro: leer el nombre de un tipo que no
   es daría errores de script en cada pulso.
7. Inventario de `tools/dev-common.ps1`: `interaction_marriage.gui`,
   `window_situation.gui` y `window_tgp_natural_disaster.gui` (con migración del
   inventario de 0.3.6). El resto ya eran salidas de eventos.

## F7 Facciones

`tools/factions_sheet.py` (AACL1). Pestañas nativas Ctrl+1 «Contra ti» (tus
facciones enemigas y los vasallos que no pueden unirse) y Ctrl+2 «Contra tu
señor» (Mis facciones, Otras facciones, Facciones potenciales). Fila: «Facción de
independencia, poder 85 %, descontento 40 %» (o «en guerra», «peligrosa»);
Mayús+V: efecto y cuándo podrá enviar un ultimátum. Desplegada: «Líder: …»,
Unirse, Abandonar, Presentar exigencias, Añadir miembros, condados miembros y los
personajes miembros. **Por comprobar**: que el poder y el descontento sean
fracciones (formato nativo `|%0`) y no ya porcentajes.

## Situaciones

`tools/situations_sheet.py` (AACV1), tecla 0: grupos plegables (como F8), con
historias en curso (Mayús+V: descripción), situaciones («La Gran Estepa, fase
actual: Verano, participas») y luchas. La lista nativa separa «tuyas» y «otras»;
la hoja lee todas y dice «participas».

`tools/situation_sheet.py` (AACY1): **la misma hoja en cinco ventanas** (la
genérica, la Gran Estepa, la Iglesia cristiana, el ciclo dinástico y el desastre
natural), que tienen `Situation` en la raíz: nombre y fase actual, regiones si
hay varias, grupos de participantes de la región principal (Intro despliega; cada
personaje con la fila común) y «lectura pendiente» para lo propio de cada
ventana. Apertura por `_show`/`_hide`. Las luchas tienen otra ventana
(`window_struggle.gui`), aún sin lectura. El jugador (Inglaterra, con Khans of the
Steppe) puede abrir la Gran Estepa desde la lista.

## F5 Corte: arreglos pequeños

`tools/court_sheet.py`: «Despedir a …» bajo cada puesto ocupado (abre la
confirmación del juego, ya leída); al final de la pestaña Puestos, «Salarios
mensuales: …» y la decisión «Reclutar un puesto en la corte» (Intro abre su
detalle). Alt+1…3 de la Prisión con presos: sin cambios de código; su
confirmación, si el juego la pide, debería leerse (por comprobar).

## Prueba del jugador: run 617bb9b5 (sesión 540f2bfe)

**Sin fallos.** F6 desde Campaña, F7 desde F6 y desde F8: sin errores AACL1 ni
AACN1. Matrimonio: «Concertar matrimonio.» sin «a», elegir, opciones, respuesta y
«Enviando: Concertar matrimonio». reader.jsonl sin errores de protocolo, debug.log
sin `console.cpp:1245`, error.log solo con avisos del juego. No se repitió una
interacción abierta con F1 (la corrección de «Campaña» queda sin comprobar en el
juego).

## Prueba del jugador: run 3a16f2cf (sesión cfb958db)

**Sin errores de script**: error.log solo trae errores del propio juego (la
corrección del matrimonio funciona) y no hay `console.cpp:1245`. Funcionó: el
matrimonio (elegir y enviar con Ctrl+Intro, «Enviando: Concertar matrimonio»);
«Negociar alianza» enviada; F7; F6 con Anzuelos y secretos y Mayús+V; Situaciones
con «Mayor (1)», «Contiendas (1)»; F4: «Cambiar consejero», «Despedir: Ctrl+Intro»,
la confirmación leída y aceptada («Aceptado: Despedir consejero») y el canciller
vacante («Nombrar consejero»); la pista «Cargos en el consejo vacantes» abre F4. Ya
no aparece «La ficha de personaje no respondió».

Fallos y correcciones:
- **Error AACN1 al abrir F6 desde F7**, el mismo patrón que el AACL1 anterior: un
  único mensaje de lista vacía sin categoría antes del observador. No se reproduce
  en el simulador; los productores de las listas solo existen dentro de su
  categoría y el de lista vacía no comprobaba la suya: ahora sí.
- **«Concertar matrimonio, a.» seguía**: el destinatario no válido devuelve una
  marca de formato vacía, no una cadena vacía. Ahora se mira `IsValid`.
- **«Campaña.» entre la alianza enviada y el panel** (F1 y el panel debajo): durante
  un pulso ninguna hoja de debajo se veía abierta. Al soltar el foco con otra hoja
  aún abierta, el foco pasa a «native» (no se anuncia) y esa hoja lo toma.

Observado sin cambio: al elegir pareja no se oyó «Elegido: …» (sí el encabezado
con el otro lado, que lo confirma); F6 alternó Conjuras y Anzuelos en un segundo
(cambios de pestaña del juego, probablemente Ctrl+1 y Ctrl+2 seguidos; esas teclas
no quedan en el registro de teclado); la pestaña Títeres de F6 sigue como
«Lectura pendiente».

## Prueba del jugador: run 7cfbfa4b (sesión 9bbd7edc)

Funcionó: F7 (pestañas, vasallos que no pueden unirse, Intro a F1); **interacción
genérica** desde dos pistas: «Comenzar conjura» enviada con Ctrl+Intro (la conjura
aparece en F6) y «Negociar alianza» con respuesta «Aceptará, puntuación +71»,
desglose con Mayús+V y envío; **matrimonio** de Eadmund: Matrilineal y Gran boda
con Intro y Mayús+V, candidatos con «alianza posible», elegir, opciones (gran
boda, matrilineal, usar un anzuelo), respuesta y propuesta enviada con
Ctrl+Intro (Intro sobre «Enviar» no envió); despedir al médico desde F5 con la
confirmación leída y aceptada; Situaciones con la Gran Estepa y la Contienda
ibérica, Mayús+V, Ctrl+2 anunciado («Leyendas: lectura pendiente») y la ventana de
la Gran Estepa (tres regiones y «Gobernantes nómadas en la región, 19
personajes»). Sonda AACZ1: **la interacción y el matrimonio activan
`IsInteractionConfirmationWindowOpen` (I1)**, nunca C1; otra interacción sin
lectura (pacto de amante) también da I1 y el panel cede, como debe. Sin
`console.cpp:1245`.

Fallos y correcciones:
- **24 028 errores de script** en error.log (`marry_off_interaction:is_valid`,
  `has_usable_hook` con personaje nulo) mientras el matrimonio estaba abierto sin
  pareja elegida: el `enabled` de los receptores de Ctrl+Intro consultaba
  `CanSend` en cada fotograma. Ahora solo existen con la pareja elegida
  (`Sheet.confirm_ready`; sin ella, Ctrl+Intro dice «Elige antes con quién») y la
  lista de opciones tampoco existe sin pareja (`NestedRows.available`).
- **«La ficha de personaje no respondió»** dos veces: la pista abrió F1 y la
  interacción encima, que tapa la ficha. La compañera ya no avisa si lo que se lee
  es una hoja de la capa de diálogos (el manifiesto de cada hoja lleva su capa).
- **Error AACL1 al abrir F7 desde F8**: se conservó el cursor de una apertura
  anterior de F7 y se publicó sin categoría. Al tomar el foco desde otra hoja solo
  se conserva el cursor si la hoja seguía abierta debajo (identidad sin borrar).
- «Concertar matrimonio, a.» mientras se elige: el destinatario aún no tiene nombre;
  ya no se dice «a».
- «Enviando: Enviar propuesta» dice ahora «Enviando: Concertar matrimonio».
- Tras despedir, «Despedir a.» seguía enfocado sin titular: una acción de fila que
  deja de verse pasa sola a la siguiente (todas las hojas).
- Situaciones decía «Mayor (0)», «Contiendas (0)»: el título del juego cuenta solo
  aquellas en las que participas. Ahora, el nombre del grupo y su total.

Observado sin cambio: el título de la confirmación de despedir es «Confirmar
revocación de» (el texto del juego pierde el puesto también en la ventana nativa);
tras enviar una interacción abierta con F1, la ficha y el panel se turnaron una vez
(«Stigand… Pistas… Stigand»), sin repetirse; Retroceso en el matrimonio volvió a
la lista de candidatos (tecla del juego, la hoja lo leyó).

## Comprobar en la prueba física

- Sonda AACZ1 al abrir una interacción y el matrimonio: clases `C`/`I` y
  `interaction=1` / `marriage=1`; si la apertura no se marca, falla el latido.
- Interacción desde una pista («Puedes negociar una alianza»): se lee encima de
  F1; Ctrl+Intro envía; Intro no envía; Escape cierra y vuelve a F1 o al panel.
- Una interacción que pide elegir personaje (p. ej. desde la ficha de otro):
  elegir, cambiar, Ctrl+1/Ctrl+3 en los efectos.
- Matrimonio desde la pista «Tu hijo … puede casarse»: candidatos, elegir,
  Matrilineal, enviar.
- F7 en ambas pestañas; unirse a una facción si hay alguna.
- Tecla 0: grupos, historias; abrir la Gran Estepa y leer sus participantes.
- F5: despedir (confirmación), salarios, reclutar.
- `reader.jsonl` sin errores AACB1, AACH1, AACL1, AACV1, AACY1; `debug.log` sin
  `console.cpp:1245`; `error.log` sin errores del mod.

## Verificación técnica

`tests/test_interaction_sheets.py` (15 pruebas): interacción con elegir, efectos,
opciones, respuesta, coste y enviar; salto con Ctrl+3; cambiar el elegido; latido
y cesión de los dos botones en la ventana generada; matrimonio completo y cesión
del botón en la plantilla; F7 en las dos pestañas con líder, unirse, abandonar,
exigir y crear; Situaciones con historias, situaciones, luchas y plegado; la
ventana de una situación y la misma hoja en las cinco ventanas; auditoría,
manifiesto y limpieza de variables. `test_sheet_engine`: capa de diálogos sobre
F1 y clases propias. `test_main_tab_sheets`: despedir, salarios y reclutar en F5.
La salida de las hojas de 0.3.6 con el motor nuevo es idéntica (comparada con el
motor de 0.3.6); `hud.gui` pasa de 1,14 a 1,39 MB con seis hojas más. Suite completa:
498 pruebas aprobadas tras las correcciones de los runs 7cfbfa4b y 3a16f2cf; `tests/test-dev-install.ps1`: 25 pruebas de instalación aprobadas.
