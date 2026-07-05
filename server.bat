@echo off

:: If not already running in a new window, relaunch in one
if "%~1"=="LAUNCHED" goto :main
start "ML Model Playground" cmd /k "%~f0" LAUNCHED
exit

:main
title ML Model Playground
color 0A

echo ============================================
echo   ML Model Playground - Server Startup
echo ============================================
echo.

:: Activate virtual environment
echo [*] Activating virtual environment...
call "%~dp0venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] Failed to activate venv.
    pause
    exit /b 1
)
echo [OK] Virtual environment activated.
echo.

:: Move to src directory
cd /d "%~dp0src"

echo [*] Starting FastAPI server...
echo [*] Open your browser at: http://127.0.0.1:8000
echo.
echo ============================================
echo   Server Logs (Ctrl+C to stop)
echo ============================================
echo.

python api.py

echo.
echo [!] Server stopped.
pause
