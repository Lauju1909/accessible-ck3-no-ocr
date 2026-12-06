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

## Preparación de la primera release pública

El jugador probó los tres archivos del paquete 0.10.0. Antes de publicarlo (7 de diciembre de 2026):

- **Datos del equipo en el paquete**: los 519 `.pyc` de `app/python/Lib` guardaban la ruta de su fuente, con el nombre de usuario de Windows del desarrollador; estaban también en el zip. `build_release.py` ya no copia ninguna carpeta `__pycache__` del Python (`LIB_SKIP_ANYWHERE`). El Python del jugador compila los módulos la primera vez que arranca, en su propia carpeta. La comprobación de rutas del perfil (`home_leaks`) pasa a cubrir todo el paquete en `verify`, y busca la ruta sin la unidad, con barras normales, invertidas o dobladas, sin distinguir mayúsculas.
- **Avisos citados en español en `STATUS.md`**: un jugador con el juego en inglés oye «Game window not read yet», «Reading pending», «New tip», «Queued construction», «you cannot afford it»… La página daba el texto español con una traducción entre paréntesis; ahora da el inglés que se oye. `ESTADO.md` sigue citando el español.
- **Informar de fallos**: no se decía adónde. `STATUS.md`, `ESTADO.md`, `README.txt` y `LEEME.txt` enlazan https://github.com/aefren/accessible-ck3-no-ocr/issues, piden ventana, tecla y lo oído, y avisan de que los registros pueden mostrar el nombre de usuario de Windows.

## Nombre nuevo

Petición del jugador (7 de diciembre de 2026): «El mod se debe llamar accessible ck3 (No OCR) para diferenciarse de otros proyectos que ya hay, que usan OCR». El nombre del jugador solo queda en el copyright.

- **Nombre**: «Accessible CK3 (No OCR)» en el descriptor del mod, el mensaje final del instalador y toda la documentación; `accessible-ck3-no-ocr` en los identificadores: carpeta `mod/accessible-ck3-no-ocr` y descriptor `mod/accessible-ck3-no-ocr.mod` del perfil, carpeta y zip de la release, sondas y pruebas.
- **El descriptor es la prueba de propiedad**: `Test-DevDescriptorOwned` compara su nombre con la misma cadena que escribe `build_mod.py`. Se compara con `-eq`: los paréntesis no deben llegar a una expresión regular.
- **Sin migración**: nadie más tenía instalado el nombre anterior. La instalación del jugador se quitó con los scripts anteriores antes del cambio (`dlc_load.json` quedó sin mods), y los paquetes anteriores pasaron a `out/old-releases/`.
- **No cambian** los identificadores internos `AAC`: protocolos, `aac-manifest.json`, `.aac-dev-install.json`, `aac-dev-logs` y las claves `AAC_p…`.
- **Sin Python en los textos para jugadores**: `README.txt`, `LEEME.txt`, `STATUS.md` y `ESTADO.md` ya no lo mencionan; el apartado para instalar desde el código fuente sí.
- **Repositorio**: renombrado en GitHub a `aefren/accessible-ck3-no-ocr` («Renombra el repo»); `origin` apunta a la dirección nueva y GitHub redirige las anteriores.

## Lo que aún no está disponible

Petición del jugador: «agrega en los documentos en inglés y español que lo que no está aún implementado vendrá en futuras instalaciones». «What cannot be done yet» (`STATUS.md`) y «Lo que todavía no se puede hacer» (`ESTADO.md`) empiezan diciendo que nada de eso está disponible aún pero llegará en futuras versiones; en mover ejércitos se añade «todavía». Las notas de la release lo presentan igual («Not available yet»).
