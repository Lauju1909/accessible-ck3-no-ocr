# Validación del reloj de campaña — 0.1.54

El jugador confirma que la prueba salió bien. Revisión del 6 de octubre de 2026,
con CK3 abierto y respondiendo, sin cerrar el juego ni reiniciar registros.
Sesión: 594508aa-82ec-4248-a0b7-48c372195d1e.
Ejecución: cd6e13b1-e21d-4317-a071-511c2eb342e9.

## Observaciones

Cuatro pulsaciones físicas de Shift+Z, sin repetición, tienen cuatro callbacks
query y cuatro mensajes AACT1. Las dos primeras leen el 1 de enero de 867,
velocidad 3 y pausa. Dos pulsaciones de Espacio producen Corriendo y En pausa;
la fecha avanza al 2 de enero. Otra consulta lee esa fecha y velocidad 3.
Dos pulsaciones de X preceden a la consulta final, que lee velocidad 5 y pausa.
No hay callbacks decrease_z: Shift+Z conservó las velocidades observadas.
La captura aportada muestra el 2 de enero de 867 y En pausa.

Hay 40 anuncios Tolk, todos aceptados; los seis del reloj corresponden a las
consultas y cambios descritos. Cero errores de protocolo o voz, stderr y
gui_warnings vacíos. No aparecen errores GUI, de animación ni de los getters
del reloj en error.log. La pérdida de primer plano termina con Tolk_Silence.
El contexto last_snapshot de las teclas sigue siendo la ficha previa, conforme
al canal independiente del reloj; no se usa para obtener el estado de campaña.

## Errores y alcance

error.log tiene 766 cabeceras de error de archivos nativos: 754 de
FRONTEND_CONTINUE_TT, cinco de historia de personajes japoneses/chinos,
dos de sucesión japonesa, dos del tutorial y tres de un dogma bloqueado por DLC.
La última es de las 13:31:56 JST, anterior al inicio de campaña y a la primera
consulta del reloj. No se atribuyen estos mensajes al reloj ni se afirma que
CK3 esté libre de errores. debug.log también contiene un aviso de cuenta sin
credenciales de sesión.

No se encontraron errores funcionales del mod en este recorrido. Hay un detalle
menor de puntuación: la fecha localizada termina en d. C. y el compositor añade
otro punto antes de Velocidad. Se registra, sin modificar código ni instalación
durante esta revisión.

La confirmación cubre Shift+Z repetido, fecha, velocidades 3/5, pausa manual y
reanudación con Espacio. No extender a velocidades 1/2/4, Z sola, pausas por
evento/sucesión, tecla mantenida u otros modales. Multijugador sigue excluido.

[Evidencia estructurada](evidencia/validacion-reloj-0.1.54.json).
