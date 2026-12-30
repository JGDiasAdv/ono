@echo off
title Instalar o ONO
cd /d "%~dp0"
if not exist "%~dp0instalar.ps1" (
  echo Extraia o arquivo zip inteiro antes de instalar.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
echo.
pause
