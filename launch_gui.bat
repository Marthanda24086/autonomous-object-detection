@echo off
title Autonomous Road Perception Control Center [YOLO26]
cd /d "%~dp0"
echo ====================================================================
echo  Autonomous Road Perception & Hazard Detection System [YOLO26]
echo  Launching Interactive Desktop Control Center...
echo ====================================================================
.\.venv\Scripts\python.exe scripts\gui_launcher.py
pause
