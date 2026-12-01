@echo off
rem ============================================================
rem  Push latest config / src to GitHub and trigger a rebuild.
rem  Usage: double-click this file.
rem ============================================================
chcp 65001 >nul
setlocal
cd /d "%~dp0.."

set "PS=powershell.exe"
where pwsh >nul 2>nul && set "PS=pwsh.exe"

%PS% -NoProfile -ExecutionPolicy Bypass -File "%~dp0push_update.ps1"
echo.
pause
