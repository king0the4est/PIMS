@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_android.ps1"
if errorlevel 1 echo Build failed. See messages above.
pause
