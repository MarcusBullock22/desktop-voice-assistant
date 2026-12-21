@echo off
setlocal
cd /d "%~dp0.." || goto failed
if exist ".venv\Scripts\python.exe" goto check
py -3.12 -m venv .venv || goto failed
:check
if not exist ".venv\web.txt" goto install
fc /b dependencies\web.txt .venv\web.txt >nul
if not errorlevel 1 goto run
:install
".venv\Scripts\python.exe" -m pip install -r dependencies\web.txt || goto failed
copy /y dependencies\web.txt .venv\web.txt >nul
:run
if exist "%USERPROFILE%\.mai\credentials.xml" (
  powershell.exe -NoProfile -Command "& .\scripts\credentials.ps1 -Action Load; if (-not $?) {exit 1}; & .\.venv\Scripts\python.exe -m mai; exit $LASTEXITCODE"
  if errorlevel 1 goto failed
  exit /b 0
)
".venv\Scripts\python.exe" -m mai
if errorlevel 1 goto failed
exit /b 0
:failed
echo Mai could not start. Check Python 3.12 and the error above.
pause
exit /b 1
