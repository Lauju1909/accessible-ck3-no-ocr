# Mi señorío (F2): fase A del rediseño — 0.6.11

Pedido del jugador (24 de octubre de 2026): poner F2 al día con las vistas recientes (matrimonio, cortesanos, condado y
título), con los tooltips tal como en el juego. Análisis y fases en [plan-mi-senorio-f2-rediseno.md](plan-mi-senorio-f2-rediseno.md).
Esta entrega es la **fase A** (Dominio, Resumen e Ingresos fieles a la ventana). Las fases B (Leyes), C (Sucesión) y D
(Súbditos) siguen pendientes: sus pestañas aún dicen «Lectura pendiente».

Estado: **implementado y comprobado técnicamente** (`tests/test_realm_sheet.py`, 17 pruebas; generación completa sin
errores). **Sin probar en el juego.**

## Decisiones del jugador (24 de octubre de 2026)

1. Los desgloses de desarrollo y control se despliegan con Intro, como en la vista de condado.
2. Intro sobre un escudo hace lo que hace en el juego (`DefaultOnCoatOfArmsClick`).
3. Se dice si el ducado no es tuyo.
4. Orden de las fases: A, B, C y D.
5. Súbditos (fase D): tres líneas por vasallo, como en el matrimonio.
6. Leyes (fase B): promulgar con Ctrl+Intro.
7. Los tooltips de las pestañas se dejan fuera.
8. El límite de dominio va en su propia fila.

## Qué cambia

### Resumen

| Elemento | Lectura | Mayús+V | Intro |
|---|---|---|---|
| Título principal | «Earldom de Desmond» | Tooltip del escudo (`GetCOADefaultTooltip`) | Abre la vista del título |
| Ley del señorío (nuevo; el icono de autoridad) | «Ley del señorío: …» | Nombre, subnombre y efectos (`general_law_tooltip`) | — |
| Rango y tamaño | «Condado Feudal. Tamaño del señorío: 1» | Descripción del gobierno («Feudal» subrayado) y `REALM_WINDOW_SIZE_TT` | — |
| Señor feudal o soberano | Sin cambios | Sin cambios | Su ficha |
| Diarquía | «No compartiendo poder» | Tipo y nivel de la balanza de poder (con diarquía) | Abre la ventana de diarquía y avisa que **aún no tiene lectura** |

### Dominio

- **Ducado**: «Gran ducado de Munster, de iure, no es tuyo» cuando no lo tienes (`Title.IsHeldBy(GetPlayer)`). Mayús+V
  da el tooltip del escudo e Intro abre su vista.
- **Condado**: solo el nombre. Mayús+V da el tooltip del escudo; Intro abre lo mismo que su escudo en el juego.
- **Desarrollo** y **Control** son ahora filas propias, como en la ventana: «Desarrollo: 9. Intro: desplegar el desglose»
  y «Control: 100 %. Intro: …». Su Mayús+V lee el tooltip del juego (cabecera, efectos o «se ignora el desarrollo» con un
  gobierno al que no afecta, y progreso). Intro despliega el desglose del cambio (`CountyGroup.AccessBreakdowns`) con
  sus dos niveles, se anuncia «Desglose desplegado» o «plegado» y Abajo lo recorre. Solo hay un desglose desplegado a la
  vez en todo el Dominio.
- **Posesión**: Mayús+V lee los tooltips de la tarjeta en su orden: posesión y terreno, capital del señorío (si lo es),
  oro (`GetTaxTooltip`), trueque, levas (`GetLeviesTooltip`) y, con obra en curso, «Construyendo X», efectos, tiempo
  restante y descripción.
- **Domicilio** (aventureros y nómadas): Intro abre la ventana del domicilio.

### Ingresos

- Una sola categoría para Dominio y Súbditos (el pie nativo es el mismo en las dos pestañas).
- **Oro**, **Levas** y **Al señor feudal / soberano**: Intro despliega el desglose de cada celda del pie
  (`widget_gold_breakdown_tooltip`): una cabecera por origen distinto de cero («Vasallos: 0,6») seguida de sus elementos.
  Mayús+V sobre Oro sigue dando el balance del tesoro.
- **Límite de dominio** (fila nueva): «Límite de dominio: 1 de 3 posesiones», «Superado» si lo superas, y en Mayús+V su
  tooltip (`GetDomainLimitTooltip`). La fila del oro ya no dice «Límite de dominio superado».
- **Contrato** (con señor): «Modificar tu contrato de vasallaje» o «administrativo. Intro: abrir», con el tooltip de la
  interacción en Mayús+V. **Contrato de tributario** (con soberano). El botón de dejar de pagar tributo tiene `visible = no`
  en el juego y no se ofrece.

## Cómo está hecho

- `DomainTree` (`tools/realm_sheet.py`) gana cuatro niveles: `…/d/c/dv` y `…/d/c/ct`, sus elementos `…/dv/i` y los
  hijos `…/dv/i/j`. `aac_mr_bd` guarda la fila desplegada, `aac_mr_bi` el elemento cuyos hijos se recorren y `aac_mr_bn`
  cuántos tiene (un hijo no ve el tamaño de la lista de su padre). Las marcas `/last` y `/next` las resuelve el widget que
  tiene los datos, ahora con el `resolver` protegido del motor (comprueba su condición; regla de 0.4.1).
- El detalle de una posesión con obra en curso tiene su propio productor, que cuelga de un widget que solo existe con la
  obra: `Select_CString` no cortocircuita y el edificio sería nulo.
- Los desgloses de ingresos son `Rows` de un nivel (como `vbox_gold_breakdown`) con cabecera; con `NestedRows` la GUI de
  F2 pasaba de 0,27 a 1,9 MB. Con una sola categoría de Ingresos queda en **0,68 MB**.
- Motor: `Scalar.action` admite varias `Act` (la primera habilitada actúa): contrato feudal o administrativo.
- F2 anuncia acciones (aviso `nativekey`): su HUD necesita la sesión (`hud_widgets(session)`).

## Pendiente de confirmar en el juego

1. Que `DefaultOnCoatOfArmsClick` sobre ducado y condado abra su vista y la hoja que corresponda tome el foco.
2. El texto real de `GetTaxTooltip`, `GetLeviesTooltip`, `GetDomainLimitTooltip` y de la ley del señorío (formato e
   iconos).
3. El desglose de desarrollo y control dentro del árbol (Abajo y Arriba, también desde el condado siguiente).
4. Los desgloses de ingresos y que el tamaño de la GUI no retrase la apertura de F2.
5. La ventana de diarquía (sin hoja) y los contratos: si la hoja `vassal_contract` lee el contrato que se abre desde el
   vasallo.
6. `error.log` sin errores de las expresiones nuevas.

Tras la prueba: `reader.jsonl` (eventos `realm_sheet`), `error.log` y `debug.log` (`console.cpp:1245`).
