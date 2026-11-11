@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Empirical Latency & FPS Profiler
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo Executing automated 50-frame perception latency benchmark...
echo.

"%PYTHON_EXE%" scripts\benchmark_perception.py 50

echo.
pause
