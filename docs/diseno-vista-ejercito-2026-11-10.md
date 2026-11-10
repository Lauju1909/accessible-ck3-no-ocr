# Diseño: vista del ejército y ventana de combate — 10 de noviembre de 2026

Pedido del jugador (10 de noviembre de 2026, con una captura): investigar la forma más óptima y fiel a la imagen de
implementar la vista del ejército, con texto y tooltips. **Solo diseño: no hay código escrito.**

Estado: **investigado**. Nada implementado ni probado.

## Qué muestra la captura

La captura **no muestra la ventana del ejército, sino la de combate**. El registro (sesión cd085aa5, 02:52:53) lo explica: la
fila de la barra lateral decía «1º Ejército de Úlster, soldados: 1261, comandante: tú. En combate.» y, al seleccionar un
ejército que está luchando, CK3 abre `combat_window` (`window_combat.gui`) en lugar de `army_window` (`window_army.gui`).
Después el mod quedó mudo y hicieron falta cuatro Escapes para volver a «Campaña.».

Lo que se ve, de arriba abajo y de izquierda a derecha:

- En el centro, arriba: «Victoria» y debajo «Batalla de Adragh».
- A la izquierda: retrato del comandante atacante con su estandarte, el rótulo «Atacante» y su ventaja, 30. Soldados del bando:
  3550, con rombos de calidad, y debajo 433 con el icono de desbandada.
- A la derecha: retrato del comandante defensor con su estandarte, «Defensor» y su ventaja, 21. Soldados: 792, en rojo, con el
  icono de huida.
- En el centro: cuatro iconos de fase, con la persecución activa; «Persiguiendo» a la izquierda y «En retirada» a la derecha.
- Debajo: dos iconos de hombres de armas a la izquierda y tres a la derecha; «15 Campeones» a la izquierda y «1 Campeones» a la
  derecha.
- Arriba a la derecha de la ventana: «Ir allí» y cerrar.
- Sobre el mapa, un tooltip del cursor del ratón: «Mare Incognitum. No puedes dar órdenes mientras tus ejércitos estén bajo
  Ejércitos automáticos». No pertenece a la ventana: es el aviso de órdenes del mapa y aparece porque el ratón estaba sobre
  el mar. Su contenido útil (el ejército está en automático) sí está en la ventana del ejército.
- El resto es la interfaz habitual: barra superior (oro 3, prestigio 1059, piedad 1378, fama 115, soldados 1261, dominio 3 de
  5), barra lateral con siete personajes fijados y «Ejércitos, 1: 1º Ejército de Úlster», «En pausa» y la fecha, 9 de octubre
  de 875.

Conclusión: «seleccionar un ejército» tiene tres caras y hay que cubrir dos nuevas.

| Situación del ejército | Ventana de CK3 | Estado en el mod |
| --- | --- | --- |
| Quieto, en marcha, reuniéndose, asediando, asaltando | `army_window` | sin lectura |
| En batalla (la captura) | `combat_window` | sin lectura |
| Batalla terminada | `battle_summary` | hecha (0.7.11–0.7.13) |

## Investigación

- `window_army.gui` (2407 líneas): raíces `army_window`, `army_reorganization_window` y `attach_to_army_window`. Contexto
  `ArmyWindow`; la raíz fija `datacontext = [ArmyWindow.GetArmy]`. Tiene `_show` y `_hide`.
- `window_combat.gui` (2406 líneas): raíz `combat_window`, contexto `CombatWindow`, sin `datacontext` en la raíz. Tiene `_show`
  y `_hide`. Escape, B, N y Alt+Q vienen de `buttons_window_control`.
- Teclas nativas de la ventana del ejército: H detener, G fusionar, B y N ejército anterior y siguiente, Alt+F crear ejército
  nuevo, F dividir por la mitad, Alt+R separar para el asedio, J disolver.
- `UnitOrders` solo tiene `GetHalt`: **desde la interfaz no se puede mover un ejército** (ya investigado el 15 de octubre). La
  vista permitirá leer y usar los botones, no dar órdenes de marcha.
- Seleccionar varios ejércitos (necesario para fusionar y reorganizar) solo se hace hoy con el ratón; `UnitItem.SelectUnit`
  existe, pero no se ha comprobado si añade a la selección.
- El emisor siguió publicando con la ventana de combate abierta (mensaje obsoleto rechazado a las 02:53:00), así que esa
  ventana no parece cambiar el modo de la interfaz. Con la del ejército no hay datos.
- Protocolos y prefijos libres: `AACAR1`/`aac_ar_` y `AACBT1`/`aac_bt_` (`AACCB1` y `aac_cb_` ya están en uso).
- No se encontró en la localización española la clave del aviso «No puedes dar órdenes…»: lo monta el motor.

## Hoja 1: Ejército (`army_sheet.py`, AACAR1, `aac_ar_`)

Una hoja del motor sobre `army_window`, abierta con la marca de `_show`/`_hide` como la del regimiento. El orden sigue la
ventana. Mayús+V lee el tooltip de cada elemento.

| Elemento | Texto | Mayús+V (tooltip) | Teclas |
| --- | --- | --- | --- |
| Cabecera (primera, se lee al abrir) | «Ejército. 1º Ejército de Úlster. 1261 soldados. En combate» (`GetNameNoTooltip`, `GetSoldierCountString`, `GetStatusDescription`); «de asalto» o «de trueque» si lleva ese icono | estandarte del dueño | B y N: ejército anterior y siguiente, y se lee la cabecera nueva |
| Botín (solo asalto o trueque) | «Botín: 12 de 50» | `ARMY_RAID_LOOT_TOOLTIP`, montado con sus getters | |
| Desgaste | «Desgaste: 0%» | desgaste mensual y su desglose, o «Sin desgaste» | |
| Suministros | «Suministros: 870 de 1000», con el estado y «bajando» si se ve la flecha | `GetSupplyStateTooltip` | |
| Comandante | nombre, «tú» si eres tú, «Ventaja: 30», rasgos de mando, «Comandado por gobernante»; o «Sin comandante» | `GetCommanderAdvantageDesc` y bonificaciones del gobernante | Intro ficha, Mayús+Intro menú |
| Cambiar comandante | «Cambiar comandante», «no disponible» si no se puede; oculto si la automatización asigna comandantes | `GetShowCommandersTooltip` | Ctrl+Intro |
| Soldados y calidad | «1261 soldados, calidad: Buena», «de 1400» si no está completo | `GetArmyCompositionTooltip` | |
| Tropas especiales | «Tropas especiales» | `BuildEventTroopList` | |
| Tropas contratadas | una fila por compañía u orden | | Intro: su detalle (hoja ya hecha) |
| Tropas | una fila por tipo: «Levas: 900», «Huscarles: 200», «Caballeros: 12» | `BuildTroopItemTooltip` | |
| Caballeros aclamados | «Caballeros aclamados: 2» | `BuildAcclaimedKnightsBreakdown` | |
| Estado | «Moviéndose a …», «Reuniéndose, 40%, 5 días» | `GetMovementInfoForTooltip` | H detiene; Ctrl+Intro «Detener la reunión» |
| Asedio, asalto o trueque en curso | «Ver asedio» | | Intro abre su ventana (sin lectura todavía) |
| Automático | «Ejércitos automáticos: no puedes dar órdenes.» y la orden actual (`GetAIOrderDesc`) | | |
| Siguiendo a | «Siguiendo a: …»; «Unir a ejército» o «Separar» | `BuildAttachToUnitTooltip` o `BuildDetachFromUnitTooltip` | Ctrl+Intro |

Segunda categoría, **Acciones** (Av Pág), con la fila inferior de botones en su orden: intención de asalto, «Siempre asaltar»
(casilla), crear ejército nuevo, dividir por la mitad, separar tropas contratadas y especiales, separar para el asedio,
asaltar, trueque y disolver. Cada fila dice su nombre, «no disponible» si procede, y Mayús+V lee su tooltip (`Build…Tooltip`,
que da el motivo). Ctrl+Intro la ejecuta y el mod anuncia el cambio observado, no uno supuesto.

Con ejércitos automáticos la ventana oculta los botones de órdenes; la hoja oculta las mismas filas.

## Hoja 2: Combate (`combat_sheet.py`, AACBT1, `aac_bt_`)

Hoja sobre `combat_window`, misma apertura. Orden de la captura: cabecera central primero, luego izquierda, centro y derecha.

| Elemento | Texto | Mayús+V |
| --- | --- | --- |
| Cabecera | «Victoria. Batalla de Adragh. Fase: persecución» (`GetWonLostLabel`, victoria o derrota en persecución, `GetName`) | `GetCurrentPhaseTooltip` |
| Bando izquierdo | «Tu bando, atacante. Comandante: …, ventaja 30», rasgos; o «Sin comandante» | `GetLeftSideCommanderTooltip` |
| Estandarte izquierdo | «Estandarte: …» | `GetLeftSideRealmFlagTooltip` |
| Soldados izquierdos | «3550 soldados luchando, 433 en desbandada» | composición y `COW_TT_SOFT_CASUALTIES_LEFT` |
| Fuerza relativa (antes de la persecución) | «3550 contra 792» | `CV_TT_RELATIVE_SOLDIERS` con el ancho de combate |
| Ventaja y tiradas (antes de la persecución) | «Ventaja: +9. Tirada: 7 contra 3» | `GetAdvantageDescription` y el desglose de cada tirada |
| Persecución | «Persiguiendo» y «En retirada», cada uno con su bando | |
| Terreno | «Terreno: Llanuras» | efectos de terreno y posesión de cada bando |
| Hombres de armas, por bando | una fila por tipo: nombre, tropas actuales de máximas, regimientos, rendimiento; o «Sin hombres de armas» | daño, dureza, persecución, pantalla, terreno favorable o adverso y contrarrestos |
| Campeones | «15 campeones» y «1 campeones», o «Sin caballeros» | `GetLeftKnightBreakdown` y derecho |
| Bando derecho, estandarte y soldados | «Enemigo, defensor. Comandante: …, ventaja 21. 792 soldados, en retirada» | sus tooltips |
| Evento de batalla (si se ve) | título y los dos personajes | Intro: siguiente evento |
| Ir allí · Cerrar | «Ir allí», «Cerrar: Escape» | |

La batalla cambia cada día. Propuesta: **no leer cada pulso**; anunciar solo los cambios de fase y el final («Fase:
persecución», «Victoria»), y leer el resto cuando el jugador recorra la hoja.

## Cambios alrededor

- Barra lateral: quitar «Su ventana aún no se lee»; al seleccionar, la hoja toma el foco y lee su cabecera.
- Si la batalla empieza o termina con el ejército seleccionado, CK3 cambia de ventana: el foco pasa de una hoja a otra y se
  anuncia la cabecera nueva.
- Objetos que pueden faltar (comandante, asedio, ejército seguido, evento de batalla): solo con dato perezoso y `trigger_when`
  seguro, y toda escritura comprueba su condición (lecciones de 0.4.1 y 0.6).
- Presupuesto de expresiones (`test_expression_budget`) y medida del pico de memoria de arranque tras añadir dos hojas.

## Fases

1. **Sonda** (una prueba corta del jugador): confirmar que las dos ventanas no cambian el modo de la interfaz, qué clases
   activa AACZ1 y cómo se comporta Escape.
2. **Lectura**: las dos hojas completas con tooltips, B y N, H, Ir allí, cerrar y la ficha del comandante.
3. **Acciones**: dividir, disolver, asalto, trueque, unir y separar; ventana de elegir comandante
   (`window_army_select_commander.gui`).
4. **Aparte, por decidir**: reorganizar y fusionar (dependen de seleccionar varios ejércitos) y mover ejércitos (necesitaría el
   clic de mapa verificado, como el acantonamiento).

## Decisiones del jugador (10 de noviembre de 2026)

1. **Disolver (J)**: se cede J mientras la hoja tiene el foco (deshabilitando el receptor nativo con `enabled`) y solo
   Ctrl+Intro sobre la fila «Disolver» disuelve. Las demás teclas nativas se mantienen y se anuncian (decisión del 15 de
   octubre).
2. **Combate en vivo**: se anuncian solo los cambios de fase y el final; el resto se lee al recorrer la hoja. Sin resumen
   periódico.
3. **Alcance**: primero las fases 1 y 2 (sonda y lectura de las dos hojas); las acciones quedan para después.

## Siguiente paso

**Se empieza por la sonda (fase 1)**, antes de escribir las hojas. Preparada en `docs/sonda-ejercito-2026-11-10.md`, pendiente de prueba del jugador. El trabajo se hará en otra sesión; al terminar, el jugador
avisará para revisarlo contra este diseño.
