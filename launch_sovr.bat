@echo off
REM SOVR GUI Launcher for Windows
REM ==============================

title SOVR - Self-Optimizing Versioning Repository

echo.
echo     ███████╗ ██████╗ ██╗   ██╗██████╗
echo     ██╔════╝██╔═══██╗██║   ██║██╔══██╗
echo     ███████╗██║   ██║██║   ██║██████╔╝
echo     ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗
echo     ███████║╚██████╔╝ ╚████╔╝ ██║  ██║
echo     ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝
echo.
echo     Self-Optimizing Versioning Repository
echo     AI Development Agent v0.1.0
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11+ and try again.
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Launch the GUI
echo Starting SOVR GUI...
echo.
python sovr_gui.py %*

REM If the GUI exits with an error, pause to show the error
if errorlevel 1 (
    echo.
    echo GUI exited with an error. Press any key to close.
    pause >nul
)
