# 고정기계 검사이력 관리시스템 — 세션 인수인계

> 작성일: 2026-08-21

---

## 현재 시스템 상태

### 실행 방법
`run.bat` 더블클릭. 또는 터미널에서:
```bash
cd D:\Cowork\inspection_system
uvicorn main:app --reload
# → http://localhost:8000
```

> ⚠️ **반드시 http://localhost:8000 으로 접속할 것.**
> `static\index.html` 을 탐색기에서 더블클릭하면 `file://` 로 열려
> `/api/*` 호출이 전부 실패한다 (화면에 안내 배너가 뜬다).
>
> ⚠️ **인터프리터 주의.** 이 PC엔 Python 이 셋 있는데 하나만 쓸 수 있다.
> | 호출 | 실체 | 결과 |
> |------|------|------|
> | `python` | Microsoft Store 스텁 | exit 49, 아무것도 안 함 |
> | `py` (기본) | Python 3.14 (`C:\Python314`) | fastapi 없음 → ModuleNotFoundError |
> | `py -3.12` | Python 3.12 (LocalAppData) | ✅ fastapi 0.140 / uvicorn 0.51 |
> | `uvicorn` | 3.12 의 Scripts | ✅ |
>
> ⚠️ **`run.bat` 은 ASCII + CRLF 로 유지할 것.** cmd 는 .bat 을 OEM 코드페이지(949)로
> 읽고, LF-only 파일에서는 `goto` 이후 바이트 오프셋이 어긋나 명령이 조각나 실행된다.
> (한글 주석 + LF 조합으로 실제로 깨졌던 이력 있음)
>
> ⚠️ `index.html` 수정 후에는 브라우저 강제 새로고침(Ctrl+F5). 아니면 캐시된 옛 버전이 뜬다.

### 구조
| 파일 | 역할 |
|------|------|
| `D:\Cowork\inspection_system\main.py` | FastAPI 백엔드 (포트 8000) |
| `D:\Cowork\inspection_system\static\index.html` | 프론트엔드 |
| `D:\Cowork\inspection_system\run.bat` | 서버 실행 + 브라우저 열기 |
| `D:\Cowork\inspection_system\refresh_ecms.bat` | **eCMS 증분 갱신 (평소엔 이것만)** |
| `D:\Cowork\inspection_system\data\ecms_daily.sqlite` | eCMS 로컬 캐시 (생성물) |
| `D:\Cowork\inspection_system\tools\build_ecms_cache.py` | 캐시 전체 빌더 |
| `D:\Cowork\inspection_system\tools\refresh_ecms.py` | 캐시 증분 반영 (`since` / `apply`) |
| `D:\Cowork\inspection_system\tools\from_toolresult.py` | MCP 결과 → JSON 변환 |
| `D:\Cowork\inspection_system\tools\refresh_prompt.md` | 갱신 지시서 (bat 이 참조) |
| `D:\Cowork\inspection_system\tools\extract\` | 추출 원본 (daily / stationary / report) |
| `D:\Cowork\inspection_system\tools\README_ecms.md` | **eCMS 연동·갱신 절차** |
| `D:\Cowork\inspection_system\tools\IT_REQUEST_ecms.md` | **IT 요청서 (자동화용 권한)** |

### 현재 기능
- 설비번호/설비명 → MAPS 검사이력 + NCR 이력 + **정치기계 검사이력** + **eCMS 일일점검** 통합 조회
- 자동완성 (2자 이상 입력 시) — MAPS · NCR · eCMS 세 곳에서 모음
- 첨부 Word 파일 클릭 → Windows에서 직접 열기
- 상단 통계바 (검사이력 / 파일 / NCR / eCMS 건수·최신일자 / 정치기계 이력)

> eCMS 캐시(`data\ecms_daily.sqlite`)가 없어도 앱은 정상 동작한다.
> eCMS 구역만 안내 문구로 바뀐다. 갱신 절차는 `tools\README_ecms.md`.

---

## 데이터 현황

### 로컬 SQLite (현재 사용 중)
| DB | 경로 | 내용 |
|----|------|------|
| MAPS | `\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities\maps_inspection_reports\database\maps_inspection_reports.sqlite` | 검사이력 15,042건 / Word 파일 17,958개 |
| NCR | `\\daesan\...\mydrive_NCR\database\ncr_archive.sqlite` | NCR 문서 9,221건 / 설비태그 5,867건 |

> ⚠️ SQLite가 네트워크 드라이브에 있어 조회 시 지연 있음

### Databricks (사내 OLAP, 미래 연동 대상)
- `maintenance.inspection_pm_history.equipment_inspection_stationary_pm`
  - PM/BM 점검 결과, 문제점/원인/대책, NCR 연계 포함
  - **주의:** GA/GB로 시작하는 설비번호 = 회전기계 데이터 포함됨 (고정기계 필터 필요)
  - MAPS SQLite와 **다른 종류의 데이터** — 교체 아닌 병용 대상
- `maintenance.technical_document.p_id_processed` (EDISON)
  - P&ID ↔ 설비명 매핑 (설비명, 기술자료번호, EWR_No)
  - 현재 접근 가능

### eCMS (2026-08-30 연동 완료)
| 데이터 | 건수 | 기간 | 원본 |
|---|---:|---|---|
| 일일점검 | 69,482 | 2021-08-01 ~ 2026-08-28 | `maintenance.inspection_report.ecms_daily_report` |
| ↳ 고정장치검사 | 32,814 | 〃 | 성적서 PDF 파일명 보유 (설비 12,915종) |
| 정치기계 검사이력 | 2,921 | 2018-01-02 ~ 2025-06-27 | `maintenance.inspection_pm_history.equipment_inspection_stationary_pm` |

- **접근 가능하다.** DS팀 협의 없이 사내 MCP 커넥터로 조회된다 (세 데이터셋 전량 100% 수신 확인).
- MAPS 와 **겹치지 않는 별개 데이터**다. 교체가 아니라 병용.
- **고정/회전 분류는 성적서 파일명 접두어로 판정한다** (`고정장치검사_` / `회전기계검사_`).
  점검항목 키워드 추측보다 정확하다. 회전기계 행도 버리지 않고 `is_fixed=0` 으로 남겨
  설비를 직접 조회하면 나오게 했다 (표에서 `회전` 배지).
- **정치기계 검사이력이 내용이 가장 풍부하다** — 설비제원·감육률·손상현상코드·
  문제점/원인/대책/조치결과·NCR번호. 이게 붙으면서 **미결 NCR 추적**이 가능해졌다.
  예: `S2-FD2239B` 검색 → 2025-04 `NCR-S2-19`(터짐, 미조치) 와 2026-08 재발이 한 화면에.

#### 갱신 — `refresh_ecms.bat` 더블클릭
증분만 받는다(하루 100~160건, 1분). 같은 날짜 재적용해도 중복되지 않는다(실검증 완료).

> ⚠️ **완전 무인 자동화는 현재 불가능하다.** 사내 MCP 게이트웨이
> (`chemi-apps.hanwha-total.net/mcp`)가 **대화형 OAuth** 라 `claude -p` / 작업 스케줄러에서
> 인증이 안 된다. 두 번 시험해 두 번 다 같은 이유로 실패했다.
> 개인 OAuth 토큰을 스크립트로 재사용하는 우회는 택하지 않았다 — 토큰 회전 시 깨지고
> 시스템이 개인 계정에 묶인다. **`tools\IT_REQUEST_ecms.md`** 를 IT 에 보내면 된다.

#### 데이터 품질 지적 (검사이력 시스템 설계에 반영할 것)
1. **동일 검사가 2행 중복** — 내용 동일, 성적서 PDF 해시만 다름. 중복 제거 키 필요
   (설비 + 점검일 + 점검항목).
2. **`ncr_check_yn` 이 사실상 무의미** — 전건 `-`, `Y` 가 하나도 없다. 성적서 본문에
   "NCR 발행" 이 적힌 건도 비어 있다. NCR 추적은 NCR DB 로만 가능.
3. **설비명 앞뒤 공백** — `' 3”P92109-AA1 '` 등. `machine_key` 컬럼으로 정규화해 매칭.
4. **설비 태그 오기재가 position 으로 전파** — 성적서 제목 오기가 그대로 들어온다.
5. **검사일자 불일치 사례** — 성적서 이력 표기와 `equipment_inspection_stationary_pm`
   의 검사일자가 어긋난 건이 있다(3”P92109-AA1: 성적서 2025.10 vs DB 2024.10.04).
   부식속도·잔여수명 산정의 기준연도가 흔들리므로 확인 필요.

#### 담지 않은 것 — 성적서 소견 원문 (가장 큰 미결)
일일점검 테이블에는 **소견 텍스트 컬럼이 없다.** 판정까지만 있고 "무엇이 어떻게
잘못됐는가" 는 성적서 PDF 안에만 있다. PDF 를 열면 검사자가 쓴 `검사결과 / 원인 / 대책`
이 그대로 나온다 (2026-08-27 조치필요 13건은 실제로 뽑아 확인했다).

**MCP 로는 대량 추출이 불가능하다** — 응답이 약 268KB 에서 잘려 32,788건이면 8,000회 이상
호출해야 한다. 소수 건은 Claude 에게 설비·날짜를 주면 그때 뽑는다. 전량은 볼륨 읽기 권한 필요.

이게 붙으면 **소견 전문검색**이 된다 — "CUI 로 조치필요가 났던 배관 전부" 같은 조회.
지금은 설비번호로만 찾는다.

첨부 사진도 마찬가지다. `attached_files` 는 **파일명만** 있고 경로 컬럼이 없으며, 실제
사진은 성적서 PDF 안에 삽입되어 있다. 화면에는 개수만(`📎 3`), 파일명은 툴팁.

---

## 논의된 개선 방향

### 파일 파싱 전략 (결정: Lazy 방식으로 시작)
1. **Lazy 파싱**: 사용자가 카드 클릭 시 그때 Word 파일 파싱 → 내용 표시
   - 구현: `/api/parse-file?path=...` 엔드포인트 추가 (`python-docx`)
   - 한 번 파싱한 결과는 DB에 캐싱
2. **Phase 2/3**: 중요 설비 위주 배치 파싱 → 전문검색 가능하게

> DB 스키마에 `parsed_content TEXT` 컬럼 미리 추가해둘 것 (나중에 연결 용이)

### 검색 성능 (SQLite 이후 이전 시 적용)
이전할 DB에 따라:

| 대상 | 방법 |
|------|------|
| **PostgreSQL** | `CREATE INDEX ON table(equnr)` + `pg_trgm` 확장 (LIKE '%..%' 류도 빠름) |
| **Databricks** | Delta 테이블 + `OPTIMIZE ZORDER BY (equnr)` |
| **Elasticsearch** | `equnr`을 `keyword` 타입으로 인덱싱 (자동완성 + 전문검색 동시) |

> 설비번호 검색은 앞에 `%` 없는 LIKE (`equnr LIKE 'G1-DA6%'`) 또는 `=` 검색이므로 인덱스 효과 큼

---

## 로드맵

| Phase | 내용 | 상태 |
|-------|------|------|
| **Phase 1** | MAPS + NCR 통합 검색 로컬 웹앱 | ✅ 완료 |
| **Phase 2** | NCR 등록 · Follow-up 알림, Lazy 파싱, EDISON 연계 | 🔲 예정 |
| **Phase 3** | 검사계획-실적 매칭, ECMS 연계, 월간 현황 자동화 | 🟡 eCMS 연계 완료 (2026-08-30) |
| **Phase 4** | AI 보조 NCR 초안 작성 (API/ASME Code 기반) | 🔲 예정 |

---

## 다음 작업 후보

1. `/api/parse-file` 엔드포인트 구현 (Lazy 파싱)
2. `parsed_content` 컬럼 SQLite 스키마에 추가
3. SQLite → 새 DB 이전 시 인덱스 설계
4. Databricks `equipment_inspection_stationary_pm`에서 고정기계 필터 기준 찾기
5. **미결 NCR 자동 물림** — `NCR-S2-19`(2025.04, Strainer Wire Screen 터짐)가
   `미조치` 로 종결된 뒤 같은 설비(S2-FD2239B·FD2243B)가 2026.08 에 다시 조치필요로
   올라왔다. 미결 NCR을 다음 검사에 물려주는 장치가 없다. eCMS 이력이 붙었으니
   설비 기준으로 교차 검출이 가능해졌다.
6. **eCMS 무인 자동화** — `tools\IT_REQUEST_ecms.md` 를 IT 에 발송. 권한이 나오면
   `main.py` 의 `search_ecms()` / `search_stationary()` 두 함수만 교체하면 라이브 조회로
   바뀌고, `refresh_ecms.bat` 은 작업 스케줄러 잡으로 대체된다.
7. **참고자료 연계** — `\\Daesan\부서\설비검사팀\01 기술자료` 에 `01 Code`,
   `02 HTC Engineering Spec`, `Signal FFS 2023`, `KOSHA GUIDE`, `SOP` 가 있다.
   Phase 4 의 근거 자료로 연결할 것.
