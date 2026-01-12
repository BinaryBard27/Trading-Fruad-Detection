@echo off
echo ========================================
echo   Integration Tests - Complete Flow
echo ========================================
echo.
echo This will test the complete system:
echo   1. User login (admin/admin123)
echo   2. Create a trade
echo   3. View fraud alerts
echo   4. Check dashboard stats
echo   5. Analyze trade without saving
echo.
echo ========================================
echo.
echo IMPORTANT: Backend must be running!
echo   Run start_backend.bat first
echo.
echo ========================================
echo.

pause

REM Navigate to the project root directory
cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
    echo.
)

REM Check if backend is running
echo Checking if backend is running...
curl -s http://localhost:8000/health > nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ❌ ERROR: Backend is not running!
    echo.
    echo Please start the backend first:
    echo   Double-click start_backend.bat
    echo.
    pause
    exit /b 1
)
echo ✅ Backend is running!
echo.

REM Run integration tests
echo ========================================
echo   Running Integration Tests
echo ========================================
echo.

cd backend
python -m pytest tests/test_integration.py -v -m integration -s

echo.
echo ========================================
echo   Integration Tests Complete!
echo ========================================
echo.

pause
