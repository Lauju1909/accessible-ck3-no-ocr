# Crear, modificar o reformar un rito y Ctrl+Inicio/Ctrl+Fin — 0.6.19

Pedido del jugador (28 de octubre de 2026): revisar el registro, hacer accesible la vista de ritos que faltaba y añadir en F1, cultura y fe atajos para saltar al inicio y al
final de la sección actual con Ctrl+Inicio y Ctrl+Fin.

Estado: **probado por el jugador (tres sesiones, ver más abajo; 0.6.21 confirmada)**. `tests/test_faith_culture_sheets.py` (25 pruebas, con la adaptación y auditoría de las cuatro ventanas reales
y la comprobación de que cada función figura en la GUI o la localización), `test_sheet_engine`, `test_character_sheet`, `test_main_tab_sheets`, `test_title_sheet`, `test_county_sheet`
y las pruebas de versión con generación completa. No se pasó la suite completa ni `test-dev-install.ps1` (su caso nuevo `actualizar desde antes de crear rito` sin ejecutar).

## Revisión del registro (sesión 4e1c2c5a)

Sin errores del mod ni `console.cpp:1245` (solo los de la carga). El jugador recorrió F1 → Fe y Cultura y probó Intro sobre las filas del rito buscando «Crear rito» o «Modificar rito»,
que la hoja de fe no mostraba (por eso esta entrega). Confirmado de nuevo: Órdenes militares, divergir cultura, el panel de sustitución y los pliegues.

## Ctrl+Inicio y Ctrl+Fin

Opción del motor `Sheet(section_edges=True)`: dos receptores `_ctrl_home` y `_ctrl_end`, con cualquier cursor, llevan al primer y al último elemento de la **categoría actual** (la
lectura es la del elemento, sin anunciar la categoría). Activada en F1 (`character_sheet`), la vista de cultura, la de fe, divergir cultura y crear rito. Inicio y Fin sin Ctrl siguen
siendo nativos (Inicio va a la capital). Auditoría de atajos sin conflictos en las cinco ventanas.

## Fe: nueva categoría Acciones

Entre Doctrinas y Lugares sagrados, como los botones de debajo de las doctrinas en la ventana: «Modificar rito» o «Reformar rito» (solo si `FaithWindow.CanEditRite`) y «Crear rito
separado de la fe X» o «Reformar rito» (`CanCreateRite`). Intro abre `OpenGameViewData('rite_creation', FaithWindow.GetSelectedRite)`; Mayús+V dice la condición del juego (una sola vez
en la vida; la reforma de una fe pagana la convierte en organizada). Sin lectura todavía de «Convertirse» (`faith_conversion`), «Buscar un fiel» ni «Detalles de la fe» (Alt+D).

## Hoja de crear rito (`tools/rite_creation_sheet.py`, `AACRC1`, `aac_rc_`)

Capa de diálogos, antes que la fe en el registro (la vista de fe sigue debajo). Clases de ventana y modo declarados desde el principio. Seis categorías:

| Categoría | Filas | Intro | Ctrl+Intro |
|---|---|---|---|
| **Preceptos centrales** | Título («Crear rito separado de la fe católica», «Modificar el rito…», «Reformar el rito…», «Crear nueva fe…»), «Volver», «Nombre» y cada hueco con su coste | Cambia el hueco y salta a «Elegir precepto» | — |
| **Pecados y virtudes** | Los del rito que se crea | — | — |
| **Doctrinas** | «Doctrinas principales», matrimonio, delitos y clero; «Grupo: doctrina, divergencia» | Cambia y salta a «Elegir doctrina» | — |
| **Resumen** | «No se puede crear/modificar rito» y su motivo, tolerancia de fe, adopción del señorío, reforma de fe pagana, divergencia de rito y avisos de herejía o de nueva fe, coste en piedad, aviso de una sola vez y el botón | — | **Confirma** (Modificar, Crear rito/fe o Reformar rito) |
| **Elegir precepto** (solo con la lista abierta) | Grupos plegables con cada precepto («el actual», «no disponible», coste) y Cancelar | Elige (cierra la lista y el cursor vuelve a Resumen) | — |
| **Elegir doctrina** (solo con la lista abierta) | Las doctrinas del grupo con su coste y Cancelar | Elige | — |

El botón primario nativo (`EditRite`, `CreateRite`) hereda Intro y Alt+C: se cede mientras la hoja tiene el foco. Las listas de elección solo existen con su panel abierto
(`GetDoctrineCategoryWindow` es nulo hasta elegir un hueco).

## Sin lectura todavía

Editar el nombre, la descripción, el icono y el color del rito nuevo (campos de texto) y la lista de convertidos («Mostrar convertidos»). El instalador gestiona
`gui/window_rite_creation.gui` (`dev-common.ps1`; esta ventana no estaba en `event_contract.json`).

## Primera prueba y corrección (0.6.20)

Sesión de las 12:34: la vista de fe mostró «Acciones. Crear rito separado de la fe católica» y Intro abrió la ventana; título, «Volver», nombre («Cristianismo de raíz irlandesa»), los tres
huecos con su coste («Peregrinaciones armadas, Coste: 384 Piedad»), pecados y virtudes y las cinco doctrinas principales se leyeron bien, y Intro abrió las listas de elección. **Zonas mudas**
(causas en `error.log` y en `debug.log`, que no mostraba mensaje alguno al enfocar):

* **Elegir precepto**: los preceptos de cada grupo no leían nada (la hoja decía «Dogmas permitidos» y luego silencio hasta «Dogmas conocidos»; Intro sobre uno sí daba el motivo del juego). El detalle
  usaba `Rite.Self`, sin ese contexto en el hijo, y el texto añadía consultas que los huecos no hacen. Ahora el texto es el de los huecos (nombre y coste) y lo demás va a Mayús+V con
  `TenetItem.GetRite.Self`.
* **Elegir doctrina**: las doctrinas no leían nada; `GetDoctrineCost` lleva dos argumentos (`DoctrineType.Self, '(bool)yes'`, como en la ventana) y se llamó con uno. El encabezado repetía «Elegir doctrina».
* **Resumen**: `Localize('RITE_CREATION_VIEW_CONFIRM_BLOCKERS')` y `…TOLERANCE_DESC` daban «Data error in loc string» (usan funciones de la ventana) y esas filas quedaban mudas; se componen con sus
  funciones (`IsEditing`, `GetHostilityLevelName(RiteCreationWindow.GetHostilityLevel)`). También sin `Localize` el aviso de nueva fe (`GetDefine('NRite', …)`) y la reforma pagana (en la ventana de fe también); se
  quitaron los detalles que eran un `ValueBreakdown` (divergencia y coste).

**Lección**: una fila muda sin error en `error.log` suele ser un contexto que falta o un argumento de menos en alguna función del texto; el simulador (`Loose`) lo acepta todo y no lo detecta: comparar cada
llamada con la de la ventana y recordar que `Select_CString` evalúa todas sus ramas.

## Segunda prueba (0.6.21)

Las listas ya leen («Adaptabilidad, Coste: 1154 Piedad», «Votos de pobreza, Coste: 192 Piedad»; las doctrinas de «Actitud hacia la peregrinación» también). Pero el jugador **no llegó al Resumen ni a
Ctrl+Intro**: con una lista abierta el Resumen no estaba (el panel de la derecha de la ventana lo sustituye la lista) y **Intro sobre Cancelar no cancelaba**, sino que decía el motivo de un precepto
(«Advertencia. Incompatible… Coste: 1539 Piedad»), como si el botón «refused» de un precepto recibiera la tecla (causa sin aclarar: la hoja simulada cancela bien). En el Resumen real: «No tienes un títere
que permita: Crea o modifica un rito», «Falta 5320» de piedad y «El rito debe ser único dentro de su fe»: el rito no se puede crear aún con 145 de piedad, y **ningún precepto se puede elegir** (costes de
cientos o miles), de ahí que Intro sobre ellos solo diga el motivo. Cambios: (1) el Resumen se lee siempre, también con una lista abierta (Re Pág desde la lista), con su botón y Ctrl+Intro; (2) **Cancelar acepta
Intro o Ctrl+Intro** (Ctrl+Intro no se ve afectado por los botones de los preceptos); (3) cada precepto dice «Intro: elegir» y, si no se puede, la frase «No se puede elegir» antes del motivo; (4) la
cabecera de la lista de preceptos dice cómo elegir. **Por comprobar**: si Ctrl+Intro sobre Cancelar cierra la lista y si Intro sobre Cancelar sigue sin hacerlo.

## Tercera prueba (0.6.21, sesión del 28 de octubre, 13:10)

Sin errores del mod ni `console.cpp:1245` (solo los de la carga). **Confirmado**: Intro sobre una doctrina abre «Elegir doctrina. Actitud religiosa» con sus opciones («Fundamentalista, divergencia 5,0, Coste: 461 Piedad.
Intro: elegir», «Temporal, divergencia 40,0, no disponible»); Intro elige y el cursor salta al Resumen, que ya refleja la elección («Falta 5320» → «5474») y se alcanza también con la lista abierta; **Intro sobre Cancelar
cancela** (13:12:44, de vuelta al Resumen); Intro sobre una opción no disponible dice «No se puede elegir. Coste…»; Ctrl+Intro sobre «Crear rito. No disponible» da el motivo del juego («No tienes un títere que
permita: Crea o modifica un rito. Falta 5474 Piedad»). La causa de que Intro sobre Cancelar no cancelara en la prueba anterior queda sin explicar (la 0.6.21 también lo acepta con Ctrl+Intro). **Sin ver**: crear de verdad
un rito (piedad insuficiente: faltan 5474), los preceptos elegibles con piedad suficiente y la lectura del nombre editable.

## Por comprobar con el jugador

1. Que «Acciones» aparece en la fe con tu personaje (puede decir «Sin acciones disponibles» si no puede crear ni modificar un rito) y que Intro abre la ventana.
2. Preceptos: Intro sobre un hueco, el salto a «Elegir precepto», elegir y volver; lo mismo con doctrinas.
3. Resumen: motivos de bloqueo, coste y Ctrl+Intro (la acción es de una sola vez en la vida: probar con una partida guardada).
4. Ctrl+Inicio y Ctrl+Fin en F1, cultura, fe, divergir y crear rito.
5. AACZ1 (clase de ventana y modo) y `error.log`.
