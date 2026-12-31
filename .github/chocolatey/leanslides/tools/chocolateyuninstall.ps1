$ErrorActionPreference = 'Stop'

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanSlides.lnk'
if (Test-Path $shortcut) {
    Remove-Item $shortcut -Force
}
