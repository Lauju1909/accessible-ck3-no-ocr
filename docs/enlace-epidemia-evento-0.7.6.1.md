# Descripción de evento con enlace a una epidemia — 0.7.6.1

Pedido del jugador (7 de noviembre de 2026, captura del evento «Malos augurios de Oriel»): «Revisa este evento. No se lee al completo».

## Causa (sesión ea6554ef)

La descripción del evento nombra el brote de la peste con un enlace:
`el brote de ONCLICK:EPIDEMIC,3 TOOLTIP:EPIDEMIC,3 L; gripe del humor frío!!! estaba bajo control…`.
`collection_model._clean_description` no conocía el tipo `EPIDEMIC`; el `` quedaba y la compañera rechazaba el mensaje AACE1 de la
descripción («Descripción de colección con caracteres de control»). Con la flecha abajo desde el título se oyó «No se pudo leer este elemento
del evento»; el título, las dos personas y las opciones con sus consecuencias sí se leyeron. Es el mismo fallo que la conjura en 0.7.3.1.

## Corrección

`EPIDEMIC` se añade a los tipos con id numérico cuyos enlaces se retiran (personaje, título, conjura, artefacto, guerra…). Un tipo
desconocido o un id 0 o no numérico siguen siendo un error, para que un enlace nuevo se vea en el registro. Solo cambia la compañera; la GUI
generada es la misma salvo el número de versión.

## Segundo fallo: icono del estrés crítico (sesión af1283c7)

Con la descripción ya leída, la opción 2 («Se las tendrán que arreglar») seguía sin leerse: «AACE1: Icono de descripción no reconocido:
stress_critical_icon». Su consecuencia es `Ganas 20 stress_critical_icon! de Estrés (crítico) porque eres Generoso`. El icono
(`texticons.gui`, `icon_stress_gain_critical.dds`) se añade como «Estrés crítico». Además, los efectos de estrés de los eventos escriben el
concepto tras el icono, y leerlo duplicaba la palabra: la opción 1 decía «Pierdes 8 Ganancia de estrés. de estrés porque eres Generoso».
`_describe_icon` omite ahora un icono `stress_*` seguido de «de estrés»; sin esa continuación sigue leyéndose («+10 Ganancia de estrés.»).

## Pruebas

* `test_description_icons`: la frase real se limpia a «La última vez que pregunté, el brote de gripe del humor frío estaba bajo control…».
* `clean_event_text` sobre el mensaje real del `debug.log` de la sesión da los cuatro párrafos completos, de «Mi mi Jefe de espías lerthan
  irrumpe…» a «…estaba bajo control…».
* `test_events` y las pruebas de versión.
* `test_description_icons` también con las dos consecuencias reales de estrés: «• Ganas 20 de Estrés (crítico) porque eres Generoso» y
  «• Pierdes 8 de estrés porque eres Generoso»; un icono de estrés suelto sigue leyéndose.
* **Confirmado por el jugador (sesión af1283c7)**: la descripción se lee entera.
* **Confirmado por el jugador (sesión ff6aa73d)**: la opción 2 y sus consecuencias se leen («Ganas 20 de Estrés (crítico) porque eres
  Generoso») y la opción 1 dice «Pierdes 8 de estrés porque eres Generoso». Sin errores de protocolo ni `console.cpp:1245`.
