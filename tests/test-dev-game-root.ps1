$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
. "$repo/tools/dev-common.ps1"
$default = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III'
$secondary = 'D:\SteamLibrary\steamapps\common\Crusader Kings III'
$custom = 'D:\otra carpeta\CK3'
$script:available = @()
$script:passed = 0

$steamLibrary = 'E:\Juegos\Steam\steamapps\common\Crusader Kings III'
$script:steam = @()
# 0.9.1: las bibliotecas que declara Steam se simulan; la prueba no lee el registro.
function Get-DevSteamGameRoots { return @($script:steam) }
# Simular los archivos presentes sin modificar ninguna biblioteca de Steam.
function Test-Path {
    param([string]$LiteralPath, [string]$PathType)
    if ($PathType -ne 'Leaf') { throw 'La detección debe comprobar archivos.' }
    return $LiteralPath.Replace('/', '\') -in $script:available
}
function Game-Files([string]$Root) {
    # Combine no exige que la unidad exista (E: simula una biblioteca externa).
    [IO.Path]::Combine($Root, 'binaries\ck3.exe')
    [IO.Path]::Combine($Root, 'launcher\launcher-settings.json')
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
    $expectedPaths = if ($Explicit) { @($Explicit) } else { @($script:steam) + @($default, $secondary) }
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
$script:steam = @($steamLibrary)
$script:available = @(Game-Files $steamLibrary)
Assert-Root 'biblioteca de Steam fuera de las rutas fijas' $steamLibrary
$script:available = @(Game-Files $default) + @(Game-Files $steamLibrary)
Assert-Root 'Steam tiene prioridad sobre las rutas fijas' $steamLibrary
$script:available = @(Game-Files $default)
Assert-Root 'Steam sin el juego deja las rutas fijas' $default
$script:steam = @($default, $steamLibrary)
$script:available = @(Game-Files $steamLibrary)
Assert-Root 'ruta fija repetida por Steam' $steamLibrary
$script:available = @()
Assert-Missing
$script:steam = @()
$vdf = @'
"libraryfolders"
{
	"0"
	{
		"path"		"C:\\Program Files (x86)\\Steam"
		"label"		""
	}
	"1"
	{
		"path"		"E:\\Juegos\\Steam"
	}
}
'@
$parsed = @(ConvertFrom-DevSteamLibraryFolders $vdf)
if (($parsed -join '|') -ne 'C:\Program Files (x86)\Steam|E:\Juegos\Steam') { throw "libraryfolders.vdf mal leído: $($parsed -join '|')" }
$script:passed++
Write-Output 'OK: libraryfolders.vdf'
Remove-Item Function:\Test-Path
Write-Output "$script:passed pruebas aprobadas."
