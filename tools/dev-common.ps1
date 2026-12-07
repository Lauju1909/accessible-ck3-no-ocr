$ErrorActionPreference = 'Stop'
# Cargar la utilidad de este host, incluso si el BAT hereda PSModulePath de PowerShell 7.
Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1') -ErrorAction Stop
$script:DevId = 'accessible-ck3-no-ocr'
$script:ManagedFiles = @('gui/frontend_main.gui','gui/frontend_bookmarks.gui','descriptor.mod','aac-manifest.json','aac-runtime/companion/main.py','aac-runtime/companion/protocol.py','aac-runtime/companion/speech.py','aac-runtime/companion/keyboard_trace.py','aac-runtime/companion/gui_diagnostics.py','aac-runtime/companion/collection_model.py','aac-runtime/mod/Tolk.dll','aac-runtime/mod/nvdaControllerClient64.dll')
$script:WindowFiles = @('gui/game_rules.gui','gui/window_dlc_info.gui','aac-runtime/companion/control_model.py','aac-runtime/companion/window_state.py','aac-runtime/companion/identity_model.py')
$script:ManagedFiles += $script:WindowFiles
$script:BeforeGeographyFiles = @($script:ManagedFiles)
$script:ManagedFiles += @('gui/multiplayer_lobby.gui','gui/multiplayer_types.gui')
$script:BeforeClockFiles = @($script:ManagedFiles)
$script:ManagedFiles += @('gui/hud.gui')
$script:BeforeEventFiles = @($script:ManagedFiles)
$eventContract = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'event_contract.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$script:EventFiles = @($eventContract.outputs | Where-Object { $_ -notin $script:ManagedFiles -and $_ -notin @('gui/event_window_widgets/event_window_widget_name_child.gui', 'gui/event_window_widgets/event_window_widget_name_pope.gui') })
$script:EventFiles += 'aac-runtime/companion/event_model.py'
$script:BeforeEventLocalizationFiles = @($script:ManagedFiles + $script:EventFiles)
$script:EventFiles += @($eventContract.localization_outputs)
$script:ManagedFiles += $script:EventFiles
# 0.2.6: sonda de provincias (localización personalizable generada desde el mapa).
$script:BeforeProvinceFiles = @($script:ManagedFiles)
$script:ProvinceFiles = @('common/customizable_localization/aac_province_probe.txt','aac-runtime/companion/province_model.py','localization/english/aac_province_l_english.yml','localization/french/aac_province_l_french.yml','localization/german/aac_province_l_german.yml','localization/japanese/aac_province_l_japanese.yml','localization/korean/aac_province_l_korean.yml','localization/polish/aac_province_l_polish.yml','localization/russian/aac_province_l_russian.yml','localization/simp_chinese/aac_province_l_simp_chinese.yml','localization/spanish/aac_province_l_spanish.yml')
$script:ManagedFiles += $script:ProvinceFiles
# Los inventarios anteriores a 0.2.6 se reconstruyen retirando también estos archivos.
$script:EventFiles += $script:ProvinceFiles
# 0.2.9: modelo de la ficha de personaje (AACF1); window_character.gui ya es salida de eventos.
$script:BeforeSheetFiles = @($script:ManagedFiles)
$script:SheetFiles = @('aac-runtime/companion/character_sheet_model.py')
$script:ManagedFiles += $script:SheetFiles
$script:EventFiles += $script:SheetFiles
# 0.3.5: detalle de una decisión (decision_detail_sheet). Las ventanas de F3…F8 ya son
# salidas de eventos; esta no (run 71ff5cda: sin ella el detalle no se instalaba).
$script:BeforeDecisionDetailFiles = @($script:ManagedFiles)
$script:DecisionDetailFiles = @('gui/window_decisions_detail.gui')
$script:ManagedFiles += $script:DecisionDetailFiles
$script:EventFiles += $script:DecisionDetailFiles
# 0.3.6: diálogo de nombrar consejero (hoja propia). El de nombrar un puesto de la corte ya era
# una salida de eventos.
$script:BeforeDialogFiles = @($script:ManagedFiles)
$script:DialogFiles = @('gui/window_council_potential_councillor.gui')
$script:ManagedFiles += $script:DialogFiles
$script:EventFiles += $script:DialogFiles
# 0.3.7: matrimonio y dos ventanas de situación. La interacción genérica, F7, Situaciones y las
# demás ventanas de situación ya eran salidas de eventos.
$script:BeforeInteractionFiles = @($script:ManagedFiles)
$script:InteractionFiles = @('gui/interaction_marriage.gui', 'gui/window_situation.gui', 'gui/window_tgp_natural_disaster.gui')
$script:ManagedFiles += $script:InteractionFiles
$script:EventFiles += $script:InteractionFiles
# 0.3.8: la sonda instaló gui/aac.shortcuts (el motor no carga catálogos de atajos de un mod);
# se retira. Ese inventario se acepta y la instalación siguiente borra el archivo sin tocar.
$script:RetiredFiles = @('gui/aac.shortcuts')
$script:ProbeShortcutFiles = @($script:ManagedFiles + $script:RetiredFiles)
# 0.3.9: propuestas que te hace el juego (cuatro ventanas de notificación) y memorias.
$script:BeforeProposalFiles = @($script:ManagedFiles)
$script:ProposalFiles = @('gui/interaction_notification_window.gui', 'gui/interaction_interfere_in_war_notification.gui', 'gui/interaction_marriage_notification_window.gui', 'gui/interaction_call_ally_notification_window.gui', 'gui/window_memories.gui')
$script:ManagedFiles += $script:ProposalFiles
$script:EventFiles += $script:ProposalFiles
# 0.4.2: llamar a la guerra e intervenir en una guerra (no eran salidas de eventos).
$script:BeforeWarChoiceFiles = @($script:ManagedFiles)
$script:WarChoiceFiles = @('gui/interaction_call_ally.gui', 'gui/interaction_interfere_in_war.gui')
$script:ManagedFiles += $script:WarChoiceFiles
$script:EventFiles += $script:WarChoiceFiles
# 0.4.3: enfoque de educación (no era salida de eventos; el estilo de vida ya lo era).
$script:BeforeEducationFocusFiles = @($script:ManagedFiles)
$script:EducationFocusFiles = @('gui/window_character_focus.gui')
$script:ManagedFiles += $script:EducationFocusFiles
$script:EventFiles += $script:EducationFocusFiles
# 0.4.4: sonda de acantonamiento (vista del regimiento, iconos del mapa y su módulo de la compañera).
$script:BeforeStationFiles = @($script:ManagedFiles)
$script:StationFiles = @('gui/window_menatarms.gui', 'gui/map_icon_layer.gui', 'aac-runtime/companion/station_model.py')
$script:ManagedFiles += $script:StationFiles
$script:EventFiles += $script:StationFiles
# 0.4.4: vista de tipos de hombres de armas (crear regimiento), tras la sonda de acantonamiento.
$script:BeforeMaaTypeFiles = @($script:ManagedFiles)
$script:MaaTypeFiles = @('gui/window_menatarms_type_view.gui')
$script:ManagedFiles += $script:MaaTypeFiles
$script:EventFiles += $script:MaaTypeFiles
# 0.4.4: levas y detalle de mercenarios (vistas de F3).
$script:BeforeLevyFiles = @($script:ManagedFiles)
$script:LevyFiles = @('gui/window_levy.gui', 'gui/window_hired_troops_detail.gui')
$script:ManagedFiles += $script:LevyFiles
$script:EventFiles += $script:LevyFiles
# 0.5: ajustes de los ejércitos automáticos (ventana de F3).
$script:BeforeAutomationFiles = @($script:ManagedFiles)
$script:AutomationFiles = @('gui/window_army_automation_options.gui')
$script:ManagedFiles += $script:AutomationFiles
$script:EventFiles += $script:AutomationFiles
# 0.5: lista de muertes (ventana de F1).
$script:BeforeKillListFiles = @($script:ManagedFiles)
$script:KillListFiles = @('gui/window_kill_list.gui')
$script:ManagedFiles += $script:KillListFiles
$script:EventFiles += $script:KillListFiles
# 0.5.7: lista de miembros de una casa o dinastía. La ventana de casa y dinastía (gui/window_dynasty_house.gui) ya está
# en el inventario de la capa de eventos (event_contract.json): su hoja la adapta sobre ella.
$script:BeforeDynastyHouseFiles = @($script:ManagedFiles)
$script:DynastyHouseFiles = @('gui/window_dynasty_house_members.gui')
$script:ManagedFiles += $script:DynastyHouseFiles
$script:EventFiles += $script:DynastyHouseFiles
# 0.5.8: aspiración de casa e historia de una relación entre casas. El árbol de legados (gui/window_dynasty_legacy.gui) ya
# está en el inventario de la capa de eventos.
$script:BeforeHouseDetailFiles = @($script:ManagedFiles)
$script:HouseDetailFiles = @('gui/window_house_aspiration.gui', 'gui/window_house_relation_history.gui')
$script:ManagedFiles += $script:HouseDetailFiles
$script:EventFiles += $script:HouseDetailFiles
# 0.5.9: transferir vasallo y modificar pacto. Elecciones ya era una salida de eventos.
$script:BeforeVassalFiles = @($script:ManagedFiles)
$script:VassalFiles = @('gui/interaction_transfer_vassal.gui', 'gui/interaction_modify_vassal_window.gui')
$script:ManagedFiles += $script:VassalFiles
$script:EventFiles += $script:VassalFiles
# 0.5.17: sonda de edición del nombre de un hijo (widget de evento; el contrato de eventos ya lo lista).
$script:BeforeNameWidgetFiles = @($script:ManagedFiles)
$script:NameWidgetFiles = @('gui/event_window_widgets/event_window_widget_name_child.gui')
$script:ManagedFiles += $script:NameWidgetFiles
$script:EventFiles += $script:NameWidgetFiles
# 0.5.17: nombre del papa (mismo controlador que el del hijo).
$script:BeforeNamePopeFiles = @($script:ManagedFiles)
$script:NamePopeFiles = @('gui/event_window_widgets/event_window_widget_name_pope.gui')
$script:ManagedFiles += $script:NamePopeFiles
$script:EventFiles += $script:NamePopeFiles
# 0.6.8: pretendientes a un título (window_title_claimants.gui, ventana del juego adaptada con hoja).
$script:BeforeClaimantsFiles = @($script:ManagedFiles)
$script:ClaimantsFiles = @('gui/window_title_claimants.gui')
$script:ManagedFiles += $script:ClaimantsFiles
$script:EventFiles += $script:ClaimantsFiles
# 0.6.9: lecciones del tutorial y consejos reactivos (window_tutorial.gui, ventana del juego adaptada con hoja).
$script:BeforeLessonFiles = @($script:ManagedFiles)
$script:LessonFiles = @('gui/window_tutorial.gui')
$script:ManagedFiles += $script:LessonFiles
$script:EventFiles += $script:LessonFiles
# 0.6.16: reparto de poder / diarquía (window_diarchy.gui, ventana del juego adaptada con hoja).
$script:BeforeDiarchyFiles = @($script:ManagedFiles)
$script:DiarchyFiles = @('gui/window_diarchy.gui')
$script:ManagedFiles += $script:DiarchyFiles
$script:EventFiles += $script:DiarchyFiles
# 0.6.19: crear, modificar o reformar un rito (window_rite_creation.gui, ventana del juego adaptada con hoja).
# La diarquía figura en el contrato de eventos y en su bloque: el inventario gestionado se compara sin repetidos.
$script:BeforeRiteCreationFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:RiteCreationFiles = @('gui/window_rite_creation.gui')
$script:ManagedFiles += $script:RiteCreationFiles
$script:EventFiles += $script:RiteCreationFiles
# 0.7.4: Pestes (window_epidemics.gui, ventana del juego adaptada con hoja).
$script:BeforeEpidemicsFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:EpidemicsFiles = @('gui/window_epidemics.gui')
$script:ManagedFiles += $script:EpidemicsFiles
$script:EventFiles += $script:EpidemicsFiles
# 0.7.6: listas de opciones de las decisiones (widgets de decision_view_widgets que adapta la hoja del detalle).
$script:BeforeDecisionOptionFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:DecisionOptionFiles = @('gui/decision_view_widgets/decision_view_widget_option_list_generic.gui', 'gui/decision_view_widgets/decision_view_widget_decision_option_list_controller.gui', 'gui/decision_view_widgets/decision_view_widget_generic_multichoice_with_effects.gui', 'gui/decision_view_widgets/decision_view_widget_unity_steer_house_direction.gui', 'gui/decision_view_widgets/decision_view_widget_pay_tribute.gui', 'gui/decision_view_widgets/decision_view_widget_pay_homage.gui', 'gui/decision_view_widgets/decision_view_widget_petition_liege.gui', 'gui/decision_view_widgets/decision_view_widget_petition_head_of_faith.gui', 'gui/decision_view_widgets/decision_view_widget_commission_artifact.gui', 'gui/decision_view_widgets/decision_view_widget_convert_to_mandala.gui', 'gui/decision_view_widgets/decision_view_widget_fp3_foundation_ending.gui')
$script:ManagedFiles += $script:DecisionOptionFiles
$script:EventFiles += $script:DecisionOptionFiles
# 0.7.15: Actividades (window_activity_list.gui: lista, detalle de celebrar e invitación, con hoja).
$script:BeforeActivityFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:ActivityFiles = @('gui/window_activity_list.gui')
$script:ManagedFiles += $script:ActivityFiles
$script:EventFiles += $script:ActivityFiles
# 0.7.16: planificador de actividades (window_activity_planner.gui, con hoja; map_icon_layer.gui ya está gestionado).
$script:BeforePlannerFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:PlannerFiles = @('gui/window_activity_planner.gui')
$script:ManagedFiles += $script:PlannerFiles
$script:EventFiles += $script:PlannerFiles
# 0.8.0: ventana de un ejército y de un combate (window_army.gui y window_combat.gui, con hoja).
$script:BeforeArmyFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:ArmyFiles = @('gui/window_army.gui', 'gui/window_combat.gui')
$script:ManagedFiles += $script:ArmyFiles
$script:EventFiles += $script:ArmyFiles
# 0.9.2: traducción: catálogos de voz de la compañera y textos propios de la interfaz en los nueve idiomas (gui_text).
$script:BeforeTranslationFiles = @($script:ManagedFiles | Select-Object -Unique)
$script:TranslationFiles = @('aac-runtime/companion/voice_text.py', 'aac-runtime/companion/voice_text_english.py', 'aac-runtime/companion/voice_text_german.py', 'aac-runtime/companion/voice_text_spanish.py', 'localization/english/aac_ui_l_english.yml', 'localization/french/aac_ui_l_french.yml', 'localization/german/aac_ui_l_german.yml', 'localization/japanese/aac_ui_l_japanese.yml', 'localization/korean/aac_ui_l_korean.yml', 'localization/polish/aac_ui_l_polish.yml', 'localization/russian/aac_ui_l_russian.yml', 'localization/simp_chinese/aac_ui_l_simp_chinese.yml', 'localization/spanish/aac_ui_l_spanish.yml')
$script:ManagedFiles += $script:TranslationFiles
$script:EventFiles += $script:TranslationFiles
$script:ManagedFiles = @($script:ManagedFiles | Select-Object -Unique)

# 0.9.1: la carpeta app/ de una release (tools/build_release.py) lleva aac-release.json y su propio Python.
$script:DevAppRoot = Split-Path $PSScriptRoot -Parent
$script:DevRelease = Test-Path -LiteralPath (Join-Path $script:DevAppRoot 'aac-release.json') -PathType Leaf
$script:DevInstaller = if ($script:DevRelease) { 'install.bat' } else { 'dev_install.bat' }

# En la release el error se dice en una sola línea: la ruta del script y el detalle de PowerShell son ruido
# para el lector de pantalla. En desarrollo se conserva el error completo.
function Exit-DevError($ErrorRecord) {
    if ($script:DevRelease) {
        [Console]::Error.WriteLine("Error: $($ErrorRecord.Exception.Message)")
        exit 1
    }
    Write-Error $ErrorRecord
    exit 1
}

# En una release solo vale el Python incluido: si falta, no se recurre al del PATH (ocultaría una release rota).
# -E y -s lo aíslan de las variables PYTHON*, del registro y de los paquetes del usuario.
function Resolve-DevPython {
    if ($script:DevRelease) {
        $python = Join-Path $script:DevAppRoot 'python/python.exe'
        $pythonw = Join-Path $script:DevAppRoot 'python/pythonw.exe'
        foreach ($path in @($python, $pythonw)) {
            if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Python is missing from the release: $path. Extract the complete release again." }
        }
        return @{ Exe=$python; Gui=$pythonw; Flags=@('-E', '-s', '-B') }
    }
    $python = (Get-Command python -ErrorAction Stop).Source
    $pythonw = Join-Path (Split-Path $python -Parent) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw -PathType Leaf)) { $pythonw = $python }
    return @{ Exe=$python; Gui=$pythonw; Flags=@('-B') }
}

# Rutas de biblioteca de steamapps/libraryfolders.vdf ("path" con barras invertidas dobles).
function ConvertFrom-DevSteamLibraryFolders([string]$Text) {
    foreach ($match in [regex]::Matches($Text, '"path"\s+"((?:[^"\\]|\\.)*)"')) {
        $match.Groups[1].Value.Replace('\\', '\')
    }
}
# 0.9.1: carpetas de CK3 en las bibliotecas de Steam. La ruta de Steam sale del registro y libraryfolders.vdf
# lista las demás bibliotecas; la existencia del juego la comprueba Resolve-DevGameRoot.
function Get-DevSteamGameRoots {
    $libraries = [Collections.Generic.List[string]]::new()
    foreach ($key in @('HKCU:\Software\Valve\Steam', 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam', 'HKLM:\SOFTWARE\Valve\Steam')) {
        foreach ($name in @('SteamPath', 'InstallPath')) {
            $steam = (Get-ItemProperty -LiteralPath $key -Name $name -ErrorAction SilentlyContinue).$name
            if (-not $steam) { continue }
            $libraries.Add($steam)
            $vdf = [IO.Path]::Combine($steam, 'steamapps\libraryfolders.vdf')
            if (Test-Path -LiteralPath $vdf -PathType Leaf) {
                foreach ($library in ConvertFrom-DevSteamLibraryFolders ([IO.File]::ReadAllText($vdf))) { $libraries.Add($library) }
            }
        }
    }
    $roots = [Collections.Generic.List[string]]::new()
    $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($library in $libraries) {
        try { $root = [IO.Path]::GetFullPath([IO.Path]::Combine($library, 'steamapps\common\Crusader Kings III')).TrimEnd('\','/') } catch { continue }
        if ($seen.Add($root)) { $roots.Add($root) }
    }
    return @($roots)
}

function Resolve-DevGameRoot([string]$GameRoot) {
    $candidates = if ($GameRoot) { @($GameRoot) } else {
        # Primero las bibliotecas que declara Steam; después las rutas habituales, sin repetir.
        $list = [Collections.Generic.List[string]]::new()
        $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($candidate in @(Get-DevSteamGameRoots) + @('C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III',
                                                             'D:\SteamLibrary\steamapps\common\Crusader Kings III')) {
            if ($candidate -and $seen.Add($candidate.TrimEnd('\','/'))) { $list.Add($candidate) }
        }
        @($list)
    }
    foreach ($candidate in $candidates) {
        # Combine y no Join-Path: Join-Path falla si la unidad no existe (una biblioteca externa desconectada).
        if ((Test-Path -LiteralPath ([IO.Path]::Combine($candidate, 'binaries\ck3.exe')) -PathType Leaf) -and
            (Test-Path -LiteralPath ([IO.Path]::Combine($candidate, 'launcher\launcher-settings.json')) -PathType Leaf)) {
            return [IO.Path]::GetFullPath($candidate).TrimEnd('\','/')
        }
    }
    throw "CK3 was not found (binaries/ck3.exe and launcher/launcher-settings.json). Folders checked: $($candidates -join '; '). You can give another folder with -GameRoot."
}

function Resolve-DevUserDir([string]$UserDir) {
    if (-not $UserDir) {
        $documents = [Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments)
        if (-not $documents) { throw 'Windows could not find the Documents folder.' }
        $UserDir = Join-Path $documents 'Paradox Interactive/Crusader Kings III'
    }
    return [IO.Path]::GetFullPath($UserDir).TrimEnd('\','/')
}
function Resolve-DevPreferredUserDir([string]$UserDir) {
    if ($UserDir) { return Resolve-DevUserDir $UserDir }
    $knownProfile = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'OneDrive/Documentos/Paradox Interactive/Crusader Kings III'
    $knownReceipt = Join-Path $knownProfile "mod/$script:DevId/.aac-dev-install.json"
    if (Test-Path -LiteralPath $knownReceipt -PathType Leaf) { return Resolve-DevUserDir $knownProfile }
    return Resolve-DevUserDir ''
}
function Assert-NoLinks([string]$Path) {
    $cursor = [IO.Path]::GetFullPath($Path)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            if ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                if (-not ('AacDevPathInfo' -as [type])) { Add-Type -Path "$PSScriptRoot/DevPathInfo.cs" }
                if (-not [AacDevPathInfo]::IsCloudPlaceholder($cursor)) { throw "A destination with a link or junction is not supported: $cursor" }
            }
        }
        $parent = Split-Path $cursor -Parent
        if ($parent -eq $cursor) { break }
        $cursor = $parent
    }
}
function Get-DevPaths([string]$UserDir) {
    $root = Resolve-DevUserDir $UserDir
    Assert-NoLinks $root
    $target = Join-Path $root "mod/$script:DevId"
    return @{ Root=$root; Target=$target; Descriptor=(Join-Path $root "mod/$script:DevId.mod"); Config=(Join-Path $root 'dlc_load.json'); Receipt=(Join-Path $target '.aac-dev-install.json') }
}
function Get-HashOrNull([string]$Path) {
    if (Test-Path -LiteralPath $Path -PathType Leaf) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash }
    if (Test-Path -LiteralPath $Path) { throw "Expected a file: $Path" }
    return $null
}
# 0.5.3: el lanzador de Paradox reescribe el .mod del perfil (otro orden, CRLF, sin salto final) y el hash deja de
# coincidir. Se acepta como propio si sigue siendo el nuestro: mismo nombre y ruta a nuestro directorio.
function Test-DevDescriptorOwned($Paths) {
    $text = [IO.File]::ReadAllText($Paths.Descriptor)
    $path = $Paths.Target.Replace('\','/')
    $pathMatches = [regex]::Matches($text, '(?m)^\s*path\s*=\s*"([^"]*)"\s*$')
    $nameMatches = [regex]::Matches($text, '(?m)^\s*name\s*=\s*"([^"]*)"\s*$')
    return ($pathMatches.Count -eq 1 -and $nameMatches.Count -eq 1 -and $pathMatches[0].Groups[1].Value -eq $path -and $nameMatches[0].Groups[1].Value -eq "Accessible CK3 (No OCR)")
}
function Read-DevReceipt($Paths) {
    Assert-NoLinks $Paths.Receipt
    if (-not (Test-Path -LiteralPath $Paths.Receipt)) { return $null }
    $receipt = Get-Content -LiteralPath $Paths.Receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($receipt.schema -ne 1 -or $receipt.owner -ne $script:DevId -or $receipt.user_dir -ne $Paths.Root) { throw 'The installation record belongs to another installation or is incompatible.' }
    $names = @($receipt.files.PSObject.Properties.Name)
    $keyboardFiles = @($script:BeforeGeographyFiles | Where-Object { $_ -ne 'aac-runtime/companion/gui_diagnostics.py' })
    $previousFiles = @($keyboardFiles | Where-Object { $_ -ne 'aac-runtime/companion/keyboard_trace.py' })
    $legacyFiles = @($previousFiles | Where-Object { $_ -ne 'gui/frontend_bookmarks.gui' })
    $beforeClockInventory = -not @(Compare-Object ($script:BeforeClockFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeEventInventory = -not @(Compare-Object ($script:BeforeEventFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeEventLocalizationInventory = -not @(Compare-Object ($script:BeforeEventLocalizationFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeProvinceInventory = -not @(Compare-Object ($script:BeforeProvinceFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeSheetInventory = -not @(Compare-Object ($script:BeforeSheetFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeDecisionDetailInventory = -not @(Compare-Object ($script:BeforeDecisionDetailFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeDialogInventory = -not @(Compare-Object ($script:BeforeDialogFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeInteractionInventory = -not @(Compare-Object ($script:BeforeInteractionFiles | Sort-Object) ($names | Sort-Object)).Count
    $probeShortcutInventory = -not @(Compare-Object ($script:ProbeShortcutFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeProposalInventory = -not @(Compare-Object ($script:BeforeProposalFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeWarChoiceInventory = -not @(Compare-Object ($script:BeforeWarChoiceFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeNamePopeInventory = -not @(Compare-Object ($script:BeforeNamePopeFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeArmyInventory = -not @(Compare-Object ($script:BeforeArmyFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeTranslationInventory = -not @(Compare-Object ($script:BeforeTranslationFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforePlannerInventory = -not @(Compare-Object ($script:BeforePlannerFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeActivityInventory = -not @(Compare-Object ($script:BeforeActivityFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeEpidemicsInventory = -not @(Compare-Object ($script:BeforeEpidemicsFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeDecisionOptionInventory = -not @(Compare-Object ($script:BeforeDecisionOptionFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeRiteCreationInventory = -not @(Compare-Object ($script:BeforeRiteCreationFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeDiarchyInventory = -not @(Compare-Object ($script:BeforeDiarchyFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeLessonInventory = -not @(Compare-Object ($script:BeforeLessonFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeClaimantsInventory = -not @(Compare-Object ($script:BeforeClaimantsFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeNameWidgetInventory = -not @(Compare-Object ($script:BeforeNameWidgetFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeEducationFocusInventory = -not @(Compare-Object ($script:BeforeEducationFocusFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeStationInventory = -not @(Compare-Object ($script:BeforeStationFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeLevyInventory = -not @(Compare-Object ($script:BeforeLevyFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeAutomationInventory = -not @(Compare-Object ($script:BeforeAutomationFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeKillListInventory = -not @(Compare-Object ($script:BeforeKillListFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeDynastyHouseInventory = -not @(Compare-Object ($script:BeforeDynastyHouseFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeHouseDetailInventory = -not @(Compare-Object ($script:BeforeHouseDetailFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeMaaTypeInventory = -not @(Compare-Object ($script:BeforeMaaTypeFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeVassalInventory = -not @(Compare-Object ($script:BeforeVassalFiles | Sort-Object) ($names | Sort-Object)).Count
    $currentInventory = -not @(Compare-Object ($script:ManagedFiles | Sort-Object) ($names | Sort-Object)).Count
    $beforeGeographyInventory = -not @(Compare-Object ($script:BeforeGeographyFiles | Sort-Object) ($names | Sort-Object)).Count
    $legacyInventory = -not @(Compare-Object ($legacyFiles | Sort-Object) ($names | Sort-Object)).Count
    $previousInventory = -not @(Compare-Object ($previousFiles | Sort-Object) ($names | Sort-Object)).Count
    $keyboardInventory = -not @(Compare-Object ($keyboardFiles | Sort-Object) ($names | Sort-Object)).Count
    $preCollectionsInventory = $false
    $preWindowsInventory = $false
    foreach ($inventory in @($script:BeforeGeographyFiles, $keyboardFiles, $previousFiles, $legacyFiles)) {
        $oldNames = @($inventory | Where-Object { $_ -ne 'aac-runtime/companion/collection_model.py' })
        if (-not @(Compare-Object ($oldNames | Sort-Object) ($names | Sort-Object)).Count) { $preCollectionsInventory = $true }
        foreach ($candidate in @($inventory, $oldNames)) {
            $beforeWindows = @($candidate | Where-Object { $_ -notin $script:WindowFiles })
            if (-not @(Compare-Object ($beforeWindows | Sort-Object) ($names | Sort-Object)).Count) { $preWindowsInventory = $true }
        }
    }
    if (-not $beforeTranslationInventory -and -not $beforeArmyInventory -and -not $beforePlannerInventory -and -not $beforeActivityInventory -and -not $beforeDecisionOptionInventory -and -not $beforeEpidemicsInventory -and -not $beforeRiteCreationInventory -and -not $beforeDiarchyInventory -and -not $beforeLessonInventory -and -not $beforeClaimantsInventory -and -not $beforeNamePopeInventory -and -not $beforeNameWidgetInventory -and -not $beforeVassalInventory -and -not $beforeHouseDetailInventory -and -not $beforeDynastyHouseInventory -and -not $beforeKillListInventory -and -not $beforeAutomationInventory -and -not $beforeLevyInventory -and -not $beforeMaaTypeInventory -and -not $beforeStationInventory -and -not $beforeEducationFocusInventory -and -not $beforeWarChoiceInventory -and -not $beforeProposalInventory -and -not $probeShortcutInventory -and -not $beforeInteractionInventory -and -not $beforeDialogInventory -and -not $beforeDecisionDetailInventory -and -not $beforeSheetInventory -and -not $beforeProvinceInventory -and -not $beforeEventLocalizationInventory -and -not $beforeEventInventory -and -not $beforeClockInventory -and -not $currentInventory -and -not $beforeGeographyInventory -and -not $legacyInventory -and -not $previousInventory -and -not $keyboardInventory -and -not $preCollectionsInventory -and -not $preWindowsInventory) { throw 'Incompatible installation inventory. The installed mod may come from another version: use the install, start and uninstall files of the version you installed.' }
    foreach ($relative in $names) {
        $path = Join-Path $Paths.Target $relative
        Assert-NoLinks $path
        $hash = Get-HashOrNull $path
        if ($hash -and $hash -ne $receipt.files.$relative) { throw "An installed file was modified, so it is kept: $path" }
    }
    Assert-NoLinks $Paths.Descriptor
    $hash = Get-HashOrNull $Paths.Descriptor
    if ($hash -and $hash -ne $receipt.descriptor_hash -and -not (Test-DevDescriptorOwned $Paths)) { throw 'The installed descriptor was modified, so it is kept.' }
    return $receipt
}
function Read-DevConfig([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        $config = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -eq $config -or $config -isnot [pscustomobject]) { throw 'dlc_load.json is not a valid object.' }
        if (-not $config.PSObject.Properties['enabled_mods'] -or $config.enabled_mods -isnot [array]) { throw 'enabled_mods is not a list; the configuration is not changed.' }
        foreach ($entry in $config.enabled_mods) { if ($entry -isnot [string]) { throw 'enabled_mods contains a value that is not text.' } }
        return $config
    }
    return [pscustomobject]@{ enabled_mods=@(); disabled_dlcs=@() }
}
# Transacción acotada: solo archivos explícitos, con copia en memoria para revertir errores.
function Invoke-DevTransaction($Changes) {
    $before = @{}
    $createdDirs = [Collections.Generic.List[string]]::new()
    foreach ($path in $Changes.Keys) {
        Assert-NoLinks $path
        $null = Get-HashOrNull $path
        $before[$path] = if (Test-Path -LiteralPath $path) { ,([IO.File]::ReadAllBytes($path)) } else { $null }
    }
    try {
        foreach ($path in $Changes.Keys) {
            if ($null -eq $Changes[$path]) {
                if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
            } else {
                $missing = [Collections.Generic.List[string]]::new()
                $parent = Split-Path $path -Parent
                while (-not (Test-Path -LiteralPath $parent)) { $missing.Add($parent); $parent = Split-Path $parent -Parent }
                for ($i=$missing.Count-1; $i -ge 0; $i--) { [IO.Directory]::CreateDirectory($missing[$i]) | Out-Null; $createdDirs.Add($missing[$i]) }
                [IO.File]::WriteAllBytes($path, [byte[]]$Changes[$path])
            }
        }
    } catch {
        $failure = $_
        $rollbackErrors = [Collections.Generic.List[string]]::new()
        foreach ($path in $before.Keys) {
            try {
                if ($null -eq $before[$path]) {
                    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
                } else {
                    $unchanged = (Test-Path -LiteralPath $path) -and ([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -ceq [Convert]::ToBase64String([byte[]]$before[$path]))
                    if (-not $unchanged) { [IO.File]::WriteAllBytes($path, [byte[]]$before[$path]) }
                }
            } catch { $rollbackErrors.Add("${path}: $($_.Exception.Message)") }
        }
        if ($rollbackErrors.Count) { throw "Failure: $failure. Incomplete rollback: $($rollbackErrors -join '; ')" }
        foreach ($dir in ($createdDirs | Sort-Object Length -Descending)) {
            if ((Test-Path -LiteralPath $dir) -and -not @(Get-ChildItem -LiteralPath $dir -Force).Count) { [IO.Directory]::Delete($dir) }
        }
        throw $failure
    }
}
function ConvertTo-DevBytes($Value) { return ,([Text.Encoding]::UTF8.GetBytes(($Value | ConvertTo-Json -Depth 12))) }

function Install-DevPayload([string]$Payload, [string]$Repo, [string]$UserDir, [string]$GameRoot) {
    $manifest = Get-Content -LiteralPath (Join-Path $Payload 'aac-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($manifest.gui_diagnostics -and $manifest.gui_diagnostics.experiment -ne 'baseline') { throw 'Shortcut variants are only for research profiles; this installer does not install them.' }
    if ($manifest.character_probe -and $manifest.character_probe.enabled) {
        $probe = $manifest.character_probe
        if ($probe.protocol -ne 'AACD1' -or $probe.target -ne 'character_probe_key' -or
            $probe.mode -ne 'installed-keyboard-entry' -or $probe.starts_campaign -ne $false -or
            $probe.reads_character_fields -ne $false -or $probe.automatic_input -ne $false -or
            $probe.marker -ne ('character-callback-probe-1:' + $manifest.session) -or
            $manifest.collection_probe.enabled -or $manifest.test_navigation) {
            throw 'The Alt+D probe contract cannot be installed.'
        }
    }
    if ($manifest.collection_probe -and $manifest.collection_probe.enabled) {
        if ($manifest.collection_probe.protocol -ne 'AAC_COLLECTION1' -or
            $manifest.collection_probe.mode -ne 'installed-keyboard-entry' -or
            $manifest.collection_probe.starts_campaign -ne $false -or
            $manifest.collection_probe.activation_policy -ne 'visible-known-only') {
            throw 'The collection probe contract cannot be installed.'
        }
    }
    $paths = Get-DevPaths $UserDir
    $game = [IO.Path]::GetFullPath($GameRoot).TrimEnd('\','/')
    if ($paths.Root -eq $game -or $paths.Root.StartsWith($game+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'The user profile cannot be inside the game installation.' }
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) {
        if ((Test-Path -LiteralPath $paths.Descriptor) -or ((Test-Path -LiteralPath $paths.Target) -and @(Get-ChildItem -LiteralPath $paths.Target -Force).Count)) { throw 'The destination already exists without an installation record of this mod; it is not overwritten.' }
    }
    if ($receipt) {
        foreach ($relative in $script:ManagedFiles) {
            if (-not $receipt.files.PSObject.Properties[$relative] -and (Test-Path -LiteralPath (Join-Path $paths.Target $relative))) {
                throw "A new mod file is taken by a file that does not belong to the mod: $relative"
            }
        }
    }
    Assert-NoLinks $paths.Config
    $config = Read-DevConfig $paths.Config
    $configHash = Get-HashOrNull $paths.Config
    $configBefore = if ($configHash) { [Convert]::ToBase64String([IO.File]::ReadAllBytes($paths.Config)) } else { $null }
    $entry = "mod/$script:DevId.mod"
    $added = @($config.enabled_mods) -notcontains $entry
    if ($added) { $config.enabled_mods = @($config.enabled_mods) + $entry }
    $changes = [ordered]@{}
    $hashes = [ordered]@{}
    foreach ($relative in $script:ManagedFiles) {
        $source = if ($relative.StartsWith('aac-runtime/')) { Join-Path $Repo $relative.Substring(12) } else { Join-Path $Payload $relative }
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Missing file: $source" }
        $bytes = [IO.File]::ReadAllBytes($source)
        $changes[(Join-Path $paths.Target $relative)] = $bytes
        $hashes[$relative] = (Get-FileHash -LiteralPath $source).Hash
    }
    # Archivos retirados del inventario: Read-DevReceipt ya comprobó que siguen sin tocar.
    if ($receipt) {
        foreach ($relative in @($receipt.files.PSObject.Properties.Name | Where-Object { $_ -in $script:RetiredFiles })) {
            $changes[(Join-Path $paths.Target $relative)] = $null
        }
    }
    $descriptor = [IO.File]::ReadAllText((Join-Path $Payload 'descriptor.mod')) + "path=`"$($paths.Target.Replace('\','/'))`"`n"
    if ($paths.Target.Contains('"')) { throw 'The descriptor does not support this path.' }
    $changes[$paths.Descriptor] = [Text.Encoding]::UTF8.GetBytes($descriptor)
    $configBytes = if ($added) { ConvertTo-DevBytes $config } elseif ($configHash) { [IO.File]::ReadAllBytes($paths.Config) } else { ConvertTo-DevBytes $config }
    if ($added -or -not $configHash) { $changes[$paths.Config] = $configBytes }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $newReceipt = [ordered]@{
            schema=1; owner=$script:DevId; user_dir=$paths.Root; game_root=$game; files=$hashes
            descriptor_hash=([BitConverter]::ToString($sha.ComputeHash($changes[$paths.Descriptor])).Replace('-',''))
            original_config=$configBefore; restore_exact=$true; added_activation=$added
            config_hash=([BitConverter]::ToString($sha.ComputeHash([byte[]]$configBytes)).Replace('-',''))
        }
        if ($receipt) {
            $newReceipt.original_config = $receipt.original_config
            $newReceipt.restore_exact = $receipt.restore_exact -and ($configHash -eq $receipt.config_hash)
            $newReceipt.added_activation = $receipt.added_activation -or $added
        }
        $changes[$paths.Receipt] = ConvertTo-DevBytes $newReceipt
        Invoke-DevTransaction $changes
    } finally { $sha.Dispose() }
    Write-Output "Installed and registered in dlc_load.json: $($paths.Target)"
}
function Uninstall-DevPayload([string]$UserDir) {
    $paths = Get-DevPaths $UserDir
    $receipt = Read-DevReceipt $paths
    if (-not $receipt) { Write-Output 'There is no installation of the mod to remove.'; return }
    Assert-NoLinks $paths.Config
    $configHash = Get-HashOrNull $paths.Config
    $changes = [ordered]@{}
    foreach ($relative in $receipt.files.PSObject.Properties.Name) { $changes[(Join-Path $paths.Target $relative)] = $null }
    $changes[$paths.Descriptor] = $null
    if ($receipt.restore_exact -and $configHash -eq $receipt.config_hash) {
        $changes[$paths.Config] = if ($null -ne $receipt.original_config) { [Convert]::FromBase64String($receipt.original_config) } else { $null }
    } elseif ($configHash -and $receipt.added_activation) {
        $config = Read-DevConfig $paths.Config
        $entry = "mod/$script:DevId.mod"
        if (@($config.enabled_mods) -contains $entry) {
            $config.enabled_mods = @($config.enabled_mods | Where-Object { $_ -ne $entry })
            $changes[$paths.Config] = ConvertTo-DevBytes $config
        }
    }
    $changes[$paths.Receipt] = $null
    Invoke-DevTransaction $changes
    # Solo directorios conocidos vacíos; nunca un borrado recursivo del destino.
    $eventDirs = @($script:EventFiles | Where-Object { ($_.StartsWith('gui/') -or $_.StartsWith('localization/')) } | ForEach-Object { Split-Path $_ -Parent } | Sort-Object -Unique | Sort-Object Length -Descending)
    foreach ($relative in @($eventDirs) + @('common/customizable_localization','common','aac-runtime/companion/__pycache__','aac-runtime/companion','aac-runtime/mod','aac-runtime','gui','localization','')) {
        $dir = if ($relative) { Join-Path $paths.Target $relative } else { $paths.Target }
        Assert-NoLinks $dir
        if ((Test-Path -LiteralPath $dir) -and -not @(Get-ChildItem -LiteralPath $dir -Force).Count) { [IO.Directory]::Delete($dir) }
    }
    Write-Output 'Installation removed. Other files, saved games and logs are kept.'
}

# 0.5.2: un ck3.exe que Windows no termina de liberar (0 identificadores, sin ventana, unos 60 KB) no es un
# juego abierto: taskkill /F lo rechaza con acceso denegado y no aparece en el Administrador de tareas. Las
# comprobaciones de «CK3 abierto» solo cuentan procesos con identificadores abiertos.
function Get-RunningCk3 {
    @(Get-Process ck3 -ErrorAction SilentlyContinue | Where-Object { $_.HandleCount -gt 0 })
}
