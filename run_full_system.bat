@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to project root
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Perception Stack - Full 12-Layer Academic Demo [YOLO26]
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at: "%PYTHON_EXE%"
    pause
    exit /b 1
)

:: 3. Validate sample video input existence (Drag-and-Drop or Default)
if not "%~1"=="" (
    set "VIDEO_SOURCE=%~1"
    echo [INFO] Ingesting video via drag-and-drop / argument: "!VIDEO_SOURCE!"
) else (
    set "VIDEO_SOURCE=%~dp0data\videos\sample3.mp4"
)

if not exist "!VIDEO_SOURCE!" (
    if exist "%~dp0data\videos\sample2.mp4" (
        set "VIDEO_SOURCE=%~dp0data\videos\sample2.mp4"
    ) else if exist "%~dp0data\videos\sample.mp4" (
        set "VIDEO_SOURCE=%~dp0data\videos\sample.mp4"
    ) else (
        echo [ERROR] No sample videos found in data\videos\ directory.
        pause
        exit /b 1
    )
)

echo [1/2] Input video: %VIDEO_SOURCE%
echo [2/2] Launching full perception stack (Lanes, Road, Medians, Intersections, Damage)...
echo.
echo ======================================================================
echo  INTERACTIVE KEYBOARD CONTROLS WHILE RUNNING:
echo    [SPACE] : Pause / Resume
echo    [.]     : Step Forward 1 Frame (while paused)
echo    [r]     : Rewind Video to Start
echo    [f]     : Toggle Fullscreen
echo    [s]     : Save Screenshot to results\screenshots\
echo    [q]/ESC : Exit and print final benchmark report
echo ======================================================================
echo.

"%PYTHON_EXE%" src\main.py --source "%VIDEO_SOURCE%" --enable-lanes --enable-road --enable-dividers --enable-intersections --enable-damage

echo.
pause
