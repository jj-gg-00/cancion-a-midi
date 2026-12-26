@echo off
setlocal
if not exist "%~dp0instalado.ok" call "%~dp0..\instalar.bat" -Modulo pistas-a-midi || (pause & exit /b 1)
"%~dp0env\Scripts\python.exe" "%~dp0convertir.py" %*
set "RESULTADO=%errorlevel%"
rem Pausa para poder leer el resultado al hacer doble clic.
if "%~1"=="" pause
exit /b %RESULTADO%
