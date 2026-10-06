param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
    [string]$UserDir,
    [switch]$CollectionProbe,
    [switch]$CharacterProbe
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-Process ck3 -ErrorAction SilentlyContinue) { throw 'Cierra CK3 antes de instalar o actualizar. No se cerrará automáticamente.' }
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $repo = Split-Path $PSScriptRoot -Parent
    $payload = Join-Path $repo ('out/dev-builds/' + [Guid]::NewGuid().ToString())
    $python = (Get-Command python -ErrorAction Stop).Source
    $buildArguments = @('-B', "$PSScriptRoot/build_mod.py", '--game', $GameRoot, '--output', $payload)
    if ($CollectionProbe) { $buildArguments += '--collection-probe' }
    if ($CharacterProbe) { $buildArguments += '--character-probe' }
    & $python @buildArguments
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el mod; no se ha instalado nada.' }
    Install-DevPayload -Payload $payload -Repo $repo -UserDir $UserDir -GameRoot $GameRoot
    if ($CharacterProbe) {
        Write-Output 'Sonda de carga y Alt+D instalada en disco. La carga en CK3 aún no está comprobada.'
    } elseif ($CollectionProbe) {
        Write-Output 'Para arrancar la sonda con la compañera del lector: dev_start_collection_probe.bat.'
        Write-Output 'Sonda de colecciones instalada. Al entrar en Nueva partida publicará identidades y cambiará una vez de escenario; nunca inicia una campaña.'
    } else {
        $manifest = Get-Content -LiteralPath (Join-Path $payload 'aac-manifest.json') -Raw | ConvertFrom-Json
        Write-Output 'Para arrancar con la compañera del lector: dev_start.bat.'
        Write-Output "$($manifest.version), CK3 $($manifest.game_version): G abre regiones; Intro entra y Retroceso vuelve. Alt+V abre la ficha y Shift+V lee la información. En Elegir otro personaje, Alt+R abre Reglas, X aumenta la dificultad y Z la reduce. Ctrl+Intro empieza con el personaje seleccionado; sin selección lo anuncia. En campaña, Shift+Z lee fecha, velocidad y pausa; Espacio anuncia el estado resultante; Z y X anuncian la velocidad resultante. En eventos: flechas recorren título, descripción y opciones; Inicio/Fin saltan a los extremos; Alt+E muestra o pliega consecuencias; Intro activa la opción enfocada; Alt+V repite. Los atajos del fondo ceden durante el evento. Esta nueva navegación está pendiente de prueba con teclado y lector."
    }
} catch { Write-Error $_; exit 1 }
