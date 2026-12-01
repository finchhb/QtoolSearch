@echo off
chcp 65001 >nul
cd /d "C:\Users\Semkin\Documents\Qoder\QTS_2.05\QtoolSearch"

set API_URL=http://localhost:8000
set API_BASE=http://localhost:8000

start "Qtool API (Backend)" cmd /k "python api.py"
timeout /t 3 /nobreak >nul

if exist "streamlit_app.py" (
    start "Qtool UI (Streamlit)" cmd /k "streamlit run streamlit_app.py"
) else (
    start "Qtool UI (Streamlit)" cmd /k "streamlit run app_streamlit.py"
)

timeout /t 3 /nobreak >nul
start http://localhost:8501