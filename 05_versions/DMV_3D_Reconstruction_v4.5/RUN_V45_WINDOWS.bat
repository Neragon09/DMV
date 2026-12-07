@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
py -3 06_pipeline\run_v45.py
if errorlevel 1 exit /b 1
pause
