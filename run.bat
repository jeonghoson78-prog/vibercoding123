@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 아파트 업무일지를 시작합니다...
echo 브라우저에서 http://localhost:8501 로 접속하세요.
echo 종료하려면 이 창에서 Ctrl+C 를 누르세요.
python -m streamlit run app.py --server.headless true
if errorlevel 1 (
    echo.
    echo [오류] 실행에 실패했습니다. 아래 명령으로 패키지를 설치해 보세요:
    echo   pip install -r requirements.txt
    pause
)
