# Menú de vecinos: por tierra y por mar, soldados y guerra (0.5.16)

Pedido del jugador (22 de octubre de 2026), sobre el menú de Ctrl+Mayús+G en F1 (`neighbors_sheet.py`, docs/vecinos-0.4.md):

1. Los personajes con vasallos y los que no los tienen van en la misma sección: primero los que tienen vasallos y después los que no.
2. Solo los que limitan **por mar** pasan a la sección 2, tengan vasallos o no.
3. Tras el nombre se dice su capacidad militar.
4. Se dice si está en guerra.

Ejemplo del jugador: «Earl Diarmait mac Donnchad de Leinster, este. soldados x, en guerra.»

## Qué hace ahora

- **Re Pág/Av Pág** alterna entre «Vecinos por tierra» y «Vecinos por mar» (antes, «con vasallos» y «sin vasallos»). Cada sección vacía dice «Ninguno.».
- En cada sección, las raíces con algo que desplegar van primero y las sueltas después; dentro de cada grupo, por rango y tamaño del señorío (el orden de
  los scripts). Arriba/Abajo pasan del último con vasallos al primer suelto sin salir de la sección; Arriba desde el primer suelto entra en lo desplegado del último con
  vasallos por el final.
- «Por mar» es el criterio que ya existía en cada entrada: el soberano no toca el señorío del personaje por tierra (su señorío ni el de sus vasallos) y no es su
  señor. Quien toca por tierra y también por mar va en «por tierra». El propio señor de un vasallo («su señor») va en «por tierra».
- Cada **gobernante** (soberano, duque o conde del árbol) dice: nombre, rumbo, «por mar» o «su señor»; después «soldados N» y «en guerra» si lo está; al final, si
  tiene hijos, sus vasallos y condados propios y «plegado» o «desplegado». Los **condados propios** no dicen soldados ni guerra: son de su gobernante, ya leído.
  - «Rey Malcolm III, norte. soldados 1200, en guerra. 2 vasallos y 1 condado propio, plegado.»
  - «Conde Uhtred, norte. soldados 90.» · «Condado de Gowrie, norte, por mar.»
- «Soldados» es `Character.GetMilitaryStrengthText`, la cifra que F1 lee como «Fuerza militar» y que el juego rotula «soldados» (`action_can_call_ally_desc`). Es la
  misma que en la lista de personajes fijados (Murchad: 905, Harold: 3797).

## Cómo funciona

- **Sección de cada raíz**: entrada nueva `AAC_NB_np` (localización personalizable de tipo character), pedida al soberano vecino con la ficha como segundo alcance
  (`X.Custom2('AAC_NB_np', ficha)`, como las cuentas `AAC_NB_nv` y `AAC_NB_nc`): `senor` si la ficha es vasalla de X, `tierra` si un condado de la ficha toca por
  tierra uno de X o de sus vasallos (el criterio de `touches(..., water=False)`) y `mar` si no. Se evalúa al abrir, una vez por raíz. Claves de texto nuevas:
  `aac_nb_np_tierra`, `aac_nb_np_mar`, `aac_nb_np_senor`.
- **Orden**: al abrir se guardan, por raíz, su sección (`aac_nb_sec_r`: `land`/`sea`) y su clase (`aac_nb_cod_r`: `land_tree`, `land_loose`, `sea_tree`, `sea_loose`), y por
  clase una lista enlazada (`nxt_<clase>_r`, `prv_<clase>_r`, primera y última). Por sección, `nx_<sección>_r` y `pv_<sección>_r` (los que ya usaban Arriba/Abajo)
  enlazan el último «tree» con el primer «loose» y el primer «loose» con el último «tree». La navegación de `Tree` no cambia. Unas 580 sentencias al abrir (antes, unas 250),
  todas lecturas y escrituras de variables.
- **Soldados y guerra**: el productor de texto del nivel lee de la clave del título ya guardada (`aac_nb_pk`, ahora escrita antes que el texto)
  `GetTitleByKey(…).GetHolder.GetMilitaryStrengthText` y `.IsAtWar`, solo para personas (no para condados propios). Una evaluación por movimiento. El mensaje AACNB1 pasa de 11 a 13
  campos: `…~paso~soldados~guerra` (`guerra` o vacío).
- **Voz** (`province_model.neighbor_text`): frase del nombre y el rumbo; frase de soldados y guerra; frase de vasallos y estado.
- Cambios de nombre internos: categorías `by_land`/`by_sea` (antes `with_vassals`/`without_vassals`), grupos del cursor `land:`/`sea:` (antes `tree:`/`loose:`).

## Comprobado y pendiente

**Comprobado técnicamente** con las pruebas de `tests/test_neighbors_sheet.py` (mundo simulado: Escocia con vasallos por tierra, Morgannwg suelto por tierra, Francia con vasallos
por mar e Irlanda suelta por mar con rango mayor que ambas, para probar que el orden de cada sección no es el de las raíces) y la generación completa del mod.

**Pendiente del jugador** (sin probar en el juego):

1. Instalar, abrir F1 de un personaje con vecinos por tierra y por mar y pulsar Ctrl+Mayús+G: comprobar que «Vecinos por tierra» trae primero los que tienen vasallos y que
   «Vecinos por mar» agrupa los que no tocan por tierra (con Murchad de Munster, el gran duque Áed de Connacht, que hoy se lee «por mar», debe pasar a la segunda sección).
2. Comprobar «soldados N» contra la «Fuerza militar» de la ficha del mismo gobernante y «en guerra» contra el estado de la ficha.
3. Revisar `error.log` (entrada `AAC_NB_np`, `GetMilitaryStrengthText`, `IsAtWar`) y `console.cpp:1245`; el tiempo de apertura (más sentencias y una evaluación más por raíz) en `reader.jsonl`.
