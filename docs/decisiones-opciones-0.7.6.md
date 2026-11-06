# Opciones de las decisiones (0.7.6)

## Pedido

Pedido del jugador (7 de noviembre de 2026, dos capturas con una peste cerca de Úlster): investigar las decisiones y hacer
accesibles, con prioridad, **Aislar capital** y **Entrar en aislamiento**. En la prueba anterior (reader.jsonl del 6 de
noviembre) el detalle de las dos solo decía «Esta decisión tiene opciones sin lectura todavía», y en toda la ventana
Intro pulsaba el botón del juego estuviera donde estuviera el cursor.

## Investigación

- `isolate_capital_decision` e `isolate_family_decision` (`common/decisions/06_ce1_decisions.txt`) tienen un `widget`
  con `gui = "decision_view_widget_option_list_generic"`, `controller = decision_option_list_controller`,
  `decision_to_second_step_button = "SELECT_ACTION"` y `show_from_start = yes`. Sus opciones son «Aislar capital» y
  «Fin del aislamiento de la capital» (o «Entrar en aislamiento», «Salir de la reclusión», «Buscar refugio»…), cada una
  con su `is_valid` (el tooltip dice por qué no está disponible).
- El flujo de la ventana (`window_decisions_detail.gui`): vista propia (el widget, `IsDefaultWidgetShown` falso) con la
  descripción, «Seleccionar una opción válida», la lista y «Elegir una acción» (`ToggleCustomWidgetState`); después la
  vista por defecto con los efectos de la opción elegida, el coste, «Atrás» (también `ToggleCustomWidgetState`) y el
  botón que toma la decisión (`Confirm`). Debajo, la casilla «Notificar cuando esta decisión esté disponible».
- El juego crea el widget dentro de `custom_widgets_container` con su propio contexto: `DecisionViewWidgetOptionList`
  (`GetEntries`, `OnSelect(Entry)`) y `Entry` (`GetName`, `IsEnabled`, `IsSelected`, `GetTooltip`) **solo existen dentro
  del archivo del widget**, no en la ventana. `DecisionDetailView` sí se ve desde el widget.
- Recuento en `common/decisions`: 67 decisiones usan `decision_option_list_controller` repartidas en 12 archivos de
  `gui/decision_view_widgets` (35 el genérico, 15 el de opciones con efectos, tributos, homenajes, peticiones, encargar
  artefacto, mandala, desenlace de FP3, dirección de la casa); 24 usan `select_scope_object` (personaje, condado, rito,
  precepto, lugar sagrado, artefacto) y 10 la orden sagrada.
- `button_primary` hereda `shortcut = confirm` (Intro): el botón «Elegir una acción» y el de confirmar recibían Intro
  con la hoja enfocada en cualquier fila.

## Decisión del jugador

**Intro elige la opción enfocada; Ctrl+Intro pulsa el botón de la ventana desde cualquier fila** («Elegir una acción»
o tomar la decisión), también en las decisiones sin opciones (antes Intro tomaba la decisión). Las 24 decisiones de
`select_scope_object` quedan para otra entrega.

## Implementación

`tools/decision_detail_sheet.py`:

- **Lista de opciones** `DecisionOptions` (subclase de `NestedRows` de un nivel): su presencia se evalúa en la raíz con
  el espejo (`OPTIONS`) y sus widgets (navegación, resolutores de marcas, productores, Intro y Mayús+V) se generan en
  cada archivo de `OPTION_WIDGETS` (11 archivos; `activity_debug` es de depuración y no se toca), al final de su raíz,
  como `settings_sheet` hace con los tipos de ajuste. Fila: nombre, «seleccionada» y «no disponible»; Mayús+V, el
  tooltip del juego; Intro, `OnSelect(Entry.Self)` como el botón (dice «Seleccionada: …», o «No disponible.» y el
  tooltip).
- **Espejo** `aac_dd_options_mirror` en cada widget: escribe `aac_dd_opts` (el título de la decisión), `aac_dd_optlabel`
  (el rótulo del widget localizado: «Seleccionar una opción válida», «Elegir opción»…) y `aac_dd_optview` (lo que el
  widget muestra además: la descripción o los efectos). Cada valor comprueba su condición dentro de la sentencia (el
  ciclo corre al crearse aunque no se vea). Comparar con el título evita que el widget de otra decisión deje la lista
  presente y el cursor en una marca sin resolver.
- **Filas de la hoja**, en el orden de la pantalla: título, descripción (vista por defecto o widget genérico), efectos
  (vista por defecto o widget con efectos), requisitos, rótulo, opciones, «sin lectura todavía» (otros widgets), coste,
  **Atrás** (Intro; vista por defecto con siguiente paso), el botón («Elegir una acción, Control Intro» o «Aislar capital,
  Control Intro»; si no se puede, «No disponible» y el tooltip) y **la casilla «Notificar cuando esta decisión esté
  disponible»** (Intro la marca o desmarca, `Decision.OnToggleImportantForPlayer` dentro de su `datacontext`).
- **Ctrl+Intro** (`Sheet.confirm`): siguiente paso en la vista propia; si no, `Confirm` con «Decisión tomada: …»; sin
  ninguno disponible, «No se puede tomar la decisión.» y el tooltip del botón.
- **Cedidos** (`ceded`): los tres controles nativos con `Confirm` o `ToggleCustomWidgetState` (siguiente paso, Atrás y el
  tipo `decision_confirm_button`) se deshabilitan mientras la hoja tiene el foco. Se retiran las `NativeKey` del detalle.
- **Salto** (`jumps`): al pasar a la vista por defecto el cursor va a los efectos (o requisitos, coste, botón) y los lee;
  al volver con Atrás, a la primera opción.
- Instalación: `tools/dev-common.ps1` gestiona los 11 widgets (`DecisionOptionFiles`, inventario
  `BeforeDecisionOptionFiles`); `build_mod.py` los copia sin adaptar en las generaciones sin hojas.

## Verificación

- **Comprobado técnicamente** (`test_main_tab_sheets.DecisionDetailTests`, 10 pruebas): recorrido de Aislar capital
  (opción no disponible con su motivo, elegir con Intro, Ctrl+Intro a los efectos, Atrás a la opción elegida y
  Ctrl+Intro que toma la decisión y se anuncia tras cerrar la ventana), widget con efectos, widget de otra decisión,
  casilla de notificar, controles nativos cedidos y widgets sin atajos nativos; `RealWindowTests` y las tres pruebas
  de versión del manifiesto. Instalación: el inventario previo (`BeforeDecisionOptionFiles`) coincide con el actual sin
  los widgets, y `dev-install` sobre el perfil del jugador (0.7.5) actualizó a 0.7.6.
- **`tests/test-dev-install.ps1` no pasa**: pasa el primer caso (instalar, actualizar y desinstalar) y se detiene en el
  de la sonda 0.3.8, así que el caso nuevo no llegó a correr. Es un fallo previo (desde 0.6.16): `window_diarchy.gui`
  está en el contrato de eventos desde 0.2.3, pero los casos de actualización antiguos lo retiran como `DiarchyFiles`;
  con el inventario de HEAD falla igual.
- **Probado en parte por el jugador** (sesión ea6554ef, 7 de noviembre de 2026): Aislar capital y Entrar en
  aislamiento abren desde F8 y leen el título, la descripción (emitida; no se oyó porque el jugador bajó dos veces en
  0,3 s), «Seleccionar una opción válida», las dos opciones con «no disponible», el motivo con Intro sobre una opción no
  disponible («Debes encontrarte dentro de tu capital», no ser comandante ni caballero), «Elegir una acción, Control
  Intro» y la casilla de notificar; Escape vuelve a F8 sin volcado. Sin errores del mod en error.log ni
  `console.cpp:1245`.
- **Falta probar**: elegir una opción disponible con Intro, Ctrl+Intro hasta los efectos, Atrás y tomar la decisión.
  Ninguna opción estaba disponible: **el personaje está fuera de su capital** (con su ejército en Northumbria) y la peste
  no ha entrado en su señorío. F8 dice disponibles las dos decisiones porque el juego las muestra en cuanto hay una peste
  en un condado vecino; la disponibilidad de cada opción solo se ve en el detalle (fiel al juego).

## Límites

- Las decisiones con `select_scope_object` (elegir personaje, condado, rito, precepto, lugar sagrado o artefacto), la
  orden sagrada y la selección de título siguen diciendo «Esta decisión tiene opciones sin lectura todavía».
- La compañera no dice «1 de 2» al entrar en la lista desde una fila suelta (su comportamiento general).
