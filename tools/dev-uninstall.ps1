param([string]$UserDir)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-RunningCk3) { throw 'Close CK3 before uninstalling. It will not be closed automatically.' }
    Uninstall-DevPayload -UserDir $UserDir
} catch { Exit-DevError $_ }
