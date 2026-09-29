# Iconos de las descripciones — 0.1.13

## Alcance y corrección

La sesión `97bc9458-c5d7-421a-8e86-0be10bf5e8c6` rechazó seis filas: Del arroyo al trono y sus cinco personajes. El receptor no reconocía sus iconos, por lo que las colecciones de escenarios y personajes quedaban incompletas.

Se añade un diccionario explícito de significado en español para leyendas de CK3, contenido especial de historia, diplomacia, aprendizaje, intriga, administración, marcial y advertencia. Se admiten la notación fuente `@icon!` y la notación evaluada U+0016. Los iconos desconocidos producen un diagnóstico que incluye su identificador; no se borran silenciosamente.

La cobertura se contrasta con los 19 escenarios definidos para 867, 1066 y 1178 y las descripciones de sus personajes, incluidos personajes anidados con localización disponible. La prueba recorre sustituciones `$clave$` y referencias de conceptos en español e inglés. No quedan iconos encontrados en esas descripciones fuera del diccionario. Advertencia se añade además porque aparece en textos asociados del directorio de bookmarks. Esto no acredita accesibilidad de eventos, de otros controles de Nueva partida ni de todos los iconos de CK3.

## Verificación

- `python -B -m unittest discover -s tests -q`: 81 pruebas aprobadas.
- `powershell -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1`: 19 pruebas aisladas aprobadas.
- Reproducción del log actual, sin reparar ni modificar sus mensajes: 35/35 mensajes AAC4 aceptados, cero errores del decodificador y cero errores del almacén de colecciones. Se obtienen seis vistas completas de fechas, cinco de escenarios y dos de personajes. La última es Duquesa Matilda, con «Estilo de vida: aprendizaje» y su biografía.

## Confirmación del jugador

La sesión `2fef4628-5007-440b-9157-fa6d3e45868a`, ejecutada con 0.1.13, registró 70 mensajes de colección, 35 vistas y 42 salidas Tolk, todas aceptadas. No hubo errores de protocolo, colección, voz ni espera.

El recorrido anunció las cinco descripciones de escenarios visibles de 1066 y los cinco personajes en ambos sentidos. Los anuncios conservaron párrafos e incluyeron Leyendas de CK3 y los estilos de vida diplomacia, aprendizaje, intriga, administración y marcial. El jugador confirmó que funciona.

Intro produjo una sola activación de grupo, una de escenario y una de personaje. Matilda apareció seleccionada después; el bloqueador de confirmación permaneció en cero y no se inició campaña. La sesión termina en el resumen «Del arroyo al trono» y no valida Atrás, Escape, las otras fechas en ejecución viva ni el inicio de campaña.

Estado: implementado, comprobado técnicamente y confirmado por el jugador con teclado y lector para el recorrido observado de 1066. [Evidencia estructurada](evidencia/validacion-jugador-0.1.13.json).
