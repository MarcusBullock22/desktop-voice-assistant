# Run independently of the web server so closing the tray never stops a paired phone.
param([uri]$Address = "http://127.0.0.1:8765/")
$ErrorActionPreference = "Stop"
if (!$Address.IsAbsoluteUri -or (!$Address.IsLoopback -and $Address.Scheme -ne "https") -or $Address.Scheme -notin @("https","http")) {
    throw "Use the local server URL or the private HTTPS address."
}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
function Show-Mai {
    $edge = Join-Path ${env:ProgramFiles(x86)} "Microsoft\Edge\Application\msedge.exe"
    if (Test-Path $edge) {
        Start-Process $edge -ArgumentList @("--app=$($Address.AbsoluteUri)", "--window-size=440,760")
    } else {
        Start-Process $Address.AbsoluteUri
    }
}
$tray = New-Object System.Windows.Forms.NotifyIcon
$menu = New-Object System.Windows.Forms.ContextMenuStrip
try {
    $tray.Icon = [System.Drawing.SystemIcons]::Application
    $tray.Text = "Mai"
    $menu.Items.Add("Open Mai").add_Click({ Show-Mai })
    $menu.Items.Add("Exit tray").add_Click({ [System.Windows.Forms.Application]::ExitThread() })
    $tray.ContextMenuStrip = $menu
    $tray.add_DoubleClick({ Show-Mai })
    $tray.Visible = $true
    [System.Windows.Forms.Application]::Run()
} finally {
    $tray.Visible = $false
    $tray.Dispose()
    $menu.Dispose()
}
