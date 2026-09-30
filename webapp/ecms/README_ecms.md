# eCMS 검사이력 연동

## 무엇이 붙었나

설비 상세 화면의 **검사이력 타임라인**에 eCMS 이력이 함께 얹힌다.
별도 구역을 만들지 않고 기존 `ECMS` 배지·판정 배지가 그대로 작동하도록 같은 형식으로 넣었다.

| 데이터 | 건수 | 기간 | 원본 |
|---|---:|---|---|
| 일일점검 | 69,482 | 2021-08-01 ~ 2026-08-28 | `maintenance.inspection_report.ecms_daily_report` |
| ↳ 고정장치검사 | 32,814 | 〃 | 성적서 PDF 파일명 보유 (설비 12,915종) |
| 고정기계 검사이력 | 2,921 | 2018-01-02 ~ 2025-06-27 | `maintenance.inspection_pm_history.equipment_inspection_stationary_pm` |

### 1) 기존 이력을 덮지 않고 **보강**한다

`equipment.json` 의 정적 ECMS 이력과 (점검일 + 점검항목) 이 겹치면 행을 새로 만들지 않고
**빈 판정만 캐시 값으로 채운다.** 정적 이력에는 `result` 가 비어 있는 경우가 많은데
캐시에는 판정(양호/조치필요)·조치결과·검사자·성적서 유무가 있다.

> 예 (U1-DA2302A): 2025-11-18 개방검사가 판정 없음 → **조치필요**,
> 2025-11-21 Resin 교체가 판정 없음 → **양호** 로 채워졌다.

겹치지 않는 캐시 이력은 새 항목으로 추가된다.

### 2) **고정기계 검사이력**이 새로 들어온다

문제점 · 원인 · 대책 · 조치결과 · NCR번호 · 감육률 · 손상현상코드 · 설비제원이 담긴
가장 내용이 풍부한 이력이다. 타임라인 항목을 펼치면 전문이 나온다.

### 3) `equipment.json` 에 **없는 설비도 열린다**

캐시에는 설비가 14,984종 있는데 `equipment.json` 은 파일럿 몇 건뿐이다.
그래서 두 가지를 붙였다.

- **첫 화면 검색** — 2글자 이상 입력하면 등록 설비 필터에 더해 eCMS 설비를 찾아
  `eCMS 검사이력에서 찾음` 구역에 카드로 보여준다 (`/api/ecms/search`)
- **상세 화면 폴백** — `equipment.json` 에 없어도 eCMS 이력이 있으면 그 설비로 화면을 연다.
  설계제원은 고정기계 이력의 재질·유체·운전조건이 있으면 채우고, 없으면 **공란으로 둔다**

## 구성

| 파일 | 역할 |
|---|---|
| `webapp/data/ecms_daily.sqlite` | 캐시 (생성물, 약 22MB) |
| `webapp/ecms_cache.py` | 조회 모듈 — app.py 가 쓴다 |
| `webapp/ecms/build_ecms_cache.py` | 캐시 전체 빌드 |
| `webapp/ecms/refresh_ecms.py` | 증분 반영 (`since` / `apply`) |
| `webapp/ecms/from_toolresult.py` | MCP 결과 → JSON 변환 |
| `webapp/ecms/refresh_prompt.md` | 갱신 지시서 |
| `webapp/ecms/extract/` | 추출 원본 (daily / stationary / report) |
| `webapp/ecms/IT_REQUEST_ecms.md` | **IT 요청서 — 무인 자동화용 권한** |

> 캐시 파일이 없어도 앱은 그대로 돌아간다. 타임라인 위에 주황색 안내만 뜬다.

## 왜 캐시인가

원본은 사내 Databricks 다. 이 PC 에는 Databricks 자격증명이 없고
(`databricks-sql-connector` 미설치, `~/.databrickscfg` 없음), 사내 MCP 게이트웨이는
**대화형 OAuth** 라 웹앱이 직접 붙을 수 없다.

## 갱신

증분만 받으면 된다. 하루치가 100~160건이라 1분이면 끝난다.

```
py -3.12 webapp\ecms\refresh_ecms.py since     ← 캐시의 마지막 점검일 확인
```

그 뒤 Claude Code 에게 `webapp\ecms\refresh_prompt.md` 를 따르라고 하면
신규분을 받아 반영한다. 같은 날짜를 다시 넣어도 기존 행을 지우고 다시 넣으므로
**여러 번 돌려도 중복되지 않는다** (실데이터 검증: 69,482 → 69,482).

반영 후 **서버 재시작이 필요하다** — `waitress` 는 자동 리로드가 없다.

> ⚠️ **완전 무인 자동화는 현재 불가능하다.** 대화형 OAuth 때문에 `claude -p` /
> 작업 스케줄러에서 인증이 안 된다(두 번 시험, 두 번 다 같은 이유로 실패).
> 개인 OAuth 토큰을 스크립트로 재사용하는 우회는 택하지 않았다 — 토큰 회전 시 깨지고
> 시스템이 개인 계정에 묶인다. `IT_REQUEST_ecms.md` 를 IT 에 보내면 된다.

## 전체 재구축

```
py -3.12 webapp\ecms\build_ecms_cache.py webapp\ecms\extract webapp\data\ecms_daily.sqlite
```

추출본이 `webapp/ecms/extract/` 에 있어야 한다. 새로 뽑으려면 Claude 에게 요청한다
(MCP 응답이 약 268KB 에서 잘려 행번호 창으로 나눠 받고 누락 구간을 메우는 절차가 필요하다).

## 담기지 않은 것 — 성적서 소견 원문

일일점검 테이블에는 **소견 텍스트 컬럼이 없다.** 판정까지만 있고 "무엇이 어떻게
잘못됐는가" 는 성적서 PDF 안에만 있다. PDF 를 열면 검사자가 쓴 `검사결과 / 원인 / 대책`
이 그대로 나온다.

### 성적서 본문은 SQL 한 번으로 읽힌다 (2026-09-06 확인)

별도 볼륨 권한 없이 **MCP `sql` 도구(source=databricks)** 로 PDF 를 읽고 텍스트로 풀 수 있다.
예전 서술("MCP 로는 불가, 볼륨 읽기 권한 필요")은 이 방법을 몰라서 쓴 것이라 틀렸다.

```sql
-- 1) 그 날짜 폴더의 성적서 파일 목록 (경로는 ecms_daily_report.volume_path 와 같다)
SELECT path, length FROM read_files('/Volumes/bronze/ecms/volume/2026-09-02/', format => 'binaryFile')
WHERE path LIKE '%운영1팀%';

-- 2) 본문 추출 — 문단(text)·표(table, HTML)·사진 설명(figure) 이 JSON 으로 나온다
SELECT substring(to_json(ai_parse_document(content)), 1, 60000)
FROM read_files('/Volumes/bronze/ecms/volume/2026-09-02/', format => 'binaryFile')
WHERE path LIKE '%QF5FAdLlC%';          -- volume_path 끝의 해시로 한 건 지정
```

`ai_parse_document` 결과의 `document.elements[].content` 를 이어 붙이면 검사자가 쓴
`검사결과 / 원인 / 대책` 원문이 그대로 나온다. 표는 `<table>` HTML 로, 사진은 `description`
(영문 요약) 으로 온다 — 사진 자체는 이 경로로 받지 못한다.

**한계**: 한 건에 약 9초, MCP 응답은 약 268KB 에서 잘린다. 32,788건 전량은 80시간 이상이라
이 경로로는 맞지 않는다 — 전량은 Databricks 쪽에서 배치(노트북/잡)로 돌려 결과 테이블을 만드는
편이 맞다. **소수 건(설비·날짜 지정)은 이 SQL 로 즉시 뽑는다.** 뽑은 본문은 PDF 파일명(해시)
그대로 `.txt` 로 `webapp/ecms/report_text/` 에 두고 `import_report_text.py` 로 적재한다.

첨부 사진: `attached_files` 는 **파일명만** 있고 경로 컬럼이 없으며, 실제 사진은
성적서 PDF 안에 삽입되어 있다 (사진 없는 성적서 10KB 내외 / 있는 성적서 180~610KB).

## 데이터 주의사항

1. **동일 검사가 2행 중복** — 내용 동일, 성적서 PDF 해시만 다름.
2. **`ncr_check_yn` 이 사실상 무의미** — 전건 `-`, `Y` 가 하나도 없다.
   성적서 본문에 "NCR 발행" 이 적힌 건도 비어 있다.
3. **설비명 앞뒤 공백** — `' 3”P92109-AA1 '` 등. `machine_key` 로 정규화해 매칭한다.
4. **설비 태그 오기재가 position 으로 전파** — 성적서 제목 오기가 그대로 들어온다.
5. **고정/회전 분류는 성적서 파일명 접두어로 판정한다** (`고정장치검사_` / `회전기계검사_`).
   점검항목 키워드 추측보다 정확하다. 회전기계 행도 버리지 않고 `is_fixed=0` 으로 남겼다.

## 공장 × 설비종류 훑어보기 — `/ecms` (2026-09-07)

고정장치검사 기록을 **공장(팀) × 설비종류 × 판정 × 연도**로 거르는 화면. API 는 `/api/ecms/browse`,
분류 안 된 접두어 목록은 `/api/ecms/unclassified`. 코드는 `webapp/ecms_browse.py`.

eCMS 표에는 설비종류 컬럼이 없어 **설비명 접두어로 종류를 정한다.** 그 표가
`webapp/ecms/equipment_types.py` 하나에 있고, 접두어의 뜻은 2026-09-07 곽승현이 확인했다
(EA·ED·EE·EH 열교환기, EC 공랭식, EF Cooling Tower, EG Deaerator, DA 탑, DC 반응기, FA 드럼/용기,
FD·STR 필터/스트레이너, FB·TK 탱크, FE Silo, FF Dryer, FG Silencer, FC Separator, BA 가열로,
BI·BJ Stack, SBR 배관, SXB Expansion Joint, AF Fender, Y1-HRSG 가열로, H·Z·JJ·PA·JF·HB·ME·CF·GR 기타,
BF/BH/BB/SC/AD 는 글자 그대로).
팀 이름도 같은 파일에서 합친다(수처리·발전설비→동력팀, Splitter #1/#2→방향족1/2팀, A1-KERO·HDS→방향족1팀,
저유과→운영1팀, LLDPE(n-Hexane)→LLDPE생산팀, 촉매 둘→촉매생산팀(ACP), 빈값→미지정).

규칙 몇 가지는 데이터를 보고 정한 것이다:
- **SAP 설비번호(300053069 같은 순수 숫자) 기록 6천여 건은 '그 설비 주변 배관' 점검**이다 —
  위치의 'A1-FA161 남쪽' 은 위치일 뿐 검사 대상이 아니다. 배관으로 분류한다(Pipe Rack·Jetty 는 구조물).
- 회전기기 태그(GA/GB/GC…) 아래 기록은 접미(-EA01 → 열교환기, Line → 배관)로 부속 설비를 찾고,
  없으면 고정기계 화면에서 뺀다.
- 모르는 접두어는 숨기지 않고 '미분류' 탭에 접두어와 함께 보인다. 표에 한 줄 추가하고 서버를 재시작하면 옮겨진다.

분류는 DB 컬럼이 아니라 **읽을 때** 한다 — 캐시 빌드·갱신 스크립트는 건드리지 않았고, 표를 고치면
서버 재시작만으로 반영된다. 3만 행 분류는 0.5초.


## 성적서 소견 — 왜 12건뿐인가 (2026-09-09 실측)

성적서 본문은 `ai_parse_document` 로 잘 읽힌다. 막히는 건 **경로의 처리량**이다.

| | |
|---|---|
| 파싱 | 50건 / 46초 (건당 0.93초, Databricks 병렬) |
| MCP 쿼리 상한 | 60초 → 1회 약 40건 |
| 조치필요·이상 | 8,297건 → 호출 약 200회 |
| 결과 | 전부 대화창으로 들어옴 — 8,297건이면 수백만 자 |

그래서 **전량은 대화형으로 못 한다.** Databricks 안에 테이블로 남기는 배치가 필요하고,
그건 `IT_REQUEST_ecms.md` 4장으로 요청해 뒀다.

### 지금 할 수 있는 것 — 소수 건 조회

설비 하나나 며칠치처럼 **40건 이하**면 바로 된다. 대상만 join 으로 좁힌다.

```sql
WITH want AS (
  SELECT DISTINCT volume_path AS p
  FROM maintenance.inspection_report.ecms_daily_report
  WHERE check_state IN ('조치필요','이상') AND volume_path LIKE '%고정장치검사%'
    AND to_date(check_date) BETWEEN DATE'2026-08-01' AND DATE'2026-08-10'
),
src AS (
  SELECT replace(path,'dbfs:','') AS path, content
  FROM read_files('/Volumes/bronze/ecms/volume/2026-08-0*/', format => 'binaryFile')
)
SELECT concat_ws('~|~',
  regexp_extract(s.path,'[^/]+$',0),
  regexp_replace(substr(concat_ws(' ',
    variant_get(ai_parse_document(s.content),'$.document.elements','array<struct<content:string>>').content
  ),1,2500),'[\r\n\t]+',' ')
) AS r
FROM src s JOIN want w ON s.path = w.p
```

함정 두 가지:
- 볼륨 쪽 `path` 에는 **`dbfs:` 접두어**가 붙는다. 떼고 비교해야 join 이 맞는다.
- `ai_parse_document` 는 **VARIANT** 를 돌려준다. `.` 로 못 파고들고 `variant_get(..., 타입)` 을 써야 한다.

받은 결과는 `report_text/<PDF이름>.txt` 로 저장한 뒤 `import_report_text.py` 로 적재한다.

## 손상기구별 보기 — `/ecms?mode=dm` (2026-09-10)

NCR 문서의 **손상기구**를 설비 태그로 eCMS 점검이력에 붙인 화면. 코드는 `webapp/dm_link.py`,
API 는 `/api/dm-link`(기구 목록) · `/api/dm-link/<id>`(기구 하나의 설비 목록) · `/api/equipment-dm/<태그>`(설비 하나의 기구 이력,
설비 상세 화면의 "NCR 손상기구" 카드가 쓴다).

재료 세 가지:
- `NCR_Audit/report/dm_index.jsonl` — 판정단위(10,782건)마다 검사원 판단과 엔진 후보. `NCR_Audit/src/dm_index.py` 가 만들고
  `run_pipeline.ps1` 4b 단계에 들어 있다. compare_dm.py 와 **같은 규칙**(입력 구성·항목 단위·측별 병합)을 그대로 불러 쓴다.
- `webapp/data/ncr_body.sqlite` — NCR 본문에서 뽑은 설비태그. 추출 문서와는 (연도, 폴더ID) 로 잇는다 (9,129건 중 9,101건 연결).
- eCMS 캐시 — 설비 태그 사전이자 점검이력.

손상기구 출처는 둘이고 화면에서 구분한다. **확정** = 검사원이 [원인]에 기구 이름을 적은 것(932 판정단위).
**추정** = 엔진 1순위가 신뢰도 '보통' 이상(≥40점)인 것(5,162). '낮음'·'매우 낮음' 4,395건은 기구 연결에 쓰지 않는다 —
15.6점 동점 세 개가 나오는 문서는 판정이 아니라 잡음이다.

설비 태그는 eCMS·고정기계 이력에 **실재하는 태그만** 인정한다(`ncr_open.tags_in` 재사용). 우선순위는 본문 주설비(prim_tags) →
Design Data 태그 → 본문 태그 → 제목. 태그를 못 붙인 판정단위(1,212건, CUI 가 450 — 라인번호만 있는 배관)는 숫자로만 보인다.

상태는 마지막 NCR 날짜(제목 끝 `(220720)`) 이후의 eCMS 기록으로 판정한다:
`조치필요 지속`(최근 판정 조치필요·이상, 조치결과에 '완료' 없음) · `NCR 이후 미점검`(마지막 점검이 NCR 보다 앞) ·
`양호 확인` · `경향관리·주의` · `eCMS 이력 없음`.

색인을 다시 만들면(`run_pipeline.ps1`) 웹앱은 파일 mtime 을 보고 자동으로 다시 읽는다. 서버 재시작 불필요.

### 손상기구별 화면 — 2026-09-10 보완

- **사건 단위로 센다.** 같은 NCR 이 `[NCR]`·`[NCR조치완료]`·`rev.N` 으로 여러 문서라 문서 수로 세면 두 배가 된다.
  `ncr_open.title_core` 로 묶은 '사건' 수를 보이고 문서 수는 괄호로 남긴다 (U1-FB803A: 문서 8 → 사건 4+1).
- **배관은 라인번호로 붙인다.** eCMS `2"P9625-AA1-T` 와 NCR `8”LC003-AA5-H Line` 처럼 표기가 달라 사이즈 접두를 떼고
  '유체코드+번호' 로 대조한다(등급은 양쪽에 있을 때만). Design Data 태그가 배관 꼴이면 설비태그보다 먼저 본다 —
  제목의 펌프 태그에 붙어 버리는 것을 막기 위해. 태그 못 붙인 판정단위 1,212 → 1,023, CUI 연결 설비 622 → 677.
- eCMS 의 `…-AA1` / `…-AA1 Line` 이중 표기는 뒤의 Line 을 떼어 한 설비로 본다.
- 사건 묶기 때 제목 끝 날짜 `(240904)`·`(2012-09-24)` 는 뗀다 — 조치완료본은 날짜가 새로 찍혀 다른 사건으로 갈라졌다
  (＃1 Jetty 배관: 문서 12 → 사건 8).
- CSV 내려받기: 설비종류별 `/ecms/export.csv?…`, 손상기구별 `/api/dm-link/<id>/export.csv?…` (현재 필터 그대로).
