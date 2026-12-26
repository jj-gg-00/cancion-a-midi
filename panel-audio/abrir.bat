@echo off
title Panel de audio
set "RAIZ=%~dp0.."
set "FALTA="
for %%M in (yt-dlp-audio bs-roformer-sw pistas-a-midi) do if not exist "%RAIZ%\%%M\instalado.ok" set "FALTA=1"
if defined FALTA call "%RAIZ%\instalar.bat" -SinAcceso || (pause & exit /b 1)
"%RAIZ%\yt-dlp-audio\env\Scripts\python.exe" "%~dp0servidor.py" %*
if errorlevel 1 pause
