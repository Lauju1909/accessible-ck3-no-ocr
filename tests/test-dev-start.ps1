param([string]$ToolsRoot = (Join-Path (Split-Path $PSScriptRoot -Parent) 'tools'))
$ErrorActionPreference = 'Stop'
$root = Join-Path $env:TEMP ('aac-launch-tests-' + [Guid]::NewGuid())
$localTools = Join-Path $root 'tools'
$userDir = Join-Path $root 'perfil con espacios'
$gameRoot = Join-Path $root 'game'
[IO.Directory]::CreateDirectory($localTools) | Out-Null
[IO.Directory]::CreateDirectory((Join-Path $gameRoot 'launcher')) | Out-Null
[IO.Directory]::CreateDirectory((Join-Path $gameRoot 'binaries')) | Out-Null
foreach ($name in @('dev-start.ps1','dev-common.ps1','dev-logs.ps1','launch_manifest.py','event_contract.json')) {
    Copy-Item -LiteralPath (Join-Path $ToolsRoot $name) -Destination $localTools
}
# Un instalador trampa demuestra que el arranque no intenta instalar.
[IO.File]::WriteAllText((Join-Path $localTools 'dev-install.ps1'), 'throw "No debe instalar"')
$env:AAC_LAUNCH_TEST_ROOT = $root
$mocks = @'
function Get-Process { if (Test-Path (Join-Path $env:AAC_LAUNCH_TEST_ROOT 'running')) { return @{Id=123;HandleCount=1} } }
function Start-Process {
    param($FilePath,$ArgumentList,$WorkingDirectory,[switch]$PassThru,$WindowStyle,$RedirectStandardError)
    Add-Content -LiteralPath (Join-Path $env:AAC_LAUNCH_TEST_ROOT 'launches.txt') -Value $FilePath
    return [pscustomobject]@{Id=12345}
}
'@
Add-Content -LiteralPath (Join-Path $localTools 'dev-common.ps1') -Value $mocks
. (Join-Path $ToolsRoot 'dev-common.ps1')
$paths = Get-DevPaths $userDir
foreach ($relative in $script:ManagedFiles) {
    $path = Join-Path $paths.Target $relative
    [IO.Directory]::CreateDirectory((Split-Path $path -Parent)) | Out-Null
    [IO.File]::WriteAllText($path, 'fixture')
}
[IO.File]::WriteAllText((Join-Path $gameRoot 'binaries/ck3.exe'), 'fake game')
[IO.File]::WriteAllText((Join-Path $gameRoot 'launcher/launcher-settings.json'), '{"rawVersion":"test"}')
$manifest = @{session=[Guid]::NewGuid().ToString();version='test';game_version='test';gui_diagnostics=@{experiment='baseline'};hashes=@{'binaries/ck3.exe'=(Get-FileHash (Join-Path $gameRoot 'binaries/ck3.exe')).Hash}}
[IO.File]::WriteAllBytes((Join-Path $paths.Target 'aac-manifest.json'), (ConvertTo-DevBytes $manifest))
[IO.File]::WriteAllText($paths.Descriptor, 'fixture descriptor')
[IO.File]::WriteAllText($paths.Config, '{"enabled_mods":["mod/alfreds-accessible-ck3.mod"]}')
$hashes = @{}
foreach ($relative in $script:ManagedFiles) { $hashes[$relative] = Get-HashOrNull (Join-Path $paths.Target $relative) }
$receipt = @{schema=1;owner=$script:DevId;user_dir=$paths.Root;game_root=$gameRoot;files=$hashes;descriptor_hash=(Get-HashOrNull $paths.Descriptor)}
[IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
$launchLog = Join-Path $root 'launches.txt'
$debugLog = Join-Path $userDir 'logs/debug.log'
$script:passed = 0
function Invoke-Case([string]$Name, [bool]$Success, [string[]]$Flags=@()) {
    $before = if (Test-Path $launchLog) { @(Get-Content $launchLog).Count } else { 0 }
    $ErrorActionPreference = 'Continue'
    $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $localTools 'dev-start.ps1') -GameRoot $gameRoot -UserDir $userDir @Flags 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if (($code -eq 0) -ne $Success) { throw "${Name}: salida inesperada $code $output" }
    $after = if (Test-Path $launchLog) { @(Get-Content $launchLog).Count } else { 0 }
    $expected = if ($Success) { 2 } else { 0 }
    if ($after - $before -ne $expected) { throw "${Name}: procesos inesperados" }
    if (-not $Success -and [IO.File]::ReadAllText($debugLog) -ne 'preservar') { throw "${Name}: truncó registros" }
    $script:passed++
    Write-Output "OK: $Name"
}
Invoke-Case 'arranca instalación existente sin instalar' $true
$first = Get-Content (Join-Path $userDir 'aac-dev-logs/current/session.json') -Raw | ConvertFrom-Json
[IO.File]::WriteAllText($debugLog, 'sesión antigua')
Invoke-Case 'segundo arranque limpia mensajes antiguos' $true
$second = Get-Content (Join-Path $userDir 'aac-dev-logs/current/session.json') -Raw | ConvertFrom-Json
if ($first.run_id -eq $second.run_id -or $first.session -ne $second.session -or (Get-Item $debugLog).Length -ne 0) { throw 'Identidad o limpieza incorrectas' }
foreach ($relative in $hashes.Keys) {
    if ((Get-HashOrNull (Join-Path $paths.Target $relative)) -ne $hashes[$relative]) { throw "Mod reescrito: $relative" }
}
[IO.File]::WriteAllText($debugLog, 'preservar')
Invoke-Case 'rechaza sonda distinta' $false @('-CharacterProbe')
Invoke-Case 'rechaza dos sondas' $false @('-CharacterProbe','-CollectionProbe')
[IO.File]::WriteAllText((Join-Path $root 'running'), 'yes')
Invoke-Case 'rechaza CK3 abierto' $false
[IO.File]::Delete((Join-Path $root 'running'))
[IO.File]::WriteAllText($paths.Config, '{"enabled_mods":[]}')
Invoke-Case 'rechaza mod desactivado' $false
[IO.File]::WriteAllText($paths.Config, '{"enabled_mods":["mod/alfreds-accessible-ck3.mod"]}')
[IO.File]::WriteAllText((Join-Path $gameRoot 'binaries/ck3.exe'), 'changed')
Invoke-Case 'rechaza juego modificado' $false
[IO.File]::WriteAllText((Join-Path $gameRoot 'binaries/ck3.exe'), 'fake game')
[IO.File]::WriteAllText((Join-Path $gameRoot 'launcher/launcher-settings.json'), '{"rawVersion":"changed"}')
Invoke-Case 'rechaza versión distinta' $false
[IO.File]::WriteAllText((Join-Path $gameRoot 'launcher/launcher-settings.json'), '{"rawVersion":"test"}')
$runtime = Join-Path $paths.Target 'aac-runtime/companion/main.py'
[IO.File]::WriteAllText($runtime, 'changed')
Invoke-Case 'rechaza archivo instalado modificado' $false
[IO.File]::Delete($runtime)
Invoke-Case 'rechaza archivo instalado ausente' $false
[IO.File]::WriteAllText($runtime, 'fixture')
[IO.File]::Delete($paths.Receipt)
Invoke-Case 'rechaza instalación ausente' $false
Write-Output "$script:passed pruebas aprobadas. Evidencia: $root"
