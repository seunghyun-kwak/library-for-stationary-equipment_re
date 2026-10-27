# -*- coding: utf-8 -*-
"""SAP 설비 마스터(HTC Tags.xlsx) 기준 원천별 커버리지 대조표.

설비마다 eCMS 일일점검(스냅샷 캐시) · eCMS 수집본(부서 공유폴더) · MAPS 검사보고서 ·
NCR 아카이브에 기록이 있는지 세고, 반대로 기록은 있는데 마스터에 없는 번호도 뽑는다.
eCMS 에는 설비가 태그 대신 SAP 번호(예: 300023802)로 들어간 행이 섞여 있어서,
마스터의 SAP Sequence 로 태그에 되돌려 붙인다.

    py -3 FMS/coverage_report.py          → FMS/reports/설비_원천별_커버리지(YYMMDD).xlsx

마스터는 FMS/load_master.py 가 먼저 만들어 둬야 한다.
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "webapp"))
import search_all as S  # noqa: E402

MASTER_DB = HERE / "data" / "fms_master.sqlite"
ECMS_DB = ROOT / "webapp" / "data" / "ecms_daily.sqlite"
SHARE_INDEX = Path(S.BASE) / "ecms" / "고정장치검사" / "_index"
OUT_DIR = HERE / "reports"


def key(t):
    return re.sub(r"\s+", "", str(t or "")).upper().strip('"')


def sapnum(t):
    """'000000000300065102' · '300065102' → '300065102'. 숫자만으로 된 값이 아니면 ''."""
    t = str(t or "").strip()
    return t.lstrip("0") if t.isdigit() else ""


def main():
    t0 = time.time()
    m = sqlite3.connect(MASTER_DB.as_uri() + "?mode=ro", uri=True)
    master = {}
    sap2tag = {}
    for tag, tk, plant, desc, tl, tm, ts, grade, fl, sap in m.execute(
            "SELECT tag, tag_key, plant, description, type_l, type_m, type_s, grade, func_loc, sap_no FROM equipment"):
        master[tk] = {"tag": tag, "plant": plant, "desc": desc, "type_m": (tm or "").strip(), "type_s": ts,
                      "grade": grade, "func_loc": fl, "sap": sapnum(sap)}
        if sapnum(sap):
            sap2tag[sapnum(sap)] = tk
    print(f"마스터 {len(master)}건 · SAP 번호 {len(sap2tag)}개", flush=True)

    def resolve(raw):
        """원천의 설비 표기 → (마스터 키 또는 원문 키, SAP 번호로 풀었는지)."""
        k = key(raw)
        if k in master:
            return k, False
        s = sapnum(k)
        if s and s in sap2tag:
            return sap2tag[s], True
        return k, False

    ecms = defaultdict(lambda: [0, ""])        # 키 → [건수, 최근 점검일]
    ecms_by_sap = 0
    with sqlite3.connect(ECMS_DB.as_uri() + "?mode=ro", uri=True) as c:
        for raw, n, last in c.execute("SELECT machine_nm, COUNT(*), MAX(check_date) FROM ecms_inspections GROUP BY machine_nm"):
            k, via = resolve(raw)
            ecms[k][0] += n
            ecms[k][1] = max(ecms[k][1], last or "")
            ecms_by_sap += n if via else 0
    print(f"eCMS 캐시 {sum(v[0] for v in ecms.values())}행 (SAP 번호로 풀린 행 {ecms_by_sap})", flush=True)

    coll = defaultdict(lambda: [0, ""])
    coll_by_sap = 0
    seen_folder = set()
    for f in sorted(SHARE_INDEX.glob("*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                fo = d.get("folder")
                if not fo or fo in seen_folder:
                    continue
                seen_folder.add(fo)
                k, via = resolve(d.get("machine_desc")) if key(d.get("machine_desc")) in master else resolve(d.get("machine"))
                coll[k][0] += 1
                coll[k][1] = max(coll[k][1], str(d.get("check_date") or "")[:10])
                coll_by_sap += 1 if via else 0
    print(f"수집본 {len(seen_folder)}건 (SAP 번호로 풀린 건 {coll_by_sap})", flush=True)

    maps = defaultdict(lambda: [0, ""])
    with S._ro(S.MAPS_DB) as c:
        for raw, n, last in c.execute("SELECT equnr, COUNT(*), MAX(insdt) FROM inspection_reports GROUP BY equnr"):
            k, _ = resolve(raw)
            maps[k][0] += n
            last = str(last or "")
            maps[k][1] = max(maps[k][1], f"{last[:4]}-{last[4:6]}-{last[6:8]}" if len(last) == 8 else last)
    ncr = Counter()
    with S._ro(S.NCR_DB) as c:
        for raw, n in c.execute("SELECT equipment_tag, COUNT(DISTINCT document_key) FROM equipment_mentions GROUP BY equipment_tag"):
            k, _ = resolve(raw)
            ncr[k] += n
    print(f"MAPS {sum(v[0] for v in maps.values())}건 · NCR 언급 {sum(ncr.values())}건 · {time.time() - t0:.0f}s", flush=True)

    # ---- 엑셀
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="1F3A5F")
    head_font = Font(color="FFFFFF", bold=True)

    def sheet(ws, header, rows, widths):
        ws.append(header)
        for c in ws[1]:
            c.fill, c.font = head_fill, head_font
            c.alignment = Alignment(horizontal="center", vertical="center")
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    # 1) 요약 — 공장 × 설비유형(중)
    agg = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    for k, e in master.items():
        g = agg[(e["plant"] or "(공장 없음)", e["type_m"] or "(유형 없음)")]
        has = [ecms[k][0] > 0 if k in ecms else False, coll[k][0] > 0 if k in coll else False,
               maps[k][0] > 0 if k in maps else False, ncr.get(k, 0) > 0]
        g[0] += 1
        for i, h in enumerate(has):
            g[i + 1] += h
        g[5] += not any(has)
    rows = sorted(([p, t, *v, f"{(v[0] - v[5]) / v[0]:.0%}" if v[0] else ""] for (p, t), v in agg.items()),
                  key=lambda r: (r[0], -r[2]))
    tot = [sum(r[i] for r in rows) for i in range(2, 8)]
    rows.append(["합계", "", *tot, f"{(tot[0] - tot[5]) / tot[0]:.0%}" if tot[0] else ""])
    ws = wb.active
    ws.title = "요약(공장×유형)"
    sheet(ws, ["공장명", "설비유형(중)", "마스터 설비", "eCMS 점검", "eCMS 수집본", "MAPS 보고서", "NCR", "기록 전무", "기록 보유율"],
          rows, [16, 34, 12, 11, 12, 12, 9, 11, 12])
    ws.cell(ws.max_row, 1).font = Font(bold=True)

    # 2) 설비별
    rows = []
    for k, e in sorted(master.items(), key=lambda kv: (kv[1]["plant"] or "", kv[0])):
        ec, co, mp = ecms.get(k, [0, ""]), coll.get(k, [0, ""]), maps.get(k, [0, ""])
        rows.append([e["tag"], e["plant"], e["desc"], e["type_m"], e["type_s"], e["grade"], e["func_loc"], e["sap"],
                     ec[0], ec[1], co[0], co[1], mp[0], mp[1], ncr.get(k, 0),
                     "기록 없음" if not (ec[0] or co[0] or mp[0] or ncr.get(k, 0)) else ""])
    ws = wb.create_sheet("설비별")
    sheet(ws, ["설비코드", "공장명", "설비내역", "설비유형(중)", "설비유형(소)", "설비등급", "기능위치", "SAP 번호",
               "eCMS 점검", "eCMS 최근", "수집본", "수집본 최근", "MAPS", "MAPS 최근", "NCR", "비고"],
          rows, [20, 12, 34, 26, 26, 8, 14, 12, 9, 11, 8, 11, 7, 11, 6, 9])

    # 3) 마스터에 없는 기록 — 오탈자·옛 번호·위치명 등
    orphan = defaultdict(lambda: [0, 0, 0, 0])
    for i, src in enumerate((ecms, coll, maps)):
        for k, v in src.items():
            if k and k not in master:
                orphan[k][i] += v[0]
    for k, n in ncr.items():
        if k and k not in master:
            orphan[k][3] += n
    rows = sorted(([k, *v, sum(v)] for k, v in orphan.items()), key=lambda r: -r[5])
    ws = wb.create_sheet("마스터에 없는 기록")
    sheet(ws, ["원천의 설비 표기", "eCMS 점검", "eCMS 수집본", "MAPS", "NCR", "합계"], rows, [40, 11, 12, 8, 8, 8])

    # 4) 설명
    ws = wb.create_sheet("읽는 법")
    notes = [
        ["기준", f"SAP 설비 마스터 HTC Tags.xlsx — {len(master)}건 (등록상태 '승인')"],
        ["eCMS 점검", "webapp/data/ecms_daily.sqlite 스냅샷 캐시(~2026-09-09)의 일일점검 행 수"],
        ["eCMS 수집본", "부서 공유폴더 ecms/고정장치검사 월간 수집 폴더 수(사진·첨부·소견 원문)"],
        ["MAPS", "공유폴더 maps_inspection_reports 의 검사보고서 건수"],
        ["NCR", "공유폴더 mydrive_NCR 의 설비 언급 문서 수"],
        ["SAP 번호 풀이", f"eCMS 에 태그 대신 SAP 번호로 들어간 행을 마스터로 되돌려 붙임 — 캐시 {ecms_by_sap}행, 수집본 {coll_by_sap}건"],
        ["마스터에 없는 기록", "원천에는 있는데 마스터 설비코드와 글자가 다른 표기. 오탈자·옛 번호·위치명·묶음 표기 등"],
        ["만든 때", time.strftime("%Y-%m-%d %H:%M")],
    ]
    sheet(ws, ["항목", "설명"], notes, [18, 100])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"설비_원천별_커버리지({time.strftime('%y%m%d')}).xlsx"
    wb.save(out)
    none = sum(1 for r in master if not (ecms.get(r, [0])[0] or coll.get(r, [0])[0] or maps.get(r, [0])[0] or ncr.get(r)))
    print(f"[완료] {out} · 기록 전무 {none}/{len(master)} · 마스터 밖 표기 {len(orphan)}개 · {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
