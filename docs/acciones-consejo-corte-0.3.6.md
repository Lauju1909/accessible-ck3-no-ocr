# Acciones del Consejo y de la Corte — 0.3.6

Estado: **confirmado por el jugador** (run de las 15:00, tras los fallos corregidos
de los runs dd93601f, 8311c665 y el siguiente). Primera entrega de acciones, según
[evaluacion-acciones-2026-10-11.md](evaluacion-acciones-2026-10-11.md). La
siguiente (0.3.7) traerá la ventana de interacción genérica, el matrimonio, F7
Facciones y Situaciones.

## Decisiones del jugador (11 de octubre de 2026)

1. y 2. **Intro es de la hoja** (desplegar, elegir candidato, elegir tarea). Lo
   irreversible que en el juego confirma un botón con Intro (nombrar, asignar,
   despedir) **pasa a Ctrl+Intro**; el botón nativo cede Intro mientras la hoja
   tiene el foco.
3. Dos entregas: 0.3.6 (motor, F4 y F5) y 0.3.7.
4. Las tareas del Consejo que se eligen en el mapa quedan para más adelante.
5. En las listas de candidatos, la fila dice nombre, edad, relación, opinión y
   el dato propio de la ventana (aptitud o habilidad del puesto); el resto con
   Mayús+V.
6. El «panel de situaciones» abarca la ventana Situaciones (tecla 0) y las
   Pistas: se evalúan los dos (0.3.7).

## Teclas

| Tecla | Dónde | Qué hace |
|---|---|---|
| Intro | puesto de tu consejo o de la corte | lo despliega o pliega («Desplegado/Plegado») |
| Intro | «Ficha de …» | abre la ficha F1 |
| Intro | «Nombrar consejero», «Cambiar consejero», «Nombrar», «Sustituir a …» | abre la lista de candidatos |
| Intro | tarea del consejo | la elige («Tarea elegida: …») |
| Intro | tarea de un puesto de la corte | la activa o desactiva («Activada: …») |
| Intro | automatización de un puesto | pasa a la siguiente opción del juego |
| Intro | candidato a consejero | abre su ficha F1 |
| Intro | candidato a un puesto de la corte | lo elige («Elegido: …») |
| Ctrl+Intro | candidato a consejero | Asignar, Reasignar o Intercambiar, como el botón de su fila |
| Ctrl+Intro | «Despedir» en Nombrar consejero | despide al consejero actual |
| Ctrl+Intro | cualquier elemento de Nombrar un puesto | nombra al elegido («Nombrado: …») |

Si la acción no está disponible se dice el motivo del juego (tooltip nativo).

## F4 Consejo: tu consejo

`tools/council_sheet.py`. Los puestos son los de 0.3.5, con el mismo texto y en
el mismo orden, pero la pestaña «Tu consejo» es ahora una lista de dos niveles
(`NestedRows`). Bajo cada puesto desplegado:

- «Ficha de Ragnar» (si hay consejero): Intro abre F1. En 0.3.5 era el Intro
  del propio puesto; sigue así en los consejos del señor.
- «Nombrar consejero» o «Cambiar consejero» («. No disponible» si el juego no
  deja): `GuiCouncilPosition.SelectCouncillor`, que abre la lista de
  candidatos. Solo aparece si el puesto admite elegir
  (`CanPotentiallySelectCouncillor`).
- Cada tarea posible (`GetPotentialCouncilTasks`, se saltan las ocultas):
  «Integrar título», «…, activa», «…, no disponible» o «…, se elige en el
  mapa». Intro llama a `SelectTaskType`. Las tareas de condado o de corte
  (`IsCountyTask`, `IsCourtTask`) abren la elección en el mapa
  (`potential_task_location_window`): Intro dice «Esta tarea se elige en el
  mapa; todavía no es accesible.» y no actúa. Mayús+V lee su efecto y, si no
  se puede elegir, el motivo.

La disposición nativa son puestos sueltos (`CouncilWindow.GetCouncillor('…')`),
no una lista. La hoja los recorre con `GetNullCharacterDataModel(21)` (el
mismo recurso que los huecos de galardones en la ventana de caballeros) y cada
fila toma su puesto con `CouncilWindow.GetCouncillor(<clave de la fila>)`, con
el argumento calculado. `CouncilWindow.GetCouncilPositions` existe, pero el
juego no lo usa en ninguna ventana y no se ha usado (lección del run 40fddfa9).
**Por comprobar en la prueba física:** que el argumento calculado funciona (si
no, la pestaña callaría).

El plegado se guarda por fila (`aac_cn_fold_N`), como F8.

## Nombrar consejero

`tools/council_choice_sheet.py`, ventana `potential_councillor_window`
(AACU1). Se abre desde F4 o desde una pista («Vasallos poderosos esperan un
cargo»):

1. «Nombrar: Canciller» (título).
2. «Consejero recientemente nombrado: Bjorn, …» (Intro: ficha).
3. «Despedir: Ctrl+Intro» o «Despedir. No disponible» (`FireCouncillor`;
   Mayús+V lee la consecuencia).
4. Si no se puede cambiar: el aviso del juego.
5. Candidatos: «Ragnar, 28 años, Tu cortesano, opinión +5, Diplomacia 12». La
   habilidad es la del puesto (`GetCouncilPositionSkillItem`), comparando su
   nombre con los de habilidad y concepto del juego. Mayús+V: las seis
   habilidades, la relación completa y qué hace Ctrl+Intro con él.

Ctrl+Intro sobre un candidato hace lo del botón visible de su fila nativa:
Intercambiar (`OnClick('swap_position')`), Reasignar o Asignar
(`OnClick('set_position')`) o reclutar al invitado (abre una interacción del
juego, aún sin lectura: la hoja avisa «Ventana del juego sin lectura»).

## F5 Corte: puestos

`tools/court_sheet.py`, pestaña Puestos (antes «Lectura pendiente»). La
ventana de la Corte trae los puestos con `CourtWindow.AccessCourtPositionWindow`
(contexto `CourtPositionsWindow`, como `vbox_court_positions`):

- Cada puesto: «Médico personal: Wulfmær, aptitud Buena, salario 0.12» o
  «Jefe de la caravana: vacante» («vacante, no disponible» si no cumples los
  requisitos). Mayús+V: descripción del puesto, o sus requisitos si está vacante.
- Desplegado: «Nombrar» (vacante; `CourtPositionType.OpenAppointWindow`),
  «Sustituir a Wulfmær» (ocupado; `CourtPosition.OpenReplaceWindow`), «Automatización
  si queda vacante: …» (Intro: `ToggleAutomationCmd`, que pasa a la siguiente
  opción; Alt+V repite la nueva) y cada tarea del puesto («Tratar heridas,
  inactiva»; Intro: `ToggleTaskCmd`; Mayús+V: descripción, efecto sobre el
  señor y coste al mes).
- Después, los puestos no disponibles («Anticuario, no disponible»; Mayús+V lee
  los requisitos).

Despedir abre una confirmación del juego aún sin lectura y queda para más
adelante, como el salario total y la decisión «Reclutar un puesto en la corte».

## Nombrar un puesto de la corte

`tools/court_appoint_sheet.py`, ventana `appoint_court_position_view` (AACX1).
Se abre desde F5 o desde una pista («No empleas a un Médico personal»):

1. «Nombrar: Médico personal, salario 0.12» (o «Sustituir: …»; Mayús+V lee la
   descripción).
2. Al sustituir: «Ya nombrado: Wulfmær, aptitud Buena».
3. Candidatos con su aptitud y «elegido». Intro elige (como el clic en la
   fila); si no se puede, dice el motivo del juego.
4. «Nombrar a Wulfmær: Ctrl+Intro», o el texto del juego si no hay nadie
   elegido.

Ctrl+Intro desde cualquier elemento ejecuta el botón «Nombrar»
(`AppointSelectedCourtier`); sin nadie elegido dice «Elige antes un personaje
con Intro». El botón nativo hereda Intro y Alt+C: mientras la hoja, otra hoja o
un evento tienen el foco, se deshabilita (`enabled`), así Intro elige y no
nombra.

## Cambios en el motor

1. **Aperturas lineales.** Cada hoja calcula su apertura en su pulso del HUD
   (`<prefijo>open_now`) y las demás leen esa variable (`campaign_sheets.open_now`).
   Antes cada hoja recalculaba la de todas las demás (cuadrático). Con dos hojas
   más, `hud.gui` crece 12 KB (1,069 → 1,081 MB) en vez de unos 55 KB. Las
   decisiones entre hojas pueden ir un pulso (0,15 s) por detrás; el cierre ya
   exigía dos pulsos.
2. **`Act`**: acción nativa de Intro o Ctrl+Intro con condición, motivo y
   anuncio (`said`, evaluado al pulsar y dicho por el aviso del HUD con
   `nativekey`). Sirve en `Scalar`, `Rows` y `NestedRows`.
3. **`RowAction`**: acciones fijas que aparecen como hijos de una fila
   desplegada, antes de los hijos del modelo (navegación con marcas `/aN`).
4. **Ctrl+Intro de la hoja** (`Sheet.confirm`) y **controles cedidos**
   (`Sheet.ceded`): el control nativo pierde su `enabled` con cualquier hoja o
   evento con el foco y la auditoría lo da por declarado.
5. `NestedRows` admite varios `datacontext` por fila y publica las filas sin
   numerar como datos (con `numbered=False` el ordinal de fila hacía fallar la
   compañera; no se usaba hasta ahora).
6. `tools/character_list.py`: fila y Mayús+V comunes de las listas de
   personajes del juego (la usarán matrimonio, aliados, agentes…).
7. `main_tab_sheet.lifecycle`/`adapt_dialog`: apertura de un diálogo por sus
   `_show`/`_hide` (el detalle de decisión pasa a usarlo, misma salida).
8. Registro: los dos diálogos van tras el detalle, delante de las pestañas
   principales, de lado `any`. La sonda AACZ1 los incluye.

## Instalación

`gui/window_council_potential_councillor.gui` se añade al inventario de
`tools/dev-common.ps1` (con migración del inventario de 0.3.5).
`window_court_position_appoint.gui` ya era una salida de eventos (bloqueo de
teclas durante los eventos), que se conserva.

## Prueba del jugador: run de las 15:00 (sesión 0ad14d42)

**Sin fallos.** Cambiar al jefe de espías: «Asignando: Earl Waltheof», la
confirmación se lee («Despedir consejero», su efecto, «Despedir: Ctrl+Intro»,
«Escape cancela»), Ctrl+Intro la acepta («Aceptado: Despedir consejero») y F4 vuelve
a «Cambiar consejero» con Waltheof ya nombrado; elegir tareas y la de mapa
anunciada. error.log solo con errores del juego (sin la avalancha de errores de
script); sin `console.cpp:1245` ni errores de la compañera. Único detalle: el
icono del puesto en la relación («Tu Médico personal») se calla ahora sin
registrarse como desconocido. Commit autorizado por el jugador.

## Prueba del jugador: run de las 23:30 (tras 8311c665)

Funcionó: **nombrar al médico personal** con Intro y Ctrl+Intro.

Fallo: **cambiar al jefe de espías (y al mariscal) sigue sin efecto.** Ctrl+Intro
sobre Wulfmær, Waltheof, Hereberht y sobre Morcar (intercambio) dijo «Asignado» o
«Intercambiado», pero el puesto siguió siendo de Morcar o de Eadwin. Tras cada
intento, el primer Escape no cerró la lista de candidatos: cerró otra ventana
que el mod no veía. La sonda AACZ1 no vio nunca `game_dialog=1` ni salió ningún
mensaje AACG1: la confirmación del despido (el puesto está ocupado por un vasallo
poderoso) se abrió, pero la marca de los `_show` del tipo `base_dialog` no se
fijó. Conclusión probable: el juego crea cada diálogo de nuevo y su `_show` no
llega a ejecutar la marca. **No comprobado**: que la ventana invisible fuera esa
confirmación.

Corrección: un latido dentro del diálogo (`aac_gd_beat`, arranca al crearse)
marca `aac_gd_open` y `aac_gd_seen`; un vigilante del HUD (`aac_gd_watch`, cada
0,15 s) da el diálogo por cerrado cuando deja de latir. Además la lista de
candidatos anuncia la acción en curso («Asignando: …», «Intercambiando: …»,
«Despidiendo: …») y no un resultado que el juego aún puede pedir confirmar.

**Comprobar**: tras Ctrl+Intro sobre un candidato para un puesto ocupado debe oírse
el diálogo («Despedir consejero…», «Despedir: Ctrl+Intro», «Escape cancela») y la
sonda AACZ1 debe decir `game_dialog=1`.

## Prueba del jugador: run 8311c665 (sesión 0a3e3939)

Funcionó: F4 recorre ya todos los puestos (Administrador, Mariscal, Jefe de
espías); la lista de candidatos del nombramiento se lee («Wulfmær, 28 años, Tu
Cortesano, opinión -3, aptitud Mala»); Intro elige («Elegido», «…, elegido»);
«salario 0.12 Oro al mes». Ctrl+Intro dijo «Asignado: Byrhtnoth» como jefe de
espías, pero el cambio no se hizo (ver más abajo). Sin errores de la compañera ni
`console.cpp:1245`.

Fallos y correcciones:
- **Ctrl+Intro no nombraba en el nombramiento de un puesto** (tres intentos sin
  respuesta). La cesión del botón nativo «Nombrar» buscaba los controles por su
  onclick, y el Ctrl+Intro de la hoja tiene el mismo: también quedaba
  deshabilitado mientras la hoja tenía el foco. Ahora solo se ceden controles
  nativos (los `aac_` se excluyen) y una prueba lo comprueba en la ventana
  generada, no solo en la hoja.
- **Asignar al jefe de espías no tuvo efecto**: Morcar es vasallo poderoso y el
  juego abrió su confirmación «Despedir consejero» (`basic_confirmation_popup`,
  sin clase de ventana en la sonda AACZ1). No se leía, la hoja de debajo
  conservaba el foco, el botón de aceptar del juego tomaba Intro y el Escape
  siguiente la canceló. Nueva hoja de **confirmaciones del juego**
  (`game_dialog_sheet.py`, AACG1) en el tipo `base_dialog` de
  `shared/dialogs.gui` (sirve para todas: confirmaciones, avisos y renombrar):
  título, descripción, «Despedir: Ctrl+Intro» o el motivo y «Escape cancela».
  Ctrl+Intro acepta (`GameDialog.Accept`); los botones nativos de aceptar ceden
  Intro. La apertura se observa con los `_show`/`_hide` del tipo (sus estados de
  `Animation_ShowHide_Standard`, escritos con la marca `aac_gd_open`). Va la
  primera de las pestañas principales (F1 sigue por encima).
- **Al volver de un diálogo o de F1, la hoja empezaba de nuevo** («Pestaña Puestos…
  Médico personal» tras cada nombramiento). Si el foco llega desde otra hoja se
  conservan identidad y cursor y se relee el elemento; desde Campaña es una
  apertura nueva (el panel de Pistas ya lo hacía desde 0.3.1).
- Intro sobre «Nombrar», «Sustituir» o «Cambiar consejero» releía la acción
  antes del anuncio del diálogo; las acciones que abren otra ventana ya no
  releen (`Act.reread`).

## Prueba del jugador: run dd93601f (sesión 19c8f100)

Funcionó: F4 se lee como en 0.3.5; Intro despliega el canciller vacante;
«Nombrar consejero» abre la lista («Nombrar: Canciller») con nombre, edad,
relación y opinión; Mayús+V lee las habilidades y qué hace Ctrl+Intro; Intro
abre la ficha F1 del candidato y Escape vuelve a la lista; **Ctrl+Intro asignó**
al canciller («Asignado: Earl Cadoc…») y F4 lo muestra con su tarea; las tareas
se recorren («Asuntos exteriores, activa», «Integrar título, no disponible, se
elige en el mapa»); F5 Puestos lee los 23 puestos, despliega con Nombrar,
automatización y tareas con Mayús+V; «Nombrar» abre el nombramiento; Intro
eligió candidatos («Elegido: …»). Sonda AACZ1: los dos diálogos no activan
ninguna clase de ventana propia (solo R1 de la pestaña de debajo); el lado
`any` es correcto. Sin `console.cpp:1245`.

Fallos y correcciones:
- **F4 solo llegaba hasta el canciller.** Los puestos eran un
  `GetNullCharacterDataModel(21)`, pero el modelo vacío del juego no da más de
  cinco elementos (índices 0 a 4: Reina, Príncipe-arzobispo y Canciller son los
  índices 1, 3 y 4; Mayordomo, el 5, ya no existía). Bajar desde el canciller repetía el
  canciller y, desplegado, la última tarea. Ahora los puestos van en grupos de
  cinco (`GROUPS`), una lista anidada por grupo.
- Con grupos enteros ocultos (kurultái, ministerios), bajar desde el último
  puesto visible decía «Ninguno»: la fila de origen era propia de cada lista.
  Ahora es común a las listas anidadas de la hoja (`nest_from`) y las marcas
  `/firstk` y `/lastk` la conservan al pasar de una lista a otra.
- **El nombramiento callaba los candidatos** (14 errores AACX1 «caracteres de
  control»): la aptitud llega como icono con parámetros
  (`\x16aptitude:4:inherit_color!Buena`) y la compañera no lo reconocía. Por eso
  el jugador eligió a ciegas y no pudo nombrar. La compañera acepta parámetros
  en los iconos y calla el de aptitud (le sigue su nombre).
- «salario 0.16 Oro. /mes» dice ahora «0.16 Oro al mes»; en las tareas de la
  corte, «Coste: …» (el texto del juego ya dice «al mes»), sin «Efecto sobre el
  señor: .» vacío ni «señor..».
- Tras Mayús+V, Intro sobre un puesto repetía el detalle en vez de
  «Desplegado» (también en F8 desde 0.3.5). Un puesto vacante disponible decía
  «Sin información adicional»: ahora lee su descripción y sus requisitos.
- error.log: miles de errores de script mientras el cursor estaba en un puesto
  sin consejero o en una tarea de la corte. El productor late cada 0,05 s y
  `Select_CString` no cortocircuita: el tooltip de Mayús+V se evaluaba siempre.
  Ahora el dato y su detalle tienen productores separados; el detalle solo con
  Mayús+V (todas las hojas).

Observado sin cambio: Intro sobre «Nombrar consejero» relee la acción antes de
«Nombrar: Canciller»; tras asignar, F4 vuelve al principio de la lista (como F8
al cerrar el detalle; pendiente de decidir); pasar de F4 a F1 con la tecla F1
dice «Campaña» entre ambas (el juego cierra F4 medio segundo antes de abrir F1).

## Comprobar en la prueba física

- F4, tu consejo: se lee igual que en 0.3.5; Intro despliega; Ficha; Cambiar
  consejero abre la lista y se oye «Nombrar: …»; elegir una tarea («Tarea
  elegida») y que el juego la cambia (Alt+V sobre el puesto, al plegar); una
  tarea de condado dice que se elige en el mapa.
- Nombrar consejero: candidatos con la habilidad del puesto; Ctrl+Intro asigna
  y la ventana se cierra; Escape vuelve a F4 sin «Campaña».
- F5, Puestos: lectura, Nombrar y Sustituir abren el nombramiento; activar una
  tarea; la automatización cambia.
- Nombrar un puesto: Intro elige sin nombrar; Ctrl+Intro nombra; desde la pista
  «No empleas a un Médico personal».
- Sonda AACZ1: clase de ventana de los dos diálogos (`council_choice=1`,
  `court_appoint=1`).
- `reader.jsonl` sin errores AACU1, AACX1, AACC1 ni AACK1; `debug.log` sin
  `console.cpp:1245`; `error.log` sin errores del mod.

## Verificación técnica

`tests/test_main_tab_sheets.py`: tu consejo desplegado (ficha, cambiar consejero,
tareas activa, oculta, elegida, no disponible y del mapa, y vuelta hacia arriba),
puesto vacío sin ficha y con el motivo, consejo del señor con Intro a F1; puestos
de la corte vacantes y ocupados (nombrar, sustituir, automatizar, tareas
válidas e inválidas, no disponibles); nombrar consejero (ficha, asignar,
intercambiar, despedir con Ctrl+Intro y su motivo, Intro sin efecto sobre
Despedir); nombrar un puesto (Intro elige, motivo de no elegible, Ctrl+Intro
sin elegido y con elegido) y el botón nativo cedido según el foco; ventanas
reales adaptadas, auditadas y en el inventario del instalador. Suite completa:
476 pruebas aprobadas tras las correcciones de los runs dd93601f y 8311c665;
`tests/test-dev-install.ps1`: 25 pruebas de instalación aprobadas. Tras ellas,
`window_council.gui` pasa de 0,64 a 1,13 MB (cinco listas de puestos y productores de
detalle separados) y `hud.gui` a 1,10 MB. Compilación de
referencia en `out/dev-builds/final-0.3.6` (sesión
`00000000-0000-4000-8000-000000000034`).
