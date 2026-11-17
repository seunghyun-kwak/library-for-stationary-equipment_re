# -*- coding: utf-8 -*-
"""소견 원문 DB(data/fms_report_body.sqlite) → VIBEHub 앱 동봉본(core/FMS/data/fms_report_body.db.gz).

앱은 설비 태그(mkey)와 점검일로 소견을 찾는다. collect_body.py 가 예전에 설비 칸에 설비명(기술)을 넣은 행이 절반쯤
있어(2026-11-17 확인: E1-EA1151B 2026-02-10 IRIS 가 'C3 LPG SATURATOR CIRCULATION HEATER' 로 들어가 못 찾음)
여기서 공유폴더 색인(_index/*.jsonl)의 machine·machine_desc 로 태그 키(mkey)와 설비명 키(dkey)를 둘 다 다시 만든다.

    py -3.12 FMS/build_app_body_db.py
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapter as A  # noqa: E402

SRC = HERE / "data" / "fms_report_body.sqlite"
OUT = HERE.parent / "Fixed-equipment-inspection" / "fixed-equipment-inspection" / "core" / "FMS" / "data" / "fms_report_body.db.gz"


def mkey(t):
    return re.sub(r"\s+", "", str(t or "")).upper()


def index_map():
    """폴더 → (machine, machine_desc, position, item) — 색인 줄마다."""
    out = {}
    root = A._share_root()
    for f in sorted((root / "_index").glob("*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if d.get("folder"):
                    out[d["folder"]] = (d.get("machine") or "", d.get("machine_desc") or "", d.get("position") or "", d.get("check_item") or "")
    return out


def main():
    idx = index_map()
    src = sqlite3.connect(str(SRC))
    mem = sqlite3.connect(":memory:")
    mem.execute("CREATE TABLE body (folder TEXT PRIMARY KEY, machine TEXT, check_date TEXT, position TEXT, item TEXT, body TEXT, chars INTEGER, mkey TEXT, dkey TEXT)")
    mem.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    n = fixed = 0
    for folder, machine, date, pos, item, body, chars in src.execute("SELECT folder, machine, check_date, position, item, body, chars FROM body WHERE chars > 0"):
        m, desc, ipos, iitem = idx.get(folder, (None, None, None, None))
        if m is None:
            # 색인에 없으면 폴더 이름 끝의 설비 태그로
            tail = folder.rsplit("/", 1)[-1].split("_")
            m, desc = (tail[3] if len(tail) > 3 else machine), machine
        if mkey(m) != mkey(machine):
            fixed += 1
        mem.execute("INSERT INTO body VALUES (?,?,?,?,?,?,?,?,?)",
                    (folder, m, date, pos or ipos or "", item or iitem or "", body, chars, mkey(m), mkey(desc) if desc and mkey(desc) != mkey(m) else ""))
        n += 1
    mem.execute("CREATE INDEX ix_body_mc ON body (mkey, check_date)")
    mem.execute("CREATE INDEX ix_body_dc ON body (dkey, check_date)")
    mem.execute("INSERT INTO meta VALUES ('built_at', ?)", (dt.datetime.now().strftime("%Y-%m-%d %H:%M"),))
    mem.execute("INSERT INTO meta VALUES ('rows', ?)", (str(n),))
    mem.commit()
    mem.execute("VACUUM")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wb", compresslevel=6) as f:
        f.write(mem.serialize())
    print(f"rows {n} (설비 칸 고친 행 {fixed}) → {OUT} {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
