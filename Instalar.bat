@echo off
setlocal
cd /d "%~dp0"
title Instalador de FrameForge Studio
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0Instalador\install.ps1" -SourcePath "%~dp0"
if errorlevel 1 (
  echo.
  echo La instalacion no pudo completarse. Consulta el registro mostrado por el instalador.
  pause
)
