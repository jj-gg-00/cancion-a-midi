@echo off
setlocal
if "%~1"=="--actualizar" goto :actualizar
if not exist "%~dp0instalado.ok" call "%~dp0..\instalar.bat" -Modulo yt-dlp-audio || (pause & exit /b 1)
"%~dp0env\Scripts\python.exe" "%~dp0descargar.py" %*
set "RESULTADO=%errorlevel%"
rem Pausa para poder leer el resultado al hacer doble clic.
if "%~1"=="" pause
exit /b %RESULTADO%

:actualizar
call "%~dp0..\instalar.bat" -Actualizar
exit /b %errorlevel%
