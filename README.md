# Alfred's Accessible CK3 — 0.1.1 experimental

Navegación y lectura de las once opciones del panel principal de CK3, vinculadas a los controles originales y sus estados. No usa OCR, coordenadas ni servicios de IA.

La salida por Tolk/NVDA, el anuncio automático inicial y el recorrido de las once opciones están confirmados por el jugador. La activación accesible sigue pendiente: todavía no es un recorrido jugable completo.

## Usar la instalación de desarrollo

Con CK3 cerrado y NVDA abierto:

- `dev_install.bat` instala o actualiza el mod.
- `dev_start.bat` actualiza y arranca CK3 con la compañera del lector, usando el perfil habitual.
- `dev_uninstall.bat` retira los archivos gestionados y revierte su cambio de activación, conservando partidas y otros mods.

Windows resuelve Documentos, incluida su redirección a OneDrive. El juego base queda sin modificar. Arrancar mediante Steam por sí solo no inicia la compañera actual. Véase [instalación de desarrollo](docs/instalacion-desarrollo.md).

Al aparecer el menú se anuncia automáticamente Continuar. Usa Abajo/Arriba para recorrer:

Continuar → Nueva partida → Cargar → Organizar partida → Unirse a partida → Salir a escritorio → Logros → Enciclopedia → Créditos → Cuenta → Configuración.

Se incluyen las opciones deshabilitadas y su motivo. El cursor se detiene en los extremos. **Intro y Alt+C permanecen bloqueados** en este menú: la activación accesible no está implementada.

## Prueba aislada

`Probar-menu.cmd` crea un perfil independiente, en español y sin tus partidas. En ese perfil Continuar y Cargar deben indicar que no hay partidas. Mantiene separadas las preferencias y configuración del perfil habitual.

## Estado y comprobaciones

- Trece pruebas de lógica, protocolo, generación y salida al lector; ocho pruebas del instalador, además del recorrido de ambos BAT.
- Recorrido real del motor: una intención Arriba, once Abajo y once Arriba. Se recibieron las 21 posiciones esperadas de ida y vuelta, con repeticiones acotadas en los extremos; cero errores de protocolo y cero colisiones de consola.
- La sesión real del jugador produjo 37 instantáneas con revisiones crecientes y 32 salidas Tolk aceptadas, sin rechazos ni errores. El jugador confirmó la audición de las once opciones y del anuncio automático inicial.
- Pendientes: activación nativa, abrir Cargar/Configuración, leer un dato vivo y volver; modales, recuperación del foco y resaltado visual.

Solo cubre las once opciones del panel principal. Personaje de la semana, suscripciones, DLC, redes y otras pantallas siguen fuera de esta cobertura. No se promete compatibilidad con otras versiones, mods, lectores, logros, Ironman o multijugador.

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

Se reutilizan las DLL locales existentes. No redistribuirlas sin resolver su procedencia y obligaciones de licencia, ni redistribuir los archivos completos generados desde CK3.
