param([string[]]$Names, [int]$Wait = 95)
$ErrorActionPreference = "Stop"
$Names = $Names -split ","
$U = 'C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III'
$game = 'D:\SteamLibrary\steamapps\common\Crusader Kings III'
$out = 'D:\repos\ck3\out'
function Stop-Ck3 { Get-Process ck3 -ErrorAction SilentlyContinue | Stop-Process -Force; $t = 0; while ((Get-Process ck3 -ErrorAction SilentlyContinue) -and $t -lt 30) { Start-Sleep 1; $t++ } }
foreach ($n in $Names) {
    Stop-Ck3
    $src = Join-Path $out $n
    $manifest = Get-Content (Join-Path $src 'aac-manifest.json') -Raw | ConvertFrom-Json
    $id = 'aac-probe-' + ($manifest.version -replace '[^0-9a-z]', '_')
    $dir = "$U\mod\$id"
    if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
    Copy-Item $src $dir -Recurse -Force
    $mb = (Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
    $path = $dir.Replace('\', '/')
    Set-Content "$U\mod\$id.mod" -Encoding UTF8 -Value "version=`"$($manifest.version)`"`nname=`"AAC $($manifest.version) (medicion)`"`nsupported_version=`"1.20.1.2`"`ntags={ `"Utilities`" }`npath=`"$path`""
    Set-Content "$U\dlc_load.json" -Value ('{"enabled_mods":["mod/' + $id + '.mod"],"disabled_dlcs":[]}')
    $p = Start-Process -FilePath "$game\binaries\ck3.exe" -ArgumentList @(('-userdir="' + $U.Replace('\', '/') + '"'), '-gdpr-compliant') -WorkingDirectory "$game\binaries" -PassThru
    Start-Sleep $Wait
    $p.Refresh()
    if ($p.HasExited) { "{0,-22} {1,6:N0} MB  CK3 SE CERRO (codigo {2})" -f $manifest.version, $mb, $p.ExitCode; continue }
    $enabled = (Select-String -Path "$U\logs\debug.log" -Pattern "$id\.mod\|Enabled" -Quiet)
    "{0,-22} {1,6:N0} MB  pico reservada {2,6:N2} GB, reservada {3,6:N2}, fisica {4,5:N2}, pico fisica {5,5:N2}  mod cargado={6}" -f $manifest.version, $mb, ($p.PeakPagedMemorySize64 / 1GB), ($p.PagedMemorySize64 / 1GB), ($p.WorkingSet64 / 1GB), ($p.PeakWorkingSet64 / 1GB), $enabled
}
Stop-Ck3
"FIN"
