# Instala el monitor del Kindle en esta PC. Ejecutar como administrador, desde esta carpeta:
#   powershell -ExecutionPolicy Bypass -File instalar.ps1
# Hace tres cosas: instala psutil y pillow, abre el puerto 8765 solo para la red local
# y deja el monitor arrancando con Windows (sin ventana).
$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw "Falta Python 3: instalalo con  winget install Python.Python.3.13  y volve a correr esto." }
& $py -m pip install --user --quiet psutil pillow

if (-not (Get-NetFirewallRule -DisplayName "Kindle monitor (8765)" -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName "Kindle monitor (8765)" -Direction Inbound -Action Allow `
    -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -Profile Any | Out-Null
}

$pyw = Join-Path (Split-Path $py) "pythonw.exe"
$vbs = Join-Path ([Environment]::GetFolderPath("Startup")) "kindle-monitor.vbs"
"CreateObject(""WScript.Shell"").Run """"""$pyw"""" """"$aqui\server.py"""" 8765"", 0, False" | Out-File $vbs -Encoding ascii
Start-Process $pyw -ArgumentList "`"$aqui\server.py`" 8765" -WindowStyle Hidden

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -in 'Dhcp','Manual' -and $_.InterfaceAlias -notmatch 'vEthernet|Loopback' } | Select-Object -First 1).IPAddress
Write-Host "Listo. En el Kindle abri:  http://${ip}:8765/"
Write-Host "Para ver temperatura de CPU y GPU en detalle: instala LibreHardwareMonitor, abrilo como admin y activa Options > Remote Web Server > Run."
