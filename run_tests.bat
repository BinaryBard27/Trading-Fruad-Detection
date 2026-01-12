@echo off
echo ========================================
echo   Trading Fraud Detection - Run Tests
echo ========================================
echo.

REM Navigate to the project root directory
cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo Running pytest tests...
echo ========================================
echo.

REM Navigate to backend and run tests
cd backend
python -m pytest tests/ -v --tb=short

echo.
echo ========================================
echo Tests completed!
echo ========================================
echo.

pause
