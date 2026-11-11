@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo   Autonomous Perception Stack - Complete Multi-Scenario Showcase
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo Executing automated evaluation across Highway, Potholes, Curves, Intersections, and Night scenes...
echo.

"%PYTHON_EXE%" scripts\demo_all_scenarios.py

echo.
echo ======================================================================
echo Launching Interactive Visual Evaluation Dashboard in Web Browser...
echo ======================================================================
start "" "%~dp0results\evaluation_dashboard.html"

echo.
pause
