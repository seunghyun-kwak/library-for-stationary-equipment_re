# eCMS 캐시 증분 갱신 지시서

`refresh_ecms.bat` 이 Claude Code 를 띄우면서 이 파일을 따르라고 지시한다.
`SINCE` 값(캐시에 들어 있는 마지막 점검일, `yyyy-MM-dd`)을 함께 넘겨준다.

아래를 순서대로 수행하고, 마지막에 결과 한 줄만 보고한다.

---

## 1. 새 행 조회

`htc` 커넥터의 `sql` 도구를 `source="databricks"`, `row_limit=5000` 으로 호출한다.

**`{SINCE}` 다음날부터가 아니라 `{SINCE}` 로부터 30일 전부터 받는다.**
eCMS 는 지난 날짜에 행을 뒤늦게 채워 넣는다. 실제로 2026-08 에 21건이 소급 입력돼
'최신일 다음날부터' 만 받던 갱신이 그걸 영영 놓치고 있었다.
같은 날짜는 지우고 다시 넣으므로 겹쳐 받아도 중복되지 않는다.

기간이 열흘을 넘으면 **10일씩 쪼개서** 여러 번 호출한다 (아래 3-2 참고).

```sql
SELECT concat_ws('~|~',
  coalesce(date_format(check_date,'yyyy-MM-dd'),''),
  coalesce(plant_nm,''),
  coalesce(machine_nm,''),
  coalesce(position,''),
  coalesce(pm_check_type,''),
  coalesce(check_type,''),
  coalesce(check_plan,''),
  coalesce(check_state,''),
  coalesce(action_result,''),
  coalesce(ncr_check_yn,''),
  coalesce(checker_name,''),
  coalesce(attached_files,''),
  CASE WHEN volume_path LIKE '%고정장치검사%' THEN substring(volume_path,40) ELSE '' END
) AS r
FROM maintenance.inspection_report.ecms_daily_report
WHERE to_date(check_date) > DATE'{SINCE}'
ORDER BY check_date
```

- 결과가 0건이면 **"갱신할 새 데이터 없음 (최신 {SINCE})"** 만 출력하고 끝낸다.
- 결과가 1,900행을 넘어 잘리면(`truncated: true`) 날짜를 반으로 쪼개 나눠 받는다.
  하루치는 100건 남짓이라 보통 한 번이면 끝난다. 2주 이상 밀렸을 때만 나눠 받으면 된다.

## 2. JSON 으로 변환

**직접 문자열을 쪼개지 말 것.** 변환 스크립트를 쓴다.

조회 결과가 커서 도구가 파일로 저장했다면 그 경로를 그대로 넘긴다.
화면에만 나올 만큼 작았다면 그 내용을 임시 텍스트 파일로 저장한 뒤 넘긴다.

```
py -3.12 tools\from_toolresult.py <결과파일경로> tools\extract\incr.json 13
```

몇 건이 변환됐고 몇 건이 버려졌는지 출력된다. 버려진 건이 많으면(전체의 5% 초과)
쿼리나 구분자가 어긋난 것이니 반영하지 말고 사람에게 알린다.

## 3. 캐시에 반영

```
py -3.12 tools\refresh_ecms.py apply tools\extract\incr.json
```

같은 날짜의 기존 행은 지우고 다시 넣으므로 여러 번 돌려도 중복되지 않는다.

## 4. 검산 — 원본과 월별 건수를 맞춰 본다

반영만 하고 끝내지 말 것. 한 번 더 조회해 월별 합계가 정확히 같은지 본다.

```sql
SELECT date_format(check_date,'yyyy-MM') AS ym, count(*) AS n
FROM maintenance.inspection_report.ecms_daily_report
GROUP BY ym ORDER BY ym
```

캐시 쪽은 `SELECT substr(check_date,1,7), count(*) FROM ecms_inspections GROUP BY 1`.
어긋나는 달이 있으면 그 달을 통째로(10일씩 쪼개) 다시 받는다.

## 5. 보고

한 줄로 끝낸다. 예:

```
2026-08-29 ~ 2026-09-08 / 400건 반영 / 합계 69,903건 / 최신 2026-09-08 / 월별 전 구간 일치
```

---

## 하지 말 것

- 전체 재추출(69,482건)을 시도하지 말 것. 증분만 받는다.
- `data\ecms_daily.sqlite` 를 직접 수정하지 말 것. 반드시 `refresh_ecms.py apply` 를 거친다.
- 조회 결과가 비었다고 임의로 날짜를 넓히지 말 것. 정말 새 데이터가 없는 날일 수 있다.
