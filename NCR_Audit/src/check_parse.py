# -*- coding: utf-8 -*-
"""파서 검증용 — 인식률과 샘플을 눈으로 확인한다.

파서가 못 읽은 것을 문서 결함으로 오인하지 않기 위해, 감사 전에 반드시 이 스크립트로
인식률을 확인한다. 인식 실패가 남아 있으면 파서를 먼저 고친다.

문서 계열
  A 단일형 : 배관·설비 Leak/CUI형. 문제점이 1건, Design Data 는 문단형.
  B 다건형 : 가열로·열교환기 개방검사형. [문제점N] 이 반복되고 항목마다
             원인·대책·조치결과가 붙는다. Design Data 는 표형.

사용법: python src/check_parse.py <추출.jsonl> [샘플수]
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ncr_parse import HEADER_REQUIRED, parse, parse_opcond

# 계열별 필수 항목
REQ_SEC_A = ["개요", "Design Data", "문제점", "추정원인", "대책"]
REQ_SEC_B = ["개요", "Design Data"]          # 문제점·원인·대책은 항목 안에서 검사
REQ_DD_A = ["법규", "운전조건", "재질", "격리"]
REQ_DD_B = ["법규", "재질"]                   # 개방검사형은 격리·운전조건이 해당 없음


def main() -> None:
    path = sys.argv[1]
    nsample = int(sys.argv[2]) if len(sys.argv) > 2 else 12

    recs = [json.loads(l) for l in open(path, encoding="utf-8")]
    ok = [r for r in recs if "error" not in r]
    print(f"문서 {len(recs)}건 (읽기 실패 {len(recs) - len(ok)}건)\n")

    fam = Counter()
    miss = {"A_sec": Counter(), "A_dd": Counter(), "A_oc": Counter(),
            "B_sec": Counter(), "B_dd": Counter(), "B_item": Counter()}
    n = {"A_sec": 0, "A_dd": 0, "A_oc": 0, "B_sec": 0, "B_dd": 0, "B_item": 0}
    n_h = 0
    miss_h = Counter()
    sec_labels = Counter()
    item_counts = Counter()

    for r in ok:
        p = parse(r["paragraphs"], r.get("tables"))
        h, sec, dd = p["header"], p["sections"], p["design_data"]
        multi = p["multi"]
        if p.get("form") == "PM":
            fam["C PM보고서"] += 1
            continue
        fam["B 다건형" if multi else "A 단일형"] += 1

        mh = [lab for k, lab in HEADER_REQUIRED if k not in h]
        if mh:
            n_h += 1
            for x in mh:
                miss_h[x] += 1

        for s in sec:
            sec_labels[s] += 1

        if multi:
            item_counts[len(p["items"])] += 1
            ms = [s for s in REQ_SEC_B if s not in sec]
            if ms:
                n["B_sec"] += 1
                for x in ms:
                    miss["B_sec"][x] += 1
            md = [k for k in REQ_DD_B if k not in dd]
            if md:
                n["B_dd"] += 1
                for x in md:
                    miss["B_dd"][x] += 1
            # 항목별 원인·대책 유무
            bad = 0
            for it in p["items"]:
                for want in ("추정원인", "대책"):
                    if want not in it["sections"]:
                        miss["B_item"][want] += 1
                        bad += 1
            if bad:
                n["B_item"] += 1
        else:
            ms = [s for s in REQ_SEC_A if s not in sec]
            if ms:
                n["A_sec"] += 1
                for x in ms:
                    miss["A_sec"][x] += 1
            md = [k for k in REQ_DD_A if k not in dd]
            if md:
                n["A_dd"] += 1
                for x in md:
                    miss["A_dd"][x] += 1
            raw = dd.get("운전조건", "")
            if raw:
                oc = parse_opcond(raw)
                mo = [nm for nm, v in [("온도", oc["temp_c"]), ("압력", oc["pressure"]),
                                       ("Fluid", oc["fluid"])] if v in (None, "")]
                if mo:
                    n["A_oc"] += 1
                    for x in mo:
                        miss["A_oc"][x] += 1

    print(f"문서 계열: {dict(fam)}")
    print(f"다건형 항목 수 분포: {dict(sorted(item_counts.items()))}\n")
    print(f"헤더 항목 누락        {n_h:4d} / {len(ok)}   {dict(miss_h)}")
    print(f"[A] 필수 절 누락      {n['A_sec']:4d} / {fam['A 단일형']}   {dict(miss['A_sec'])}")
    print(f"[A] DD 항목 누락      {n['A_dd']:4d} / {fam['A 단일형']}   {dict(miss['A_dd'])}")
    print(f"[A] 운전조건 불완전   {n['A_oc']:4d} / {fam['A 단일형']}   {dict(miss['A_oc'])}")
    print(f"[B] 필수 절 누락      {n['B_sec']:4d} / {fam['B 다건형']}   {dict(miss['B_sec'])}")
    print(f"[B] DD 항목 누락      {n['B_dd']:4d} / {fam['B 다건형']}   {dict(miss['B_dd'])}")
    print(f"[B] 항목별 원인/대책 누락 {n['B_item']:4d} / {fam['B 다건형']}   {dict(miss['B_item'])}")
    print(f"\n인식된 절 분포: {dict(sec_labels)}")

    print(f"\n--- 운전조건 파싱 샘플 {nsample}건 ---")
    c = 0
    for r in ok:
        p = parse(r["paragraphs"], r.get("tables"))
        raw = p["design_data"].get("운전조건", "")
        if not raw or p["multi"]:
            continue
        oc = parse_opcond(raw)
        c += 1
        if c > nsample:
            break
        t = "None" if oc["temp_c"] is None else f"{oc['temp_c']:g}"
        print(f"  T={t:>7}  P={str(oc['pressure'])[:14]:>14}  "
              f"F={str(oc['fluid'])[:28]:<28}  << {raw[:58]}")


if __name__ == "__main__":
    main()
