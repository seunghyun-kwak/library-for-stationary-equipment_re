# 전량 추출 실행 — 워커를 **세션과 완전히 분리해서** 띄운다.
#
# Start-Process 로 띄운 자식은 호출한 콘솔이 종료될 때 같이 죽는다(작업 객체에 묶임).
# 실제로 그 때문에 첫 실행이 시작 직후 끊겼다. WMI Win32_Process.Create 로 만든
# 프로세스는 호출자의 작업 객체에 들어가지 않으므로 세션이 끝나도 살아남는다.
#
# 사용법:  powershell -File run_extract.ps1 [워커수] [배치] [타임아웃초]

param(
    [int]$Workers = 4,
    [int]$Batch   = 150,
    [int]$Timeout = 600
)

$PY   = "C:\Users\SEUNGHYUN.KWAK\AppData\Local\Programs\Python\Python312\python.exe"
$ROOT = "D:\Cowork\library_for_stationary_equipment\NCR_Audit"
$OUT  = Join-Path $ROOT "data\full"
$PF   = Join-Path $ROOT "data\portfolio.json"
$RUN  = Join-Path $ROOT "src\extract_runner.py"

New-Item -ItemType Directory -Force -Path $OUT | Out-Null

# 죽은 실행이 남긴 임시 복사본을 비운다 (한 번은 2.2 GB 가 쌓여 있었다)
$WORK = Join-Path $OUT "_work"
& $PY -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True); print('작업디렉토리 정리:', sys.argv[1])" $WORK

for ($i = 0; $i -lt $Workers; $i++) {
    # NCR_WID 는 환경변수로 전달해야 하므로 cmd 안에서 set 한다
    $log = Join-Path $OUT "stdout$i.log"
    # PYTHONIOENCODING 을 못박는다 — 로그를 파일로 리다이렉트하면 기본 인코딩이
    # cp949 가 되어 워커 출력의 U+FFFD 에서 runner 가 죽는다(실제로 겪음).
    #
    # set 은 **반드시 따옴표 형태**로 써야 한다. `set VAR=1 && cmd` 는 값에
    # 후행 공백이 붙어 "1 " 이 되고, Python 이
    # "invalid PYTHONUTF8 environment variable value" 로 즉사한다(실제로 겪음).
    $cmd = "cmd.exe /c set `"NCR_WID=$i`" && set `"PYTHONIOENCODING=utf-8`" && " +
           "`"$PY`" -u `"$RUN`" `"$PF`" `"$OUT`" $Workers $Batch $Timeout >> `"$log`" 2>&1"
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create `
            -Arguments @{ CommandLine = $cmd; CurrentDirectory = $ROOT }
    Write-Output "워커 $i 시작 — ReturnValue=$($r.ReturnValue) PID=$($r.ProcessId)"
    Start-Sleep -Seconds 5      # Word PID 를 워커별로 구분하려면 시차가 필요하다
}
Write-Output "총 $Workers 개 워커 — data\full\runner*.log 로 진행 확인"
