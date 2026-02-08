@echo off
REM Manje Development Server Runner (Batch Script)
echo 🚀 Starting Manje Development Server...

REM Navigate to the script directory
cd /d "%~dp0"

REM Activate virtual environment
call ..\.venv\Scripts\activate.bat

REM Run the Django development server
echo 🌐 Starting Django server on http://127.0.0.1:8000
echo Press Ctrl+C to stop the server
echo.

python manage.py runserver

pause
