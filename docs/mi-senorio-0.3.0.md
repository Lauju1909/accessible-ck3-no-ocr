# Mi señorío (F2) — sonda 0.3.0

Estado: **implementado y comprobado técnicamente; pendiente de instalar y de
prueba física con lector.** Plan y decisiones en
[plan-mi-senorio-f2.md](plan-mi-senorio-f2.md).

## Prueba del jugador: run ad098774

Funcionó: apertura con F2 («Reino de Inglaterra»), Resumen, recorrido lineal
del Dominio en ambos sentidos entre tres ducados (marcas `/last` y `/next`),
despliegue de vacías con Intro, Ingresos y cierre con Escape. Réplica de los
275 mensajes reales sin errores; `error.log` sin errores del mod (los de
`Character` y `GOVERNMENT_ADJECTIVE_ICON` son de F1, ya conocidos).

Corregido tras la prueba:
- **F1 → F2** decía «Campaña» dos veces y tardaba ~1,6 s: ahora las hojas se
  traspasan el foco directamente (`peers` del motor): la que se cierra no
  vuelve a Campaña si la otra está abierta.
- **Plegar/desplegar** solo dice «Desplegadas» o «Plegadas» (petición del
  jugador); Alt+V o moverse vuelven a leer «Posesiones vacías: N».
- **Ingresos**: total primero y luego cada origen distinto de cero, con coma
  decimal y levas enteras («Oro: 24,1. Vasallos 14,5. Dominio 9,6»). Antes
  salía «14.5» y «tributarios 0.0» en levas, y había que sumar.
- **Control duplicado** («control Control: absoluto»): el texto nativo ya
  incluye «Control:».
- **Mayús+V** (antes siempre «Sin información adicional»): condado (control y
  desarrollo con sus efectos), posesión (tooltip nativo y terreno), oro (tooltip
  del oro con balance) y señor (relación detallada). Ducados, levas y demás
  recursos siguen sin tooltip de texto: el nativo es un desglose en lista.
- Observado sin causa del mod: el juego dejó de atender la GUI ~25 s
  (13:50:41–13:51:05, el emisor no latió); como las pausas de 0.2.7.
- «Earldom de …» es la localización nativa de los condados ingleses.

## Prueba del jugador: run 1bb5c719

**Confirmado por el jugador.** F1 → F2 sin «Campaña» intermedio, una sola
«Campaña» al cerrar, `error.log` sin errores del mod, ningún `console.cpp:1245`
y réplica de los 44 mensajes sin errores. Commit autorizado.

## Prueba del jugador: run 9394d473

Funcionó: F2 en un condado irlandés (Resumen, Dominio, «Desplegadas», Mayús+V
de condado y posesión, Ingresos con total), F2 → F1 sin «Campaña» intermedio,
y F1 completa. Réplica de los 162 mensajes reales sin errores. Corregido:
- **«Campaña» dos veces al cerrar cualquier hoja** (también F1, desde 0.2.9):
  el observador latía una vez más tras soltar el foco, veía la identidad
  borrada y subía la generación. Ahora solo cuenta con el foco puesto.
- **F1 → F2 seguía pasando por Campaña**: F1 se cerraba un instante antes de
  que Mi señorío constara abierto. Soltar el foco exige ahora dos pulsos del
  HUD sin ventana (0,15 s de margen); en ese margen la otra hoja lo toma.
- **F1 llenaba `error.log`** en «Señorío y recursos»:
  `Custom('GetRealmOrDomicileTooltip')` acaba en `GOVERNMENT_ADJECTIVE_ICON`,
  que pierde `Character`, en cada pulso del productor, y solo decía
  «Señorío». La línea dice ahora solo el título; el gobierno tiene la suya.
- Mayús+V en una posesión lee el tooltip nativo («Impuesto: Oro. 2.7 / Levas:
  322»); el punto decimal es del texto nativo.

## Uso

| Tecla | Acción |
|---|---|
| F2 (nativo) | Abre Mi señorío y lee solo el título principal («Reino de Noruega»). |
| Arriba / Abajo | Elemento anterior o siguiente. En el borde se queda y lo repite. |
| Re Pág / Av Pág | Categoría anterior o siguiente: Resumen, las de la pestaña activa. |
| Ctrl+1…4 (nativo) | Pestañas Dominio, Súbditos, Leyes, Sucesión; se anuncia «Pestaña X». |
| Intro | Sobre el señor o soberano: abre su ficha F1. Sobre una posesión o posesión vacía: abre su vista nativa (`HoldingItem.OnClick`). Sobre «Posesiones vacías»: las despliega o pliega (`CountyGroup.ToggleExpanded`). |
| Alt+V / Mayús+V | Repite / lee el detalle («Sin información adicional» si no hay). |
| Escape (nativo) | Cierra y vuelve a Campaña. |

Cada apertura empieza en el título; el juego conserva la pestaña abierta.

## Contenido (poca verbosidad)

- **Resumen** (fijo): título; rango, gobierno y tamaño del señorío (Mayús+V:
  condados del dominio y de vasallos); aventurero y ubicación si lo eres;
  señor feudal o soberano si existe; diarquía.
- **Dominio** (pestaña Dominio): texto del campamento si existe y la lista
  anidada en orden lineal: ducado («Ducado de Trøndelag»), condado
  («Condado de Þrándheimr: desarrollo 7, Control: absoluto»), posesiones
  («Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir
  edificio»), «Posesiones vacías: 1, plegadas» y, desplegadas, sus baronías.
  Al entrar en la categoría se añade «1 de N» al ducado.
- **Ingresos** (Dominio y Súbditos, como el pie nativo, solo con señorío):
  una fila por recurso con el total y los orígenes distintos de cero
  («Oro: 24,1. Vasallos 14,5. Dominio 9,6»), «Límite de dominio superado» si
  el juego lo avisa; rebaño si eres nómada, trueque si lo tienes, y «Al señor
  feudal, …» si tienes señor.
- **Súbditos, Leyes, Sucesión**: «Pestaña X. Lectura pendiente.» (0.3.1).

La categoría que se llama como su pestaña no se repite al cambiar de pestaña.

## Diseño

- **Motor común** `tools/sheet_engine.py`: lo que era F1 pasa a una clase
  `Sheet` parametrizada (prefijo, raíz, foco, protocolo, buzón, pestañas,
  condición de apertura). F1 queda en `character_sheet.py` con solo sus
  definiciones; su `window_character.gui`, `hud.gui`, contrato y emisor
  generados son **idénticos byte a byte** a 0.2.10.
- **Foco `realm`** tomado y devuelto en el HUD con
  `IsGameViewOpen('my_realm')` (condición del botón F2 nativo) y sin la ficha
  F1 abierta (`aac_cs_open`): Intro sobre el señor cede el foco a F1 y F2 lo
  recupera al cerrarla. Respaldo de latidos perdidos como en F1.
- **Pestaña** por la variable nativa `bookmark` (sin ella, Dominio), la misma
  que decide el cuerpo de la ventana; `IsActiveTab` no basta.
- **Dominio anidado** (`DomainTree`, segmento `Custom` del motor): cursor
  `domain_tree/d/c/h/i`, `…/v`, `…/e/i`. Solo el ducado `aac_mr_d` y el
  condado `aac_mr_c` muestran sus filas, así cada fila conoce a sus padres.
  Los cruces que necesitan datos de otro ducado o condado dejan una marca
  (`/last`, `/next`) que resuelve en el siguiente pulso el widget que los
  tiene; `aac_mr_from` conserva la fila de origen para quedarse en el borde.
- **AACR1** con el analizador de AACF1 (superficie `realm_sheet`), buzón
  `aac_realm_outbox` en el emisor único, ventana `realm_sheet` hija de
  `campaign`. Sin módulos nuevos en la compañera (inventario sin cambios).
- **Vista de condado** (`province_navigation.py`): el condado ya solo se da
  por anunciado con foco Campaña, para que la vista abierta desde F2 se
  anuncie al volver.

## Incógnitas que la sonda debe resolver

1. Que `IsGameViewOpen('my_realm')` funcione desde `meta_info` y el foco
   llegue sin retraso apreciable.
2. Índices anidados: `PdxGuiWidget.GetIndexInDataModel` dentro de los hijos de
   un elemento y la herencia de `DuchyGroup`/`CountyGroup` en filas anidadas.
3. Textos reales: `GetRankConcept`, `GetCountyControlColored` (¿«100» o
   «100 %»?), nombres de título con o sin «Ducado de».
4. Si `HoldingItem.OnClick` cierra Mi señorío (la vista de condado debería
   anunciarse al volver a Campaña) o la deja abierta (F2 conserva el foco).
5. Si al reabrir en otra pestaña el jugador echa en falta oírla.

## Verificación

`tests/test_realm_sheet.py` (12 pruebas): toma del foco y título, Resumen,
recorrido lineal completo del Dominio hacia abajo y hacia arriba (marcas
`/last` y `/next`), despliegue de vacías con Intro, Intro nativo en
posesiones, Ingresos y límite de dominio, pestañas pendientes por `bookmark`,
señor que abre F1, cesión y recuperación del foco con F1, cierre y
reapertura, AACR1 y contrato, adaptación de la ventana real.
`test_province_navigation`: vista abierta desde otro foco anunciada al volver.
F1: 28 pruebas sin cambios y salida idéntica.

Tras la prueba del jugador: `reader.jsonl` (eventos `realm_sheet`), y en
`debug.log`/`error.log` errores de expresiones de `window_my_realm.gui` y
`console.cpp:1245`.
