#!/usr/bin/env pwsh
# ReviveAI — Local Backend Startup Script (Windows PowerShell)
# Run: .\start_local.ps1

Write-Host "🚀 Starting ReviveAI Backend (Local Dev)" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor DarkGray

# Navigate to backend dir
Set-Location "$PSScriptRoot\backend"

# Check Python
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python not found. Install Python 3.11+."
    exit 1
}

# Create virtualenv if not exists
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
}

# Activate
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt -q

# Copy .env if backend doesn't have one
if (-not (Test-Path ".env")) {
    Write-Host "Copying .env from project root..." -ForegroundColor Yellow
    Copy-Item "..\\.env" -Destination ".env"
}

Write-Host ""
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Make sure PostgreSQL is running on localhost:5432" -ForegroundColor Yellow
Write-Host "Make sure Redis is running on localhost:6379" -ForegroundColor Yellow
Write-Host ""
Write-Host "Starting FastAPI server..." -ForegroundColor Cyan
Write-Host "  API:  http://localhost:8000" -ForegroundColor White
Write-Host "  Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "  WS:   ws://localhost:8000/ws/dashboard" -ForegroundColor White
Write-Host ""

# Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
