@echo off
setlocal
cd /d "%~dp0"
REM Hands-on AX example runner (Windows).
REM   run_book_runner.bat               first run creates .venv_runner and installs packages
REM   run_book_runner.bat --port 9000   use another port

set "VPY=.venv_runner\Scripts\python.exe"
if exist "%VPY%" goto have_venv
echo [1/3] Finding Python 3.12
set "PYEXE="
py -3.12 -c "import sys" >nul 2>&1 && set "PYEXE=py -3.12"
if not defined PYEXE python -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1 && set "PYEXE=python"
if not defined PYEXE (
  echo     Python 3.12 not found. Install Python 3.12 from python.org and run this file again.
  goto end
)
echo [2/3] Creating virtual environment .venv_runner with %PYEXE%
%PYEXE% -m venv .venv_runner
if not exist "%VPY%" (
  echo     Could not create .venv_runner
  goto end
)

:have_venv
"%VPY%" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
if errorlevel 1 (
  echo     .venv_runner was made with a Python other than 3.12. Delete the .venv_runner folder and run this file again.
  goto end
)
if exist ".venv_runner\installed.txt" fc /b requirements.txt .venv_runner\installed.txt >nul 2>&1 && goto run
echo [3/3] Installing packages - first run only. Progress is shown below.
set "PYTHONUTF8=1"
"%VPY%" runner\install.py
if errorlevel 1 (
  echo     Package install failed. See logs\install.log
  goto end
)
copy /y requirements.txt .venv_runner\installed.txt >nul

:run
echo.
echo Starting the example runner. If no browser opens, go to http://127.0.0.1:8765
echo Press Ctrl+C in this window to stop.
set "PYTHONUTF8=1"
"%VPY%" runner\server.py %*

:end
pause
