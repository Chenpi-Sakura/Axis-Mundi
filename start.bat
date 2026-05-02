@echo off
chcp 65001 >nul
title Sky UAV Platform

echo ========================================
echo  Sky UAV Platform - Smart Launcher
echo ========================================

echo [1/5] Activating conda environment Sky...
call conda activate Sky
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate Sky environment
    pause
    exit /b 1
)
echo [OK] Sky environment activated

echo.
echo [2/5] Installing dependencies...
call npm install
cd /d "%~dp0backend"
pip install -r requirements.txt
if errorlevel 1 (
    echo [WARNING] Some packages failed to install
)

echo.
echo [3/5] Starting FastAPI backend (localhost:8000)...
start "Sky Backend" cmd /k "cd /d "%~dp0backend" && uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

echo.
echo [4/5] Starting frontend (localhost:5173)...
start "Sky Frontend" cmd /k "cd /d "%~dp0" && npm run dev"

echo.
echo [5/5] Opening browser...
timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo ========================================
echo  Launch complete!
echo  - Backend: http://localhost:8000
echo  - Frontend: http://localhost:5173
echo ========================================
pause