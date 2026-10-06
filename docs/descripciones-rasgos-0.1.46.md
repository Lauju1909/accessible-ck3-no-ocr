# Revisión de la prueba y descripciones de rasgos — 0.1.46

El jugador confirmó «Bien. Ahora funciona» y pidió revisar el log antes de
hacer commit. La sesión `6c1fedfd-e5b5-4892-b314-1830522c7d23` acredita
la carga de rasgos de personalidad de dos gobernantes en 867:

- Causantín II MacCináed de Alba, ID 15162: Arbitrario, Revanchista y Paranoico.
- Rhodri II de Gwynedd, ID 12538: Diligente, Ambicioso e Impaciente.

La dificultad de partida se publica como Normal para ambos. Hay 102 salidas
Tolk aceptadas, 91 controles, siete transiciones de ventana y stderr vacío.
No hay errores GUI ni animaciones vacías en el registro nativo de esta prueba.
Sus nueve errores proceden de tutorial, historia de personajes y sucesión de
CK3. Estos datos confirman la corrección de carga de 0.1.45 dentro del
recorrido observado; no confirman las descripciones completas.

## Fallos encontrados

Cinco errores de protocolo silencian las descripciones: tres intentos sobre
Causantín y dos sobre Rhodri. El parser se detiene en `stress_gain_icon` o
`stress_loss_icon`. Los mensajes contienen también iconos de temor, piedad,
prestigio, modificadores de mando, conjuras, viaje y posturas de vasallos que
todavía no estaban admitidos. Además incluyen `F;`, `positive_value`,
`negative_value` y enlaces nativos de rito, religión, rasgo, conjura y postura.
Quitar únicamente el primer icono habría dejado otros fallos ocultos.

Se incorporan los quince iconos observados con su significado conforme a
la localización nativa y esos formatos concretos. `GAME_TRAIT` admite el
centinela uint32 `4294967295` observado para enlaces sin propietario.
Se conservan números, signos, porcentajes, párrafos, efectos religiosos,
opiniones y descripciones narrativas. Iconos desconocidos, formatos ajenos
e identificadores malformados siguen rechazándose.

## Validación y entrega

Los 60 mensajes reales de ficha de la sesión se conservan en
`tests/fixtures/lobby-text-6c1fedfd.json`. Tras la corrección, los 60 se
decodifican sin errores. Las cinco descripciones conservan los rasgos y
efectos de ambos personajes. Pasan 21 pruebas enfocadas de ficha/texto/rasgos
y las cuatro de iconos. Véase
[la evidencia JSON](evidencia/descripciones-rasgos-0.1.46.json).

El commit solicitado queda pendiente porque la condición «si no hay bugs»
no se cumple en esta sesión. La reproducción automatizada de los textos
corregidos no se presenta como confirmación física de su lectura.

Instalada 0.1.46 con CK3 cerrado, sesión de generación
`ae503599-e604-4cd7-b5f4-326db9044773`. Verificados por hash los 19 archivos.
Los hashes confirman que los tres registros revisados se conservaron sin
cambios. No se arrancó CK3. Pendiente de prueba física de las
cinco descripciones recuperadas con teclado y lector.

La suite general iniciada antes de esta corrección pasó sus 241 pruebas en
314,061 s; no incluía la nueva fixture. La verificación final de la corrección
son las 21 pruebas de ficha/texto/rasgos y las cuatro de iconos indicadas arriba.
`git diff --check` pasa.
