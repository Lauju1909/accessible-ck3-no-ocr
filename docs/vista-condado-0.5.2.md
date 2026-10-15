# Vista de condado — 0.5.2 (fase 1, solo lectura)

Estado: **probada por el jugador (run 8e5c05d3: Alt+X doble, categorías, Izquierda/Derecha y tooltips); revisada y ampliada el mismo día (ver «Revisión tras la prueba»).** Pedido del jugador
(16 de octubre de 2026): hacer accesible la vista de condado (`holding_view`, `window_county_view.gui`) con todos sus
elementos (estadísticas, edificios disponibles, propios o de otros personajes). Diseño aprobado el mismo día; esta
entrega es la fase 1.

## Cómo se abre

La hoja `county_sheet.py` (protocolo AACCO1, prefijo `aac_co_`, foco `county`) toma el foco cada vez que se abre la
vista, sea cual sea la vía: Intro sobre una posesión de F2, una pista, Ctrl+Mayús+1…0 dos veces o Alt+X dos veces.
Anuncia «Earldom de Wight, tu condado.» y deja el cursor en esa primera línea.

- **Alt+X** (con Alt mantenido): la primera pulsación lee el condado de la capital, como hasta ahora; **la segunda abre
  su vista** (`OpenGameViewData('holding_view', GetPlayer.GetCapitalLocation.Self)`). Con la vista abierta, Alt+X solo
  repite la lectura.
- **Ctrl+Mayús+1…0** siguen funcionando dentro de la vista (navegación encadenada confirmada en 0.2.7): las puertas de
  `province_navigation` aceptan ahora también el foco `county`. El anuncio de «vista nueva» (AACP1, `view_widgets`) se
  calla mientras la hoja está abierta: la lee la hoja.
- Escape (tecla nativa) cierra la vista y devuelve el foco a Campaña o a la hoja que hubiera debajo (F2…).

Capa: `maintab`, registrada antes que F2…F8 (la vista se abre encima de ellas) y debajo de F1 (`sidebar`): Intro sobre un
titular abre su ficha y F1 toma el foco; al cerrarla, la hoja del condado lo recupera.

## Teclas

| Tecla | Función |
|---|---|
| Re Pág / Av Pág | Categoría anterior o siguiente |
| Arriba / Abajo | Elemento anterior o siguiente |
| Izquierda / Derecha | Baronía anterior o siguiente del condado (el botón de pestaña nativo, `GUICountyHolding.OnClick`) |
| Intro | Elige la baronía de la lista; abre la ficha del titular |
| Mayús+Intro | Menú de interacciones del titular |
| Mayús+V / Alt+V | Tooltip del juego / repetir |

Izquierda y Derecha llevan el cursor al primer dato de «Posesión seleccionada» y lo leen («Posesión seleccionada. Newport,
Tu posesión Ciudad.»): la lista de casillas cambia con la baronía y un cursor en una casilla que ya no existe dejaría la
hoja sin respuesta. En el primer o el último condado dicen «Primera baronía.» o «Última baronía.».

## Categorías

1. **Resumen**: condado y relación (tu condado, condado de tu reino, condado en Escocia), titular con su relación (Intro
   abre su ficha), jerarquía de iure, asedio, incursión, ocupación, fertilidad, rebaño y estación de la estepa.
2. **Estadísticas del condado**: control (con el cambio mensual si es menor de 100), desarrollo y progreso, opinión
   popular, facción, cultura (con aceptación y aviso si no es la tuya) y rito (con aviso si la fe no es la tuya).
3. **Modificadores del condado** (`GetCountyModifiers`, como los de F1); Mayús+V lee el efecto.
4. **Baronías**: nombre, tipo de posesión, capital del condado, «se puede construir un edificio» (el resalte nativo) y
   «seleccionada». «N de M» lo añade el motor.
5. **Posesión seleccionada**: nombre y descripción, capital, ocupación, lugar sagrado, titular o arrendatario, impuesto o
   bienes de trueque, botín, levas, límite de suministros, resistencia a la peste, fuerte y guarnición, construcción de
   posesión en curso o baronía vacía, y los estados (`GetHoldingStatuses`: terreno, hombres de armas acantonados, invierno,
   epidemia, leyenda y modificadores temporales). Mayús+V lee los tooltips nativos del impuesto, las levas, el botín, los
   suministros y la guarnición.
6. **Edificios**: edificio principal y casillas ducal, especial y gran edificio (solo las que existen), y las casillas
   normales (`GetBuildings`). Cada casilla dice su estado: nombre y nivel, «desactivado: motivo», «en construcción»,
   «en ruinas» o «casilla vacía, se puede construir». Mayús+V lee el tooltip del juego.

Los edificios de otros personajes se leen igual: la vista es la misma y solo cambian las acciones del juego.

## Decisiones técnicas

- **Una variante por estado de casilla** (`Rows.variants`, nuevo en el motor): `Select_CString` no cortocircuita y leer
  `GetCurrentOrConstrucingBuilding` de una casilla sin edificio puede cerrar el juego (lección de la vista de tipos de
  hombres de armas, 0.4.4). Las ramas arruinada, en construcción y vacía no nombran el edificio. Los estados de la
  posesión usan el mismo mecanismo con condiciones excluyentes. Una prueba lo comprueba sobre el texto generado.
- **Cada baronía anota su posición** cuando está seleccionada (`aac_co_sel`, un productor por elemento de
  `GetCountyHoldings`); los botones de Izquierda y Derecha de cada elemento solo se habilitan con su vecina marcada y
  pulsan su propio `GUICountyHolding.OnClick` más `PdxGuiTriggerAllAnimations('holding_view_refresh')`, como el botón nativo.
- **Dos adaptaciones sobre el mismo archivo**: `county_sheet.adapt_window` aplica primero `province_navigation.adapt_view`
  y después la hoja; el archivo ya estaba en el inventario del instalador, no cambia.
- **Sin acciones nativas todavía**: Intro sobre una cultura, un rito, la facción o un edificio no hace nada (abrirían
  ventanas sin lectura que se quedarían con el foco). Las teclas nativas (H asedio, G buscar vasallo, F arrasar, B/N
  condado anterior/siguiente, Alt+Q fijar, Alt+Mayús+1…3 casillas) siguen actuando sin anuncio.

## Pendiente de la fase 2 y de comprobar

- Construir, mejorar, cancelar y reemplazar edificios (`holding_tracks_view`); construir una posesión
  (`holding_type_selection_view`); capital del condado y del reino; arrendamiento; buscar vasallo; arrasar; ir a la facción,
  la cultura, el rito o el lugar sagrado.
- Sin comprobar en el juego: que `GUICountyHolding.OnClick` cambie la baronía sin volver a mostrar la ventana (la hoja
  perdería su identidad si `_hide` y `_show` se repitieran); la clase de ventana que activa la vista (la sonda AACZ1 lo dirá;
  se declara `side='any'` y todas las clases centrales); que `GetCurrentOrConstrucingBuilding` sea válido en los estados
  «desactivado» y «construido» (es la función de la que lee el icono nativo); si `County.GetRite` y los desgloses
  (`AccessControl`, `AccessOpinion`) devuelven lo que muestran los textos nativos.
- Tras la prueba del jugador, revisar `reader.jsonl` (`county_sheet`), la cola de `error.log` (errores de script en
  `GetCountyHoldings`, `GetBuildings` o `GetHoldingStatuses`) y `console.cpp:1245`.

## Comprobación técnica

`tests/test_county_sheet.py`: apertura y relación, recorrido completo sin leer datos ausentes, Izquierda y Derecha con sus
bordes, auditoría de atajos, capa y orden de la hoja, existencia de cada función en `data_types` y que ninguna rama de
casilla sin edificio lo nombre. `tests/test_province_navigation.py` sigue aprobado con las puertas ampliadas.

## Revisión tras la prueba (16 de octubre de 2026)

Pedido del jugador tras probarla: comparar con lo que muestra el juego y añadir lo que falta, incluir todos los tooltips
(comparando con el registro, donde Mayús+V decía «Sin información adicional» en el desarrollo, la cultura, la opinión, el
rito, el titular, las baronías, la peste y el nombre de la posesión) y juntar Estadísticas y Modificadores.

- **Categorías**: ahora cinco. «Estadísticas y modificadores del condado» reúne los datos y los modificadores.
- **Desgloses desplegables**: control, desarrollo, opinión popular y resistencia a la peste dicen «Intro: desplegar el
  desglose»; Intro muestra debajo la lista que el juego da al pasar el ratón (`ValueBreakdown.GetSubValues`, con un segundo
  nivel). `NestedRows` con `available` ligado a la variable `aac_co_ex_<dato>`; Intro la alterna y dice «Desglose
  desplegado/plegado».
- **Tooltips nuevos (Mayús+V)**: relación ampliada del titular, titulares de iure, ocupación (COUNTY_OCCUPIER_TOOLTIP),
  equilibrio de fertilidad, facción en contra, aceptación cultural con su cambio anual, base y registro, rito y fe, cada
  baronía de la lista (tipo, título, titular, arrendatario, terreno y suministros; o «Sin posesión. Controlada por…»),
  capital del condado y del reino, posesión fijada, titular y arrendatario, incursión, fuerte y guarnición, y los estados
  (terreno, hombres de armas acantonados, severidad del invierno, epidemia y leyenda).
- **Faltaba**: las baronías sin posesión se leían «Woxbrigge,.» (ahora «Woxbrigge, sin posesión»); «Desarrollo» repetía su
  etiqueta; la posesión fijada y los botones de trasladar la capital del condado y del señorío (con su tooltip); «se puede
  mejorar» en los edificios construidos.
- Pendiente de probar: los desgloses, `Province.GetRaid.GetEta`, `GetAllFactionNames`, `Epidemic` y la severidad del
  invierno (no estaban en el condado probado) y que `GetVariableSystem.Toggle` despliegue la lista en la hoja.

## Fase 2: acciones (16 de octubre de 2026)

Pedido del jugador: continuar con la fase 2, con las mismas teclas y los tooltips. Regla de siempre: **Intro** abre, elige o
navega; **Ctrl+Intro** hace lo que gasta o destruye; **Mayús+V** lee el tooltip del juego.

**En la vista de condado** (`county_sheet.py`):
- Intro sobre una casilla de edificio abre la ventana de construcción (`GUIBuildingItem.OnClick`; si no está habilitada, dice el
  tooltip del juego). Intro sobre «Baronía sin posesión» abre la elección del tipo (`OnConstructHoldingClick`).
- Ctrl+Intro: cancelar la construcción de una posesión, trasladar la capital del condado o del señorío, fijar o quitar la
  posesión de la barra lateral (como Alt+Q, que sigue sin avisar), revocar el arriendo (la interacción la lee la hoja de
  interacciones), arrasar la posesión y abandonar las tierras (nómadas), estos dos con la confirmación del juego.
- Intro sobre la facción del condado abre F7 y cierra la vista para que su hoja tome el foco (sin comprobar).
- No hay acción para «ir a» la cultura, el rito ni el lugar sagrado: abren ventanas sin lectura. Buscar vasallo (G) queda
  para otra entrega: su ventana de lista no tiene hoja.

**Construcción de edificios** (`county_building_sheet.py`, AACCB1, `aac_cb_`, `holding_tracks_view`). Dos estados en una
categoría, y el cursor salta al primer elemento al pasar de uno a otro:
- *Casilla vacía*: título y consejo del juego, y la lista de edificios con su coste (oro, prestigio, piedad; avisa si no
  alcanza) y su tiempo. Intro abre sus niveles (`ShowDetails`); Ctrl+Intro construye y cierra (`Construct` +
  `CloseSubwindows`); si no se puede, dice el motivo (el tooltip del juego). Mayús+V: tooltip, descripción y efectos.
- *Edificio*: el nombre y el tipo, los niveles anteriores y posteriores y el actual y el siguiente (Intro elige el nivel),
  descripción y efectos, costes del nivel elegido y del siguiente, cada uno con su **desglose desplegable** (Intro), el
  motivo si no se puede construir, la obra en curso, y las acciones: construir o mejorar (`GUITrackItem.OnClick`),
  cancelar, reemplazar y reconstruir un gran edificio con Ctrl+Intro (los dos últimos con la confirmación del juego); ver
  el gran proyecto y volver a la lista con Intro. El Intro y el Alt+C nativos del botón principal ceden ante la hoja.

**Posesión nueva** (`holding_type_sheet.py`, AACHY1, `aac_hy_`, `holding_type_selection_view`): los tipos con
«Ctrl+Intro: construir» o «No disponible: …» y su tooltip (Mayús+V). La ventana no tiene `_show`/`_hide` propios: la hoja la
detecta con un latido.

**Técnica**: las tres ventanas viven en `window_county_view.gui` y las adapta `county_view.py` de una vez (provincias y las
tres hojas), con una sola auditoría y los avisos de teclas de cada hoja; cada hoja del registro escribe el mismo
resultado. Los desgloses pasaron a `breakdown_parts.py`. Registro: `county_building` y `holding_type` antes de `county`
(la que va antes gana el foco) y debajo de F1. El archivo generado pesa unos 2,7 MB (cada desglose desplegable es una
lista anidada de unos 70 KB): si el juego tarda en cargar, es lo primero que recortar.

Un fallo real que cazaron las pruebas: los costes sin aviso de insuficiencia generaban `Concatenate(, …)` (expresión
inválida); se ven en `tests/test_county_building_sheet.py` (lista, edificio, tipos y la ventana combinada).

**Pendiente de probar con lector**: abrir la construcción desde una casilla, construir, mejorar, cancelar y reemplazar; la
elección del tipo; que `GUITrackItem.OnClick` cierre sin dejar la hoja sin foco; la clase de ventana de las dos ventanas
nuevas (AACZ1); Intro en la facción; y el tamaño del archivo.

## Cierre del juego al abrir la construcción (16 de octubre de 2026)

Run c4feebb2: **CK3 se cerró** al pulsar Intro sobre «Edificio principal: Mota» (informe `ck3_20261016_065631`; sin excepción
ni errores en `error.log`; el último mensaje de la hoja fue «Edificio principal: Mota, nivel 1. Intro: abrir»). Causa más probable
(no demostrada: el volcado no da la expresión): la acción de la casilla se llamaba sobre el resultado temporal de una función,
`HoldingView.GetGUIHoldingBuilding.OnClick`, mientras la ventana nativa la llama dentro de un datacontext (`GUIBuildingItem.OnClick`).
La misma forma tenían las acciones de la vista de niveles (`HoldingView.GetTrack.OnClick`, `Cancel`, `Replace`, `GoBack`…).
Cambios:
- `Scalar.context` (motor): los widgets de un dato cuelgan de uno o varios datacontext y su texto, detalle y acciones usan el
  nombre del tipo (`GUIBuildingItem`, `GUITrackItem`, `Province`, `Title` y `Character` en el arriendo). La disponibilidad sigue en cadena.
- `Scalar.lazy` y `Rows.lazy` (motor): sus widgets se crean cuando el dato existe. Los widgets de una hoja corren su ciclo al
  crearse y evalúan el texto aunque no se vea: el coste de prestigio, la obra en curso o el edificio siguiente se leían con el objeto nulo
  (como la vista de tipos de hombres de armas en 0.4.4). Las variantes de coste de la lista de edificios y todos los datos de la hoja
  de construcción son lazy; los desgloses de costes que pueden faltar existen solo con ese coste.
- Prueba de regresión: ningún `onclick` generado llama a una acción sobre `HoldingView.GetGUI…` ni `HoldingView.GetTrack`.
Pendiente de repetir con lector: Intro sobre el edificio principal, una casilla vacía y una construida de las normales.
