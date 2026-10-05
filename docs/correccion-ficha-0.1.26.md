# Selección y lectura breve — 0.1.26

Revisión de la sesión `7208a992-275c-486a-86ed-f1b464a5f3c7` de 0.1.25,
ejecutada por el jugador el 5 de octubre de 2026 en CK3 1.20.0.3.
El jugador informó un problema de selección y exceso de verbosidad.
[Evidencia acotada de la sesión](evidencia/ficha-7208a992-0.1.25.json).

**Instalada en el perfil habitual:** pasan **171 pruebas Python** y **23 de
instalación/reversión**. Verificados los 17 archivos instalados contra el recibo.
Se conservaron intactos los registros de la sesión del jugador. No se arrancó
CK3 durante la corrección. [Hashes y comprobaciones](evidencia/correccion-ficha-0.1.26.json).

## Diagnóstico

El registro muestra cinco aperturas por Alt+I, cuatro salidas por Escape y
lecturas de nombre, edad, cultura, rito, linaje, título e historia del personaje
realmente seleccionado. Se recibieron Harald Hardrada, 51 años, cultura noruega,
Rito romano y dinastía Yngling. Las 106 salidas Tolk fueron aceptadas; este dato
no equivale a una confirmación humana individual de todos los campos.

La selección presentaba un desfase: tras volver de la ficha, se pulsó Abajo
durante la reconstrucción de la colección. La GUI actualizaba entonces el foco
recordado con una lista todavía parcial, antes de llegar a la identidad que
debía restaurar. El lector conservaba su propio cursor y aplicaba las flechas
desde otra posición. La ficha seguía leyendo el seleccionado real, lo que
hacía visible la discrepancia con la fila anunciada.

La reproducción de lógica usa el orden de cinco personajes observado: al
restaurar Harald (posición 3), Abajo antes de procesar su fila debía enfocar a
Svend (posición 4). El generador anterior acababa en Guillermo (posición 2);
la corrección termina en Svend. Se conservaron el resultado anterior y el
corregido en la evidencia. Esto explica el fallo reproducido; las marcas del
teclado por sí solas no prueban el foco exacto del motor al pulsar.

Además, ocho mensajes de dificultad y gobierno fueron rechazados porque el
limpiador no reconocía el estilo `difficulty_medium`, el enlace
`TOOLTIP:GOVERNMENT_TYPE` y el formato `L;`. Se guardaron dos mensajes reales
representativos y se usan en pruebas del decodificador.

## Cambios

- La restauración conserva una identidad estable durante el escaneo. Las
  flechas recibidas durante la carga se aplican en orden, con sus límites, a
  las posibles posiciones de restauración. Se incluyen casos como subir
  repetidamente desde el primer elemento y luego bajar.
- La GUI publica la identidad enfocada en los mensajes AAC4 `end` y
  `navigate`; el contrato `focus: engine` obliga al lector a usarla. Se valida
  contra las filas visibles y no se reconstruye otro cursor a partir de las
  teclas. Las selecciones siguen usando los callbacks nativos.
- Los mensajes de campos pasan a **etiqueta y valor**, por ejemplo «Edad.
  51 años». La categoría se anuncia al cambiar con Re/Av Pág. Se retiran la
  posición y la ayuda repetidas en cada lectura del nombre.
- El nombre localizado del gobierno se obtiene con `GovernmentType.GetName`,
  declarado en el contrato local, para evitar duplicarlo con su icono.
  El decodificador también acepta los formatos concretos observados en los
  mensajes anteriores; los formatos desconocidos continúan siendo errores.
- Los estados internos de colección `complete` y `loading` dejan de aparecer
  en la voz; se conservan en los registros. No se recortan historias ni textos
  narrativos del juego para lograr una voz más breve.

## Verificación y siguiente prueba

Las pruebas cubren la intercalación de flechas entre filas de un escaneo,
restauración por identidad, límites de navegación, un cursor viejo del lector,
habilitación exclusiva del receptor correspondiente y decodificación de los
mensajes reales antes rechazados. La validación física de **0.1.26** sigue
pendiente; no se considera resuelta en el juego solo por pasar estas pruebas.

Con NVDA abierto y CK3 cerrado, ejecutar
`D:\repos\ck3\dev_start_character_details.bat`. Seleccionar con Intro, abrir
Alt+I, cerrar con Escape y recorrer otra persona, también durante la carga.
Después de Intro, abrir Alt+I y comprobar que su nombre coincide. Repetir con
una tercera persona y comprobar la lectura breve de edad, dificultad y gobierno.
Alt+I repite el campo; Arriba/Abajo lo cambia y Re/Av Pág cambia de categoría.

El subtítulo tiene un problema de localización distinto: el motor devolvió
«de» y registró errores de `bookmark_hastings_norway_subheading`; también hay
errores de una etiqueta de personaje relacionado. No se consideran validados
esos textos ni se reconstruyen desde datos históricos. La ficha de campaña,
rasgos, habilidades y relacionados siguen fuera de la cobertura entregada.
