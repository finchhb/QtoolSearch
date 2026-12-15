@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================================================
echo   QtoolSearch - Сборка .exe через PyInstaller
echo ====================================================================

:: Check if pyinstaller is available
where pyinstaller >nul 2>nul
if errorlevel 1 (
    echo [ИНФО] PyInstaller не найден. Устанавливаю...
    pip install pyinstaller
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось установить PyInstaller
        pause
        exit /b 1
    )
)

echo [1/3] Сборка основного сервера (QtoolSearch.exe)...
pyinstaller QtoolSearch.spec --clean --distpath dist/QtoolSearch
if errorlevel 1 (
    echo [ОШИБКА] Не удалось собрать QtoolSearch.exe
    pause
    exit /b 1
)

echo [2/3] Сборка FastAPI бэкенда (QtoolAPI.exe)...
pyinstaller QtoolAPI.spec --clean --distpath dist/QtoolAPI
if errorlevel 1 (
    echo [ОШИБКА] Не удалось собрать QtoolAPI.exe
    pause
    exit /b 1
)

echo [3/3] Копирование вспомогательных файлов...
if not exist "dist\QtoolSearch\start.bat" (
    echo @echo off > "dist\QtoolSearch\start.bat"
    echo chcp 65001 ^>nul >> "dist\QtoolSearch\start.bat"
    echo cd /d "%~dp0" >> "dist\QtoolSearch\start.bat"
    echo echo Запуск QtoolSearch сервера... >> "dist\QtoolSearch\start.bat"
    echo start "" QtoolSearch.exe >> "dist\QtoolSearch\start.bat"
    echo timeout /t 2 /nobreak ^>nul >> "dist\QtoolSearch\start.bat"
    echo start http://localhost:8000 >> "dist\QtoolSearch\start.bat"
)

if not exist "dist\QtoolAPI\start_api.bat" (
    echo @echo off > "dist\QtoolAPI\start_api.bat"
    echo chcp 65001 ^>nul >> "dist\QtoolAPI\start_api.bat"
    echo cd /d "%~dp0" >> "dist\QtoolAPI\start_api.bat"
    echo echo Запуск FastAPI бэкенда на порту 8001... >> "dist\QtoolAPI\start_api.bat"
    echo start "" QtoolAPI.exe >> "dist\QtoolAPI\start_api.bat"
)

echo ====================================================================
echo   Сборка завершена!
echo   Основной сервер: dist\QtoolSearch\QtoolSearch.exe
echo   FastAPI бэкенд:   dist\QtoolAPI\QtoolAPI.exe
echo ====================================================================
pause
