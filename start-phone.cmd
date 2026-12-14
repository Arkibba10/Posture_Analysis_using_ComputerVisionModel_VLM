@echo off
rem Phone mode: serve the app over HTTPS to phones on the same Wi-Fi.
rem Double-click this instead of start.cmd, open the printed https:// address
rem on the phone, and install the one-time certificate (see START_HERE.txt).
rem HTTPS is required because iPhone Safari only allows the camera on a
rem secure origin with a trusted certificate.
setlocal
cd /d "%~dp0"
set "FORMA_HOST=0.0.0.0"
set "FORMA_HTTPS=1"
call "%~dp0start.cmd"
