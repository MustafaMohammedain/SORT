@echo off
rem SORT Desktop launcher (Windows).
rem First run: creates a private Python environment in .venv-desktop and installs
rem the packages from requirements-desktop.txt. Later runs start the app directly.
setlocal
cd /d "%~dp0"

if exist ".venv-desktop\Scripts\pythonw.exe" goto run
call :setup
if errorlevel 1 goto fail

:run
start "" ".venv-desktop\Scripts\pythonw.exe" -m sort_desktop %*
exit /b 0

:setup
echo Setting up SORT Desktop (first run only, needs internet)...
set "PY="
for %%V in (3.13 3.12 3.11 3.10 3.14) do (
  if not defined PY ( py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V" )
)
if not defined PY ( python -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,14) else 1)" >nul 2>&1 && set "PY=python" )
if not defined PY (
  echo Python 3.10 to 3.13 was not found.
  echo Install Python 3.12 from https://www.python.org/downloads/ and run this file again.
  exit /b 1
)
echo Using %PY%
%PY% -m venv .venv-desktop
if errorlevel 1 exit /b 1
".venv-desktop\Scripts\python.exe" -m pip install --upgrade pip
".venv-desktop\Scripts\python.exe" -m pip install -r requirements-desktop.txt
if errorlevel 1 (
  rmdir /s /q .venv-desktop
  exit /b 1
)
exit /b 0

:fail
echo.
echo Setup failed. Read the messages above, fix the problem and run this file again.
pause
exit /b 1
