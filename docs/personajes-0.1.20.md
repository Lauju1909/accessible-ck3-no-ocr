# Identificación de personajes — 0.1.20 experimental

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
selección por teclado deben confirmarse después con el jugador y lector.

Se generó e instaló **0.1.20** en el perfil existente de OneDrive. Se releyeron
los 17 archivos gestionados y coinciden con el recibo; la GUI instalada incluye
el getter nuevo y no contiene el anterior.

Una sonda aislada cargó el payload en CK3 1.20.0.3 sin errores de análisis de
expresiones GUI. No publicó las identidades esperadas: esta comprobación acredita
la carga de las expresiones, no la lectura ni selección de personajes. Se cerró
la sonda sin modificar ni truncar los registros del perfil habitual.
[Evidencia técnica e instalación](evidencia/personajes-0.1.20.json).

Para validar con lector, arrancar con el perfil de OneDrive indicado en
[los comandos de arranque](compatibilidad-1.20.0.3.md), entrar en Nueva partida,
cerrar la bienvenida por teclado y recorrer Personajes. Comprobar nombre,
descripción y selección nativa; cambiar de escenario y verificar que se
reconstruye la lista y el foco. El inicio de campaña permanece protegido.
