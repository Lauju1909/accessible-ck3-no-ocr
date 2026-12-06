$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
. "$repo/tools/dev-common.ps1"
$testRoot = Join-Path $repo ('runtime/dev-install-tests/' + [Guid]::NewGuid().ToString())
$payload = Join-Path $testRoot 'payload'
$probePayload = Join-Path $testRoot 'collection-probe-payload'
$characterPayload = Join-Path $testRoot 'character-probe-payload'
$game = Resolve-DevGameRoot ''
& python -B "$repo/tools/build_mod.py" --output $payload --game $game
if ($LASTEXITCODE -ne 0) { throw 'No se generó el payload de prueba.' }
& python -B "$repo/tools/build_mod.py" --output $probePayload --game $game --collection-probe
if ($LASTEXITCODE -ne 0) { throw 'No se generó el payload instalable de la sonda.' }
& python -B "$repo/tools/build_mod.py" --output $characterPayload --game $game --character-probe
if ($LASTEXITCODE -ne 0) { throw 'No se generó la sonda Alt+D.' }
$script:passed = 0
function Assert-True($Condition, [string]$Message) { if (-not $Condition) { throw $Message } }
function Assert-Throws([scriptblock]$Action, [string]$Message) {
    $failed = $false
    try { & $Action | Out-Null } catch { $failed = $true }
    Assert-True $failed $Message
}
function Test-Case([string]$Name, [scriptblock]$Action) {
    & $Action
    $script:passed++
    Write-Output "OK: $Name"
}
function Install-Test([string]$Dir) { Install-DevPayload -Payload $payload -Repo $repo -UserDir $Dir -GameRoot $game | Out-Null }

Test-Case 'instalar, actualizar y desinstalar restaura bytes y conserva archivos ajenos' {
    $dir = Join-Path $testRoot 'perfil con espacios y ñ'
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    $config = Join-Path $dir 'dlc_load.json'
    $original = '{ "enabled_mods": ["mod/otro.mod"], "disabled_dlcs": ["dlc_prueba"], "extra": 7 }'
    [IO.File]::WriteAllText($config, $original)
    [IO.File]::WriteAllText((Join-Path $dir 'partida.ck3'), 'partida ajena')
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $current = Read-DevConfig $config
    Assert-True (@($current.enabled_mods).Count -eq 2) 'No activado correctamente.'
    Assert-True ($current.extra -eq 7) 'Se perdió un campo ajeno.'
    [IO.File]::WriteAllText((Join-Path $paths.Target 'nota-ajena.txt'), 'conservar')
    Install-Test $dir
    $current = Read-DevConfig $config
    Assert-True (@($current.enabled_mods).Count -eq 2) 'Reinstalar duplicó la entrada.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($config) -ceq $original) 'No se restauraron los bytes originales.'
    Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target 'nota-ajena.txt')) 'Se borró un archivo ajeno.'
    Assert-True (Test-Path -LiteralPath (Join-Path $dir 'partida.ck3')) 'Se borró una partida.'
    Assert-True (-not (Test-Path -LiteralPath $paths.Descriptor)) 'Quedó el descriptor instalado.'
    Uninstall-DevPayload $dir | Out-Null
}
# 0.10.0: las ventanas de la diarquía, el planificador y el ejército ya estaban en el inventario de 0.3.8 (el contrato de
# eventos las incluye desde 0.2.3); los casos que simulan inventarios antiguos no las quitan.
Test-Case 'actualizar la sonda 0.3.8 retira gui/aac.shortcuts sin tocar la configuración' {
    $dir = Join-Path $testRoot 'sonda-atajos'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $retired = Join-Path $paths.Target 'gui/aac.shortcuts'
    [IO.File]::WriteAllText($retired, "shortcutbindings = {`n}`n")
    $receipt = Read-DevReceipt $paths
    # La sonda era anterior a las ventanas de 0.3.9, 0.4.2, 0.4.3 y 0.4.4.
    foreach ($relative in @(@($script:ProposalFiles + $script:WarChoiceFiles + $script:EducationFocusFiles + $script:StationFiles + $script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    $receipt.files | Add-Member -NotePropertyName 'gui/aac.shortcuts' -NotePropertyValue (Get-FileHash -LiteralPath $retired).Hash
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $configBefore = Get-HashOrNull $paths.Config
    Install-Test $dir
    Assert-True (-not (Test-Path -LiteralPath $retired)) 'No retiró el catálogo de atajos de la sonda.'
    Assert-True ($null -eq (Read-DevReceipt $paths).files.PSObject.Properties['gui/aac.shortcuts']) 'El inventario conserva el archivo retirado.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $configBefore) 'Modificó la activación existente.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar 0.3.8 añade las propuestas y las memorias' {
    $dir = Join-Path $testRoot 'desde-0.3.8'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:ProposalFiles + $script:WarChoiceFiles + $script:EducationFocusFiles + $script:StationFiles + $script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:ProposalFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
        Assert-True ($null -ne (Read-DevReceipt $paths).files.PSObject.Properties[$relative]) "El inventario no tiene $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar 0.4.1 añade llamar a la guerra e intervenir' {
    $dir = Join-Path $testRoot 'desde-0.4.1'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:WarChoiceFiles + $script:EducationFocusFiles + $script:StationFiles + $script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:WarChoiceFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
        Assert-True ($null -ne (Read-DevReceipt $paths).files.PSObject.Properties[$relative]) "El inventario no tiene $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar 0.4.2 añade el enfoque de educación' {
    $dir = Join-Path $testRoot 'desde-0.4.2'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:EducationFocusFiles + $script:StationFiles + $script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:EducationFocusFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
        Assert-True ($null -ne (Read-DevReceipt $paths).files.PSObject.Properties[$relative]) "El inventario no tiene $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar 0.4.3 añade la sonda de acantonamiento' {
    $dir = Join-Path $testRoot 'desde-0.4.3'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:StationFiles + $script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:StationFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
        Assert-True ($null -ne (Read-DevReceipt $paths).files.PSObject.Properties[$relative]) "El inventario no tiene $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar la sonda 0.4.4 añade la vista de tipos de hombres de armas' {
    $dir = Join-Path $testRoot 'desde-sonda-0.4.4'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:MaaTypeFiles + $script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:MaaTypeFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar la vista de tipos 0.4.4 añade levas y detalle de mercenarios' {
    $dir = Join-Path $testRoot 'desde-tipos-0.4.4'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:LevyFiles + $script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:LevyFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar las levas 0.4.4 añade los ejércitos automáticos' {
    $dir = Join-Path $testRoot 'desde-levas-0.4.4'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:AutomationFiles + $script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar los ejércitos automáticos 0.5 añade la lista de muertes' {
    $dir = Join-Path $testRoot 'desde-automaticos-0.5'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:KillListFiles + $script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar la lista de muertes 0.5.6 añade la lista de miembros de casa' {
    $dir = Join-Path $testRoot 'desde-lista-de-muertes-0.5.6'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:DynastyHouseFiles + $script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar la lista de miembros 0.5.7 añade la aspiración y la historia de relaciones' {
    $dir = Join-Path $testRoot 'desde-miembros-0.5.7'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:HouseDetailFiles + $script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $paths.Target)) 'Quedaron archivos gestionados.'
}
Test-Case 'actualizar 0.5.8 añade transferencia y pacto sin perder elecciones' {
    $dir = Join-Path $testRoot 'desde-0.5.8'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:VassalFiles + $script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @($script:VassalFiles + 'gui/window_title_election.gui')) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'perfil nuevo vuelve a estar sin dlc_load.json' {
    $dir = Join-Path $testRoot 'nuevo'
    Install-Test $dir
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $dir 'dlc_load.json'))) 'No retiró la configuración que creó.'
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $dir 'mod/alfreds-accessible-ck3'))) 'Quedaron archivos gestionados.'
}
Test-Case 'cambios de mods posteriores sobreviven a actualización y desinstalación' {
    $dir = Join-Path $testRoot 'edicion-config'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $config = Read-DevConfig $paths.Config
    $config.enabled_mods += 'mod/nuevo-del-jugador.mod'
    $config.disabled_dlcs = @('conservar')
    [IO.File]::WriteAllBytes($paths.Config, (ConvertTo-DevBytes $config))
    Install-Test $dir
    Uninstall-DevPayload $dir | Out-Null
    $config = Read-DevConfig $paths.Config
    Assert-True (@($config.enabled_mods).Count -eq 1 -and $config.enabled_mods[0] -eq 'mod/nuevo-del-jugador.mod') 'Se perdió el mod posterior.'
    Assert-True ($config.disabled_dlcs[0] -eq 'conservar') 'Se perdió la configuración posterior.'
}
Test-Case 'archivos gestionados editados detienen actualización y desinstalación' {
    $dir = Join-Path $testRoot 'editado'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $file = Join-Path $paths.Target 'gui/frontend_main.gui'
    $before = [IO.File]::ReadAllBytes($file)
    [IO.File]::AppendAllText($file, '# cambio local')
    $configHash = Get-HashOrNull $paths.Config
    Assert-Throws { Install-Test $dir } 'Sobrescribió un archivo modificado.'
    Assert-Throws { Uninstall-DevPayload $dir } 'Borró un archivo modificado.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $configHash) 'Modificó configuración al rechazar.'
    [IO.File]::WriteAllBytes($file,$before)
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'destino ajeno y JSON inválido fallan antes de copiar' {
    $dir = Join-Path $testRoot 'ajeno'
    $paths = Get-DevPaths $dir
    [IO.Directory]::CreateDirectory($paths.Target) | Out-Null
    [IO.File]::WriteAllText((Join-Path $paths.Target 'ajeno.txt'), 'no tocar')
    Assert-Throws { Install-Test $dir } 'Sobrescribió un destino ajeno.'
    Assert-True (-not (Test-Path -LiteralPath $paths.Config)) 'Creó configuración al rechazar.'
    $dir = Join-Path $testRoot 'json-invalido'
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    [IO.File]::WriteAllText((Join-Path $dir 'dlc_load.json'), '{ error')
    Assert-Throws { Install-Test $dir } 'Aceptó JSON inválido.'
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $dir 'mod'))) 'Copió archivos antes de validar JSON.'
}
Test-Case 'un inventario alterado no permite salir del destino' {
    $dir = Join-Path $testRoot 'manifiesto-alterado'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $original = [IO.File]::ReadAllBytes($paths.Receipt)
    $receipt = Get-Content -LiteralPath $paths.Receipt -Raw | ConvertFrom-Json
    $receipt.files | Add-Member -NotePropertyName '../../ajeno.txt' -NotePropertyValue 'BAD'
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Assert-Throws { Uninstall-DevPayload $dir } 'Aceptó un inventario con escape de ruta.'
    [IO.File]::WriteAllBytes($paths.Receipt,$original)
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'revierte archivos ya escritos si falla una escritura posterior' {
    $dir = Join-Path $testRoot 'rollback'
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    $blocked = Join-Path $dir 'solo-lectura.txt'
    $created = Join-Path $dir 'nuevo.txt'
    [IO.File]::WriteAllText($blocked, 'original')
    (Get-Item -LiteralPath $blocked).IsReadOnly = $true
    try {
        $changes = [ordered]@{}
        $changes[$created] = [Text.Encoding]::UTF8.GetBytes('nuevo')
        $changes[$blocked] = [Text.Encoding]::UTF8.GetBytes('cambio')
        Assert-Throws { Invoke-DevTransaction $changes } 'No comunicó el fallo de escritura.'
        Assert-True (-not (Test-Path -LiteralPath $created)) 'No revirtió el archivo recién creado.'
        Assert-True ([IO.File]::ReadAllText($blocked) -ceq 'original') 'Alteró el archivo original.'
    } finally { (Get-Item -LiteralPath $blocked).IsReadOnly = $false }
}
Test-Case 'rechaza junctions sin tocar su destino' {
    $outside = Join-Path $testRoot 'destino-enlace'
    $linked = Join-Path $testRoot 'perfil-enlazado'
    [IO.Directory]::CreateDirectory($outside) | Out-Null
    New-Item -ItemType Junction -Path $linked -Target $outside | Out-Null
    Assert-Throws { Install-Test $linked } 'Aceptó un destino redirigido mediante junction.'
    Assert-True (-not @(Get-ChildItem -LiteralPath $outside -Force).Count) 'Escribió a través de un enlace.'
}
function Remove-TestGeography($Paths, $Receipt) {
    # 0.10.0: EventFiles repite las ventanas que ya daba el contrato de eventos (diarquía, ejército…).
    foreach ($relative in @(@($script:EventFiles) + @('gui/multiplayer_lobby.gui','gui/multiplayer_types.gui','gui/hud.gui') | Select-Object -Unique)) {
        $Receipt.files.PSObject.Properties.Remove($relative)
        Remove-Item -LiteralPath (Join-Path $Paths.Target $relative)
    }
}
function Convert-TestToLegacy([string]$Dir) {
    $paths = Get-DevPaths $Dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/gui_diagnostics.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py')
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/keyboard_trace.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/keyboard_trace.py')
    $receipt.files.PSObject.Properties.Remove('gui/frontend_bookmarks.gui')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
}
Test-Case 'actualizar inventario 0.1.1 conserva configuración y añade protección de Empezar' {
    $dir = Join-Path $testRoot 'legacy-update'
    Install-Test $dir
    Convert-TestToLegacy $dir
    $paths = Get-DevPaths $dir
    $configBefore = Get-HashOrNull $paths.Config
    Install-Test $dir
    $receipt = Read-DevReceipt $paths
    Assert-True ($null -ne $receipt.files.PSObject.Properties['gui/frontend_bookmarks.gui']) 'No migró el inventario.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $configBefore) 'Modificó la activación existente.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui'))) 'No retiró el archivo añadido.'
}
Test-Case 'un archivo nuevo ajeno bloquea la migración y sobrevive a retirar el inventario antiguo' {
    $dir = Join-Path $testRoot 'legacy-owned-conflict'
    Install-Test $dir
    Convert-TestToLegacy $dir
    $paths = Get-DevPaths $dir
    $foreign = Join-Path $paths.Target 'gui/frontend_bookmarks.gui'
    [IO.File]::WriteAllText($foreign,'contenido ajeno')
    Assert-Throws { Install-Test $dir } 'Sobrescribió un archivo ajeno al inventario antiguo.'
    Assert-True ([IO.File]::ReadAllText($foreign) -ceq 'contenido ajeno') 'Alteró el archivo ajeno.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -ceq 'contenido ajeno') 'Retiró un archivo que no pertenecía al inventario.'
}
Test-Case 'actualizar desde 0.1.3 añade el diagnóstico y conserva la activación' {
    $dir = Join-Path $testRoot 'keyboard-upgrade'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/gui_diagnostics.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py')
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/keyboard_trace.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/keyboard_trace.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $before = Get-HashOrNull $paths.Config
    Install-Test $dir
    Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/keyboard_trace.py')) 'Falta el diagnóstico.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $before) 'Cambió la activación.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'diagnóstico ajeno impide migración y se conserva al desinstalar' {
    $dir = Join-Path $testRoot 'keyboard-foreign'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/gui_diagnostics.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py')
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/keyboard_trace.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $foreign = Join-Path $paths.Target 'aac-runtime/companion/keyboard_trace.py'
    [IO.File]::WriteAllText($foreign, 'archivo ajeno')
    Assert-Throws { Install-Test $dir } 'Sobrescribió el diagnóstico ajeno.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -eq 'archivo ajeno') 'Eliminó archivo ajeno.'
}
Test-Case 'actualizar desde 0.1.4 añade diagnóstico GUI sin cambiar activación' {
    $dir = Join-Path $testRoot 'gui-upgrade'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/gui_diagnostics.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $before = Get-HashOrNull $paths.Config
    Install-Test $dir
    Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py')) 'Falta receptor AACD1.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $before) 'Cambió la activación.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'receptor GUI ajeno bloquea migración y se conserva al retirar 0.1.4' {
    $dir = Join-Path $testRoot 'gui-foreign'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/gui_diagnostics.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $foreign = Join-Path $paths.Target 'aac-runtime/companion/gui_diagnostics.py'
    [IO.File]::WriteAllText($foreign, 'archivo ajeno')
    Assert-Throws { Install-Test $dir } 'Sobrescribió receptor ajeno.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -eq 'archivo ajeno') 'Eliminó receptor ajeno.'
}
Test-Case 'rechaza variante de investigación antes de crear un destino' {
    $dir = Join-Path $testRoot 'variant-refused'
    $manifestPath = Join-Path $payload 'aac-manifest.json'
    $before = [IO.File]::ReadAllBytes($manifestPath)
    try {
        $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $manifest.gui_diagnostics.experiment = 'root-escape'
        [IO.File]::WriteAllBytes($manifestPath, (ConvertTo-DevBytes $manifest))
        Assert-Throws { Install-Test $dir } 'Permitió instalar una variante.'
        Assert-True (-not (Test-Path -LiteralPath $dir)) 'Creó el destino rechazado.'
    } finally { [IO.File]::WriteAllBytes($manifestPath, $before) }
}
Test-Case 'instala la sonda de colecciones y permite volver a la variante normal' {
    $dir = Join-Path $testRoot 'collection-probe-install'
    Install-DevPayload -Payload $probePayload -Repo $repo -UserDir $dir -GameRoot $game | Out-Null
    $paths = Get-DevPaths $dir
    $manifest = Get-Content -LiteralPath (Join-Path $paths.Target 'aac-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Assert-True ($manifest.version -eq '0.1.6-collections-probe.4') 'La instalación no identifica la variante de sonda.'
    Assert-True ($manifest.collection_probe.enabled -eq $true) 'La sonda no figura activa en el manifiesto instalado.'
    Assert-True ($manifest.collection_probe.starts_campaign -eq $false) 'La sonda permite iniciar campaña según su contrato.'
    Assert-True (Select-String -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui') -Pattern 'AAC_COLLECTION1' -Quiet) 'La GUI instalada no contiene el protocolo de la sonda.'
    Install-Test $dir
    $manifest = Get-Content -LiteralPath (Join-Path $paths.Target 'aac-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Assert-True ($manifest.collection_probe.enabled -eq $false) 'La actualización normal conservó la sonda activa.'
    Assert-True (-not (Select-String -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui') -Pattern 'AAC_COLLECTION1' -Quiet)) 'La actualización normal conservó instrumentación de la sonda.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'rechaza un contrato de sonda alterado antes de instalar' {
    $dir = Join-Path $testRoot 'collection-probe-tampered'
    $manifestPath = Join-Path $probePayload 'aac-manifest.json'
    $before = [IO.File]::ReadAllBytes($manifestPath)
    try {
        $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $manifest.collection_probe.starts_campaign = $true
        [IO.File]::WriteAllBytes($manifestPath, (ConvertTo-DevBytes $manifest))
        Assert-Throws { Install-DevPayload -Payload $probePayload -Repo $repo -UserDir $dir -GameRoot $game } 'Instaló una sonda cuyo contrato permite campaña.'
        Assert-True (-not (Test-Path -LiteralPath $dir)) 'Creó el destino para una sonda rechazada.'
    } finally { [IO.File]::WriteAllBytes($manifestPath, $before) }
}
Test-Case 'migrar desde 0.1.6 añade el modelo de colecciones y conserva la configuración' {
    $dir = Join-Path $testRoot 'migration-collections'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $before = [IO.File]::ReadAllText($paths.Config)
    $receipt = Get-Content -LiteralPath $paths.Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/collection_model.py')
    Remove-Item -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/collection_model.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target 'aac-runtime/companion/collection_model.py')) 'Falta el modelo.'
    Assert-True ([IO.File]::ReadAllText($paths.Config) -ceq $before) 'Cambió la configuración al migrar.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'modelo de colecciones ajeno bloquea migración y se conserva' {
    $dir = Join-Path $testRoot 'foreign-collections'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Get-Content -LiteralPath $paths.Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    Remove-TestGeography $paths $receipt
    $receipt.files.PSObject.Properties.Remove('aac-runtime/companion/collection_model.py')
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $foreign = Join-Path $paths.Target 'aac-runtime/companion/collection_model.py'
    [IO.File]::WriteAllText($foreign, 'archivo ajeno')
    Assert-Throws { Install-Test $dir } 'Sobrescribió un modelo ajeno.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -eq 'archivo ajeno') 'Eliminó el modelo ajeno.'
}
Test-Case 'migrar desde 0.1.13 incorpora ventanas y contratos sin modificar configuración' {
    $dir = Join-Path $testRoot 'migration-windows'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $before = [IO.File]::ReadAllText($paths.Config)
    $receipt = Get-Content -LiteralPath $paths.Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($relative in @($script:WindowFiles + $script:EventFiles + @('gui/multiplayer_lobby.gui','gui/multiplayer_types.gui','gui/hud.gui') | Select-Object -Unique)) {
        $receipt.files.PSObject.Properties.Remove($relative)
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:WindowFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "Falta $relative"
    }
    Assert-True ([IO.File]::ReadAllText($paths.Config) -ceq $before) 'Cambió configuración al migrar ventanas.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'una GUI de reglas ajena bloquea la migración y no se elimina' {
    $dir = Join-Path $testRoot 'foreign-windows'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Get-Content -LiteralPath $paths.Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($relative in @($script:WindowFiles + $script:EventFiles + @('gui/multiplayer_lobby.gui','gui/multiplayer_types.gui','gui/hud.gui') | Select-Object -Unique)) {
        $receipt.files.PSObject.Properties.Remove($relative)
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $foreign = Join-Path $paths.Target 'gui/game_rules.gui'
    [IO.File]::WriteAllText($foreign, 'GUI ajena')
    Assert-Throws { Install-Test $dir } 'Sobrescribió una GUI ajena.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -eq 'GUI ajena') 'Eliminó la GUI ajena.'
}
Test-Case 'sonda Alt+D se instala y la actualización habitual la retira sin cambiar configuración' {
    $dir = Join-Path $testRoot 'character-probe'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $configHash = Get-HashOrNull $paths.Config
    Install-DevPayload -Payload $characterPayload -Repo $repo -UserDir $dir -GameRoot $game | Out-Null
    $receipt = Read-DevReceipt $paths
    foreach ($file in $receipt.files.PSObject.Properties) {
        Assert-True ((Get-HashOrNull (Join-Path $paths.Target $file.Name)) -eq $file.Value) 'Hash instalado incorrecto.'
    }
    Assert-True (Select-String -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui') -Pattern 'name = aac_character_probe_key' -Quiet) 'Falta el receptor.'
    Install-Test $dir
    Assert-True ((Get-HashOrNull $paths.Config) -eq $configHash) 'Cambió la configuración al restaurar.'
    Assert-True (-not (Select-String -LiteralPath (Join-Path $paths.Target 'gui/frontend_bookmarks.gui') -Pattern 'name = aac_character_probe_key' -Quiet)) 'La sonda siguió activa.'
    Uninstall-DevPayload $dir | Out-Null
}
Test-Case 'rechaza una sonda Alt+D con selección automática o campaña declarada' {
    $manifestPath = Join-Path $characterPayload 'aac-manifest.json'
    $before = [IO.File]::ReadAllBytes($manifestPath)
    try {
        foreach ($field in @('starts_campaign', 'automatic_input', 'reads_character_fields')) {
            $manifest = [Text.Encoding]::UTF8.GetString($before) | ConvertFrom-Json
            $manifest.character_probe.$field = $true
            [IO.File]::WriteAllBytes($manifestPath, (ConvertTo-DevBytes $manifest))
            $dir = Join-Path $testRoot ('character-tampered-' + $field)
            Assert-Throws { Install-DevPayload -Payload $characterPayload -Repo $repo -UserDir $dir -GameRoot $game } 'Instaló un contrato de sonda no autorizado.'
            Assert-True (-not (Test-Path -LiteralPath $dir)) 'Creó un perfil pese al rechazo.'
        }
    } finally { [IO.File]::WriteAllBytes($manifestPath, $before) }
}

Test-Case 'migrar 0.1.31 incorpora geografía y conserva configuración' {
    $dir = Join-Path $testRoot 'migration-geography'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    $configBefore = Get-HashOrNull $paths.Config
    Remove-TestGeography $paths $receipt
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    $receipt = Read-DevReceipt $paths
    Assert-True (@($receipt.files.PSObject.Properties).Count -eq $script:ManagedFiles.Count) 'No incorporó las dos GUI del lobby.'
    Assert-True ((Get-HashOrNull $paths.Config) -eq $configBefore) 'Modificó la configuración al migrar.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $paths.Target 'gui/multiplayer_lobby.gui'))) 'No retiró el lobby.'
}
Test-Case 'GUI del lobby ajena bloquea migración y se conserva al retirar' {
    $dir = Join-Path $testRoot 'foreign-geography'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    Remove-TestGeography $paths $receipt
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    $foreign = Join-Path $paths.Target 'gui/multiplayer_lobby.gui'
    [IO.File]::WriteAllText($foreign, 'GUI ajena')
    Assert-Throws { Install-Test $dir } 'Sobrescribió el lobby ajeno.'
    Uninstall-DevPayload $dir | Out-Null
    Assert-True ([IO.File]::ReadAllText($foreign) -eq 'GUI ajena') 'Eliminó la GUI ajena.'
}

Test-Case 'actualizar desde antes del nombre del hijo y del papa instala sus widgets' {
    $dir = Join-Path $testRoot 'antes-nombres'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:NameWidgetFiles + $script:NamePopeFiles + $script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde antes de los pretendientes instala su ventana' {
    $dir = Join-Path $testRoot 'antes-pretendientes'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:ClaimantsFiles + $script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde antes de las lecciones instala su ventana' {
    $dir = Join-Path $testRoot 'antes-lecciones'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:LessonFiles + $script:DiarchyFiles + $script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

# 0.10.0: sin caso «antes de la diarquía»: gui/window_diarchy.gui va en el contrato de eventos desde 0.2.3, así que ningún
# inventario real careció de ella (el caso simulaba uno que nunca existió y Read-DevReceipt lo rechazaba).

Test-Case 'actualizar desde antes de crear rito instala su ventana' {
    $dir = Join-Path $testRoot 'antes-crear-rito'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:RiteCreationFiles + $script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde antes de Pestes instala su ventana' {
    $dir = Join-Path $testRoot 'antes-pestes'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:EpidemicsFiles + $script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde antes del ejército y el combate instala sus ventanas' {
    $dir = Join-Path $testRoot 'antes-ejercito'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in @(@($script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in @(@($script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde 0.9.1 instala los catálogos de voz y la localización de la interfaz' {
    $dir = Join-Path $testRoot 'antes-traduccion'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    foreach ($relative in $script:TranslationFiles) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:TranslationFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}

Test-Case 'actualizar desde antes de las opciones de decisión instala sus widgets' {
    $dir = Join-Path $testRoot 'antes-opciones-decision'
    Install-Test $dir
    $paths = Get-DevPaths $dir
    $receipt = Read-DevReceipt $paths
    # 0.10.0: el inventario de 0.7.6 tampoco tenía las actividades, el ejército ni la traducción.
    foreach ($relative in @(@($script:DecisionOptionFiles + $script:ActivityFiles + $script:PlannerFiles + $script:ArmyFiles + $script:TranslationFiles) | Where-Object { $_ -notin $script:BeforeProposalFiles })) {
        Remove-Item -LiteralPath (Join-Path $paths.Target $relative)
        $receipt.files.PSObject.Properties.Remove($relative)
    }
    [IO.File]::WriteAllBytes($paths.Receipt, (ConvertTo-DevBytes $receipt))
    Install-Test $dir
    foreach ($relative in $script:DecisionOptionFiles) {
        Assert-True (Test-Path -LiteralPath (Join-Path $paths.Target $relative)) "No instaló $relative."
    }
    Uninstall-DevPayload $dir | Out-Null
}
Write-Output "$script:passed pruebas de instalación aprobadas. Evidencia aislada: $testRoot"
