@echo off
REM Setup Script for AI-Driven Adaptive Traffic Signal System (Windows CMD)
REM This script creates a virtual environment and installs all dependencies

echo ========================================
echo  Traffic Signal System - Setup Script
echo ========================================
echo.

REM Check Python installation
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo   ERROR: Python not found. Please install Python 3.8+
    exit /b 1
)
python --version

REM Create virtual environment
echo.
echo [2/5] Creating virtual environment...
if exist "venv" (
    echo   Virtual environment already exists. Skipping creation.
) else (
    python -m venv venv
    echo   Created: venv
)

REM Activate virtual environment
echo.
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo   Activated successfully

REM Upgrade pip
echo.
echo [4/5] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo   Pip upgraded successfully

REM Install requirements
echo.
echo [5/5] Installing dependencies...
echo   This may take a few minutes...
pip install -r requirements.txt

if errorlevel 1 (
    echo   ERROR: Failed to install some dependencies
    exit /b 1
)
echo   Dependencies installed successfully

REM Create output directory
if not exist "output" mkdir output
echo Created output directory

REM Create .env file
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo Created .env file from .env.example
    )
)

echo.
echo ========================================
echo  Setup Complete!
echo ========================================
echo.
echo To activate the environment, run:
echo   venv\Scripts\activate.bat
echo.
echo To run the system:
echo   python main.py              # Use webcam
echo   python main.py --help       # Show all options
echo.
echo For Kafka integration, update .env with your Confluent Cloud credentials.
echo.

pause
