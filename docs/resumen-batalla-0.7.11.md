# Resumen de batalla — 0.7.11

Pedido del jugador (8 de noviembre de 2026, con una captura de la ventana): «Sí. Teniendo en cuenta cómo la imagen distribuye la
información, para ser muy fiel a lo que un jugador que puede ver percibe.» Respondía a «¿Hago accesible la ventana de resumen
de batalla?», después de que el registro mostrara que la oferta diplomática era una batalla ganada.

Estado: **desactivado (fuera del registro)**; implementado y comprobado técnicamente (163 pruebas de 8 módulos: `test_battle_summary_sheet` 4,
`test_suggestions_panel` con una prueba nueva, `test_sheet_engine`, `test_war_sheets`, `test_main_tab_sheets` y las tres de versión);
**sin probar en el juego**. El primer arranque se quedó sin memoria (abajo); corregido y reinstalado.

## Investigación (sesión 20bae2bb, dos partidas: 06:16 y 23:40)

- En las dos partidas, Tab y Av Pág dos veces dijeron «Diplomacia, 1. ¡Victoria! Batalla de Ailech.» e Intro dio
  «Activada.». El juego abrió `battle_summary` (`window_battle_summary.gui`, contexto `BattleSummaryWindow`) y el mod no lo leía.
  Las flechas siguieron leyendo el panel, porque ninguna hoja tomó el foco.
- La sonda AACZ1 no cambió al abrirse la ventana: no activa ninguna clase de ventana del motor. El emisor de campaña siguió
  publicando, así que tampoco cambia el modo de la interfaz.
- Escape cierra la ventana de forma nativa: `buttons_window_control` da el atajo `close_window` al botón «Ocultar», que llama a
  `BattleSummaryWindow.Close`. El botón de cerrar está oculto. «Ocultar» deja el aviso en la barra superior. «Descartar»
  (`Dismiss`, botón primario con Intro y Alt+C) lo quita.
- **Corrección de lo dicho al jugador en 0.7.10**: «Salir de la partida» no lo abrió Escape. En las dos partidas el jugador
  salió del juego y eligió «Salir a escritorio»; probablemente con Alt+F4, que abre esa confirmación y no pasa por el registro
  de teclas (inferencia, no comprobado). En la
  primera partida, esa confirmación no se anunció con el panel abierto debajo (AACPX1 sin `tolk_output`); en la segunda sí.
  Queda anotado, no se ha corregido.

## La ventana (captura del jugador)

Arriba, en el centro, aparecen «Victoria», «Batalla en Ailech», la fecha y las recompensas (en la captura, «+26% Puntuación
bélica»). A la izquierda está tu comandante con el estandarte de tu bando y a la derecha el comandante enemigo. Debajo hay una
barra de fuerzas partida en verde y rojo. Más abajo, tus soldados (iniciales, bajas, supervivientes), el icono del terreno
(Colina, con sus efectos en el tooltip) y los soldados enemigos en orden espejado. Al final, los botones Detalles y Descartar.
En la esquina, Ir allí y Ocultar.

Detalles despliega dos pestañas (Ctrl+1 Soldados, Ctrl+2 Caballeros) y la casilla «Expandir automáticamente».

- **Soldados**: el orden (botón y desplegable), las fases Total, Fase principal y Persecución, y las listas de tus regimientos y
  de los enemigos con sus muertes, tropas restantes/iniciales y bajas.
- **Caballeros**: Estadísticas o Eventos, y los caballeros de cada lado o los eventos de la batalla.

## Cambios

Hoja nueva `battle_summary` (`tools/battle_summary_sheet.py`, AACBS1, prefijo `aac_bs_`). Está en la capa de diálogos, tras Ver
guerra. Se abre por latido y con la marca de `_show`/`_hide`, como Ver guerra. Declara el modo de la interfaz y las clases de
ventana desde el principio (lección de 0.4.1), aunque la sonda no vio ninguno.

| Categoría | Elementos, en el orden de la ventana |
| --- | --- |
| Resumen | Cabecera «Victoria. Batalla en Ailech. 15 noviembre 874» (al abrir solo se lee el elemento enfocado: va primero) · tu comandante (con «Sufrió heridas en esta batalla» si es el caso; Mayús+V su tooltip, Intro su ficha, Mayús+Intro el menú) · «Estandarte: …» (Mayús+V el tooltip del estandarte) · oro, prestigio o fama, piedad o devoción (solo los que se ven; fama y devoción si eres el líder vencedor) · «+26% Puntuación bélica» · contribución (Mayús+V «Contribución bélica cambiada por …») · «Enemigo: …» y su estandarte (solo si el comandante es gobernante, como en la ventana) · «Tu ejército. …» y «Ejército enemigo. …» (tooltip de cada mitad de la barra) · «Tus soldados: Soldados iniciales: 5135, Bajas: 220, Supervivientes: 4915» · «Terreno: Colina» (Mayús+V sus efectos) · «Soldados enemigos: Supervivientes…, Bajas…, Soldados iniciales…» (espejado, como se ve) · Detalles · Descartar · Ir allí · «Ocultar: Escape» |
| Soldados (con los detalles abiertos) | «Pestaña: Soldados» (Mayús+V: Ctrl+1 y Ctrl+2) · Total, Fase principal, Persecución («, seleccionado»; Intro hace los cuatro clics del botón) · «Cambiar ordenación: descendente» · «Tus soldados (N)» y una fila por regimiento («Levas, Muertes: 690, tropas: 4915 de 5135, Bajas: 220»; «, aniquilado» si no queda nadie; Mayús+V los tooltips de la fase) · «Soldados enemigos (N)» y sus filas · «Ningún hombre de armas participó…» si no hay filas · «Expandir automáticamente: no» |
| Caballeros (con los detalles abiertos) | «Pestaña: Caballeros» · Estadísticas y Eventos · orden · «Tus caballeros (N)» y una fila por caballero (muertes, destreza, herido o muerto; Intro su ficha) · en Eventos, una fila por evento (tu caballero, «Herido por …» y el enemigo) · «(N) campeones enemigos» y sus filas · «En esta batalla no participaron caballeros» · Expandir automáticamente |

- Intro sobre Descartar llama a `Dismiss` y dice «Descartado.». El botón nativo cede Intro y Alt+C mientras la hoja tiene el
  foco (`ceded`).
- Detalles, Ctrl+1 y Ctrl+2 cambian lo que se ve. El cursor salta a la pestaña y se anuncia la categoría (`jumps`).
- Los textos con contexto (`BATTLE_SUMMARY_BATTLE_TITLE`, `END_OF_COMBAT_CONTRIBUTION_TOOLTIP`, `BATTLE_SUMMARY_YOUR_KNIGHTS`,
  `_ENEMY_KNIGHTS`, `HOLDING_TERRAIN_TOOLTIP`) se montan con sus mismas funciones. `Localize` saldría vacío desde la hoja
  (lección de Ver guerra en 0.4.1).
- Los objetos que pueden faltar se leen solo dentro de su `datacontext` y con un dato perezoso: comandantes, estandartes, el
  terreno y los personajes de un evento. Las filas de regimiento y de evento son variantes, cada una con su productor (un levy no
  tiene tipo de hombre de armas).
- Panel Tab: el resumen abierto desde Diplomacia le quita el foco al panel. Al ocultarlo, el panel vuelve encima (prueba nueva en
  `test_suggestions_panel`).
- La ventana ya era una salida de la capa de eventos (`event_contract.json`): el instalador no cambia de inventario.

## Primer arranque fallido (8 de noviembre, 00:07)

El primer arranque de 0.7.11 se quedó sin memoria mientras cargaba: Windows registró que `ck3.exe` consumía 31,5 GB de memoria
virtual. CK3 se cerró y la compañera cayó con `MemoryError`. En `error.log` había dos errores del mod:

- `Terrain.IsValid` no existe, y estaba en el fondo de la cadena de `Select_CString` anidados de la hoja. El juego registró el
  fallo de conversión en cada nivel, con la expresión entera; probablemente eso disparó la memoria.
- `Character.Self.GetID` no se resuelve: la persona de un elemento con `datacontext` es `Character`, como en las demás hojas.

Se corrigieron los dos y se reinstaló, pero **el segundo arranque (00:17) cayó igual**, en el mismo punto y sin ningún error
en `error.log`. Esos dos errores no eran la causa.

**Diagnóstico (00:22)**: una compilación igual pero sin la hoja registrada arranca, con un pico de **15,9 GB** de memoria.
Ya es una cifra anómala, y es lo que consumía 0.7.10. El jugador la está usando ahora: **lo instalado no lleva el resumen de
batalla**. `hud.gui` tiene dos expresiones de 1,1 MB (`aac_sg_native_return`, el retorno del foco del panel) que repiten la
apertura de cada hoja unas 19 000 veces, porque cada `opened` niega las hojas anteriores y crece con el cuadrado del número de
hojas. Con la hoja nueva pasan a 1,14 MB. Hipótesis sin comprobar: la memoria de arranque crece mucho más deprisa que esas
expresiones y la hoja 69 cruzó el límite. La otra posibilidad es algo propio de `window_battle_summary.gui`. Para distinguirlas
hacen falta dos arranques (solo la ventana adaptada; solo el HUD con la hoja). Las pruebas no lo detectaron porque los objetos simulados aceptan cualquier función.
Se añadió una comprobación de cada cadena de funciones de la hoja contra `runtime/probe/logs/data_types`, resolviendo el tipo de
cada paso: no queda ninguna función inexistente en las 231 cadenas. **Lección**: una función inexistente dentro de una cadena
larga de `Select_CString` no solo vacía el texto; puede tumbar el juego.

## Prueba A y decisión (8 de noviembre)

- **Prueba A (00:33)**: compilación sin la hoja más solo la ventana adaptada, con CK3 lanzado directamente (sin la compañera).
  Arranca, pero el pico de memoria sube de 15,9 a **26,2 GB** y luego baja a 6,8 GB. La ventana adaptada explica unos 10 GB; no
  es más grande ni más profunda que Ver guerra o Pestes, ni tiene más llamadas ambiguas (promote y función) que F1, así que la
  causa sigue sin localizar. La prueba B (solo el HUD de la hoja) no se hizo.
- Error durante el diagnóstico: cambiar a mano un archivo instalado hizo que `dev-install` y `dev-start` se negaran por su hash
  («Archivo instalado modificado»). Se restauró y se reinstaló la compilación sin la hoja.
- **Decisión del jugador**: guardar el código con la hoja **fuera del registro**. `campaign_sheets.BATTLE_SUMMARY` no está en
  `SHEETS`; `battle_summary_sheet.REGISTRY` la inserta tras Ver guerra solo para su propio módulo y sus pruebas. La prueba de foco
  de `test_suggestions_panel` se omite. Para activarla, volver a ponerla en `SHEETS` tras Ver guerra (y en las listas de
  `test_sheet_engine` y `test_war_sheets`) cuando se haya resuelto la memoria; siguiente paso, medir por mitades las variantes de
  la ventana (solo Resumen; solo Soldados y Caballeros) instalándolas con el instalador.

## Qué comprobar en el juego

1. Tab, Diplomacia, Intro sobre la batalla: se oye «Victoria. Batalla en Ailech. …» y las flechas leen el resumen, no el panel.
2. El orden y las cifras coinciden con la ventana; Mayús+V en los comandantes, el terreno y las barras.
3. Detalles: «Soldados. Pestaña: Soldados» y las filas de regimientos; Ctrl+2 lleva a Caballeros.
4. Escape oculta el resumen y el panel recupera el foco; Descartar quita la batalla de Diplomacia. «Descartado.» y «Resumen
   oculto.» se esperan pero no están comprobados: la acción cierra la ventana cuyo publicador los dice (como pasó con la lección).
5. Sin `protocol_error` ni `console.cpp:1245`; sin errores del mod en `error.log`.

## Pendiente

- El desplegable del criterio de orden (Muertes, Bajas, Tipo de regimiento…). Se lee el sentido del orden, no el criterio.
- La secuencia de un evento de caballero (tooltip «X fue: …» con cada golpe).
- Los iconos de contrarresto y de terreno de cada regimiento (tooltip de hombres de armas). Se lee el tipo base.
- La confirmación de salir que no se anunció con el panel abierto (primera partida de la sesión 20bae2bb).
