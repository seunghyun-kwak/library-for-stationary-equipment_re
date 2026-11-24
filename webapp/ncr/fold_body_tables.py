# -*- coding: utf-8 -*-
"""이미 적재된 ncr_body 의 docx/doc 행에 표 접기(load_docx_body.fold_tables)를 다시 적용한다.

Word 문단 추출은 표 셀을 한 줄씩 흩어 놓아 앱 카드에서 두께표가 줄글로 보였다(2026-11-24).
NCR_Audit/data/full 의 Word 추출 기록(문단+표 격자)에서 자료표가 있는 문서만 다시 파싱해
sec_* 와 body 를 갱신한다. 공유폴더·Word COM 은 쓰지 않는다(수 초).
열화 금지: 새 값이 비면 기존 값을 남기고, 절 인식에 실패한 문서는 건드리지 않는다.

사용:
    py -3.12 webapp\\ncr\\fold_body_tables.py            webapp/data/ncr_body.sqlite 갱신
    py -3.12 webapp\\ncr\\fold_body_tables.py --copy <앱 DB 경로>   갱신 뒤 VACUUM INTO 로 사본까지
"""
import os
import sqlite3
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import load_docx_body as L      # noqa: E402

OUT_DB = os.path.join(os.path.dirname(HERE), "data", "ncr_body.sqlite")
SEC_COLS = ("sec_info", "sec_issue", "sec_cause", "sec_plan")


def main():
    args = sys.argv[1:]
    copy_to = args[args.index("--copy") + 1] if "--copy" in args else None
    full = L.load_full()
    conn = sqlite3.connect(OUT_DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT document_key, relative_path, src, sec_info, sec_issue, sec_cause, sec_plan "
                        "FROM ncr_body WHERE src IN ('docx', 'doc')").fetchall()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    n_doc = n_tbl = n_upd = n_skip = 0
    for r in rows:
        rec = full.get(L.nk(r["relative_path"]))
        if not rec:
            continue
        n_doc += 1
        if not any(L._data_table(t) for t in rec.get("tables") or []):
            continue
        n_tbl += 1
        parsed = L.parse_record(rec)
        if parsed["why"]:
            n_skip += 1
            continue
        cols = {c: parsed.get(c, "") for c in SEC_COLS}
        for c in SEC_COLS:
            if not cols[c] and r[c]:
                cols[c] = r[c]
        cols["body"] = parsed["body"]
        cols["chars"] = parsed["chars"]
        cols["imported_at"] = now
        conn.execute("UPDATE ncr_body SET %s WHERE document_key=?" % ", ".join("%s=?" % c for c in cols),
                     list(cols.values()) + [r["document_key"]])
        n_upd += 1
    conn.execute("INSERT OR REPLACE INTO meta(k, v) VALUES ('tables_folded_at', ?)", (now,))
    conn.commit()
    folded = conn.execute("SELECT count(*) FROM ncr_body WHERE sec_issue LIKE '%' || char(10) || '| %' "
                          "OR sec_plan LIKE '%' || char(10) || '| %' OR sec_cause LIKE '%' || char(10) || '| %'").fetchone()[0]
    print("docx/doc 기록 있음 %d · 자료표 있음 %d · 갱신 %d · 절 인식 실패로 건너뜀 %d · 절에 표가 든 행 %d"
          % (n_doc, n_tbl, n_upd, n_skip, folded))
    if copy_to:
        if os.path.exists(copy_to):
            os.remove(copy_to)
        conn.execute("VACUUM INTO ?", (copy_to,))
        print("사본:", copy_to, os.path.getsize(copy_to) // 1024, "KB")
    conn.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
