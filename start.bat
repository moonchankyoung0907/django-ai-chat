@echo off
chcp 65001 > nul
echo.
echo  ╔══════════════════════════════════════╗
echo  ║         Groq Chat 시작하기           ║
echo  ╚══════════════════════════════════════╝
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo  [오류] Python이 설치되어 있지 않습니다.
    pause
    exit /b 1
)

if "%GROQ_API_KEY%"=="" (
    echo  [경고] GROQ_API_KEY 환경변수가 설정되지 않았습니다.
    echo  https://console.groq.com 에서 API 키를 발급받으세요.
    echo.
    set /p GROQ_API_KEY="  API 키를 입력하세요: "
    if "%GROQ_API_KEY%"=="" (
        echo  [오류] API 키가 없으면 실행할 수 없습니다.
        pause
        exit /b 1
    )
)

if not exist "venv\Scripts\python.exe" (
    echo  [1/3] 가상환경 생성 중...
    python -m venv venv
    echo  [2/3] 패키지 설치 중...
    venv\Scripts\python.exe -m pip install -q -r requirements.txt
) else (
    echo  [패키지 확인 중...]
    venv\Scripts\python.exe -m pip install -q -r requirements.txt
)

echo  [서버 시작 중...]
echo.
echo  브라우저에서 열기: http://localhost:8000
echo  종료: Ctrl+C
echo.
venv\Scripts\python.exe manage.py runserver
pause
