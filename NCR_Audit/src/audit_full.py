# -*- coding: utf-8 -*-
"""전량 감사 — 9천 건 규모를 JSONL 로 스트리밍 처리한다.

`ncr_audit.py` 의 판정 로직을 그대로 쓰되, 결과를 한 줄씩 써서 메모리를 아끼고
중단 후 재실행이 가능하게 한다. 폴더 완결성 점검은 전량이므로 유효하다.

사용법
  python src/audit_full.py <data/full 디렉토리> <출력.jsonl> [--summary 요약.json]
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from ncr_audit import audit_collection, audit_one


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("indir")
    ap.add_argument("out")
    ap.add_argument("--summary")
    args = ap.parse_args()

    parts = sorted(glob.glob(os.path.join(args.indir, "part*.jsonl")))
    print(f"입력 파일 {len(parts)}개", flush=True)

    done = set()
    if os.path.exists(args.out):
        for line in open(args.out, encoding="utf-8"):
            try:
                done.add(json.loads(line)["name"] + "|" + json.loads(line).get("rel", ""))
            except Exception:
                pass
        print(f"  이미 감사 {len(done)}건", flush=True)

    results = []
    n = 0
    with open(args.out, "a", encoding="utf-8") as out:
        for p in parts:
            for line in open(p, encoding="utf-8"):
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                key = rec.get("name", "") + "|" + rec.get("rel", "")
                if key in done:
                    continue
                rec.setdefault("path", rec.get("path", ""))
                rec.setdefault("folder", rec.get("folder", "?"))
                try:
                    r = audit_one(rec)
                except Exception as e:
                    r = {"name": rec.get("name", ""), "folder": rec.get("folder", ""),
                         "path": rec.get("path", ""), "year": rec.get("year", ""),
                         "plant": rec.get("plant", ""), "equip_name": rec.get("equip_name", ""),
                         "doc_type": "?", "family": "?",
                         "findings": [{"severity": "HIGH", "code": "AUDIT_FAIL",
                                       "message": f"감사 중 오류: {type(e).__name__}",
                                       "detail": str(e)[:200]}]}
                r["rel"] = rec.get("rel", "")
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
                if n % 500 == 0:
                    print(f"  {n}건", flush=True)
    print(f"감사 {n}건 추가 -> {args.out}", flush=True)

    # 요약 + 폴더 완결성 (전량이므로 유효)
    if args.summary:
        rows = []
        for line in open(args.out, encoding="utf-8"):
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
        codes = Counter()
        sev = Counter()
        fam = Counter()
        for r in rows:
            fam[r.get("family", "?")] += 1
            for f in r["findings"]:
                codes[f["code"]] += 1
                sev[f["severity"]] += 1
        clean = sum(1 for r in rows if not r["findings"])
        high = sum(1 for r in rows if any(f["severity"] == "HIGH" for f in r["findings"]))
        coll = audit_collection(rows, True)

        summary = {
            "n_docs": len(rows), "n_clean": clean, "n_high": high,
            "families": dict(fam), "severity_counts": dict(sev),
            "code_counts": codes.most_common(),
            "collection_issues": coll,
        }
        json.dump(summary, open(args.summary, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"\n문서 {len(rows):,}건 / 지적없음 {clean:,} ({clean/len(rows)*100:.0f}%) "
              f"/ 중대포함 {high:,}")
        print("등급별:", dict(sev))
        print("\n상위 지적:")
        for c, k in codes.most_common(20):
            print(f"  {k:6,}  {c}")
        print(f"\n문서집합 지적 {len(coll):,}건:",
              dict(Counter(i['code'] for i in coll)))
        print(f"요약 저장: {args.summary}")


if __name__ == "__main__":
    main()
