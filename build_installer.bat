@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================================================
echo   QtoolSearch - Сборка инсталлятора (.exe через Inno Setup)
echo ====================================================================

:: Check if iscc (Inno Setup compiler) is available
where iscc >nul 2>nul
if errorlevel 1 (
    echo [ОШИБКА] Inno Setup Compiler (iscc) не найден.
    echo Установите Inno Setup с https://jrsoftware.org/isinfo.php
    echo после установки добавьте iscc.exe в PATH.
    pause
    exit /b 1
)

:: Check that dist folders exist (run build_exe.bat first)
if not exist "dist\QtoolSearch\QtoolSearch.exe" (
    echo [ОШИБКА] Не найден dist\QtoolSearch\QtoolSearch.exe
    echo Сначала запустите build_exe.bat для сборки приложения.
    pause
    exit /b 1
)

echo [1/1] Компиляция инсталлятора...
iscc installer.iss
if errorlevel 1 (
    echo [ОШИБКА] Не удалось скомпилировать инсталлятор
    pause
    exit /b 1
)

echo ====================================================================
echo   Инсталлятор готов: installer_output\QtoolSearch-5.0.0-Setup.exe
echo ====================================================================
pause
