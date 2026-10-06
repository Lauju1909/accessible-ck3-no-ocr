# Lectura de personajes y campos de ficha — 0.1.48

El usuario pidió corregir los dos problemas diagnosticados en la sesión
`f77994eb-4b0b-417d-b512-b996e524ef50`: silencios de Shift+V según el
personaje y datos presentes en su descripción general pero ausentes en la
ficha navegable de Alt+V.

## Textos rechazados

Los 19 errores de la sesión corresponden a realización espiritual (16),
influencia (1), tiempo (1) y la marca tipográfica `V;` en herencia (1).
CK3 entrega el contenido; el decodificador lo rechazaba. Se incorporan los
tres iconos con sus significados de la localización nativa y esa marca
concreta, manteniendo el texto, las cantidades y los signos. No se suprimen
metadatos desconocidos de forma indiscriminada.

Los 147 mensajes reales de ficha y consulta se conservan en
`tests/fixtures/lobby-text-f77994eb.json` y se decodifican completos tras la
corrección. La regresión comprueba las consultas antes silenciosas, además
de la herencia con «3 títulos más» y los tooltips que ya funcionaban.
La evidencia de diagnóstico original queda en
`docs/evidencia/diagnostico-shift-v-f77994eb.json`.

## Campos accesibles mediante Alt+V

Identidad permite recorrer con Arriba/Abajo: nombre, edad, género,
orientación sexual, nombre de nacimiento, personalidad, dificultad de
partida y dificultades del personaje. Nombre de nacimiento usa la misma
condición `HasRegnalName` y el mismo getter que la consulta general.
Cuando no corresponde, se anuncia que no hay un nombre distinto indicado.

Después de Señor y sucesión, la nueva categoría Situación contiene
Ubicación o encarcelamiento e Información adicional. Se llega con Av Pág
y se recorren sus campos con las flechas. Ubicación respeta la condición
original de encarcelamiento: en ese caso identifica al captor. Información
adicional usa `HasObscuredText`/`GetObscuredText`; cuando no está presente
anuncia su ausencia. Se conserva la condición nativa sobre lo que se expone.

Los cinco getters añadidos se comparten con el texto general de Shift+V,
para evitar valores distintos entre las dos lecturas. No se cambia la
selección del gobernante al recorrer sus campos. La consulta individual
de cónyuge y heredero mantiene su estado pendiente.

## Verificación

Pasan las 25 pruebas enfocadas de ficha/textos/rasgos y las cuatro de iconos.
Las nuevas pruebas recorren las teclas del adaptador hasta los campos
añadidos, comparan sus valores con el tooltip general y verifican los casos
con y sin nombre regio, encarcelamiento e información adicional.
Los resultados generales e instalación constan en
[la evidencia JSON](evidencia/ficha-y-tooltip-0.1.48.json).

Pendiente de prueba física de los nuevos campos y las lecturas recuperadas.
La reproducción automatizada no se presenta como confirmación humana.

Instalada con CK3 cerrado, sesión de generación
`4b911828-226a-4d1c-9ffa-10c9eb44feb1`. Verificados por hash los 19 archivos.
Los hashes de debug.log, error.log y reader.jsonl coinciden con la revisión:
se conservaron los registros. No se arrancó el juego.

La suite general completa pasa: 246 pruebas en 254,075 s.
`git diff --check` no detecta problemas.
