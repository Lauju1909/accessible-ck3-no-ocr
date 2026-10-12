# 0.3.9: propuestas que te hace el juego y memorias

Estado: **implementado y comprobado técnicamente**; pendiente de instalar y de la
prueba física del jugador.

Inventario previo en docs/ventanas-sin-accesibilidad-2026-10-12.md (sección 2,
propuestas recibidas) e investigación de memorias en
docs/investigacion-memorias-2026-10-12.md.

## Decisiones del jugador (12 de octubre de 2026)

- **Alcance**: propuestas recibidas y memorias. Declarar guerra y Ver guerra u
  Ofrecer paz (Alt+W) pasan a 0.3.10.
- **Propuestas**: Aceptar, Rechazar, Enterado y Bloquear son **elementos de la
  lista**; **Ctrl+Intro** hace la acción del elemento enfocado (las respuestas son
  irreversibles). Los botones nativos ceden Intro. Al aparecer se anuncia **solo el
  título**; la carta es el primer elemento.
- **Memorias**: se abren desde un **elemento de F1** («Memorias: Intro para abrir»,
  categoría Identidad); **orden del juego** (Intro sobre «Orden» lo invierte); se
  ofrece **«Copiar al portapapeles»**; **sin filtro** por categoría.
- **Declarar guerra (0.3.10)**: las pestañas de efectos irán con Ctrl+1…3, como en
  la interacción de 0.3.7.
- **Pendientes de 0.3.8**: se corrige que la barra lateral empezara por su primer
  grupo al volver del menú. Flecha arriba desde el primer elemento de «Más…» sigue
  como estaba.

## Propuestas recibidas

Cuatro ventanas que el juego abre solo cuando otro personaje te envía una
interacción. Comparten el contexto `CharacterInteractionNotificationWindow`, así
que las piezas comunes están en `tools/proposal_parts.py`:

| Hoja | Protocolo | Ventanas | Propio |
|---|---|---|---|
| `proposal_sheet.py` | AACPR1 | `interaction_notification_window.gui` (alianza, regalo, invitación…) e `interaction_interfere_in_war_notification.gui` | — |
| `marriage_proposal_sheet.py` | AACPM1 | `interaction_marriage_notification_window.gui` | pareja y prestigio |
| `call_ally_proposal_sheet.py` | AACPG1 | `interaction_call_ally_notification_window.gui` | aliados y enemigos |

Orden de los elementos:

1. **Título** (`GetContextName`): «Propuesta de alianza». Es lo que se anuncia al
   aparecer.
2. **Carta** del remitente con la firma: «Texto de la carta. Atentamente, Ragnar».
   Mayús+V: su relación contigo.
3. Solo en matrimonio: «Matrimonio: Godwine y Ylva» (o «Compromiso»; Mayús+V: la
   casa de los hijos, la probabilidad de tener hijos y la consanguinidad) y el
   prestigio de cada lado («Godwine consigue: +50 de prestigio. Ylva consigue: +20
   de prestigio»; `MARRIAGE_PRESTIGE_DESC_OUR/THEIR` montados con sus funciones).
4. Solo en la llamada a la guerra: «Aliados: Svend» y cada uno de los demás aliados;
   «Enemigos: Guillermo» y los demás enemigos.
5. **Efectos**, si la interacción los muestra en la notificación
   (`ShowEffectsInNotification`): la pestaña, si la hay («Efectos: Si aceptas»;
   Ctrl+1…3 nativos, el cursor va a la pestaña), y los efectos sobre cada
   participante y sobre otros. Son las piezas de 0.3.7
   (`interaction_parts.effects`, ahora con la descripción de efectos como parámetro).
6. **Aceptar: Ctrl+Intro** y **Rechazar: Ctrl+Intro** (o «… No disponible»). Si la
   propuesta se acepta sola (`IsAutoAcceptNotification`), solo **Enterado:
   Ctrl+Intro**. En la llamada a la guerra, Mayús+V sobre Rechazar dice lo que pasa
   si rechazas (`GetRejectEffectDescription`), cuando el juego lo dice.
7. **Bloquear**, solo donde el juego lo ofrece (`CanPotentiallyBeBlocked`); si no se
   puede, Ctrl+Intro dice el motivo (`GetCanBeBlockedTooltip`).

Al responder se anuncia «Respuesta enviada: Aceptar» (o el texto del botón). Escape
es el cierre nativo de la ventana (`Close`); **qué hace el juego al cerrar una
propuesta sin responder no está comprobado**.

Apertura: latido en la raíz más la marca de sus `_show`/`_hide`
(`main_tab_sheet.adapt_beating`, como la interacción de 0.3.7), y el vigilante
borra la identidad al cerrarse (`watch(fresh=True)`). Capa de diálogos, **antes que
la interacción** en el registro: si una propuesta llega con una interacción abierta,
se lee primero. Las clases centro e interacción (C1 I1, run 12f7e8cf) no las
bloquean (`classes=CLASSES`). Botones cedidos: «Aceptar» y «Enterado» (los
`button_primary`, con Intro y Alt+C); cada ventana cede los que tiene.

## Memorias

`memories_sheet.py`, protocolo AACME1, ventana `window_memories.gui`
(`memories_window`, capa `top`, sin `_show`/`_hide` propios: latido, como el menú
de interacciones).

Se abre con Intro sobre el elemento nuevo de F1, **«Memorias: Intro para abrir»**,
al final de Identidad (Mayús+V: el tooltip del botón del juego). Llama a
`ToggleGameViewData('memories', CharacterWindow.GetCharacter.GetID)`, lo mismo que
el botón `open_memories` de la cabecera de F1. F1 gana el aviso `nativekey`.

1. «Memorias de Harold». Mayús+V: la fecha de nacimiento o de muerte.
2. Si ha muerto: la causa y la fecha.
3. «Orden: más antiguos primero. Intro: invertir» (`ToggleListOrder`). Al invertir
   se anuncia el orden nuevo y el cursor va al primer recuerdo.
4. «Copiar al portapapeles: Intro» (texto del juego) → «Memorias copiadas al
   portapapeles.» (`CopyMemoriesToClipboard`: cada recuerdo con su fecha). Solo con
   recuerdos.
5. Los recuerdos: «15 de septiembre de 1066: descripción» (primera persona, texto
   del juego). Mayús+V: el tipo y, si caduca, «Hasta el …».
6. Sin recuerdos: «Aún no ha pasado nada reseñable…» o, muerto, «Estos recuerdos se
   han perdido en el tiempo…».
7. «Fijar la ventana: Intro» o «Ventana fijada. Intro: dejar de fijar»
   (`TogglePinned`; Mayús+V: el tooltip del juego).

Escape cierra (nativo) y vuelve a F1.

Por comprobar en el juego: que `IsListOrderDescending` significa «más recientes
primero», la clase de ventana (la sonda AACZ1 la registra) y si la ventana sin fijar
cambia de personaje al abrir otra ficha.

## Barra lateral: volver del menú en el mismo elemento

Run 12f7e8cf: al volver del menú de interacciones (Escape), la barra empezaba otra
vez por su primer grupo. Causa en el motor (`sheet_engine`): la toma del foco
trataba como apertura nueva cualquier toma desde «native», y una hoja que soltaba
el foco borraba su identidad aunque su ventana siguiera abierta debajo. Bastaba con
que el foco pasara un pulso por «native», o que la barra lo soltara un pulso antes
de que el menú lo tomara.

Ahora:
- Solo Campaña o una identidad vacía hacen nueva la apertura (`claim_changes`).
- Al soltar el foco tapada (su ventana abierta y otra encima), la hoja conserva la
  identidad (`release_changes`).
- Cada pulso del HUD borra la identidad de una hoja cerrada que no tiene el foco
  (`Sheet.forget`). Así una ventana cerrada empieza de nuevo, como pedía el arreglo
  de AACL1 de 0.3.7.

Efecto general: cualquier hoja que cede ante una ventana del juego sin lectura (F1
con declarar guerra encima, por ejemplo) vuelve después **al elemento en que
estaba**, en vez de al principio.

## Instalación

Los cinco archivos son nuevos en el inventario (`$script:ProposalFiles` de
`tools/dev-common.ps1`); el instalador acepta el inventario de 0.3.8
(`$script:BeforeProposalFiles`) y la prueba de instalación lo comprueba. Sin hojas
(`details=False`), el generador copia esas ventanas sin adaptar.

`hud.gui` pasa de 1,58 a 2,03 MB: unos 45 KB por cada hoja nueva y el resto en la
condición de cesión ante ventanas nativas, que cada hoja repite y que crece con cada
diálogo registrado. Hay que vigilar si las hojas responden más despacio; una mejora
posible es calcularla una vez por pulso en una variable.

## Pruebas

Suite completa: 525 pruebas aprobadas; instalación: 27 aprobadas. Compilación de
referencia en `out/dev-builds/final-0.3.9`.

- `tests/test_proposals_memories.py`: las tres hojas de propuestas (título, carta,
  efectos con Ctrl+3, respuestas con Ctrl+Intro, Enterado, Bloquear no disponible,
  pareja y prestigio, bandos), memorias (orden con salto, copiar, recuerdos con
  Mayús+V, vacía, fijar), el elemento de F1, las ventanas generadas (latido y
  botones cedidos) y el registro.
- `tests/test_sheet_engine.py`: una hoja tapada que vuelve de «native» sigue en su
  elemento, y cerrada olvida su identidad (falla sin la corrección).
- `tests/test-dev-install.ps1`: actualizar desde el inventario de 0.3.8.

## Comprobar en la prueba física

- Esperar una propuesta del juego (alianza, matrimonio, llamada a la guerra): se
  anuncia el título; recorrer carta, efectos y respuestas; Ctrl+Intro sobre
  Rechazar o Aceptar; Intro no debe responder.
- Si aparece con F1 o una pestaña abierta: la propuesta toma el foco y, al
  responder, se vuelve a la hoja de debajo en su elemento.
- F1 → «Memorias: Intro para abrir» → recorrer; Intro sobre «Orden» (¿los más
  recientes primero tras invertir?), copiar al portapapeles y pegarlo en un editor;
  Escape vuelve a F1 en «Memorias».
- Ctrl+Mayús+Q → bajar a un grupo → Mayús+Intro sobre un personaje fijado →
  Escape: la barra sigue en ese personaje.
- `reader.jsonl` sin errores AACPR1/AACPM1/AACPG1/AACME1; `error.log` sin errores
  del mod; buscar `console.cpp:1245` en `debug.log`; la sonda AACZ1 con memorias y
  propuestas abiertas.

## Run ddd54237 (primera prueba de 0.3.9)

- **Memorias: funcionan**, también «Copiar al portapapeles» (el jugador pegó la copia:
  fecha y recuerdo, los más recientes primero).
- No apareció ninguna de las cuatro ventanas de propuesta (la sonda AACZ1 nunca las vio).
  La «respuesta a una propuesta» fue otra cosa: **la carta de aceptación de matrimonio**
  (`marriage_interaction.0010`, `letter_event`, firmada por el Earl Wulfstan, opción
  «¡Excelente!»), unos 15 s después de proponer el matrimonio de Eadmund. Lo mismo pasó
  en el run 387718d6 (todavía con 0.3.8).
- Fallo: la carta tomó el foco (AACW1 `campaign>event`) y **nunca publicó AACE1**, ni el
  título; el buzón del evento quedó vacío (el emisor solo reenvió AACZ1). Sin errores en
  `error.log`. CK3 no se colgó: dejó de escribir en `debug.log` porque no había nada que
  enviar. Capturas repetidas descartan que el texto (con `random_valid`) cambie.
- Causa sin identificar. Sospecha: una condición de publicación que la carta no cumple
  (`IsShowingTransition`, la huella de la carta o la superficie). Diagnóstico añadido: la
  sonda AACZ1 lleva ahora `|evento=<superficie> p? t? fp? s? a?` (presencia, transición,
  huella, superficie y foco activo de la ventana de evento visible) y el cursor, la
  superficie, la prioridad, `vivo` y si hay un mensaje de evento pendiente.

## Run 90dafe30 (sonda del evento)

La misma carta otra vez. AACZ1 durante toda la carta:
`foco=event|evento=letter_event p1 t0 fp1 s1 a1 cursor=title superficie=letter_event
prioridad=2 vivo=yes pendiente=0`. Presencia, sin transición, huella, superficie y foco
activo se cumplen y el cursor está en el título, pero el buzón del evento nunca se llena
y no hay AACE1 ni `console.cpp:1245`. Diferencia con los eventos leídos: **la carta no
tiene título** (`marriage_interaction.0010` solo define apertura, descripción, remitente
y opción). Sonda siguiente: el publicador del título anota en AACZ1 (`|titulo=`) si late,
si su condición se cumple, si ve algo nuevo, si la firma y el texto están vacíos y si el
buzón quedó lleno.

## Run 15b7bdef: causa encontrada y corregida

La traza del publicador del título mostró que las instrucciones posteriores a la
publicación se ejecutaban («buzón 0» en cada pulso) y las anteriores nunca: la expresión
que decide publicar fallaba en silencio. Esa expresión consulta el estado desplegado
(`PdxGuiFoldOut.IsUnfolded`), un contexto que crea la plantilla nativa
`Event_Window_Debug_EventTools` (Alt+E). En la ficha de personaje, el duelo, las
conjuras, los eventos grandes, los de pantalla completa y los de actividades, la
plantilla está en la raíz, donde va el lector; **en `letter_event` y
`anonymous_letter_event` está en un bloque interior** (`letter_content`,
`letter_paper`). Las cartas tomaban el foco y no publicaban nada; además, con el cursor
en el título, Intro caía en el receptor pasivo del mod (por eso «Intro no hizo nada»).

Corrección (`event_accessibility.reader_host`): el lector va al bloque que enlaza el
desplegable; los eventos de la corte siguen recibiendo la plantilla del mod. Prueba
`test_events.test_reader_lives_where_the_native_foldout_context_is_bound` (falla sin la
corrección). La traza del título se retira; la sonda AACZ1 conserva `|evento=…` sin
«vivo», que alternaba en cada pulso.

## Run 671767af: la carta se lee

Funcionan la carta (saludo, texto y firma), «¡Excelente!» con sus consecuencias (Alt+E y
Abajo) e Intro, que la eligió y volvió a Campaña. Fallo: la carta no tiene título y la fila
vacía se rechazaba («AACE1: Fila de evento sin texto», «No se pudo leer este elemento del
evento») al abrirla y al subir al título. Corrección (`event_accessibility.title`): sin
título se dice «Carta», «Carta anónima» o «Evento sin título»; prueba
`test_event_without_title_names_its_window`.

## Run 779c8806

Sin fallos: al abrirse la carta se oye «Evento. Carta. Opciones no expandidas». error.log solo
tiene errores del juego (interacciones de depuración, escena de la corte). Commit autorizado. Por
comprobar en una partida: las cuatro ventanas de propuesta, que aún no han aparecido.
