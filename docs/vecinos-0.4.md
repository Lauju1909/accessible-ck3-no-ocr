# 0.4: menú de vecinos del señorío (Ctrl+Mayús+G en F1)

Estado: **implementado y comprobado técnicamente; pendiente de instalar y de prueba
física.** Sustituye a la sonda (docs/sonda-vecinos-0.4.md, runs 3ffb1866 a b3d5da06).

## Qué hace

Con la ficha de un personaje abierta (F1), **Ctrl+Mayús+G** abre un menú encima con los
señoríos que rodean el suyo y no están bajo su dominio, como un árbol por gobernantes:

- Cada soberano vecino es una entrada plegada: «Rey Malcolm III de Escocia, norte, 2
  vasallos y 1 condado propio, plegado».
- **Derecha** despliega: debajo salen solo sus vasallos con frontera (también plegables,
  con sus propios vasallos con frontera) y sus condados propios en la frontera.
- **Izquierda** pliega; en un hijo sin desplegar, sube a su padre.
- **Arriba/Abajo** recorren lo visible, entrando en lo desplegado.
- **Re Pág/Av Pág**: «Vecinos con vasallos en la frontera» y «Vecinos sin vasallos en la
  frontera» (los sueltos, sin plegar). **Desde 0.5.16** son «Vecinos por tierra» y «Vecinos por
  mar» (con vasallos primero en cada una), y cada gobernante dice sus soldados y si está en
  guerra: docs/vecinos-tierra-mar-0.5.16.md.
- **Intro** abre la ficha del gobernante (en un condado propio, la de su señor) y cierra el
  menú; **Mayús+Intro**, su menú de interacciones; **Mayús+V**, su relación contigo; **Alt+V**
  repite; **Escape** o Ctrl+Mayús+G vuelven a F1.
- «Por mar» en cada entrada que no toca por tierra. Si el personaje es vasallo, su propio
  soberano es una entrada más («su señor»), con su rama recorrida y sin él.
- Orden: mayor rango y, a igual rango, mayor señorío (los scripts no pueden ordenar por
  rumbo). Al abrir se dice la categoría y la primera entrada; cada apertura empieza plegada.

## Cómo funciona

- **Datos**: localización personalizable de tipo character con `setup_scope` (solo efectos
  de interfaz). Las raíces se piden al personaje de la ficha (`Custom('AAC_NB_R3')`); los
  hijos de cualquier gobernante X, a X con la ficha como segundo alcance
  (`X.Custom2('AAC_NB_v3', ficha)`, `scope:second`). Un nodo se identifica por la clave de su
  título principal y su gobernante es `GetTitleByKey(clave).GetHolder`: así cualquier nodo
  abre su ficha y da sus propios hijos. 102 entradas en `aac_province_probe.txt`; textos en
  `aac_province_l_*.yml` (sin cambio de inventario del instalador).
- **Límites**: 30 soberanos (se avisa en la categoría si hay más), 12 vasallos y 12 condados
  propios por gobernante («más de 12» si hay más), tres niveles.
- **Hoja** `neighbors_sheet` (AACNB1) en la capa de diálogos del registro, encima de F1, sin
  ventana del juego: la abre la tecla y la mantiene un latido dentro de la ficha
  (`aac_nb_on`); F1 cede su Escape y su Retroceso (`enabled` en sus `blockoverride`) mientras
  está abierta, y abrir o cerrar F1 la cierra.
- **Cursor**: la ruta (raíz, hijo, nieto) en variables y en el cursor de la hoja
  («tree:3/v2/c1»). Lo caro se calcula al abrir (claves, cuentas y orden de las raíces) y
  al desplegar una raíz (claves y cuentas de sus vasallos); Arriba/Abajo solo leen
  variables; el texto del nodo se calcula una vez por movimiento, en un productor por nivel.
- **Voz**: la GUI publica datos técnicos («AACNB~capital~nivel~tipo~estado~vasallos~
  condados~título~gobernante~capital~paso»); la compañera dice el gobernante (o el condado),
  el rumbo de capital a capital con los centros de los condados del manifiesto
  (`neighbors_map`), «por mar» o «su señor», las cuentas y el estado.

## Qué debe confirmar la prueba

1. Que el menú se abre, toma el foco y Escape vuelve a F1 sin cerrarla.
2. Recorrido con Harold: Escocia, Gales, Francia con Normandía y sus condes, por mar.
3. Un vasallo (Eadwin de Mercia): «tú, su señor» con los vecinos de dentro del reino.
4. Intro abre la ficha del gobernante enfocado (también un conde de tercer nivel).
5. Que no haya errores de `customizable_localization`, `jomini_scriptlists` ni de alcances
   en error.log, ni `console.cpp:1245` en debug.log; si se nota retraso al abrir o al
   desplegar.

Tamaño: `window_character.gui` crece unos 220 KB (de 1,10 a 1,32 MB) y `hud.gui` unos 95 KB.

## Run f8564bb1: primera prueba del menú

Funciona el recorrido con Harold (Sacro Imperio, Francia con Normandía, Escocia con sus
duques y Gowrie, Gwynedd con Penllyn y sus condados), Derecha, Izquierda, Re/Av Pág, Intro
a la ficha y Escape a F1; sin errores del mod en error.log ni `console.cpp:1245`.

Fallos corregidos:

- **Un vasallo no veía a los soberanos extranjeros** (Northumbria sin Escocia; Penllyn sin
  Inglaterra; Kent sin Francia por mar): `character_is_realm_neighbor` solo servía entre
  vasallos de un mismo reino y para un rey. La frontera se mide ahora con la lista de
  condados vecinos del señorío del personaje (`character_to_title_neighboring_and_across_water_county`,
  comprobada por la sonda también en vasallos): un gobernante es vecino si él o sus
  vasallos tienen uno de esos condados; «por tierra» con la lista sin mar. Las raíces salen
  de los soberanos que tocan el reino de su soberano (`top_liege`) y que tocan su señorío.
- Abrir otra ficha con Intro (o que el juego abriera otra) anunciaba «Vecinos… Sin datos de
  este vecino»: la identidad de la hoja incluía al personaje. Ahora es solo la apertura, y
  el menú se cierra si la ficha pasa a otro personaje (`aac_nb_who`).
- Tras Escape, un latido tardío volvía a abrir el menú: el latido solo marca con el menú
  pedido.
- Al abrir se vacían ruta, grupo y texto de una apertura anterior (un primer mensaje sin
  categoría fue rechazado por la compañera).

## Run 5e5a6b8d: los vasallos ya ven fuera

Sin retraso notado y sin errores del mod. **Funciona la frontera por condados**: Penllyn ve
Inglaterra («tú, sureste», con Mercia ▸ Herefordshire y Shropshire) y Deheubarth; Suðrland
(vasallo de Noruega) ve a su señor, Escocia y las Suðreyjar por mar; Malcolm ve Inglaterra
con Northumbria ▸ Bernicia y Dunholm; Warwickshire, a Harold («su señor») con Mercia y
Northamptonshire.

Corregido: tras Intro aún se colaba un anuncio («tú, 1 vasallo» o «Sin datos»): el vigilante
del HUD borraba la identidad antes de soltar el foco y la hoja, viva en la ficha, se
anunciaba otra vez. La hoja usa ahora `valid` (menú pedido para el personaje de la ficha):
deja de existir en cuanto Intro lo cierra. El primer mensaje sin categoría vuelve a salir
una vez: el productor exige ahora una de las dos categorías.

## Run df801379: sin fallos

Intro abre la ficha del gobernante sin anuncio previo del menú; Morgannwg (vasallo galés) ve
Inglaterra con Mercia, Dorset, Devon y Cornualles (por mar) y Deheubarth. Sin errores del mod
ni `console.cpp:1245`. Commit autorizado por el jugador.
