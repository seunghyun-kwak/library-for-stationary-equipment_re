# 추출 재개 — 죽은 워커만 다시 띄운다 (멱등).
#
# 두 번 멈춘 이력이 있어서 복구를 한 명령으로 만든다.
#   1회차: runner 가 로그 인코딩 예외(cp949 + U+FFFD)로 종료
#   2회차: `set VAR=1 &&` 의 후행 공백 때문에 PYTHONUTF8 값이 "1 " 이 되어 즉사
# 둘 다 고쳤지만, 또 멈추면 이 스크립트로 되살린다.
#
# 사용법:  powershell -File resume_extract.ps1 [워커수] [배치] [타임아웃초]

param(
    [int]$Workers = 5,
    [int]$Batch   = 250,
    [int]$Timeout = 600
)

$PY   = "C:\Users\SEUNGHYUN.KWAK\AppData\Local\Programs\Python\Python312\python.exe"
$ROOT = "D:\Cowork\library_for_stationary_equipment\NCR_Audit"
$OUT  = Join-Path $ROOT "data\full"
$PF   = Join-Path $ROOT "data\portfolio.json"
$RUN  = Join-Path $ROOT "src\extract_runner.py"

# 살아 있는 runner 의 워커 번호를 명령줄에서 읽는다
$alive = @()
Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    ForEach-Object {
        if ($_.CommandLine -and $_.CommandLine -match "extract_runner\.py") {
            # runner 는 NCR_WID 환경변수로 번호를 받으므로 명령줄엔 없다.
            # 대신 열려 있는 part 파일 갱신 시각으로 판단하기 어려우니,
            # cmd 래퍼의 명령줄에서 NCR_WID 를 찾는다.
            if ($_.CommandLine -match "NCR_WID=(\d+)") { $alive += [int]$Matches[1] }
        }
    }
Get-CimInstance Win32_Process -Filter "Name='cmd.exe'" -ErrorAction SilentlyContinue |
    ForEach-Object {
        if ($_.CommandLine -and $_.CommandLine -match "NCR_WID=(\d+)" -and
            $_.CommandLine -match "extract_runner\.py") { $alive += [int]$Matches[1] }
    }
$alive = $alive | Sort-Object -Unique

$n = (Get-ChildItem (Join-Path $OUT "part*.jsonl") -ErrorAction SilentlyContinue |
      ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } |
      Measure-Object -Sum).Sum
Write-Output "현재 추출 $n / 9123 · 살아 있는 워커: $($alive -join ',')"

for ($i = 0; $i -lt $Workers; $i++) {
    if ($alive -contains $i) { Write-Output "  워커 $i 정상 — 건너뜀"; continue }
    $log = Join-Path $OUT "stdout$i.log"
    # set 은 반드시 따옴표 형태로 — `set VAR=1 &&` 는 값에 후행 공백이 붙는다
    $cmd = "cmd.exe /c set `"NCR_WID=$i`" && set `"PYTHONIOENCODING=utf-8`" && " +
           "`"$PY`" -u `"$RUN`" `"$PF`" `"$OUT`" $Workers $Batch $Timeout >> `"$log`" 2>&1"
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create `
            -Arguments @{ CommandLine = $cmd; CurrentDirectory = $ROOT }
    Write-Output "  워커 $i 재시작 — ReturnValue=$($r.ReturnValue) PID=$($r.ProcessId)"
    Start-Sleep -Seconds 5
}
