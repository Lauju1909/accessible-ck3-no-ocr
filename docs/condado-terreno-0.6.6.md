# Vista de condado: terreno, tooltips y botones (0.6.6)

Archivos: `tools/county_sheet.py`, `tests/test_county_sheet.py`. Evaluación previa del 23 de octubre de 2026 sobre `reader.jsonl` y `window_county_view.gui`.

## Hallazgos
- El texto de las filas de Baronías no incluía el terreno; solo salía con Mayús+V (y no en las baronías vacías) o como último estado de «Posesión seleccionada».
- Tooltips sin enviar: efectos de control, desglose de fertilidad, desglose de suministros de cada baronía.
- Botones de la cabecera sin lectura ni acción: Ir allí, Volver, Siguiente, Personalizar título, abandonar tierras, mover domicilio, Buscar vasallo.

## Cambios
- `BARONY_TERRAIN` en ambas variantes de las filas; `STATUS_ROWS` tras `barony`/`barony_free`.
- `GetCountyControlEffectsDesc` en el detalle de Control; desglose `fertility` (`aac_co_ex_fertility`).
- `GetSupplyLimitDescFor` en el detalle de cada baronía.
- Scalars `goto`, `back`, `next`, `customize`, `herder` (Ctrl+Intro, `lazy`), `domicile` (`lazy`) en Resumen y `find_vassal` en Posesión seleccionada.

## Riesgos sin probar en el juego
- `herder` y `domicile` evalúan objetos que solo existen en ciertos personajes: se leen solo con `lazy` y su condición.
- Buscar vasallo abre una ventana sin hoja propia.
- Siguiente/Volver cambian de condado: la hoja debe releer por el cambio de identidad (`GetCountyTitle.GetKey`).
- No cubierto: tooltip de los títulos de la jerarquía de iure; `GetLeaseContractType` de la propiedad de la Iglesia no está en los volcados de tipos.

## Pendiente y descartado
- Comprobado en el juego (23 de octubre de 2026, `reader.jsonl`): terreno en Baronías y en el detalle, efectos de control, Ir a la capital, Siguiente (no disponible) y Personalizar título. Sin ejercitar: fertilidad, Volver, pastor, mover domicilio, Buscar vasallo y la relectura tras Siguiente con éxito.
- **Personalizar título** (`window_title_customization.gui`) queda sin hoja por decisión del jugador: es una ventana sobre todo visual (color y escudo). Si se retoma: fase 1 con nombre, nombre corto, adjetivo y Terminar (patrón `Sheet.typing`); color y escudo después de `survey_window.py`.
