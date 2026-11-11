@echo off
setlocal EnableDelayedExpansion

:: Navigate strictly to project root
cd /d "%~dp0"

set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

"%PYTHON_EXE%" scripts\system_health_check.py

pause
