# -*- coding: utf-8 -*-
"""코드 지식베이스 조회 · 매칭.

검사결과(설비 / 손상형태 / 판정된 손상기구 / 상황 키워드)를 받아
NCR 에 인용할 코드를 골라 준다.
"""
import re

import taxonomy as tx
from codes_meta import CODES

BY_ID = {c["id"]: c for c in CODES}

KIND_KO = {
    "inspection": "검사 코드",
    "assessment": "평가 · 진단",
    "repair":     "수리 · 용접",
    "material":   "재질 · 부식방지",
    "nde":        "비파괴검사",
    "design":     "설계 (최소두께 근거)",
    "rbi":        "위험기반검사",
    "law":        "국내 법규",
}

# 손상 형태 → API 579 평가 Part
FFS_PART = {
    "GENERAL_THIN":   ("Part 4", "전면 감육"),
    "LOCAL_THIN":     ("Part 5", "국부 감육"),
    "PITTING":        ("Part 6", "공식"),
    "GROOVING":       ("Part 5", "국부 감육"),
    "EROSION_PATTERN": ("Part 5", "국부 감육"),
    "BLISTER":        ("Part 7", "블리스터 · HIC/SOHIC"),
    "CRACK":          ("Part 9", "균열형 결함"),
    "CRACK_BRANCH":   ("Part 9", "균열형 결함"),
    "CRACK_IG":       ("Part 9", "균열형 결함"),
    "CRACK_TG":       ("Part 9", "균열형 결함"),
    "CRACK_WELD":     ("Part 9", "균열형 결함"),
    "BULGE":          ("Part 8", "변형"),
    "DEFORM":         ("Part 8", "변형"),
    "EMBRITTLE":      ("Part 3", "취성파괴"),
    "RUPTURE":        ("Part 9", "균열형 결함"),
}

# 설비 → 지배 검사 코드 (NCR 의 1순위 근거)
GOVERNING = {
    "VESSEL": "API-510", "DRUM": "API-510", "TOWER": "API-510",
    "REACTOR": "API-510", "EXCHANGER": "API-510", "CONDENSER": "API-510",
    "SPHERE": "API-510", "AIRCOOLER": "API-510",
    "PIPING": "API-570", "PIPING_UG": "API-570", "INSTRUMENT": "API-570",
    "VALVE": "API-570",
    "TANK": "API-653",
    "HEATER": "API-RP-573", "BOILER": "API-RP-573", "STACK": "API-RP-573",
}


def get(code_id):
    return BY_ID.get(code_id)


def all_codes():
    return CODES


def by_kind():
    out = {}
    for c in CODES:
        out.setdefault(c["kind"], []).append(c)
    return out


def governing_code(equipment_codes):
    """설비 유형에서 지배 검사 코드를 고른다."""
    for eq in equipment_codes or []:
        if eq in GOVERNING:
            return BY_ID.get(GOVERNING[eq])
    return None


def ffs_part(morphology_codes):
    """손상 형태에서 API 579 평가 Part 를 고른다. 심각한 쪽(균열)을 우선."""
    order = ["CRACK", "CRACK_WELD", "CRACK_IG", "CRACK_TG", "CRACK_BRANCH",
             "RUPTURE", "BLISTER", "BULGE", "DEFORM", "EMBRITTLE",
             "PITTING", "LOCAL_THIN", "GROOVING", "EROSION_PATTERN", "GENERAL_THIN"]
    for m in order:
        if m in (morphology_codes or []) and m in FFS_PART:
            return FFS_PART[m]
    return None


def match(equipment=None, morphology=None, dm_ids=None, text="", limit=8):
    """상황에 맞는 코드를 점수순으로 고른다.

    equipment / morphology 는 taxonomy 코드 리스트, dm_ids 는 API 571 손상기구 id.
    """
    equipment = set(equipment or [])
    morphology = set(morphology or [])
    dm_ids = set(dm_ids or [])
    t = (text or "").lower()

    scored = []
    for c in CODES:
        # 전제 조건이 있는 코드는 근거가 확인될 때만 인용한다.
        # (예: 냉각수 내면 균열에 CUI 도장 대책이 딸려 나오는 것을 막는다)
        req = c.get("require_kw")
        if req and not any(k.lower() in t for k in req):
            continue

        score, why = 0, []

        if c["applies_to"]:
            hit = equipment & set(c["applies_to"])
            if hit:
                score += 30
                why.append("설비 적용: " + ", ".join(tx.EQUIPMENT.get(e, e) for e in hit))
            elif equipment:
                # 설비 유형이 확인됐는데 적용 대상이 아니면 그 코드는 해당 없음
                # (열교환기 NCR 에 저장탱크 코드가 딸려 나오는 것을 막는다)
                continue
        else:
            score += 8                      # 설비 무관 코드는 기본점만

        if c["morphology"] and morphology & set(c["morphology"]):
            score += 25
            hit = morphology & set(c["morphology"])
            why.append("손상 형태: " + ", ".join(tx.MORPHOLOGY.get(m, m) for m in hit))

        if c["related_dm"] and dm_ids & set(c["related_dm"]):
            score += 35
            why.append("손상기구 연계: " + ", ".join(sorted(dm_ids & set(c["related_dm"]))))

        hits = [k for k in c["triggers"] if k.lower() in t]
        if hits:
            score += min(20, 7 * len(hits))
            why.append("키워드: " + ", ".join(hits[:4]))

        if score > 0:
            scored.append({"code": c, "score": score, "why": why})

    scored.sort(key=lambda r: (-r["score"], r["code"]["id"]))
    return scored[:limit]


def summary_line(c):
    ed = (" · " + c["edition"]) if c.get("edition") and c["edition"] != "—" else ""
    return "%s %s (%s%s)" % (c["id"], c["name_ko"], c["issuer"], ed)


def validate():
    """KB 무결성 — taxonomy 코드와 손상기구 id 가 실재하는지."""
    problems = []
    seen = set()
    try:
        import dm_screener as dm
        dm_ids = {e["id"] for e in dm.load_kb()}
    except Exception:
        dm_ids = None

    for c in CODES:
        if c["id"] in seen:
            problems.append("중복 id: %s" % c["id"])
        seen.add(c["id"])
        for e in c["applies_to"]:
            if e not in tx.EQUIPMENT:
                problems.append("%s: 미정의 설비 코드 '%s'" % (c["id"], e))
        for m in c["morphology"]:
            if m not in tx.MORPHOLOGY:
                problems.append("%s: 미정의 손상형태 코드 '%s'" % (c["id"], m))
        if c["kind"] not in KIND_KO:
            problems.append("%s: 미정의 분류 '%s'" % (c["id"], c["kind"]))
        if dm_ids is not None:
            for d in c["related_dm"]:
                if d not in dm_ids:
                    problems.append("%s: 존재하지 않는 손상기구 '%s'" % (c["id"], d))
        for f in ("name_ko", "name_en", "issuer", "scope", "ncr_use"):
            if not c.get(f):
                problems.append("%s: 빈 필드 '%s'" % (c["id"], f))
    for eq, cid in GOVERNING.items():
        if eq not in tx.EQUIPMENT:
            problems.append("GOVERNING: 미정의 설비 '%s'" % eq)
        if cid not in BY_ID:
            problems.append("GOVERNING: 미정의 코드 '%s'" % cid)
    for m in FFS_PART:
        if m not in tx.MORPHOLOGY:
            problems.append("FFS_PART: 미정의 손상형태 '%s'" % m)
    return problems


def render_catalog():
    """사람이 읽는 코드 카탈로그 (Markdown)."""
    L = ["# 석유화학 검사팀 참조 코드 카탈로그", ""]
    L.append("API 571 손상기구 KB 와 짝을 이루는 코드·규격·법규 정리본입니다.")
    L.append("손상기구가 *무엇이 왜 손상되었나* 라면, 이 문서는 "
             "*그래서 무엇을 근거로 어떻게 조치하나* 에 해당합니다.")
    L.append("")
    L.append("> **판(edition) 주의** — 최신판 기준으로 정리했습니다. 사내 보유본이 "
             "구판일 수 있으므로 NCR 에 조항을 인용할 때는 보유 판의 조항 번호를 "
             "반드시 대조하십시오. 조항 번호는 판이 바뀌면 이동합니다.")
    L.append("")
    groups = by_kind()
    for kind in ("inspection", "assessment", "rbi", "repair", "nde",
                 "material", "design", "law"):
        if kind not in groups:
            continue
        L.append("## %s" % KIND_KO[kind])
        L.append("")
        for c in groups[kind]:
            L.append("### %s — %s" % (c["id"], c["name_ko"]))
            L.append("")
            L.append("- **정식명칭** : %s" % c["name_en"])
            L.append("- **발행** : %s / %s" % (c["issuer"], c["edition"]))
            L.append("- **적용범위** : %s" % c["scope"])
            if c["applies_to"]:
                L.append("- **대상설비** : %s"
                         % ", ".join(tx.EQUIPMENT.get(e, e) for e in c["applies_to"]))
            if c["morphology"]:
                L.append("- **다루는 손상형태** : %s"
                         % ", ".join(tx.MORPHOLOGY.get(m, m) for m in c["morphology"]))
            if c["clauses"]:
                L.append("- **대표 조항**")
                for cl in c["clauses"]:
                    L.append("    - `%s` **%s** — %s" % (cl["ref"], cl["topic"], cl["text"]))
            L.append("- **NCR 인용 방법** : %s" % c["ncr_use"])
            if c["related_dm"]:
                L.append("- **관련 손상기구** : %s" % ", ".join(c["related_dm"]))
            if c.get("url"):
                L.append("- 출처 : %s" % c["url"])
            L.append("")
    L.append("---")
    L.append("")
    L.append("## 손상 형태 → API 579 평가 Part")
    L.append("")
    L.append("| 손상 형태 | 평가 Part |")
    L.append("|---|---|")
    for m, (part, label) in sorted(FFS_PART.items(), key=lambda x: x[1][0]):
        L.append("| %s | %s (%s) |" % (tx.MORPHOLOGY.get(m, m), part, label))
    L.append("")
    L.append("## 설비 → 지배 검사 코드")
    L.append("")
    L.append("| 설비 | 지배 코드 |")
    L.append("|---|---|")
    for eq, cid in GOVERNING.items():
        L.append("| %s | %s %s |" % (tx.EQUIPMENT.get(eq, eq), cid, BY_ID[cid]["name_ko"]))
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    probs = validate()
    if probs:
        print("검증 문제 %d건" % len(probs))
        for p in probs:
            print("  -", p)
        sys.exit(1)
    print("코드 %d건, 검증 통과" % len(CODES))
