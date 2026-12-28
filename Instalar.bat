@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "Instalador\install.ps1"
if errorlevel 1 pause
