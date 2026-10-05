param(
    [ValidateSet('Start','Check','Restore','StartDetails')][string]$Action = 'Start',
    [string]$UserDir,
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    # Consultar la API, pero preferir el perfil habitual documentado de este proyecto.
    $documentsProfile = Resolve-DevUserDir ''
    if (-not $UserDir) {
        $knownProfile = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'OneDrive/Documentos/Paradox Interactive/Crusader Kings III'
        $knownReceipt = Join-Path $knownProfile 'mod/alfreds-accessible-ck3/.aac-dev-install.json'
        $UserDir = if (Test-Path -LiteralPath $knownReceipt -PathType Leaf) { $knownProfile } else { $documentsProfile }
    }
    $paths = Get-DevPaths $UserDir
    Write-Output "Perfil de la prueba: $($paths.Root)"
    if ($Action -eq 'Check') {
        & python -B -X utf8 "$PSScriptRoot/check_character_probe.py" --user-dir $paths.Root
        exit $LASTEXITCODE
    }
    if (Get-Process ck3 -ErrorAction SilentlyContinue) { throw 'Cierra CK3 antes de arrancar o retirar la sonda.' }
    if (-not (Read-DevReceipt $paths)) { throw 'No hay una instalación propia en este perfil. Indica el perfil habitual con -UserDir; no se crea uno aislado.' }
    if ($Action -eq 'Start') {
        & "$PSScriptRoot/dev-start.ps1" -GameRoot $GameRoot -UserDir $paths.Root -CharacterProbe
    } elseif ($Action -eq 'StartDetails') {
        & "$PSScriptRoot/dev-start.ps1" -GameRoot $GameRoot -UserDir $paths.Root
    } else {
        & "$PSScriptRoot/dev-install.ps1" -GameRoot $GameRoot -UserDir $paths.Root
        Write-Output 'Restaurada la variante habitual sin la sonda Alt+D. Los registros de la prueba se conservan hasta el siguiente arranque.'
    }
} catch { Write-Error $_; exit 1 }
