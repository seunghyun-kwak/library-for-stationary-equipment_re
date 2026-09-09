# -*- coding: utf-8 -*-
"""전량 추출의 완결성을 검증한다 — '전부 읽었다'고 말하기 전에 반드시 통과해야 한다.

이 단계가 없어서 한 번 크게 틀렸다. 워커가 `DRAINED`(담당 분량 완료)로
정상 종료했지만, 실제로는 사내 공유가 실행 중 끊겨 2,429건(27%)이
`FileNotFoundError [WinError 53]` 로 실패해 있었다. 실패 기록이 '처리 완료'
집합에 들어가기 때문에 워커 입장에서는 할 일이 없어진 것이 맞았다.

그래서 완료 판단은 워커의 종료 메시지가 아니라 **이 검증**으로 한다.

종료 코드
  0 : 전량 성공 (재시도할 것이 없다)
  1 : 미처리·실패가 남아 있다 → purge_errors 후 재실행 필요

사용법
  python src/verify_extract.py <portfolio.json> <추출dir> [--json 결과.json]
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter


def load(indir: str) -> tuple[dict, int, int]:
    """추출 결과를 rel 기준으로 모은다. 성공 기록을 실패 기록보다 우선한다."""
    seen: dict[str, dict] = {}
    lines = dup = 0
    for f in sorted(glob.glob(os.path.join(indir, "part*.jsonl"))):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            lines += 1
            try:
                r = json.loads(line)
            except Exception:
                continue
            rel = r.get("rel")
            if rel is None:
                continue
            if rel in seen:
                dup += 1
                if seen[rel].get("error") and not r.get("error"):
                    seen[rel] = r
            else:
                seen[rel] = r
    return seen, lines, dup


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("portfolio")
    ap.add_argument("indir")
    ap.add_argument("--json", help="검증 결과를 JSON 으로 저장")
    args = ap.parse_args()

    # Word 잠금파일(`~$...`)은 문서가 아니므로 대상에서 뺀다
    want = {r["rel"] for r in json.load(open(args.portfolio, encoding="utf-8"))["rows"]
            if r.get("full") and not os.path.basename(r["name"]).startswith("~$")}
    seen, lines, dup = load(args.indir)

    skips = set()
    for f in glob.glob(os.path.join(args.indir, "skip*.txt")):
        skips |= {l.strip() for l in open(f, encoding="utf-8") if l.strip()}

    ok = {k: v for k, v in seen.items() if not v.get("error")}
    err = {k: v for k, v in seen.items() if v.get("error")}
    missing = want - set(seen) - skips

    # 일시 실패(네트워크·Word 사망)와 문서 자체 문제를 구분한다.
    # 앞의 것은 재시도하면 되고, 뒤의 것은 사람이 봐야 한다.
    TRANSIENT = ("WinError 53", "WinError 64", "WinError 1231", "RPC",
                 "네트워크", "원격 프로시저")
    transient = {k: v for k, v in err.items()
                 if any(t in v["error"] for t in TRANSIENT)}
    persistent = {k: v for k, v in err.items() if k not in transient}

    npara = sum(len(v.get("paragraphs") or []) for v in ok.values())
    ntab = sum(len(v.get("tables") or []) for v in ok.values())
    nshape = sum(v.get("n_shapes") or 0 for v in ok.values())
    empty = [v for v in ok.values() if not v.get("paragraphs")]

    print(f"대상 문서      : {len(want):,}건")
    print(f"기록 줄 수     : {lines:,} (중복 {dup:,})")
    print(f"성공           : {len(ok):,}  ({100 * len(ok) / max(len(want), 1):.2f}%)")
    print(f"실패           : {len(err):,}  "
          f"(일시 {len(transient):,} · 문서 자체 {len(persistent):,})")
    print(f"건너뜀(멈춤)   : {len(skips):,}")
    print(f"미처리         : {len(missing):,}")
    print(f"\n본문 문단 {npara:,}개 (문서당 {npara / max(len(ok), 1):.0f}) · "
          f"표 {ntab:,}개 · 사진 {nshape:,}장")
    print(f"문단 없는 문서 : {len(empty)}건")

    if err:
        print("\n실패 유형:")
        for k, v in Counter(v["error"][:80] for v in err.values()).most_common(8):
            print(f"  {v:5}  {k}")
    if persistent:
        print("\n문서 자체 문제 (사람이 확인해야 함):")
        for v in list(persistent.values())[:12]:
            print(f"  {v['name'][:74]}")
            print(f"      {v['error'][:110]}")

    todo = len(missing) + len(transient)
    if args.json:
        json.dump({
            "n_target": len(want), "n_ok": len(ok), "n_err": len(err),
            "n_transient": len(transient), "n_persistent": len(persistent),
            "n_missing": len(missing), "n_skipped": len(skips),
            "n_paragraphs": npara, "n_tables": ntab, "n_shapes": nshape,
            "persistent": [{"name": v["name"], "rel": k, "error": v["error"]}
                           for k, v in persistent.items()],
        }, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\n검증 결과 저장: {args.json}")

    if todo:
        print(f"\n**미완료 {todo:,}건** — purge_errors 후 재추출이 필요하다.")
        return 1
    print("\n전량 확인 완료 — 재시도할 것이 없다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
