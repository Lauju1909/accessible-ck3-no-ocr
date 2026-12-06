# Release local con Python propio (0.9.1)

Pedido del jugador (6 de diciembre de 2026): crear una release local en la raíz del proyecto para simular una real: instalar, lanzar el juego y desinstalar desde ella, sin depender del Python del desarrollador. Después, el mismo día, que la release lleve el mod ya generado en vez de generarlo en el equipo del jugador (sección «El mod ya generado»).

## Qué se genera

`python -B tools/build_release.py` deja en la raíz del proyecto (ignoradas por git):

- `alfreds-accessible-ck3-0.9.1/`: la release descomprimida.
- `alfreds-accessible-ck3-0.9.1.zip`: lo que se subiría a GitHub. Su carpeta de primer nivel tiene el mismo nombre.

Opciones: `--output CARPETA` para dejarla en otro sitio y `--no-zip` para no crear el zip. Si ya existe una release con ese nombre, la sustituye; se niega a borrar una carpeta que no lleve `app/aac-release.json`. La arma primero en `<nombre>.partial` y solo la renombra tras comprobarla.

Contenido:

| Ruta | Qué es |
|---|---|
| `install.bat`, `start.bat`, `uninstall.bat` | Lanzadores. Install y uninstall esperan una tecla al final; start solo si falla. Solo ASCII, porque cmd lee el .bat con la página de códigos de la consola. |
| `LEEME.txt` | Instrucciones para el jugador, UTF-8 con BOM y CRLF para el Bloc de notas (plantilla `tools/release/LEEME.txt`). |
| `README.txt`, `LEEME.txt`, `LICENSE`, `LICENSES/` | Instrucciones en inglés y en español (plantillas en `tools/release/`) y licencias. |
| `documents/english/`, `documents/spanish/` | `STATUS.md`, `KEYS.md` y `THIRD-PARTY-NOTICES.md`; `ESTADO.md`, `ATAJOS.md` y `COMPONENTES-DE-TERCEROS.md` (desde la documentación en inglés, [documentacion-ingles-0.9.1.md](documentacion-ingles-0.9.1.md)). |
| `app/tools/` | Los cinco `dev-*.ps1` de instalación, arranque, desinstalación y registros, `DevPathInfo.cs`, `event_contract.json` y `launch_manifest.py`. El generador no viaja. |
| `app/payload/` | El mod ya generado: 170 `.gui`, 18 `.yml`, la localización personalizable, `descriptor.mod` (sin `path`, que se añade al instalar) y `aac-manifest.json`. |
| `app/companion/`, `app/mod/` | La compañera y las DLL de Tolk y NVDA, con la misma disposición que en el repositorio: `Install-DevPayload` copia `aac-runtime/` desde la carpeta padre de `tools/`. |
| `app/python/` | Copia del Python que ejecuta el script: `python.exe`, `pythonw.exe`, sus DLL, `DLLs/` y `Lib/` sin pruebas, IDLE, tkinter, ensurepip ni lib2to3, con `site-packages` vacío. Sin archivos de depuración (`*_d.*`, `.pdb`). |
| `app/aac-release.json` | Marca de release: versión del mod y del juego, sesión del mod, versión de Python, commit y si el árbol tenía cambios. |

Hoy ocupa 187 MB descomprimida y 22 MB en zip (Python 3.12.0; el mod, 147 MB). Antes del mod ya generado, con numpy y Pillow, eran 85 y 30 MB.

## Modo release de los scripts

No hay scripts propios de la release: `dev-common.ps1` detecta `app/aac-release.json` en la carpeta padre de `tools/` (`$script:DevRelease`) y cambia cuatro cosas:

- **Python**: `Resolve-DevPython` usa solo `app/python` con `-E -s -B`. Si falta, se niega: no recurre al Python del PATH, porque eso ocultaría una release rota en el equipo del desarrollador. En desarrollo sigue usando el `python` del PATH, solo con `-B`.
- **Mensajes**: los avisos nombran `install.bat` y no `dev_install.bat` (`$script:DevInstaller`, también pasado a `launch_manifest.py --installer`).
- **Errores**: `Exit-DevError` los dice en una línea, `Error: …`, sin la ruta del script ni el detalle de PowerShell, que son ruido para el lector. En desarrollo se conserva el error completo.
- **Instalación**: `dev-install.ps1` no genera; comprueba el juego y copia `app/payload` (sección siguiente). Las sondas de desarrollo (`-CollectionProbe`, `-CharacterProbe`) se rechazan.

### Aislamiento sin `._pth`

No se usa un `python312._pth` como el paquete «embeddable» oficial: activa el modo aislado, que no añade la carpeta del script a `sys.path`, y el generador y la compañera importan sus módulos hermanos. Se usa la disposición de una instalación completa con `-E -s`. `-E` ignora las variables `PYTHON*` y `-s` los paquetes del usuario. El prefijo sale de `Lib/os.py` junto al ejecutable.

`build_release.py` lo comprueba en cada release ejecutando el Python incluido con `PATH` reducido a System32 y `PYTHONPATH`/`PYTHONHOME` trampa:

- Ninguna ruta de `sys.path` queda fuera de `app/`, aunque esta máquina tiene `HKLM\SOFTWARE\Python\PythonCore`.
- Importan `launch_manifest` y los 13 módulos de la compañera.
- Carga `Tolk.dll`.
- `pythonw.exe` usa su propia carpeta.
- No hay `app/out`. Fuera de `app/payload` no hay `.gui`, `.yml`, `.shortcuts`, `.mod` ni `aac-manifest.json`, y dentro no hay `.dds`, `.mesh`, `.exe` ni `.dll`.

## El mod ya generado

Pregunta del jugador: si hacía falta generar el mod en cada equipo. **Investigado**: no. Para una misma versión de CK3 la generación es idéntica salvo el identificador de sesión, y solo el recibo de instalación (`.aac-dev-install.json`) y la línea `path=` del descriptor llevan rutas del equipo, y las escribe `Install-DevPayload`. Las reglas que Paradox publicó para los mods (2018) permiten distribuirlos gratis, sin el ejecutable y útiles solo con el juego; el acuerdo de usuario vigente no está comprobado. El jugador decidió incluirlo («Sí, cámbiala»).

**Implementado**:

- `build_release.py` genera el mod en `app/payload` con el Python del desarrollador (`--game` elige la copia de CK3; por defecto, `build_mod.GAME`). Se niega si la versión no es `VERSION`/`GAME_VERSION`, si es una variante de investigación o una sonda, si falta el contrato de archivos del juego o si algún archivo contiene la ruta del perfil del desarrollador (con barras inversas simples o dobles, o con barras normales). La sesión queda en `aac-release.json`.
- `dev-install.ps1` en modo release: dice «Comprobando la versión de CK3.», pasa `launch_manifest.py --release` sobre `app/payload/aac-manifest.json` y, si falla, el motivo y «Error: No se ha instalado nada.». Después `Install-DevPayload` copia, como en desarrollo. Ya no se borra nada tras instalar: `app/payload` es parte de la release.
- `launch_manifest.py --release` cambia dos consejos, porque reinstalar no adapta el mod: con otra versión, «Esta versión del mod es para CK3 1.21.1.1 y tu juego es CK3 X. Hace falta una versión del mod para tu versión del juego.»; con un archivo contratado distinto, verificar la integridad de los archivos en Steam. `dev-start.ps1` lo pasa en modo release. En los dos modos, un archivo contratado ausente se dice en español en vez del error de Python.
- La release ya no lleva el generador, numpy ni Pillow, ni `geography_contract.json`.

**Comprobado técnicamente**, desde el zip en una ruta con espacios, perfil desechable y PATH sin Python:

- `install.bat` instala 206 archivos en 22 s (antes 134 s) y reinstala en 25 s. `app/payload` sigue en la release y no aparece `app/out`.
- `launch_manifest.py --release` acepta la instalación; `uninstall.bat` la retira; `start.bat` sin instalación lo dice.
- Con un CK3 falso de versión 1.22.0 dice la versión del mod y la del juego, y «No se ha instalado nada»; con la versión correcta y uno de los 154 archivos contratados cambiado, nombra el archivo y aconseja verificar la integridad en Steam. En los dos casos el perfil queda igual.
- `test-dev-start.ps1` (11) y `test-dev-game-root.ps1` (13) pasan.

`dev_install.bat` no cambia: sigue generando el mod a partir de la copia de CK3 del jugador.

## Detección de CK3 por Steam

`Resolve-DevGameRoot` busca primero en las bibliotecas que declara Steam y después en las dos rutas fijas de antes, sin repetir ninguna:

1. `Get-DevSteamGameRoots` toma `SteamPath` e `InstallPath` del registro (HKCU y HKLM, también WOW6432Node).
2. Añade las rutas `"path"` de `steamapps\libraryfolders.vdf` (`ConvertFrom-DevSteamLibraryFolders` deshace las barras dobles).

Afecta también a `dev_install.bat`. Usa `[IO.Path]::Combine` en vez de `Join-Path`, que en Windows PowerShell 5.1 falla si la unidad no existe: una biblioteca en un disco externo desconectado o, antes de este cambio, la ruta fija `D:\SteamLibrary` en un equipo sin unidad D tras no encontrar el juego en C.

En esta máquina devuelve `c:\program files (x86)\steam\…` (sin el juego) y `D:\SteamLibrary\…`, que es la elegida.

## Comprobado técnicamente

Esta sección y la siguiente describen la release cuando `install.bat` aún generaba el mod; sus tiempos de instalación ya no valen para la release (unos 20 s, sección «El mod ya generado»), pero sí para `dev_install.bat`.

- `tests/test-dev-game-root.ps1`: 13 pruebas. Las siete anteriores y seis nuevas: biblioteca de Steam fuera de las rutas fijas, en una unidad E: que no existe; prioridad de Steam; Steam sin el juego; ruta repetida; diagnóstico con las rutas de Steam; y lectura de `libraryfolders.vdf`.
- `tests/test-dev-start.ps1`: 11 pruebas.
- `tests/test-dev-install.ps1`: pasa el primer caso (instalar, actualizar y desinstalar). El segundo («actualizar la sonda 0.3.8 retira gui/aac.shortcuts…») falla con «Inventario de instalación incompatible» y detiene el resto. Es un fallo previo: falla igual con el `dev-common.ps1` del commit anterior (2b39391) y no se ejecutaba desde 0.9.0.
- Zip descomprimido en `%TEMP%\aac release prueba …` (ruta con espacios) y perfil desechable `perfil con espacios`, con `PATH` sin Python y variables `PYTHON*` trampa (`run-bat.cmd` del scratchpad):
  - `install.bat` instala, con caché fría, en 283 s. Reinstalar sobre lo instalado, con caché, lleva 154 s. La generación sola tarda unos 130 s, igual con el Python incluido que con el del sistema; el resto es la copia de 147 MB y sus hashes. Tras la caché de lecturas (sección siguiente): 134 s la primera vez y 109 s al reinstalar.
  - `launch_manifest.py` con el Python incluido acepta la instalación.
  - La compañera instalada importa sus módulos desde el perfil con el Python incluido (`main.py --help`).
  - Con la carpeta de la release como directorio de trabajo y `PATH` sin Python, `Speech` carga `nvdaControllerClient64.dll` y Tolk desde `app/mod` y detecta NVDA, sin hablar. Las DLL se cargan por ruta absoluta, derivada de `__file__`.
  - `uninstall.bat` deja el perfil sin el mod y sin `dlc_load.json`, que no existía antes.
  - `start.bat` sin instalación dice «No hay un mod instalado. Ejecuta primero install.bat.» y no abre CK3.
- Pendiente de la prueba del jugador: instalar desde la release en su perfil real, jugar con `start.bat` y desinstalar con `uninstall.bat`.

## Generación más rápida: caché de lecturas

Pedido del jugador: que el instalador tarde menos. **Medido** con cProfile y con un recuento de lecturas:

- `gui_source.parse` se lleva el 70 % de la generación: 1231 lecturas, unos 106 de 152 s con el recuento activo.
- 585 de esas lecturas repiten un texto ya analizado, con 54 s perdidos. Las más caras son las versiones de `hud.gui`, que crece con cada hoja hasta 9 MB, y el resultado de `apply_edits`, que valida su salida y el llamador vuelve a leer.
- La caché del mapa (`out/cache`) apenas cuenta: unos 8 s. La diferencia de la primera instalación (283 frente a 177 s en dos pruebas iguales) es del equipo, probablemente el antivirus revisando lo recién descomprimido.

**Implementado**: `gui_source.parse_cache()` guarda los últimos 64 árboles (`PARSE_CACHE_SIZE`), y `build_mod.generate` la activa como decorador. Fuera de `generate`, `parse` da siempre un árbol nuevo, porque una prueba (`test_main_tab_sheets`, `with_options`) amplía los hijos del árbol que lee. Dentro, ningún módulo de `tools/` modifica los árboles.

**Comprobado técnicamente**:

- La generación baja de 127-130 s a 81 s, con los mismos 191 archivos byte a byte salvo el identificador de sesión.
- El pico de memoria pasa de 591 a 765 MB. Sin límite serían 73 s, pero 2,3 GB.
- Pasan 158 pruebas de `test_core`, `test_main_tab_sheets`, `test_events`, `test_activity_sheets`, `test_gui_diagnostics` y `test_front_menus`.
- Con la release rehecha, el zip instala en 134 s la primera vez y en 109 s al reinstalar.
- El aviso de `dev_install.bat` dice «unos dos minutos».

Descartado: reescribir el analizador por dentro (listas de valores y posiciones en vez de objetos `Match`) gana solo un 11 % por lectura.

`build_release.py` sustituye ahora la release aunque haya una consola abierta en su carpeta: la vacía elemento a elemento en vez de borrarla. Si algo está en uso, como el Python de la release ejecutando la compañera, lo devuelve todo y se niega. Ocurrió al rehacerla con la ventana de `install.bat` del jugador esperando una tecla: se borró el contenido y la carpeta quedó vacía hasta rehacerla.

## Para la release pública

- El Python incluido es el del desarrollador (3.12.0). Antes de publicar conviene armarla con un Python 3.12 reciente.
- Comprobar el acuerdo de usuario vigente de Paradox sobre la distribución de mods antes de subir el mod ya generado.
- Un zip descargado lleva la marca de Internet: al abrir `install.bat` desde el Explorador, Windows puede pedir confirmación. Hay que decidir si el LEEME lo explica o se firma el paquete.

## Instrucciones de instalación revisadas

Pedido del jugador: revisar la documentación, sobre todo las instrucciones para instalar. **Actualizado**:

- `ESTADO.md` tiene una sección propia, «Instalar, jugar y desinstalar», en vez de un punto dentro de los requisitos. Incluye los cuatro pasos con el paquete, los errores más probables y qué hacer con cada uno, cómo indicar la carpeta del juego con `-GameRoot` (abrir una consola con Alt+D, `cmd` e Intro en el Explorador), cómo actualizar el mod, qué hacer tras un parche y el camino desde el código fuente.
- `LEEME.txt` (plantilla `tools/release/LEEME.txt`): los mismos errores, la consola, y las secciones nuevas «Actualizar el mod» y, en «Después de un parche de CK3», desinstalar para jugar sin el mod desde Steam.
- `README.md` enlaza esa sección desde el principio, aclara que las copias adaptadas de archivos del juego de la release no están bajo la GPL y actualiza «Usar la instalación de desarrollo»: requisitos de Python, búsqueda por Steam y `start.bat`.
- `docs/instalacion-desarrollo.md` empieza con el estado actual de 0.9.1 y marca el resto como historial.
- `THIRD-PARTY-NOTICES.md`: los archivos del juego incluidos no están bajo la GPL. Se retiró, a petición del jugador, la frase sobre retirar el mod si Paradox lo pidiera.
- La compañera se ejecuta desde la copia instalada en el perfil, como en desarrollo, y el Python desde la release. Si el jugador borra la carpeta de la release, `start.bat` desaparece con ella; el LEEME pide conservarla.
