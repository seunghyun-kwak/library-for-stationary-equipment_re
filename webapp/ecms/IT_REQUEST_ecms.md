# [요청] 고정기계 검사이력 시스템 — eCMS 데이터 비대화형 접근 권한

| | |
|---|---|
| 요청부서 | 동력팀 (고정기계 검사) |
| 작성일 | 2026-08-30 (2026-09-09 실측치로 4장 갱신) |
| 대상 시스템 | 고정기계 검사이력 관리시스템 (`D:\Cowork\library_for_stationary_equipment`, 사내 PC 로컬 구동) |
| 한 줄 요약 | eCMS 검사데이터를 **사람 개입 없이 매일 자동으로** 받아올 수 있는 계정/토큰이 필요합니다 |

---

## 1. 지금 상태

고정기계 검사이력을 한 화면에서 조회하는 로컬 웹앱을 운용 중입니다.
MAPS 검사이력(15,042건) · NCR 문서(9,221건)에 더해 **eCMS 검사데이터를 붙였고 정상 동작합니다.**

| 데이터 | 건수 | 기간 | 원본 |
|---|---:|---|---|
| eCMS 일일점검 | 69,903 | 2021-08-01 ~ 2026-09-08 | `maintenance.inspection_report.ecms_daily_report` |
| ↳ 그중 고정장치검사 | 32,527 | 〃 | 〃 (그중 조치필요·이상 8,297건) |
| 고정기계 검사이력 | 2,921 | 2018-01-02 ~ 2025-06-27 | `maintenance.inspection_pm_history.equipment_inspection_stationary_pm` |

**문제는 데이터 접근이 아니라 갱신입니다.** 지금은 사람이 직접 실행해야만 최신화됩니다.

---

## 2. 왜 자동화가 막히는가

앱은 Python(Flask + waitress) 이고 로컬 SQLite 캐시를 읽습니다. 그 SQLite 를 채우려면 Databricks 조회가
필요한데, 현재 이 PC 에서 Databricks 에 닿는 경로는 **사내 MCP 게이트웨이 하나뿐**입니다.

```
plugin:htc-business-skills:htc
  https://chemi-apps.hanwha-total.net/mcp   (HTTP)
  oauth: { clientId: "htc-1p-base", callbackPort: 53300 }
```

이 게이트웨이는 **대화형 OAuth**(브라우저 리다이렉트) 로만 인증됩니다.
실제로 비대화형 실행을 두 번 시험했고 두 번 다 같은 이유로 실패했습니다.

```
> claude -p "..." --permission-mode bypassPermissions
htc MCP 서버: 인증 필요 (이 세션은 비대화형이라 OAuth 불가)
```

즉 Windows 작업 스케줄러에 걸어도 인증 단계에서 멈춥니다.
확인한 사항:

- 이 PC 에 `databricks-sql-connector` 미설치, `~/.databrickscfg` 없음 → 직접 접속 수단 없음
- 개인 OAuth 토큰을 스크립트로 재사용하는 방식은 **택하지 않았습니다.**
  토큰 회전 시 깨지고, 시스템이 특정 개인 계정에 묶이며, 인증 설계 의도에 어긋납니다.

**현재 운용 방식(임시)** — `refresh_ecms.bat` 더블클릭 → Claude Code 가 증분 조회 →
스크립트가 캐시 반영. 하루치가 100~160건이라 1분이면 끝나지만 **사람이 눌러야 합니다.**

---

## 3. 요청사항

아래 셋 중 **하나만** 되면 됩니다. 위쪽이 저희 입장에서 부담이 적은 순서입니다.

### 안 A — MCP 게이트웨이용 비대화형 자격증명 (가장 작은 요청, 권장)

지금 쓰는 그 엔드포인트를 브라우저 없이 호출할 수 있게 해 주십시오.

- 대상: `https://chemi-apps.hanwha-total.net/mcp`
- 방식: client credentials 방식의 서비스 클라이언트 발급 (client_id / client_secret)
  또는 만료기간이 긴 서비스 토큰
- 권한 범위: **현재 제 계정이 이미 가진 조회 권한과 동일하게**, 그 이상 불필요
- 쓰는 곳: 이 PC 의 작업 스케줄러 잡 1건 (1일 1회, 새벽)

> 기존 인프라·기존 권한 범위를 그대로 쓰므로 신규 권한 심사가 가장 가볍습니다.

### 안 B — Databricks 읽기 전용 서비스 프린시펄

- SQL Warehouse 사용 권한 (`CAN_USE`)
- Unity Catalog `SELECT` 권한
  - `maintenance.inspection_report.ecms_daily_report`
  - `maintenance.inspection_pm_history.equipment_inspection_stationary_pm`
- Volume `READ VOLUME` 권한
  - `/Volumes/bronze/ecms/volume/` (고정장치검사 성적서 PDF)
- 전달물: host / http_path(warehouse) / token

> **`READ VOLUME` 이 안 B 의 핵심입니다.** 아래 4항 참고.

### 안 C — 일 1회 배치 산출물 제공

IT 쪽에서 배치를 돌려 지정 공유폴더에 떨어뜨려 주셔도 됩니다.

- 위치: `\\daesan\부서\설비검사팀\...\ecms_daily\`
- 산출물 ①: 전일 `ecms_daily_report` 신규분 CSV (UTF-8, 헤더 포함, 전 컬럼)
- 산출물 ②: 전일 고정장치검사 성적서 PDF 원본 (또는 텍스트 추출본)
- 주기: 매일 06:00 이전

---

## 4. 이 권한이 실제로 열어주는 것 — 성적서 소견 원문

지금 가장 아쉬운 부분입니다.

eCMS 일일점검 테이블에는 **검사 소견 텍스트 컬럼이 없습니다.** 설비·점검항목·판정
(양호/조치필요/…)·조치결과까지만 있고, **"무엇이 어떻게 잘못됐는가"는 성적서 PDF 안에만**
있습니다. 실제로 PDF 를 열어보면 검사자가 쓴 `검사결과 / 원인 / 대책` 이 그대로 들어 있습니다.

예 (2026-08-27, NCC팀 E1-EA1117A TLE 개방검사):

```
5) 검사결과:
 -Top Oval Header Tubesheet 상부에 부분적으로 Coke 조각 퇴적된 상태
 -Gas Outlet Chamber(Channel) 내면 부식경향 없으며 10" Outlet Nozzle 내부 이물질 퇴적없이 양호
6) 대책 및 후속진행:
 -Tubesheet 상부에 퇴적된 Coke 조각 Cleaning 조치필요
 -Gas Inlet Chamber(BTM Cone) 개방 후 추가검사 예정
```

**이 소견이 검색되면 시스템의 값이 크게 달라집니다.** "CUI 로 조치필요가 났던 배관 전부",
"Coke 퇴적 이력이 있는 TLE" 같은 조회가 가능해집니다. 지금은 설비번호로만 찾습니다.

### 왜 저희가 직접 못 하는지 — 2026-09-09 실측

성적서 본문 읽기 **자체는 지금도 됩니다.** MCP 게이트웨이의 SQL 에서

```sql
SELECT variant_get(ai_parse_document(content),
                   '$.document.elements','array<struct<content:string>>').content
FROM read_files('/Volumes/bronze/ecms/volume/2026-08-0*/', format => 'binaryFile')
```

로 텍스트가 그대로 나옵니다. 대상 PDF 만 파싱하도록 `ecms_daily_report.volume_path` 와
join 하면 됩니다(볼륨 쪽 `path` 에 `dbfs:` 접두어가 붙으니 떼고 비교).

문제는 **경로의 처리량**입니다. 실제로 재보니:

| 항목 | 실측값 |
|---|---|
| 파싱 속도 | 50건 / 46초 (**건당 0.93초**, Databricks 가 병렬 처리) |
| MCP 쿼리 시간 상한 | **60초** — 초과 시 statement 취소 |
| → 1회 호출당 처리 가능 | **약 40건** |
| 조치필요·이상 성적서 | **8,297건** → 호출 **약 200회** |
| 고정장치검사 전량 | 32,527건 → 호출 약 800회 |

호출 횟수보다 더 막히는 것은 **결과가 전부 대화창으로 들어온다**는 점입니다.
성적서 한 건이 평균 0.5~2.5KB 이라 8,297건이면 수백만 자가 되어, 대화형 도구로는
받아낼 수가 없습니다. 40건씩 200번을 사람이 붙어서 눌러야 하는 것도 현실적이지 않습니다.

**그래서 필요한 것은 결과를 Databricks 안에 테이블로 남기는 배치입니다.** 저희 쪽에서
카탈로그에 테이블을 만들 권한은 없으므로(있어도 임의로 만들지 않겠습니다) 아래 중 하나를
부탁드립니다.

- **(권장)** `maintenance` 카탈로그에 아래 형태의 테이블을 만들고 **일 1회 증분 갱신**해 주십시오.
  저희는 읽기만 하면 됩니다.

  ```
  maintenance.inspection_report.ecms_report_text
    volume_path   STRING   -- ecms_daily_report.volume_path 와 1:1
    check_date    DATE
    text          STRING   -- ai_parse_document 로 뽑은 본문
    parsed_at     TIMESTAMP
  ```

  초기 적재는 32,527건 × 0.93초 ≒ **8.4시간**(전량) 또는 조치필요·이상만 8,297건 ≒ **2.1시간**.
  이후 증분은 하루 30~50건이라 **1분 이내**입니다.

- 또는 저희가 쓸 수 있는 **쓰기 가능한 스키마**를 하나 열어 주시면(예: `maintenance.dev_동력팀`)
  위 테이블을 저희가 만들어 채우겠습니다.

- 또는 안 B(서비스 프린시펄)를 주시면 저희 PC 에서 시간제한 없이 돌리겠습니다.

---

## 5. 보안 관련 정리

- **읽기 전용만 필요합니다.** 쓰기·삭제 권한 불필요.
- 대상 데이터는 이미 제 계정으로 조회 가능한 범위이며, **권한 확대 요청이 아니라
  비대화형 접근 수단 요청**입니다.
- 캐시는 사내 PC 로컬 디스크(`D:\Cowork\library_for_stationary_equipment\webapp\data\`)에만 저장되며
  외부 전송 없습니다.
- 개인정보는 검사자 성명뿐이고 원본과 동일 범위입니다.

---

## 6. 받고 나면 저희가 할 일

권한을 주시면 앱 쪽 변경은 작습니다. eCMS 조회가 `webapp/ecms_cache.py` 한 모듈에 모여 있고
캐시 갱신은 `webapp/ecms/refresh_ecms.py` 하나이므로, 조회 원본만 SQLite → Databricks 로 바꾸면 됩니다.

1. `databricks-sql-connector` 설치 후 접속 모듈 작성
2. 작업 스케줄러 등록 (1일 1회, 증분 갱신) → `refresh_ecms.bat` 폐기
3. (안 B/C 인 경우) 성적서 PDF 텍스트 추출 배치 추가 → 소견 전문검색 구현

---

## 문의

동력팀 곽승현 · seunghyun.kwak@htpchem.com

**참고 문서**
- `D:\Cowork\library_for_stationary_equipment\webapp\ecms\README_ecms.md` — 현재 연동 구조와 갱신 절차
- `D:\Cowork\library_for_stationary_equipment\webapp\ecms\refresh_prompt.md` — 증분 갱신 지시서(현재 수동 절차)
