$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$appDir = Join-Path $toolsDir 'LeanSlides-v0.4.0-windows-x64'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    url64bit       = 'https://github.com/abooodbah/leanslides/releases/download/v0.4.0/LeanSlides-v0.4.0-windows-x64.zip'
    checksum64     = '21811735b7c1833c2af67fb639c2a0ee24cc6433610e729c4561633735998153'
    checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# The ZIP carries a per-user installer for manual use. Chocolatey manages this
# copy, so the installer is removed to keep it from being run by mistake.
Remove-Item (Join-Path $appDir 'installer'), (Join-Path $appDir 'INSTALL.txt') -Recurse -Force -ErrorAction SilentlyContinue

# Mark the viewer as a GUI program so its shim returns at once.
New-Item -ItemType File -Force -Path (Join-Path $appDir 'LeanSlides.exe.gui') | Out-Null

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanSlides.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath (Join-Path $appDir 'LeanSlides.exe') -WorkingDirectory $appDir
