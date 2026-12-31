$ErrorActionPreference = 'Stop'

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanMark.lnk'
if (Test-Path $shortcut) {
    Remove-Item $shortcut -Force
}
