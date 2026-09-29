param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
    [string]$UserDir,
    [switch]$CollectionProbe
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
. "$PSScriptRoot/dev-logs.ps1"
try {
    # Una generación nueva por proceso impide reutilizar mensajes de sesiones anteriores.
    & "$PSScriptRoot/dev-install.ps1" -GameRoot $GameRoot -UserDir $UserDir -CollectionProbe:$CollectionProbe
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { throw 'Falta el manifiesto de instalación.' }
    $python = (Get-Command python -ErrorAction Stop).Source
    $pythonw = Join-Path (Split-Path $python -Parent) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) { $pythonw = $python }
    $logs = Reset-DevLogs $paths.Root
    $auditDir = $logs.AuditDir
    Write-Output 'Iniciando el prototipo con tu perfil habitual. NVDA debe estar abierto.'
    if ($CollectionProbe) {
        Write-Output 'Sonda activa: entra en Nueva partida con teclado. Tras cerrar la bienvenida, publicará las colecciones y cambiará una vez de escenario.'
    } else {
        Write-Output 'Arriba/Abajo recorre el menú. Intro sobre Nueva partida abre la pantalla; el inicio de campaña permanece protegido.'
    }
    $game = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList @('-debug_mode', ('-userdir="'+$paths.Root.Replace('\','/')+'"'), '-gdpr-compliant') -WorkingDirectory "$GameRoot/binaries" -PassThru
    $arguments = @('-B', (Join-Path $paths.Target 'aac-runtime/companion/main.py'), '--log', $logs.DebugLog, '--manifest', (Join-Path $paths.Target 'aac-manifest.json'), '--pid', [string]$game.Id, '--audit', (Join-Path $auditDir 'reader.jsonl'))
    $quoted = ($arguments | ForEach-Object { '"'+$_+'"' }) -join ' '
    $reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WindowStyle Hidden -RedirectStandardError (Join-Path $auditDir 'reader.stderr.txt') -PassThru
    [IO.File]::WriteAllText((Join-Path $auditDir 'session.json'), (@{game_pid=$game.Id; reader_pid=$reader.Id; user_dir=$paths.Root} | ConvertTo-Json))
    Write-Output "Diagnóstico: $auditDir"
} catch { Write-Error $_; exit 1 }
