# Corrección del contexto de reglas — 0.1.16

## Evidencia y diagnóstico

La sesión `01d0c4a9-e334-4299-8a4e-602ff9c2114f` de 0.1.15 publicó dos inicios
de inventario de reglas, ambos con 81 elementos, sin filas ni finalización. La
primera apertura duró unos 31 segundos. DLC completó 29 filas y la validación;
AACD1 ya no rechazó ventanas. La ausencia de filas no prueba que no se
instanciasen widgets ni que las expresiones fueran demasiado grandes. Las
afirmaciones previas en ese sentido se consideran hipótesis no demostradas.

Se encontró una incompatibilidad verificable con el contrato exportado:

- `runtime/probe/logs/data_types/data_types_uncategorized.txt:76228`:
  `JominiGameRules.GetSelectedCategoryIndex` devuelve `CVector2i`.
- `runtime/probe/logs/data_types/data_types_common.txt:453`:
  está disponible `GetString_CVector2i`, que devuelve `CString`.
- La GUI original usa ese vector como `selectedindex` del desplegable.
- El observador utilizaba `IntToString(GetSelectedCategoryIndex)` al capturar
  el contexto y en la condición de estabilidad de todas las filas y del final.

La conversión incorrecta explicaba una condición que impedía todo avance. La
validación viva posterior confirmó el avance y la finalización tras corregirla.

## Implementación

Se usa `GetString_CVector2i` para guardar y comparar ambos componentes de la
categoría. No se toma solo el primer eje ni se sustituye el contexto por una
constante. Se conserva el modelo vivo, los controles nativos y las comparaciones
por objetos; no se cambia la estructura de las filas ni se habilitan acciones.

Al cambiar de ventana, la compañera registra la interrupción de cualquier
inventario pendiente con `valid: false` y `received_count`, antes de invalidar
sus referencias. Antes el `reset()` borraba esa evidencia sin registrarla.

## Verificación

Una prueba usa las 81 claves del archivo de reglas de la instalación y representa
el índice como un vector. El evaluador rechaza la conversión antigua; la GUI
corregida emite todas las filas y el final mediante AACI1 y el receptor valida el
inventario. Cambiar solo el segundo componente, manteniendo el mismo tamaño de
lista, invalida el resultado. Otra prueba verifica la interrupción sin filas.
Son pruebas técnicas; no simulan el despacho físico ni prueban la ejecución del
motor. La representación textual concreta del vector sigue siendo del motor.

Comandos: `python -B -m unittest discover -s tests -q` y
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1`.

Resultado: **103 pruebas Python y 21 de instalación aislada aprobadas**.
Instalada con CK3 cerrado, sesión `0e5ba276-61d5-4911-bbad-8ca9b121d1c8`.
Verificada la conversión corregida en la GUI instalada. Hashes en
[evidencia](evidencia/correccion-reglas-0.1.16.json). Estado: implementado,
comprobado técnicamente, instalado y confirmado en el motor por el jugador.

## Validación viva

La sesión `761e4904-25b9-4821-926c-d6692a6e9c18` abrió Reglas desde Opciones y
publicó un inicio, 81 filas con estado `known` y un final. A los 11,922 segundos
de la apertura, la compañera registró `identity_validation` con `valid: true` y
sin errores. La ventana siguió abierta hasta cerrarse por teclado y el foco volvió
a Nueva partida. Las 12 emisiones Tolk fueron aceptadas; `reader.stderr.txt` y
`error.log` quedaron vacíos. Esto confirma el inventario y la recuperación de
ventana; la lectura y edición individual de reglas siguen fuera de esta entrega.
