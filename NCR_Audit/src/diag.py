# -*- coding: utf-8 -*-
"""미인식 건의 원문을 그대로 찍어 파서 문제인지 문서 결함인지 가린다.

사용법: python src/diag.py <추출.jsonl> <항목> [건수]
  항목: 문제점 | 압력 | 격리 | Fluid | 온도 | 절 | 캡션
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ncr_parse import REQUIRED_SECTIONS, parse, parse_opcond


def main() -> None:
    path, what = sys.argv[1], sys.argv[2]
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 6

    recs = [json.loads(l) for l in open(path, encoding="utf-8")]
    shown = 0
    for r in recs:
        if "error" in r:
            continue
        p = parse(r["paragraphs"], r.get("tables"))
        sec, dd = p["sections"], p["design_data"]
        oc = parse_opcond(dd.get("운전조건", ""))

        trigger = False
        if what == "문제점":
            trigger = "문제점" not in sec
        elif what == "격리":
            trigger = "격리" not in dd
        elif what in ("압력", "온도", "Fluid"):
            key = {"압력": "pressure", "온도": "temp_c", "Fluid": "fluid"}[what]
            trigger = bool(dd.get("운전조건")) and oc[key] in (None, "")
        elif what == "절":
            trigger = bool([s for s in REQUIRED_SECTIONS if s not in sec])
        elif what == "캡션":
            trigger = r.get("n_shapes", 0) > 0 and not p["captions"]

        if not trigger:
            continue
        shown += 1
        if shown > limit:
            break

        print("=" * 92)
        print(r["name"][:88])
        print(f"  인식된 절: {list(sec.keys())}")
        print(f"  DD: { {k: v[:44] for k, v in dd.items()} }")
        if what in ("압력", "온도", "Fluid"):
            print(f"  운전조건 원문: {dd.get('운전조건','')!r}")
            print(f"  파싱: {oc}")
        print("  대괄호 문단:")
        for x in r["paragraphs"]:
            s = x.strip()
            if s.startswith("["):
                print("     >", s[:96])
        if what in ("격리", "문제점", "절"):
            print("  Design Data 원문 줄:")
            for l in sec.get("Design Data", []):
                print("     >", l[:96])

    print(f"\n해당 문서 총 {shown - 1 if shown > limit else shown}건 이상 (표시 {min(shown, limit)}건)")


if __name__ == "__main__":
    main()
