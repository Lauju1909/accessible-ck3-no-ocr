# Activación de colecciones 0.1.9

**Resultado posterior: falló la prueba física del jugador.** La sesión `b1ed1e3e` ejecutó 0.1.9 y no seleccionó grupos, escenarios ni personajes. Las pruebas aisladas indicadas abajo no cubrían el orden completo del escaneo. La causa y la corrección 0.1.10 están en [correccion-escaneo-0.1.10.md](correccion-escaneo-0.1.10.md).

Estado histórico: implementado y comprobado técnicamente, pero falló la confirmación física; 0.1.10 corrigió la causa y fue confirmada por el jugador.

## Alcance

En Nueva partida, Intro activa el elemento que Arriba/Abajo ha enfocado dentro de estas tres secciones:

- grupo de fechas, mediante el callback nativo `GameSetup.SelectBookmarkGroup`;
- escenario, mediante `GameSetup.SetSelectedBookmark`;
- personaje destacado, mediante `GameSetup.SetSelectedCharacter`.

No se añade ningún atajo a Empezar. Alt+C continúa en su bloqueador separado. Intro sobre resumen continúa bloqueado; Cerrar y Atrás conservan la cesión ya confirmada en 0.1.6.

## Implementación

El motor mantiene, por sección, un cursor acotado para cada cantidad posible de filas visibles. Esto conserva en orden las flechas recibidas durante la carga antes de conocer cuántas filas quedarán visibles. El escaneo vivo asigna cada identidad válida a una ranura visible y solo entonces publica `aac_col_activation_ready`.

Cada modelo vivo contiene un receptor de Intro con `shortcut = confirm` fijo. Su `enabled` exige simultáneamente la ventana Nueva partida activa, la sección enfocada, el escaneo completo, la identidad conocida, la fila visible y la igualdad con la identidad enfocada. Solo una fila puede quedar habilitada. El bloqueador competidor mantiene su atajo fijo y se deshabilita mediante `enabled` mientras ese receptor sea válido, siguiendo la regla confirmada en 0.1.6.

Los callbacks se extraen del archivo original verificado y se copian completos y en el mismo orden dentro del contexto de datos de la fila. Tras actuar se invalida la instantánea, se vuelve a leer el estado `selected` del motor y solo esa observación permite anunciar la selección. Cambiar de grupo reinicia los cursores dependientes de escenarios y personajes; cambiar de escenario reinicia el de personajes.

## Comprobación técnica

Resultado local: **73 pruebas Python y 19 pruebas de instalación aislada aprobadas**. La instalación aislada generó tanto el payload normal 0.1.9 como la sonda de colecciones, y comprobó actualización, reversión, perfiles nuevos, archivos ajenos, contratos alterados y migración desde 0.1.6.

Las pruebas verifican:

- un único receptor generado para grupos, escenarios y personajes;
- atajo Intro fijo y disponibilidad condicional mediante `enabled`;
- conservación exacta y ordenada de todos los callbacks nativos;
- instrumentación separada de los tres callbacks de activación;
- ausencia de Intro/Alt+C en Empezar y mantenimiento del bloqueador de Alt+C;
- rechazo de identidades desconocidas, ocultas, ambiguas o caducadas;
- navegación acumulada y acotada, incluidas flechas durante la carga;
- salida de voz que anuncia «Pulsa Intro para seleccionar» solo en filas disponibles.

## Validación viva pendiente

Pantalla inicial: menú principal con Nueva partida enfocada. Recorrido esperado, exclusivamente por teclado:

1. Intro, cerrar la bienvenida si aparece y entrar en grupos.
2. Enfocar otro grupo y pulsar Intro. Debe cambiar la selección nativa y reconstruirse la lista de escenarios correspondiente.
3. Enfocar otro escenario y pulsar Intro. Debe cambiar el resumen y reconstruirse la lista de personajes correspondiente.
4. Enfocar otro personaje y pulsar Intro. Debe cambiar la selección nativa del personaje sin iniciar campaña.
5. Repetir Intro sobre el elemento ya seleccionado y comprobar una sola transición por pulsación.
6. Volver a resumen y pulsar Intro: no debe iniciar la campaña. Atrás debe recuperar Nueva partida.

El registro debe mostrar `key_input`, exactamente un callback `collection_activate_groups`, `collection_activate_scenarios` o `collection_activate_characters` por pulsación, una instantánea posterior con `Seleccionado` y ningún callback de `bookmarks_confirm_guard` para esas pulsaciones. Hasta realizar esta prueba no se considera confirmado por el jugador.
