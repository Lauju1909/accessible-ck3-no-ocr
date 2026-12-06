param(
    [string]$GameRoot,
    [string]$UserDir,
    [switch]$CollectionProbe,
    [switch]$CharacterProbe,
    # start.bat: sin -debug_mode (comprobar si el mod funciona sin el modo depuración).
    [switch]$NoDebug
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
. "$PSScriptRoot/dev-logs.ps1"
try {
    if (Get-RunningCk3) { throw 'Cierra CK3 antes de arrancar. No se cerrará automáticamente.' }
    $GameRoot = Resolve-DevGameRoot $GameRoot
    Write-Output "Carpeta de CK3: $GameRoot"
    if ($CollectionProbe -and $CharacterProbe) { throw 'Selecciona una sola sonda.' }
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { throw "No hay un mod instalado. Ejecuta primero $script:DevInstaller." }
    if (-not [string]::Equals($receipt.game_root, [IO.Path]::GetFullPath($GameRoot).TrimEnd('\','/'), [StringComparison]::OrdinalIgnoreCase)) {
        throw "La instalación corresponde a otra carpeta de CK3. Ejecuta $script:DevInstaller con -GameRoot y -UserDir."
    }
    foreach ($relative in $receipt.files.PSObject.Properties.Name) {
        if (-not (Test-Path -LiteralPath (Join-Path $paths.Target $relative) -PathType Leaf)) {
            throw "Falta un archivo instalado: $relative. Ejecuta $script:DevInstaller."
        }
    }
    if (-not (Test-Path -LiteralPath $paths.Descriptor -PathType Leaf)) { throw "Falta el descriptor. Ejecuta $script:DevInstaller." }
    $config = Read-DevConfig $paths.Config
    if (@($config.enabled_mods) -notcontains "mod/$script:DevId.mod") { throw "El mod no está activado. Ejecuta $script:DevInstaller." }
    $python = Resolve-DevPython
    $manifestPath = Join-Path $paths.Target 'aac-manifest.json'
    $mode = if ($CharacterProbe) { 'character' } elseif ($CollectionProbe) { 'collection' } else { 'normal' }
    # Leer solo el resumen en PowerShell; el manifiesto completo puede ocupar decenas de MB.
    $checkArguments = @("$PSScriptRoot/launch_manifest.py", '--manifest', $manifestPath, '--game', $GameRoot, '--mode', $mode, '--installer', $script:DevInstaller)
    if ($script:DevRelease) { $checkArguments += '--release' }
    $summary = & $python.Exe @($python.Flags) @checkArguments
    if ($LASTEXITCODE -ne 0) { throw 'No se puede arrancar con esta instalación. Revisa el diagnóstico anterior.' }
    $manifest = $summary | ConvertFrom-Json
    # La identidad del payload se conserva. Los logs se vacían con CK3 cerrado;
    # run_id distingue cada ejecución sin reescribir el mod instalado.
    $runId = [Guid]::NewGuid().ToString()
    $pythonw = $python.Gui
    $logs = Reset-DevLogs $paths.Root
    $auditDir = $logs.AuditDir
    Write-Output 'Iniciando Crusader Kings III con el mod y la compañera del lector. NVDA debe estar abierto.'
    if ($CharacterProbe) {
        Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $auditDir 'character-probe-manifest.json')
        Copy-Item -LiteralPath $paths.Receipt -Destination (Join-Path $auditDir 'character-probe-install.json')
        Write-Output 'Sonda Alt+D: entra en Nueva partida, cierra la bienvenida y espera el anuncio del contador cero. Pulsa y suelta Alt+D dos veces, esperando el anuncio entre ambas.'
        Write-Output 'La copia verificada no acredita la carga: el anuncio y los registros deben proceder de CK3.'
    } elseif ($CollectionProbe) {
        Write-Output 'Sonda activa: entra en Nueva partida con teclado. Tras cerrar la bienvenida, publicará las colecciones y cambiará una vez de escenario.'
    }
    $gameArguments = @(('-userdir="'+$paths.Root.Replace('\','/')+'"'), '-gdpr-compliant')
    if ($NoDebug) { Write-Output 'Sin modo depuración (-debug_mode).' } else { $gameArguments = @('-debug_mode') + $gameArguments }
    $game = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList $gameArguments -WorkingDirectory "$GameRoot/binaries" -PassThru
    $arguments = @($python.Flags) + @((Join-Path $paths.Target 'aac-runtime/companion/main.py'), '--log', $logs.DebugLog, '--manifest', (Join-Path $paths.Target 'aac-manifest.json'), '--pid', [string]$game.Id, '--audit', (Join-Path $auditDir 'reader.jsonl'))
    $quoted = ($arguments | ForEach-Object { '"'+$_+'"' }) -join ' '
    $reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WindowStyle Hidden -RedirectStandardError (Join-Path $auditDir 'reader.stderr.txt') -PassThru
    [IO.File]::WriteAllText((Join-Path $auditDir 'session.json'), (@{game_pid=$game.Id; reader_pid=$reader.Id; user_dir=$paths.Root; session=$manifest.session; run_id=$runId; character_probe=[bool]$CharacterProbe; debug_mode=(-not $NoDebug)} | ConvertTo-Json))
    Write-Output "Diagnóstico: $auditDir"
} catch { Exit-DevError $_ }
