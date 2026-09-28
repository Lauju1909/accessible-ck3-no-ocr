# Diagnóstico del despacho de teclado — 0.1.5 experimental

**Entrega posterior:** [0.1.6 preparada, sin instalar](cesion-atajos-0.1.6.md), cambia la cesión de los bloqueadores a `enabled` condicional. Este documento conserva la investigación y las pruebas de 0.1.5; las variantes generadas por las herramientas actuales parten de la nueva versión.

Preparado el 2026-09-29 sin instalar por parte del agente. **Revisión posterior: el perfil habitual ya ejecuta 0.1.5, sesión `e4398166-478a-460c-8736-4073c148ad77`.** No se anuncia corregido el cierre de la bienvenida.

## Prueba posterior del jugador: bloqueadores receptores identificados

El jugador completó el intento de cierre y aportó una captura con la bienvenida todavía abierta. El corte de la misma sesión hasta `2026-09-28T20:52:06Z` (29 de septiembre local) contiene 32 eventos de teclado, 15 instantáneas, 14 salidas Tolk aceptadas y 64 diagnósticos de 12 receptores. Sin errores de protocolo ni salidas Tolk rechazadas registrados. No se envió entrada desde el agente ni se modificó la instalación.

| Intento | Observación de Windows (`input_monotonic`) | Callback recibido | Resultado |
|---|---:|---|---|
| Intro en Nueva partida | 313834.750 | `main_new`: 0 → 1 | Aparece `tutorial/title`, generación 2. |
| Intro en Cerrar | 313840.546 | `bookmarks_confirm_guard`: 0 → 1; recepción 313841.156 | Contexto capturado en el callback: `tutorial_focus=close`, modal `true`, generación 2/revisión 4. `tutorial_close` permanece en 0. |
| Escape en el título | 313843.875 | `bookmarks_escape_guard`: 0 → 1; recepción 313844.031 | Contexto capturado en el callback: `tutorial_focus=title`, modal `true`, generación 2/revisión 7. `tutorial_close` permanece en 0. |

Las pulsaciones no tienen modificadores, repetición ni marca de inyección. Después de ambos intentos, las flechas siguen publicando lecturas del tutorial. El último diagnóstico del cierre sigue con contador 0 y `last_callback=null`; `ShouldShowTutorialPrompt` continúa en `true`. La captura concuerda con la ausencia de transición. Los tiempos de recepción incluyen transporte y no indican el instante exacto de ejecución del motor.

**Hallazgo comprobado:** los dos bloqueadores añadidos por el mod reciben los intentos que debían ceder al cierre. Para Intro, el contexto capturado dentro del callback confirma que Cerrar estaba seleccionado; ya no se depende solo de `last_snapshot`. Ambos bloqueadores terminan en `NOP`. La fuente instalada conserva las expresiones condicionales previstas para desasignarlos en esos estados.

**Pendiente de aislar:** por qué esa asignación condicional no cede en el motor —reevaluación, registro o prioridad— y si, al retirar la competencia, el botón nativo recibe la tecla. No dar por probado que borrar los bloqueadores baste. `GetRawShortcut`/`GetShortcut` siguen vacíos incluso en `main_new` y `tutorial_down`, cuyos callbacks funcionan; no sirven aún para resolver esa distinción.

El siguiente cambio debe centrarse en esa cesión de entrada y conservar el callback nativo, la protección de Empezar y un único cierre por pulsación. No hace falta repetir la sonda de cierre por animación. [Evidencia del intento y captura identificada por hash](evidencia/cierre-e4398166-0.1.5.json).

## Primera evidencia viva y límite de la evaluación

El usuario autorizó una evaluación con teclado y capturas sobre CK3 ya abierto. Computer Use falló al inicializarse tres veces, incluida una después de reiniciar su kernel: `trusted Node process exited unexpectedly; kernel reset, rerun your request`. No llegó a enumerar ventanas, enviar teclas ni tomar capturas. Se leyó la sesión existente sin reiniciarla ni modificar el mod instalado.

El corte conservado contiene cuatro eventos de teclado (Abajo y Arriba, pulsación y liberación), tres instantáneas (`Continuar → Nueva partida → Continuar`), dos salidas Tolk aceptadas y once registros AACD1 de cinco receptores del menú. `main_down` pasa de contador 0 a 1 y conserva el contexto previo a navegar: foco `continue`, generación 1 y revisión 1. No hay errores de protocolo registrados en este corte.

**Las consultas de atajo devuelven vacío incluso para `aac_key_down`, cuyo callback sí aparece.** El nombre del widget se recibe correctamente, pero `GetRawShortcut` y `GetShortcut` no permiten aún deducir qué atajo está registrado. No interpretar el vacío como ausencia de asignación ni como causa del fallo de cierre.

Entre la observación de Abajo y la recepción de Nueva partida transcurrieron 109 ms; el marcador del callback llegó a los 203 ms. Arriba y su instantánea de Continuar están separados por 63 ms. Son dos observaciones de extremo a extremo, no tiempos internos del motor ni una garantía general de latencia.

Esta sesión todavía no contiene Intro, Escape ni entrada al tutorial. La instrumentación tiene una primera comprobación viva en el menú; la evaluación interactiva del cierre, las capturas y la confirmación auditiva siguen pendientes. [Evidencia y hashes del manifiesto/GUI instalados](evidencia/revision-viva-e4398166-0.1.5.json).

La sesión real anterior `3057a619-3056-433a-aa15-1e1f1be0d054`, con 0.1.4, abrió Nueva partida con el primer Intro, pero no publicó salida del tutorial tras Intro sobre la última lectura Cerrar y dos Escape dentro del diálogo. El diagnóstico anterior observaba teclado de Windows y anuncios; faltaba observar los receptores dentro del motor.

## Cambios y alcance

- `tools/shortcut_diagnostics.py` instrumenta el botón original de Nueva partida, sus dos bloqueadores y Abajo como comparación; el botón original de Cerrar, Atrás, bloqueadores de Intro/Escape y Abajo del tutorial/fondo.
- Antes de cada cadena original de `onclick` se incrementa un contador y se conserva el contexto. El mensaje se prepara **antes de la acción nativa**, por si esta destruye el botón. No se ejecuta una acción nueva, no se envían teclas y no se llama al motor desde la compañera.
- Un hijo transparente dentro del control consulta `PdxGuiWidget.AccessParent.GetName`, `GetRawShortcut` y `GetShortcut`. Se conserva el contexto de esta consulta, que puede ser anterior al callback. Estas consultas siguen **sin validación viva**: una cadena devuelta no demuestra el conjunto completo de atajos registrados ni su receptor.
- Observadores independientes conservan estado de menú, modal y fondo. En los dos últimos leen `GameSetup.ShouldShowTutorialPrompt`; en el menú se registra `unknown`, sin consultar `GameSetup` fuera de su contexto.
- La variante normal `baseline` conserva atajos, condiciones y orden de las acciones originales. Empezar continúa sin Intro/Alt+C. El anuncio Cerrar sigue siendo un productor lógico: su `enabled` de AAC2 **no acredita** el estado real del botón.

## Transporte y límites

`AACD1` lleva sesión y receptor, contador de callbacks, saturación, contexto muestreado, nombre del widget, consultas de atajo, contexto de esas consultas y contexto del último callback. El contexto incluye generación/revisión, variables de foco/actividad y estado del modal. `window` representa `aac_window`, no una consulta universal de ventana efectiva; al regresar puede conservar un valor anterior.

Se mantiene un buzón persistente por receptor y por estado. Una ronda recorre los 13 buzones; se alternan anuncios y diagnóstico cuando compiten. El emisor de la superficie activa llama a `ExecuteConsoleCommand` mediante `on_finish` con duración explícita. Se mantienen el relleno de 8 KiB y `help help`. Los mensajes idénticos no se reenvían.

Los contadores no se reinician al cambiar de superficie y se saturan en 256 con indicador explícito. Si llegan varios callbacks antes de vaciar un buzón, se conserva el **recuento y el contexto del último**, no un historial ficticio de cada callback. El receptor marca `callbacks_coalesced`. Los estados conservan su última observación; no constituyen una traza exhaustiva de transiciones más rápidas que el muestreo. No hay marca de tiempo del motor validada: `monotonic` del JSONL es recepción y `input_monotonic` es observación de la tecla en Windows. No atribuirles simultaneidad ni causalidad exactas.

Los buzones sobreviven a la desaparición del control mientras siga vivo el sistema de variables y quede una superficie emisora activa. Terminar el proceso antes de vaciar el transporte puede dejar datos sin recibir. La ronda añade latencia: después de un intento conviene dejar unos segundos antes de terminar la sesión. Su latencia real aún no se ha medido con 0.1.5.

`companion/gui_diagnostics.py` valida sesión, receptor, campos, contadores y encuadre. Conserva delimitadores y expresiones sin convertirlos en voz. Los mensajes nunca pasan por `Focus` ni sustituyen el anuncio pendiente. Un contador que retrocede, una saturación o un mensaje mal formado produce error explícito. `shortcut_contains_expression` conserva la evidencia; una expresión de `GetRawShortcut` no se interpreta como fallo demostrado de esa API.

## Registro después de instalar

Se mantiene `aac-dev-logs/current/reader.jsonl` dentro del perfil resuelto por Windows:

- `key_input`: pulsación/liberación observada en primer plano, con `input_monotonic` y `last_snapshot` potencialmente atrasada.
- `gui_diagnostic_started`: protocolo, variante, receptores esperados y consultas sin validar.
- `gui_diagnostic`: `target`, `callback_count`, `callback_delta`, `counter_overflow`, `context`, `last_callback`, `widget_name`, `raw_shortcut`, `shortcut`, `shortcut_context` y estado de consulta. El callback no identifica por sí solo el dispositivo que lo provocó.
- `gui_diagnostic_error`: fallo del encuadre, identidad o recuento; no equivale a un error del juego.
- `gui_diagnostic_coverage`: al terminar, receptores observados y no observados. Incluye destinos no visitados y controles que podrían no haber publicado. Ausencia no demuestra que el control no exista ni que no recibiera una acción.
- `snapshot`: resultado accesible publicado, independiente de los marcadores anteriores.

Tras la instalación del usuario: entrar en Nueva partida, recorrer hasta Cerrar, intentar Intro, comprobar si siguen respondiendo las flechas y probar Escape por separado. El primer objetivo es comprobar que llegan los marcadores y contrastar las consultas con `main_new` y `tutorial_down`, cuyos atajos sí produjeron resultados en 0.1.4. Para acreditar cierre deben cambiar el estado del modal y aparecer el destino; aumentar un contador no basta.

## Variantes aisladas

`python -B tools/prepare_shortcut_probe.py VARIANTE` genera un UUID, payload en `out/shortcut-probes/` y perfil nuevo en `runtime/shortcut-probes/`. No arranca CK3, no modifica Documentos y no ejecuta acciones automáticas. Devuelve rutas; un arranque de investigación posterior debe usar ese `-userdir` y manifiesto con la compañera, conservando PID y registro. No usar `dev_start.bat` para variantes: reconstruye e instala la versión normal.

| Variante | Diferencia |
|---|---|
| `baseline` | Instrumentación con los atajos de 0.1.4. |
| `escape-no-guard` | Desasigna solo Escape del bloqueador añadido en Nueva partida. |
| `escape-static` | Respecto a `escape-no-guard`, asigna Escape fijo al cierre original. Intro permanece igual. |
| `root-escape` | Retira Escape del cierre y lo asigna al bloqueador de la raíz, que sigue siendo inerte (`NOP`). Debe registrar recepción, **no cerrar**. No es una solución accesible entregada. |

Se ejecutan por separado. El instalador rechaza variantes distintas de `baseline` antes de escribir el destino. La comparación de raíz no aísla todas las propiedades heredadas: un resultado distinto requiere investigar esa diferencia, no atribuirla automáticamente al anidamiento. Intro se aislará según la línea base; no se añade una asignación fija que cierre desde los párrafos.

## Comprobaciones y estado

Comandos ejecutados:

```powershell
python -B -m unittest discover -s tests -v
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
python -B tools/build_mod.py --output out/diagnostico-0.1.5
```

Pruebas de fragmentación UTF-8, mezcla AAC2/AACD1, identidad, saturación, coalescencia, conservación del buzón al desaparecer el botón, contexto del último callback, exclusividad/alternancia del emisor y conservación de acciones/atajos en `baseline`. El evaluador de expresiones de pruebas **no simula el despacho de atajos de CK3**. Las pruebas del instalador usan perfiles desechables dentro del proyecto, con migración desde 0.1.4, protección de un receptor ajeno y rechazo de variantes.

- **Investigado:** separación entre tecla, atajo, callback y transición; puntos de instrumentación.
- **Implementado:** productores AACD1, transporte serializado, receptor, preparación de variantes y migración de inventario.
- **Comprobado técnicamente:** pruebas de código/archivos contra la instalación local. [Evidencia](evidencia/diagnostico-despacho-0.1.5.json).
- **Comprobado posteriormente en el motor:** recepción de marcadores del menú y contador de Abajo en la sesión `e4398166` ya abierta por el usuario; dos movimientos publicaron cambios y Tolk aceptó sus anuncios.
- **Pendiente en el motor y con el jugador:** interpretación de getters, marcadores del tutorial, latencia general, ausencia de regresión del recorrido completo y causa del cierre. El agente no arrancó CK3 ni instaló 0.1.5 en el perfil habitual; el intento posterior de control interactivo falló antes de enviar entrada.
