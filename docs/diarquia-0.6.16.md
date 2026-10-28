# Reparto de poder / diarquía (diarchy_window) — 0.6.16

Pedido del jugador (28 de octubre de 2026): tras revisar la pestaña Sucesión de Mi señorío («si no hay bugs, implementa la vista de diarquía»). En 0.6.15 la fila de
diarquía del Resumen de F2 abría la ventana y avisaba «su ventana aún no tiene lectura»; ahora tiene hoja propia (`tools/diarchy_sheet.py`, protocolo `AACDC1`, foco
`diarchy`, prefijo `aac_dy_`, capa de diálogos) y F2 deja de avisar.

Estado: **probado por el jugador con un personaje sin diarquía activa (ver más abajo)**; implementado y comprobado técnicamente. `tests/test_diarchy_sheet.py` (14 pruebas, incluida la adaptación de la ventana real con la
auditoría de atajos), `test_realm_sheet`, `test_sheet_engine` (registro), `test_main_tab_sheets`, `test_events`, `test_notifications`, `test_suggestions_panel`, `test_title_sheet`
y las tres pruebas de versión con generación completa.

## Revisión previa: Sucesión (0.6.15)

Sesión 45e6fbef: sin errores del mod ni `console.cpp:1245`. Confirmado en el registro: «Preferida por Refinado, Cazador de gloria, Provinciano, Fervoroso, Minoritario y
Beligerante» (arreglado el punto antes de la «y» en la compañera: `collection_model._describe_icon`), el heredero con su retrato y tooltips, «Nombrar heredero. No disponible» con el
tooltip del juego, los títulos heredados con Intro y Escape de vuelta, y la apertura de la ventana de la diarquía desde F2. La primera versión de 0.6.15 no se había instalado completa
(el instalador se cortó por un `Select-Object -First 3` en la tubería): la compañera de esa sesión era la anterior.

## Cómo se abre y se cierra

Intro sobre la fila de diarquía del Resumen de F2 (`ToggleGameViewData('diarchy', …)`) o el botón de diarquía del juego. La ventana vive todo el juego y se muestra con
`DiarchyWindow.IsVisible`: la apertura de la hoja la marcan sus `_show`/`_hide` y un latido (`main_tab_sheet.adapt_beating`, `fresh`), y `valid = DiarchyWindow.IsVisible` evita que
ningún widget de la hoja evalúe la ventana mientras no se ve (se crea al cargar y puede no tener diarca). La sonda AACZ1 de la sesión del 28 de octubre no registró ninguna clase de
ventana ni cambio de modo con ella abierta: la hoja no declara clases ni `gui_mode`. Escape (nativo) cierra la ventana.

## Qué se lee (Re Pág/Av Pág cambian de categoría)

| Categoría | Filas | Mayús+V | Intro |
|---|---|---|---|
| **Diarquía** | «Reparto de poder. Compartiendo poder en la regencia» / «No compartiendo poder»; pestañas «Tu diarquía» y «Reparto de poder del señor» (solo si no eres independiente); «Mandatos» y cada mandato («Equilibrar, activo»); «Balanza de poder» y sus niveles («Nivel 2, nivel actual»); el texto de ayuda de la balanza; «Mover la balanza»; «Nombrar regente»; el diarca o presunto diarca con su retrato y habilidades; puntuación de sucesión, aptitud general y lealtad; «Señor/Diarca consigue …»; «Fin de regencia» y «Afianzar la regencia» | Descripción del mandato; la balanza: el cambio mensual; cada nivel: `GetPowerLevelTooltip`; el diarca: relación, opinión desglosada e iconos; los beneficios: avisos de reparto inactivo o diarca indispuesto; las interacciones: el tooltip del juego (y el motivo si no están disponibles) | Cambia de pestaña, elige un mandato (si `CanChangeMandate`), abre la interacción (mover la balanza, fin, afianzar), abre la ficha del diarca (cierra la ventana, como en la elección del título), despliega el desglose de puntuación, aptitud o lealtad, o abre la lista de candidatos |
| **Sucesión de regencia** | Cabecera, o «regencia no usa la sucesión de diarca», y cada sucesor con su retrato, puntuación y lealtad | Relación, opinión e iconos | Ficha (cierra la ventana) |
| **Candidatos a regente** (solo con la lista abierta) | «Volver al reparto de poder», el número de candidatos y cada uno con edad, relación, aptitud, lealtad y puntuación | Beneficios para el señor y a quién se nombra | Ficha; **Ctrl+Intro nombra** (el juego pide una confirmación que lee la hoja de diálogos) |

Abrir la lista de candidatos (la fila «Nombrar regente») y volver (el botón nativo o la fila «Volver») mueven el cursor entre categorías con `jumps` de la hoja. En el periodo de espera
(`IsDesignateDiarchOnCooldown`) las filas dicen «No se puede nombrar a uno nuevo hasta que …».

## Mecanismo y decisiones

- **El botón primario nativo «Fin de …» hereda Intro** (`shared/buttons.gui`): la hoja lo cede (`Sheet.ceded`) mientras tiene el foco y lo hace ella con Intro sobre su fila, que abre la
  interacción del juego (como el contrato de F2). Lo comprueba la auditoría de atajos en `test_adapts_the_real_window_and_cedes_the_native_end_button`.
- **Intro, no Ctrl+Intro**, en «Fin de regencia», «Afianzar la regencia» y «Mover la balanza»: abren la ventana de interacción del juego, que es quien pide la confirmación. Ctrl+Intro
  queda para nombrar a un candidato (`DesignateDiarch` actúa al instante en la ventana nativa; el juego añade una confirmación).
- Los desgloses (puntuación, aptitud y lealtad) son los `ValueBreakdown` de `GetDiarchySuccessionTooltip`, `GetDiarchAptitudeTooltip` y `GetDiarchyLoyaltyTooltip` (`breakdown_parts`),
  desplegados con Intro como en Ingresos.
- Pestañas: sus atajos nativos (`tab_1` y `tab_2`) siguen actuando; la hoja anuncia el cambio porque la identidad de la hoja (el dueño de la diarquía) cambia con la pestaña.
- Prefijo `aac_dy_` (`aac_dc_` ya era de las decisiones).
- Instalador: `gui/window_diarchy.gui` entra en el inventario (`dev-common.ps1`, `DiarchyFiles`) y en las pruebas de actualización de `tests/test-dev-install.ps1`.

## Prueba del jugador (28 de octubre de 2026, sesión 98f9a67a)

`error.log` sin errores del mod ni `console.cpp:1245` (solo `FRONTEND_CONTINUE_TT` del juego). **Confirmado por el registro**: la apertura desde F2 («Reparto de poder. No compartiendo poder»), los tres mandatos
con su descripción en Mayús+V, la balanza y sus cuatro niveles con el tooltip del juego, la fila «Nombrar Regente», la lista de cuatro candidatos con aptitud, lealtad y puntuación, **Ctrl+Intro sobre un
candidato** («Nombrando a …» y la confirmación del juego leída por la hoja de diálogos con su efecto y fecha, cancelada con Escape), Escape desde la lista (cierra la ventana y vuelve a F2), el diarca con su
retrato, los desgloses de puntuación, aptitud y lealtad desplegados y recorridos, el aviso de reparto inactivo en los beneficios y la sucesión de regencia con sus cuatro sucesores.

**Corregido tras la prueba** (sin repetir): (1) el diarca decía «heredero jugable» dos veces (la relación y el icono del retrato); se omite el icono. (2) Decía seis habilidades, con Destreza, y la ventana muestra cinco.
(3) El detalle de los beneficios empezaba con un punto. (4) El tooltip de la fila «Mover la balanza» no se ejerció (sin interacción en este personaje).

**Sin ver todavía**: Intro sobre un mandato, las pestañas (el jugador es independiente), «Mover la balanza», «Fin de regencia», «Afianzar la regencia» y nombrar de verdad (se canceló la confirmación). Con una regencia
real, comprobar además que Escape devuelve el foco a F2 y que «Volver» (la fila y la tecla Retroceso nativa) regresa a la primera categoría.

## Sin lectura / pendiente

- Filtros y ordenación de la lista de candidatos (`window_character_filter`, ventana aparte), y los desgloses de lealtad y puntuación de cada sucesor y candidato (su tooltip por elemento).
- La lealtad dice la etiqueta del juego (`GetDiarchLoyaltyLabel`, p. ej. «desinteresado»); si trae iconos o marcas sin nombre se verá en el primer registro.
- Con una diarquía activa (propia o del señor) no se ha visto en el juego: la prueba del jugador tiene personaje sin diarquía activa («No compartiendo poder»).
