# Reloj de campaña — 0.1.54

Implementación del 6 de octubre de 2026 para CK3 1.20.0.3.

Shift+Z consulta la fecha larga localizada, velocidad 1-5 y pausa efectiva.
Espacio conserva OnPause y solicita un anuncio del estado observado después
del callback nativo. Una pausa por evento o sucesión sigue anunciándose
como pausa aunque se retire la pausa manual. No se anuncia cada cambio de día.

La búsqueda de _shift_z y shift+z en las GUI originales no encontró receptores.
La definición existe en shortcuts.shortcuts. El generador vuelve a comprobar
la ausencia de receptores antes de generar el payload normal. Z permanece
vinculada a OnDecreaseGameSpeed en receptores separados, con enabled falso
cuando la consulta Shift+Z de campaña está activa; los demás atajos de velocidad
conservan sus acciones. El archivo hud.gui se verifica mediante SHA-256.

El adaptador se instala dentro de timeline_widget y hereda su visibilidad
nativa. Solo se habilita con partida iniciada de un jugador. No consulta
funciones de partida desde frontend_bookmarks ni el menú inicial. El publicador
se activa por una solicitud pendiente y lee el resultado tras una animación
de 0,05 segundos; esa duración no es una latencia medida del lector.

AACT1 lleva sesión, generación, revisión, tipo de consulta, fecha, velocidad,
pausa manual, pausa por evento, pausa por sucesión y motivo localizado.
La compañera valida estados, textos y secuencia, rechaza mensajes de otra sesión,
ignora duplicados o secuencias antiguas y habla solamente con CK3 en primer plano.
Este canal no modifica Focus ni WindowStack; su contexto sigue siendo independiente
de la ficha conservada al empezar. Las llamadas Tolk siguen serializadas en Speech.
Errores de lectura quedan registrados y producen un aviso cuando el juego está
en primer plano. Espacio se incorpora al diagnóstico de teclado sin consumir entrada.

El instalador incorpora hud.gui al inventario administrado y admite la migración
del inventario anterior de 19 archivos a 20. No se escriben archivos originales
del juego ni partidas. No se arranca CK3 para validar está entrega.

## Prueba con teclado y lector pendiente

1. Arrancar con dev_start.bat e iniciar una partida mediante el recorrido confirmado.
2. Pulsar Shift+Z dos veces: cada consulta debe anunciar fecha, velocidad y pausa;
   la consulta no debe cambiar la velocidad. Probar también mantener Shift entre
   dos pulsaciones de Z y observar la repetición con una tecla mantenida.
3. Pulsar Espacio: escuchar el estado resultante. Repetir para pausar y reanudar.
4. Probar velocidades 1-5 y consultar con Shift+Z; Z sola sigue reduciendo velocidad.
5. Con un evento que obligue a pausar, comprobar que Espacio no anuncie Corriendo
   mientras otra causa mantiene la pausa. Comprobar sucesión cuando corresponda.
6. Abrir/cerrar menú de pausa y cambiar de primer plano: no debe emitirse voz de fondo.

La implementación y las pruebas automatizadas no acreditan aún el despacho físico
de Shift+Z ni que se haya escuchado el anuncio dentro de campaña. Estos son los
límites pendientes de la prueba del jugador. Tampoco acredita multijugador.

## Comprobaciones e instalación

Instalada 0.1.54 en el perfil habitual de OneDrive. Verificados los 20 archivos
contra el recibo de instalación y el contrato de arranque. Sesión del payload:
594508aa-82ec-4248-a0b7-48c372195d1e. El juego sigue pendiente de nuevo arranque.

Se ejecutaron 276 pruebas generales: 274 pasaron inicialmente y dos comprobaciones
antiguas contaban las seis marcas AAC_START1 de Empezar como emisores de lectura.
Se actualizaron para comprobar sus seis identidades y exigir un único emisor
semántico; ambas pasan en la repetición enfocada. Además pasan las seis pruebas
nuevas del reloj y las 25 de instalación, migración y reversión. El diff no tiene
errores de espacios. Estos resultados conservan el límite de validación física
 indicado arriba.

[Evidencia estructurada](evidencia/reloj-campana-0.1.54.json).
