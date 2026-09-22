# Instalación de desarrollo

Los puntos de entrada son `dev_install.bat`, `dev_uninstall.bat` y `dev_start.bat`, en la raíz del proyecto. Se revisaron los scripts de Battle Brothers y Kenshi como referencia funcional; esta implementación es propia y usa las rutas y el formato de mods de CK3.

## Uso

Con CK3 cerrado:

```powershell
.\dev_install.bat
.\dev_start.bat
.\dev_uninstall.bat
```

Son acciones alternativas según lo que necesites, no una secuencia para ejecutar seguida:

- `dev_install.bat`: verifica los hashes de la versión del juego, genera el mod desde la GUI local, copia la compañera y las dos DLL existentes y registra el descriptor en `dlc_load.json`. Repetirlo actualiza la instalación sin duplicar la entrada.
- `dev_start.bat`: actualiza la instalación para obtener una nueva identidad de sesión y arranca CK3 directamente con `-debug_mode` y la compañera del lector. Usa el perfil habitual y sus partidas. NVDA debe estar abierto. No requiere pasar por el launcher.
- `dev_uninstall.bat`: retira los archivos que instaló y revierte su cambio de activación. Repetirlo cuando no existe una instalación gestionada no modifica nada.

Los tres rechazan la operación mientras hay un proceso CK3 abierto; no lo cierran. No necesitan elevación administrativa para una carpeta Documentos accesible al usuario. Los BAT propagan argumentos y códigos de salida; ante error mantienen la ventana abierta. `ExecutionPolicy Bypass` se aplica solamente al proceso PowerShell del BAT, sin cambiar la política guardada del sistema.

Rutas alternativas, por ejemplo para un perfil de desarrollo separado:

```powershell
.\dev_install.bat -GameRoot "D:\SteamLibrary\steamapps\common\Crusader Kings III" -UserDir "D:\pruebas\ck3"
.\dev_start.bat -GameRoot "D:\SteamLibrary\steamapps\common\Crusader Kings III" -UserDir "D:\pruebas\ck3"
.\dev_uninstall.bat -UserDir "D:\pruebas\ck3"
```

Usa el mismo `UserDir` para las tres acciones. La ausencia de `UserDir` hace que Windows resuelva Documentos mediante su API. En este equipo devuelve `C:\Users\alfre\OneDrive\Documentos`; se comprobó su reconocimiento en lectura, sin instalar allí durante las pruebas.

## Archivos gestionados

Dentro de `Documentos\Paradox Interactive\Crusader Kings III`:

- `mod/alfreds-accessible-ck3/`: GUI generada, descriptor interno, contrato semántico, compañera y DLL locales bajo `aac-runtime/`.
- `mod/alfreds-accessible-ck3.mod`: descriptor de registro, con ruta absoluta al payload.
- `mod/alfreds-accessible-ck3/.aac-dev-install.json`: propietario, inventario SHA-256, ruta del perfil y datos necesarios para restaurar la configuración.
- `dlc_load.json`: se añade exclusivamente `mod/alfreds-accessible-ck3.mod` a `enabled_mods`, preservando los demás mods, DLC deshabilitados y campos adicionales.

El juego base queda en solo lectura. No se copian las DLL a sus binarios, no se modifica Steam ni la base de datos del launcher y no se editan partidas o preferencias. El launcher puede regenerar `dlc_load.json` al arrancar desde Steam: `dev_start.bat` vuelve a registrar el mod y arranca directamente con los argumentos y la compañera necesarios. Una instalación copiada no implica que arrancar por Steam vaya a iniciar esa compañera.

La desinstalación restaura exactamente los bytes previos de `dlc_load.json` si no hubo cambios ajenos. Si el jugador modificó después la lista, retira solo la entrada propia que añadió, conservando esos cambios, incluso después de reinstalar. Si el archivo no existía, lo retira cuando sigue siendo exclusivamente el creado por el instalador.

Se rechazan destinos ocupados sin manifiesto propio, inventarios desconocidos y archivos gestionados cuyo hash haya cambiado. No se sobrescriben ni borran modificaciones manuales. Los archivos ajenos dentro de la carpeta del mod se conservan. No hay borrados recursivos: únicamente se eliminan archivos del inventario y directorios conocidos que estén vacíos. Los enlaces/junctions se rechazan; las etiquetas de archivos de nube de OneDrive se admiten mediante consulta de metadatos del sistema.

Los errores de escritura activan una reversión de los archivos afectados. Si el sistema impide esa reversión se informa expresamente; no se promete recuperación automática ante apagados o terminación forzosa del instalador.

Los diagnósticos del arranque quedan en `aac-dev-logs/<identidad>/` dentro del perfil. Los payloads de construcción quedan en `out/dev-builds/` del proyecto. La desinstalación conserva ambos como evidencia. Python se inicia con `-B` para no generar cachés dentro del payload instalado.

## Verificación

Comprobado técnicamente el 2026-09-23 con Windows PowerShell 5.1, Python local y payload generado desde CK3 1.19.0.6. Pruebas en perfiles desechables dentro del proyecto:

```powershell
powershell -NoProfile -File tests/test-dev-install.ps1
```

Ocho casos aprobados: instalación/actualización/reversión exacta, perfil nuevo, cambios posteriores del jugador, archivos gestionados editados, destino ajeno/JSON inválido, inventario manipulado, reversión de una escritura fallida y rechazo de junctions. Incluye rutas con espacios y caracteres españoles. Evidencia del conjunto de pruebas en `runtime/dev-install-tests/` (una carpeta por ejecución).

Se comprobó también la sintaxis de los cuatro scripts PowerShell y un recorrido real de `dev_install.bat` → `dev_uninstall.bat` con una ruta que contiene espacios (`runtime/dev-entry-tests/0246f508-1e2a-415a-b1cd-b52d2e67ebc4`). Esa prueba detectó un conflicto de módulos al heredar el entorno de PowerShell 7; se corrigió cargando explícitamente la utilidad del host Windows PowerShell. Los scripts contienen BOM UTF-8 para conservar el español en PowerShell 5.1. La validación inicial se limitó a perfiles aislados; después se ejecutaron `dev_install.bat` y `dev_start.bat` con el perfil real y el jugador confirmó el arranque con lector.

**El instalador está implementado y comprobado técnicamente.** La revisión 0.1.1 supera el recorrido interno y la navegación física del menú está confirmada por el jugador. La activación sigue pendiente. Véase `correccion-recorrido-menu.md`.

Actualización posterior: se aplicó la corrección de carga de Tolk al perfil real mediante `dev_install.bat` y se verificó el hash instalado; véase `diagnostico-tolk.md`. Una nueva sesión mediante `dev_start.bat` confirmó el anuncio automático inicial y las once opciones. La ausencia de instalación real descrita en la validación inicial del instalador es un dato histórico.
