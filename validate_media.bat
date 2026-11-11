@echo off
setlocal EnableDelayedExpansion

:: Navigate to project directory
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Media Ingestion Validator [YOLO26]
echo ======================================================================
echo.

set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

if not "%~1"=="" (
    set "TARGET_MEDIA=%~1"
    echo [INFO] Ingesting media via drag-and-drop / argument: "!TARGET_MEDIA!"
) else (
    set "TARGET_MEDIA=%~dp0data\videos\sample3.mp4"
)

"%PYTHON_EXE%" scripts\validate_media.py "!TARGET_MEDIA!"

echo.
pause
