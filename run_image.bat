@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Static Image Analysis [YOLO26]
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

:: 3. Validate sample image input existence (Drag-and-Drop or Default)
if not "%~1"=="" (
    set "IMAGE_SOURCE=%~1"
    echo [INFO] Ingesting image via drag-and-drop / argument: "!IMAGE_SOURCE!"
) else (
    set "IMAGE_SOURCE=%~dp0data\images\test.jpg"
)

if not exist "!IMAGE_SOURCE!" (
    echo [ERROR] Target image not found: "!IMAGE_SOURCE!"
    pause
    exit /b 1
)

echo [1/2] Input image: %IMAGE_SOURCE%
echo [2/2] Launching multi-layer perception analysis on static scene...
echo.
echo Press any key in the image window, or close it, to finish.
echo.

"%PYTHON_EXE%" src\main.py --source "%IMAGE_SOURCE%" --enable-lanes --enable-road --enable-dividers --enable-intersections --enable-damage

echo.
pause
