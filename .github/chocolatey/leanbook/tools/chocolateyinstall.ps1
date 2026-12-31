$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$appDir = Join-Path $toolsDir 'LeanBook-v0.3.0-windows-x64'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    url64bit       = 'https://github.com/abooodbah/leanbook/releases/download/v0.3.0/LeanBook-v0.3.0-windows-x64.zip'
    checksum64     = '2e4999b27e6dd7293b2bd78200bb94eb078684f2cc2d872491506d3cb76be54d'
    checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# The ZIP carries a per-user installer for manual use. Chocolatey manages this
# copy, so the installer is removed to keep it from being run by mistake.
Remove-Item (Join-Path $appDir 'installer'), (Join-Path $appDir 'INSTALL.txt') -Recurse -Force -ErrorAction SilentlyContinue

# Mark the reader as a GUI program so its shim returns at once.
New-Item -ItemType File -Force -Path (Join-Path $appDir 'LeanBook.exe.gui') | Out-Null

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanBook.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath (Join-Path $appDir 'LeanBook.exe') -WorkingDirectory $appDir
