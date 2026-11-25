# /ptw — 안전작업허가서(PTW) 조회 스킬

사내 SHE 원장(WP_WORK_PERMIT, 2015-11~)의 작업허가서를 사내 MCP(chemi-apps) 도구로 읽는다.
대화에서 바로 볼 때(Cowork)와 VIBEHub 앱 안에서 부를 때 두 경로가 있고, 도구·인자·응답은 같다.

## 1. 도구

| 도구 | 용도 | 기본 limit |
|---|---|---|
| `she_work_permits` | 허가서 상세 목록(건별) | 20, `cursor` 로 다음 페이지 |
| `she_work_permit_stats` | 집계·추이. `group_by` 허용값(2026-11-26 실측): `dept`(기본) / `gongmu_dept` / `work_class` / `state` / `month` / `equipment` / `div`. 행은 `GRP`·`CNT`·`EMERGENCY`·`TA` | 50, 최대 200 |

집계 응답의 `coverage.total` 은 항상 unknown 이고 행 수는 `limit` 에서 잘린다. **전체 건수가 필요하면 `group_by=month` 또는 `gongmu_dept` 로 한 행을 받는다**(예 2026-11 설비검사팀 552건). 모르는 `group_by` 값은 오류 없이 `dept` 로 떨어지니 철자를 확인한다.

"지금 열려 있는 작업"(약 8일 창)은 `sql(source='she')` 의 `V_AIP_WORK_PERMIT_STATE_LST` 가 따로 있다.

### 인자(두 도구 공통인 것 위주)

| 인자 | 뜻 | 주의 |
|---|---|---|
| `date_from`, `date_to` | 작업일(WORK_DATE) 범위, `YYYY-MM-DD` 또는 `YYYYMMDD` | `date_to` 포함 |
| `gongmu_dept` | **공무 담당부서** 예 `설비검사팀`, `정비1팀` | 우리 팀 허가서는 여기 |
| `dept` | **허가부서** = 작업 장소의 생산부서 예 `NCC팀`, `SM과` | 공무 부서명을 넣으면 0건 |
| `equipment` | 작업 설비(SAP_WORK_EQUIP), 전방 일치라 하위 설비 포함 | 태그 형식 `E1-BA102` 로 조회됨 |
| `wo_number` | 정비오더 번호, 앞 0 생략 가능 | |
| `state_scope` | `valid`(기본: 작성중·반려·취소 제외, 결재대기 포함) / `issued`(발급 완료만) / `pending`(결재대기만) / `all` / `'20,50'` 직접 | 화면 "화기작업 현황" 숫자는 `work_class='01'` + `issued` |
| `work_class` | 코드 `01` 또는 이름 `화기작업` | 이름은 정확 일치 우선, 없으면 부분 일치(유사화기·일반화기가 섞임) |
| `permit_div` | `S`/`특별`, `G`/`일반` | |
| `fclty_dept` | 시설관리부서명 일부 | |
| `state` | 작업상태명 | |
| `gongmu_checker` | 작업관리담당자 **사번만** | 이름 불가, 응답에도 사번 없음 |

### 응답(she_work_permits)

봉투: `rows[]`, `total_matched`, `returned`, `has_more`, `next_cursor`(`"YYYY-MM-DD|WORK_PERMIT_NO"`), `scope`, `applied_range`, `as_of`, `status`.

행 필드:
`WORK_PERMIT_NO`(원장 키) · `PERMIT_NUMBER`(발급 전엔 null) · `WORK_DATE` · `WORK_CLASS_NAME`(고소작업/검사·점검/방사선작업/밀폐공간작업/일반화기작업…) · `WORK_STATE_NAME`(허가부서 결재대기 …) · `PERMIT_DEPT_NAME`(허가부서) · `GONGMU_DEPT_NAME`(공무 담당) · `FCLTY_DEPT_NAME`(시설관리) · `SAP_WORK_EQUIP`(허가서에 적힌 작업 설비) · `MAIN_EQUIP_CODE`(설비 목록의 주설비, 앞과 다를 수 있음) · `WO_NUMBER` · `EMERGENCY_YN` · `TA_YN` · `INSPECTION_YN` · `PERFORMER`(수행 업체) · `WORKER_COUNT` · `WORK_CHARGER_NAME` · `WORK_PLACE_DESC` · `WORK_CONTENT`(현장 작성 내용) · `SAP_WORK_CONTENT`(오더 작업명, 300자).

`WORK_CONTENT` 끝의 괄호는 위험성평가 요약 관례다: `(장소,위험,빈도,강도,RR등급)` 예 `(비계,추락,2,1,RR3)`. 머리의 `[HOT]`/`[Cold]`/`[예방_1M]`/`[FE-…]` 는 현장 접두어.

## 2. Cowork(대화)에서 볼 때

htc-mcp 플러그인 도구를 그대로 부르면 클라이언트(mcp 1.28 브리지)가
`Output validation error: outputSchema defined but no structured output returned` 를 낸다.
도구·서버 탓이 아니라 브리지의 응답 검증 오탐이다(upstream 이 text 만 돌려줌). 아래 스크립트로 같은 토큰·같은 upstream 에 직접 붙는다.

```powershell
py -3.12 -X utf8 D:\Cowork\library_for_stationary_equipment\skills\ptw\ptw_direct.py she_work_permits '{"date_from":"2026-11-26","date_to":"2026-11-26","gongmu_dept":"설비검사팀","limit":50}' --table
```

여러 해 설비 이력은 `--all --table` (예: `{"date_from":"2019-01-01","date_to":"2026-12-31","equipment":"C1-DA101BM","limit":200}`).

- 인자 JSON 은 작은따옴표로 감싼다(PowerShell·Git Bash 공통). `--table` 을 빼면 원본 JSON.
- **`--table` 출력이 최종 보고 형식이다** — 머리말(기간·건수·상태별·종류별) + '고정기계·배관 검사' / '회전기계 진동·윤활' 두 묶음 표(허가서·종류·허가부서·설비·오더·업체·인원·담당·RR·내용). 사용자에게는 이 출력을 **그대로** 붙이고 제 말은 두세 줄(특이점·전부 결재대기 같은 상태)로 끝낸다. 20건을 다시 손으로 표로 옮기면 답이 늘어지고 끝이 잘린다(2026-11-26 실제 발생).
- **기간이 하루를 넘는 조회(설비·오더 이력)는 `--all --table`** 로 받는다: 날짜 열이 붙고 연도별(최근 먼저)로 묶이며, 고정/회전 묶음은 하루치 팀 현황에만 쓴다.
- **페이지 넘김 함정(2026-11-26 실측)**: 서버는 `limit` 과 무관하게 응답 크기 기준 60여 행에서 자르고(`truncated=true`), 그때 주는 `next_cursor` 가 받은 마지막 행이 아니라 **전체 결과의 마지막 행**을 가리켜 다음 쪽이 `ok_empty` 로 비어 온다. `ptw_direct.py --all` 은 받은 마지막 행의 `WORK_DATE|WORK_PERMIT_NO` 로 cursor 를 직접 만들어 이어 받는다(H1-GF301 2020~2026 129건 = 3페이지). 앱 코드(3장)도 같은 방식으로 cursor 를 만들 것.
- **시간(2026-11-26 실측)**: 실행마다 고정 비용 약 4.5s(플러그인 라이브러리 적재 2.7s·토큰 0.4s·세션 1.5s). 조회 자체는 하루치 0.4s, 한 해 1s 안팎. 여러 해를 한 범위로 물으면 서버가 쪽당 6s 걸리므로 `--all` 이 연도별로 잘라 동시에 받는다(7년 129건 약 9s). 사용자가 느리다고 하면 이 고정 비용 때문이지 조회 탓이 아니다. 같은 턴에서 조회를 여러 번 반복하지 말 것.
- 응답 `coverage.full_view.url` 은 전체 CSV 보기 링크(부른 사람 본인, 사내 로그인, 7일)다. 사용자가 원본 전체를 원하면 이 링크를 준다.
- **조회 결과를 파일(md 등)로 저장하지 않는다**(사용자 지시 2026-11-26). 스크립트의 `--table` 출력을 채팅에 그대로 붙이고, 끝에 두세 줄 요점만 단다. 건수가 많아도 마찬가지이며, 사용자가 파일을 원할 때만 만든다.
- **표준 호출(2026-11-26 확정)**: 아래 한 번만 실행하고 결과를 그대로 보여 준다. 같은 턴에서 재조회·시간 측정을 반복하지 않는다.
  - 하루치 팀 현황: `she_work_permits '{"date_from":"<날짜>","date_to":"<날짜>","gongmu_dept":"설비검사팀","limit":50}' --table`
  - 설비·오더 이력(여러 해): `she_work_permits '{"date_from":"<YYYY>-01-01","date_to":"<YYYY>-12-31","equipment":"<태그>","limit":200}' --all --table` (연도별로 잘라 동시에 받음, 8년 31건 5.6초·7년 129건 약 9초)
  - 사용자가 '몇 초 걸렸나' 를 물으면 subprocess 로 감싸 소요 시간을 함께 적는다.
- 회전기계 묶음은 내용에 회전기계·진동점검·윤활·오일·Grease 가 있으면 넣는 추정 분류다. RR 열은 내용의 위험성평가 등급(RR2~RR4)을 뽑은 것이고 비면 적히지 않은 것.
- 조건: 플러그인 브리지(`~/.claude/plugins/cache/htc-plugins/htc-mcp/<버전>/server/server.py`)와
  `~/.claude/htc-mcp/token.json`(refresh token). 토큰이 만료되면 스크립트가 브라우저 device flow 로그인을 띄운다.
- 권한·감사로그는 내 계정 그대로다(새 경로가 아님).

## 3. VIBEHub(Synth) 앱 안에서 부를 때

모든 synth 앱에 플랫폼이 넣어 주는 `db/mcp_helper.py` 가 requests 로 JSON-RPC `tools/call` 을 직접 보내 text 블록을 파싱한다
(SDK 를 안 쓰므로 outputSchema 문제 자체가 없다). FMS 앱 `fms/ecms_live.py` 가 같은 경로로 eCMS 를 받고 있다.

```python
from db import mcp_helper          # McpError 는 401/403·도구 오류·잘림

def fetch_permits(date_from, date_to, gongmu_dept="설비검사팀", **extra):
    out = mcp_helper.call("she_work_permits", {
        "date_from": date_from, "date_to": date_to, "gongmu_dept": gongmu_dept,
        "limit": 50, **extra})
    rows = list(out.get("rows") or [])
    while out.get("has_more") and rows:                       # 서버 next_cursor 는 믿지 말고 마지막 행으로 만든다
        cursor = f"{rows[-1]['WORK_DATE']}|{rows[-1]['WORK_PERMIT_NO']}"
        out = mcp_helper.call("she_work_permits", {"date_from": date_from, "date_to": date_to,
                                                   "gongmu_dept": gongmu_dept, "limit": 50,
                                                   "cursor": cursor, **extra})
        got = list(out.get("rows") or [])
        if not got:
            break
        rows += got
    return rows
```

- 인증은 앱 서비스 계정 `client_credentials` — env `HTC_MCP_CLIENT_ID`/`HTC_MCP_CLIENT_SECRET` 를 `vibehub.manifest.json` `secrets` 에 선언하고 값은 플랫폼이 주입한다(R31: 앱 코드가 시크릿 값을 다루지 않음). 새 앱이면 manifest 에 두 키를 추가한다.
- **첫 배포 때 확인할 것**: 서비스 계정이 `she_work_permits` 를 허용하는지. 지금까지 앱이 쓴 도구는 `sql`(ecmsdt_db) 뿐이다.
  `McpError` 가 401/403 이면 chemi-apps 담당에게 그 클라이언트의 도구 범위를 넓혀 달라고 요청한다. 확인 결과는 이 파일 맨 아래 "확인 이력"에 적는다.
- 호출 패턴은 `fms/ecms_live.py` 를 따른다: gunicorn 워커 중 리더만 원천을 부르고 앱 DB(db_env_helper)에 넣어 두며, 나머지 워커는 DB 만 읽는다. 작업허가서는 하루 단위로 바뀌므로 30분 주기 + 수동 refresh 면 충분하다.
- 쓰기 없음(읽기 전용). 응답을 화면에 낼 땐 `WORK_CHARGER_NAME`·`PERFORMER` 가 개인·업체명이니 앱 공개 범위(팀 공개/전체)와 맞춘다.

## 4. 새 앱에 붙일 때 묻는 것

필터(기간·공무부서·허가부서·설비·오더)와 화면(목록/일별 집계/설비 타일)만 정하면 된다. 나머지는 이 파일대로.

## 확인 이력

- 2026-11-26: C1-DA101BM 2019~2026 31건 5.6초(연도별 동시 수신). H1-GF301 2020~2026 전량 129건(3페이지) 수신 — 서버 cursor 오류 확인·자체 cursor 로 해결. 집계 group_by 7종·equipment 전방일치(`E1-BA`→E1-BA102) 실측. Cowork 직접 호출로 `gongmu_dept=설비검사팀`, 당일 20건 수신 확인(전부 허가부서 결재대기). 앱 서비스 계정의 she 도구 권한은 미확인.
