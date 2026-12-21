param([Parameter(Mandatory=$true)][string]$Message)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$icon = New-Object System.Windows.Forms.NotifyIcon
try {
    $icon.Icon = [System.Drawing.SystemIcons]::Information
    $icon.Visible = $true
    $icon.ShowBalloonTip(9000, "Mai", $Message, [System.Windows.Forms.ToolTipIcon]::Info)
    Start-Sleep -Seconds 10
} finally {
    $icon.Dispose()
}
