# Enlace de colecciones al lector — 0.1.7 experimental

**Actualización:** la ejecución del jugador detectó pulsaciones descartadas durante cargas. [0.1.8 corrige ese bloqueo y la recarga por flecha](navegacion-colecciones-0.1.8.md). La indicación de esperar entre flechas y el diseño por recarga descritos abajo son históricos.

Fecha: 2026-09-29. Base: CK3 1.19.0.6; los hashes de GUI, ejecutable, atajos y definiciones se comprueban al generar. Se reutilizan las identidades de la sonda `.4`, sin repetir su cambio automático de escenario.

## Recorrido implementado

Desde `dev_start.bat`, entrar en Nueva partida con Intro y cerrar la bienvenida mediante el recorrido de 0.1.6 si aparece. El resumen anuncia la fecha e instrucciones.

- Izquierda/Derecha: resumen → grupos de fechas → escenarios → personajes destacados → Atrás. Se detiene en los extremos.
- Arriba/Abajo dentro de una colección: elemento anterior/siguiente. Esperar a que termine «Cargando colección» y se anuncie el elemento antes de otra flecha vertical. Las flechas horizontales permiten salir durante la carga.
- Cada elemento anuncia nombre evaluado, posición entre filas visibles, selección y disponibilidad. Enfocar una fecha, escenario o personaje no cambia la selección original.
- Para repetir: salir de la sección y regresar; se conserva la identidad enfocada. Arriba en el primer elemento o Abajo en el último también repite.
- Desde personajes, tres Izquierda regresan al resumen. Desde el resumen, Abajo conserva el acceso directo a Atrás; Intro sobre Atrás vuelve al menú y recupera Nueva partida.

Los escenarios y personajes pertenecen a la selección efectiva del juego, no al grupo o escenario que se está leyendo. En la configuración observada son los escenarios de 1066 y los personajes de `bm_1066_rags_to_riches`. Los nombres de filas ocultas no se publican ni se ofrecen como destinos.

Intro y Alt+C siguen protegidos frente a Empezar. No se añade selección ni apertura de fichas; biografías, descripción extensa, tutorial y campaña siguen pendientes. Escape conserva el alcance anterior; esta entrega no aporta confirmación física de esa tecla.

## Implementación

`tools/bookmark_accessibility.py` inserta observadores de los tres modelos vivos. Las flechas tienen atajos fijos y disponibilidad condicional mediante `enabled`; los receptores anteriores de Arriba/Abajo ceden fuera del resumen y Atrás. Los nuevos receptores tienen contadores de diagnóstico AACD1.

AAC3 comparte el único emisor de Nueva partida con AAC2 y AACD1. Cada recorrido vertical o entrada de sección reconstruye una instantánea: inicio, filas y fin. Publica sesión, ventana, generación, revisión, colección, contexto padre, intención, cantidad, identidad, índice, visibilidad, selección, disponibilidad, estado de identidad y nombre. El índice ordena; no identifica. La procedencia y las identidades admitidas están en el manifiesto.

`companion/collection_model.py` mantiene la colección separada del historial de voz. Solo confirma una instantánea con todos sus índices y sin identidades visibles duplicadas, desconocidas, ambiguas o ajenas al contexto. Descarta mensajes caducados y de otras sesiones. Distingue carga, lista vacía, lista completa y error. Si falta el final durante doce segundos, anuncia lectura incompleta. La vuelta a otra sección permite reintentar.

El foco se conserva por identidad al reconstruir. Si desaparece, se escoge la fila que ocupa su posición anterior, o la última si esa posición ya no existe, y se anuncia el traslado. Las ventanas nuevas invalidan las colecciones anteriores. Ningún mensaje recibido llama al motor ni selecciona personajes.

La guía Python del proyecto se aplicó a los modelos de mensajes y transacciones: dataclasses, contratos tipados y validación al recibir datos.

## Comprobaciones y límites

- 66 pruebas Python aprobadas: protocolo fragmentado incluso dentro de UTF-8, filas ocultas, duplicadas, desconocidas y ambiguas; colección vacía e incompleta; caducidad, cambio de sesión y modal; reordenación y desaparición; repetición de las filas de la evidencia `51a70912` con el receptor nuevo.
- 19 pruebas de instalación aislada aprobadas, incluidas migración desde el inventario de 0.1.6 y conservación de un archivo ajeno en la nueva ruta.
- Primera comprobación interna del motor, sesión `d72fd4a2`: cambió de sección pero no inició la publicación. Se sustituyó el `_show` del hijo por un `trigger_when` explícito condicionado por sección y revisión. No se atribuye este fallo al teclado ni al lector.
- Comprobación del motor corregida: **aprobada**, sesión `2f6d47a2-f595-4cfb-9501-21e6d0179ecb`. Llegaron 109 mensajes AAC3 y 30 vistas (carga/completa). Se recorrieron las tres fechas, los cinco escenarios visibles y los cinco personajes, conservando `bm_1066_rags_to_riches` y sin seleccionar personajes. Se observó el retorno al menú y `error.log` quedó vacío. [Evidencia y hashes del payload de prueba](evidencia/lectura-colecciones-2f6d47a2-f595-4cfb-9501-21e6d0179ecb.json).
- Confirmación por el jugador con teclado y lector: pendiente. Las pruebas Python y las animaciones internas no acreditan despacho físico ni audición.

Comandos ejecutados:

```powershell
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
python -B tools/probe_collection_reading.py
```

El último prepara un perfil aislado para comprobar el nuevo enlace. Su manifiesto `probe.json` sirve como argumento a `python -B tools/probe_collection_reading.py --check RUTA`. No forma parte del mod instalado. No es la sonda de identidades `.4`, no selecciona otro escenario y no inicia campaña.

La revisión final se instaló mediante `dev_install.bat` en el perfil habitual, sesión de instalación `85a86d31-a7f6-4b62-ae1f-10708d5a489f`. Se retiró la variante `.4` y quedó la variante normal, sin navegación automática. Se cerró únicamente el proceso del perfil aislado de prueba. La primera reinstalación esperó a que terminara efectivamente ese proceso; el instalador rechazó escribir mientras CK3 seguía abierto.

Para la validación humana posterior, registrar el recorrido anterior, retorno, una repetición, tecla mantenida y cambio de primer plano en `aac-dev-logs/current/reader.jsonl`. Las nuevas entradas son `collection_message`, `collection_view` y `collection_error`; los anuncios aceptados siguen registrados como `snapshot` y `tolk_output`.
