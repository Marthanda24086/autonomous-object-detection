@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Live Webcam Perception [YOLO26]
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo [1/2] Camera Device: 0 (Default Laptop / USB Webcam)
echo [2/2] Launching real-time interactive perception pipeline...
echo.
echo ======================================================================
echo  INTERACTIVE KEYBOARD CONTROLS WHILE RUNNING:
echo    [f]     : Toggle Fullscreen
echo    [s]     : Save Screenshot to results\screenshots\
echo    [q]/ESC : Exit and print final benchmark report
echo ======================================================================
echo.

"%PYTHON_EXE%" src\main.py --source 0 --enable-lanes --enable-road

echo.
pause
