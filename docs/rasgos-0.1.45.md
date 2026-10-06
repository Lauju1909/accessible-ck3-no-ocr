# Carga de rasgos — 0.1.45

La sesión `4c6ef817-e2ba-42fb-8a0d-621903bae51e` confirma el fallo comunicado
por el jugador. La ficha del rey Haraldr IV «Hardrada» de Noruega, ID 31280,
publicó seis veces «Cargando rasgos.» entre 10:00:51 y 10:01:01 UTC, sin
publicar rasgos completos ni un fallo por tiempo agotado. Cultura noruega,
rito, casa Yngling y los demás campos registrados sí llegaron al lector.
Hay un error de protocolo y stderr está vacío. La evidencia conserva los
anuncios y hashes de los registros originales.

## Diagnóstico y corrección

El inicializador de rasgos solo tenía `_show`. Ese evento no garantiza la
inicialización de un hijo creado visible, limitación ya observada en este
proyecto. Se sustituye por un estado con `trigger_on_create` y `trigger_when`
para cubrir creación y selección posterior. El callback revalida superficie,
personaje, título y propietario; es idempotente ante disparos duplicados.
Las pruebas anteriores llamaban directamente a `_show`: no comprobaban
este requisito del ciclo de vida.

El reloj de rasgos y los dos relojes de selección tenían estados vacíos
con duración y `next`. El motor registró tres errores «Animation triggered
has no valid state properties or sound effects», uno al inicio y dos al
entrar en el lobby. Los intervalos llevan ahora un callback `NOP` explícito,
sin alterar el cálculo del plazo ni conservar plazos de solicitudes anteriores.
Los logs no incluían el propietario/índice interno del búfer: no permiten
determinar si llegó a iniciarse o qué fila habría quedado pendiente. La
corrección cubre los dos defectos del código; no constituye prueba viva de
que los rasgos ya se hayan leído.

El único error de protocolo, a las 10:01:32 UTC, corresponde a Shift+V y
al enlace nativo de ubicación `ONCLICK:PROVINCE,270`/`TOOLTIP:PROVINCE,270`.
Se admiten esos formatos numéricos y se conserva «Þrándheimr». Formatos
desconocidos e identificadores inválidos continúan rechazándose. Los 34
mensajes reales de la ficha están conservados como fixture de regresión.

También se corrige el acceso al campo Dificultad: su expresión partía del
tipo contextual `JominiGameRules`, que no establece el contexto en esta
ficha. Ahora parte del getter global `AccessGameRules`, conforme al volcado
de API y `game/gui/game_rules.gui:271`. No hubo un anuncio de ese campo
en la sesión; su corrección requiere comprobación viva.

## Validación

Las pruebas cubren creación sin `_show`, selección posterior, duplicados,
callback obsoleto, recorrido de estados no vacíos hasta timeout y los
mensajes completos del personaje real. Se conservan las pruebas de lectura
atómica y exclusión de rasgos que no son de personalidad.

Resultados generales e instalación: véase
[la evidencia JSON](evidencia/rasgos-0.1.45.json).
Pendiente de nueva prueba física con teclado y lector. No se habilita Empezar.

La suite general ejecutó 241 pruebas en 234,465 s: 240 pasaron y una falló
porque el nuevo recorrido del reloj encontró `NOP` sin definir en el entorno
simulado. Corregido ese fixture, pasan las cinco pruebas de selección enfocada.
Las veinte pruebas de ficha/rasgos/textos pasan; `git diff --check` también.
No se repitió la suite completa tras corregir exclusivamente ese fixture.

Instalada 0.1.45 con sesión de generación
`0995a008-1661-453b-b7ef-e48f65e20e0e`: verificados por hash los 19 archivos.
CK3 estaba cerrado; no se arrancó. Los hashes de debug.log, error.log y
reader.jsonl confirman que se conservaron los registros revisados.
