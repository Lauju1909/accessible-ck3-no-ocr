# 0.4: gobernante de las vecinas y sonda de vecinos del señorío

Estado: **implementado y comprobado técnicamente; pendiente de instalar y de prueba
física.**

Decisiones del jugador (13 de octubre de 2026): en Ctrl+Mayús+1…0, el gobernante del
condado vecino. Para Ctrl+Mayús+G: vecinos del **señorío** (no de la provincia) que no
están bajo el dominio del personaje, **agrupados por niveles**, **con los vecinos por
mar**, la forma **intermedia** (el soberano y, en el detalle, por dónde toca la
frontera), un **menú propio** y `setup_scope` aceptado. Antes del menú, esta sonda; el
jugador pidió evaluar también si puede dar la **dirección** de cada vecino.

## Gobernante de las vecinas (Ctrl+Mayús+1…0)

- AACP1 lleva una sección nueva, `AAC_NEIGHBOR_HOLDER`: el titular del mismo título que
  ya da el nombre (`GetTitleByKey(…).GetHolder.GetUINameNoTooltip`), como Alt+X.
- «Condado de Maguncia, norte. Gobernante: Arzobispo Siegfried de Maguncia.»; «tú» si
  es tuyo. Mar y casilla vacía no cambian: allí el título es el propio condado
  (respaldo, porque `Select_CString` no cortocircuita) y la compañera no lo dice.
- Provincia = condado: es el titular del condado, no el de la baronía capital.

## Sonda de vecinos (Ctrl+Mayús+G en F1)

La GUI no tiene ninguna lista de vecinos de un señorío. Los scripts del juego sí, y la
localización personalizable de tipo `character` puede recorrerlas en `setup_scope`
(solo efectos de interfaz, que según `_custom_loc.info` no pueden modificar la partida)
y nombrar el elemento elegido en su texto. Cada casilla es una entrada:
`CharacterWindow.GetCharacter.Custom('AAC_RV_F3')` da el tercer vecino. Con F1
enfocada, Ctrl+Mayús+G publica **una vez** las 94 casillas en un mensaje AACRV1
(buzón `aac_rv_outbox` en el emisor único) y la compañera dice un resumen.

Casillas (orden: mayor rango y, a igual rango, mayor señorío):

| Código | Contenido |
|---|---|
| F1…F20 | `neighboring_and_across_water_top_liege_realm_owner` filtrada con `character_is_realm_neighbor = root` |
| U1…U20 | la misma lista sin filtrar (la del reino del señor supremo, según el wiki) |
| V*j*_1…3 | vasallos directos de F*j* que tocan el señorío (*j* ≤ 6): la frontera |
| D*j* | F*j* toca con un condado propio |
| L1…L3 | señor directo, su señor y el siguiente |
| S*k*_1…8 | vasallos de L*k* (sin la rama del personaje) que tocan su señorío |
| LD*k* | L*k* toca con un condado propio |

Cada vecino: título principal, nombre, clave del condado capital y «tierra» o «mar»
(`character_is_land_realm_neighbor`). Los textos y claves comparten
`aac_province_probe.txt` y `aac_province_l_*.yml` (sin cambiar el inventario del
instalador); sus hashes se comprueban frente al juego.

**Rumbo.** Los scripts no tienen coordenadas. El generador ya obtiene de
`provinces.png` el centro de cada condado; ahora los guarda (`ProvinceMap.centers`,
caché `province-map-2`) y los entrega en el manifiesto (`realm_neighbors.centers`,
3476 condados). La compañera calcula el rumbo de capital a capital, con la misma
convención que las vecinas: desde Middlesex, Lothian queda al norte, Ruán al sur y
Kent al sureste (prueba con el mapa real). Es aproximado para señoríos grandes (la
capital de Francia no es su frontera con Inglaterra); el de los vasallos fronterizos
(V) es más útil y queda registrado.

## Qué debe hacer el jugador

1. Instalar (`dev_install.bat`) y arrancar (`dev_start.bat`).
2. Ctrl+Mayús+1…0 desde la capital: el nombre, el rumbo y el gobernante.
3. Abrir F1 propia (Harold de Inglaterra, 1066) y pulsar **Ctrl+Mayús+G**. Se oye
   «Sonda de vecinos de …», los vecinos de fuera del reino con rumbo y «por mar», la
   frontera de cada uno y, si el personaje es vasallo, los vecinos por niveles.
4. Repetir con un vasallo (por ejemplo, un conde o duque inglés) y con un vecino
   extranjero (Intro sobre un retrato lleva a su F1).
5. Anotar si la respuesta tarda.

## Qué se revisa después en los registros

- `reader.jsonl`: `realm_neighbors_probe` con todas las casillas, `unrecognized`
  (casillas sin resolver) y el tiempo desde `key_input ctrl_shift_g`.
- `error.log`: errores de `customizable_localization`, `ordered_`, `setup_scope` o de
  funciones de datos (`aac_rv`); `debug.log`: `console.cpp:1245`.
- Semántica: F frente a U (¿filtra al señorío del personaje?), tierra frente a mar,
  niveles de un vasallo, coherencia de los rumbos con el mapa conocido.

## Run 3ffb1866: resultado

Harold II de Inglaterra (1066), dos pulsaciones sin retraso notado. Los 12 soberanos
filtrados (F) y sin filtrar (U) coinciden (rey independiente) y llenaron las 12
casillas: hay más. Rumbos coherentes: Escocia norte, Gwynedd noroeste, Deheubarth y
Morgannwg oeste, Francia sureste, Bretaña suroeste, Sacro Imperio este; por mar, Irlanda,
Man, las Suðreyjar, Francia, Bretaña y el Sacro Imperio. Ninguna casilla sin resolver.

Fallo corregido: con `position = N` fuera de la lista el juego recorta al último
elemento (`jomini_scriptlists.cpp:406`, 44 errores) y la frontera repetía vecinos
(Ducado de Holanda tres veces, Flandes, Perfeddwlad y Galloway dos). Ahora
`min = N max = N check_range_bounds = no`, y 20 soberanos. Error.log sin otros errores del
mod; los de `court_scene` son del juego.

## Evaluación: categorías desplegables

Petición del jugador: agrupar en listas que Intro despliega y pliega, como los dominios
de F2: lo de por mar (ultramar) aparte y por región (Leinster y Munster juntos).

Agrupaciones posibles, con los datos de esta partida:

- **Regiones geográficas del juego** (`geographical_region.txt`, nombres traducidos):
  demasiado amplias. «Britania» reúne Escocia, Gales, Irlanda y las islas.
- **Reino de iure de la capital del vecino** (vivo en el juego, o fijo desde
  `landed_titles`): Irlanda (Munster, Dubhlinn, Úlster), Gales (Gwynedd, Deheubarth,
  Morgannwg), Escocia (Escocia, Man, Suðreyjar), Francia, Bretaña, Francia Oriental
  (Sacro Imperio). Coincide con el ejemplo; falla en señoríos grandes: la capital del
  Sacro Imperio está en Gotinga, pero toca Inglaterra por Holanda (Frisia).
- **Reino de iure de la frontera** (recomendado): los scripts tienen
  `character_to_title_neighboring_kingdom` y su variante `_and_across_water_` (los reinos
  de iure con condados vecinos del señorío) y
  `character_to_title_neighboring_and_across_water_county`. Cada grupo es un reino que
  toca el señorío y contiene a los soberanos que tienen allí condados fronterizos. El
  Sacro Imperio iría en Frisia, y Escocia en «por tierra» y también en ultramar por las
  islas.
- **Imperio de iure**: un nivel más amplio (Britania, Francia, Alemania).

Propuesta de árbol:

- Categoría **Por tierra** (Re Pág/Av Pág): Reino de Escocia ▸ Escocia; Reino de Gales ▸
  Gwynedd, Deheubarth, Morgannwg.
- Categoría **Ultramar**: Reino de Irlanda ▸ Munster, Dubhlinn, Úlster; Reino de Escocia ▸
  Suðreyjar, Man; Reino de Francia ▸ Francia; Reino de Bretaña ▸ Bretaña; Reino de
  Frisia ▸ Sacro Imperio.
- Categorías **Dentro de <señorío del señor>** para un vasallo, con el mismo
  agrupamiento.
- Cada reino es una fila que Intro despliega y pliega («Reino de Irlanda, 3, plegado»);
  cada soberano, «Gran ducado de Munster: Gran duque Murchad, oeste»; Mayús+V, la frontera
  (sus vasallos fronterizos); Intro sobre un soberano, su F1; Mayús+Intro, su menú de
  interacciones.
- Coste: se calcula al abrir solo la lista de reinos; los soberanos de un reino, al
  desplegarlo; la frontera, con Mayús+V. La sonda evaluó 78 casillas por pulsación sin
  retraso.

Antes del menú hace falta una sonda corta de las listas `character_to_title_…` (su
semántica no está comprobada) y probar un vasallo.

## Segunda sonda: árbol por gobernantes

Decisiones del jugador (13 de octubre de 2026), en lugar de agrupar por reinos: ordenar
por gobernante, de mayor a menor rango. Cada soberano vecino es una lista plegada; al
desplegarla salen solo sus vasallos con frontera contigo (duques), plegados a su vez, y
dentro de cada uno sus vasallos con frontera (condes). Sus condados propios en la frontera
son entradas dentro de su lista («tierras propias»). Por mar se dice en cada entrada. Dos
pestañas (Re Pág/Av Pág): la primera con los que tienen algo que desplegar; la segunda con
los que no (condes sueltos), sin plegar. **Intro sigue abriendo la ficha; Derecha
despliega e Izquierda pliega.** Mayús+Intro, menú de interacciones. Un vasallo ve a su
propio soberano como una entrada más, con tu rama recorrida pero sin ti.

La sonda (misma tecla, 146 casillas) comprueba ese árbol:

| Código | Contenido |
|---|---|
| R0 | tu soberano (`top_liege`), si eres vasallo; paso «senor» |
| R1…R12 | soberanos vecinos (filtrados), mayor rango y señorío primero |
| A*r*_1…6 | vasallos directos de R*r* (r ≤ 4) que tocan tu señorío o son tu señor o superior |
| C*r*_1…4 | condados propios de R*r* en tu frontera, por tierra o mar (`character_to_title_neighboring_and_across_water_county`) |
| H*r*_1…4 | lo mismo desde sus títulos (`ordered_held_title`, solo tierra), para comparar |
| A*r*_*j*_1…4 | tercer nivel: vasallos de A*r*_*j* (r ≤ 2, j ≤ 3) con frontera |
| C*r*_*j*_1…3 | condados propios de A*r*_*j* en tu frontera |

Qué se mira en el registro: que no haya repeticiones ni errores `jomini_scriptlists` (la
corrección `min`/`max`); que C y H coincidan por tierra y que C añada los de mar; que el
tercer nivel salga; y, **con un vasallo** (un conde o duque inglés), que R0 sea tu rey,
que tu rama aparezca sin ti y que no se cuele ninguno de tus vasallos.

Limitación conocida: el orden lo dan los scripts (rango y tamaño); no pueden ordenar por
rumbo porque no tienen coordenadas. El rumbo se dice en cada entrada.

## Run f6452d57: «Sin vecinos» para todos

Harold de Inglaterra y el earl de Leinster: todas las casillas vacías. Causa: en `ordered_`,
`max` es el final **sin incluir** (el juego: «min = 0 max = 10» toma los 10 mejores, «max =
1» el primero; error.log: «Max of 0 or less»). Con `min = max = N` el rango quedaba vacío.
Ahora `min = N-1 max = N`. Además, las casillas de condados (C) recorrían los condados
vecinos con un gobernante sin fijar: unos 50 000 errores de script («Invalid right side
during comparison 'scope'», «Undefined event target 'aac_rv_t0'»). Ahora solo se recorren
con el gobernante fijado (`scope:… ?= { root = { … } }`). Pendiente de repetir la prueba.

## Run a7047ac5: el árbol funciona

Respuesta en 0,06–0,1 s; ningún error del mod en error.log ni `console.cpp:1245`.

- **Harold de Inglaterra**: 12 soberanos (casillas llenas; puede haber más), ordenados por
  rango y tamaño. Bajo el Sacro Imperio, el duque de Holanda (con Zelandia y sus condados
  propios Westfriesland y Holanda); bajo Francia, Normandía (Évreux, Bayeux, Avranches, Eu)
  y Flandes (Boulogne, Guînes; Brujas e Ypres propios); bajo Escocia, Lothian, Strathclyde,
  Atholl y Fife, y Gowrie y Linlithgowshire propios por mar; bajo Gwynedd, Penllyn y
  Perfeddwlad, y Anglesey y Eryri por mar. Sin repeticiones.
- **Earl de Ossory**: Munster (con Ormond), Dubhlinn, Athlone y Leinster, todos por tierra.
  En 1066 Ossory es **independiente**: el caso del vasallo (R0, «tu señor») sigue sin
  probar.
- Condados propios: la lista de condados vecinos del señorío (C) da lo mismo que los
  títulos (H) por tierra y añade los de por mar: el menú usará C.

Fallos corregidos:

- El paso del productor corría dos veces por pulsación: dos mensajes y la secuencia de
  dos en dos. Ahora decide primero (`aac_rv_go`) y solo publica una vez.
- Tras empezar otra partida, la primera sonda de Ossory se descartó como repetida (la
  secuencia de la GUI vuelve a empezar). La compañera solo descarta ahora el mensaje entero
  repetido (el reenvío del emisor).

## Run b3d5da06: el vasallo

Duque Eadwin de Mercia, vasallo de Harold (el jugador). **R0 es el Reino de Inglaterra**
(«tú», paso «senor»); bajo él, los otros vasallos de Harold que tocan Mercia: Northumbria
(con Lindsey y el Riding Oeste propios), Dorset (con Somerset), Northamptonshire, y Devon y
Cornualles por mar; y las tierras propias de Harold en la frontera, Oxfordshire y Wiltshire.
Mercia no aparece (tu rama sin ti). Ningún soberano extranjero: la lista del reino de
Inglaterra, filtrada al señorío de Mercia, queda vacía (Mercia no toca Gales ni el mar con
otro reino; Cheshire y Shropshire son de otros señores en 1066). C coincide con H. Sin
errores del mod, 0,125 s.

El juego instalado era anterior a las dos últimas correcciones (sin `aac_rv_go`): la
pulsación volvió a dar la secuencia 2, y esas correcciones siguen sin probar en el juego.

Para el menú: el gobernante de R0 puede ser el jugador («tú»); desde la ficha de otro
personaje, «tu señor» confunde: decir «su señor» (relativo al personaje de la ficha).
Harold llenó las 12 casillas de soberanos: el menú necesita más casillas y «y N más».
