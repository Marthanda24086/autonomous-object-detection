@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - 114-Unit QA Validation Suite
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo [1/1] Executing PyTest test matrix across all 27 perception modules...
echo.

"%PYTHON_EXE%" -m pytest tests\ -v

echo.
echo ======================================================================
echo  Validation run completed. Review test pass counts above.
echo ======================================================================
pause
