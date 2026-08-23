@echo off
chcp 65001 > nul

cd /d D:\Cowork\library_for_stationary_equipment

set PYTHON=D:\Cowork\System\Python\python.exe
set LOGFILE=System\server.log

if not exist "%PYTHON%" (
    echo [ERROR] Python not found: %PYTHON%
    pause
    exit /b 1
)

rem 이 PC의 LAN IP 조회
for /f "delims=" %%i in ('powershell -NoProfile -c "([System.Net.DNS]::GetHostEntry('').AddressList | Where-Object {$_.AddressFamily -eq 'InterNetwork'})[0].IPAddressToString"') do set LAN_IP=%%i

rem 이미 실행 중인 경우
netstat -ano | findstr ":5000 " | findstr "LISTENING" > nul
if not errorlevel 1 (
    echo.
    echo  ============================================================
    echo   고정기계 검사이력 관리 시스템 - 서버 실행 중
    echo  ============================================================
    echo   이 PC:      http://localhost:5000
    echo   다른 사람:  http://%LAN_IP%:5000
    echo  ============================================================
    echo.
    start "" http://localhost:5000
    echo  [클립보드] 공유 주소를 복사하시겠습니까? (Y/N)
    set /p COPY_CONFIRM=  입력:
    if /i "%COPY_CONFIRM%"=="Y" (
        echo http://%LAN_IP%:5000 | clip
        echo   복사 완료: http://%LAN_IP%:5000
    )
    echo.
    pause
    exit /b 0
)

echo 데이터 업데이트 중...
"%PYTHON%" webapp\build_data.py
if errorlevel 1 (
    echo [WARN] 데이터 업데이트 실패 - 기존 데이터로 계속 진행합니다.
    echo [%date% %time%] build_data.py error >> "%LOGFILE%"
)

echo 서버 시작 중...
start "Inspector Server" cmd /k System\server_loop.bat

timeout /t 3 /nobreak > nul

start "" http://localhost:5000

echo.
echo  ============================================================
echo   고정기계 검사이력 관리 시스템 - 서버 시작 완료!
echo  ============================================================
echo   이 PC:      http://localhost:5000
echo   다른 사람:  http://%LAN_IP%:5000
echo  ============================================================
echo.
echo   위 [다른 사람] 주소를 동료에게 공유하세요.
echo   (포트 5000 방화벽 허용 필요 시: System\방화벽_포트열기.bat 관리자 실행)
echo.
echo  [클립보드] 공유 주소를 복사하시겠습니까? (Y/N)
set /p COPY_CONFIRM=  입력:
if /i "%COPY_CONFIRM%"=="Y" (
    echo http://%LAN_IP%:5000 | clip
    echo   복사 완료: http://%LAN_IP%:5000
)
echo.
echo  서버를 종료하려면 "Inspector Server" 창을 닫으세요.
pause
