# -*- coding: utf-8 -*-
"""eCMS 성적서 소견 원문을 공유폴더 수집본에서 긁어 FMS 전용 DB 에 담는다.

수집본(부서 공유폴더 `ecms/고정장치검사/<공장>/<설비종류>/<점검일>_<id>_…`)의
`body.html`(상세분석내용 원본)이 원천이다. 화면은 펼칠 때마다 공유폴더를 읽어도
되지만, 담아두면 ① 펼치지 않아도 보이고 ② 본문 검색이 되고 ③ 손상기구 엔진의
입력이 늘고 ④ 공유폴더가 안 닿는 데서도 소견이 남는다.

    python FMS/collect_body.py            이어서 적재(이미 담은 건은 건너뛴다)
    python FMS/collect_body.py --limit 500   맛보기
    python FMS/collect_body.py --rebuild     처음부터 다시

공유폴더 왕복이 건당 0.05초쯤이라 7.4만 건이면 한 시간 남짓 걸린다. 중간에 끊겨도
다시 돌리면 이어서 한다. 서버는 이 DB 를 읽기만 하므로 적재 중에도 멈추지 않는다.
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import adapter as A  # noqa: E402

DB = HERE / "data" / "fms_report_body.sqlite"


def connect(db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(db), timeout=30)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS body (
                     folder      TEXT PRIMARY KEY,   -- 수집 폴더(공장/설비종류/점검일_id_…) = 점검 1건
                     machine     TEXT,
                     check_date  TEXT,
                     position    TEXT,
                     item        TEXT,
                     body        TEXT,
                     chars       INTEGER,
                     imported_at TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS ix_body_eq ON body(machine, check_date)")
    try:
        c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS body_fts USING fts5("
                  "body, folder UNINDEXED, content='body', content_rowid='rowid')")
    except sqlite3.OperationalError:
        pass            # FTS5 가 없는 빌드면 검색만 포기하고 적재는 그대로 한다
    c.commit()
    return c


def has_fts(c):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE name='body_fts'").fetchone())


def targets():
    """색인에 있는 점검 전체 — (폴더, 설비, 점검일, 위치, 점검항목)."""
    # 색인은 (설비 태그, 점검일)·(설비명, 점검일) 두 키로 같은 폴더를 가리킨다. 태그 키를 우선해 설비 칸에 태그가 들어가게 한다
    # (예전엔 set 순서에 따라 설비명이 들어간 행이 절반쯤 있었다. 2026-11-17. 앱 동봉본은 build_app_body_db.py 가 색인으로 다시 맞춘다)
    out, by_desc = {}, {}
    for (tag, date), ents in A._share_index().items():
        for e in ents:
            if re.match(r"^[A-Z]\d-[A-Z]{2}", tag or ""):
                out[e["folder"]] = (e["folder"], tag, date, e.get("position", ""), e.get("item", ""))
            else:
                by_desc.setdefault(e["folder"], (e["folder"], tag, date, e.get("position", ""), e.get("item", "")))
    for f, t in by_desc.items():
        out.setdefault(f, t)
    return list(out.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="이만큼만 담고 멈춘다")
    ap.add_argument("--rebuild", action="store_true", help="담아둔 것을 버리고 처음부터")
    ap.add_argument("--db", default=str(DB))
    a = ap.parse_args()

    c = connect(Path(a.db))
    if a.rebuild:
        c.execute("DELETE FROM body")
        if has_fts(c):
            c.execute("DELETE FROM body_fts")
        c.commit()

    done = {r[0] for r in c.execute("SELECT folder FROM body")}
    all_t = targets()
    todo = [t for t in all_t if t[0] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"[적재] 색인 {len(all_t)}건 · 이미 담김 {len(done)}건 · 이번에 {len(todo)}건", flush=True)

    t0 = time.time()
    n_ok = n_empty = n_err = 0
    for i, (folder, machine, date, position, item) in enumerate(todo, 1):
        try:
            text = A.share_body(folder)
        except Exception:
            text, n_err = "", n_err + 1
        if text:
            n_ok += 1
        else:
            n_empty += 1
        c.execute("INSERT OR REPLACE INTO body(folder, machine, check_date, position, item, body, chars, imported_at)"
                  " VALUES(?,?,?,?,?,?,?,datetime('now','localtime'))",
                  (folder, machine, date, position, item, text, len(text)))
        if has_fts(c) and text:
            rid = c.execute("SELECT rowid FROM body WHERE folder=?", (folder,)).fetchone()[0]
            c.execute("INSERT INTO body_fts(rowid, body, folder) VALUES(?,?,?)", (rid, text, folder))
        if i % 500 == 0:
            c.commit()
            A._BODY_CACHE.clear()          # 7.4만 건을 메모리에 쌓지 않는다
            el = time.time() - t0
            left = (len(todo) - i) * el / i
            print(f"  {i}/{len(todo)} · 본문 {n_ok} · 빈 건 {n_empty} · 오류 {n_err}"
                  f" · {el / 60:.0f}분 경과 · 남은 시간 약 {left / 60:.0f}분", flush=True)
    c.commit()
    if has_fts(c):
        try:
            c.execute("INSERT INTO body_fts(body_fts) VALUES('optimize')")
            c.commit()
        except sqlite3.OperationalError:
            pass
    total = c.execute("SELECT COUNT(*), SUM(chars) FROM body WHERE chars>0").fetchone()
    print(f"[완료] 이번 {len(todo)}건 (본문 {n_ok} · 빈 건 {n_empty} · 오류 {n_err})"
          f" · 누적 본문 {total[0]}건 {(total[1] or 0) / 1e6:.1f}M자 · {(time.time() - t0) / 60:.0f}분", flush=True)
    c.close()


if __name__ == "__main__":
    main()
