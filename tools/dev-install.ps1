param(
    [string]$GameRoot,
    [string]$UserDir,
    [switch]$CollectionProbe,
    [switch]$CharacterProbe
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-RunningCk3) { throw 'Close CK3 before installing or updating. It will not be closed automatically.' }
    $GameRoot = Resolve-DevGameRoot $GameRoot
    Write-Output "CK3 folder: $GameRoot"
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $repo = Split-Path $PSScriptRoot -Parent
    $python = Resolve-DevPython
    if ($script:DevRelease) {
        # 0.9.1: la release trae el mod ya generado (app/payload). Solo se copia si el juego es exactamente
        # aquel para el que se generó: la versión y los archivos contratados.
        if ($CollectionProbe -or $CharacterProbe) { throw 'The release does not include the development probes.' }
        $payload = Join-Path $repo 'payload'
        $manifestPath = Join-Path $payload 'aac-manifest.json'
        if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'The mod is missing from the release. Extract the complete release again.' }
        Write-Output 'Checking the CK3 version.'
        # El motivo lo escribe launch_manifest.py en la consola; aquí solo se detiene la instalación.
        $null = & $python.Exe @($python.Flags) "$PSScriptRoot/launch_manifest.py" --manifest $manifestPath --game $GameRoot --mode normal --installer $script:DevInstaller --release
        if ($LASTEXITCODE -ne 0) { throw 'Nothing was installed.' }
    } else {
        $payload = Join-Path $repo ('out/dev-builds/' + [Guid]::NewGuid().ToString())
        $buildArguments = @($python.Flags) + @("$PSScriptRoot/build_mod.py", '--game', $GameRoot, '--output', $payload)
        if ($CollectionProbe) { $buildArguments += '--collection-probe' }
        if ($CharacterProbe) { $buildArguments += '--character-probe' }
        Write-Output 'Generating the mod from your copy of CK3. It takes about two minutes; do not close this window.'
        & $python.Exe @buildArguments
        if ($LASTEXITCODE -ne 0) { throw 'The mod could not be generated; nothing was installed.' }
    }
    Install-DevPayload -Payload $payload -Repo $repo -UserDir $UserDir -GameRoot $GameRoot
    $manifest = Get-Content -LiteralPath (Join-Path $payload 'aac-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($CharacterProbe) {
        Write-Output 'Loading and Alt+D probe installed on disk. Loading in CK3 is not verified yet.'
    } elseif ($CollectionProbe) {
        Write-Output 'To start the probe with the screen reader companion: dev_start_collection_probe.bat.'
        Write-Output 'Collection probe installed. In New Game it will publish identities and change the scenario once; it never starts a campaign.'
    } elseif ($script:DevRelease) {
        Write-Output "Installation finished: Alfred's Accessible CK3 $($manifest.version) for CK3 $($manifest.game_version). To play, open NVDA and run start.bat."
    } else {
        Write-Output "Installed $($manifest.version) for CK3 $($manifest.game_version). To start: dev_start.bat (debug mode) or start.bat."
    }
} catch { Exit-DevError $_ }
