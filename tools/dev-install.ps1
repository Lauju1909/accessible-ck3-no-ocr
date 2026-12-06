param(
    [string]$GameRoot,
    [string]$UserDir,
    [switch]$CollectionProbe,
    [switch]$CharacterProbe
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-RunningCk3) { throw 'Cierra CK3 antes de instalar o actualizar. No se cerrará automáticamente.' }
    $GameRoot = Resolve-DevGameRoot $GameRoot
    Write-Output "Carpeta de CK3: $GameRoot"
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $repo = Split-Path $PSScriptRoot -Parent
    $python = Resolve-DevPython
    if ($script:DevRelease) {
        # 0.9.1: la release trae el mod ya generado (app/payload). Solo se copia si el juego es exactamente
        # aquel para el que se generó: la versión y los archivos contratados.
        if ($CollectionProbe -or $CharacterProbe) { throw 'La release no incluye las sondas de desarrollo.' }
        $payload = Join-Path $repo 'payload'
        $manifestPath = Join-Path $payload 'aac-manifest.json'
        if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'Falta el mod en la release. Vuelve a descomprimir la release completa.' }
        Write-Output 'Comprobando la versión de CK3.'
        # El motivo lo escribe launch_manifest.py en la consola; aquí solo se detiene la instalación.
        $null = & $python.Exe @($python.Flags) "$PSScriptRoot/launch_manifest.py" --manifest $manifestPath --game $GameRoot --mode normal --installer $script:DevInstaller --release
        if ($LASTEXITCODE -ne 0) { throw 'No se ha instalado nada.' }
    } else {
        $payload = Join-Path $repo ('out/dev-builds/' + [Guid]::NewGuid().ToString())
        $buildArguments = @($python.Flags) + @("$PSScriptRoot/build_mod.py", '--game', $GameRoot, '--output', $payload)
        if ($CollectionProbe) { $buildArguments += '--collection-probe' }
        if ($CharacterProbe) { $buildArguments += '--character-probe' }
        Write-Output 'Generando el mod a partir de tu copia de CK3. Tarda unos dos minutos; no cierres esta ventana.'
        & $python.Exe @buildArguments
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el mod; no se ha instalado nada.' }
    }
    Install-DevPayload -Payload $payload -Repo $repo -UserDir $UserDir -GameRoot $GameRoot
    $manifest = Get-Content -LiteralPath (Join-Path $payload 'aac-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($CharacterProbe) {
        Write-Output 'Sonda de carga y Alt+D instalada en disco. La carga en CK3 aún no está comprobada.'
    } elseif ($CollectionProbe) {
        Write-Output 'Para arrancar la sonda con la compañera del lector: dev_start_collection_probe.bat.'
        Write-Output 'Sonda de colecciones instalada. Al entrar en Nueva partida publicará identidades y cambiará una vez de escenario; nunca inicia una campaña.'
    } elseif ($script:DevRelease) {
        Write-Output "Instalación terminada: Alfred's Accessible CK3 $($manifest.version) para CK3 $($manifest.game_version). Para jugar, abre NVDA y ejecuta start.bat."
    } else {
        Write-Output "Instalado $($manifest.version) para CK3 $($manifest.game_version). Para arrancar: dev_start.bat (modo depuración) o start.bat."
    }
} catch { Exit-DevError $_ }
