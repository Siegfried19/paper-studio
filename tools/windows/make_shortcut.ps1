# Put a "论文工作台" shortcut with the program's icon on the desktop (run once per computer):
#   powershell -ExecutionPolicy Bypass -File tools\windows\make_shortcut.ps1 [-Name 名字]
# Saved as UTF-8 with BOM so that Windows PowerShell 5.1 reads the Chinese name right.
param([string]$Name = '论文工作台')

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) "$Name.lnk"

# Windows caches a shortcut's icon by the icon file's path, so a redrawn icon at the same path keeps
# showing the old picture. Copy the icon to a name that carries its hash: a new picture is a new path.
$icons = Join-Path $env:LOCALAPPDATA 'paper-studio'
New-Item -ItemType Directory -Force $icons | Out-Null
$hash = (Get-FileHash -Algorithm SHA256 "$root\web\favicon.ico").Hash.Substring(0, 10).ToLower()
$icon = Join-Path $icons "icon-$hash.ico"
if (-not (Test-Path $icon)) { Copy-Item "$root\web\favicon.ico" $icon }
Get-ChildItem $icons -Filter 'icon-*.ico' | Where-Object { $_.FullName -ne $icon } | Remove-Item -ErrorAction SilentlyContinue

if (Test-Path $lnk) { Remove-Item $lnk }
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut($lnk)
$s.TargetPath = "$env:SystemRoot\System32\wscript.exe"
$s.Arguments = "`"$root\tools\windows\start.vbs`""
$s.WorkingDirectory = $root
$s.IconLocation = "$icon,0"
$s.Description = 'Paper Studio'
$s.Save()
Write-Output "shortcut: $lnk"
