@echo off
cd /d "%~dp0"
echo Opening Autonomous Perception Interactive Evaluation Dashboard...
start "" "%~dp0results\evaluation_dashboard.html"
exit /b 0
