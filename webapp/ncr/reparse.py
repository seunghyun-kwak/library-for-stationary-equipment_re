"""이미 적재된 본문을 다시 파싱한다. 공유폴더는 건드리지 않는다.

본문 원문은 ncr_body.body 에 그대로 있으므로, 파싱 규칙을 고쳤을 때
8GB 를 다시 읽을 필요 없이 여기서 재적용하면 된다 (수 초).

사용:
    py -3.12 webapp\\ncr\\reparse.py
"""
import os
import sqlite3
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ncr_open as N        # noqa: E402
import extract_mht as X     # noqa: E402


def ensure_prim(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(ncr_body)")}
    if "prim_tags" not in cols:
        conn.execute("ALTER TABLE ncr_body ADD COLUMN prim_tags TEXT")
        conn.commit()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ec = N._open(N.ECMS_DB)
    nc = N._open(N.NCR_DB)
    vocab = N._vocab(ec, nc)
    sfx = N.suffix_index(vocab)
    ec.close()
    nc.close()

    conn = sqlite3.connect(X.OUT_DB)
    ensure_prim(conn)
    rows = conn.execute(
        "SELECT document_key, body FROM ncr_body "
        "WHERE COALESCE(err,'')='' AND COALESCE(body,'')<>''").fetchall()
    print("재파싱 대상 %d건" % len(rows), flush=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    n = 0
    for key, body in rows:
        # body 는 이미 결재선을 걷어낸 본문이므로 다시 자르지 않는다
        r = X.parse(body, vocab, sfx, already_body=True)
        conn.execute(
            "UPDATE ncr_body SET ncr_no=?, plant_unit=?, item_no=?, inspection_date=?,"
            " inspector=?, sec_title=?, sec_info=?, sec_issue=?, sec_cause=?, sec_plan=?,"
            " tags=?, prim_tags=?, imported_at=? WHERE document_key=?",
            (r["ncr_no"], r["plant_unit"], r["item_no"], r["inspection_date"],
             r["inspector"], r["sec_title"], r["sec_info"], r["sec_issue"],
             r["sec_cause"], r["sec_plan"], r["tags"], r["prim_tags"], now, key))
        n += 1
        if n % 2000 == 0:
            conn.commit()
            print("  %d/%d" % (n, len(rows)), flush=True)
    conn.commit()

    def cnt(col):
        return conn.execute(
            "SELECT count(*) FROM ncr_body WHERE COALESCE(%s,'')<>''" % col).fetchone()[0]
    print("\n항목별 확보 (전체 %d건)" % len(rows))
    for c in ("prim_tags", "tags", "item_no", "sec_issue", "sec_cause", "sec_plan",
              "ncr_no", "inspection_date", "inspector", "plant_unit"):
        print("  %-16s %5d  %5.1f%%" % (c, cnt(c), 100.0 * cnt(c) / len(rows)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
