# Revisión de sesión 44a94cd5 — 0.1.50

Revisada el 6 de octubre de 2026, antes del commit condicionado por el
jugador a no encontrar bugs. **No se hace commit: hay un error funcional.**

A las 01:38:44 UTC, al consultar una descripción de rasgo en la ficha
del personaje 13641, territorio `c_qazwin`, el lector registra
`Icono de descripción no reconocido: advantage_icon.` La GUI entregó texto
con efectos de ventaja en desierto y tierras áridas (+2); el rechazo impide
publicar la descripción. No es un fallo de selección ni ausencia de datos
del motor. No se corrige código en esta revisión.

Se observan seis cambios de dificultad desde el mapa: Difícil, Normal,
Difícil, Muy difícil, Difícil y Normal. Los contadores registran tres
callbacks de X y tres de Z. Alt+R abre Reglas desde lobby y desde geografía;
se leen reglas y Aplicar, y el retorno geográfico recupera Estepa, 3 de 21.
No se acredita edición/reapertura con comparación de un ajuste modificado,
los niveles Fácil/Muy fácil, los límites ni los atajos nuevos desde la ficha.

Hay 97 anuncios Tolk, todos aceptados; un error de protocolo y stderr vacío.
Los dos inventarios de Reglas se interrumpen al cerrar la ventana antes de
completar sus 86 filas (51 y 28 recibidas). Se registran como interrumpidos,
sin demostrar por sí solos un defecto del inventario completo.

El error.log contiene errores nativos de FRONTEND_CONTINUE_TT, historia,
sucesión y tutorial. No aparecen errores de GUI ni animaciones entre sus
categorías. Estos errores nativos no explican el rechazo de advantage_icon.
No se modifica ni reinicia ningún registro.

Evidencia y hashes: `evidencia/validacion-reglas-dificultad-0.1.50.json`.
