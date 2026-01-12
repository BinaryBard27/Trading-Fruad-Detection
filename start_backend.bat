@echo off
echo ========================================
echo   Trading Fraud Detection - Backend
echo ========================================
echo.

REM Navigate to the project root directory
cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo WARNING: Virtual environment not found. Using system Python.
)

echo.
echo Starting FastAPI Backend Server...
echo API Documentation: http://localhost:8000/docs
echo Health Check: http://localhost:8000/health
echo.
echo Press Ctrl+C to stop the server.
echo ========================================
echo.

REM Navigate to backend directory and start uvicorn
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
