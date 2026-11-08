param([string]$Good = 'b08323a', [string]$Bad = '8edc740', [double]$Umbral = 18, [int]$Wait = 95)
$ErrorActionPreference = 'Continue'
$U = 'C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III'
$game = 'D:\SteamLibrary\steamapps\common\Crusader Kings III'
$repo = 'D:\repos\ck3'
$S = Join-Path $env:TEMP 'aac-bisec'; New-Item -ItemType Directory -Force $S | Out-Null
$wt = "$S\wt"
function Stop-Ck3 { Get-Process ck3 -ErrorAction SilentlyContinue | Stop-Process -Force; $t = 0; while ((Get-Process ck3 -ErrorAction SilentlyContinue) -and $t -lt 30) { Start-Sleep 1; $t++ } }
function Medir([string]$commit) {
    Stop-Ck3
    git -C $wt checkout -q --detach $commit 2>&1 | Out-Null
    $ver = (Select-String -Path "$wt\tools\build_mod.py" -Pattern "^VERSION = '([^']+)'").Matches[0].Groups[1].Value
    $payload = "$repo\out\dev-builds\bis-$commit"
    if (Test-Path $payload) { Remove-Item $payload -Recurse -Force }
    $log = & python -B "$wt\tools\build_mod.py" --game $game --output $payload 2>&1
    if ($LASTEXITCODE -ne 0) { Write-Host ("{0} {1}: NO SE PUDO GENERAR: {2}" -f $commit, $ver, (($log | Select-Object -Last 2) -join ' | ')); return $null }
    $id = "aac-bis-$commit"
    $dir = "$U\mod\$id"
    if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
    Copy-Item $payload $dir -Recurse -Force
    $mb = (Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
    Set-Content "$U\mod\$id.mod" -Encoding UTF8 -Value ("version=`"$ver`"`nname=`"AAC $commit (medicion)`"`nsupported_version=`"1.20.1.2`"`ntags={ `"Utilities`" }`npath=`"" + $dir.Replace('\', '/') + "`"")
    Set-Content "$U\dlc_load.json" -Value ('{"enabled_mods":["mod/' + $id + '.mod"],"disabled_dlcs":[]}')
    $p = Start-Process -FilePath "$game\binaries\ck3.exe" -ArgumentList @(('-userdir="' + $U.Replace('\', '/') + '"'), '-gdpr-compliant') -WorkingDirectory "$game\binaries" -PassThru
    Start-Sleep $Wait
    $p.Refresh()
    if ($p.HasExited) { Write-Host ("{0} {1}: CK3 SE CERRO" -f $commit, $ver); Remove-Item $dir -Recurse -Force; Remove-Item "$U\mod\$id.mod" -Force; return $null }
    $peak = $p.PeakPagedMemorySize64 / 1GB
    Write-Host ("{0} {1,-22} {2,5:N0} MB  pico reservada {3,6:N2} GB  reservada {4,5:N2}  fisica {5,5:N2}" -f $commit, $ver, $mb, $peak, ($p.PagedMemorySize64 / 1GB), ($p.WorkingSet64 / 1GB))
    Stop-Ck3
    Remove-Item $dir -Recurse -Force; Remove-Item "$U\mod\$id.mod" -Force
    return $peak
}
if (-not (Test-Path $wt)) { git -C $repo worktree add -f --detach $wt $Bad 2>&1 | Out-Null }
$commits = @(git -C $repo rev-list --reverse --abbrev-commit "$Good^..$Bad" | ForEach-Object { $_.Trim() })
# Solo una confirmación por versión distinta: se prueban todos los commits de la lista
$lo = 0; $hi = $commits.Count - 1
"Rango: {0} commits, de {1} a {2}" -f $commits.Count, $commits[0], $commits[$hi]
$pg = Medir $commits[$lo]
if ($null -eq $pg) { "FIN (no se pudo medir el extremo bueno)"; return }
if ($pg -gt $Umbral) { "El extremo 'bueno' ya supera el umbral: la subida es anterior a $($commits[$lo])"; "FIN"; return }
$pb = Medir $commits[$hi]
if ($null -eq $pb -or $pb -le $Umbral) { "El extremo 'malo' no supera el umbral; no hay nada que bisecar"; "FIN"; return }
while ($hi - $lo -gt 1) {
    $mid = [int][Math]::Floor(($lo + $hi) / 2)
    $v = Medir $commits[$mid]
    if ($null -eq $v) { "No se pudo medir $($commits[$mid]); se prueba el siguiente"; $mid++; if ($mid -ge $hi) { break }; $v = Medir $commits[$mid]; if ($null -eq $v) { break } }
    if ($v -gt $Umbral) { $hi = $mid } else { $lo = $mid }
}
"CAUSANTE: primer commit con pico alto = $($commits[$hi]) (el anterior medido, $($commits[$lo]), esta por debajo)"
Stop-Ck3
Set-Content "$U\dlc_load.json" -Value '{"enabled_mods":["mod/alfreds-accessible-ck3.mod"],"disabled_dlcs":[]}'
git -C $repo worktree remove --force $wt 2>&1 | Out-Null
"FIN"
