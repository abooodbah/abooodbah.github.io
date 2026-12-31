$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$appDir = Join-Path $toolsDir 'LeanDoc-v0.8.0-windows-x64'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    url64bit       = 'https://github.com/abooodbah/leandoc/releases/download/v0.8.0/LeanDoc-v0.8.0-windows-x64.zip'
    checksum64     = 'ea37b77a828e77a72fe2ce314473b09ad646a56859697731d909e6ba65ae3718'
    checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# The ZIP carries a per-user installer for manual use. Chocolatey manages this
# copy, so the installer is removed to keep it from being run by mistake.
Remove-Item (Join-Path $appDir 'installer'), (Join-Path $appDir 'INSTALL.txt') -Recurse -Force -ErrorAction SilentlyContinue

# Mark the viewer as a GUI program so its shim returns at once.
New-Item -ItemType File -Force -Path (Join-Path $appDir 'LeanDoc.exe.gui') | Out-Null

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanDoc.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath (Join-Path $appDir 'LeanDoc.exe') -WorkingDirectory $appDir
