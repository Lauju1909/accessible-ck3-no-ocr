# Plan para «Mi señorío» (F2) tras la ficha F1

Estado: **propuesta**, sin código. Escrita tras 0.2.9 (commit `ba51a61`),
cuya ficha F1 confirmó el jugador en las runs 7ee7ae27 a 2c4f7103.

## Lo que F1 enseñó (reglas para F2)

1. **Ningún trabajo puede depender del `_show` de un hijo de la ventana.** Dos
   veces la ficha calló por eso (runs 0e2b8be8 y ca4deb83): un hijo ya
   «visible» con la ventana cerrada no recibe `_show` al abrirla. Solo valen
   los ciclos `wait/step` (visibles con el foco) y los `_show` de widgets cuya
   visibilidad cambia mientras la ventana ya está abierta (productores).
2. **La toma y devolución del foco van en el HUD**, que siempre late. Para F2
   hay una señal mejor que el `_show` nativo: `IsGameViewOpen('my_realm')`,
   función global que usa el propio botón del HUD (`hud.gui:487`). Conviene
   probar también `IsGameViewOpen('character')` para F1.
3. **El pulso rápido debe ser ligero** (run 8ab339ae: 49 KB por pulso daban
   1–2 s de retraso). Cálculo pesado en un ciclo de 0,2 s; nada de expresiones
   cuadráticas; precalcular por categoría (primera entrada, disponibilidad,
   vecinas) de forma lineal.
4. **`Localize` pierde el contexto** de claves que usan `Character`, modelos o
   localización personalizable (cabeceras con cuenta, `CV_TAB_COURT`,
   `GOVERNMENT_ADJECTIVE_ICON`). Llamar al getter directamente o construir la
   cabecera con `GetDataModelSize`.
5. **Los textos nativos traen códigos y iconos no catalogados.** La compañera
   de la ficha ya retira cualquier código de formato y resuelve iconos por
   patrón; F2 debe reutilizar ese limpiador, no el estricto de colecciones.
6. **Todo módulo nuevo de la compañera va al inventario** de
   `tools/dev-common.ps1` (la prueba `test_installer_ships_every_companion_module`
   lo vigila).
7. **El simulador no sustituye al motor**: sondear primero las incógnitas
   (contextos anidados, índices) con una entrega pequeña.
8. Lectura del jugador: nada de «Ficha de…» al abrir; el primer elemento ya
   identifica. Relaciones y listas, separadas por comas. Términos del juego
   (Destreza, no Proeza).

## Reutilización

Generalizar `tools/character_sheet.py` en un motor común de «hojas»
(categorías, segmentos fijos y de lista, cursor, Re/Av Pág, publicadores,
toma de foco en el HUD) y dejar en cada ventana solo sus definiciones. AACF1
gana un campo de superficie (`character`/`realm`) en lugar de un protocolo
nuevo; la compañera reutiliza `character_sheet_model` con categorías por
superficie. Mismos atajos: Arriba/Abajo, Re/Av Pág, Ctrl+1…4 nativos, Alt+V,
Mayús+V, Intro (personas), Escape nativo.

## Estructura de F2 (acordada con el jugador)

- **Resumen** (fijo, primero): título principal, rango y gobierno, tamaño del
  señorío, diarquía («No compartiendo poder»), señor o soberano si existe.
  Contexto raíz: `MyRealmWindow.GetCharacter`.
- **Pestañas** (`MyRealmWindow.IsActiveTab('bookmark_…')`, atajos nativos
  `tab_1…4`):
  - **Dominio**: `MyRealmWindow.GetDomainItems` → `DuchyGroup.GetCounties` →
    `CountyGroup.GetHoldings` y `GetEmptyHoldings`. Es la novedad técnica:
    **listas anidadas**. Propuesta: una categoría por ducado no es posible con
    categorías estáticas; usar una categoría «Dominio» con cursor de dos
    niveles (ducado y fila dentro del ducado). Solo el ducado enfocado expone
    sus filas (comparando su índice con `aac_mr_duchy`), así cada fila anidada
    conoce su ducado sin acceder al padre. Filas: condado («Condado de
    Þrándheimr: desarrollo 7, control absoluto»), posesiones («Niðaróss,
    castillo, capital: 2,7 de oro, 399 levas. Se puede construir edificio») y
    «Posesiones vacías: N». El ducado se anuncia al entrar en él.
  - **Súbditos**: vasallos poderosos (`GetPowerfulVassals`), tributarios
    (`GetTributaries`) y el resto con `CharacterSelectionList.GetList`;
    `MyRealmWindow.GetVassalInfo(Character.Self)` da contrato, impuestos y
    levas. Intro abre la ficha F1 (ya accesible).
  - **Leyes**: `MyRealmWindow.GetRealmLaws` → `GuiLawGroup.GetLaws`; un
    elemento por grupo con la ley vigente; Mayús+V lee su tooltip. Cambiar
    leyes queda fuera de la primera entrega (requiere confirmaciones y costes).
  - **Sucesión**: heredero (`GetPlayerHeir`), reparto
    (`GetMyPartitionShare`), sucesión por título (`GetTitleSuccession`),
    excepciones (`GetSuccessionExceptions`) y línea de sucesión
    (`GetLineOfSuccession`, Intro abre la ficha). Kurultai solo si existe.
- **Ingresos** (fijo, al final): tabla vasallos/tributarios/dominio de oro y
  levas (y rebaño y trueque si existen), una fila por recurso; «Hacia tu
  señor» con impuestos y levas si hay señor feudal.

## Orden de trabajo propuesto

1. **Sonda 0.3.0 (pequeña)**: foco por `IsGameViewOpen('my_realm')` desde el
   HUD, Resumen e Ingresos (escalares) y la lista anidada de Dominio con un
   solo nivel de anuncio. Objetivo: confirmar contextos, índices anidados y
   ausencia de retrasos con el jugador.
2. **Refactor del motor común** sin cambiar el comportamiento de F1 (sus
   28 pruebas deben seguir pasando) y migrar F1 a `IsGameViewOpen` si la sonda
   lo confirma.
3. **0.3.1**: Dominio completo, Súbditos, Leyes (lectura), Sucesión.
4. Pendientes de F1 que conviene cerrar a la vez: Retroceso con historial que
   no cambia de ficha (dos casos sin rastro en debug.log), errores de
   contexto de `GetRealmOrDomicileTooltip` y adjetivo «feudal», detalle de
   fe/cultura/títulos, ordenación de Cortesanos/Súbditos.

## Verificación

Igual que F1: pruebas del simulador por superficie, prueba de inventario,
réplica de los mensajes reales de cada sesión por la compañera, y revisión de
`reader.jsonl`, `debug.log` (marcas nativas de apertura, `console.cpp:1245`) y
`error.log` tras cada prueba del jugador. El vigilante de apertura de F1 debe
extenderse a F2 (buscar la marca nativa equivalente en debug.log o, si no
existe, usar la respuesta de la toma de foco).
