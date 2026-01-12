@echo off
echo ========================================
echo   Trading Fraud Detection - Start All
echo ========================================
echo.
echo This will run tests and start both
echo Backend and Frontend servers.
echo.
echo ========================================
echo.

REM Navigate to the project root directory
cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
    echo.
)

REM ==================== RUN TESTS ====================
echo ========================================
echo   Step 1: Running Tests
echo ========================================
echo.

cd backend
python -m pytest tests/ -v --tb=short

REM Check if tests passed
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ========================================
    echo   ❌ Tests FAILED!
    echo ========================================
    echo.
    set /p CONTINUE="Do you want to continue anyway? (Y/N): "
    if /I NOT "%CONTINUE%"=="Y" (
        echo Exiting...
        pause
        exit /b 1
    )
) else (
    echo.
    echo ========================================
    echo   ✅ All Tests PASSED!
    echo ========================================
    echo.
)

cd ..

REM ==================== START SERVERS ====================
echo ========================================
echo   Step 2: Starting Servers
echo ========================================
echo.

REM Start Backend in a new window
echo Starting Backend Server...
start "TradeSentinel Backend" cmd /k "cd /d %~dp0 && call start_backend.bat"

REM Wait for backend to initialize
echo Waiting for backend to initialize...
timeout /t 5 /nobreak > nul

REM Start Frontend in a new window  
echo Starting Frontend Server...
start "TradeSentinel Frontend" cmd /k "cd /d %~dp0 && call start_frontend.bat"

echo.
echo ========================================
echo   🚀 All Systems Running!
echo ========================================
echo.
echo   Backend API:  http://localhost:8000
echo   API Docs:     http://localhost:8000/docs
echo   Frontend:     http://localhost:3000
echo   WebSocket:    ws://localhost:8000/ws
echo.
echo ========================================
echo.
echo Press any key to open the dashboard in browser...
pause > nul

REM Open frontend in default browser
start http://localhost:3000

echo.
echo Servers are running in separate windows.
echo Close those windows to stop the servers.
echo.
