# Identificación de personajes — 0.1.20 experimental

## Confirmación del jugador — 3 de octubre de 2026

El jugador confirmó: «He podido seleccionar personajes». La sesión revisada es
`64fe4fdb-c634-4ad7-8842-236f8a94bb8b`, con el payload instalado 0.1.24 y
CK3 1.20.0.3. La captura aportada muestra la ficha seleccionada de Hasan Sabbah;
se usa como contexto, sin extracción visual durante la ejecución.

En `bm_1066_laamps` («Los exiliados errantes», 1066), el contador de
`collection_activate_characters` pasó de cero a uno y después a dos. Las filas
vivas publicaron `selected=true` para Roberto «Frangópulo» en revisión 35 y
Hasan Sabbah en revisión 55. La lista contiene seis personajes y las salidas
Tolk incluyen el anuncio de selección posterior y las descripciones evaluadas.

Hubo 80 eventos de teclado, 55 instantáneas y 54 salidas Tolk, todas aceptadas.
No se registraron errores de protocolo; `error.log` y `reader.stderr.txt` estaban
vacíos al revisar la sesión ya desconectada. La voz también pronuncia el valor
técnico `complete` de las colecciones, visible en el registro: su presentación
queda como ajuste pendiente y no invalida la selección observada.

La corrección de 0.1.20 está implementada, comprobada técnicamente y confirmada
por el jugador para la selección en este recorrido. Esta evidencia no certifica
todos los escenarios, cada campo de la ficha, Empezar ni el inicio de campaña.
Esta actualización documental no modifica el código, el payload ni la versión;
no se repiten las pruebas funcionales de la entrega anterior.
[Evidencia del recorrido](evidencia/validacion-personajes-0.1.24.json).

## Implementación y comprobaciones anteriores

CK3 1.20.0.3 sustituyó `GetLandedTitpleTemplate` por
`GetLandedTitleTemplate`. El adaptador seguía usando el nombre anterior y el
motor rechazaba las expresiones de identidad de los personajes destacados.

0.1.20 utiliza el getter declarado por el motor actual en valor, estado y
comprobación de identidad. Conserva `BookmarkCharacter.GetLandedTitleTemplate.Self`
para el objeto vivo. La identidad sigue siendo escenario y título territorial;
los nombres traducidos y las posiciones no sustituyen esa identidad.

La prueba existente compara las expresiones generadas con la declaración del
volcado de 1.20.0.3 y exige que el nombre antiguo no aparezca en ninguna de ellas.
Pasan **129 pruebas Python y 21 de instalación aislada**.

El contrato investigado y sus tipos se conservan en
[la investigación](funcion-personajes-1.20.0.3.md). La lectura, navegación y
selección por teclado estaban pendientes entonces; la confirmación posterior del recorrido observado consta arriba.

Se generó e instaló **0.1.20** en el perfil existente de OneDrive. Se releyeron
los 17 archivos gestionados y coinciden con el recibo; la GUI instalada incluye
el getter nuevo y no contiene el anterior.

Una sonda aislada cargó el payload en CK3 1.20.0.3 sin errores de análisis de
expresiones GUI. No publicó las identidades esperadas: esta comprobación acredita
la carga de las expresiones, no la lectura ni selección de personajes. Se cerró
la sonda sin modificar ni truncar los registros del perfil habitual.
[Evidencia técnica e instalación](evidencia/personajes-0.1.20.json).

El plan anterior de validación era arrancar con el perfil de OneDrive indicado en
[los comandos de arranque](compatibilidad-1.20.0.3.md), entrar en Nueva partida,
cerrar la bienvenida por teclado y recorrer Personajes. Comprobar nombre,
descripción y selección nativa; cambiar de escenario y verificar que se
reconstruye la lista y el foco. El inicio de campaña permanece protegido.
