# -*- coding: utf-8 -*-
"""NCR 전량 손상기구 색인 — 판정단위마다 검사원 판단과 엔진 후보를 남긴다.

compare_dm.py 는 **검사원이 [원인]에 손상기구를 적은 905건만** 남긴다(엔진 검증용).
이 스크립트는 그 반대로 **모든 판정단위**를 남긴다 — 검사원 판단이 없어도 엔진 후보는
있으므로, "CUI 로 판정된 NCR 전부" 같은 조회에 쓰인다.

출력 한 줄 = 판정단위 하나:
  rel, name, year, folder, plant, equip, equip_name, title,
  unit            '[문제점N]' / '(문서)' / ''
  header_no       Design Data 의 Line/Item/Tag No. (설비 태그 연결에 쓴다)
  inspector       검사원이 [원인]에 적은 기구 ID 목록 (없으면 [])
  engine          엔진 후보 상위 N [{id, score, conf}] (문제점이 비어 있으면 [])
  excluded        검사원 판단 중 엔진이 배제한 ID

입력 구성·판정 단위·측별 병합 규칙은 compare_dm.py 와 **같아야** 한다 — 그쪽에서
검증한 수치가 이쪽에도 적용된다는 뜻이기 때문이다. 그래서 그 모듈을 그대로 불러 쓴다.

사용법
  python src/dm_index.py <추출dir> --out report/dm_index.jsonl [--top 3] [--limit N]
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                "API571_KB", "src"))
sys.path.insert(0, HERE)

import dm_screener as dm  # noqa: E402
from ncr_parse import parse, parse_opcond, parse_opcond_sides  # noqa: E402

# compare_dm 의 규칙(원인 색인·build_case 로더)을 그대로 쓴다. 두 벌 만들지 않는다.
import compare_dm as cmp  # noqa: E402

KB = cmp.KB


def units_of(p: dict) -> list[tuple[str, str, str]]:
    """(원인, 문제점, 라벨). compare_dm.main 과 같은 규칙."""
    sec = p["sections"]
    units = []
    if p["items"]:
        for it in p["items"]:
            units.append((" ".join(it["sections"].get("추정원인") or []),
                          " ".join(it["sections"].get("문제점") or []),
                          f"[문제점{it['no']}]"))
        if sec.get("추정원인"):
            units.append((" ".join(sec["추정원인"]),
                          " ".join(sec.get("문제점") or []), "(문서)"))
    else:
        units.append((" ".join(sec.get("추정원인") or []),
                      " ".join(sec.get("문제점") or []), ""))
    return units


def screen_unit(rec: dict, p: dict, prob: str, sides: list[dict], top: int):
    best: dict[str, dict] = {}
    excl: dict[str, dict] = {}
    for oc in sides:
        t = oc["temp_c"] if isinstance(oc["temp_c"], (int, float)) else None
        case = cmp.build_case({
            "tag": p["header"].get("no", "") or rec.get("equip_name", ""),
            "line_no": "",
            "title": rec.get("title", ""),
            "plant": rec.get("plant", ""),
            "findings": prob,
            "material": p["design_data"].get("재질", ""),
            "fluid": oc.get("fluid") or "",
            "op_temp_c": t,
        })
        res = dm.screen(case, KB, top=max(top, 8))
        for c in res["candidates"]:
            if c["score"] > best.get(c["id"], {}).get("score", -1):
                best[c["id"]] = {"id": c["id"], "score": round(c["score"], 1),
                                 "conf": c.get("confidence", "")}
        for c in res["excluded"]:
            excl.setdefault(c["id"], c)
    for cid in best:
        excl.pop(cid, None)
    ranked = sorted(best.values(), key=lambda x: -x["score"])[:top]
    return ranked, excl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("indir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="문서 수 제한(시험용)")
    args = ap.parse_args()

    stat = Counter()
    t0 = time.time()
    n_docs = 0
    with open(args.out, "w", encoding="utf-8") as out:
        for f in sorted(glob.glob(os.path.join(args.indir, "part*.jsonl"))):
            for line in open(f, encoding="utf-8"):
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("error") or not rec.get("paragraphs"):
                    stat["문단 없음"] += 1
                    continue
                n_docs += 1
                if args.limit and n_docs > args.limit:
                    break

                p = parse(rec["paragraphs"], rec.get("tables"))
                dd = p["design_data"]
                sides = parse_opcond_sides(dd.get("운전조건", "")) or [
                    dict(parse_opcond(dd.get("운전조건", "")), side="")]

                for cause, prob, label in units_of(p):
                    want = cmp.inspector_dms(cause)
                    engine, excl = ([], {})
                    if prob.strip():
                        engine, excl = screen_unit(rec, p, prob, sides, args.top)
                        stat["엔진 판정"] += 1
                    else:
                        stat["문제점 비어 있음"] += 1
                    if want:
                        stat["검사원 판단 있음"] += 1
                    out.write(json.dumps({
                        "rel": rec.get("rel", ""), "name": rec["name"],
                        "year": rec.get("year", ""), "folder": rec.get("folder", ""),
                        "plant": rec.get("plant", ""), "equip": rec.get("equip", ""),
                        "equip_name": rec.get("equip_name", ""),
                        "title": rec.get("title", ""),
                        "unit": label,
                        "header_no": p["header"].get("no", ""),
                        "inspector": want,
                        "engine": engine,
                        "excluded": [w for w in want if w in excl],
                    }, ensure_ascii=False) + "\n")
                    stat["판정단위"] += 1
            else:
                continue
            break

    dt = time.time() - t0
    print(f"문서 {n_docs:,}건 → 판정단위 {stat['판정단위']:,}건, {dt:,.0f}초")
    for k in ("엔진 판정", "검사원 판단 있음", "문제점 비어 있음", "문단 없음"):
        print(f"  {k:12} {stat[k]:6,}")
    print(f"저장: {args.out}")


if __name__ == "__main__":
    main()
