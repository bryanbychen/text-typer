@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0TextTyper.exe" (
    echo TextTyper.exe is missing from this folder.
    pause
    exit /b 1
)
start "" "%~dp0TextTyper.exe"
