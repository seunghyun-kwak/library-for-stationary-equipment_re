# eCMS 검사이력 연동

## 무엇이 붙었나

설비를 검색하면 MAPS 검사이력 · NCR 이력에 더해 **eCMS 계열 두 가지**가 함께 나온다.

| | MAPS | 정치기계 검사이력 | eCMS 일일점검 |
|---|---|---|---|
| 화면 | 📋 | 🔧 | 🛠️ |
| 성격 | 검사 건별 보고서 + 첨부 Word | **문제점·원인·대책·NCR번호** | 일 단위 점검 판정 행 |
| 기간 | 오래된 이력 포함 | 2018-01-02 ~ 2025-06-27 | 2021-08-01 ~ (전일까지) |
| 규모 | 15,042건 | 2,921건 | 69,482건 (고정장치 32,814) |
| 원본 | 네트워크 SQLite | `maintenance.inspection_pm_history.equipment_inspection_stationary_pm` | `maintenance.inspection_report.ecms_daily_report` |

셋은 **겹치지 않는 별개 데이터**다. MAPS 에 없는 설비가 eCMS 에 있고 그 반대도 있다.

**정치기계 검사이력이 내용이 가장 풍부하다.** 설비제원(재질·유체·운전조건), 감육률,
손상현상코드, 문제점 / 원인 / 대책 / 조치결과, NCR 번호, 조치완료 상태가 다 들어 있다.
카드를 누르면 펼쳐진다.

> 이 이력이 붙으면서 **미결 NCR 추적이 가능해졌다.** 예: `S2-FD2239B` 를 검색하면
> 2025-04 `NCR-S2-19`(Strainer Wire Screen 터짐, **미조치**) 와 2026-08-27 재발이
> 한 화면에 같이 뜬다.

## 왜 캐시인가

원본은 사내 Databricks `maintenance.inspection_report.ecms_daily_report` 다.
이 PC 에는 Databricks 자격증명이 설치되어 있지 않고(`databricks-sql-connector` 미설치,
`~/.databrickscfg` 없음), 사내 MCP 커넥터는 사용자 인증 브리지라 웹앱이 그대로 쓸 수 없다.
그래서 MAPS·NCR 과 같은 방식으로 **로컬 SQLite 캐시**를 둔다.

캐시가 없어도 앱은 죽지 않는다. eCMS 구역만 안내 문구로 바뀌고 MAPS·NCR 은 정상 동작한다.

## 갱신 — 평소에는 이것만 하면 된다

**`refresh_ecms.bat` 더블클릭.**

Claude Code 가 열리면서 마지막 점검일 이후 신규분만 받아 캐시에 반영한다.
하루치가 100~160건이라 보통 1분 안에 끝난다. 끝나면 `/exit`, 브라우저 Ctrl+F5.

같은 날짜를 다시 넣어도 기존 행을 지우고 다시 넣으므로 **여러 번 돌려도 중복되지 않는다**
(실데이터로 검증: 69,482 → 69,482).

절차 상세는 `tools/refresh_prompt.md` 에 있다. `.bat` 은 ASCII 로 유지해야 해서
한글 지시문을 그 파일로 분리해 두었다.

> ⚠️ **왜 사람이 눌러야 하나.** 사내 MCP 게이트웨이가 대화형 OAuth 라 비대화형
> (`claude -p`, 작업 스케줄러) 실행에서 인증이 안 된다. 두 번 시험해 두 번 다 같은 이유로
> 실패했다. 완전 무인화하려면 비대화형 자격증명이 필요하다 →
> **`tools/IT_REQUEST_ecms.md`** (IT 요청서, 그대로 보내면 된다)

---

## 전체 재구축 (처음 한 번 / 스키마가 바뀌었을 때)

### 1) 추출 (Claude 에게 요청)

Databricks 조회는 MCP 커넥터를 통해야 하므로 Claude 에게 시킨다.

> eCMS 검사이력을 전량 다시 추출해서 `tools/extract/` 를 갱신해줘

`tools/extract/` 에 세 파일이 만들어진다 — `daily.json`, `stationary.json`, `report.json`.

Claude 가 하는 일:

```sql
-- 행번호를 붙여 1,750행씩 나눠 받는다.
-- MCP 결과는 약 268KB 에서 잘리므로 한 번에 전량을 받을 수 없다.
WITH t AS (
  SELECT row_number() OVER (ORDER BY check_date, machine_nm, pm_check_type, position, volume_path) AS rn,
         concat_ws('~|~',
           coalesce(date_format(check_date,'yyyy-MM-dd'),''), coalesce(plant_nm,''),
           coalesce(machine_nm,''), coalesce(position,''), coalesce(pm_check_type,''),
           coalesce(check_type,''), coalesce(check_plan,''), coalesce(check_state,''),
           coalesce(action_result,''), coalesce(ncr_check_yn,''), coalesce(checker_name,''),
           coalesce(attached_files,'')) AS body
  FROM maintenance.inspection_report.ecms_daily_report)
SELECT concat(rn,'~|~',body) AS r FROM t WHERE rn > ? AND rn <= ? ORDER BY rn
```

행번호를 payload 에 넣는 이유는 **누락 검출** 때문이다. 잘린 청크가 생기면
행번호 구간이 비므로 그 구간만 다시 받아 메운다. 전량 수신은 행 수를
`SELECT count(*)` 결과와 대조해 확인한다.

> ⚠️ `row_limit` 을 지정하지 않으면 결과가 **1,000행에서 잘린다.** 반드시
> `row_limit: 5000` 을 주고, 그래도 문자 수 상한(약 268KB) 때문에 실제로는
> 1,750~1,995행에서 잘린다. 1,750행 창이 안전하다.

> ⚠️ `replace()` 등 일부 함수명은 read-only 가드가 write SQL 로 오인해 차단한다.
> `regexp_replace` 를 쓰거나 후처리로 넘긴다.

### 2) 빌드

```bash
py -3.12 tools\build_ecms_cache.py
```

`data\ecms_daily.sqlite` 가 새로 만들어진다. 건수·기간·검사결과 분포를 출력하므로
그 숫자로 정상 여부를 확인한다.

### 3) 확인

브라우저 강제 새로고침(Ctrl+F5) 후 상단 통계바를 본다.

```
eCMS 일일점검 69,482건 (고정장치 32,814 · 2026-08-28까지) | 정치기계 이력 2,921건
```

## 캐시에 담긴 것 / 담지 않은 것

**담긴 것**

- 일일점검 전 컬럼 + 성적서 PDF **파일명** (고정장치검사 32,814건).
  경로는 `/Volumes/bronze/ecms/volume/{점검일}/{파일명}` 으로 복원된다.
  앱에서 열 수는 없고, 나중에 볼륨 접근 권한이 생겼을 때 바로 쓰기 위한 열쇠다.
- 정치기계 검사이력 전 컬럼 (문제점·원인·대책·조치결과·NCR번호 포함).

**담기지 않은 것 — 성적서 소견 원문**

일일점검 테이블에는 **소견 텍스트 컬럼이 없다.** 판정(양호/조치필요/…)까지만 있고
"무엇이 어떻게 잘못됐는가" 는 성적서 PDF 안에만 있다. PDF 에서 뽑으면 검사자가 쓴
`검사결과 / 원인 / 대책` 이 그대로 나온다.

그런데 **MCP 로는 대량 추출이 불가능하다.** 응답이 약 268KB 에서 잘려 32,788건을 뽑으려면
8,000회 넘게 호출해야 한다. 소수 건은 Claude 에게 설비·날짜를 주면 그때 뽑아준다.
전량이 필요하면 볼륨 읽기 권한이 있어야 한다 → `tools/IT_REQUEST_ecms.md`

**첨부 사진**

`attached_files` 는 **파일명 문자열만** 있고 경로 컬럼이 아예 없다. 실제 사진은 별도
파일이 아니라 성적서 PDF 안에 삽입되어 있다 (사진 없는 성적서 10KB 내외 / 사진 있는
성적서 180~610KB). 화면에는 `📎 3` 처럼 개수만 표시하고 파일명은 툴팁으로 보여준다.
성적서가 있는 행에는 `📄` 가 뜬다(툴팁에 파일명).

## 데이터 주의사항

빌드·조회 중 확인된 것들. 화면에 그대로 나오므로 알고 봐야 한다.

1. **동일 검사가 2행 중복.** 내용은 같고 성적서 PDF 해시만 다른 행이 있다.
   (설비 + 점검일 + 점검항목) 으로 묶어 보면 중복이 보인다. 캐시는 원본을 그대로 담는다.
2. **설비명 앞뒤 공백.** `' 3”P92109-AA1 '` 같은 행이 있어 `machine_key`
   (공백제거 + 대문자) 컬럼으로 매칭한다.
3. **설비 태그 오기재가 전파된다.** 성적서 제목의 오기가 `position` 컬럼에 그대로 들어온다.
   (예: E1-EA1117D 건의 위치가 `E1-EA1117B TLE 개방검사`)
4. **`ncr_check_yn` 은 사실상 무의미하다.** 전건 `-` 이고 `Y` 가 하나도 없다.
   성적서 본문에 "NCR 발행" 이 적힌 건도 이 컬럼은 비어 있다. NCR 추적은 NCR DB 로 한다.
5. **회전기계가 섞여 있다.** 윤활 분석 27,002건 · 진동 5,655건 등. 버리지 않고
   `is_rotating` 으로 표시만 해 두었다(설비를 직접 조회하면 보여야 하므로).
   표에서 설비명 옆 `회전` 배지로 구분된다.

## 검색 매칭 범위

`machine_nm` (공백제거·대문자) · `position` · `plant_nm` 을 부분일치로 본다.
`position` 을 포함하는 이유는 배관·부속 검사에서 실제 설비태그가 위치 컬럼에
들어가는 경우가 많기 때문이다 (예: `E1-LV115-3→FA1125 연결배관`).

설비 하나에 이력이 수백 건인 경우가 있어(윤활 분석은 주 단위) 화면에는 최근
**400건**만 싣고 전체 건수를 함께 표시한다. `main.py` 의 `ECMS_ROW_LIMIT` 로 조정한다.
