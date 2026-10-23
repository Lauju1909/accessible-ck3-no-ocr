# Pretendientes a un título y revisión de la vista del título (0.6.8)

Archivos: `tools/claimants_sheet.py`, `tools/title_sheet.py`, `tools/campaign_sheets.py`, `tools/dev-common.ps1`, `tests/test_title_sheet.py`. Pedido del jugador (23 de octubre de 2026): revisar errores de la prueba de 0.6.7 y hacer accesible la lista de pretendientes.

## Revisión de la prueba de 0.6.7 (`reader.jsonl`, `error.log`, `debug.log`)
Probado y correcto por el registro: abrir el Gran ducado de Munster y el Reino de Irlanda desde la jerarquía de iure del condado, recorrer Resumen, Vasallos, Sucesión y Acciones, releer al cambiar de título (generación nueva), usurpar «No disponible». Sin `console.cpp:1245`.

Hallazgos:
1. **Fichas desde la hoja del título**: la hoja es un diálogo por encima de F1; Intro sobre el titular, el arrendatario, un vasallo que jura o un sucesor abría la ficha pero la hoja del título conservaba el foco. Corregido: `person_then=('TitleViewWindow.Close',)` (como casa y dinastía).
2. **Texto largo de «No disponible»**: usurpar leía todo el tooltip del juego. Ahora la línea dice «No disponible, Mayús+V lee el motivo» y el motivo va en el detalle (usurpar, destruir, quitar leyes, crear).
3. **`error.log`**: 4 errores de localización una sola vez al crear la ventana (`CAN_CREATE_TITLE_PIETY_LEVEL`, 3 × `CREATE_TITLE_TOOLTIP_GAIN`), de los datos de «Crear título» que se evalúan al crear los widgets. No afectan a la lectura. **Pendiente**: comparar con una apertura sin el mod.
4. Al final de una lista, Abajo repite la última línea (comportamiento del motor).

## Hoja de pretendientes (`AACCL1`, prefijo `aac_cl_`, foco `claimants`, capa `dialog`)
- Se abre con Intro sobre «N pretendientes» en Acciones del título (`TitleViewWindow.ToggleClaimants`). Va por encima de la hoja del título.
- Cabecera «Pretendientes al título X: N». Cada pretendiente: nombre (`GetUINameNotMeNoTooltip`), «derecho no reivindicado/reivindicado/implícito» y «aliado tuyo, no es una amenaza». Mayús+V: comparación de fuerzas (`GuiMilitaryStrength`).
- Intro abre la ficha y cierra la ventana de pretendientes y la del título: `ClaimantsWindow.Close` y `CloseGameView( 'title_view_window' )`.
- Identidad: clave del título (`ClaimantsWindow.GetParent.GetTitle.GetKey`). Apertura con latido (`_show`/`_hide` vienen de una plantilla).
- **Sin lectura**: el desplegable «Ordenar por» y la casa de cada pretendiente.
- Instalador: `window_title_claimants.gui` entra en el inventario (`ClaimantsFiles`).

## Lección: Close sobre un `GetParent`
Una primera versión cerraba el título con `ClaimantsWindow.GetParent.Close` (también probado como datacontext): el juego lo rechaza al cargar («Invalid promote 'GetParent' … requires non const promote», `error.log`) y **CK3 se cierra al iniciar**. Una función que modifica no puede llamarse sobre un `Get…` constante; se usa la función global `CloseGameView( 'title_view_window' )`. Hay una prueba que lo vigila. Los cierres posteriores sin ese mensaje fueron del equipo: arrancó tras reiniciar el PC.

## Prueba del jugador (23 de octubre de 2026, run 02e7abf5)
Funciona: Intro sobre «6 pretendientes», recorrer la lista (nombre y derecho) e Intro sobre un pretendiente abre su ficha (la ventana de pretendientes y la del título se cierran y F1 toma el foco).

**Fallo hallado**: Mayús+V no decía nada. `GuiMilitaryStrength.GetTargetTotal` y `GetViewerTotal` son `CFixedPoint`; `IntToString` directo es un error de tipo y todo el detalle quedaba sin publicar. Corregido con `fixed(...)` (`IntToString(FixedPointToInt(...))`); prueba `test_fixed_point_strength_is_converted_before_text`. **Confirmado en el juego** (run siguiente): Mayús+V lee el ratio de fuerzas, la fuerza del pretendiente y de sus aliados, la tuya y el desglose de tropas de los aliados.

Observado sin explicar: un Escape dentro de la lista no la cerró (la hoja siguió leyendo); puede haber sido el primer Escape tras abrir. Los 4 errores de localización de «Crear título» siguen apareciendo una vez al abrir.

## Sin probar en el juego
La clase de ventana de los pretendientes y la relectura al cambiar de título con la ventana de pretendientes abierta.
