@echo off
setlocal EnableDelayedExpansion

:: 1. Navigate strictly to the directory where this batch script lives
cd /d "%~dp0"

echo ======================================================================
echo    Autonomous Road Perception and Hazard Detection System [YOLO26]
echo ======================================================================
echo.

:: 2. Locate Virtual Environment Python
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual environment Python was not found at:
    echo         "%PYTHON_EXE%"
    echo.
    echo Please ensure the .venv folder is located in the project directory:
    echo         %~dp0
    echo.
    pause
    exit /b 1
)

:: 3. Validate Python executable and core imports
echo [1/3] Verifying Python runtime and core libraries...
"%PYTHON_EXE%" -c "import cv2, torch, ultralytics, numpy; print('    -> Python runtime and ML dependencies OK')" 2>nul
if errorlevel 1 (
    echo [ERROR] Core ML libraries failed to import in the virtual environment.
    echo Running detailed diagnostic...
    "%PYTHON_EXE%" -c "import cv2; print('OpenCV: OK'); import torch; print('PyTorch: OK'); import ultralytics; print('Ultralytics: OK')"
    echo.
    pause
    exit /b 1
)

:: 4. Validate sample video input existence
if not "%~1"=="" (
    set "VIDEO_SOURCE=%~1"
    echo [INFO] Ingesting video via drag-and-drop / argument: "!VIDEO_SOURCE!"
) else (
    set "VIDEO_SOURCE=%~dp0data\videos\sample3.mp4"
)

if not exist "!VIDEO_SOURCE!" (
    echo [WARNING] Video source not found at:
    echo           "!VIDEO_SOURCE!"
    echo Searching for alternate sample videos...
    if exist "%~dp0data\videos\sample2.mp4" (
        set "VIDEO_SOURCE=%~dp0data\videos\sample2.mp4"
        echo Using fallback video: sample2.mp4
    ) else if exist "%~dp0data\videos\sample.mp4" (
        set "VIDEO_SOURCE=%~dp0data\videos\sample.mp4"
        echo Using fallback video: sample.mp4
    ) else (
        echo [ERROR] No sample videos found in data\videos\ directory.
        pause
        exit /b 1
    )
)

:: 5. Launch Full Perception Pipeline
echo [2/3] Input video: %VIDEO_SOURCE%
echo [3/3] Launching interactive real-time perception pipeline...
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

"%PYTHON_EXE%" src\main.py --source "%VIDEO_SOURCE%" --enable-lanes --enable-road --enable-damage

set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo [INFO] Demo completed cleanly.
) else (
    echo [ERROR] Pipeline stopped with error code: %EXIT_CODE%
)

echo.
pause
exit /b %EXIT_CODE%
