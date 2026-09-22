param(
    [string]$GameRoot = 'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
    [string[]]$Commands = @('dump_data_types')
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$payload = Join-Path $projectRoot 'out/probe'
$profile = Join-Path $projectRoot 'runtime/probe'
$expected = '2D00FF3101EF70B566F2FCBAE292F09263199C80E9DC8F139B82D7D96F83DB86'
if ((Get-FileHash "$GameRoot/binaries/ck3.exe").Hash -ne $expected) { throw 'Versión no reconocida.' }
New-Item -ItemType Directory -Force "$payload/gui", "$profile/mod" | Out-Null
$source = [IO.File]::ReadAllText("$GameRoot/game/gui/frontend_main.gui")
$probe = "`n    # Sonda propia: un comando por actualización.`n"
for ($i = 0; $i -lt $Commands.Count; $i++) {
    if ($Commands[$i] -match '["''\r\n]') { throw 'Comando con comillas o saltos de línea.' }
    $start = if ($i -eq 0) { 'trigger_on_create = yes' } else { '' }
    $next = if ($i + 1 -lt $Commands.Count) { "next = aac_probe_$($i+1)" } else { '' }
    $probe += @"
    state = {
        name = aac_probe_$i
        $start
        $next
        duration = 2
        on_finish = "[ExecuteConsoleCommand('$($Commands[$i])')]"
    }

"@
}
$anchor = 'name = "mainmenu_panel_bottom"'
if (($source.Split([string[]]@($anchor), [StringSplitOptions]::None)).Count -ne 2) { throw 'Raíz no única.' }
[IO.File]::WriteAllText("$payload/gui/frontend_main.gui", $source.Replace($anchor, $anchor + $probe))
$descriptor = "version=`"0.0.1-probe`"`nname=`"Alfred's Accessible CK3 - sonda local`"`nsupported_version=`"1.19.0.6`"`ntags={ `"Utilities`" }`n"
[IO.File]::WriteAllText("$payload/descriptor.mod", $descriptor)
$descriptor += "path=`"$($payload.Replace('\','/'))`"`n"
[IO.File]::WriteAllText("$profile/mod/alfreds-accessible-ck3.mod", $descriptor)
@{ enabled_mods = @('mod/alfreds-accessible-ck3.mod'); disabled_dlcs = @() } | ConvertTo-Json | Set-Content -Encoding utf8 "$profile/dlc_load.json"
Write-Output "Sonda preparada: $payload. Perfil separado: $profile"
