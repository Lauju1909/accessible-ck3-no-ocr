# Opción de evento con fervor, divergencia y enlaces al rito principal y a la fe — 0.7.8.1

Pedido del jugador (7 de noviembre de 2026, captura de la carta «Saludos, Cacique Cathalán de Úlster»: el insularismo adopta el
dogma Santidad de la naturaleza): revisar el registro de la prueba de 0.7.8 y un error de lectura del evento.

Estado: **corregido, comprobado técnicamente** con el texto real de la sesión (`test_description_icons`, `test_lobby_text` y
los módulos que usan la limpieza de textos: 207 pruebas) **y confirmado por el jugador** (sesión 22854134). Solo cambia la compañera.

## Causa (sesión bf8e3ebc, run ac53d54d)

La carta se leyó entera. La opción «Que así sea» no: cuatro `protocol_error` «AACE1: Icono de descripción no reconocido:
fervor_icon» y «No se pudo leer este elemento del evento» cada vez. Su descripción (las consecuencias) traía cuatro elementos
que `collection_model._clean_description` no conocía:

| Elemento | Texto en el registro | Arreglo |
| --- | --- | --- |
| Icono de fervor | `\x15TOOLTIP:GAME_CONCEPT,fervor_i \x16fervor_icon!` | `fervor_icon` → «Fervor» |
| Icono de divergencia | `\x15TOOLTIP:GAME_CONCEPT,divergence_i \x16divergence_icon!` | `divergence_icon` → «Divergencia» |
| Rito principal con id 0 | `\x15ONCLICK:RITE,0 \x15TOOLTIP:RITE,0 L; rito romano` | `RITE` y `FAITH` aceptan el id 0 (son índices de la base de datos y el primero es 0) |
| Fe con su clave | `\x15ONCLICK:FAITH,12 \x15TOOLTIP:FAITH,christian_faith L; calcedonio` | se retiran `ONCLICK/TOOLTIP:FAITH` con id o con clave |

Ahora se lee: «El rito del insularismo se ha desviado más del rito principal del rito romano, lo que provoca que el fervor anual
disminuya más rápido. La divergencia aumenta en 5 Divergencia. El fervor calcedonio disminuye en 5.0 Fervor.»

## Iconos de conceptos añadidos de una vez

Un icono desconocido rechaza la fila entera y, en un evento, deja la opción sin leer. Se añaden a `DESCRIPTION_ICONS` los 76 iconos
que faltaban de los conceptos `game_concept_*_i` de la localización española de CK3 1.20 (aliado, artefacto, desgaste, control,
desarrollo, dominio, renombre, opinión, estrés, tesoro, anzuelo, derecho, obediencia, mérito, etc.), con el nombre de su concepto.
Diez solo tienen icono y se nombran a mano: Constructor, Cauteloso, Conquistador, Desobediencia, Constructor piadoso, Crecimiento
de la probabilidad de éxito, Probabilidad de éxito máxima, Aterrorizado, Impredecible y Belicoso. `alert_icon` se dice «Alerta».
`test_all_icons_keep_semantic_text_in_source_and_engine_forms` los comprueba todos.

## Riesgo que sigue

Iconos que no son de conceptos (`@x_icon!` sueltos en la localización) y otros tipos de enlace siguen rechazando la fila.
`test_lobby_text` cambia: `TOOLTIP:RITE,0` ya no es un texto mal formado; se prueba `RITE,-1`. El 0 sigue siendo error en los
demás tipos (personaje, conjura…).

## Confirmado en el juego (sesión 22854134, run aa96db94)

La misma carta volvió a salir: «Opción 1 de 1. Que así sea.» con sus consecuencias decodificadas, e Intro la eligió (el juego
anunció «Rito cambiado» y volvió a Campaña). Sin `protocol_error`, sin `console.cpp:1245`; `error.log` solo con errores del juego.
