@echo off
echo Adding Windows Firewall rule for CouchRemote (port 8787, Private Wi-Fi only)...
netsh advfirewall firewall add rule name="CouchRemote (Port 8787)" dir=in action=allow protocol=TCP localport=8787 profile=private
echo.
echo Done! You only need to run this once (Right-click - Run as Administrator if needed).
pause
