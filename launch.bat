@echo off
REM Strata Agent One-Click Launcher for non-technical users
REM No terminal needed - just double click this file

echo Starting Strata Agent GUI...
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Please install Python 3.11+ and try again.
    pause
    exit /b 1
)

REM Start GUI
python "D:\agent\gui.py"

if errorlevel 1 (
    echo Failed to start GUI.
    pause
)
