$ErrorActionPreference = 'Stop'

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanRows.lnk'
if (Test-Path $shortcut) {
    Remove-Item $shortcut -Force
}
