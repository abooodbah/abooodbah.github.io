$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$appDir = Join-Path $toolsDir 'LeanRows-v0.12.0-windows-x64-unsigned'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    url64bit       = 'https://github.com/abooodbah/leanrows/releases/download/v0.12.0/LeanRows-v0.12.0-windows-x64-unsigned.zip'
    checksum64     = '7b60cb6a1b299b0031f4ab1dadd926730be889f4155823ee343683f56db7edff'
    checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# The ZIP carries a per-user installer for manual use. Chocolatey manages this
# copy, so the installer is removed to keep it from being run by mistake.
Remove-Item (Join-Path $appDir 'install.ps1'), (Join-Path $appDir 'uninstall.ps1') -Recurse -Force -ErrorAction SilentlyContinue

# Mark the viewer as a GUI program so its shim returns at once.
New-Item -ItemType File -Force -Path (Join-Path $appDir 'leanrows.exe.gui') | Out-Null

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanRows.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath (Join-Path $appDir 'leanrows.exe') -WorkingDirectory $appDir
