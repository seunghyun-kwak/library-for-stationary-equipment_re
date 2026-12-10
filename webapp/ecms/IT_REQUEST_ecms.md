# [요청] 고정기계 검사이력 시스템 — eCMS 데이터 비대화형 접근 권한 및 성적서 본문 배치

| | |
|---|---|
| 요청부서 | 동력팀 (고정기계 검사) |
| 작성일 | 2026-08-30 (2026-11-19 전면 갱신 — 4장이 핵심입니다) |
| 대상 시스템 | 고정기계 검사이력 관리시스템 (`D:\Cowork\library_for_stationary_equipment`, 사내 PC 로컬 구동) |
| 한 줄 요약 | ① eCMS 검사데이터를 **사람 개입 없이 매일** 받아올 자격증명, ② 성적서 PDF 본문을 **Databricks 안에서 텍스트 테이블로** 만들어 주실 배치가 필요합니다 |

---

## 1. 지금 상태

고정기계 검사이력을 한 화면에서 조회하는 로컬 웹앱을 운용 중입니다.
MAPS 검사이력(15,042건) · NCR 문서(9,221건)에 더해 **eCMS 검사데이터를 붙였고 정상 동작합니다.**

| 데이터 | 건수 | 기간 | 원본 |
|---|---:|---|---|
| eCMS 일일점검 | 69,965 | 2021-08-01 ~ **2026-09-09** | `maintenance.inspection_report.ecms_daily_report` |
| ↳ 그중 고정장치검사 | 33,080 (고유 성적서 32,793) | 〃 | 〃 |
| 고정기계 검사이력 | 2,921 | 2018-01-02 ~ 2025-06-27 | `maintenance.inspection_pm_history.equipment_inspection_stationary_pm` |

**캐시의 마지막 날짜가 2026-09-09 입니다. 오늘 기준 71일치가 비어 있습니다.**
데이터 접근이 막힌 게 아니라 **갱신이 사람 손에 달려 있어서** 생긴 공백입니다.
이것이 2장에서 말씀드릴 문제의 실제 결과입니다.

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
그리고 1장에서 보신 대로, 두 달쯤 지나면 안 누르게 됩니다.

---

## 3. 요청사항 ① — 비대화형 자격증명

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

### 안 C — 일 1회 배치 산출물 제공

IT 쪽에서 배치를 돌려 지정 공유폴더에 떨어뜨려 주셔도 됩니다.

- 위치: `\\daesan\부서\설비검사팀\...\ecms_daily\`
- 산출물 ①: 전일 `ecms_daily_report` 신규분 CSV (UTF-8, 헤더 포함, 전 컬럼)
- 산출물 ②: 전일 고정장치검사 성적서 PDF 본문 텍스트
- 주기: 매일 06:00 이전

---

## 4. 요청사항 ② — 성적서 소견 본문 테이블 (이번 요청의 핵심)

### 4.1 무엇이 없는가

eCMS 일일점검 테이블에는 **검사 소견도, 점검 제목도 없습니다.**
설비·판정(양호/조치필요/…)·조치결과까지만 있습니다.

**"무엇을 점검했고 무엇이 어떻게 잘못됐는가"는 성적서 PDF 안에만 있습니다.**

예 (2026-08-27, NCC팀 E1-EA1117A TLE 개방검사):

```
5) 검사결과:
 -Top Oval Header Tubesheet 상부에 부분적으로 Coke 조각 퇴적된 상태
 -Gas Outlet Chamber(Channel) 내면 부식경향 없으며 10" Outlet Nozzle 내부 이물질 퇴적없이 양호
6) 대책 및 후속진행:
 -Tubesheet 상부에 퇴적된 Coke 조각 Cleaning 조치필요
 -Gas Inlet Chamber(BTM Cone) 개방 후 추가검사 예정
```

### 4.2 직접 해 봤습니다 — 그리고 한계가 분명해졌습니다

본문 읽기 **자체는 지금도 됩니다.** MCP 게이트웨이의 SQL 에서

```sql
SELECT variant_get(ai_parse_document(content),
                   '$.document.elements','array<struct<content:string>>').content
FROM read_files('/Volumes/bronze/ecms/volume/2026-08-0*/', format => 'binaryFile')
```

로 텍스트가 나옵니다. `ecms_daily_report.volume_path` 와 join 하면 됩니다
(볼륨 쪽 `path` 에 `dbfs:` 접두어가 붙으니 떼고 비교).

**2026-09 ~ 11 에 걸쳐 이 방식으로 4,482건을 실제로 뽑았습니다.** 그 과정에서 측정된 값입니다.

| 항목 | 실측값 |
|---|---|
| 파싱 속도 | 건당 0.93초 (Databricks 병렬 처리) |
| MCP 쿼리 시간 상한 | **60초** — 초과 시 statement 취소 |
| → 1회 호출당 안전 처리량 | **55~88건** (대상 수가 많으면 시간초과) |
| 실제 확보 | **4,482건 / 32,793건 (13.7%)** |
| 소요 | 2개월, 수백 회 수작업 호출 |

막히는 것은 호출 횟수가 아니라 **결과가 전부 대화창으로 들어온다**는 점입니다.
성적서 한 건이 0.5~2.5KB 이고, 한 번에 40~55건이 돌아오면 그것만으로 수만 자입니다.
**남은 28,311건을 같은 방식으로 받으려면 현실적으로 불가능한 양의 대화가 필요합니다.**

### 4.3 더 큰 문제 — 지금 확보분은 '조치필요'에 편중돼 있습니다

처리량 한계 때문에 대상을 `check_state IN ('조치필요','이상')` 으로 좁혀 작업했습니다.
**그 선택이 틀렸다는 것이 실제 조회에서 드러났습니다.**

| 판정 | 점검건수 | 성적서 PDF 있음 | 저희가 확보한 본문 |
|---|---:|---:|---:|
| 조치필요 | 10,089 | 8,179 | 4,399 |
| 이상 | 371 | 129 | 89 |
| **양호** | 48,915 | **22,102** | **0** |
| **경향관리** | 8,622 | **2,241** | **4** |
| 주의 | 1,952 | 423 | 0 |
| | | **고유 32,793** | **4,482** |

**양호·경향관리 성적서 24,494건에 접근하지 못하고 있습니다.**

이게 왜 문제인지 실제 사례로 말씀드립니다. 최근 **"NCC팀이 2022년 이후 Spring Support 를
언제 점검했는가"** 를 조회할 일이 있었습니다. 점검 제목이 테이블에 없으니 본문을 뒤져야 하는데,
확보분이 조치필요뿐이라 **문제가 생긴 건만 5건** 나왔습니다.

- 2022-06 E1-PA301 Clamp·Spring Support 부식 (미조치)
- 2022-12 E1-BA104 Spring Hanger & Support 56개소 전수점검
- 2022-12 E1-BA111 14"Q.O HDR Spring Support 70mm 이탈 (미조치)
- 2022-11 E1-GB302B Spring Support 고정 Bolt 파단
- 2025-04 E1-GB302A~C Spring Support 55개 중 4개소 파단·부식 (미조치)

**2023년과 2024년이 통째로 비어 있습니다.** 그런데 그게 "점검을 안 했다"인지
"점검해서 양호로 끝났다"인지 **지금 데이터로는 구분이 안 됩니다.**

검사 이력 관리에서 이 구분은 중요합니다. 점검 주기 준수 여부, 손상 진행 추이,
"이 설비는 마지막으로 언제 봤나" — 전부 **양호 판정 기록이 있어야** 답할 수 있습니다.
문제가 난 기록만 모으면 그건 이력이 아니라 사고 목록입니다.

### 4.4 그래서 부탁드리는 것

저희 쪽에서 카탈로그에 테이블을 만들 권한은 없습니다(있어도 임의로 만들지 않겠습니다).
아래 중 하나를 부탁드립니다.

**(권장)** `maintenance` 카탈로그에 아래 테이블을 만들고 **일 1회 증분 갱신**해 주십시오.
저희는 읽기만 하면 됩니다.

```
maintenance.inspection_report.ecms_report_text
  volume_path   STRING      -- ecms_daily_report.volume_path 와 1:1
  check_date    DATE
  text          STRING      -- ai_parse_document 로 뽑은 본문
  parsed_at     TIMESTAMP
```

| | |
|---|---|
| 초기 적재 대상 | **고정장치검사 성적서 전량 32,793건** (판정 무관 — 4.3 참고) |
| 초기 소요 | 32,793 × 0.93초 ≒ **8.5시간** (1회성, 야간 배치 가능) |
| 이후 증분 | 하루 30~50건 → **1분 이내** |
| 이미 확보한 4,482건 | 중복 작업 피하실 수 있게 `volume_path` 목록을 CSV 로 드리겠습니다 |

대안으로 **쓰기 가능한 스키마**를 하나 열어 주시면(예: `maintenance.dev_동력팀`)
위 테이블을 저희가 만들어 채우겠습니다. 3장 안 B(서비스 프린시펄)를 주셔도
저희 PC 에서 시간제한 없이 돌릴 수 있습니다.

---

## 5. 보안 관련 정리

- **읽기 전용만 필요합니다.** 쓰기·삭제 권한 불필요
  (4.4 의 대안을 택하실 경우에만 지정 스키마 1개에 쓰기 필요).
- 대상 데이터는 이미 제 계정으로 조회 가능한 범위이며, **권한 확대 요청이 아니라
  비대화형 접근 수단 요청**입니다.
- 캐시는 사내 PC 로컬 디스크(`D:\Cowork\library_for_stationary_equipment\webapp\data\`)에만 저장되며
  외부 전송 없습니다.
- 개인정보는 검사자 성명뿐이고 원본과 동일 범위입니다.

---

## 6. 받고 나면 저희가 할 일

앱 쪽 변경은 작습니다. eCMS 조회가 `webapp/ecms_cache.py` 한 모듈에 모여 있고
캐시 갱신은 `webapp/ecms/refresh_ecms.py` 하나입니다.

1. `databricks-sql-connector` 설치 후 접속 모듈 작성
2. 작업 스케줄러 등록 (1일 1회, 증분 갱신) → `refresh_ecms.bat` 폐기
3. `ecms_report_text` 를 읽어 소견 전문검색 구현
   → "CUI 로 조치필요가 났던 배관 전부", "Spring Support 를 점검한 이력 전부",
     "Coke 퇴적 이력이 있는 TLE" 같은 조회가 가능해집니다

---

## 문의

동력팀 곽승현 · seunghyun.kwak@htpchem.com

**참고 문서**
- `D:\Cowork\library_for_stationary_equipment\webapp\ecms\README_ecms.md` — 현재 연동 구조와 갱신 절차
- `D:\Cowork\library_for_stationary_equipment\webapp\ecms\refresh_prompt.md` — 증분 갱신 지시서(현재 수동 절차)
