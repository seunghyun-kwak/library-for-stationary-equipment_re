"""eCMS 고정장치검사 이력을 로컬 SQLite 캐시로 만든다.

입력 (tools/extract/ 디렉토리)
  daily.json       eCMS 일일점검      {rn: [12개 필드]}
  stationary.json  고정기계 검사이력  {rn: [25개 필드]}
  report.json      성적서 파일명      {rn: [파일명]}   ← daily 의 rn 과 같은 키

출력
  data/ecms_daily.sqlite

사용
  py -3.12 tools\\build_ecms_cache.py [추출디렉토리] [출력sqlite]

추출 방법·갱신 절차는 tools/README_ecms.md 참고.
"""
import json
import os
import sqlite3
import sys
from datetime import datetime

DAILY_F = ["check_date", "plant_nm", "machine_nm", "position", "pm_check_type",
           "check_type", "check_plan", "check_state", "action_result",
           "ncr_check_yn", "checker_name", "attached_files"]

STAT_F = ["inspection_date", "factory", "sub_factory", "equipment_id", "equipment_type",
          "material", "size_inch", "fluid", "operating_temp_c", "operating_pressure",
          "inspection_item", "inspection_type", "issue", "thickness_loss_percent",
          "phenomenon_code", "leak_status", "cause", "countermeasure", "action_taken",
          "action_date", "completion_status", "ncr_issued", "ncr_no",
          "work_op_or_sd", "equipment_grade"]

TOOLS = os.path.dirname(os.path.abspath(__file__))          # webapp/ecms
HERE = os.path.dirname(TOOLS)                                # webapp
DEFAULT_SRC = os.path.join(TOOLS, "extract")
DEFAULT_OUT = os.path.join(HERE, "data", "ecms_daily.sqlite")

SCHEMA = """
DROP TABLE IF EXISTS ecms_inspections;
CREATE TABLE ecms_inspections (
    id             INTEGER PRIMARY KEY,
    check_date     TEXT,
    plant_nm       TEXT,
    machine_nm     TEXT,
    machine_key    TEXT,    -- 공백 제거 + 대문자. 검색 매칭용
    position       TEXT,
    pm_check_type  TEXT,
    check_type     TEXT,
    check_plan     TEXT,
    check_state    TEXT,
    action_result  TEXT,
    ncr_check_yn   TEXT,
    checker_name   TEXT,
    attached_files TEXT,
    report_file    TEXT,    -- 성적서 PDF 파일명 (고정장치검사 건만)
    is_fixed       INTEGER NOT NULL DEFAULT 0   -- 성적서가 '고정장치검사_' 계열
);
CREATE INDEX idx_ecms_key   ON ecms_inspections(machine_key);
CREATE INDEX idx_ecms_date  ON ecms_inspections(check_date DESC);
CREATE INDEX idx_ecms_state ON ecms_inspections(check_state);
CREATE INDEX idx_ecms_fixed ON ecms_inspections(is_fixed);

DROP TABLE IF EXISTS stationary_pm;
CREATE TABLE stationary_pm (
    id                     INTEGER PRIMARY KEY,
    inspection_date        TEXT,
    factory                TEXT,
    sub_factory            TEXT,
    equipment_id           TEXT,
    equipment_key          TEXT,
    equipment_type         TEXT,
    material               TEXT,
    size_inch              TEXT,
    fluid                  TEXT,
    operating_temp_c       TEXT,
    operating_pressure     TEXT,
    inspection_item        TEXT,
    inspection_type        TEXT,
    issue                  TEXT,
    thickness_loss_percent TEXT,
    phenomenon_code        TEXT,
    leak_status            TEXT,
    cause                  TEXT,
    countermeasure         TEXT,
    action_taken           TEXT,
    action_date            TEXT,
    completion_status      TEXT,
    ncr_issued             TEXT,
    ncr_no                 TEXT,
    work_op_or_sd          TEXT,
    equipment_grade        TEXT
);
CREATE INDEX idx_stat_key  ON stationary_pm(equipment_key);
CREATE INDEX idx_stat_date ON stationary_pm(inspection_date DESC);
CREATE INDEX idx_stat_ncr  ON stationary_pm(ncr_no);

DROP TABLE IF EXISTS meta;
CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
"""


def norm_key(s):
    """eCMS 설비명에는 앞뒤 공백이 섞인 행이 있다 (예: ' 3”P92109-AA1 ')."""
    return (s or "").strip().upper()


def load(src, name):
    p = os.path.join(src, name)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)

    daily = load(src, "daily.json")
    stat = load(src, "stationary.json")
    report = load(src, "report.json")
    if not daily:
        print(f"! {os.path.join(src, 'daily.json')} 없음 — 중단")
        return 1

    daily_rows, skipped = [], 0
    for rn in sorted(daily, key=int):
        v = daily[rn]
        if len(v) != len(DAILY_F):
            skipped += 1
            continue
        d = dict(zip(DAILY_F, v))
        rf = report.get(rn)
        rf = rf[0] if isinstance(rf, list) and rf else (rf if isinstance(rf, str) else None)
        daily_rows.append((
            int(rn), d["check_date"], d["plant_nm"], d["machine_nm"],
            norm_key(d["machine_nm"]), d["position"], d["pm_check_type"],
            d["check_type"], d["check_plan"], d["check_state"], d["action_result"],
            d["ncr_check_yn"], d["checker_name"], d["attached_files"],
            rf, 1 if rf else 0,
        ))

    stat_rows = []
    for rn in sorted(stat, key=int):
        v = stat[rn]
        if len(v) != len(STAT_F):
            skipped += 1
            continue
        d = dict(zip(STAT_F, v))
        stat_rows.append((int(rn), d["inspection_date"], d["factory"], d["sub_factory"],
                          d["equipment_id"], norm_key(d["equipment_id"]),
                          *[d[k] for k in STAT_F[4:]]))

    conn = sqlite3.connect(out)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO ecms_inspections VALUES (" + ",".join("?" * 16) + ")",
                     daily_rows)
    if stat_rows:
        conn.executemany("INSERT INTO stationary_pm VALUES (" + ",".join("?" * 27) + ")",
                         stat_rows)

    cur = conn.cursor()
    dmin, dmax = cur.execute(
        "SELECT min(check_date), max(check_date) FROM ecms_inspections").fetchone()
    machines = cur.execute(
        "SELECT count(DISTINCT machine_key) FROM ecms_inspections").fetchone()[0]
    fixed = cur.execute(
        "SELECT count(*) FROM ecms_inspections WHERE is_fixed = 1").fetchone()[0]
    for k, v in [
        ("source_daily", "databricks: maintenance.inspection_report.ecms_daily_report"),
        ("source_stationary",
         "databricks: maintenance.inspection_pm_history.equipment_inspection_stationary_pm"),
        ("extracted_at", datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("row_count", str(len(daily_rows))),
        ("fixed_count", str(fixed)),
        ("stationary_count", str(len(stat_rows))),
        ("date_min", dmin or ""),
        ("date_max", dmax or ""),
        ("machine_count", str(machines)),
    ]:
        cur.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, v))
    conn.commit()

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(out)
    print(f"  일일점검      {len(daily_rows):>7,}건   {dmin} ~ {dmax}   설비 {machines:,}종")
    print(f"    고정장치검사 {fixed:>7,}건 (성적서 파일명 보유)")
    print(f"  고정기계이력  {len(stat_rows):>7,}건")
    if skipped:
        print(f"  ! 필드수 불일치로 건너뜀: {skipped}건")
    print("\n  검사결과별:")
    for s, n in cur.execute("SELECT check_state, count(*) FROM ecms_inspections "
                            "WHERE is_fixed=1 GROUP BY check_state ORDER BY 2 DESC"):
        print(f"    {s or '(공란)':<12} {n:>7,}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
