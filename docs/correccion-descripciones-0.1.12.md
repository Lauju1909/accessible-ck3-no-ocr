# Corrección de descripciones — 0.1.12

La sesión `d8653aff-7c80-4b67-8a78-f8d58fe72054` de 0.1.11 produjo 25 errores «Encuadre de texto AAC4 inválido» y ocho «Descripción de colección con caracteres de control». Se aceptaron 14 filas, pero ninguna vista de colección: sus mensajes de inicio no eran válidos. Los anuncios de resumen y Atrás sí continuaron.

El productor emitía siete barras después del conteo antes de `AAC_DESCRIPTION` en begin/end/navigate. Necesita siete para llegar al campo de nombre vacío y otra para iniciar el marcador. Se separan ahora ambas piezas al construir el mensaje.

El motor publica formato tipográfico mediante U+0015, no el carácter # de la localización fuente. El receptor retira formatos conocidos antes de validar controles y conserva saltos de párrafo. Temüjin y Yamuja añaden enlaces GAME_CONCEPT, fuente, tamaño e icono U+0016 de contenido especial: se conservan las etiquetas evaluadas y se traduce el icono a texto. Los controles desconocidos siguen siendo errores diagnosticables.

Las dos regresiones iniciales fallaron contra 0.1.11. Una evalúa las expresiones del productor real para begin/row/end/navigate, fragmenta los bytes, los entrega al decodificador y al almacén de colecciones y comprueba el anuncio final con nombre y descripción. Otra prueba usa el formato observado del motor; una tercera cubre el prefijo real de contenido especial de Temüjin.

Verificación: `python -B -m unittest discover -s tests -q`, 79 aprobadas; `powershell -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1`, 19 aprobadas. Reproducción acotada del log real: tras reparar únicamente el separador histórico en memoria, el receptor acepta 47/47 mensajes (22 filas, seis inicios, seis finales y 13 movimientos), incluidas ocho descripciones, sin errores. No se modificaron los logs originales. Esta reproducción no es una ejecución nueva del motor ni una confirmación auditiva.

Estado: implementado y comprobado técnicamente. Pendiente de instalar y probar con teclado y lector: recorrer fechas, escenarios y personajes, escuchar sus descripciones completas, interrumpir con otra flecha, seleccionar con Intro y volver. Empezar conserva su protección.
