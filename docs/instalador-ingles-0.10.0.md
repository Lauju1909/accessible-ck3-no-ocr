# 0.10.0: el instalador en inglés

Pedido del jugador (6 de diciembre de 2026, «Ahora necesito que traduzcas el instalador»). Es la fase 4 del [plan de traducción](plan-traduccion-mod.md), con la decisión que ya recogía: **el instalador, solo en inglés**, sin depender del idioma de Windows ni del juego. A diferencia del mod, el instalador no sabe en qué idioma está el juego antes de instalarlo, y la comunidad es sobre todo anglófona.

## Qué cambia

- **Mensajes de los scripts** (`tools/dev-common.ps1`, `dev-install.ps1`, `dev-start.ps1`, `dev-uninstall.ps1`, `dev-logs.ps1`) y de `tools/launch_manifest.py` (versión del juego y archivos contratados): todos en inglés. Los usan los `.bat` de la release (`install.bat`, `start.bat`, `uninstall.bat`) y los de desarrollo (`dev_install.bat`, `dev_start.bat`, `dev_uninstall.bat`, `start.bat`).
- **La pausa final**: `pause` escribía el aviso de Windows en el idioma del sistema («Presione una tecla para continuar…»). Ahora los `.bat` escriben «Press any key to close this window.» y llaman a `pause >nul`.
- El mensaje del inventario incompatible dice ahora qué hacer: «Incompatible installation inventory. The installed mod may come from another version: use the install, start and uninstall files of the version you installed.» Es el caso que tuvo el jugador con los `.bat` de la release 0.9.1 y una instalación 0.9.2.
- Los comentarios siguen en español, como el resto del trabajo interno.

## Qué no cambia

- Los errores que vienen de Windows o de .NET (por ejemplo, un archivo bloqueado) siguen en el idioma de Windows: el instalador los repite tras su propio texto.
- En desarrollo, `dev_install.bat` muestra el error completo de PowerShell, cuyo formato depende del idioma de Windows; la release lo resume en una línea «Error: …».
- Los mensajes del generador (`build_mod.py`, solo en desarrollo: la release trae el mod ya generado) y las herramientas de sondas (`character-probe.ps1`, `prepare-probe.ps1`, `start-menu.ps1`, `check_*_probe.bat`) siguen en español.

## Documentación

`STATUS.md` y `ESTADO.md`, `README.md`, `tools/release/README.txt` y `LEEME.txt`: el instalador habla inglés. En la parte española, cada caso de error lleva el comienzo del mensaje inglés («Close CK3 before…», «This version of the mod is for CK3…», «A file of your copy of CK3 is not the one the mod expects…», «CK3 was not found…») para reconocerlo al oírlo. Versión 0.10.0.

## Pruebas

- `test-dev-start.ps1` (11), `test-dev-logs.ps1` (6) y `test-dev-game-root.ps1` (13): correctas. Esta última busca `-GameRoot` y las rutas en el mensaje de «CK3 was not found», que se conservan.
- Módulos de Python con la versión y `test_translation`: 93 pruebas correctas.
- `test-dev-install.ps1` no se ejecutaba desde 0.9.2 y estaba roto por sus propios datos, no por el instalador: simulaba inventarios antiguos quitando `window_diarchy.gui`, `window_activity_planner.gui` y `window_army.gui`, que están en el contrato de eventos desde 0.2.3 y por tanto en todos los inventarios reales; borraba dos veces los archivos que `EventFiles` repite; y el caso de 0.7.6 conservaba archivos de versiones posteriores. Corregida la prueba (ver `AGENTS.md`); 44 casos en una ejecución completa y el último, ya corregido, por separado.
