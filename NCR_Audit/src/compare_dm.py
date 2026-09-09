# -*- coding: utf-8 -*-
"""판정 엔진 vs 검사원 판단 — 전량 대조.

검사원이 [원인]에 손상기구를 적은 문서만 골라, 그 문서의 [문제점]·Design Data를
판정 엔진에 넣고 나온 후보와 견준다. 엔진이 쓸 만한지 판단하는 유일한 방법이다.

**대조 규칙을 미리 못박는다** (사후에 유리하게 고르지 않기 위해)
  · 검사원 판단은 [원인] 절에서만 읽는다. 엔진 입력에는 [원인]을 넣지 않는다
    — 넣으면 정답을 보고 푸는 셈이 된다.
  · 검사원이 손상기구 이름을 적지 않은 문서는 대조 대상이 아니다(판정 불가).
  · '일치'는 1순위 일치, '후보 포함'은 상위 3위 안 포함으로 따로 센다.
  · 엔진이 배제한 경우는 배제 사유를 함께 남긴다 — 엔진 결함인지 문서
    정보 부족인지 사람이 판단할 수 있어야 한다.

사용법
  python src/compare_dm.py <추출dir> [--out 결과.jsonl] [--md 보고서.md] [--top 3]
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
# 순서 주의: `ncr_draft.py` 가 API571_KB/src 에도 있다. 이 패키지의 것을 써야
# 하므로 HERE 를 **먼저** 오게 둔다 (insert(0) 을 두 번 하면 뒤가 앞에 온다).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                "API571_KB", "src"))
sys.path.insert(0, HERE)

import dm_screener as dm  # noqa: E402
from ncr_parse import (parse, parse_opcond,  # noqa: E402
                       parse_opcond_sides)


def _load_local(name: str):
    """이 패키지의 모듈을 **파일 경로로** 불러온다.

    `ncr_draft.py` 가 API571_KB/src 에도 있어서 이름만으로 임포트하면 어느
    쪽이 잡히는지 sys.path 순서에 좌우된다(실제로 엉뚱한 쪽이 잡혔다).
    경로를 못박아 그 모호함을 없앤다."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        f"_local_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build_case = _load_local("ncr_draft").build_case

KB = dm.load_kb()
BY_ID = {d["id"]: d for d in KB}


def build_cause_index() -> list[tuple[str, re.Pattern]]:
    """[원인] 문장에서 손상기구를 찾아내는 색인.

    KB 의 한글명·영문명·약어를 쓴다. 키워드는 쓰지 않는다 — 키워드는 현상
    어휘가 섞여 있어 '원인으로 무엇을 적었는가'를 판별하기에 부적절하다."""
    out = []
    for d in KB:
        names = [d.get("title_ko"), d.get("title_en"), d.get("abbr")]
        alts = []
        for n in names:
            if not n or len(n) < 3:
                continue
            n = re.sub(r"\s*\([^)]*\)\s*", "", n).strip()
            if len(n) >= 3:
                alts.append(re.escape(n).replace(r"\ ", r"\s*"))
        # 널리 쓰이는 표기 변형
        extra = {
            "4.3.3": [r"\bCUI\b", r"보온재?\s*하부\s*부식"],
            "4.5.1": [r"염화물\s*(?:응력부식)?균열", r"\bCl\s*SCC\b", r"염화물\s*SCC"],
            "4.5.3": [r"가성\s*(?:취화|SCC|응력부식균열)", r"caustic\s*SCC"],
            "4.2.14": [r"침식\s*[-–]?\s*부식", r"erosion\s*[-–]?\s*corrosion"],
            "4.3.8": [r"\bMIC\b", r"미생물\s*부식"],
            "4.2.8": [r"크리?프", r"\bcreep\b"],
            "4.4.2": [r"고온\s*황화\s*부식", r"sulfidation"],
            "5.1.2.3": [r"습성\s*H2S", r"\bHIC\b", r"\bSOHIC\b", r"\bSSC\b",
                        r"블리스터"],
            "5.1.3.1": [r"\bHTHA\b", r"고온\s*수소\s*침식"],
            "4.2.16": [r"기계적?\s*피로", r"mechanical\s*fatigue"],
            "4.2.9": [r"열\s*피로", r"thermal\s*fatigue"],
            "4.2.17": [r"진동\s*(?:유발)?\s*피로", r"vibration.*fatigue"],
            "4.3.6": [r"이산화탄소\s*부식", r"CO2\s*부식", r"탄산\s*부식"],
            "4.2.15": [r"캐비테이션", r"cavitation", r"공동\s*현상"],
            "4.2.18": [r"내화물\s*(?:열화|손상)", r"refractory"],
            "4.3.2": [r"대기\s*부식", r"atmospheric\s*corrosion"],
        }.get(d["id"], [])
        pats = alts + extra
        if pats:
            out.append((d["id"], re.compile("|".join(pats), re.I)))
    return out


CAUSE_IDX = build_cause_index()


def inspector_dms(cause_text: str) -> list[str]:
    """검사원이 [원인]에 적은 손상기구 ID 목록."""
    if not cause_text.strip():
        return []
    return [did for did, rx in CAUSE_IDX if rx.search(cause_text)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("indir")
    ap.add_argument("--out")
    ap.add_argument("--md")
    ap.add_argument("--top", type=int, default=3)
    args = ap.parse_args()

    stat = Counter()
    pair = Counter()          # (검사원, 엔진1순위) 불일치 조합
    excl_reason = Counter()
    rows = []

    for f in sorted(glob.glob(os.path.join(args.indir, "part*.jsonl"))):
        for line in open(f, encoding="utf-8"):
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("error") or not rec.get("paragraphs"):
                continue

            p = parse(rec["paragraphs"], rec.get("tables"))
            sec, dd = p["sections"], p["design_data"]

            # 판정 단위를 정한다. 다건 문서는 **항목별**로 본다 —
            # 한 문서에 내화물 손상과 튜브 균열이 함께 있으면 통째로 넣어선
            # 판정이 안 된다(실제로 '부식피로 → 내화물 열화' 오판이 났다).
            units = []
            if p["items"]:
                for it in p["items"]:
                    units.append((
                        " ".join(it["sections"].get("추정원인") or []),
                        " ".join(it["sections"].get("문제점") or []),
                        f"[문제점{it['no']}]"))
                # 항목 밖(문서 수준)에도 원인이 있으면 하나 더 본다
                if sec.get("추정원인"):
                    units.append((" ".join(sec["추정원인"]),
                                  " ".join(sec.get("문제점") or []), "(문서)"))
            else:
                units.append((" ".join(sec.get("추정원인") or []),
                              " ".join(sec.get("문제점") or []), ""))

            # 열교환기·보일러는 관측/동측 조건이 다르다. 측별로 나눠 둔다.
            sides = parse_opcond_sides(dd.get("운전조건", "")) or [
                dict(parse_opcond(dd.get("운전조건", "")), side="")]

            for cause, prob, label in units:
                want = inspector_dms(cause)
                if not want:
                    stat["대조 불가 — 원인에 손상기구 이름 없음"] += 1
                    continue
                if not prob.strip():
                    stat["대조 불가 — 문제점이 비어 있음"] += 1
                    continue

                # 입력 구성은 초안 생성기와 **같은 함수**를 쓴다.
                # 외면 손상에 대기·염화물 환경을 더하고, 내화물 언급 시 재질에
                # REF 를 더하는 처리가 거기 있다.
                #
                # 측이 둘이면 **각각 판정해 병합**한다. 관측 H.C 650℃ 와
                # 동측 BFW 370℃ 는 서로 다른 손상기구를 부른다 — 한쪽만
                # 보면 반대쪽 기구(부식피로 등)를 통째로 놓친다.
                best: dict[str, float] = {}
                excl: dict[str, dict] = {}
                for oc in sides:
                    t = oc["temp_c"] if isinstance(oc["temp_c"], (int, float)) else None
                    case = build_case({
                        "tag": p["header"].get("no", "") or rec.get("equip_name", ""),
                        "line_no": "",
                        "title": rec.get("title", ""),
                        "plant": rec.get("plant", ""),
                        "findings": prob,
                        "material": dd.get("재질", ""),
                        "fluid": oc.get("fluid") or "",
                        "op_temp_c": t,
                    })
                    res = dm.screen(case, KB, top=max(args.top, 8))
                    for c in res["candidates"]:
                        if c["score"] > best.get(c["id"], -1):
                            best[c["id"]] = c["score"]
                    for c in res["excluded"]:
                        excl.setdefault(c["id"], c)
                # 어느 측에서든 후보로 올라온 것은 배제 목록에서 뺀다
                for cid in best:
                    excl.pop(cid, None)
                cands = [k for k, _ in sorted(best.items(), key=lambda kv: -kv[1])]

                hit1 = bool(set(want) & set(cands[:1]))
                hitN = bool(set(want) & set(cands[:args.top]))
                if hit1:
                    stat["1순위 일치"] += 1
                elif hitN:
                    stat[f"상위 {args.top} 포함"] += 1
                else:
                    stat["불일치"] += 1
                    for w in want[:1]:
                        pair[(w, cands[0] if cands else "없음")] += 1
                        if w in excl:
                            e = excl[w]
                            why = e.get("excluded") or e.get("reason") or ""
                            if not why:
                                why = "; ".join(
                                    str(v)[:70] for k, v in e.items()
                                    if k not in ("dm", "id", "score")
                                    and isinstance(v, str))
                            excl_reason[str(why)[:130] or "사유 미기재"] += 1

                rows.append({
                    "name": rec["name"], "rel": rec.get("rel", ""),
                    "unit": label,
                    "inspector": want, "engine": cands[:args.top],
                    "match": ("1순위" if hit1
                              else (f"상위{args.top}" if hitN else "불일치")),
                    "excluded": [w for w in want if w in excl],
                })

    n = sum(stat[k] for k in ("1순위 일치", f"상위 {args.top} 포함", "불일치"))
    print(f"대조 가능 판정단위 {n:,}건 (다건 문서는 [문제점N] 항목별) "
          f"(전체에서 원인에 손상기구 이름이 없어 제외한 문서 "
          f"{stat['대조 불가 — 원인에 손상기구 이름 없음']:,}건)\n")
    for k in ("1순위 일치", f"상위 {args.top} 포함", "불일치"):
        v = stat[k]
        print(f"  {k:16} {v:6,}  {100 * v / max(n, 1):5.1f}%")

    print("\n불일치 상위 조합 (검사원 → 엔진 1순위):")
    for (w, g), v in pair.most_common(12):
        print(f"  {v:4}  {w} {BY_ID.get(w, {}).get('title_ko', '?')[:16]:18}"
              f" → {g} {BY_ID.get(g, {}).get('title_ko', '?')[:16]}")

    if excl_reason:
        print("\n검사원 판단을 엔진이 **배제**한 사유:")
        for k, v in excl_reason.most_common(8):
            print(f"  {v:4}  {k}")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"\n상세 저장: {args.out}")


if __name__ == "__main__":
    main()
