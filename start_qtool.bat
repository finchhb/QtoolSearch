@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================================================
echo   QtoolSearch v5.0 - Запуск полного комплекта
echo ====================================================================

set API_URL=http://localhost:8001
set API_BASE=http://localhost:8001

:: Проверяем наличие Python
where python >nul 2>nul
if errorlevel 1 (
    echo Python не найден в PATH. Пытаемся использовать встроенный Python...
    if exist "python_embed\python.exe" (
        set PY=python_embed\python.exe
    ) else (
        echo [ОШИБКА] Python не найден. Установите Python 3 с https://www.python.org
        pause
        exit /b 1
    )
) else (
    set PY=python
)

echo [1/3] Запуск FastAPI бэкенда на порту 8001...
start "Qtool API" cmd /k "%PY% api.py"
timeout /t 3 /nobreak >nul

echo [2/3] Запуск Streamlit UI на порту 8501...
start "Qtool UI" cmd /k "%PY% -m streamlit run streamlit_app.py --server.port 8501"
timeout /t 3 /nobreak >nul

echo [3/3] Открытие браузера...
start http://localhost:8501

echo.
echo Все сервисы запущены:
echo   FastAPI API:  http://localhost:8001
echo   Streamlit UI: http://localhost:8501
echo.
pause
