@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal enabledelayedexpansion
title QtoolSearch v5.0
echo ====================================================================
echo   QtoolSearch v5.0 - Tool Selection (FastAPI + Streamlit)
echo ====================================================================

:: ------------------------------------------------------------------
:: 0. Free port 8000
:: ------------------------------------------------------------------
echo [INFO] Checking port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000"') do (
    set PID=%%a
    if not "!PID!"=="" (
        echo [WARN] Port 8000 is in use (PID: !PID!). Killing process...
        taskkill /PID !PID! /F >nul 2>&1
    )
)
timeout /t 2 /nobreak >nul

:: ------------------------------------------------------------------
:: 1. Python detection
:: ------------------------------------------------------------------
if exist "python_embed\python.exe" (
    set PY=python_embed\python.exe
    echo [INFO] Using embedded Python
    goto :install_deps
)

where python >nul 2>nul
if not errorlevel 1 (
    set PY=python
    echo [INFO] Using system Python
    goto :install_deps
)

where py >nul 2>nul
if not errorlevel 1 (
    set PY=py
    echo [INFO] Using py launcher
    goto :install_deps
)

:: Download portable Python
echo [INFO] Python not found. Downloading portable Python 3.11...
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip -OutFile py_embed.zip; Expand-Archive -Path py_embed.zip -DestinationPath python_embed -Force; Remove-Item py_embed.zip -Force; Set-Content -Path python_embed\python311._pth -Value python311.zip`r`n.`r`n..`r`nimport site"

if exist "python_embed\python.exe" (
    set PY=python_embed\python.exe
    echo [INFO] Portable Python installed
    echo [INFO] Installing pip...
    "!PY!" -m ensurepip >nul 2>&1
    goto :install_deps
) else (
    echo [ERROR] Failed to install Python. Install Python 3.10+ manually from https://python.org
    goto :end
)

:: ------------------------------------------------------------------
:: 2. Install dependencies
:: ------------------------------------------------------------------
:install_deps
echo [INFO] Installing dependencies from requirements.txt...
"!PY!" -m pip install --upgrade pip >nul 2>&1
"!PY!" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [WARN] Failed to install some dependencies. Continuing...
)

:: ------------------------------------------------------------------
:: 3. Run app
:: ------------------------------------------------------------------
:run_app
echo [INFO] Starting QtoolSearch...
"!PY!" api.py
goto :end

:end
pause
endlocal