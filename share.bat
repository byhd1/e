@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

call "%~dp0_python.bat"
if not defined PYEXE (
  echo.
  echo [ERROR] Python 3.10+ was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add to PATH".
  echo.
  pause
  exit /b 1
)

%PYEXE% "%~dp0run.py" share

echo.
pause
