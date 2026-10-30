# Corte real, primera entrega (0.6.23)

Diseño en [diseno-corte-real-2026-10-30.md](diseno-corte-real-2026-10-30.md). Esta entrega implementa los pasos 1 y 2 del orden de trabajo:
la sonda de modo y la hoja con encabezado, pestañas y Salón del Trono. Grandeza, Artefactos y Visuales dicen «Lectura pendiente».

## Hoja `royal_court` (`tools/royal_court_sheet.py`, `AACRK1`, `aac_rk_`)

- **Capa `maintab`, `side='any'`**, registrada *después* del detalle de decisión: «Celebrar corte» abre ese detalle y debe ganarle el foco.
- **`gui_mode=True` y `classes=DECLARABLE` desde el principio.** No consta que la escena 3D deje `IsDefaultGUIMode` activo (el riesgo del
  diseño): si lo cambia, `keep_meta_info` mantiene vivo el emisor; si no, no hace daño. La primera sesión del jugador responde las dos
  preguntas: `reader.jsonl` (¿habla la hoja dentro de la corte?) y la sonda AACZ1 (`modo=`, clases de ventana abiertas).
- **Apertura por `_show`/`_hide`** (`main_tab_sheet.adapt_dialog`). La salida se compone con `observe_parent` de eventos
  (`aac_court_window_active`): `generate_events` la aplica después sobre este archivo. Una prueba comprueba que ambas marcas conviven.
- Zona fija **Corte real** (la hoja se abre aquí): encabezado «3. Corte real de Alba. Nivel 3 de grandeza de la corte. Salón del Trono»
  (Mayús+V: efectos del nivel) y cuatro pestañas («Salón del Trono, activa, 2, Ctrl+1»; Artefactos con las nuevas; Grandeza «por debajo
  de lo esperado»; Visuales sin atajo). Intro activa la pestaña; Ctrl+1…3 siguen nativos. Mayús+V: los párrafos del tooltip de la pestaña.
- **Salón del Trono**: situaciones de corte («[tooltip], quedan N días»; Intro las abre si no hay un evento abierto, que ya lee
  `event_accessibility`), «Celebrar corte» (Intro abre el detalle de decisión; sin disponibilidad dice «No disponible» y el motivo) y, en
  la corte del señor, «Pedir audiencia» con el mismo orden de clics que el botón nativo (petición, detalle, `show_decision_step_two`).
- **Sin lectura**: modo foto, personajes de la escena (solo ratón) e inspiraciones (falta el reconocimiento de su tipo).
- No se añade Ctrl+4 para Visuales (pregunta abierta 1 del diseño).

## Pruebas

`tests/test_royal_court_sheet.py` (8): registro y capa, encabezado y pestañas, Intro en una pestaña, Trono con evento y decisión, evento
abierto, corte del señor, composición con eventos en la ventana generada y funciones de GUI que existen en el juego.

## Qué revisar tras la prueba del jugador

1. `reader.jsonl`: aparece la hoja `royal_court` al pulsar Mayús+F2 (si no, el modo cambió y la sonda dirá qué clase se activa).
2. `error.log` sin errores de localización (los tooltips de `CourtEventItem.GetTooltip` y las decisiones se leen con getters).
3. Intro en «Celebrar corte» → la hoja del detalle de decisión toma el foco y Escape vuelve a la corte.
4. Los eventos de corte siguen leyéndose (composición con `aac_court_window_active`).

## Primera prueba del jugador (30 de octubre de 2026, `reader.jsonl`)

**Confirmado**: la hoja habla dentro de la corte (el modo de interfaz no la detiene), apertura «3. Corte real de Alba. Nivel 3 de grandeza de la corte. Salón del Trono», Mayús+V del encabezado (efectos acumulados del nivel), Av/Re Pág, Ctrl+1…3 con su aviso, Intro sobre «Celebrar corte» abre el detalle de decisión (que se lee entero) y Escape vuelve; sin errores en `error.log`.

**Silencios**: las filas de pestaña **Salón del Trono** y **Artefactos** no se leyeron (sí Grandeza y Visuales), sin error en el registro. Causa: sus números de aviso usaban `LocalPlayerCourtEvents` y `LocalPlayerNewArtifacts` como globales; son datacontext de la ventana (`AccessLocalPlayerCachedData.AccessCourtEvents` y `.AccessNewArtifacts`) y la expresión se descartó en silencio. Corregido con `context` en esas dos filas. **Ctrl+4** (Elementos visuales) lo pulsó el jugador y no hacía nada: añadido (`tab_4`).

**Lo que muestra la pantalla y lo que se lee**: encabezado (nivel, nombre, subtítulo), cuatro pestañas, «Celebrar corte» y el botón de modo foto (ahora una fila con su tooltip, sin acción) se leen; la barra de recursos, la fecha y la X (Escape) son del juego. **No se lee**: los personajes de la sala (solo ratón; el modelo no da su lista) y las inspiraciones (no aparecen en la captura; falta su reconocimiento).

## Segunda prueba del jugador (30 de octubre de 2026, 16:22): el evento de corte no toma el foco

Con «Celebrar corte: Comienzo» abierto desde antes, Mayús+F2 abre la corte y habla la hoja; el evento no se enfoca. Intro sobre la situación dice «Ya hay un evento de corte abierto» y Escape vuelve a Campaña sin haberlo leído. La sonda del evento (`aac_event_diag`, en `debug.log`) da `court_event p1 … s0 … fcampaign` a las 16:23:29, antes de que la hoja tome el foco, y después `froyal_court`. Es decir, el evento estaba presente y su reclamo no corrió. El widget `aac_event_claim` depende de `trigger_on_create`, que se crea con la corte sin marcar, y de su `_show`, que en un hijo no se dispara (lección de 0.1.7). El latido del diagnóstico, con la misma visibilidad, sí corría, también al reabrir.

Esa prueba **no** llevaba un primer intento, un estado `trigger_when` en `aac_event_claim`: se escribió a las 16:16 y la instalación era de las 16:07. Se descarta sin haberlo probado, en favor de lo que la sonda sí demuestra.

**Corrección** (`event_accessibility.widgets`, solo `court_event`): el widget `aac_event_claim_tick_court_event` tiene la visibilidad del diagnóstico y un latido de 0,05 s. Reclama el foco mientras el evento de corte esté presente y el foco no sea `event` con superficie `court_event`. La condición no incluye la huella: si la huella guardada no coincidiera al releerla, se reclamaría en cada paso, lo que daría generación nueva y relectura sin fin. Los cambios de etapa siguen en `aac_event_claim`. Las hojas solo toman el foco de Campaña, así que la corte no se lo quita al evento. Al resolverse el evento, el foco vuelve a Campaña y la hoja de la corte lo retoma. Si el pulso de 0,15 s de la hoja gana la carrera, puede oírse «3. Corte real…» antes del evento.

Prueba: `test_events.EventGuiTests.test_open_court_event_claims_focus_from_the_court_sheet_once` (reclama desde `royal_court`, no repite con otra huella, no reclama sin la corte marcada). **Qué mirar en la siguiente prueba**: un `event_focus` con superficie `court_event` en `reader.jsonl`, y `s1` con `fevent` en la sonda. El bit `k` lo comparten todos los proveedores y no prueba nada.

## Tercera prueba del jugador (30 de octubre de 2026, 17:00): el evento se lee y elegir una opción cierra el juego

Al entrar en la corte, el evento toma el foco: «Evento. Celebrar corte: Comienzo» con la descripción y las dos opciones (`event_focus` con superficie `court_event`). Así se confirma el latido de reclamo. Intro en la primera opción cerró el juego a las 17:01:20 (`crashes/ck3_20261030_170120`, C0000005, lectura en la dirección 0, `ck3.exe+0x185b892`). Justo antes, `debug.log` registra `court_scene_manager … Event Id 1`: la escena de la corte cambia de evento.

**Volcado**: RSI apunta a `left_portrait`. En la pila están `aac_event_person_0` y `aac_event_person_noop`, los dos literales del despacho de `event_names.persons`, que se evalúa en cada paso de 0,05 s: `Select_CString(And(EventWindowData.HasPortraitCharacter('left_portrait'), …), 'aac_event_person_0', 'aac_event_person_noop')`. La lectura de la posición de retrato durante el cambio de escena desreferencia un nulo.

**Causa**: el evento de corte no tiene posiciones de retrato. La ventana nativa (`window_court_events.gui`) muestra a los implicados con `EventWindowData.GetInvolvedCharacters` y nunca llama a `HasPortraitCharacter`, `GetPortraitCharacter` ni `ShouldShowPortraitInfo`. El mod las aplicaba a todas las superficies.

**Corrección**: `Provider.portraits` es `False` para `court_event`. Esa superficie no lleva las filas de protagonistas (`persons`), y en la navegación (`FIRST_PERSON`, `BEFORE_OPTIONS`) se usa la descripción en su lugar. Prueba: `test_court_event_never_reads_portrait_slots`, en la que el evento de corte no contiene ninguna de esas funciones y las demás superficies las conservan. **Pendiente**: las filas de nombres editables (`event_window_widget_name_child.gui`, compartido) aún usan `BEFORE_WIDGETS`, aunque solo se instancian si el evento tiene un widget de nombre. Leer a los implicados del evento de corte (`GetInvolvedCharacters`) queda para otra entrega.

## Cuarta prueba del jugador (30 de octubre de 2026, 17:10, sesión 45aa58b1): opción elegida sin cierre

**Confirmado por el jugador y en `reader.jsonl`**: el evento de corte toma el foco al cargar. «Celebrar corte: Comienzo» se lee entero (título, descripción, opciones y consecuencias), e Intro en la primera opción ya no cierra el juego. El siguiente evento de corte («Tierras legítimas») toma el foco solo, con generación nueva. Al elegir el duelo, el evento de duelo lo toma. No hay carpeta nueva en `crashes`, ni `console.cpp:1245`. `error.log` solo tiene errores del propio juego en la escena de la corte (`court_scene/scene_cultures`, un personaje inválido).

**Fallo encontrado**: en el duelo, las tres opciones dieron «No se pudo leer este elemento del evento» (`AACE1: Descripción de colección con caracteres de control`). El tooltip lleva el formato `\x15BOL`, que no estaba en la lista de `collection_model._clean_description`. **Corrección**: `GAME_TEXT_FORMATS` añade los 88 formatos de `gui/preload/textformatting.gui` y de `jomini/basetextformatting.gui` que faltaban, solo cuando van tras U+0015. Un nombre desconocido se sigue rechazando, que es lo que exige la prueba existente. Prueba: `test_description_icons.test_any_game_text_format_after_u0015_is_removed`.

**Observaciones sin corregir**: la fila del retrato del jugador en el duelo dice solo «tú» (`GetShortUINameNoTooltip` del jugador). Al volver del menú Salir con Escape (08:14:22), el evento publicó su título en la generación de esa hoja y la compañera no lo dijo; Intro a las 08:14:33 salió de la partida, así que el diálogo seguía abierto. Parece que la compañera hizo lo correcto, pero queda por comprobar si Escape cierra el diálogo Salir.

## Quinta prueba del jugador (30 de octubre de 2026, 17:23, sesión 2fc5d921): el duelo

**Comprobado en `reader.jsonl`**: las tres opciones del duelo y sus consecuencias ya se leen (la corrección de `\x15BOL` funciona), y los tres asaltos encadenan el foco hasta «Combate individual: ¡Derrota!». La notificación del resultado se dice. No hay cierre ni `console.cpp:1245`.

**Dos fallos más en el texto, ya corregidos en `collection_model._clean_description`**:
- «Has recibido el rasgo **V;** Herido»: el juego encadena dos formatos (`\x15L;V; `) y se quitaba solo el primero. Ahora se aceptan `(?:[ELTFV];)+`.
- La segunda opción de la derrota se rechazaba entera por el icono `spiritual_fulfillment_loss_icon`, que no estaba en la tabla. Se añaden el de pérdida y el de ganancia (`spiritual_fulfillment_gain_icon`), que también aparece en la localización.

Ambos se prueban en `test_description_icons`.

**Sin corregir: «Salir de la partida» con un evento debajo.** Alt+F4 (08:27:35) y después Intro en el menú de pausa (08:27:51) abrieron la confirmación y la hoja anunció su primera fila. Las flechas no produjeron ningún mensaje, ni de la hoja ni del evento. Mientras tanto, el evento del duelo siguió publicando con la confirmación abierta (17:27:35 y 17:27:43, AACE1). AGENTS.md ya decía de 0.6.4: «Sin comprobar con una ficha o un evento debajo».

## Sexta prueba del jugador (30 de octubre de 2026, 17:38, sesión 65b4fee5)

**Comprobado en `reader.jsonl`**: en la derrota del duelo, «Has recibido el rasgo Herido» ya no lleva el «V;» suelto, y la segunda opción («Pierdes 12 de realización espiritual…») se lee. El evento de corte siguiente, «Un sitio en la corte», toma el foco solo. Con la corte cerrada, «Salir de la partida» responde a las flechas y Ctrl+Intro sale al escritorio. No hay cierre ni `console.cpp:1245`.

**Fallo corregido**: las opciones 1 y 2 de «Un sitio en la corte» se rechazaban («Nombrarás a … tu Arquitecto real» o «Jefe de cazadores») por el enlace `\x15TOOLTIP:COURT_POSITION_TYPE,<puesto>`. Se añade `COURT_POSITION_TYPE` a la lista de enlaces de `_clean_description`. Los tipos desconocidos se siguen rechazando, como exigen `test_lobby_text` y `test_geography_text`. Prueba en `test_description_icons`.

**Séptima prueba (17:51, sesión 91a14fd2)**: las opciones 1 y 2 seguían sin leerse. La comprobación anterior estaba mal hecha: partía cada mensaje en el primer salto de línea y validaba solo su principio. Más abajo, el tooltip lleva «Su aptitud es `aptitude:3:inherit_color!`media», un icono con parámetros que la regla de iconos no reconoce. Se retira el icono de aptitud con parámetros, porque el juego escribe el nivel justo después. Comprobado ahora con el mismo encuadre que el decodificador (`PREFIX` … `|AAC_END|`): todos los AACE1 de esta sesión y de los `debug.log` guardados en `crashes/` se decodifican sin error.


**Octava prueba (18:01, sesión 192156a9)**: «Un sitio en la corte» se lee entero («Su aptitud es media», «Nombrarás a … tu Arquitecto real»). También se leen «Unos derechos para ir a la guerra» y el encadenamiento hasta «Celebrar corte: Conclusión». La única opción de la conclusión se rechazaba por `legitimacy_icon`, que ahora se lee «Legitimidad» (`game_concept_legitimacy`). Con el encuadre del decodificador, los 35 AACE1 de la sesión se decodifican. **Riesgo abierto**: la localización española usa 516 iconos `@…!`, y 457 no están en `EVENT_ICONS`; cualquiera de ellos deja una fila entera sin leer.
