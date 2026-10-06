# Validación Z/X 0.1.55 y entrega 0.2

El jugador confirma la prueba y autoriza incrementar a 0.2 y hacer commit
si no se encuentran bugs. Revisión del 6 de octubre de 2026. Se conserva la
identidad de la versión probada: 0.1.55, sesión 621d0533-d87c-4a3c-808c-b1f372b458ed,
ejecución fbfa6cfd-9693-4a66-9a6a-0802337c6e31.

Cinco pulsaciones físicas de Z/X sin repetición producen cinco callbacks y
cinco anuncios de velocidad: 4, 3, 2, 1 y 2. Hay dos consultas Shift+Z,
velocidades 3 y 2, y una pulsación de Espacio. La pausa por La Contienda
ibérica permanece activa al retirar la pausa manual, y se anuncia En pausa
por evento. No se anuncia Corriendo falsamente. La fecha permanece en el
15 de septiembre de 1066, conforme a esa pausa efectiva.

Cuarenta y seis anuncios Tolk, todos aceptados; ocho corresponden al reloj.
No hay errores de protocolo, voz, GUI o getters de fecha/velocidad/pausa.
reader.stderr.txt y gui_warnings.log están vacíos. El cierre del juego a las
04:46:12 UTC termina la compañera normalmente; no es una desconexión anómala.

error.log contiene 30 cabeceras de errores nativos: 17 de FRONTEND_CONTINUE_TT,
ocho de historia de personajes, dos de sucesión japonesa, dos del tutorial y
una de un dogma bloqueado por DLC. La última es anterior al inicio de campaña.
No se observaron fallos funcionales del mod en el recorrido.

El punto duplicado tras d. C., ya registrado en 0.1.54, también aparece en esta
sesión. Se corrige en la entrega 0.2: el compositor conserva la puntuación
final de la fecha localizada y añade un separador apropiado. La regresión usa
la fecha localizada real del log; pasan las ocho pruebas del reloj. La
corrección de puntuación no tiene nueva confirmación física.

La versión 0.2 incorpora el reloj, pausa y anuncios de velocidad de campaña.
La confirmación de Z/X no se extiende a velocidad 5, pulsaciones sin cambio en
extremos, tecla mantenida o sucesión. Esos casos conservan sus comprobaciones
automatizadas y límites de validación humana. No se reiniciaron registros ni
se arrancó CK3 durante esta revisión.

[Evidencia estructurada](evidencia/validacion-velocidad-0.1.55.json).

0.2 instalada con CK3 cerrado. Verificados los 20 archivos contra el recibo
y el contrato de arranque. Sesión del nuevo payload:
29f01c87-852b-4066-867f-916780ffb523. El commit incorpora la entrega de reloj,
pausa y anuncios Z/X, junto con la evidencia de ambas pruebas del jugador.
