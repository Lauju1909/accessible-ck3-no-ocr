param([Parameter(Mandatory=$true)][string]$Payload, [Parameter(Mandatory=$true)][string]$PreviousPayload)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
. "$repo/tools/dev-common.ps1"
if (@($script:ManagedFiles | Group-Object | Where-Object Count -gt 1).Count) { throw 'Inventario duplicado.' }
$game = Resolve-DevGameRoot ''
$taskProfile = Join-Path $repo ('runtime/domicile-install-tests/' + [Guid]::NewGuid().ToString())
Install-DevPayload -Payload $PreviousPayload -Repo $repo -UserDir $taskProfile -GameRoot $game | Out-Null
$taskPaths = Get-DevPaths $taskProfile
$previous = Read-DevReceipt $taskPaths
if (-not $previous) { throw 'No reconoció el inventario anterior.' }
Install-DevPayload -Payload $Payload -Repo $repo -UserDir $taskProfile -GameRoot $game | Out-Null
$target = Join-Path $taskPaths.Target 'gui/window_domicile.gui'
if (-not ([IO.File]::ReadAllText($target).Contains('name = aac_domicile_sheet'))) { throw 'No instaló la hoja de mansión.' }
if ((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath (Join-Path $Payload 'gui/window_domicile.gui')).Hash) { throw 'Contenido instalado distinto del payload.' }
$null = Read-DevReceipt $taskPaths
Uninstall-DevPayload $taskProfile | Out-Null
if (Test-Path -LiteralPath $target) { throw 'No retiró la ventana de mansión.' }
Write-Output 'OK: actualización real de 0.5.9 a 0.5.10, hashes y reversión en perfil aislado.'