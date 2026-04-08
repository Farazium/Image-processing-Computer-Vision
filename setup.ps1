# Setup Script for AI-Driven Adaptive Traffic Signal System
# This script creates a virtual environment and installs all dependencies

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Traffic Signal System - Setup Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get the script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# Check Python installation
Write-Host "[1/5] Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "[2/5] Creating virtual environment..." -ForegroundColor Yellow
$venvPath = Join-Path $ScriptDir "venv"

if (Test-Path $venvPath) {
    Write-Host "  Virtual environment already exists. Skipping creation." -ForegroundColor Yellow
} else {
    python -m venv venv
    Write-Host "  Created: $venvPath" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "[3/5] Activating virtual environment..." -ForegroundColor Yellow
$activateScript = Join-Path $venvPath "Scripts\Activate.ps1"

if (Test-Path $activateScript) {
    . $activateScript
    Write-Host "  Activated successfully" -ForegroundColor Green
} else {
    Write-Host "  ERROR: Could not find activation script" -ForegroundColor Red
    exit 1
}

# Upgrade pip
Write-Host ""
Write-Host "[4/5] Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet
Write-Host "  Pip upgraded successfully" -ForegroundColor Green

# Install requirements
Write-Host ""
Write-Host "[5/5] Installing dependencies..." -ForegroundColor Yellow
Write-Host "  This may take a few minutes..." -ForegroundColor Gray

pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host "  Dependencies installed successfully" -ForegroundColor Green
} else {
    Write-Host "  ERROR: Failed to install some dependencies" -ForegroundColor Red
    exit 1
}

# Create output directory
$outputDir = Join-Path $ScriptDir "output"
if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir | Out-Null
    Write-Host ""
    Write-Host "Created output directory: $outputDir" -ForegroundColor Gray
}

# Create .env file from example if not exists
$envFile = Join-Path $ScriptDir ".env"
$envExample = Join-Path $ScriptDir ".env.example"
if (-not (Test-Path $envFile) -and (Test-Path $envExample)) {
    Copy-Item $envExample $envFile
    Write-Host "Created .env file from .env.example" -ForegroundColor Gray
}

# Print success message
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "To activate the environment, run:" -ForegroundColor Cyan
Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host ""
Write-Host "To run the system:" -ForegroundColor Cyan
Write-Host "  python main.py              # Use webcam" -ForegroundColor White
Write-Host "  python main.py --help       # Show all options" -ForegroundColor White
Write-Host ""
Write-Host "For Kafka integration, update .env with your Confluent Cloud credentials."
Write-Host ""
