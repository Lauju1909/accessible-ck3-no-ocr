param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
    [string]$UserDir
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
try {
    if (Get-Process ck3 -ErrorAction SilentlyContinue) { throw 'Cierra CK3 antes de instalar o actualizar. No se cerrará automáticamente.' }
    $repo = Split-Path $PSScriptRoot -Parent
    $payload = Join-Path $repo ('out/dev-builds/' + [Guid]::NewGuid().ToString())
    $python = (Get-Command python -ErrorAction Stop).Source
    & $python -B "$PSScriptRoot/build_mod.py" --game $GameRoot --output $payload
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el mod; no se ha instalado nada.' }
    Install-DevPayload -Payload $payload -Repo $repo -UserDir $UserDir -GameRoot $GameRoot
    Write-Output 'Para arrancar con la compañera del lector: dev_start.bat.'
    Write-Output 'Flechas para leer. Intro sobre Cerrar y Escape siguen en investigación; esta versión registra qué control recibe la acción.'
} catch { Write-Error $_; exit 1 }

Write-Output '0.1.6: cesión de Intro/Escape mediante enabled; Alt+C separado. Cierre pendiente de validación en CK3. Diagnóstico en reader.jsonl.'
