# -*- coding: utf-8 -*-
"""NCR 아카이브 전체를 파일명 기준으로 공장·설비·손상유형별 집계한다.

문서를 열지 않고 파일명만 보므로 수천 건을 빠르게 훑을 수 있다.
내용 기반 분석(양식·서술 품질)은 ncr_audit.py 가 담당한다.

사용법: python src/portfolio.py <unc_inventory.json> [--out 결과.json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ncr_taxonomy import (DAMAGE, EQUIP, PLANT, classify_damage, classify_equip,
                          classify_plant, classify_service, classify_status)


def is_ncr_doc(f: dict) -> bool:
    ext = os.path.splitext(f["name"])[1].lower()
    if ext not in (".docx", ".doc"):
        return False
    return bool(re.search(r"NCR", f["name"], re.I))


def clean_title(name: str) -> str:
    """파일명에서 분류에 쓸 제목만 남긴다."""
    s = re.sub(r"^\d+_", "", name)               # 02_ 접두
    s = re.sub(r"\.(docx?|\[\d+\])+$", "", s, flags=re.I)
    s = re.sub(r"\.docx?\[\d+\]\.docx?$", "", s, flags=re.I)
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("inventory")
    ap.add_argument("--out")
    ap.add_argument("--md")
    args = ap.parse_args()

    files = json.load(open(args.inventory, encoding="utf-8"))
    ncrs = [f for f in files if is_ncr_doc(f)]

    rows = []
    for f in ncrs:
        title = clean_title(f["name"])
        plant, p_why = classify_plant(title)
        eq, eq_name, eq_why = classify_equip(title)
        rows.append({
            "year": f["year"], "folder": f["sub"], "name": f["name"],
            "title": title, "rel": f["rel"], "full": f.get("full", ""),
            "size": f["size"],
            "plant": plant, "plant_why": p_why,
            "equip": eq, "equip_name": eq_name, "equip_why": eq_why,
            "service": classify_service(title),
            "damage": classify_damage(title),
            "status": classify_status(title),
        })

    # ── 집계 출력
    print(f"목록 파일 {len(files)}건 / NCR 문서 {len(ncrs)}건\n")

    yr = Counter(r["year"] for r in rows)
    print("=== 연도별 ===")
    for y in sorted(yr):
        print(f"  {y}  {yr[y]:5d}")

    print("\n=== 공장별 ===")
    pl = Counter(r["plant"] or "(미분류)" for r in rows)
    for k, n in pl.most_common():
        print(f"  {n:5d}  {PLANT.get(k, k)}")

    print("\n=== 설비별 ===")
    eqc = Counter(r["equip_name"] or "(미분류)" for r in rows)
    for k, n in eqc.most_common():
        print(f"  {n:5d}  {k}")

    print("\n=== 공장 × 설비 (상위 30) ===")
    px = Counter((r["plant"], r["equip_name"]) for r in rows
                 if r["plant"] and r["equip_name"])
    for (p, e), n in px.most_common(30):
        print(f"  {n:5d}  {PLANT.get(p, p):<22} {e}")

    print("\n=== 손상유형 (중복 계수) ===")
    dm = Counter(d for r in rows for d in r["damage"])
    for k, n in dm.most_common():
        print(f"  {n:5d}  {k}")

    print("\n=== 배관 계통 (상위 15) ===")
    sv = Counter(s for r in rows for s in r["service"])
    for k, n in sv.most_common(15):
        print(f"  {n:5d}  {k}")

    print("\n=== 문서 종류 ===")
    st = Counter(r["status"] for r in rows)
    for k, n in st.most_common():
        print(f"  {n:5d}  {k}")

    print("\n=== 공장별 주요 손상유형 (각 상위 4) ===")
    by_plant = defaultdict(Counter)
    for r in rows:
        if not r["plant"]:
            continue
        for d in r["damage"]:
            by_plant[r["plant"]][d] += 1
    for p, c in sorted(by_plant.items(), key=lambda kv: -sum(kv[1].values())):
        top = " · ".join(f"{k} {v}" for k, v in c.most_common(4))
        print(f"  {PLANT.get(p, p):<22} {top}")

    print("\n=== 설비별 주요 손상유형 (각 상위 4) ===")
    by_eq = defaultdict(Counter)
    for r in rows:
        if not r["equip_name"]:
            continue
        for d in r["damage"]:
            by_eq[r["equip_name"]][d] += 1
    for e, c in sorted(by_eq.items(), key=lambda kv: -sum(kv[1].values()))[:14]:
        top = " · ".join(f"{k} {v}" for k, v in c.most_common(4))
        print(f"  {e:<30} {top}")

    if args.out:
        json.dump({"n_files": len(files), "n_ncr": len(ncrs), "rows": rows},
                  open(args.out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"\n저장: {args.out}")

    if args.md:
        write_md(args.md, files, rows)
        print(f"저장: {args.md}")


def write_md(path: str, files: list, rows: list) -> None:
    L = []
    A = L.append
    yr = Counter(r["year"] for r in rows)
    pl = Counter(r["plant"] for r in rows if r["plant"])
    eqc = Counter(r["equip_name"] for r in rows if r["equip_name"])
    dm = Counter(d for r in rows for d in r["damage"])
    sv = Counter(s for r in rows for s in r["service"])
    st = Counter(r["status"] for r in rows)
    n_np = sum(1 for r in rows if not r["plant"])
    n_ne = sum(1 for r in rows if not r["equip_name"])

    A("# NCR 아카이브 공장·설비별 분석")
    A("")
    A(f"- 대상: `mydrive_NCR/originals` 전체 파일 **{len(files):,}건** 중 "
      f"NCR 문서 **{len(rows):,}건** ({min(yr)}~{max(yr)}년)")
    A("- 분석 기준: 파일명의 설비 태그(`<공장><단지>-<설비코드><번호>`)와 공장명·손상어휘")
    A(f"- 공장 특정 불가 {n_np:,}건 ({n_np/len(rows)*100:.0f}%), "
      f"설비 특정 불가 {n_ne:,}건 ({n_ne/len(rows)*100:.0f}%) — "
      "스팀트랩·Fireproofing·전공장 등 계통·공통 작업이 대부분")
    A("")

    A("## 1. 연도별 발행 추이")
    A("")
    A("| 연도 | 건수 |")
    A("|---|---|")
    for y in sorted(yr):
        A(f"| {y} | {yr[y]:,} |")
    A("")

    A("## 2. 공장별")
    A("")
    A("| 공장 | NCR 건수 | 비중 |")
    A("|---|---|---|")
    tot = sum(pl.values())
    for k, n in pl.most_common():
        A(f"| {PLANT.get(k, k)} | {n:,} | {n/tot*100:.1f}% |")
    A("")

    A("## 3. 설비별")
    A("")
    A("| 설비 | NCR 건수 | 비중 |")
    A("|---|---|---|")
    tot2 = sum(eqc.values())
    for k, n in eqc.most_common():
        A(f"| {k} | {n:,} | {n/tot2*100:.1f}% |")
    A("")

    A("## 4. 공장 × 설비 (상위 25)")
    A("")
    px = Counter((r["plant"], r["equip_name"]) for r in rows
                 if r["plant"] and r["equip_name"])
    A("| 공장 | 설비 | 건수 |")
    A("|---|---|---|")
    for (p, e), n in px.most_common(25):
        A(f"| {PLANT.get(p, p)} | {e} | {n:,} |")
    A("")

    A("## 5. 손상유형 (제목 기준, 중복 계수)")
    A("")
    A("| 손상유형 | 건수 |")
    A("|---|---|")
    for k, n in dm.most_common():
        A(f"| {k} | {n:,} |")
    A("")

    A("## 6. 공장별 주요 손상유형")
    A("")
    by_plant = defaultdict(Counter)
    for r in rows:
        if r["plant"]:
            for d in r["damage"]:
                by_plant[r["plant"]][d] += 1
    A("| 공장 | 1위 | 2위 | 3위 | 4위 |")
    A("|---|---|---|---|---|")
    for p, c in sorted(by_plant.items(), key=lambda kv: -sum(kv[1].values())):
        t = c.most_common(4)
        cells = [f"{k} {v}" for k, v in t] + [""] * (4 - len(t))
        A(f"| {PLANT.get(p, p)} | " + " | ".join(cells) + " |")
    A("")

    A("## 7. 설비별 주요 손상유형")
    A("")
    by_eq = defaultdict(Counter)
    for r in rows:
        if r["equip_name"]:
            for d in r["damage"]:
                by_eq[r["equip_name"]][d] += 1
    A("| 설비 | 1위 | 2위 | 3위 | 4위 |")
    A("|---|---|---|---|---|")
    for e, c in sorted(by_eq.items(), key=lambda kv: -sum(kv[1].values()))[:16]:
        t = c.most_common(4)
        cells = [f"{k} {v}" for k, v in t] + [""] * (4 - len(t))
        A(f"| {e} | " + " | ".join(cells) + " |")
    A("")

    A("## 8. 배관 계통 (상위 15)")
    A("")
    A("| 계통 | 건수 |")
    A("|---|---|")
    for k, n in sv.most_common(15):
        A(f"| {k} | {n:,} |")
    A("")

    A("## 9. 문서 종류")
    A("")
    A("| 종류 | 건수 |")
    A("|---|---|")
    for k, n in st.most_common():
        A(f"| {k} | {n:,} |")
    A("")

    A("## 10. 설비 코드 대응표 (데이터로 확인)")
    A("")
    A("제목에 함께 적힌 설비 용어로 확인한 코드 뜻이다.")
    A("")
    A("| 코드 | 설비 |")
    A("|---|---|")
    used = Counter()
    for r in rows:
        if r["equip"]:
            used[r["equip"]] += 1
    for code, n in used.most_common():
        if code in EQUIP:
            A(f"| {code} | {EQUIP[code][0]} ({n:,}건) |")
    A("")

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
