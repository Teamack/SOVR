@echo off
REM SOVR GUI Launcher for Windows
REM ==============================

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11+ and try again.
    pause
    exit /b 1
)

REM Launch the GUI without console window using pythonw
REM The .pyw file extension tells Windows to use pythonw.exe
start "" pythonw sovr_gui.pyw %*
