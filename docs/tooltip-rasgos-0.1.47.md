# Shift+V: rasgos y personas relacionadas — 0.1.47

La sesión `53594273-1ae0-4b93-b661-10d3b812ebd3` contiene veinte errores
de protocolo que silencian descripciones de rasgos y consultas generales.
El motor entrega los textos completos. Los nombres de rasgos se leen,
pero las descripciones se rechazan por los enlaces nativos `TENET` de dogmas
religiosos y los iconos `gold_icon` y `virtue_icon`, no contemplados en 0.1.46.
No hay errores GUI/animaciones; stderr está vacío. Los errores nativos de
tutorial, historia, sucesión y religión mantienen su alcance propio.

## Comportamiento observado del atajo

En Rasgos, Shift+V cambia a Descripción de rasgos y el motor publica ese
campo. La sesión registra el fallo de decodificación posterior: la tecla
llega al callback y la fuente de datos está disponible.

En Cónyuge y Heredero, el receptor actual cambia al tooltip general del
gobernante principal. No consulta ni abre la ficha del cónyuge o heredero.
Esto es una función pendiente, no un fallo de selección de esos personajes.
La consulta general también se silencia al incluir los rasgos rechazados.
Por ejemplo, Shilki tiene cónyuge Sarica y heredero Batir; la lectura de
esos nombres está observada, pero Shift+V sigue vinculado a Shilki.
En otro personaje, Khinialon, los campos anuncian Soltero y Sin heredero
disponible. No convertir esos estados en personas ficticias.

## Corrección

Se admiten los formatos concretos `ONCLICK:TENET,<clave>` y
`TOOLTIP:TENET,<clave>`, conservando sus etiquetas y efectos. Los dos
iconos se anuncian como Oro y Virtuoso, conforme a la localización nativa.
Formatos ajenos, claves malformadas e iconos desconocidos siguen rechazándose.
No se modifica el comportamiento del atajo sobre Cónyuge y Heredero.

Los 129 mensajes reales de ficha y consulta geográfica se conservan en
`tests/fixtures/lobby-text-53594273.json`. Todos se decodifican sin errores
tras la corrección. Se comprueban Belicismo, peso de pecado 90, Oro,
Virtuoso, porcentajes y nombre del cónyuge, además de conservar los rechazos
de metadatos malformados. Pasan 22 pruebas de ficha/texto/rasgos y cuatro
de iconos. Véase [la evidencia JSON](evidencia/tooltip-rasgos-0.1.47.json).

La nueva lectura requiere prueba física con teclado y lector. No hay commit
porque los fallos del registro mantienen pendiente la condición del jugador.

Instalada con CK3 cerrado, sesión de generación
`bc6af657-bc08-43f0-8ea8-d8f0dfceb2cf`. Verificados por hash los 19 archivos.
No se arrancó CK3 y se conserva la sesión de registros revisada.
La instalación no acredita todavía la lectura física corregida.
