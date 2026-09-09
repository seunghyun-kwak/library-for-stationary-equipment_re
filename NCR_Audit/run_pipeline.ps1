# 전량 파이프라인 — 검증 → 감사 → 종결분석 → 수정안 → HTML.
#
# 추출이 끝난 뒤 이 스크립트 하나로 산출물까지 만든다.
# **완결성 검증을 맨 앞에 둔다.** 워커의 'DRAINED' 메시지를 믿고 넘어갔다가
# 네트워크 단절로 2,429건(27%)을 읽지 않은 채 '완료'로 보고할 뻔했다.
#
# 사용법:  powershell -File run_pipeline.ps1 [-Force]
#   -Force : 미완료가 남아 있어도 계속 진행 (부분 데이터 보고서를 만들 때)

param([switch]$Force)

$PY   = "C:\Users\SEUNGHYUN.KWAK\AppData\Local\Programs\Python\Python312\python.exe"
$ROOT = "D:\Cowork\library_for_stationary_equipment\NCR_Audit"
$FULL = Join-Path $ROOT "data\full"
$PF   = Join-Path $ROOT "data\portfolio.json"
$REP  = Join-Path $ROOT "report"
New-Item -ItemType Directory -Force -Path $REP | Out-Null

function Step($n, $t) { Write-Output ""; Write-Output "===== [$n] $t =====" }

Step 1 "추출 완결성 검증"
& $PY -u (Join-Path $ROOT "src\verify_extract.py") $PF $FULL `
      --json (Join-Path $REP "verify.json")
$vrc = $LASTEXITCODE
if ($vrc -ne 0 -and -not $Force) {
    Write-Output ""
    Write-Output "미완료가 남아 있어 중단한다. 재추출 방법:"
    Write-Output "  python src\purge_errors.py data\full   # 일시 실패 기록 제거"
    Write-Output "  powershell -File resume_extract.ps1     # 죽은 워커만 재시작"
    Write-Output "부분 데이터로 보고서를 만들려면 -Force 를 붙인다."
    exit 1
}

Step 2 "전량 감사"
$AUD = Join-Path $REP "audit_full.jsonl"
$SUM = Join-Path $REP "audit_summary.json"
if (Test-Path $AUD) { Remove-Item -LiteralPath $AUD -Force }
& $PY -u (Join-Path $ROOT "src\audit_full.py") $FULL $AUD --summary $SUM
if ($LASTEXITCODE -ne 0) { Write-Output "감사 실패"; exit 1 }

Step 3 "반복손상·조치종결·품질추세"
& $PY -u (Join-Path $ROOT "src\lifecycle.py") $PF `
      --audit $AUD --md (Join-Path $REP "lifecycle.md")

Step 4 "판정 엔진 vs 검사원 판단 대조"
& $PY -u (Join-Path $ROOT "src\compare_dm.py") $FULL `
      --out (Join-Path $REP "compare_dm.jsonl") --top 3

Step "4b" "손상기구 색인 (전량 — 웹앱 /ecms 손상기구별 화면이 읽는다)"
& $PY -u (Join-Path $ROOT "src\dm_index.py") $FULL `
      --out (Join-Path $REP "dm_index.jsonl") --top 3

Step 5 "지적사항 수정안 (코드 근거 포함)"
& $PY -u (Join-Path $ROOT "src\corrections.py") $AUD `
      --summary $SUM --md (Join-Path $REP "지적사항_수정안.md")

Step 6 "브라우저용 HTML 한 장"
& $PY -u (Join-Path $ROOT "src\make_archive_html.py") $PF $AUD `
      (Join-Path $REP "archive.html") $SUM

Step "완료" "산출물"
Get-ChildItem $REP -File | Sort-Object Name |
    Select-Object Name, @{n='KB'; e={ [math]::Round($_.Length / 1KB, 0) }} |
    Format-Table -AutoSize
