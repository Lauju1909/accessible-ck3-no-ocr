# Anuncios de velocidad con Z y X — 0.1.55

Z reduce y X aumenta la velocidad mediante OnDecreaseGameSpeed y
OnIncreaseGameSpeed. Tras la acción nativa se solicita una lectura del valor
observado por el publicador del reloj. La voz es únicamente Velocidad N.
Las pulsaciones que no cambian el valor en los extremos siguen solicitando
un anuncio: Velocidad 1 o Velocidad 5. No se calcula el resultado en Python.

Los receptores de Z/X se separan de los demás atajos de velocidad, conservando
tipo y sonidos nativos. Z sigue cediendo Shift+Z mediante enabled. Los anuncios
solo se publican en campaña de un jugador. Espacio y Shift+Z conservan sus
consultas de pausa y reloj. AACT1 admite speed_down/speed_up como intenciones
adicionales; sus mensajes se validan y llegan a Tolk por el canal del reloj,
sin modificar foco o pila de ventanas. AAC_CLOCK_INPUT1 distingue decrease_z
e increase_x para correlacionar teclas y resultado.

Siete pruebas del reloj aprobadas, incluida la secuencia 3-4-5-5-4-3-2-1-1,
con pausa y sin pausa; conservación de acciones nativas y protección Shift+Z.
Veintiuna regresiones pertinentes de protocolo, teclado, voz y contrato también
pasan. No se repitió la suite completa ni las 25 pruebas del instalador porque
su inventario y transacción no cambiaron. El paquete normal se generó e instaló
con CK3 cerrado; verificados los 20 archivos y el contrato de arranque.
Sesión del payload: 621d0533-d87c-4a3c-808c-b1f372b458ed.
No se arrancó el juego ni se reiniciaron los registros.

Pendiente de prueba física. Arrancar con dev_start.bat, entrar en una partida
y pulsar X/Z esperando el anuncio entre pulsaciones. Comprobar los extremos,
la pausa y que Shift+Z consulta sin cambiar la velocidad. No extender la
confirmación de 0.1.54 a estos nuevos anuncios.

[Evidencia estructurada](evidencia/velocidad-0.1.55.json).
