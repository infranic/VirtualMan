param(
  [int]$Port = 8787,
  [string]$Distro = "Ubuntu"
)

$ErrorActionPreference = "Stop"

$wslIp = (wsl -d $Distro hostname -I).Trim().Split(" ")[0]
if (-not $wslIp) {
  throw "Could not detect WSL IP for distro '$Distro'."
}

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=$Port 2>$null | Out-Null
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=$Port connectaddress=$wslIp connectport=$Port

$ruleName = "Duix Avatar Gateway $Port"
if (-not (Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port | Out-Null
}

Write-Host "Forwarding Windows 0.0.0.0:$Port -> WSL ${wslIp}:$Port"
