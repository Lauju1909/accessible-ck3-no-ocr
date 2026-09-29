# Alfred's Accessible CK3 — 0.1.16 experimental

**0.1.16 corrige un tipo incorrecto en el observador de reglas.** El índice de
categoría es `CVector2i` y ahora se convierte con `GetString_CVector2i`, conservando
ambos componentes. Una prueba reproduce el error anterior y completa las 81
identidades en el evaluador. Al cerrar un inventario incompleto queda registrado
el número de filas recibidas. La sesión viva `761e4904` completó las 81 filas en
unos 12 segundos y terminó con validación correcta. Esto no añade aún lectura ni
edición individual de reglas.
[Diagnóstico y comprobaciones](docs/correccion-reglas-0.1.16.md).

La prueba viva de 0.1.15 (`01d0c4a9`) **no completó el inventario de reglas**:
la explicación previa basada en el tamaño de la expresión no quedó demostrada.
El diagnóstico AACD1 y las 29 identidades de DLC sí funcionaron.

**Antecedente 0.1.15, corrección parcial de la prueba viva de 0.1.14:** el
diagnóstico AACD1 reconoce las ventanas Reglas, preajustes, DLC e información de
DLC; y la identidad de las 81 reglas se resuelve en bloques acotados para que
Jomini no tenga que evaluar una única expresión monolítica. Pasan 101 pruebas
Python y 21 de instalación aislada. La corrección de identidades necesita una
nueva comprobación viva. [Detalle](docs/correccion-diagnostico-identidades-0.1.15.md).

**0.1.14 implementó la base de controles y ventanas y recibió una primera prueba viva:**
contrato de casillas/valores/acciones, pila modal y restauración del foco por
identidad, más diagnóstico pasivo de identidades de reglas y DLC. La nueva sección
Opciones permite preparar el recorrido de apertura/cierre de Reglas y DLC y leer
Ironman. El jugador confirmó apertura, cierre, lectura básica y recuperación del
foco; el registro descubrió los dos fallos corregidos en 0.1.15. La navegación y
modificación de esas listas todavía no están entregadas.
[Alcance, teclado y límites](docs/base-controles-ventanas-0.1.14.md).

**0.1.13 amplía y confirma la lectura de descripciones e iconos:** cobertura de los 19 escenarios de 867/1066/1178 y sus personajes, contrastada con localización española e inglesa. La sesión viva `2fef4628` recorrió y anunció las cinco descripciones de escenarios y los cinco personajes de 1066; Matilda se seleccionó una sola vez y apareció seleccionada después. Cero errores, 42 salidas Tolk aceptadas y Empezar permaneció protegido. Pasan 81 pruebas Python y 19 de instalación aislada. [Cobertura](docs/iconos-descripciones-0.1.13.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.13.json).

**0.1.12 corrige el silencio de 0.1.11:** los límites y movimientos de colección recuperan el separador AAC4 que faltaba; el receptor interpreta el formato vivo U+0015 y los enlaces e icono de contenido especial observados. Pasan 79 pruebas Python y 19 de instalación aislada. La reproducción en memoria de los 47 mensajes de la sesión fallida acepta todos tras reparar su separador histórico; no sustituye una nueva prueba viva con lector. [Corrección](docs/correccion-descripciones-0.1.12.md).

**0.1.11 amplía la lectura de las colecciones:** al recorrer escenarios y personajes, el anuncio incluye ahora la descripción localizada y evaluada que muestra CK3. Las fechas, que no exponen descripción propia, conservan su anuncio anterior. El transporte AAC4 encuadra nombres y textos con barras y párrafos sin cambiar la selección nativa ni la protección de Empezar. La implementación tiene 76 pruebas Python y 19 de instalación aislada aprobadas; falta confirmación viva con teclado y lector. [Implementación y límites](docs/lectura-descripciones-0.1.11.md).

**0.1.10 corrige y confirma la selección de las colecciones.** La prueba del jugador de 0.1.9 (`b1ed1e3e`) reveló que el contador de filas no avanzaba antes de llenar el buzón. Tras invertir ese orden, la sesión `f02d457e` confirmó con teclado y lector la selección nativa de dos fechas, dos escenarios y un personaje; cada Intro llegó una sola vez a su receptor, el estado posterior quedó seleccionado y Empezar permaneció protegido. [Diagnóstico y corrección](docs/correccion-escaneo-0.1.10.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.10.json).

**0.1.9 añadió la primera implementación de selección mediante Intro para grupos, escenarios y personajes.** La prueba viva encontró el fallo de escaneo corregido en 0.1.10; se conserva su documentación como antecedente. [Implementación y fallo observado](docs/activacion-colecciones-0.1.9.md).

**0.1.8 corrige las pulsaciones perdidas durante la carga y elimina la recarga completa por cada flecha.** Izquierda/Derecha cambia entre resumen, grupos, escenarios, personajes y Atrás; Arriba/Abajo recorre los elementos, también durante la carga inicial. Anuncia nombre, posición, selección y disponibilidad, conservando Empezar protegido. El jugador confirmó con teclado y NVDA las tres fechas, los cinco escenarios y los cinco personajes, sin pérdidas en 17 movimientos verticales. [Corrección y verificación](docs/navegacion-colecciones-0.1.8.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.8.json).

**0.1.6 instalada y confirmada por el jugador con lector:** Intro sobre Cerrar alcanza el botón original, desaparece la bienvenida, se anuncia el escenario/fecha y Atrás recupera Nueva partida. Intro sobre el resumen permanece bloqueado, protegiendo Empezar. Alt+C conserva su protección independiente. [Implementación, regla de cesión y resultado](docs/cesion-atajos-0.1.6.md).

La sesión confirmada es `14910ed8-30e6-4597-9ea3-609231eafa6b`. Contiene el recorrido completo por Intro y dos retornos, sin errores de protocolo. No contiene Escape; esa variante de cierre sigue pendiente. [Evidencia](docs/evidencia/validacion-jugador-0.1.6.json).

Navegación y lectura de las once opciones del panel principal de CK3, vinculadas a los controles originales y sus estados. No usa OCR, coordenadas ni servicios de IA.

Estado revisado el 2026-09-29: la salida por Tolk/NVDA, el anuncio automático, las once opciones del menú y el recorrido por Intro hasta cerrar la bienvenida y volver están confirmados por el jugador. Escape, fichas de personajes e inicio del tutorial siguen pendientes. Véase el [estado actual y las herramientas verificadas](docs/estado-y-herramientas-2026-09-29.md).

Para continuar en otra sesión desde la sonda de colecciones ya confirmada, usar el [documento de relevo](docs/continuacion-colecciones-2026-09-29.md).

**Problema resuelto para Intro:** en 0.1.5 el bloqueador seguía capturando la tecla aunque su `shortcut` dinámico intentara liberarla. 0.1.6 mantiene el atajo fijo y deshabilita el receptor competidor mediante `enabled`. Esta regla queda registrada en `AGENTS.md` y cubierta por una prueba con los estados reales del fallo.

## Usar la instalación de desarrollo

Con CK3 cerrado y NVDA abierto:

- `dev_install.bat` instala o actualiza el mod.
- `dev_start.bat` actualiza y arranca CK3 con la compañera del lector, usando el perfil habitual.
- `dev_start_collection_probe.bat` instala y arranca la sonda de identidades en el perfil habitual, sin tener que escribir argumentos. Equivale a `dev_start.bat -CollectionProbe`. Al entrar en Nueva partida publica grupos, escenarios y personajes, cambia una vez de escenario y no inicia campaña.
- `check_collection_probe.bat` valida después las dos generaciones publicadas y rechaza identidades desconocidas, ambiguas o arrastradas.
- `dev_uninstall.bat` retira los archivos gestionados y revierte su cambio de activación, conservando partidas y otros mods.

Windows resuelve Documentos, incluida su redirección a OneDrive. El juego base queda sin modificar. Arrancar mediante Steam por sí solo no inicia la compañera actual. Véase [instalación de desarrollo](docs/instalacion-desarrollo.md).

Al aparecer el menú se anuncia automáticamente Continuar. Usa Abajo/Arriba para recorrer:

Continuar → Nueva partida → Cargar → Organizar partida → Unirse a partida → Salir a escritorio → Logros → Enciclopedia → Créditos → Cuenta → Configuración.

Se incluyen las opciones deshabilitadas y su motivo. El cursor se detiene en los extremos. **Intro está vinculado al botón original de Nueva partida cuando esa sea la opción seleccionada**. Una sesión anterior necesitó dos intentos; la última abrió al primero. Falta comprobar fiabilidad repetida. Para el resto del menú, Intro sigue bloqueado; Alt+C permanece bloqueado. En la pantalla siguiente se han retirado de Empezar los atajos Intro/Alt+C.

En la bienvenida, Arriba/Abajo recorren título, introducción, recomendación y Cerrar. Para repetir, vuelve a enfocar el texto o pulsa la flecha hacia el extremo cuando ya estés en él. **Intro sobre Cerrar está confirmado.** Escape sigue pendiente de una prueba separada.

Tras cerrar se anuncia escenario/fecha. Abajo enfoca Atrás e Intro regresa al menú y recupera Nueva partida; el jugador confirmó esta secuencia dos veces. Las fichas de personajes y el inicio del tutorial aún no están adaptados.

El registro incluye `key_input` para las cuatro flechas, Intro y Escape cuando CK3 está en primer plano: pulsación/liberación, repetición, modificadores, hora y última instantánea conocida. No registra texto escrito ni teclas de otras aplicaciones.

Los registros se reinician antes de cada arranque con `dev_start.bat`. El diagnóstico compacto de la ejecución actual está en `aac-dev-logs/current/reader.jsonl`, dentro del perfil del juego.

## Prueba aislada

`Probar-menu.cmd` crea un perfil independiente, en español y sin tus partidas. En ese perfil Continuar y Cargar deben indicar que no hay partidas. Mantiene separadas las preferencias y configuración del perfil habitual.

## Estado y comprobaciones

- Sonda de colecciones `.4`: comprobada en ejecución del jugador, sesión `51a70912`. Identidades, índices y visibilidad de las filas observadas; cambio de escenario y reconstrucción de cinco personajes sin arrastre, con 27 filas y cero errores GUI/consola. No entrega todavía navegación accesible de las fichas ni habilita Empezar. [Resultado y límites](docs/resultado-sonda-colecciones-2026-09-29.md).

- 0.1.6: 45 pruebas Python y 15 de instalación en perfiles desechables aprobadas; después instalada por el usuario y confirmada con lector. La sesión registra 27 pulsaciones completas, 27 instantáneas, 27 salidas Tolk aceptadas y cobertura de los 14 destinos diagnósticos. [Evidencia viva](docs/evidencia/validacion-jugador-0.1.6.json).

- Preparación 0.1.5: 39 pruebas Python, 15 de instalación en perfiles desechables y seis de registros aprobadas. Payload local en `out/diagnostico-0.1.5`; [evidencia de preparación](docs/evidencia/diagnostico-despacho-0.1.5.json). La revisión posterior de `e4398166` acredita los primeros marcadores vivos en el menú; [evidencia parcial de ejecución](docs/evidencia/revision-viva-e4398166-0.1.5.json).

- Treinta pruebas de código aprobadas de nuevo el 2026-09-29. Doce pruebas del instalador y seis de reinicio de logs constan aprobadas en la entrega anterior; no se repitieron en esa revisión.
- Sonda final del tutorial: ocho instantáneas en el orden esperado, desde Continuar hasta recuperar Nueva partida tras el cierre y regreso; cero errores y duplicados. La prueba física posterior falló al cerrar: el éxito de esta sonda no acredita los atajos.
- Recorrido real del motor: una intención Arriba, once Abajo y once Arriba. Se recibieron las 21 posiciones esperadas de ida y vuelta, con repeticiones acotadas en los extremos; cero errores de protocolo y cero colisiones de consola.
- La sesión real del jugador produjo 37 instantáneas con revisiones crecientes y 32 salidas Tolk aceptadas, sin rechazos ni errores. El jugador confirmó la audición de las once opciones y del anuncio automático inicial.
- La sesión `e4398166` registra 32 eventos de teclado, 15 instantáneas, 14 salidas Tolk aceptadas y 64 diagnósticos. Intro/Escape ejecutaron los bloqueadores, sin callback de cierre ni salida del tutorial. [Evidencia](docs/evidencia/cierre-e4398166-0.1.5.json). La última instantánea recibida puede estar atrasada; esta instrumentación añade el contexto capturado dentro del callback.
- Pendientes: validar Escape por separado, tecla mantenida, modificadores, pérdida de primer plano y nueva sesión; fichas e inicio del tutorial, Cargar/Configuración y demás modales.

La cobertura confirmada por el jugador incluye las once opciones del panel principal y el recorrido por Intro de Nueva partida → bienvenida → Cerrar → resumen → Atrás → Nueva partida. Personaje de la semana, selección de personajes, inicio del tutorial, suscripciones, DLC, redes y otras pantallas siguen fuera de esta cobertura. No se promete compatibilidad con otras versiones, mods, lectores, logros, Ironman o multijugador.

## Desarrollo y evidencia

```powershell
python -m unittest discover -s tests -v
powershell -NoProfile -File tests/test-dev-install.ps1
python -X utf8 tools/check_probe.py runtime/probe/reader-arrows.jsonl --error-log runtime/probe/logs/error.log
```

`--test-navigation` en el generador añade las intenciones automáticas de diagnóstico; los lanzadores del jugador no lo utilizan. El comprobador exige el orden completo y ausencia de colisiones cuando se pasa `--error-log`. Para consultar un resultado conservado, usa el informe de evidencia: el perfil de prueba y sus logs se reutilizan durante el desarrollo.

El transporte sigue siendo experimental: mensajes semánticos propios en el rastro de `help help`, con relleno acotado para atravesar el búfer de escritura, en `-debug_mode`. Solo se publican cambios. No interpreta logs ordinarios como si fueran datos de la GUI.

- [Corrección del recorrido](docs/correccion-recorrido-menu.md)
- [Diagnóstico y corrección de Tolk](docs/diagnostico-tolk.md)
- [Validación del jugador](docs/evidencia/validacion-jugador-menu-2026-09-23.json)
- [Investigación y resultados anteriores](docs/primera-version-menu.md)
- [Investigación de Nueva partida y contratos pendientes](docs/nueva-partida.md) — incluye una sonda aislada y el cambio 0.1.2 de Intro; el jugador aportó una captura del destino con el diálogo del tutorial.

- [Investigación del diálogo de bienvenida al tutorial](docs/tutorial-bienvenida.md) — fuentes nativas de lectura, cierre, personajes y plan de validación.

Se reutilizan las DLL locales existentes. No redistribuirlas sin resolver su procedencia y obligaciones de licencia, ni redistribuir los archivos completos generados desde CK3.
