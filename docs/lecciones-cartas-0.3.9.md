# Lecciones: la lectura de las cartas (letter_event) en 0.3.9

Cómo se detectó y corrigió el fallo por el que las cartas del juego tomaban el foco
y no se podían leer ni responder. Sirve de guía para fallos parecidos: una ventana
que el mod «ve» pero que no publica nada.

## El síntoma

Al proponer un matrimonio (Eadmund con Wærburg), unos 15–30 s después el juego
abre una carta de respuesta: `marriage_interaction.0010`, tipo `letter_event`,
firmada por el Earl Wulfstan de Herefordshire, con una sola opción («¡Excelente!»).

Lo que percibía el jugador:
- Silencio al aparecer la carta.
- Las flechas no leían nada.
- Intro no hacía nada.

Pasó igual en tres runs (387718d6 con 0.3.8, ddd54237 y 90dafe30 con 0.3.9). Al
principio se confundió con las «propuestas recibidas» de 0.3.9, pero era otra
ventana: un evento.

## Pasos del diagnóstico

### 1. Descartar lo evidente

- **Instalación.** En el primer intento seguía instalada la 0.3.8: el manifiesto
  instalado (`aac-manifest.json`) decía `0.3.8-experimental`. Primera comprobación
  siempre: qué versión está instalada en el perfil.
- **¿Ventana de propuesta?** La sonda de ventanas (AACZ1) nunca marcó `proposal=1`
  ni `marriage_proposal=1`. Las ventanas de propuesta no aparecieron.
- **¿Se colgó CK3?** `debug.log` dejaba de escribirse justo al abrirse la carta, y
  parecía un cuelgue. El proceso respondía y apenas usaba procesador: simplemente
  no había nada que enviar. Una captura de la ventana (`PrintWindow`, sin activarla)
  mostró la carta en pantalla y el juego en marcha.
- **`console_failure: Invalid arguments count`.** Llena el registro, pero es
  normal: lo provoca cada mensaje del mod, porque `help` protesta por los argumentos
  de más y aun así escribe la línea.

### 2. Localizar la capa que falla

Las tres capas del mod, en orden:

1. **Toma del foco.** Sí ocurría: llegó `AACW1 … campaign>event`.
2. **Publicación en el buzón.** No ocurría: nunca hubo un `AACE1` de la carta.
3. **Emisor único.** Funcionaba: solo reenviaba el último AACZ1, señal de que todos
   los buzones estaban vacíos.

Conclusión: el fallo estaba dentro de la ventana de la carta, entre la toma del
foco y la publicación. `error.log` no tenía nada del mod.

### 3. Hipótesis descartadas con datos

- **Texto que cambia** (la descripción usa `random_valid`): seis capturas seguidas
  del texto de la carta eran idénticas.
- **Funciones inexistentes** (`GetOpening`, `GetSigned`, `GetSignature`…): todas
  existen en el volcado de 1.20 (`runtime/api-1.20.0.3-research/logs/data_types`).
- **Transición** (`IsShowingTransition`): la sonda dio `t0`.

### 4. Sonda del evento (run 90dafe30)

Se añadió a AACZ1 el estado de la ventana de evento visible, calculado dentro de
ella: presencia, transición, huella, superficie y foco activo, más lo que sabe el
HUD (cursor, superficie, prioridad, buzón pendiente). Resultado durante toda la carta:

```
foco=event|evento=letter_event p1 t0 fp1 s1 a1 cursor=title … pendiente=0
```

Todo se cumplía y aun así nada se publicaba. Diferencia hallada con los eventos que
sí se leían: **la carta no tiene título** (el evento solo define `opening`, `desc`,
`sender` y `option`).

### 5. Traza dentro del publicador (run 15b7bdef)

Al publicador del título se le añadieron dos instrucciones:
- **Antes de publicar**, una que anotaba si se ejecutaba, si su condición se cumplía,
  si veía algo nuevo y si el título estaba vacío.
- **Después**, una que anotaba si el buzón se había llenado.

Resultado: solo aparecía la parte de después («buzon0 buzon0 …»). La de antes no
dejaba ningún rastro.

**Lección clave:** en la GUI de CK3, una instrucción `on_finish` cuya expresión no
se puede evaluar se salta en silencio, y las siguientes se siguen ejecutando. No
queda nada en `error.log`. Comparar qué instrucciones dejan rastro aísla la
expresión rota.

Lo común a las instrucciones fallidas era el estado desplegado de la publicación
(`PdxGuiFoldOut.IsUnfolded`, Alt+E). Ese contexto solo existe en el widget donde se
enlaza (`BindFoldOutContext`) y en sus descendientes.

## La causa

La plantilla nativa `Event_Window_Debug_EventTools` enlaza el contexto
`PdxGuiFoldOut` (Alt+E). En casi todas las ventanas de evento está en la **raíz**,
donde el mod inserta su lector:

| Ventana | Bloque con la plantilla |
|---|---|
| `character_event`, `duel_event`, `scheme_preparations_event`, `big_event_window`, `fullscreen_event`, actividades | la raíz |
| `letter_event` | `letter_content` (interior) |
| `anonymous_letter_event` | `letter_paper` (interior) |
| `court_event` | ninguno: la añade el mod (`foldout=True`) |

En las cartas, el lector quedaba fuera de ese contexto. Las condiciones que no
consultan el desplegable funcionaban: tomar el foco y la propia sonda. Pero cualquier
publicación (que incluye el estado desplegado en su firma) fallaba siempre.

Eso explica también lo de Intro: con el cursor en «título», Intro lo recogía el
receptor pasivo del mod (`aac_event_passive_enter`, que existe para que Intro no elija
una opción por accidente), y la opción nativa nunca lo recibía.

## La corrección

1. **El lector va donde está el desplegable** (`event_accessibility.reader_host`): si
   la raíz no enlaza `Event_Window_Debug_EventTools`, se busca el único bloque interior
   que lo hace; si no hay exactamente uno, la generación falla (no se adivina). Prueba:
   `test_events.test_reader_lives_where_the_native_foldout_context_is_bound`, que falla
   con el lector en la raíz.
2. **Eventos sin título** (run 671767af): ya se leía la carta, pero la fila de título
   vacía se rechazaba («AACE1: Fila de evento sin texto»). Ahora se dice «Carta»,
   «Carta anónima» o «Evento sin título» (`event_accessibility.title`). Prueba:
   `test_events.test_event_without_title_names_its_window`.

Run 779c8806: «Evento. Carta. Opciones no expandidas», la carta completa, la opción
con sus consecuencias, e Intro la elige y vuelve a Campaña.

## Reglas para el futuro

- **Contextos de widget, no globales.** Antes de usar `PdxGuiFoldOut`, `PdxGuiTabs`,
  `PdxGuiWidget`… en un widget añadido, comprobar que su antecesor enlaza ese
  contexto. Que una ventana parecida funcione no lo garantiza.
- **Silencio no es cuelgue.** Si `debug.log` se detiene, mirar el proceso (CPU,
  `Responding`) y la pantalla antes de suponer un cuelgue. El registro se detiene
  cuando el emisor no tiene nada que enviar.
- **Bisecar por capas:** toma del foco (AACW1), buzón (pendiente), emisor (AACZ1
  reenviado), compañera (`reader.jsonl`).
- **Las expresiones rotas no avisan.** Una instrucción `on_finish` que no se puede
  evaluar se salta sin error. Para encontrarla, intercalar instrucciones de traza
  antes y después.
- **Sondas temporales y baratas.** AACZ1 solo emite cuando cambia. Un valor que
  alterna en cada pulso (un latido, «vivo») la hace emitir sin parar: no incluirlo, y
  retirar la traza en cuanto cumpla su función.
- **Los textos del juego pueden faltar.** Título, apertura o descripción pueden estar
  vacíos según el evento: cada fila publicada necesita un texto de reserva.
- **Capturar sin interferir.** Con el jugador sin vista, una captura con `PrintWindow`
  de la ventana de CK3 (sin activarla ni pulsar nada) confirma qué hay en pantalla.
  Solo para diagnóstico.
