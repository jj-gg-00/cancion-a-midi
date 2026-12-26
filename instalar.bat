@echo off
title Instalar el panel de audio
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" %*
set "RESULTADO=%errorlevel%"
if "%~1"=="" pause
exit /b %RESULTADO%
