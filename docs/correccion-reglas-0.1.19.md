# Reglas no disponibles: archivo omitido — 0.1.19

La sesión `a72608d7-310e-4f1b-80a4-9173851809e6` de 0.1.18 muestra
86 filas vivas. La fila 85 (índice desde cero) se publicó como `unknown` en
las generaciones 3 y 5. El inventario se rechazó, primero por identidad
desconocida y después por espera agotada. La lista accesible quedó bloqueada.

La revisión anterior solo contó `00_game_rules.txt` (85 reglas). La instalación
local contiene además `01_empire_faith_gate_rules.txt`, con `empire_faith_gate`
y tres ajustes: `empire_faith_gate_on`, `empire_faith_gate_no_hof_exempt` y
`empire_faith_gate_off`. No fue un fallo de los nuevos atajos.

0.1.19 incorpora ambos archivos al inventario de identidades y al contrato de
ajustes, añade el hash del archivo omitido y rechaza archivos de reglas fuera
del inventario revisado. No se relaja el rechazo de identidades desconocidas.
Una prueba reproduce el inventario completo y lee/edita la regla del segundo
archivo; otra rechaza archivos faltantes o adicionales.

[Evidencia compacta de la sesión](evidencia/reglas-a72608d7-0.1.19.json).
Pasan **129 pruebas Python y 21 de instalación aislada**. Se generó e instaló
0.1.19 en el perfil existente de OneDrive y se verificaron los 17 archivos
gestionados contra su recibo. La comprobación dentro del juego y con lector
sigue pendiente. No se arrancó el juego ni se borró el registro revisado.

## Otro fallo observado

El motor rechaza `GetLandedTitpleTemplate`, usado por el adaptador de personajes.
Esta función ya no está disponible en la instalación 1.20.0.3; las pruebas de
lógica anteriores no detectaban la ausencia de funciones del motor. No está
corregida en esta entrega. Investigación posterior: el volcado actual confirma
`GetLandedTitleTemplate`; véase [el contrato verificado](funcion-personajes-1.20.0.3.md).
Falta adaptar el código y validar el recorrido.
Esto afecta al recorrido de personajes y no debe presentarse como compatible.
Los errores de descripciones de reglas ya documentados también siguen pendientes.

Para volver a probar, abrir Reglas, esperar el inventario y comprobar Inicio,
Fin, Re/Av Pág y lectura de la última regla. Después, Fin → Abajo debe enfocar
Aplicar. El arranque debe usar el perfil de OneDrive indicado en
[compatibilidad y arranque](compatibilidad-1.20.0.3.md).
