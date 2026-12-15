@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================================================
echo   QtoolSearch - Deployment Packager
echo ====================================================================

:: Check Python
where python >nul 2>nul
if errorlevel 1 (
    echo [INFO] Python not found in PATH. Trying python_embed...
    if exist "python_embed\python.exe" (
        set PY=python_embed\python.exe
    ) else (
        echo [ERROR] Python not found. Please install Python 3.10+ from https://python.org
        echo         Or run build_exe.bat first to download portable Python.
        pause
        exit /b 1
    )
) else (
    set PY=python
)

:: Parse arguments
set BUILD_EXE=0
set BUILD_INSTALLER=0
set CLEAN=0
set SRC_DIR=.
set OUT_DIR=dist
set VERSION=

:parse_args
if "%~1"=="" goto :run_packager
if "%~1"=="--build-exe" set BUILD_EXE=1
if "%~1"=="--build-installer" set BUILD_INSTALLER=1
if "%~1"=="--clean" set CLEAN=1
if "%~1"=="--src" shift && set SRC_DIR=%~1
if "%~1"=="--out" shift && set OUT_DIR=%~1
if "%~1"=="--version" shift && set VERSION=%~1
shift
goto :parse_args

:run_packager
echo [INFO] Source: %SRC_DIR%
echo [INFO] Output: %OUT_DIR%
if defined VERSION echo [INFO] Version: %VERSION%
if %BUILD_EXE%==1 echo [INFO] Will build .exe files
if %BUILD_INSTALLER%==1 echo [INFO] Will build installer

set CMD=%PY% packager.py --src "%SRC_DIR%" --out "%OUT_DIR%"
if defined VERSION set CMD=%CMD% --version "%VERSION%"
if %BUILD_EXE%==1 set CMD=%CMD% --build-exe
if %BUILD_INSTALLER%==1 set CMD=%CMD% --build-installer
if %CLEAN%==1 set CMD=%CMD% --clean

echo.
echo Running: %CMD%
echo.

%CMD%

if errorlevel 1 (
    echo.
    echo [ERROR] Packaging failed!
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Packaging completed!
echo Archive: %OUT_DIR%\QtoolSearch-*.zip
pause