"""eCMS 캐시 증분 갱신.

eCMS 원본은 전일까지 매일 쌓인다. 하루치는 100건 남짓이라 전량을 다시 받을 필요가 없다.

사용
  py -3.12 tools\\refresh_ecms.py since
      캐시에 들어 있는 마지막 점검일(yyyy-MM-dd)을 출력한다. 이 날짜 '다음날부터' 받으면 된다.

  py -3.12 tools\\refresh_ecms.py apply <새행JSON>
      새 행을 캐시에 반영한다. 같은 날짜의 기존 행은 지우고 다시 넣으므로
      (당일 데이터가 나중에 보정되는 경우를 대비) 여러 번 돌려도 안전하다.

새행JSON 형식 — build_ecms_cache.py 의 daily 와 같다. report_file 은 13번째로 덧붙인다.
  {"1": [check_date, plant_nm, machine_nm, position, pm_check_type, check_type,
         check_plan, check_state, action_result, ncr_check_yn, checker_name,
         attached_files, report_file], ...}
  (report_file 이 없으면 12개까지만 넣어도 된다)
"""
import json
import os
import sqlite3
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(HERE, "data", "ecms_daily.sqlite")


def norm_key(s):
    return (s or "").strip().upper()


def cmd_since():
    if not os.path.exists(DB):
        print("NO_DB")
        return 1
    with sqlite3.connect(DB) as c:
        d = c.execute("SELECT max(check_date) FROM ecms_inspections").fetchone()[0]
    print(d or "NO_DATA")
    return 0


def cmd_apply(path):
    if not os.path.exists(DB):
        print("! 캐시가 없다. 먼저 build_ecms_cache.py 로 전체 빌드를 하라.")
        return 1
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    if isinstance(rows, dict):
        rows = [rows[k] for k in sorted(rows, key=lambda x: int(x) if str(x).isdigit() else 0)]
    if not rows:
        print("새 행 없음 — 캐시 그대로 둔다.")
        return 0

    clean = []
    for v in rows:
        if not isinstance(v, list) or len(v) < 12:
            continue
        v = list(v) + [None] * (13 - len(v)) if len(v) < 13 else v[:13]
        clean.append(v)
    if not clean:
        print("! 형식이 맞는 행이 없다 (필드 12~13개 필요).")
        return 1

    dates = sorted({v[0] for v in clean if v[0]})
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    before = cur.execute("SELECT count(*) FROM ecms_inspections").fetchone()[0]

    # 같은 날짜는 통째로 교체한다 — 당일 데이터가 나중에 보정되어도 중복되지 않는다.
    cur.executemany("DELETE FROM ecms_inspections WHERE check_date = ?",
                    [(d,) for d in dates])
    removed = before - cur.execute("SELECT count(*) FROM ecms_inspections").fetchone()[0]

    next_id = (cur.execute("SELECT coalesce(max(id), 0) FROM ecms_inspections")
               .fetchone()[0]) + 1
    ins = []
    for i, v in enumerate(clean):
        rf = v[12]
        ins.append((next_id + i, v[0], v[1], v[2], norm_key(v[2]), v[3], v[4], v[5],
                    v[6], v[7], v[8], v[9], v[10], v[11], rf, 1 if rf else 0))
    cur.executemany("INSERT INTO ecms_inspections VALUES (" + ",".join("?" * 16) + ")", ins)

    after = cur.execute("SELECT count(*) FROM ecms_inspections").fetchone()[0]
    dmax = cur.execute("SELECT max(check_date) FROM ecms_inspections").fetchone()[0]
    fixed = cur.execute("SELECT count(*) FROM ecms_inspections WHERE is_fixed=1").fetchone()[0]
    for k, v in [("extracted_at", datetime.now().strftime("%Y-%m-%d %H:%M")),
                 ("row_count", str(after)), ("fixed_count", str(fixed)),
                 ("date_max", dmax or "")]:
        cur.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, v))
    conn.commit()
    conn.close()

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"대상 날짜  : {dates[0]} ~ {dates[-1]}  ({len(dates)}일)")
    print(f"교체       : 기존 {removed:,}건 삭제 → 신규 {len(ins):,}건 입력")
    print(f"합계       : {before:,} → {after:,}건   (최신 점검일 {dmax})")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "since":
        sys.exit(cmd_since())
    if sys.argv[1] == "apply" and len(sys.argv) > 2:
        sys.exit(cmd_apply(sys.argv[2]))
    print(__doc__)
    sys.exit(1)
