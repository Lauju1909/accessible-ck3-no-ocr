# Titulares con apodos: silencios corregidos en 0.1.35

El jugador confirmó el recorrido geográfico de 0.1.34 y señaló elementos
sin anuncio. En la sesión `fe7f3814-1753-48db-8b3d-b93004fb67d3`, cuatro
mensajes AAC5 fueron rechazados: Noruega dos veces, Uppland y Skara.
El juego sí publicó sus nombres y titulares, pero el decodificador rechazó
el metadato `U+0015 TOOLTIP:NICKNAME,<clave>,<id de personaje>`.

Se reconoce ese formato concreto y se conserva íntegro el texto localizado
que viene después, incluidas comillas y apodo. No se aceptan enlaces de tipo
desconocido ni metadatos malformados, y no se suprimen caracteres de control
indiscriminadamente. La corrección del decodificador compartido sirve también
para otros campos que reciban el mismo formato.

La reproducción del log completo pasa de 132 a 136 controles válidos y de
cuatro a cero errores de protocolo. Se recuperan estos valores:

- Rey Haraldr IV «Hardrada» de Noruega, 3 de 5.
- Príncipe Erik III «el/la Hereje» de Uppland, 6 de 7.
- Príncipe-obispo Adalvard «el/la Joven» de Skara, 3 de 4.

«el/la» procede del texto evaluado por CK3; esta corrección no inventa ni
reconstruye su localización. La posición y la identidad del elemento no cambian.

Las regresiones usan los cuatro mensajes reales, transmisión fragmentada y
la composición final del texto de voz; también rechazan metadatos incompletos,
identificadores malformados y tipos desconocidos.

La reproducción se hace fuera de línea y no acredita que los cuatro anuncios
corregidos se hayan oído. No se reiniciaron ni truncaron los logs del jugador.
La confirmación humana de esos anuncios queda pendiente.

[Mensajes originales y errores](evidencia/geografia-silencios-fe7f3814.json).

Instalada 0.1.35 en el perfil habitual de OneDrive con CK3 cerrado; comprobados
los hashes de los 19 archivos gestionados y la igualdad del decodificador
instalado con el fuente corregido. Pasan 54 pruebas: apodos (2), iconos (4),
colecciones (21), núcleo (11) y ficha (16).
[Evidencia de reproducción e instalación](evidencia/apodos-geografia-0.1.35.json).
