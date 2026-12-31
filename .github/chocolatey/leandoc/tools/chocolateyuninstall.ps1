$ErrorActionPreference = 'Stop'

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanDoc.lnk'
if (Test-Path $shortcut) {
    Remove-Item $shortcut -Force
}
