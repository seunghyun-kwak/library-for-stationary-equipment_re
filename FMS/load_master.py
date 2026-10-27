# -*- coding: utf-8 -*-
"""HTC 설비 리스트(HTC Tags.xlsx, SAP 설비 마스터 전량)를 FMS 전용 DB 로 옮긴다.

원본은 사내 DRM 이 걸린 117MB 엑셀이라 DRM 게이트웨이(413, 용량 초과)로는 못 풀고,
Excel 을 COM 으로 열어(이 PC 의 DRM 클라이언트가 열람 권한으로 풀어 준다) 셀 값을
덩어리째 읽어 SQLite 에 직접 쓴다. Excel 로 다른 이름 저장을 하지 않으므로 결과
DB 는 평문이다.

    py -3 FMS/load_master.py ["D:\\...\\HTC Tags.xlsx"]

pywin32 가 있는 파이썬(py -3)으로 돌린다. 서버(FMS/app.py)는 결과 DB 를 읽기만 한다.
"""
from __future__ import annotations

import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "HTC Tags.xlsx"
DB = HERE / "data" / "fms_master.sqlite"
CHUNK = 20000

# 엑셀 머리글 → 컬럼명
COLS = [
    ("설비코드", "tag"), ("Cost Center", "cost_center"), ("공장명", "plant"), ("설비내역", "description"),
    ("등록상태", "status"), ("생성자", "created_by"), ("설비유형", "type_code"),
    ("설비유형(대)", "type_l"), ("설비유형(중)", "type_m"), ("설비유형(소)", "type_s"),
    ("작업장", "workcenter"), ("설비등급", "grade"), ("잔존연한", "remaining_life"), ("제조사", "maker"),
    ("기능위치", "func_loc"), ("EWR No", "ewr_no"), ("투자코드", "invest_code"), ("SAP Sequece", "sap_no"),
    ("최종 수정일", "updated"), ("생성일", "created"), ("Stream No", "stream_no"),
]


def norm(t):
    """화면·검색 대조 키 — 대문자, 공백 제거."""
    return re.sub(r"\s+", "", str(t or "")).upper()


def main():
    import win32com.client as win32

    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    c = sqlite3.connect(str(tmp))
    names = [n for _, n in COLS]
    c.execute("CREATE TABLE equipment (%s, tag_key TEXT)" % ", ".join(f"{n} TEXT" for n in names))
    c.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")

    t0 = time.time()
    xl = win32.DispatchEx("Excel.Application")       # 사용자가 열어 둔 Excel 과 분리
    xl.Visible = False
    xl.DisplayAlerts = False
    n = 0
    try:
        wb = xl.Workbooks.Open(str(SRC), ReadOnly=True, UpdateLinks=0)
        ws = wb.Worksheets(1)
        ur = ws.UsedRange
        nrow, ncol = ur.Rows.Count, ur.Columns.Count
        head = [str(v or "").strip() for v in ws.Range(ws.Cells(1, 1), ws.Cells(1, ncol)).Value[0]]
        idx = []
        for label, _ in COLS:
            if label not in head:
                raise SystemExit(f"머리글에 '{label}' 이 없습니다: {head}")
            idx.append(head.index(label))
        print(f"[마스터] {SRC.name} · 시트 '{ws.Name}' · {nrow - 1}행 · 열 {ncol}", flush=True)
        for r0 in range(2, nrow + 1, CHUNK):
            r1 = min(r0 + CHUNK - 1, nrow)
            block = ws.Range(ws.Cells(r0, 1), ws.Cells(r1, ncol)).Value
            rows = []
            for row in block:
                vals = [("" if row[i] is None else str(row[i]).strip()) for i in idx]
                if not vals[0]:
                    continue
                rows.append(vals + [norm(vals[0])])
            c.executemany("INSERT INTO equipment VALUES (%s)" % ",".join("?" * (len(names) + 1)), rows)
            n += len(rows)
            print(f"  {r1 - 1}/{nrow - 1}행 · {time.time() - t0:.0f}s", flush=True)
        wb.Close(SaveChanges=False)
    finally:
        xl.Quit()

    c.execute("CREATE INDEX ix_eq_key ON equipment(tag_key)")
    c.execute("CREATE INDEX ix_eq_desc ON equipment(description)")
    c.executemany("INSERT INTO meta VALUES (?,?)", [
        ("source", SRC.name), ("rows", str(n)),
        ("loaded_at", time.strftime("%Y-%m-%d %H:%M:%S")),
        ("source_mtime", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(SRC.stat().st_mtime))),
    ])
    c.commit()
    c.close()
    tmp.replace(DB)                                     # 다 쓴 뒤에 한 번에 바꿔 끼운다(서버가 반쯤 쓴 DB 를 읽지 않게)
    print(f"[완료] {n}건 → {DB} · {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
