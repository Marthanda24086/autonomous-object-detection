@echo off
setlocal EnableDelayedExpansion

:: Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Batch Dataset Processor [YOLO26]
echo ======================================================================
echo.

set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

if not "%~1"=="" (
    set "TARGET_FOLDER=%~1"
    echo [INFO] Ingesting folder via drag-and-drop / argument: "!TARGET_FOLDER!"
) else (
    set "TARGET_FOLDER=%~dp0data\images"
)

"%PYTHON_EXE%" scripts\batch_media_processor.py "!TARGET_FOLDER!"

echo.
pause
