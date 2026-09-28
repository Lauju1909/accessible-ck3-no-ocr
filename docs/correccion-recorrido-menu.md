# Corrección del recorrido del menú — 0.1.1 experimental

Fecha: 2026-09-23. CK3 1.19.0.6, contrato SHA-256 de `tools/build_mod.py` revalidado al generar cada payload.

**Alcance histórico: corrección 0.1.1. Estado contextualizado el 2026-09-29.** La navegación y voz confirmadas aquí siguen siendo la base vigente. En versiones posteriores se implementó Intro para Nueva partida y lectura de la bienvenida. La versión instalada es 0.1.4; el cierre por Intro/Escape falla y necesita diagnóstico. Véanse [estado actual](estado-y-herramientas-2026-09-29.md) y [tutorial](tutorial-bienvenida.md).

## Problema observado

El jugador confirma voz en la sesión `11344a0f-aa80-4566-9a8b-fbf30ee4a741`: veinte anuncios aceptados por Tolk, ninguno rechazado. Solo aparecían seis opciones. Faltaban Nueva partida, Organizar partida, Salir a escritorio, Enciclopedia y Cuenta.

Las revisiones avanzaban de dos en dos; las opciones estaban incluidas en el inventario, pero el cursor las saltaba. Persistían errores `console.cpp:1245`. Evidencia: `evidencia/opciones-omitidas-2026-09-23.json`.

## Cambio

Las mutaciones de movimiento y los callbacks del emisor pasan de `on_start` a `on_finish`, con una duración explícita breve. En la configuración observada esto elimina el avance doble y las colisiones de consola. No se atribuye una causa interna más específica al motor sin haberla aislado.

La selección mantiene el resaltado mientras un hijo dedicado refresca el mensaje semántico. El emisor compara el mensaje con el último enviado y solo publica cambios. El productor revalida que su opción siga seleccionada antes de entregar un mensaje; esto evita que una animación que termina tarde publique la opción anterior con una revisión nueva.

La inicialización limpia las referencias temporales, espera a preparar el cursor y después habilita la navegación. Las acciones originales, los requisitos de disponibilidad y el bloqueo de Intro/Alt+C se conservan. No se añadió activación accesible.

## Resultado comprobado

Arranque limpio en `runtime/probe`, perfil español sin guardados. La sonda usa los mismos callbacks que las flechas: Arriba una vez, once Abajo y once Arriba. No activa opciones. La primera intención se retrasa para permitir la aparición del menú.

Se reciben 23 instantáneas: las 21 posiciones esperadas del recorrido y dos repeticiones en los extremos. Las once identidades lógicas aparecen en orden:

Continuar → Nueva partida → Cargar → Organizar partida → Unirse a partida → Salir a escritorio → Logros → Enciclopedia → Créditos → Cuenta → Configuración → Cuenta → Créditos → Enciclopedia → Logros → Salir a escritorio → Unirse a partida → Organizar partida → Cargar → Nueva partida → Continuar.

Cero errores de protocolo, cero colisiones de consola y `error.log` vacío. Después de terminar las intenciones no aparecieron más instantáneas durante la observación en reposo. El comprobador mantiene el mismo orden esperado, sin eliminar opciones para obtener un resultado positivo.

- Informe: `evidencia/resultado-recorrido-corregido.json` (`passed: true`).
- Instantáneas, hash del GUI generado y alcance: `evidencia/sonda-recorrido-corregido.json`.
- Pruebas aisladas: trece aprobadas.

La prueba interna se complementó después con una sesión real del jugador. El resaltado visual sigue sin comprobarse como parte del contrato accesible.

## Lectura inicial

Las pruebas anteriores a la primera intención de navegación no produjeron un anuncio automático de Continuar; esos resultados históricos están en `resultado-recorrido-on-finish.json` y `resultado-recorrido-inicializacion.json`. La revisión instalada posteriormente sí publicó Continuar como revisión 1 al aparecer el menú, con su estado deshabilitado y el motivo de que no había partidas guardadas.

En la sesión real `41a3011f-10ab-4926-9fcd-6d262e4e3632` se registraron 37 instantáneas con revisiones estrictamente crecientes, 32 salidas Tolk aceptadas, ningún rechazo y ningún error de protocolo o voz. El primer recorrido completo contiene las once identidades en orden. El jugador confirmó que se anunció todo, incluido el anuncio automático inicial. Evidencia resumida: `evidencia/validacion-jugador-menu-2026-09-23.json`.

## Instalación y pendientes

Se cerraron solo los procesos propios de prueba identificados por su `-userdir`. Se actualizó el perfil habitual con `dev_install.bat`, generando `0.1.1-experimental` sin el recorrido automático de diagnóstico. El jugador inició después el juego mediante el lanzador de desarrollo y confirmó la navegación y la voz.

Al cerrar 0.1.1 estaban pendientes activación, Cargar/Configuración y modales. La evolución posterior implementó entrada en Nueva partida y lectura básica de la bienvenida, sin resolver aún su cierre físico. Cargar/Configuración, demás modales y otras áreas del menú (personaje de la semana, DLC, suscripciones y redes) siguen pendientes. La corrección del recorrido aquí documentada no acredita esas coberturas.
