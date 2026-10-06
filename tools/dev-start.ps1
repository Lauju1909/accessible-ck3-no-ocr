param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
    [string]$UserDir,
    [switch]$CollectionProbe,
    [switch]$CharacterProbe
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dev-common.ps1"
. "$PSScriptRoot/dev-logs.ps1"
try {
    # Mismo perfil habitual que el lanzador de ficha ya confirmado.
    if (-not $UserDir) {
        $documentsProfile = Resolve-DevUserDir ''
        $knownProfile = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'OneDrive/Documentos/Paradox Interactive/Crusader Kings III'
        $knownReceipt = Join-Path $knownProfile 'mod/alfreds-accessible-ck3/.aac-dev-install.json'
        $UserDir = if (Test-Path -LiteralPath $knownReceipt -PathType Leaf) { $knownProfile } else { $documentsProfile }
    }
    # Una generación nueva por proceso impide reutilizar mensajes de sesiones anteriores.
    & "$PSScriptRoot/dev-install.ps1" -GameRoot $GameRoot -UserDir $UserDir -CollectionProbe:$CollectionProbe -CharacterProbe:$CharacterProbe
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { throw 'Falta el manifiesto de instalación.' }
    $manifestPath = Join-Path $paths.Target 'aac-manifest.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($CharacterProbe) {
        foreach ($file in $receipt.files.PSObject.Properties) {
            if ((Get-HashOrNull (Join-Path $paths.Target $file.Name)) -ne $file.Value) {
                throw "No coincide el archivo instalado de la sonda: $($file.Name)"
            }
        }
    }
    $python = (Get-Command python -ErrorAction Stop).Source
    $pythonw = Join-Path (Split-Path $python -Parent) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) { $pythonw = $python }
    $logs = Reset-DevLogs $paths.Root
    $auditDir = $logs.AuditDir
    Write-Output 'Iniciando el prototipo con tu perfil habitual. NVDA debe estar abierto.'
    if ($CharacterProbe) {
        Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $auditDir 'character-probe-manifest.json')
        Copy-Item -LiteralPath $paths.Receipt -Destination (Join-Path $auditDir 'character-probe-install.json')
        Write-Output 'Sonda Alt+D: entra en Nueva partida, cierra la bienvenida y espera el anuncio del contador cero. Pulsa y suelta Alt+D dos veces, esperando el anuncio entre ambas.'
        Write-Output 'La copia verificada no acredita la carga: el anuncio y los registros deben proceder de CK3.'
    } elseif ($CollectionProbe) {
        Write-Output 'Sonda activa: entra en Nueva partida con teclado. Tras cerrar la bienvenida, publicará las colecciones y cambiará una vez de escenario.'
    } else {
        Write-Output 'Arriba/Abajo recorre el menú. Intro sobre Nueva partida abre la pantalla; el inicio de campaña permanece protegido.'
        Write-Output 'Ficha: enfoca un personaje con las flechas. Alt+V lo selecciona y abre su ficha; Shift+V lo selecciona y lee su información. En destacados se lee su ficha de presentación; en geografía, la del gobernante del mapa. Arriba/Abajo lee campos; Re/Av Pág cambia de categoría; Escape vuelve.'
    }
    $game = Start-Process -FilePath "$GameRoot/binaries/ck3.exe" -ArgumentList @('-debug_mode', ('-userdir="'+$paths.Root.Replace('\','/')+'"'), '-gdpr-compliant') -WorkingDirectory "$GameRoot/binaries" -PassThru
    $arguments = @('-B', (Join-Path $paths.Target 'aac-runtime/companion/main.py'), '--log', $logs.DebugLog, '--manifest', (Join-Path $paths.Target 'aac-manifest.json'), '--pid', [string]$game.Id, '--audit', (Join-Path $auditDir 'reader.jsonl'))
    $quoted = ($arguments | ForEach-Object { '"'+$_+'"' }) -join ' '
    $reader = Start-Process -FilePath $pythonw -ArgumentList $quoted -WindowStyle Hidden -RedirectStandardError (Join-Path $auditDir 'reader.stderr.txt') -PassThru
    [IO.File]::WriteAllText((Join-Path $auditDir 'session.json'), (@{game_pid=$game.Id; reader_pid=$reader.Id; user_dir=$paths.Root; session=$manifest.session; character_probe=[bool]$CharacterProbe} | ConvertTo-Json))
    Write-Output "Diagnóstico: $auditDir"
} catch { Write-Error $_; exit 1 }
