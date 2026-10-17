$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
. "$repo/tools/dev-common.ps1"
$default = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III'
$secondary = 'D:\SteamLibrary\steamapps\common\Crusader Kings III'
$custom = 'D:\otra carpeta\CK3'
$script:available = @()
$script:passed = 0

# Simular los archivos presentes sin modificar ninguna biblioteca de Steam.
function Test-Path {
    param([string]$LiteralPath, [string]$PathType)
    if ($PathType -ne 'Leaf') { throw 'La detección debe comprobar archivos.' }
    return $LiteralPath.Replace('/', '\') -in $script:available
}
function Game-Files([string]$Root) {
    Join-Path $Root 'binaries\ck3.exe'
    Join-Path $Root 'launcher\launcher-settings.json'
}
function Assert-Root([string]$Name, [string]$Expected, [string]$Explicit = '') {
    $actual = Resolve-DevGameRoot $Explicit
    if ($actual -ne $Expected) { throw "${Name}: se eligió $actual en lugar de $Expected" }
    $script:passed++
    Write-Output "OK: $Name"
}
function Assert-Missing([string]$Explicit = '') {
    $message = ''
    try { $null = Resolve-DevGameRoot $Explicit } catch { $message = $_.Exception.Message }
    if (-not $message.Contains('-GameRoot')) { throw 'Falta el diagnóstico de ubicación.' }
    $expectedPaths = if ($Explicit) { @($Explicit) } else { @($default, $secondary) }
    foreach ($path in $expectedPaths) {
        if (-not $message.Contains($path)) { throw "No muestra la ruta comprobada: $path" }
    }
    $script:passed++
    Write-Output 'OK: ruta ausente con diagnóstico'
}

$script:available = @(Game-Files $default)
Assert-Root 'solo C' $default
$script:available = @(Game-Files $secondary)
Assert-Root 'solo D' $secondary
$script:available = @(Game-Files $default) + @(Game-Files $secondary)
Assert-Root 'C tiene prioridad si existen ambas' $default
$script:available = @((Join-Path $default 'binaries\ck3.exe')) + @(Game-Files $secondary)
Assert-Root 'C incompleta permite buscar en D' $secondary
$script:available = @(Game-Files $default) + @(Game-Files $secondary) + @(Game-Files $custom)
Assert-Root 'ruta explícita con espacios tiene prioridad' $custom $custom
Assert-Missing 'D:\ruta inexistente'
$script:available = @()
Assert-Missing
Remove-Item Function:\Test-Path
Write-Output "$script:passed pruebas aprobadas."
