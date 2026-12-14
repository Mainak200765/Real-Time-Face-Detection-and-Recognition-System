@echo off
cd /d "%~dp0"
py -3.12 -V >nul 2>&1
if errorlevel 1 (
  python setup_check.py %*
) else (
  py -3.12 setup_check.py %*
)
if errorlevel 1 pause
