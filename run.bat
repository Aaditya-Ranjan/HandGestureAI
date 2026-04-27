@echo off
echo ============================================
echo   Hand Gesture AI System - Setup ^& Run
echo ============================================
echo.

echo [1/3] Checking Python...
python --version 2>nul
if errorlevel 1 (
    echo ERROR: Python not found! Install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

echo.
echo [2/3] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo [3/3] Starting application...
echo.
python main.py

pause
