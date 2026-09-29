# Foco y demora en colecciones — 0.1.8 experimental

Fecha: 2026-09-29. Corrección solicitada tras la ejecución del jugador de 0.1.7, sesión `04f5e9c0-48ed-4602-84bb-5a85b0be6ade`.

## Diagnóstico observado

La sesión tuvo 46 cargas completas, sin errores del protocolo. Cada movimiento volvía a publicar inicio, todas las filas y fin: carga media de 1,094 s, máximo de 1,657 s. Mientras tanto, el receptor vertical estaba deshabilitado. Cuatro pulsaciones verticales llegaron durante la carga y no tuvieron callback. El quinto escenario y el quinto personaje sí estaban en las filas, pero no llegaron a enfocarse en ese recorrido; no se diagnosticó una omisión de datos.

## Corrección

- Las flechas verticales mantienen su atajo fijo y `enabled` condicionado por ventana, sección y modificadores, sin bloquearse durante la carga.
- Las pulsaciones se acumulan en un lote ordenado de `U` y `D`. El lote solo se vacía al transferirse al buzón único, cuando está libre. Las pulsaciones posteriores esperan en el siguiente lote. Se conserva el orden incluso en los extremos; no se usa una suma neta.
- AAC3 añade `navigate`, con sesión, generación, revisión, colección y contexto. El receptor solo aplica un lote a una colección completa y vigente. Descarta duplicados y mensajes atrasados, de otra ventana o de otra sesión.
- Mover el foco ya no reconstruye la colección. Cada entrada de sección sí la reconstruye y conserva la identidad enfocada. Cambios de contexto, cantidad o generación invalidan la captura. El rollover de revisión conserva el lote pendiente hasta terminar la reconstrucción.
- La carga inicial sigue siendo necesaria; las flechas recibidas durante ella se aplican al finalizar. Las ráfagas pueden anunciar directamente su destino final, sin encolar frases atrasadas.
- No se añaden acciones de selección, fichas ni campaña; Empezar/Alt+C mantienen sus protecciones.

La guía Python se aplicó a los contratos tipados y a las pruebas de orden, límites y descarte de mensajes. No se usa el gancho de diagnóstico del teclado como fuente alternativa de navegación ni se envían órdenes del motor desde la compañera.

## Verificación

71 pruebas Python aprobadas y 19 de instalación aislada aprobadas. Incluyen recorrido con las filas reales de la sonda `.4`, quinto elemento, lotes alternados en los límites, duplicados, carga incompleta, contexto/cantidad incorrectos y rollover de generación.

Prueba interna de CK3 aprobada: sesión `74721d59-06e8-414d-96d3-c47a7d105070`, 46 mensajes AAC3 y 21 vistas. Se alcanzaron las tres fechas, los cinco escenarios y los cinco personajes, incluidos «A las puertas» y Roberto. Solo hubo cinco cargas, una por entrada de sección; ninguna por movimiento vertical. Al regresar a escenarios se enviaron siete movimientos separados por 0,12 s durante la carga: `DDDDUDU`. Llegaron en orden y terminaron en el cuarto escenario, como corresponde al empezar en el quinto. Se conservó la selección original, ningún personaje fue seleccionado, se observó el retorno al menú y `error.log` quedó vacío. [Evidencia con hashes del payload](evidencia/lectura-colecciones-74721d59-06e8-414d-96d3-c47a7d105070.json).

Una preparación previa se interrumpió durante la carga inicial para sustituir el diario acumulativo por lotes con buzón exclusivo; no produjo datos de colecciones y no se cuenta como validación del motor.

La corrección elimina el coste de transmitir todas las filas en cada flecha: cada lote necesita un solo mensaje de navegación. La sonda interna no acredita latencia física; esa medición se obtuvo después en la ejecución del jugador descrita abajo.

Instalada mediante `dev_install.bat` en el perfil habitual, sesión `2a2c57b5-cc99-4681-9ba8-e0751349df66`, variante normal sin navegación automática. Se cerró únicamente el CK3 del perfil de prueba. La instalación base del juego y los registros de la última ejecución del jugador no se modificaron.

## Prueba del jugador

**Confirmada**, sesión `464de9f6-e48c-44f7-b392-c31452730160`, con teclado físico y NVDA. Se registraron 35 pulsaciones completas, 38 instantáneas y 38 salidas Tolk aceptadas, sin errores de protocolo o colección ni salidas rechazadas.

Dentro de colecciones hubo 17 pulsaciones verticales, 17 callbacks y 17 mensajes de navegación en idéntico orden: ninguna pérdida. La latencia desde la pulsación física hasta el mensaje aceptado fue de 100,9 ms de media, mínimo 47 ms y máximo 172 ms. Una secuencia de tres Abajo separadas por aproximadamente 235–250 ms llegó en orden hasta el cuarto escenario. Se enfocaron las tres fechas, los cinco escenarios —incluido «A las puertas»— y los cinco personajes —incluido Duque Roberto—. Intro sobre un escenario fue absorbido una vez por la protección, la selección continuó en `bm_1066_rags_to_riches`, no se seleccionó personaje ni se inició campaña, y Atrás recuperó `main/new`.

El `error.log` conserva referencias fallidas a reglas históricas de RICE, VIET y otros mods, ya observadas antes de esta revisión. No contiene errores AAC, de GUI ni de consola atribuibles a 0.1.8. [Informe resumido de la sesión](evidencia/validacion-jugador-0.1.8.json).

Quedan fuera de esta confirmación la repetición automática de una tecla mantenida y Escape. Selección, fichas e inicio de campaña continúan deliberadamente sin implementar.
