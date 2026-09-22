param([string]$UserDir)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-Process ck3 -ErrorAction SilentlyContinue) { throw 'Cierra CK3 antes de desinstalar. No se cerrará automáticamente.' }
    Uninstall-DevPayload -UserDir $UserDir
} catch { Write-Error $_; exit 1 }
