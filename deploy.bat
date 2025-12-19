@echo off
REM Spike AI Backend - Windows Deployment Script
REM This script installs dependencies and starts the server

echo === Spike AI Backend Deployment ===
echo Starting deployment at %date% %time%

cd /d "%~dp0"
echo Working directory: %cd%

REM Check if Python is available
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python not found
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do echo Using Python: %%i

REM Create virtual environment if it doesn't exist
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip -q

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt -q

REM Set Google Application Credentials
set GOOGLE_APPLICATION_CREDENTIALS=%cd%\credentials.json

REM Check if credentials file exists
if not exist "credentials.json" (
    echo Warning: credentials.json not found
    echo GA4 queries will fail without valid credentials
)

REM Start the server
echo Starting server on port 8080...
start /b python -m uvicorn main:app --host 0.0.0.0 --port 8080

echo.
echo === Deployment Complete ===
echo Server is running at http://0.0.0.0:8080
echo API endpoint: POST http://0.0.0.0:8080/query
