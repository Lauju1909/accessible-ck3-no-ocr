﻿param([string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
if (Get-Process ck3 -ErrorAction SilentlyContinue) {
    throw 'Cierra Crusader Kings III antes de iniciar el perfil de pruebas. No se cerrará tu juego automáticamente.'
}
$pythonPath = (Get-Command python -ErrorAction Stop).Source
$session = [Guid]::NewGuid().ToString()
$payload = Join-Path $projectRoot "out/sessions/$session"
$profile = Join-Path $projectRoot "runtime/sessions/$session"
& $pythonPath "$PSScriptRoot/build_mod.py" --game $GameRoot --output $payload --session $session
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar el mod para esta versión.' }
New-Item -ItemType Directory -Force "$profile/mod" | Out-Null
$descriptor = [IO.File]::ReadAllText("$payload/descriptor.mod")
$descriptor += "path=`"$($payload.Replace('\','/'))`"`n"
[IO.File]::WriteAllText("$profile/mod/alfreds-accessible-ck3.mod", $descriptor)
@{enabled_mods=@('mod/alfreds-accessible-ck3.mod'); disabled_dlcs=@()} | ConvertTo-Json | Set-Content -Encoding utf8 "$profile/dlc_load.json"
$settings = '"System"={ "language"={ version=0 value="l_spanish" } }'
[IO.File]::WriteAllText("$profile/pdx_settings.txt", $settings)
Write-Output 'Alfred''s Accessible CK3: prototipo de navegación; recorrido interno comprobado.'
Write-Output 'Continuar se anunciará automáticamente al aparecer el menú.'
Write-Output 'Arriba y abajo recorren opciones. Intro abre Nueva partida si es la opción seleccionada.'
Write-Output 'Perfil separado sin tus partidas. Bienvenida: flechas para leer; se investigan Intro sobre Cerrar y Escape. El retorno todavía no está comprobado por teclado.'
$ck3 = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList @('-debug_mode', ('-userdir="' + $profile.Replace('\','/') + '"'), '-gdpr-compliant') -WorkingDirectory "$GameRoot/binaries" -PassThru
$pythonw = Join-Path (Split-Path $pythonPath -Parent) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonw)) { $pythonw = $pythonPath }
$arguments = @("$projectRoot/companion/main.py", '--log', "$profile/logs/debug.log", '--manifest', "$payload/aac-manifest.json", '--pid', [string]$ck3.Id, '--audit', "$profile/reader.jsonl")
$quoted = ($arguments | ForEach-Object { '"' + $_ + '"' }) -join ' '
$reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardError "$profile/reader.stderr.txt" -PassThru
@{session=$session; game_pid=$ck3.Id; reader_pid=$reader.Id; profile=$profile; payload=$payload} | ConvertTo-Json | Set-Content -Encoding utf8 "$profile/session.json"
Write-Output "Registro de esta prueba: $profile/reader.jsonl"

Write-Output '0.1.6: cesión de Intro/Escape mediante enabled; Alt+C separado. Cierre pendiente de validación en CK3. Diagnóstico en reader.jsonl.'
