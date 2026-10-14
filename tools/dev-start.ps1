param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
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
    if (Get-Process ck3 -ErrorAction SilentlyContinue) { throw 'Cierra CK3 antes de arrancar. No se cerrará automáticamente.' }
    if ($CollectionProbe -and $CharacterProbe) { throw 'Selecciona una sola sonda.' }
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { throw 'No hay un mod instalado. Ejecuta primero dev_install.bat.' }
    if (-not [string]::Equals($receipt.game_root, [IO.Path]::GetFullPath($GameRoot).TrimEnd('\','/'), [StringComparison]::OrdinalIgnoreCase)) {
        throw 'La instalación corresponde a otra carpeta de CK3. Ejecuta dev_install.bat con -GameRoot y -UserDir.'
    }
    foreach ($relative in $receipt.files.PSObject.Properties.Name) {
        if (-not (Test-Path -LiteralPath (Join-Path $paths.Target $relative) -PathType Leaf)) {
            throw "Falta un archivo instalado: $relative. Ejecuta dev_install.bat."
        }
    }
    if (-not (Test-Path -LiteralPath $paths.Descriptor -PathType Leaf)) { throw 'Falta el descriptor. Ejecuta dev_install.bat.' }
    $config = Read-DevConfig $paths.Config
    if (@($config.enabled_mods) -notcontains "mod/$script:DevId.mod") { throw 'El mod no está activado. Ejecuta dev_install.bat.' }
    $python = (Get-Command python -ErrorAction Stop).Source
    $manifestPath = Join-Path $paths.Target 'aac-manifest.json'
    $mode = if ($CharacterProbe) { 'character' } elseif ($CollectionProbe) { 'collection' } else { 'normal' }
    # Leer solo el resumen en PowerShell; el manifiesto completo puede ocupar decenas de MB.
    $summary = & $python -B "$PSScriptRoot/launch_manifest.py" --manifest $manifestPath --game $GameRoot --mode $mode
    if ($LASTEXITCODE -ne 0) { throw 'No se puede arrancar con esta instalación. Revisa el diagnóstico anterior.' }
    $manifest = $summary | ConvertFrom-Json
    # La identidad del payload se conserva. Los logs se vacían con CK3 cerrado;
    # run_id distingue cada ejecución sin reescribir el mod instalado.
    $runId = [Guid]::NewGuid().ToString()
    $pythonw = Join-Path (Split-Path $python -Parent) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) { $pythonw = $python }
    $logs = Reset-DevLogs $paths.Root
    $auditDir = $logs.AuditDir
    Write-Output 'Iniciando el prototipo con tu perfil habitual. NVDA debe estar abierto.'
    if ($CharacterProbe) {
        Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $auditDir 'character-probe-manifest.json')
        Copy-Item -LiteralPath $paths.Receipt -Destination (Join-Path $auditDir 'character-probe-install.json')
        Write-Output 'Sonda Alt+D: entra en Nueva partida, cierra la bienvenida y espera el anuncio del contador cero. Pulsa y suelta Alt+D dos veces, esperando el anuncio entre ambas.'
        Write-Output 'La copia verificada no acredita la carga: el anuncio y los registros deben proceder de CK3.'
    } elseif ($CollectionProbe) {
        Write-Output 'Sonda activa: entra en Nueva partida con teclado. Tras cerrar la bienvenida, publicará las colecciones y cambiará una vez de escenario.'
    } else {
        Write-Output 'Arriba/Abajo recorre el menú. Intro sobre Nueva partida abre la pantalla; el inicio de campaña permanece protegido.'
        Write-Output 'Ficha: enfoca un personaje con las flechas. Alt+V lo selecciona y abre su ficha; Shift+V lo selecciona y lee su información. En destacados se lee su ficha de presentación; en geografía, la del gobernante del mapa. Arriba/Abajo lee campos; Re/Av Pág cambia de categoría; Escape vuelve.'
    }
    $gameArguments = @(('-userdir="'+$paths.Root.Replace('\','/')+'"'), '-gdpr-compliant')
    if ($NoDebug) { Write-Output 'Sin modo depuración (-debug_mode).' } else { $gameArguments = @('-debug_mode') + $gameArguments }
    $game = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList $gameArguments -WorkingDirectory "$GameRoot/binaries" -PassThru
    $arguments = @('-B', (Join-Path $paths.Target 'aac-runtime/companion/main.py'), '--log', $logs.DebugLog, '--manifest', (Join-Path $paths.Target 'aac-manifest.json'), '--pid', [string]$game.Id, '--audit', (Join-Path $auditDir 'reader.jsonl'))
    $quoted = ($arguments | ForEach-Object { '"'+$_+'"' }) -join ' '
    $reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WindowStyle Hidden -RedirectStandardError (Join-Path $auditDir 'reader.stderr.txt') -PassThru
    [IO.File]::WriteAllText((Join-Path $auditDir 'session.json'), (@{game_pid=$game.Id; reader_pid=$reader.Id; user_dir=$paths.Root; session=$manifest.session; run_id=$runId; character_probe=[bool]$CharacterProbe; debug_mode=(-not $NoDebug)} | ConvertTo-Json))
    Write-Output "Diagnóstico: $auditDir"
} catch { Write-Error $_; exit 1 }
