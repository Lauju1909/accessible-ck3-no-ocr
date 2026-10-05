# Validación del recorrido — 0.1.41

Revisada la sesión `0cbb6ad9-8305-46c3-b2c6-14d8ef2ac8bf`, desde las
07:46:12 hasta las 07:55:21 UTC del 5 de octubre de 2026, antes del commit
solicitado por el jugador. Se observaron 265 instantáneas, 260 controles
semánticos y 264 anuncios Tolk, todos aceptados. No aparecen eventos de error
de protocolo; stderr del lector y avisos GUI están vacíos. Ningún contador
de diagnóstico se saturó.

Nueva partida publicó la transición a `bookmarks` y leyó el resumen del
escenario: el fallo anterior de ventana y foco vacíos no se reprodujo.
Después se observaron las transiciones al lobby y a geografía, y las marcas
de creación e inicialización del adaptador del lobby.

La raíz anuncia 21 entradas. Se recorrieron sus ocho primeras regiones,
con Antigua Persia en primer lugar, y agrupaciones dentro de Persia, África,
Europa y Asia. Europa occidental y Britania siguen accesibles dentro de
Europa. Las dos Asia Oriental aparecen en sus niveles correspondientes,
con identidades distintas. Se navegaron reinos, ducados y condados, con
retornos entre niveles y lectura de titulares. El apodo de Malcolm III se
anunció y fue aceptado. Las pantallas de carga observadas son estados
temporales, seguidos por controles navegables.

El registro de teclado incluye G, Intro, Retroceso, flechas, Inicio y Fin.
No hay pulsaciones de Re/Av Pág en esta sesión. No extender la validación a
las 21 entradas completas, los nueve idiomas, bienvenida del tutorial,
reapertura de Nueva partida, selección de gobernante ni inicio de campaña.
La conservación completa de las regiones y territorios, la ordenación y
la independencia del idioma tienen las pruebas automatizadas documentadas
en las entregas anteriores; la suite final pasó 211 pruebas.

El archivo de errores del motor contiene incidencias de tutorial, historia
de personajes, sucesión japonesa y doctrina bloqueada por DLC. Sus rutas
son archivos originales de CK3; no hay errores de GUI ni del adaptador
en el recorrido revisado. No se afirma que el juego carezca de errores.

[Conteos, alcance y hashes de los registros](evidencia/validacion-regiones-0.1.41.json).
