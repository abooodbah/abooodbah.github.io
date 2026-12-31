$ErrorActionPreference = 'Stop'

$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$appDir = Join-Path $toolsDir 'LeanMark-v0.14.0-windows-x64'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    url64bit       = 'https://github.com/abooodbah/leanmark/releases/download/v0.14.0/LeanMark-v0.14.0-windows-x64.zip'
    checksum64     = '73257363c03af45df098d77ccbb6dcf9b3a8c37a43bc0b34e9ffe9cee3029fe8'
    checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs

# The ZIP carries a per-user installer for manual use. Chocolatey manages this
# copy, so the installer is removed to keep it from being run by mistake.
Remove-Item (Join-Path $appDir 'installer'), (Join-Path $appDir 'INSTALL.txt') -Recurse -Force -ErrorAction SilentlyContinue

# Mark the viewer as a GUI program so its shim returns at once.
New-Item -ItemType File -Force -Path (Join-Path $appDir 'LeanMark.exe.gui') | Out-Null

$shortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'LeanMark.lnk'
Install-ChocolateyShortcut -ShortcutFilePath $shortcut -TargetPath (Join-Path $appDir 'LeanMark.exe') -WorkingDirectory $appDir
