# -*- coding: utf-8 -*-
"""DRM 보호 NCR docx -> 구조화 텍스트 (Word COM 사용).

사용법:
  python ncr_extract.py <출력.jsonl> [최대건수]
"""
import glob
import json
import os
import sys
import time
import traceback

import pythoncom
import win32com.client as win32

BASE = r"D:\Cowork\27TA_NCR_List\27TA 작업 검토_NCR (NCC, CBO)"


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
                            cells.append("")   # 병합 셀
                    rows.append(cells)
            except Exception:
                # 불규칙 표는 셀 순회로 대체
                rows = [[cell_text(c) for c in t.Range.Cells]]
            tables.append(rows)

        return {
            "paragraphs": paras,
            "tables": tables,
            "n_shapes": doc.InlineShapes.Count,
            "n_pages": doc.ComputeStatistics(2),   # wdStatisticPages
        }
    finally:
        doc.Close(False)


def main():
    out_path = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    files = sorted(glob.glob(os.path.join(BASE, "**", "*.docx"), recursive=True))
    if limit:
        files = files[:limit]

    pythoncom.CoInitialize()
    wd = win32.Dispatch("Word.Application")
    wd.Visible = False
    wd.DisplayAlerts = False

    done = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for i, path in enumerate(files, 1):
            rec = {
                "path": path,
                "folder": os.path.basename(os.path.dirname(path)),
                "name": os.path.basename(path),
            }
            try:
                rec.update(extract(wd, path))
                done += 1
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"
                rec["trace"] = traceback.format_exc()[-500:]
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{i}/{len(files)}] {'OK ' if 'error' not in rec else 'ERR'} {rec['name'][:70]}",
                  flush=True)

    try:
        wd.Quit()
    except Exception:
        pass
    print(f"\n완료: {done}/{len(files)}")


if __name__ == "__main__":
    main()
