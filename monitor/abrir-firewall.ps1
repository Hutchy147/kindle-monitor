# Ejecutar UNA vez como administrador: deja entrar al Kindle al puerto 8765, solo desde la red local.
New-NetFirewallRule -DisplayName "Kindle monitor (8765)" -Direction Inbound -Action Allow `
  -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -Profile Any | Out-Null
Write-Host "Listo: puerto 8765 abierto para la red local."
