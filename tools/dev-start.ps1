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
    if (Get-RunningCk3) { throw 'Close CK3 before starting. It will not be closed automatically.' }
    $GameRoot = Resolve-DevGameRoot $GameRoot
    Write-Output "CK3 folder: $GameRoot"
    if ($CollectionProbe -and $CharacterProbe) { throw 'Choose only one probe.' }
    $UserDir = Resolve-DevPreferredUserDir $UserDir
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { throw "The mod is not installed. Run $script:DevInstaller first." }
    if (-not [string]::Equals($receipt.game_root, [IO.Path]::GetFullPath($GameRoot).TrimEnd('\','/'), [StringComparison]::OrdinalIgnoreCase)) {
        throw "The installation belongs to another CK3 folder. Run $script:DevInstaller with -GameRoot and -UserDir."
    }
    foreach ($relative in $receipt.files.PSObject.Properties.Name) {
        if (-not (Test-Path -LiteralPath (Join-Path $paths.Target $relative) -PathType Leaf)) {
            throw "An installed file is missing: $relative. Run $script:DevInstaller."
        }
    }
    if (-not (Test-Path -LiteralPath $paths.Descriptor -PathType Leaf)) { throw "The mod descriptor is missing. Run $script:DevInstaller." }
    $config = Read-DevConfig $paths.Config
    if (@($config.enabled_mods) -notcontains "mod/$script:DevId.mod") { throw "The mod is not enabled. Run $script:DevInstaller." }
    $python = Resolve-DevPython
    $manifestPath = Join-Path $paths.Target 'aac-manifest.json'
    $mode = if ($CharacterProbe) { 'character' } elseif ($CollectionProbe) { 'collection' } else { 'normal' }
    # Leer solo el resumen en PowerShell; el manifiesto completo puede ocupar decenas de MB.
    $checkArguments = @("$PSScriptRoot/launch_manifest.py", '--manifest', $manifestPath, '--game', $GameRoot, '--mode', $mode, '--installer', $script:DevInstaller)
    if ($script:DevRelease) { $checkArguments += '--release' }
    $summary = & $python.Exe @($python.Flags) @checkArguments
    if ($LASTEXITCODE -ne 0) { throw 'Cannot start with this installation. See the message above.' }
    $manifest = $summary | ConvertFrom-Json
    # La identidad del payload se conserva. Los logs se vacían con CK3 cerrado;
    # run_id distingue cada ejecución sin reescribir el mod instalado.
    $runId = [Guid]::NewGuid().ToString()
    $pythonw = $python.Gui
    $logs = Reset-DevLogs $paths.Root
    $auditDir = $logs.AuditDir
    Write-Output 'Starting Crusader Kings III with the mod and the screen reader companion. NVDA must be running.'
    if ($CharacterProbe) {
        Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $auditDir 'character-probe-manifest.json')
        Copy-Item -LiteralPath $paths.Receipt -Destination (Join-Path $auditDir 'character-probe-install.json')
        Write-Output 'Alt+D probe: enter New Game, close the welcome screen and wait for the zero counter announcement. Press and release Alt+D twice, waiting for the announcement in between.'
        Write-Output 'The verified copy does not prove loading: the announcement and the logs must come from CK3.'
    } elseif ($CollectionProbe) {
        Write-Output 'Probe active: enter New Game with the keyboard. After the welcome screen closes, it will publish the collections and change the scenario once.'
    }
    $gameArguments = @(('-userdir="'+$paths.Root.Replace('\','/')+'"'), '-gdpr-compliant')
    if ($NoDebug) { Write-Output 'Without debug mode (-debug_mode).' } else { $gameArguments = @('-debug_mode') + $gameArguments }
    $game = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList $gameArguments -WorkingDirectory "$GameRoot/binaries" -PassThru
    $arguments = @($python.Flags) + @((Join-Path $paths.Target 'aac-runtime/companion/main.py'), '--log', $logs.DebugLog, '--manifest', (Join-Path $paths.Target 'aac-manifest.json'), '--pid', [string]$game.Id, '--audit', (Join-Path $auditDir 'reader.jsonl'))
    $quoted = ($arguments | ForEach-Object { '"'+$_+'"' }) -join ' '
    $reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WindowStyle Hidden -RedirectStandardError (Join-Path $auditDir 'reader.stderr.txt') -PassThru
    [IO.File]::WriteAllText((Join-Path $auditDir 'session.json'), (@{game_pid=$game.Id; reader_pid=$reader.Id; user_dir=$paths.Root; session=$manifest.session; run_id=$runId; character_probe=[bool]$CharacterProbe; debug_mode=(-not $NoDebug)} | ConvertTo-Json))
    Write-Output "Diagnostics: $auditDir"
} catch { Exit-DevError $_ }
