@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo ==============================================
echo  AI Orchestration Pipeline Start
echo ==============================================

echo ▶ 필수 라이브러리 설치 및 업데이트 중...
pip install --upgrade google-genai python-dotenv pandas markdown slack_sdk

python main.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [Error] An error occurred while running the pipeline. Please check the log.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo Pipeline processing is complete. Please check report.md.
pause