param([ValidateSet("Save","Load","Clear")][string]$Action="Load")
$ErrorActionPreference="Stop"
$folder=Join-Path $HOME ".mai"
$path=Join-Path $folder "credentials.xml"
if ($Action -eq "Clear") { if(Test-Path $path){Remove-Item -LiteralPath $path};return }
if ($Action -eq "Save") {
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $values=@{}
    if(Test-Path $path){$values=Import-Clixml $path}
    foreach($name in @("OPENAI_API_KEY","MAI_ROUTES_KEY","TURSO_AUTH_TOKEN","MAI_DAYBOOK_WRITE_TOKEN","MAI_SHORTCUT_TOKEN","MAI_GITHUB_TOKEN","MAI_GROCERY_TOKEN")){
        $secret=Read-Host "$name (leave blank to keep)" -AsSecureString
        if($secret.Length -gt 0){$values[$name]=$secret}
    }
    $values | Export-Clixml $path
    return
}
if(Test-Path $path){
    $values=Import-Clixml $path
    foreach($name in @("OPENAI_API_KEY","MAI_ROUTES_KEY","TURSO_AUTH_TOKEN","MAI_DAYBOOK_WRITE_TOKEN","MAI_SHORTCUT_TOKEN","MAI_GITHUB_TOKEN","MAI_GROCERY_TOKEN")){
        if ($values.ContainsKey($name) -and ![Environment]::GetEnvironmentVariable($name)){
            [Environment]::SetEnvironmentVariable($name,([System.Net.NetworkCredential]::new("",$values[$name])).Password,"Process")
        }
    }
}
