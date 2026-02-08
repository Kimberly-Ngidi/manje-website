# Manje Development Server Runner
# This script activates the virtual environment and runs the Django development server

Write-Host "🚀 Starting Manje Development Server..." -ForegroundColor Cyan

# Navigate to the project directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Activate virtual environment
$venvPath = "..\.venv\Scripts\Activate.ps1"
if (Test-Path $venvPath) {
    Write-Host "✅ Activating virtual environment..." -ForegroundColor Green
    & $venvPath
} else {
    Write-Host "⚠️  Virtual environment not found at $venvPath" -ForegroundColor Yellow
    Write-Host "Please ensure the virtual environment exists or install dependencies manually." -ForegroundColor Yellow
}

# Run the Django development server
Write-Host "🌐 Starting Django server on http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host ""

python manage.py runserver
