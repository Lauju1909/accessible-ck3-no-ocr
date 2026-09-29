param(
    [string]$UserDir,
    [string]$Report
)
$ErrorActionPreference = 'Stop'
if (-not $UserDir) {
    $documents = [Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments)
    if (-not $documents) { throw 'Windows no pudo resolver Documentos.' }
    $UserDir = Join-Path $documents 'Paradox Interactive/Crusader Kings III'
}
$python = (Get-Command python -ErrorAction Stop).Source
$arguments = @('-B', (Join-Path $PSScriptRoot 'check_bookmark_collections_probe.py'), '--user-dir', $UserDir)
if ($Report) { $arguments += @('--report', $Report) }
& $python @arguments
exit $LASTEXITCODE
