# -*- coding: utf-8 -*-
"""NCR에 적힌 추정원인 vs API 571 판정 엔진이 지목하는 손상기구 대조.

원칙
  1) 엔진에는 **문제점(관찰 사실)만** 넣는다. NCR이 쓴 원인을 넣으면 대조가 무의미해진다.
  2) NCR 원인 문장은 어휘 규칙으로 API 571 손상기구 ID에 매핑한다. 매핑 근거(일치한 표현)를
     항상 함께 남겨 사람이 검증할 수 있게 한다.
  3) API 571 손상기구가 아닌 원인(부품 열화, 동파, 제작·시공 결함, 구조물)은
     '범위 밖'으로 분류하고 대조 대상에서 제외한다. 억지로 매핑하지 않는다.

사용법
  python src/ncr_vs_api571.py data/ncr_extract.jsonl --out report/compare.json
                              [--md report/API571_대조결과.md]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                "API571_KB", "src"))

from ncr_parse import parse, parse_opcond
import dm_screener as dm
from taxonomy import (EQUIPMENT_ALIAS, FLUID_ALIAS, MATERIAL_ALIAS)

KB = dm.load_kb()
KB_BY_ID = {e["id"]: e for e in KB}

# ── NCR 원인 문장 → API 571 손상기구 매핑 ────────────────────────────
# 순서가 중요하다. 구체적인 기구를 먼저 보고, 범위 밖 분류는 뒤에 둔다.
CAUSE_MAP: list[tuple[str, str, str]] = [
    # 환경 조장 균열 (CUI 조건과 겹치므로 먼저)
    (r"(chloride|염화물|염소).{0,20}(scc|균열|crack)|external\s*scc|"
     r"(scc|균열).{0,20}(chloride|염화물)", "4.5.1", "염화물 SCC"),
    (r"(caustic|가성).{0,16}(균열|scc|취화|embrittle)", "4.5.3", "가성 SCC"),
    (r"(wet\s*h2s|습성\s*h2s|블리스터|blister|\bhic\b|\bsohic\b|수소유기)",
     "5.1.2.3", "습성 H2S 손상"),
    (r"(폴리티온|polythionic|pascc)", "5.1.2.1", "폴리티온산 SCC"),
    (r"(amine|아민).{0,16}(균열|scc)", "5.1.2.2", "아민 SCC"),
    (r"(carbonate|탄산염).{0,16}(균열|scc|acscc)", "5.1.2.5", "탄산염 SCC"),

    # 고온 손상
    (r"(침탄|carburi)", "4.4.3", "침탄"),
    (r"(고온\s*산화|산화\s*부식|oxidation)", "4.4.1", "고온 산화"),
    (r"(metal\s*dusting|메탈\s*더스팅)", "4.4.5", "메탈 더스팅"),
    (r"(고온\s*황|sulfidation|황화\s*부식)", "4.4.2", "황화 부식"),
    (r"(htha|고온\s*수소|nelson)", "5.1.3.1", "고온 수소침식(HTHA)"),
    (r"(creep|크리프)|(bulging|bowing|처짐|sagging).{0,30}(고온|장기|열)|"
     r"(고온|장기).{0,30}(bulging|bowing|처짐|sagging)", "4.2.8", "크리프/응력파단"),
    (r"(화염\s*충돌|flame\s*impingement|국부\s*과열|단기\s*과열)", "4.2.10", "단기 과열"),
    (r"(내화물|캐스타블|castable|내화\s*벽돌|i\.?f\.?b|refractory|몰타르|"
     r"c\.?f\.?b|앵커|anchor)", "4.2.18", "내화물 열화"),

    # 침식·캐비테이션·진동
    (r"(cavitation|캐비테이션|공동\s*현상)", "4.2.15", "캐비테이션"),
    (r"(flow\s*attack|steam\s*attack|erosion|ero\s*-?\s*corrosion|침식|이로전|"
     r"유속.{0,16}(감육|손상|마모))", "4.2.14", "침식/침식-부식"),
    (r"(진동|흔들림|맥동|vibration|지지력\s*부족|support.{0,10}(누락|부족)|"
     r"소켓.{0,10}(용접부).{0,10}(균열)|fretting)", "4.2.17", "진동 유발 피로"),
    (r"(열\s*응력|열\s*팽창|수축).{0,30}(균열|반복|사이클|피로)|"
     r"(열피로|thermal\s*fatigue)|(반복|사이클).{0,20}(열|온도).{0,20}(균열|피로)",
     "4.2.9", "열피로"),
    (r"(열\s*충격|thermal\s*shock|급냉|급열)", "4.2.13", "열충격"),
    (r"(기계적\s*피로|mechanical\s*fatigue|반복\s*하중|피로\s*균열)", "4.2.16", "기계적 피로"),

    # 감육
    (r"(cui|보온|보냉).{0,40}(수분|빗물|우수|유입|틈새|겹침|손상|노후|흡습|결로)|"
     r"(수분|빗물|우수|유입|틈새|겹침|흡습|결로).{0,40}(cui|보온|보냉)|"
     r"(외부|외면)\s*부식.{0,30}(보온|보냉|외장재|자켓)|"
     r"(보온|보냉|외장재).{0,30}(외부|외면)\s*부식", "4.3.3", "보온재 하부 부식(CUI)"),
    (r"(외부|외면)\s*부식.{0,40}(도장|해무|해풍|대기|염무|clamp|클램프|서포트|"
     r"support|shoe|u-?bolt|접촉|틈새|crevice)|"
     r"(도장|해무|해풍|대기\s*환경|틈새|crevice|clamp|클램프|서포트|support|shoe|"
     r"u-?bolt).{0,40}(외부|외면)?\s*부식",
     "4.3.2", "대기 부식"),
    (r"(갈바닉|galvanic|이종\s*금속.{0,10}부식)", "4.3.1", "갈바닉 부식"),
    (r"(미생물|\bmic\b|슬라임|slime|황산염환원)", "4.3.8", "미생물 부식(MIC)"),
    (r"(냉각수|cooling\s*water).{0,20}부식", "4.3.4", "냉각수 부식"),
    (r"(보일러수|급수|복수|condensate).{0,20}부식|산소\s*공식", "4.3.5", "보일러수/복수 부식"),
    (r"(co2|이산화탄소|탄산).{0,20}부식", "4.3.6", "CO2 부식"),
    (r"(이슬점|dew\s*point).{0,20}부식", "4.3.7", "이슬점 부식"),
    (r"(토양|매설|지중).{0,20}부식", "4.3.9", "토양 부식"),
    (r"(caustic|가성|alkaline|알칼리).{0,20}(부식|corrosion)", "4.3.10", "가성 부식"),
    (r"(탈아연|dezincif|탈합금|dealloy)", "4.3.11", "탈합금"),
    (r"(흑연화\s*부식|graphitic)", "4.3.12", "흑연화 부식"),
    (r"(나프텐|naphthenic|\bnac\b|\btan\b)", "5.1.1.7", "나프텐산 부식"),
    (r"(염산|\bhcl\b)", "5.1.1.4", "염산 부식"),
    (r"(nh4hs|바이설파이드|황화수소암모늄)", "5.1.1.2", "NH4HS 부식"),
    (r"(nh4cl|염화암모늄|암모늄염)", "5.1.1.3", "염화암모늄 부식"),
    (r"(불산|\bhf\b)", "5.1.1.6", "불산 부식"),
    (r"(황산|h2so4)", "5.1.1.11", "황산 부식"),
    (r"(사워\s*워터|sour\s*water)", "5.1.1.10", "사워워터 부식"),

    # 취화·파괴
    (r"(취성|brittle|천이\s*온도|무연성)", "4.2.7", "취성파괴"),
    (r"(템퍼\s*취화|temper\s*embrittle)", "4.2.3", "템퍼 취화"),
    (r"(시그마|sigma)", "4.2.6", "시그마상 취화"),
    (r"(885|475).{0,6}취화", "4.2.5", "885°F 취화"),
    (r"(이종\s*금속\s*용접|dissimilar|\bdmw\b)", "4.2.12", "이종금속 용접부 균열"),
    (r"(재열\s*균열|reheat\s*crack|응력\s*이완)", "4.2.19", "재열 균열"),

    # ── API 571 범위 밖 ──
    (r"(gasket|가스켓|packing|패킹|o-?ring|오링|글랜드|gland|seal\s*ring|"
     r"시트\s*손상|valve.{0,12}노후|노후.{0,12}(valve|밸브)|"
     r"(밸브|valve).{0,16}(내부|내측).{0,16}손상)", "OUT:부품열화",
     "밸브·가스켓 등 부품 열화"),
    (r"(용접\s*결함|잔존.{0,24}(결함|pinhole|핀홀)|제작\s*시.{0,24}결함|미시공|plugging|"
     r"weep\s*hole|시공\s*불량.{0,20}(용접|pad)|기공|blow\s*hole|"
     r"용입\s*불량|융합\s*불량|혼용\s*설치|오설치|방향.{0,10}혼용|"
     r"(체결|설치)\s*시.{0,20}(혼용|반대|잘못))", "OUT:제작시공결함", "제작·시공 결함"),
    (r"(동파|동결|결빙|freeze|freezing|융해)", "OUT:동파", "동파·동결"),
    (r"(perforated|mesh|흡음재|wire.{0,10}(유출|이탈)|헐거|풀림|이완|"
     r"볼트.{0,10}탈락|탈락.{0,10}볼트|체결\s*불량|이탈되면서|고정.{0,10}헐거)",
     "OUT:체결이탈", "체결·고정 이탈"),
    (r"(foundation|기초|concrete|콘크리트|그라우팅|grouting)",
     "OUT:구조물", "구조물·기초"),
    (r"(간섭|충격|외력|하중\s*초과|접촉.{0,12}회전|낙하|타격)",
     "OUT:외력간섭", "외력·간섭"),
    (r"(오조작|취급\s*부주의|운전\s*미스|인적)", "OUT:운전조작", "운전·취급"),
]

CAUSE_RULES = [(re.compile(p, re.I), dm_id, label) for p, dm_id, label in CAUSE_MAP]

OUT_LABELS = {
    "OUT:부품열화": "밸브·가스켓 등 부품 열화",
    "OUT:제작시공결함": "제작·시공 결함",
    "OUT:동파": "동파·동결",
    "OUT:체결이탈": "체결·고정 이탈",
    "OUT:구조물": "구조물·기초",
    "OUT:외력간섭": "외력·간섭",
    "OUT:운전조작": "운전·취급",
}


def _apply_rules(text: str) -> list[dict]:
    hits, seen = [], set()
    for pat, dm_id, label in CAUSE_RULES:
        m = pat.search(text)
        if m and dm_id not in seen:
            seen.add(dm_id)
            hits.append({"id": dm_id, "label": label,
                         "matched": re.sub(r"\s+", " ", m.group(0))[:60]})
    return hits


def map_cause(cause: str, context: str = "") -> list[dict]:
    """NCR이 지목한 손상기구(또는 범위 밖 분류)를 뽑는다.

    원인 문장만 보면 안 된다. 다건형 문서는 '무엇이 손상됐는지'를 항목 제목이,
    '왜 그렇게 됐는지'를 원인 문장이 나눠 담기 때문이다.
    예) 제목 "Lower Conv. 내화물 손상" + 원인 "열팽창/수축 시 Gap 발생으로 탈락"
        → 원인 문장만 보면 진동·열피로로 읽히지만 실제 지목 대상은 내화물 열화다.
    그래서 원인에서 뽑은 것과 문맥(제목·문제점)에서 뽑은 것을 합치고,
    어느 쪽에서 나왔는지 `source` 로 남긴다.
    """
    hits = _apply_rules(cause)
    for h in hits:
        h["source"] = "원인"

    if context:
        seen = {h["id"] for h in hits}
        for h in _apply_rules(context):
            if h["id"] not in seen:
                h["source"] = "문맥(제목·문제점)"
                hits.append(h)
    return hits


def detect(text: str, alias: dict) -> list[str]:
    low = re.sub(r"\s+", " ", (text or "")).lower()
    return [code for code, words in alias.items()
            if any(w.lower() in low for w in words)]


def build_case(rec: dict, p: dict, problem: str, title_hint: str) -> dict:
    dd = p["design_data"]
    oc = parse_opcond(dd.get("운전조건", ""))

    # 재질은 문서 전체 Design Data + 항목 문맥을 함께 본다.
    # 가열로 NCR 하나가 코일·내화물·서포트를 모두 다루므로, 문서 재질만 쓰면
    # 내화물 항목을 '재질 불일치'로 잘못 배제한다.
    mats = detect(dd.get("재질", ""), MATERIAL_ALIAS)
    for code in detect(title_hint + " " + problem[:300], MATERIAL_ALIAS):
        if code not in mats:
            mats.append(code)

    fluids = detect(oc["fluid"] or dd.get("운전조건", ""), FLUID_ALIAS)
    eq_src = " ".join([p["header"].get("no", ""), p["header"].get("title", ""),
                       title_hint, problem[:400]])
    eqs = detect(eq_src, EQUIPMENT_ALIAS)
    return {
        "tag": p["header"].get("no", ""),
        "text": problem,
        "materials": mats, "fluids": fluids, "equipment": eqs,
        "temp_c": oc["temp_c"],
    }


def classify(cause_hits: list[dict], res: dict) -> tuple[str, str, dict]:
    """대조 결과 등급을 정한다.

    '엔진 상위에 없다'와 '엔진이 물리적으로 배제했다'는 성격이 전혀 다르므로
    전체 순위와 제외 사유까지 보고 구분한다.
    """
    if not cause_hits:
        return "대조불가", "원인 문장을 손상기구로 매핑하지 못했습니다", {}

    if all(h["id"].startswith("OUT:") for h in cause_hits):
        return "범위밖", "NCR 원인이 API 571 손상기구에 해당하지 않습니다", {}

    api_ids = [h["id"] for h in cause_hits if not h["id"].startswith("OUT:")]
    ranked = [c["id"] for c in res["candidates"]]
    excluded = {e["id"]: e["reason"] for e in res["excluded"]}

    # NCR이 지목한 기구 중 가장 좋은 순위를 찾는다
    best = None
    for dm_id in api_ids:
        if dm_id in ranked:
            r = ranked.index(dm_id) + 1
            if best is None or r < best[1]:
                best = (dm_id, r, res["candidates"][r - 1]["score"])

    if best:
        dm_id, rank, score = best
        info = {"ncr_dm_rank": rank, "ncr_dm_score": score, "ncr_dm_id": dm_id}
        if rank == 1:
            return "일치", "엔진 1순위와 동일", info
        if rank <= 3:
            return "상위권", f"엔진 {rank}순위 ({score}점)", info
        return "하위권", f"엔진 {rank}순위 ({score}점) — 관찰 서술이 이 기구를 좁히지 못함", info

    # 순위에 없다 = 게이트로 제외되었거나 점수 0
    gated = [(i, excluded[i]) for i in api_ids if i in excluded]
    if gated:
        return ("엔진제외",
                "엔진이 재질·온도 조건으로 배제: " + gated[0][1],
                {"ncr_dm_id": gated[0][0], "excluded_reason": gated[0][1]})
    return "엔진미채택", "엔진 점수가 0 — 관찰 서술에 이 기구의 특징이 없음", {}


def run(recs: list[dict], top: int = 5) -> list[dict]:
    rows = []
    for rec in recs:
        if "error" in rec:
            continue
        p = parse(rec.get("paragraphs", []), rec.get("tables"))
        if p.get("form") == "PM":
            continue

        units = []
        if p["multi"]:
            for it in p["items"]:
                units.append((f"[문제점{it['no']}] {it['title'][:44]}",
                              " ".join(it["sections"].get("문제점") or []),
                              " ".join(it["sections"].get("추정원인") or [])))
        else:
            units.append(("", " ".join(p["sections"].get("문제점") or []),
                          " ".join(p["sections"].get("추정원인") or [])))

        for label, problem, cause in units:
            problem = re.sub(r"\s+", " ", problem).strip(" □■○●")
            cause = re.sub(r"\s+", " ", cause).strip(" □■○●")
            if not problem:
                continue

            case = build_case(rec, p, problem, label)
            # 전체 순위와 제외 사유가 필요하므로 후보를 자르지 않는다
            res = dm.screen(case, kb=KB, top=len(KB))
            cands = res["candidates"]

            if not cause:
                verdict, why, info = "원인미기재", "NCR에 추정원인이 없습니다", {}
                hits = []
            else:
                hits = map_cause(cause, label + " " + problem[:220])
                verdict, why, info = classify(hits, res)

            rows.append({
                "folder": rec["folder"], "name": rec["name"], "item": label,
                "problem": problem[:420], "cause": cause[:300],
                "inputs": {
                    "materials": case["materials"], "fluids": case["fluids"],
                    "equipment": case["equipment"], "temp_c": case["temp_c"],
                },
                "ncr_dm": hits,
                "primary_dm": next((h["id"] for h in hits), None),
                "engine": [{"id": c["id"], "title_ko": c["title_ko"],
                            "score": c["score"], "confidence": c["confidence"]}
                           for c in cands[:top]],
                "n_scored": len(cands),
                "verdict": verdict, "why": why, **info,
            })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--out")
    ap.add_argument("--top", type=int, default=5)
    args = ap.parse_args()

    recs = [json.loads(l) for l in open(args.jsonl, encoding="utf-8")]
    rows = run(recs, args.top)

    vc = Counter(r["verdict"] for r in rows)
    out = {"n_units": len(rows), "verdicts": dict(vc), "rows": rows}
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("저장:", args.out)

    order = ["일치", "상위권", "하위권", "엔진제외", "엔진미채택",
             "범위밖", "대조불가", "원인미기재"]
    print(f"\n대조 단위 {len(rows)}건 (문서 + 다건형 항목)")
    for k in order:
        if vc.get(k):
            print(f"  {vc[k]:5d}  {k}")

    print("\n=== NCR 원인이 지목한 손상기구 (1차 매핑 기준) ===")
    cd = Counter()
    for r in rows:
        if r["primary_dm"]:
            lab = next(h["label"] for h in r["ncr_dm"] if h["id"] == r["primary_dm"])
            cd[(r["primary_dm"], lab)] += 1
    for (i, lab), n in cd.most_common(28):
        print(f"  {n:5d}  {i:<16} {lab}")

    print("\n=== 엔진제외 (재질·온도 조건으로 성립 불가 — 재검토 필요) ===")
    for r in rows:
        if r["verdict"] != "엔진제외":
            continue
        print(f'\n{r["folder"]:>9} | {r["name"][:64]}')
        if r["item"]:
            print(f'           {r["item"][:70]}')
        print(f'  NCR 원인 : {r.get("ncr_dm_id")} — {r["cause"][:110]}')
        print(f'  제외 사유: {r.get("excluded_reason","")}')
        print(f'  입력     : 재질{r["inputs"]["materials"]} 유체{r["inputs"]["fluids"]} '
              f'온도{r["inputs"]["temp_c"]}')

    print("\n=== 엔진미채택 표본 (관찰 서술에 해당 기구 특징이 없음) ===")
    n = 0
    for r in rows:
        if r["verdict"] != "엔진미채택":
            continue
        n += 1
        if n > 8:
            break
        eng = ", ".join(f'{c["id"]}({c["score"]})' for c in r["engine"][:3])
        print(f'\n{r["folder"]:>9} | {r["name"][:60]}')
        print(f'  NCR 원인 : {", ".join(h["id"]+" "+h["label"] for h in r["ncr_dm"])}')
        print(f'  엔진 1~3 : {eng}')
        print(f'  문제점   : {r["problem"][:150]}')


if __name__ == "__main__":
    main()
