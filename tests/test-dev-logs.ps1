$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
. "$repo/tools/dev-common.ps1"
. "$repo/tools/dev-logs.ps1"
$testRoot = Join-Path $repo ('runtime/dev-log-tests/' + [Guid]::NewGuid().ToString())
$script:passed = 0
$script:gameRunning = $false
# Solo se simula el guard de procesos; las operaciones de archivos son reales,
# en un perfil desechable. No se cierra ni arranca un CK3 del usuario.
function Get-Process([string]$Name, [string]$ErrorAction) {
    if ($script:gameRunning) { return [pscustomobject]@{ Id=999; ProcessName='ck3'; HandleCount=1 } }
}
function Assert-True($Condition, [string]$Message) { if (-not $Condition) { throw $Message } }
function Assert-Throws([scriptblock]$Action) {
    $failed = $false
    try { & $Action | Out-Null } catch { $failed = $true }
    Assert-True $failed 'La operación debía rechazarse.'
}
function Test-Case([string]$Name, [scriptblock]$Action) {
    & $Action
    $script:passed++
    Write-Output "OK: $Name"
}
$profile = Join-Path $testRoot 'perfil con espacios y ñ'
Test-Case 'crear registros actuales en un perfil nuevo' {
    $logs = Reset-DevLogs $profile
    Assert-True (Test-Path -LiteralPath $logs.DebugLog -PathType Leaf) 'Falta debug.log.'
    Assert-True (Test-Path -LiteralPath (Join-Path $logs.AuditDir 'reader.jsonl')) 'Falta reader.jsonl.'
}
Test-Case 'reiniciar en cada arranque conservando partidas y diagnósticos ajenos' {
    $oldAudit = Join-Path $profile 'aac-dev-logs/old-session'
    [IO.Directory]::CreateDirectory($oldAudit) | Out-Null
    $preserved = @('save.ck3','pdx_settings.txt','dlc_load.json','logs/notes.log','aac-dev-logs/old-session/reader.jsonl')
    foreach ($relative in $preserved) { [IO.File]::WriteAllText((Join-Path $profile $relative), 'conservar') }
    for ($round=0; $round -lt 2; $round++) {
        foreach ($relative in @('logs/debug.log','logs/error.log','aac-dev-logs/current/reader.jsonl','aac-dev-logs/current/reader.stderr.txt','aac-dev-logs/current/session.json')) {
            [IO.File]::WriteAllText((Join-Path $profile $relative), 'sesion anterior')
        }
        $logs = Reset-DevLogs $profile
        foreach ($relative in @('logs/debug.log','logs/error.log','aac-dev-logs/current/reader.jsonl','aac-dev-logs/current/reader.stderr.txt','aac-dev-logs/current/session.json')) {
            Assert-True ((Get-Item -LiteralPath (Join-Path $profile $relative)).Length -eq 0) "No se vació $relative"
        }
    }
    foreach ($relative in $preserved) {
        Assert-True ([IO.File]::ReadAllText((Join-Path $profile $relative)) -ceq 'conservar') "Se modificó $relative"
    }
}
Test-Case 'CK3 abierto impide truncar cualquier registro' {
    $debugPath = Join-Path $profile 'logs/debug.log'
    [IO.File]::WriteAllText($debugPath, 'en uso')
    $script:gameRunning = $true
    try { Assert-Throws { Reset-DevLogs $profile } } finally { $script:gameRunning = $false }
    Assert-True ([IO.File]::ReadAllText($debugPath) -ceq 'en uso') 'Se truncó un log activo.'
}
Test-Case 'un escritor anterior bloqueado conserva los logs anteriores' {
    $debugPath = Join-Path $profile 'logs/debug.log'
    $readerPath = Join-Path $profile 'aac-dev-logs/current/reader.jsonl'
    [IO.File]::WriteAllText($debugPath, 'conservar debug')
    [IO.File]::WriteAllText($readerPath, 'conservar lector')
    $locked = [IO.File]::Open($readerPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try { Assert-Throws { Reset-DevLogs $profile } } finally { $locked.Dispose() }
    Assert-True ([IO.File]::ReadAllText($debugPath) -ceq 'conservar debug') 'Se truncó antes de comprobar bloqueos.'
    Assert-True ([IO.File]::ReadAllText($readerPath) -ceq 'conservar lector') 'Se modificó el archivo bloqueado.'
}
Test-Case 'rechazar un directorio con nombre de log antes de truncar' {
    $dirProfile = Join-Path $testRoot 'directorio-invalido'
    [IO.Directory]::CreateDirectory((Join-Path $dirProfile 'logs/error.log')) | Out-Null
    $debugPath = Join-Path $dirProfile 'logs/debug.log'
    [IO.File]::WriteAllText($debugPath, 'conservar')
    Assert-Throws { Reset-DevLogs $dirProfile }
    Assert-True ([IO.File]::ReadAllText($debugPath) -ceq 'conservar') 'Hubo cambios antes de validar rutas.'
}
Test-Case 'rechazar junctions de logs y de auditoría sin tocar su destino' {
    foreach ($relative in @('logs','aac-dev-logs/current')) {
        $junctionProfile = Join-Path $testRoot ([Guid]::NewGuid().ToString())
        $external = Join-Path $testRoot ([Guid]::NewGuid().ToString())
        $link = Join-Path $junctionProfile $relative
        [IO.Directory]::CreateDirectory((Split-Path $link -Parent)) | Out-Null
        [IO.Directory]::CreateDirectory($external) | Out-Null
        [IO.File]::WriteAllText((Join-Path $external 'debug.log'), 'conservar')
        New-Item -ItemType Junction -Path $link -Target $external | Out-Null
        Assert-Throws { Reset-DevLogs $junctionProfile }
        Assert-True ([IO.File]::ReadAllText((Join-Path $external 'debug.log')) -ceq 'conservar') 'Se siguió una junction.'
    }
}
Write-Output "Pruebas aprobadas: $script:passed. Evidencia: $testRoot"
