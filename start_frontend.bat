@echo off
echo ========================================
echo   Trading Fraud Detection - Frontend
echo ========================================
echo.

REM Navigate to the frontend directory
cd /d "%~dp0frontend"

echo Starting Frontend Development Server...
echo.
echo Frontend will be available at: http://localhost:3000
echo.
echo Press Ctrl+C to stop the server.
echo ========================================
echo.

REM Start Python's built-in HTTP server for serving static files
python -m http.server 3000

pause
