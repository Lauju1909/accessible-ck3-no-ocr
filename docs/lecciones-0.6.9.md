# Lecciones del tutorial y consejos reactivos, 0.6.9

Pedido del jugador (23 de octubre de 2026, con tres capturas): implementar la lectura de los **consejos** (las alertas «?» de la barra superior) y de **la vista que abren**, respetando el orden de la imagen y los tooltips del juego (Mayús+V).

## Qué eran los consejos y qué fallaba

«Consejos reactivos» es el nombre del juego (`reactive_advice`) para las alertas «?» de la barra superior. Son acciones importantes de tipo `tutorial`; Intro sobre una abre una **lección** (`tutorial_window`, `window_tutorial.gui`): «Ritos, fes y religiones (1/5)», «Títeres»…

- **Las alertas se leían como clave sin resolver.** Run 6b4e6e37 (`reader.jsonl`): «Alertas, 3. action_reactive_advice_religion_rites_label». Estas acciones solo definen `<acción>`, `<acción>_desc` y `<acción>_click`; `GetLabel` devuelve la clave de la etiqueta que no existe. Corregido en la categoría Alertas de Pistas: [reactive_advice.py](../tools/reactive_advice.py) compara la etiqueta con las 64 acciones de tipo tutorial y resuelve `Localize('<acción>')` («Consejo: Títeres»); el resto de alertas no cambia. Mayús+V sigue dando el tooltip del juego (`GUIAlertItem.GetTooltip`: nombre, descripción y «Haz clic para saber más»). La prueba compara la lista con los archivos del juego. Sin resolver queda `action_reactive_advice_tutorial_war`, que no tiene localización en 1.20.0.3.
- **La lección no tenía hoja** (`window_tutorial.gui` figuraba sin cobertura en [ventanas-sin-accesibilidad](ventanas-sin-accesibilidad-2026-10-12.md)).

## Prueba del jugador (run 373ba781)

**Confirmado por el registro**: las alertas se leen como «Consejo: Ritos, fes y religiones»; Intro sobre un consejo enfoca la lección; lectura en orden (título, Leer más tarde, texto, «Para continuar: No cumple. Abrir la vista Rito (resaltada)», Omitir, Siguiente no disponible; la casilla se oye como «No cumple»); Escape cierra la hoja y devuelve el foco, y Escape sobre la X con Campaña dice «Lección guardada para leerla más tarde»; sin errores en `error.log`; el orden de las alertas coincide con la imagen. **Corregido tras la primera prueba**: Intro solo avisaba y esperaba Ctrl+Mayús+T; ahora Intro sobre una alerta marca `aac_lc_want` (caduca a los 3 s) y la lección que aparece toma el foco.

**Falta por comprobar**: Siguiente habilitado, Omitir con Ctrl+Intro, Atrás y Repetir, Mayús+V sobre Leer más tarde, Ctrl+Mayús+T, el aviso al cambiar de paso, la fila de tutorial completo o rápido, y el aviso al aparecer una lección que no viene de una alerta.

## Hoja de la lección (AACLC1, `tools/lesson_sheet.py`)

Decisión del jugador: la lección **no es modal** (sigue abierta mientras se juega y pide abrir otras ventanas), así que **avisa y se abre con un atajo**, sin tomar el foco.

- **Aviso**: al aparecer la lección o cambiar de paso, con **Campaña** con el foco (la misma condición que la tecla: el HUD no toma el foco desde Pistas), la hoja cerrada y el buzón libre: «Lección: título (1/5). Control Mayús T para leerla». Va por el buzón de avisos de Campaña de Pistas (`newalert`): sin cambios en la compañera. Cada paso se dice una vez; si otra hoja o Pistas tienen el foco, espera (Intro sobre una alerta abre la lección desde Pistas y el aviso sale al cerrar el panel).
- **Ctrl+Mayús+T** abre la hoja (solo con una lección a la vista y Campaña con el foco). **Escape** o la misma tecla devuelven el foco; la lección sigue abierta. Con la hoja abierta, un paso nuevo se relee desde el título.
- **Orden de la ventana** (de arriba abajo): «Lección: título (1/5)» → «Leer más tarde» (la X de la cabecera; solo si existe esa transición; Mayús+V da su tooltip, el único que muestra la ventana) → texto del paso → «Para continuar: instrucción» → fila de tutorial completo o rápido (si existe) → **Atrás**, **Repetir**, **Omitir lección**, **Siguiente**; cada botón solo si la transición existe (`HasTransition`), y «no disponible» si está deshabilitado.
- **Teclas**: Intro actúa sobre Leer más tarde, Atrás, Repetir y Siguiente (Siguiente deshabilitado dice «Aún no puedes continuar» y la instrucción pendiente). **Omitir lección va con Ctrl+Intro** (decisión del jugador; se dice «Lección omitida»).
- **Cesión**: el Siguiente nativo (Intro y Alt+C, heredados de `button_primary`) y la X (Escape) no actúan mientras otra hoja o un evento tienen el foco, para que no avancen ni cierren la lección de fondo. Con Campaña siguen como en el juego: Siguiente se oye por el cambio de paso y **Escape sobre la X** («Leer más tarde», la lección desaparece) se anuncia: el control nativo marca `aac_lc_later` antes de su onclick y el HUD dice «Lección guardada para leerla más tarde. Sigue entre las alertas» por el buzón de avisos de Campaña (la auditoría no permite anunciar la tecla con NativeKey porque la hoja también usa `close_window`).
- **Estructura**: la ventana es una instancia creada al cargar y visible solo con `Tutorial.ShouldBeVisible`; sus `_show`/`_hide` los define el tipo. Latido y tecla comprueban esa condición dentro de sus sentencias (lección de 0.4.1); un vigilante del HUD retira la petición cuando la lección deja de latir. Capa `dialog`, la última (las demás ganan si se abren encima).

## Sin lectura / pendiente

- Los **enlaces de conceptos** del texto (personajes, rito, fe…) no tienen función de datos: no se leen aparte.
- **Orden de las alertas**: la lista nativa usa `flipdirection = yes` y Pistas las recorre en el orden del modelo. Evidencia del run 6b4e6e37: el primero del modelo es un «?» (religión) y en la captura el único icono que no es «?» (el anillo) es el de la derecha, así que, si el anillo es la tercera alerta, el orden del modelo ya coincide con el de izquierda a derecha. Confirmado en la prueba del jugador.

## Verificación

**Comprobado técnicamente**: `tests/test_lesson_sheet.py` (17: lectura en orden, tooltip, botones ausentes, Siguiente, Omitir con Ctrl+Intro, Leer más tarde, paso nuevo, Escape, vigilante, aviso una vez por paso, aviso de Escape sobre la X, tecla solo con lección a la vista y foco libre, auditoría de atajos, lista de consejos contra los archivos del juego), `test_sheet_engine`, `test_suggestions_panel`, `test_notifications`, generación completa y `tests/test-dev-install.ps1`. La clase de ventana no activó `NATIVE_BLOCKER`; el foco, la lectura y el aviso de Escape están confirmados (arriba).
