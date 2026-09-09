# -*- coding: utf-8 -*-
"""공장 × 설비 계층 표본을 뽑아 Word COM으로 본문을 추출한다.

전체 4,600여 건을 모두 여는 것은 비현실적이므로(문서당 2~4초),
공장·설비 조합마다 최근 문서를 골라 대표성 있는 표본을 만든다.

사용법:
  python src/sample_and_extract.py <portfolio.json> <출력.jsonl> [건수/셀] [총상한]
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from collections import defaultdict

import pythoncom
import win32com.client as win32


def cell_text(c):
    t = c.Range.Text or ""
    return t.replace("\r\x07", " ").replace("\x07", "").replace("\r", " ").strip()


def extract(wd, path):
    doc = wd.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False,
                            Visible=False)
    try:
        paras = []
        for p in doc.Paragraphs:
            s = (p.Range.Text or "").replace("\x07", "").strip()
            if s:
                paras.append(s)
        tables = []
        for t in doc.Tables:
            rows = []
            try:
                for r in range(1, t.Rows.Count + 1):
                    cells = []
                    for c in range(1, t.Columns.Count + 1):
                        try:
                            cells.append(cell_text(t.Cell(r, c)))
                        except Exception:
                            cells.append("")
                    rows.append(cells)
            except Exception:
                rows = [[cell_text(c) for c in t.Range.Cells]]
            tables.append(rows)
        return {"paragraphs": paras, "tables": tables,
                "n_shapes": doc.InlineShapes.Count,
                "n_pages": doc.ComputeStatistics(2)}
    finally:
        doc.Close(False)


def main() -> None:
    pf_path, out_path = sys.argv[1], sys.argv[2]
    per_cell = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    cap = int(sys.argv[4]) if len(sys.argv) > 4 else 600

    rows = json.load(open(pf_path, encoding="utf-8"))["rows"]

    # 공장 × 설비 셀별로 최근 연도 우선 정렬 후 상위 선택
    cells = defaultdict(list)
    for r in rows:
        if not r.get("full"):
            continue
        key = (r["plant"] or "?", r["equip"] or "?")
        cells[key].append(r)

    picked = []
    for key, items in cells.items():
        items.sort(key=lambda x: (x["year"], x["name"]), reverse=True)
        picked.extend(items[:per_cell])

    # 이미 추출한 27TA 문서는 건너뛴다 (파일명 기준)
    seen = set()
    prev = os.path.join(os.path.dirname(out_path), "ncr_extract.jsonl")
    if os.path.exists(prev):
        for line in open(prev, encoding="utf-8"):
            try:
                seen.add(json.loads(line)["name"])
            except Exception:
                pass
    picked = [p for p in picked if p["name"] not in seen]

    picked.sort(key=lambda x: (x["year"], x["plant"], x["equip"]), reverse=True)
    picked = picked[:cap]
    print(f"셀 {len(cells)}개 / 표본 {len(picked)}건 (셀당 최대 {per_cell})", flush=True)

    done_names = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            try:
                done_names.add(json.loads(line)["name"])
            except Exception:
                pass
        print(f"  이미 추출 {len(done_names)}건 — 건너뜀", flush=True)

    pythoncom.CoInitialize()
    wd = win32.Dispatch("Word.Application")
    wd.Visible = False
    wd.DisplayAlerts = False

    ok = err = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for i, r in enumerate(picked, 1):
            if r["name"] in done_names:
                continue
            rec = {"name": r["name"], "path": r["full"], "folder": r["folder"],
                   "year": r["year"], "plant": r["plant"], "equip": r["equip"],
                   "equip_name": r["equip_name"], "title": r["title"]}
            try:
                rec.update(extract(wd, r["full"]))
                ok += 1
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"
                rec["trace"] = traceback.format_exc()[-300:]
                err += 1
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 20 == 0 or i == len(picked):
                print(f"  [{i}/{len(picked)}] ok={ok} err={err}", flush=True)

    try:
        wd.Quit()
    except Exception:
        pass
    print(f"\n완료 ok={ok} err={err} -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
