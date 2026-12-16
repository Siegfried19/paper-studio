# Paper Studio on Windows: start the server if it is not running yet, then open the page.
# The desktop shortcut runs start.vbs, which runs this file without a console window.
#   -Check   start if needed, ask the server for its list of papers, print the answer; no browser.
param([switch]$Check)

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$port = 7838

function Owner {
    $c = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue }
}

function Say($text) {
    if ($Check) { Write-Output $text; return }
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show($text, 'Paper Studio') | Out-Null
}

# A real Python 3.8+: %APPDATA%\paper-studio\python.txt if it names one, else the first python.exe on
# PATH that is not the Microsoft Store stub. pythonw.exe next to it is used so that no window appears.
function FindPython {
    $cands = @()
    $pin = Join-Path $env:APPDATA 'paper-studio\python.txt'
    if (Test-Path $pin) { $cands += (Get-Content $pin -TotalCount 1).Trim() }
    $cands += Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }
    foreach ($p in $cands) {
        if (-not $p -or -not (Test-Path $p) -or $p -like '*\WindowsApps\*') { continue }
        $ok = & $p -c "import sys; print(sys.version_info >= (3, 8))" 2>$null
        if ($ok -eq 'True') { return $p }
    }
    return $null
}

$started = $null
$owner = Owner
if ($owner -and $owner.ProcessName -notmatch '^pythonw?$') {
    Say "Port $port is used by '$($owner.ProcessName)', so Paper Studio cannot start there."
    exit 1
}
if (-not $owner) {
    $py = FindPython
    if (-not $py) { Say 'No Python 3.8 or newer found. Put the full path of python.exe in %APPDATA%\paper-studio\python.txt.'; exit 1 }
    $pyw = Join-Path (Split-Path $py) 'pythonw.exe'
    if (-not (Test-Path $pyw)) { $pyw = $py }
    $started = Start-Process -PassThru -WindowStyle Hidden -FilePath $pyw -WorkingDirectory $root `
        -ArgumentList @("`"$root\server.py`"", '--no-browser', '--port', "$port")
    for ($i = 0; $i -lt 40 -and -not (Owner); $i++) { Start-Sleep -Milliseconds 250 }
    if (-not (Owner)) { Say "Paper Studio did not start. To see why, run in a terminal:  python `"$root\server.py`""; exit 1 }
}
if ($Check) {
    try { (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/api/papers").Content } catch { "error: $_" }
    exit 0
}
Start-Process "http://127.0.0.1:$port/"
