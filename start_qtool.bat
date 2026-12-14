@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal enabledelayedexpansion

echo ====================================================================
echo   QtoolSearch v5.0 - Starting full suite (API + UI)
echo ====================================================================

:: ------------------------------------------------------------------
:: 0. Free ports 8001 and 8501 (kill previous listeners)
:: ------------------------------------------------------------------
echo [INFO] Checking ports 8001 and 8501...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8001" ^| findstr "LISTENING"') do (
    set PID=%%a
    if not "!PID!"=="" (
        echo [WARN] Port 8001 is in use - PID !PID! - Killing process...
        taskkill /PID !PID! /F >nul 2>&1
    )
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do (
    set PID=%%a
    if not "!PID!"=="" (
        echo [WARN] Port 8501 is in use - PID !PID! - Killing process...
        taskkill /PID !PID! /F >nul 2>&1
    )
)
timeout /t 2 /nobreak >nul

:: ------------------------------------------------------------------
:: 1. Python detection
:: ------------------------------------------------------------------
:: Check for portable Python first
if exist "python_embed\python.exe" (
    set PY=python_embed\python.exe
    echo [INFO] Using embedded Python
    goto :install_deps
)

:: Check for system Python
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
    pause
    exit /b 1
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
:: 3. Launch services
:: ------------------------------------------------------------------
:launch_services
set API_URL=http://localhost:8001
set API_BASE=http://localhost:8001

echo [1/3] Starting FastAPI backend on port 8001...
start "Qtool API" cmd /k "!PY! api.py"
timeout /t 5 /nobreak >nul

echo [2/3] Starting Streamlit UI on port 8501...
if exist "streamlit_app.py" (
    start "Qtool UI" cmd /k "!PY! -m streamlit run streamlit_app.py --server.port 8501"
) else (
    start "Qtool UI" cmd /k "!PY! -m streamlit run app_streamlit.py --server.port 8501"
)

:: Wait for Streamlit to be ready (poll port 8501)
echo [INFO] Waiting for Streamlit to be ready...
set /a attempts=0
:wait_streamlit
set /a attempts+=1
if %attempts% gtr 30 (
    echo [WARN] Streamlit did not respond in time. Try opening http://localhost:8501 manually.
    goto :open_browser
)
powershell -Command "try { $client = New-Object System.Net.Sockets.TcpClient('127.0.0.1', 8501); $client.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto :wait_streamlit
)

:open_browser
echo [3/3] Opening browser...
start http://localhost:8501

echo.
echo All services started:
echo   FastAPI API:  http://localhost:8001
echo   Streamlit UI: http://localhost:8501
echo.
echo If the browser shows "page not found", wait 10-15 seconds and refresh.
pause
endlocal