$ErrorActionPreference = 'Stop'

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanBook.lnk'
if (Test-Path $shortcut) {
    Remove-Item $shortcut -Force
}
