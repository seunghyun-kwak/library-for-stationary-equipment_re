# 고정기계 검사이력 관리 시스템

한화토탈에너지스 동력팀 고정기계 검사 담당(곽승현)이 만든 로컬 웹 시스템.
흩어져 있던 검사 자료 — eCMS 점검기록, NCR 문서, MAPS 검사보고서 — 를 **설비번호 하나로**
묶어 보고, 검사계획 → 결과 → NCR 발행·추적 → 분석의 업무 흐름을 한 곳에서 돌리고,
API RP 571 손상기구 지식으로 검사결과를 판정한다.

이 문서는 **전체 지도**다. 화면별로 무엇을 보여주고, 그 데이터가 어디서 오고, 어떻게 갱신하는지를
한 자리에 적었다. 세부는 각 모듈 README 로 이어진다.

> 위치 `D:\Cowork\library_for_stationary_equipment` · 서버 `http://localhost:5000` (사내 동료는 `http://<이 PC IP>:5000`)
> 최근 갱신 2026-09-10

---

## 1. 화면 (상단 메뉴 순서)

| 메뉴 | 주소 | 무엇을 보여주나 | 데이터 출처 | 문서 |
|---|---|---|---|---|
| 🔍 **통합검색** | `/search` | 설비번호·키워드 하나로 eCMS·MAPS·NCR 세 곳을 동시에 검색. 자동완성 | eCMS 캐시 + 공유폴더 MAPS/NCR SQLite | `webapp/search_all.py` |
| **업무 현황판** | `/workboard` | 검사도래·NCR발행필요·미조치 리마인드 알람, 오늘 할 일 | `inspection.db` (workflow) | [workflow/README](webapp/workflow/README.md) |
| **검사계획** | `/plans` | 계획 등록·실시 반영, 다음 회차 자동 생성 | `inspection.db` | 〃 |
| **NCR 추적** | `/ncrboard` | 발행/임시조치/부분조치/조치완료 상태판, 기한 경과 표시, 작업 가능시기 | `inspection.db` | 〃 |
| 🚩 **미결 NCR** | `/ncr-open` | NCR 아카이브 9,221건 중 진짜 미결만 골라 재발/미결/서류미비 다섯 갈래로. CSV 내려받기 | 공유폴더 NCR DB + `ncr_body.sqlite` + eCMS 캐시 | [ncr_open_README](webapp/ncr_open_README.md) |
| **NCR 분석** | `/analysis` | 설비종류·손상기구별 집계, 반복고장·만성설비, 검사주기 조정 의견 | `inspection.db` | workflow/README §3 |
| **손상기구 판정** | `/damage` | 검사 소견 + 재질·온도·유체를 넣으면 API 571 손상기구 후보를 점수순으로. 배제 사유·감별 요령·NCR 초안 | `API571_KB` 판정 엔진 | [API571_KB/README](API571_KB/README.md) |
| **eCMS 점검현황** | `/ecms` | ① 설비종류별: 공장(팀) × 설비종류 × 판정 × 연도 ② 손상기구별: NCR 손상기구 ↔ eCMS 점검이력 연결, 설비별 상태(조치필요 지속 / NCR 이후 미점검 / 양호 확인 …). 둘 다 CSV | eCMS 캐시 + `dm_index.jsonl` + `ncr_body.sqlite` | [ecms/README_ecms](webapp/ecms/README_ecms.md) |
| **설비 목록** | `/` | 등록 설비 카드 + eCMS 설비 검색 → 설비 상세 | `equipment.json` + eCMS 캐시 | — |
| **대시보드** | `/dashboard` | 계획·결과·NCR·알람 요약 수치 | `inspection.db` | — |

**FMS (별도 서버, 포트 5100)** — `FMS/FMS_server_start.bat`. 새 디자인(`stitch_ (3)`)으로 설비 하나를 6개 탭(EDISON·ECMS·NCR·MAPS·손상기구·RBI)에서 보는 "고정장치 360" 화면. 데이터는 아래 모듈을 그대로 불러 쓴다 → [FMS/README.md](FMS/README.md)
다른 PC 에서는 **http://1108190-PC:5100** (사내망, 이 PC 가 켜져 있을 때) — 배치 실행 시 `FMS/FMS_link.url` 바로가기도 생성. 상세는 FMS/README "공유 링크". 디자인 원본 code.html 은 **http://1108190-PC:5100/design**.
**VIBEHub 배포판** — 같은 화면을 사내 플랫폼 앱으로 올렸다: **https://vibe-hub.hanwha-total.net/synth/fixed-equipment-inspection/** (팀 공개, PC 꺼져 있어도 열림).
앱 저장소는 `Fixed-equipment-inspection/fixed-equipment-inspection/`(별도 git, main push = 자동 배포). 원본 모듈·데이터는 `core/` 에 스냅샷으로 들어가고 쓰기는 앱 전용 PostgreSQL. MAPS·NCR 아카이브 원문(공유폴더)과 검사계획은 미연동 → [앱 README](Fixed-equipment-inspection/fixed-equipment-inspection/README.md).

**설비 상세** `/equipment/<설비번호>` — 위 모든 것이 모이는 화면. Design Data, 이력 요약, **NCR 손상기구 카드**,
EDISON 도면, 검사이력 타임라인(eCMS·NCR·MAPS·검사계획·결과·보수작업이 한 줄로), 보고서 작성(양식 자동 채움)·업로드.
`equipment.json` 에 없는 설비도 eCMS 이력이 있으면 열린다.

---

## 2. 데이터 층

| 층 | 무엇 | 규모 | 어디에 | 갱신 |
|---|---|---:|---|---|
| **eCMS 점검기록** | 일일점검(판정·조치결과·검사자·성적서 PDF 파일명) + 고정기계 검사이력 | 69,903 / 2,921건, 2021-08~2026-09-08 | `webapp/data/ecms_daily.sqlite` (캐시, 생성물) | `webapp/ecms/refresh_prompt.md` 절차 — Databricks 원본을 MCP 로 받아 `refresh_ecms.py apply` |
| **eCMS 성적서 소견** | 검사자가 쓴 검사결과·원인·대책 본문 (PDF 안에만 있음) | 13건 적재 / 32,766건 | `ecms_daily.sqlite` `report_text` | 소수 건은 SQL(`read_files`+`ai_parse_document`) 로 즉시, 전량은 IT 요청(배치) |
| **NCR 문서** | 보수작업 요청서 원본(DRM docx) → 전량 추출본 | 9,221건 아카이브 / 9,116건 추출 | 원본 공유폴더 `\\daesan\…\mydrive_NCR`, 추출본 `NCR_Audit/data/full/*.jsonl` (50 MB) | 신규분은 `NCR_Audit/run_extract.ps1` (Word COM, 약 20건/분) |
| **NCR 본문 태그** | .mht 본문에서 뽑은 설비태그·문제점·원인·대책 | 9,059건 | `webapp/data/ncr_body.sqlite` | `webapp/ncr/extract_mht.py` |
| **NCR 감사·색인** | 문서별 지적사항, 판정단위별 손상기구(검사원 확정·엔진 추정) | 9,129 문서 / 10,782 판정단위 | `NCR_Audit/report/audit_full.jsonl`, `dm_index.jsonl` | `NCR_Audit/run_pipeline.ps1` (전 6단계, 약 10분) |
| **MAPS 검사보고서** | 검사보고서 + 첨부 | 15,042건 + 첨부 17,958개 | 공유폴더 `maps_inspection_reports` SQLite (읽기전용) | 부서 공유폴더가 원본 |
| **API 571 지식베이스** | 손상기구 66종 — 원문 + 한글 판별계층 + 판정 규칙 | 66종 | `API571_KB/data/api571_kb.json` (규칙 원본은 `src/kb_meta.py`) | `python API571_KB/src/build_kb.py` 후 테스트 |
| **업무 데이터** | 검사계획·결과·NCR 상태·작업·알람 — **다시 만들 수 없는 실제 데이터** | 계획 59 · 결과 29 · NCR 318 · 알람 325 | `webapp/data/inspection.db` | 화면에서 입력 |
| **도면** | EDISON P&ID·도면 PDF | — | `Back_Data/EDISON` | — |

원본은 회사 시스템(Databricks·공유폴더)에 있고, 이 PC 에는 **캐시와 추출본**만 있다. 캐시가 없어도 앱은 돌아간다 — 해당 구역에 안내만 뜬다.

---

## 3. 판정 엔진과 그 신뢰도

`API571_KB/src/dm_screener.py`. 온도·재질은 **하드 게이트**(불가능하면 배제, 사유 표시), 설비·유체·형상·키워드는 점수.
검사원이 NCR `[원인]`에 기구를 적은 **905개 판정단위**와 대조한 결과(2026-09-10):

| | 건수 | 비율 |
|---|---:|---:|
| 1순위 일치 | 576 | 63.6% |
| 상위 3 포함 | 192 | 21.2% |
| 불일치 | 137 | 15.1% |

**읽는 법**: 엔진 1순위는 참고값이다. 화면에서 신뢰도 `높음·보통·낮음·매우 낮음` 을 같이 보이고, 손상기구별 화면과
업무 흐름은 **낮음 이하를 이력에 넣지 않는다**. 검사원 확정(원인에 직접 쓴 것)과 엔진 추정은 어디서나 색과 글자로 구분한다.
남은 불일치 대부분은 API 571 이 스스로 "감별이 어렵다"고 적은 짝(열피로↔부식피로↔크리프, 갈바닉↔이종금속 용접)이거나 문서에 재질·운전조건이 없는 경우다.

회귀 테스트: `API571_KB/tests/test_*.py` 4개(pytest 없이 `python` 으로 실행) + `NCR_Audit/tests/test_build_case.py`. KB 를 고치면 빌드 → 테스트 → `compare_dm.py` 전량 대조까지 돈다. **총계만 보지 말고 판정단위별 전후 diff 를 본다** — 총계가 같아도 안에서 13건이 나빠진 적이 있다.

---

## 4. 운영

### 켜기 / 끄기
```
서버시작.bat  더블클릭      ← "Inspector Server" 검은 창이 서버. 최소화해 두고 닫지 않는다
```
- 이미 켜져 있으면 브라우저만 연다. 서버가 죽으면 그 창이 5초 뒤 자동 재시작한다.
- **끄기**: 검은 창 닫기. **코드 반영**: 검은 창에서 Ctrl+C → 5초 뒤 새 코드로 재시작.
- 부팅 자동시작은 2026-09-09 해제했다(수동 운영). 다시 걸려면 `System\자동시작_등록.bat` 관리자 실행.
- 다른 PC 접속이 안 되면 `System\방화벽_포트열기.bat`.

### 갱신
| 무엇 | 어떻게 | 빈도·시간 |
|---|---|---|
| eCMS 캐시 | Claude Code 에 `webapp\ecms\refresh_prompt.md` 를 따르라고 지시 (대화형 OAuth 라 무인 불가 — IT 요청 중) | 하루치 1분 |
| NCR 신규 추출 | `NCR_Audit\run_extract.ps1` → `verify_extract.py` 로 완결성 확인 → `run_pipeline.ps1` | 문서당 3초 |
| 손상기구 색인·감사 보고서 | `NCR_Audit\run_pipeline.ps1` (검증 → 감사 → 종결분석 → 대조 → 색인 → 수정안 → HTML) | 약 10분 |
| 설비종류·팀 매핑 | `webapp\ecms\equipment_types.py` 표 수정 → 서버 재시작 | — |

### 저장 (Git)
프로젝트 폴더 안 `.git` 에 로컬 저장. 작업 한 덩어리가 끝나면 커밋한다. 캐시 sqlite·표준 PDF·`.bak` 은 `.gitignore` 로 제외.
**`inspection.db` 는 업무 데이터라 커밋에 포함**된다(백업 목적). 외부 서버(GitHub 등)에는 올리지 않는다.

---

## 5. 폴더

```
library_for_stationary_equipment/
├─ README.md                 ← 이 문서
├─ 서버시작.bat               ← 서버 실행 (System/start_server.bat 호출)
├─ webapp/                   Flask 웹앱
│  ├─ app.py                 라우트 전체 (설비·검색·eCMS·손상기구 연결·보고서·판정)
│  ├─ serve.py               waitress 로 5000 포트
│  ├─ workflow/              검사계획→결과→NCR 추적→분석 (Blueprint, inspection.db)
│  ├─ ecms_cache.py          eCMS 캐시 조회 · ecms_browse.py 설비종류별 · dm_link.py 손상기구 연결
│  ├─ ecms/                  캐시 빌드·갱신 스크립트, 설비종류 표, README, IT 요청서
│  ├─ ncr_open.py · ncr/     미결 NCR 검출, .mht 본문 추출
│  ├─ search_all.py          통합검색 (공유폴더 SQLite)
│  ├─ templates/             화면 (base.html 이 메뉴)
│  └─ data/                  equipment.json · inspection.db · 캐시 sqlite (제외)
├─ API571_KB/                손상기구 지식베이스 + 판정 엔진 + 색인 문서 + 테스트
├─ NCR_Audit/                NCR 추출·감사·대조·색인 파이프라인, 보고서(report/)
├─ New_Report/               보고서 양식(Form)·업로드
├─ Back_Data/                ECMS PDF · EDISON 도면 · MAPS · NCR 표본 (Git 제외)
├─ System/                   실행 스크립트, NCR 생성기, 진단 도구
└─ _archive/                 이전 버전(inspection_system)
```

---

## 6. 알려진 한계와 대기 중인 결정

- **eCMS 무인 갱신 불가** — 사내 MCP 가 대화형 OAuth. `webapp/ecms/IT_REQUEST_ecms.md` 를 IT 에 보내면 풀린다(비대화형 계정 또는 배치 산출물).
- **성적서 소견 본문 13건뿐** — 전량 32,766건은 Databricks 배치가 필요(같은 IT 요청서 4장).
- **NCR 3건 열리지 않음** — `G1-H117R Double Pocket Vane Plate`(3개 폴더)·`E1-EG701 MC/HC Line` 은 DRM 읽기 권한, `PP3 GB960B UW Line Leak` 은 파일 손상. 작성자 조치 필요.
- **손상기구 연결에서 설비 태그를 못 붙인 판정단위 1,023건** — 라인번호 표기가 어느 쪽에도 없는 배관. 화면에 숫자로 표시된다.
- **eCMS 설비종류 미분류 351건**(1.1%) — 접두어 `S`·`U`·`IV`·`A2-PID-…`·`FW` 등. 뜻을 확인해 `equipment_types.py` 에 넣으면 된다.
- eCMS 표의 `ncr_check_yn` 은 전건 `-` 로 쓸 수 없다. 같은 검사가 2행 중복(PDF 해시만 다름)이다.
- NCR 아카이브의 `status` 는 제목 표기에서 뽑은 값이라 그대로 믿을 수 없다 — 미결 NCR 화면이 교차검증으로 거른다.

---

## 7. 더 읽을 것

- [API571_KB/README.md](API571_KB/README.md) — 지식베이스 구조, 판정 엔진 사용법, 색인 문서 5종, `docs/JUDGING_WORKFLOW.md`
- [NCR_Audit/README.md](NCR_Audit/README.md) — 문서 계열 3종, 지적 등급, 규칙을 고칠 때의 주의, 보고서 `report/지적사항_수정안.md`
- [webapp/workflow/README.md](webapp/workflow/README.md) — AS-IS/TO-BE 7단계, 자동화 규칙, 취약설비 판정 기준
- [webapp/ncr_open_README.md](webapp/ncr_open_README.md) — 미결 NCR 다섯 갈래 판정 논리, 설비 태그 사전 원칙
- [webapp/ecms/README_ecms.md](webapp/ecms/README_ecms.md) — eCMS 연동, 두 화면, 성적서 PDF 읽기, 데이터 주의사항
- [webapp/ecms/IT_REQUEST_ecms.md](webapp/ecms/IT_REQUEST_ecms.md) — IT 요청서 (비대화형 접근 권한)
