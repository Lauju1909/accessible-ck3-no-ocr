# 0.7.12: memoria de CK3 y geografía del vestíbulo

Pedido del jugador (8 de noviembre de 2026): medir cuánta memoria ocupa CK3 y averiguar por qué el mod la aumenta tanto, si la compañera solo lee lo que pasa en el juego.

**Estado:**
- **Implementado y comprobado técnicamente.**
- **Medido en partida:** CK3 baja de 13,2 a 9,1 GB.
- **Probado por el jugador:** el navegador geográfico (G en «Elegir otro personaje»), incluida la proyección viva de ducados.

## Mediciones (en partida, la misma partida guardada)

| Ejecución | Memoria física de `ck3.exe` | Memoria reservada |
|---|---|---|
| Sin mod (lanzador de Paradox, 01:47) | 7,8 GB | 10,7 GB |
| 0.7.11 completo y compañera (01:55) | 13,2 GB | 16,1 GB |
| 0.7.11 sin el `multiplayer_lobby.gui` adaptado (02:03) | 9,0 GB | 11,9 GB |
| **0.7.12 y compañera (02:31)** | **9,1 GB** (máximo 9,2) | **12,0 GB** |

- **La compañera** ocupa unos 150 MB.
- **Tercera ejecución:** el `multiplayer_lobby.gui` adaptado (36 MB) se sustituyó a mano por el original (31 KB). CK3 y la compañera se lanzaron con los pasos de `start.bat`, pero sin su comprobación de hashes. Después se restauró el archivo.
- **Medición sin mod:** se tomó dos minutos después de arrancar. Su `debug.log` se sobrescribió, así que no consta que la partida ya estuviera cargada.
- **0.7.12:** se midió 2 minutos y 36 segundos después de leer la partida (`InitPostRead` a las 02:28:28).
- **Registros de esa ejecución:** sin errores del mod en `error.log` y sin `console.cpp:1245`.

## Causa

`geography_gui.loaders()` generaba un estado `aac_geo_load_<menú>` por cada menú del navegador geográfico. Eran 1.290 estados con 146.698 sentencias `on_finish`: 33,6 MB, el 99 % del vestíbulo.

- **Menús estáticos:** 1.006 menús, con 3.916 entradas.
- **Menús con ducados:** 284 menús, con 5.036 filas candidatas y 104.412 sentencias de proyección viva (`load_rows`).

Los datos son unas 9.000 filas, pero CK3 conservaba esas sentencias durante toda la sesión, también en campaña: unos 4,2 GB.

Una comparación aproximada con el resto del mod:

| | Expresiones | Llamadas a funciones | Memoria |
|---|---|---|---|
| Vestíbulo | 148.000 | 688.000 | ~4,2 GB |
| Resto del mod | 99.000 | 1,44 millones | ~1,2 GB |

No hay un coste por expresión único que explique las dos cifras, así que no se da por establecido.

## Cambio

- **`tools/geography_table.py` (nuevo).** Escribe las filas en localización, con valores técnicos iguales en los nueve idiomas: 38.709 claves, unos 2,1 MB por idioma.
  - **Sal de cada menú:** `aac_gs_<menú>`. Seis menús usan la sal `b` para no repetir el hash de una clave del juego.
  - **Datos del menú:** recuento `aac_g<sal>_<menú>_n` y, por fila, clave, tipo, hijo y ducado de origen (`aac_g<sal>_<menú>_<i>_k|t|c|o`). Sin hijo u origen, el valor es `-`: ninguno queda vacío.
  - **Tablas compartidas:** sucesor y saltos de cada posición (`aac_g_next_`, `_up_`, `_dn_`, `_pu_`, `_pd_`).
  - **Respaldos válidos:** `aac_g_void_*`, `aac_g_vm_n` y `aac_gs_void`. `Select_CString` no cortocircuita, y así `Localize` nunca recibe una clave inexistente.
  - **Colisiones:** el generador falla si una clave fija repite un hash. Cada menú prueba sales hasta no repetir ninguno, incluidos los de las claves de vecinos y acantonamiento.
  - **Archivo:** las claves van en `localization/<idioma>/aac_province_l_<idioma>.yml` (`province_navigation.write_data`), así que el inventario del instalador no cambia.
- **`geography_gui.loaders()`: un solo estado, `aac_geo_load`, con 1.564 sentencias.**
  - Desenrolla 62 casillas, una por cada fila del menú más largo.
  - Lee cada fila con `Localize(Concatenate(...))` y calcula en vivo si el ducado tiene titular.
  - Escribe **las mismas variables `aac_geo_<menú>_*` que 0.7.11**: recuento, primera y última fila, y por fila clave, tipo, hijo, origen, presencia, posición y saltos.
  - Teclado, acciones, publicaciones, contratos y anuncios no cambian.
  - Una carga ajena (otro menú, vestíbulo cerrado) solo escribe en `aac_geo_void_*`.
- **`geography_projection.load_rows` sale del código de producción.** El generador anterior queda como referencia de pruebas en `tests/geography_reference.py`.
- **Tamaños:** `multiplayer_lobby.gui` pasa de 36 MB a 2,2 MB, y la interfaz del mod de 91 MB a 58 MB.

## Verificación

- **`test_geography_table` (nuevo):** el cargador nuevo escribe las mismas variables que los 1.290 estados de 0.7.11 en todos los menús reales, en tres casos:
  - todos los ducados con titular;
  - todos vacantes;
  - alternos, con títulos no disponibles en la fecha.

  Se comparan 84.438 variables por caso, con el mismo evaluador reutilizado entre menús. El simulador falla si se pide una clave de localización inexistente.

  La prueba también comprueba:
  - la recarga de un menú tras cambiar las vacantes;
  - que una carga ajena no escribe nada del menú;
  - que no hay colisiones de hash;
  - un único estado con menos de 2.000 sentencias.
- **Pruebas existentes adaptadas:**
  - `test_geography`: añade `Localize` al simulador.
  - `test_holder_projection`: ejecuta el cargador nuevo.
- **Resultados:**
  - Geografía: 39 pruebas aprobadas.
  - `test_campaign_start`, `test_lobby_*`, `test_neighbors_sheet`, `test_province_navigation`, `test_station_probe` y `test_interaction_menu_outliner`: 119 aprobadas.
  - `test_events` aprobado.
- **Instalado** con `dev_install.bat`, sesión `c8296d6f-f7ac-4580-a1a6-81f89b739034`.

**Probado por el jugador (sesión c8296d6f, escenario de 867):**
- G dice «Región. Antigua Persia. 1 de 21».
- Europa ▸ Europa Occidental ▸ Britania: Inglaterra e Irlanda «Sin titular», Alba con su rey.
- Alt+V abre la ficha de Causantín II y Escape vuelve a «Reino de Alba… 3 de 4». Retroceso vuelve a «Britania. 4 de 4».
- Germania, uno de los menús con sal `b`, dice «Reino de Baviera. Titular: Rey Ludwig II… 1 de 9» y abre su ficha.
- Cada lista se anuncia entre 0,02 y 0,17 s después de la tecla.
- Sin `protocol_error` ni `console.cpp:1245`, y sin errores del mod en `error.log`; los nuevos son de escenas de corte del juego.

Con esto queda comprobado en vivo `Localize` con una clave construida.

**Probada después la proyección viva:** el Reino de Inglaterra dice «Ducado. Gran ducado de Cornualles. Titular: Gran duque Dumnarth II… 1 de 22». Dentro, Cornualles tiene 2 condados y el último dice «Último nivel». No hay errores nuevos. Falta recorrer la lista de Inglaterra hasta el final, donde van los condados de los ducados vacantes.

Lo que se previó probar: Nueva partida, elegir escenario y «Elegir otro personaje», G, recorrer regiones y entrar hasta un reino con ducados vacantes. Hay que comprobar:
- nombres;
- posiciones «N de M»;
- condados de ducados vacantes al final;
- Retroceso;
- Alt+V.

Es la primera vez que `Localize` recibe claves construidas en el vestíbulo; el precedente son los nombres de mar de los vecinos (0.2.7).

## Fuera de alcance

- **El resto del mod:** unos 1,2 GB sobre el juego sin mod, con dos expresiones de 1,1 MB de `aac_sg_native_return` en `hud.gui`.
- **El resumen de batalla de 0.7.11:** solo su ventana subía el pico de arranque de 15,9 a 26,2 GB. Es una anomalía propia, no se explica por el vestíbulo y sigue desactivado.
