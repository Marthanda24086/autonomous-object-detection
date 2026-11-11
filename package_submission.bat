@echo off
title Autonomous Road Perception - Academic Submission Packager
cd /d "%~dp0"
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo Packaging all thesis documents, presentation slides, diagrams, and evaluation reports...
echo.
"%PYTHON_EXE%" scripts\package_submission.py
echo.
pause
