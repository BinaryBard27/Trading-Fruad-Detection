@echo off
echo ========================================
echo   Create Admin User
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

REM Navigate to backend and create admin
cd backend
echo Creating admin user...
echo.

python create_admin.py

echo.
pause
