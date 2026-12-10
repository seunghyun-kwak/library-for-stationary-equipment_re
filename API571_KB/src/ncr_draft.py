# -*- coding: utf-8 -*-
"""검사결과 → NCR 초안 생성.

손상기구 판정(dm_screener) + 코드 매칭(codes) 을 엮어
사내 NCR 양식의 [문제점] · [원인] · [대책] · [조치결과] 문안을 만든다.

설계 원칙
  1. **관찰과 추정을 섞지 않는다.** [문제점]에는 검사에서 확인된 사실만 쓰고,
     추정은 [원인]에 신뢰도와 함께 적는다.
  2. **근거 없는 문장을 만들지 않는다.** 입력에 없는 수치·날짜는 `( )` 공란으로 남겨
     작성자가 채우게 한다. 지어내는 것보다 비워 두는 편이 안전하다.
  3. 조치 시급도는 규칙으로 판정하고 근거를 함께 출력한다.
"""
import datetime
import os
import re
import sys

import codes as C
import dm_screener as dm
import taxonomy as tx

# ── 시급도 ──────────────────────────────────────────────────────────────
URGENCY = {
    "긴급":   "즉시 조치 — 운전 중 위험. 운전부서 통보 및 조치계획 즉시 수립",
    "높음":   "차기 정지 전 조치 — 조치 전까지 감시 강화",
    "보통":   "차기 정기보수 시 조치",
    "낮음":   "경과 관찰 — 차기 정기검사 시 재확인",
}

_LEAK_PAT = re.compile(r"누출|누설|leak|관통|핀홀|pin\s?hole|파열|rupture")
_CRACK_MORPH = {"CRACK", "CRACK_BRANCH", "CRACK_IG", "CRACK_TG", "CRACK_WELD", "RUPTURE"}


def _num(v):
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(?:\.\d+)?", str(v))
    return float(m.group()) if m else None


def assess_thickness(inp):
    """두께 데이터가 있으면 부식률·잔여수명을 계산한다 (API 510 §7 / 570 §7).

    필요 입력: t_now(현재두께), t_min(최소요구두께), 그리고
               t_prev + years(이전두께와 경과년수) 또는 t_nom + age(공칭두께와 사용년수)
    """
    t_now = _num(inp.get("t_now"))
    t_min = _num(inp.get("t_min"))
    t_prev = _num(inp.get("t_prev"))
    t_nom = _num(inp.get("t_nom"))
    years = _num(inp.get("years"))
    age = _num(inp.get("age"))

    out = {"t_now": t_now, "t_min": t_min, "t_nom": t_nom,
           "cr": None, "rl": None, "basis": None, "below_min": None, "next_interval": None}
    if t_now is None:
        return out
    if t_min is not None:
        out["below_min"] = t_now <= t_min

    # 부식률 (mm/y)
    if t_prev is not None and years and years > 0:
        out["cr"] = (t_prev - t_now) / years
        out["basis"] = "단기(전회 %.1fmm → 금회 %.1fmm, %.0f년)" % (t_prev, t_now, years)
    elif t_nom is not None and age and age > 0:
        out["cr"] = (t_nom - t_now) / age
        out["basis"] = "장기(공칭 %.1fmm → 금회 %.1fmm, %.0f년)" % (t_nom, t_now, age)

    if out["cr"] is not None and t_min is not None:
        if out["cr"] <= 0:
            out["rl"] = None            # 감육 없음 — 잔여수명 산정 무의미
        elif t_now <= t_min:
            out["rl"] = 0.0
        else:
            out["rl"] = (t_now - t_min) / out["cr"]
            # API 510 §6 / 570 §6 — 잔여수명의 1/2, 최대 10년
            out["next_interval"] = min(out["rl"] / 2.0, 10.0)
    return out


def decide_urgency(inp, morph_codes, thick, top_dm):
    """조치 시급도 판정 — 근거를 함께 돌려준다."""
    text = " ".join(str(inp.get(k, "") or "") for k in
                    ("finding", "text", "remark")) or ""
    reasons = []

    if _LEAK_PAT.search(text):
        return "긴급", ["누출 · 파열 · 관통이 확인됨"]
    if thick.get("below_min"):
        return "긴급", ["측정두께가 최소요구두께 이하 (t현재 %.1f ≤ t최소 %.1f mm)"
                        % (thick["t_now"], thick["t_min"])]

    if set(morph_codes) & _CRACK_MORPH:
        reasons.append("균열성 손상이 확인됨 — 진전 시 급격한 파손 위험")
        return "높음", reasons

    rl = thick.get("rl")
    if rl is not None:
        if rl < 2:
            reasons.append("잔여수명 %.1f년 — 2년 미만" % rl)
            return "높음", reasons
        if rl < 5:
            reasons.append("잔여수명 %.1f년" % rl)
            return "보통", reasons
        reasons.append("잔여수명 %.1f년으로 여유 있음" % rl)
        return "낮음", reasons

    if top_dm and top_dm.get("score", 0) >= 60:
        reasons.append("손상기구가 명확히 식별됨 (%s)" % top_dm.get("title_ko", ""))
        return "보통", reasons
    reasons.append("정량 데이터 부족 — 두께·부식률 확인 후 재판정 필요")
    return "보통", reasons


def _fmt_list(items, bullet="  - "):
    return "\n".join(bullet + i for i in items if i)


def _first_sentence(text, limit=70):
    """첫 문장만 뽑는다. 'CUI(4.3.3)' 처럼 숫자 사이의 마침표에서 자르지 않는다."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    m = re.search(r"(?<!\d)\.(?!\d)(\s|$)", s)
    if m:
        s = s[:m.start()]
    if len(s) > limit:
        cut = s.rfind(" ", 0, limit)
        s = s[:cut if cut > 20 else limit].rstrip() + "…"
    return s


def _load_weld_repair():
    """NCR_Audit/src/weld_repair.py (표준·HTC Spec 조항 근거) — 같은 저장소 배치(앱은 core/ 아래)에서 찾는다.
    없으면 용접 보수 항목만 빠지고 초안은 그대로 만든다."""
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "NCR_Audit", "src")
    if os.path.isfile(os.path.join(src, "weld_repair.py")) and src not in sys.path:
        sys.path.append(src)      # 뒤에 붙여 이 폴더의 같은 이름 모듈을 가리지 않는다
    try:
        import weld_repair
        return weld_repair
    except Exception:  # noqa: BLE001
        return None


WR = _load_weld_repair()


def _weld_notes(inp, text, eq_codes):
    if WR is None:
        return []
    c = {"title": "", "findings": text, "fluid": str(inp.get("service") or "")}
    pipe = any(e.startswith("PIPING") for e in eq_codes)
    return WR.weld_repair_notes(c, "PIPE" if pipe else (eq_codes[0] if eq_codes else ""))


def build(inp, kb=None, top=3):
    """검사결과 1건 → NCR 초안.

    inp 키(모두 선택): tag, equipment, material, temperature, service,
        finding, location, nde, date, inspector,
        t_now, t_min, t_prev, t_nom, years, age
    """
    kb = kb or dm.load_kb()

    text = " ".join(str(inp.get(k, "") or "") for k in
                    ("equipment", "material", "service", "location", "nde",
                     "finding", "remark"))
    case = {
        "tag": inp.get("tag", ""), "text": text,
        "equipment": [], "materials": [], "fluids": [],
        "temp_c": _num(inp.get("temperature")),
        "pressure": inp.get("pressure") or None, "year": None, "photos": [],
    }
    res = dm.screen(case, kb=kb, top=top)
    cands = res.get("candidates", [])
    top_dm = cands[0] if cands else None
    parsed = res.get("parsed", {}) or {}
    norm = res.get("case", {}) or {}

    morph_codes = [m.get("code") for m in parsed.get("morphology", []) if m.get("code")]
    eq_codes = norm.get("equipment", []) or []
    dm_ids = [c["id"] for c in cands]

    thick = assess_thickness(inp)
    urgency, urgency_why = decide_urgency(inp, morph_codes, thick, top_dm)

    gov = C.governing_code(eq_codes)
    ffs = C.ffs_part(morph_codes)
    matched = C.match(equipment=eq_codes, morphology=morph_codes,
                      dm_ids=dm_ids, text=text, limit=8)
    cited = [m["code"] for m in matched]
    if gov and gov not in cited:
        cited.insert(0, gov)

    date = inp.get("date") or datetime.date.today().strftime("%Y-%m-%d")
    tag = inp.get("tag") or "( 설비번호 )"
    eq_ko = ", ".join(tx.EQUIPMENT.get(e, e) for e in eq_codes[:1]) or (inp.get("equipment") or "")
    mat_ko = ", ".join(tx.MATERIAL.get(m, m) for m in (norm.get("materials") or [])) \
        or (inp.get("material") or "")
    flu_ko = ", ".join(tx.FLUID.get(f, f) for f in (norm.get("fluids") or [])) \
        or (inp.get("service") or "")
    morph_ko = ", ".join(tx.MORPHOLOGY.get(m, m) for m in morph_codes)

    # ── 제목 ────────────────────────────────────────────────────────
    # 여러 형태가 잡히면 가장 구체적·심각한 쪽을 제목에 쓴다
    _TITLE_ORDER = ["RUPTURE", "LEAK", "CRACK_WELD", "CRACK_IG", "CRACK_TG",
                    "CRACK_BRANCH", "CRACK", "BLISTER", "BULGE", "DEFORM",
                    "GROOVING", "PITTING", "EROSION_PATTERN", "LOCAL_THIN",
                    "GENERAL_THIN", "DEALLOY", "SCALE", "SPALLING"]
    head_morph = next((m for m in _TITLE_ORDER if m in morph_codes),
                      morph_codes[0] if morph_codes else None)
    part = inp.get("location") or ""
    title = "%s %s%s 문제점" % (tag, (part + " ") if part else "",
                                tx.MORPHOLOGY.get(head_morph, "손상") if head_morph else "손상")

    # ── [문제점] — 확인된 사실만 ─────────────────────────────────────
    p = ["[문제점]"]
    p.append("1. 검사 개요")
    p.append("  - 검사일 : %s" % date)
    p.append("  - 설비 : %s%s" % (tag, (" (%s)" % eq_ko) if eq_ko else ""))
    if mat_ko:
        p.append("  - 재질 : %s" % mat_ko)
    cond = []
    if case["temp_c"] is not None:
        cond.append("운전온도 %.0f℃" % case["temp_c"])
    if inp.get("pressure"):
        cond.append("운전압력 %s" % inp["pressure"])
    if flu_ko:
        cond.append("유체 %s" % flu_ko)
    p.append("  - 운전조건 : %s" % (", ".join(cond) if cond else "( 확인 필요 )"))
    if inp.get("nde"):
        p.append("  - 검사방법 : %s" % inp["nde"])

    p.append("2. 확인된 사항")
    if inp.get("finding"):
        p.append("  - %s" % re.sub(r"\s+", " ", str(inp["finding"])).strip())
    if part:
        p.append("  - 발생 위치 : %s" % part)
    if morph_ko:
        p.append("  - 손상 형태 : %s" % morph_ko)

    if thick["t_now"] is not None:
        p.append("3. 두께 측정 결과")
        line = "  - 측정두께 %.1f mm" % thick["t_now"]
        if thick["t_nom"] is not None:
            line += " (공칭 %.1f mm)" % thick["t_nom"]
        if thick["t_min"] is not None:
            line += " / 최소요구두께 %.1f mm" % thick["t_min"]
        p.append(line)
        if thick["cr"] is not None:
            p.append("  - 부식률 %.3f mm/y  %s" % (thick["cr"], thick["basis"]))
        if thick["rl"] is not None:
            p.append("  - 잔여수명 %.1f 년 (API 510/570 §7 기준)" % thick["rl"])
        if thick["below_min"]:
            p.append("  - ※ 측정두께가 최소요구두께 이하 — 계속 사용 가부 판정 필요")
    else:
        p.append("3. 두께 측정 결과 : ( 측정두께 / 최소요구두께 / 부식률 기입 )")

    # ── [원인] — 추정, 신뢰도 명시 ───────────────────────────────────
    c = ["[원인]"]
    if top_dm:
        c.append("1. 추정 손상기구 : %s (API RP 571 %s) — 판정 신뢰도 %s"
                 % (top_dm["title_ko"], top_dm["id"], top_dm.get("confidence", "")))
        if top_dm.get("summary_ko"):
            c.append("  - %s" % top_dm["summary_ko"])
        ev = [e for e in (top_dm.get("evidence") or [])][:5]
        if ev:
            c.append("2. 판정 근거")
            c.append(_fmt_list([re.sub(r"^\[[^\]]+\]\s*", "", e) for e in ev]))
        if len(cands) > 1:
            c.append("3. 감별이 필요한 후보")
            c.append(_fmt_list(["%s (%s) — %.0f점"
                                % (x["title_ko"], x["id"], x["score"]) for x in cands[1:3]]))
        diffs = [d.get("label") for d in res.get("differentials", []) if d.get("label")]
        if diffs:
            c.append("  ※ 아래 조합은 형태가 유사하므로 반드시 감별할 것 : %s"
                     % " / ".join(diffs))
    else:
        c.append("1. 추정 손상기구 : ( 판정 불가 — 재질 · 운전조건 · 손상형태 정보 보완 필요 )")

    nd = (res.get("next_checks") or {}).get("data", [])
    nn = (res.get("next_checks") or {}).get("nde", [])
    if nd or nn:
        c.append("4. 원인 확정을 위해 추가로 필요한 확인")
        c.append(_fmt_list(list(nd)[:3] + list(nn)[:3]))

    # ── [대책] ───────────────────────────────────────────────────────
    a = ["[대책]"]
    a.append("1. 조치 시급도 : %s — %s" % (urgency, URGENCY[urgency]))
    a.append(_fmt_list(urgency_why))

    a.append("2. 계속 사용 가부 판정")
    if ffs:
        a.append("  - API 579-1/ASME FFS-1 %s(%s) 로 적합성 평가 수행"
                 % (ffs[0], ffs[1]))
    else:
        a.append("  - API 579-1/ASME FFS-1 로 적합성 평가 수행 (손상 형태 확인 후 Part 결정)")
    if thick["next_interval"] is not None:
        a.append("  - 차기 검사주기 : %.1f 년 이내 (잔여수명 %.1f년의 1/2, 최대 10년 — %s §6)"
                 % (thick["next_interval"], thick["rl"],
                    gov["id"] if gov else "API 510/570"))
    else:
        a.append("  - 차기 검사주기 : 부식률 확정 후 잔여수명의 1/2 로 재산정 (%s §6)"
                 % (gov["id"] if gov else "API 510/570"))

    a.append("3. 수리 방안")
    if urgency == "긴급":
        a.append("  - 임시조치 : ASME PCC-2 Art. 2.6 전둘레 보강 슬리브(누설부는 Type B) "
                 "또는 Art. 4.1 복합재 수리 검토")
        a.append("  - 영구조치 : ASME PCC-2 Art. 2.1 삽입판 용접 또는 해당부 교체")
    else:
        a.append("  - ASME PCC-2 에 따른 수리 공법 선정 "
                 "(감육부 육성 Art. 2.11·외면 덧살 Art. 2.2 / 삽입판 Art. 2.1 / "
                 "균열 제거 Art. 3.4 / 교체)")
    a.append("  - 수리 용접 시 ASME Sec. IX 자격 절차서 적용, 수리 후 %s 로 확인"
             % (re.sub(r"\s+", " ", str(inp.get("nde") or "")).strip() or "적정 비파괴검사"))
    wr = _weld_notes(inp, text, eq_codes)
    if wr:
        a.append("  - 용접 보수 시 확인 항목 (공법 확정은 작성자)")
        for x in wr:
            a.append("    · %s — %s %s" % (x["item"], x["cite"]["doc"], x["cite"]["clause"]))

    a.append("4. 재발 방지")
    prev = []
    if top_dm:
        for kp in (top_dm.get("key_points") or [])[:3]:
            prev.append(str(kp))
    for m in matched[:4]:
        cc = m["code"]
        if cc["kind"] in ("material", "assessment", "rbi") and cc["id"] != "API-579":
            prev.append("%s %s — %s" % (cc["id"], cc["name_ko"], _first_sentence(cc["ncr_use"])))
    if not prev:
        prev.append("( 손상기구 확정 후 재질 · 운전조건 · 검사주기 관점에서 기입 )")
    a.append(_fmt_list(prev[:5]))
    a.append("  - 재질 변경 또는 운전조건 변경을 시행할 경우 PSM 변경관리(MOC) 절차 준수")

    a.append("5. 적용 근거 코드")
    a.append(_fmt_list(["%s — %s" % (C.summary_line(x), _first_sentence(x["ncr_use"]))
                        for x in cited[:5]]))

    r = ["[조치결과]", "  - 조치일 : ( 기입 )", "  - 조치 내용 : ( 기입 )",
         "  - 확인 검사 결과 : ( 기입 )", "  - 확인자 : ( 기입 )"]

    return {
        "title": title,
        "tag": tag,
        "date": date,
        "urgency": urgency,
        "urgency_why": urgency_why,
        "dm": ({"id": top_dm["id"], "title_ko": top_dm["title_ko"],
                "score": round(top_dm["score"], 1),
                "confidence": top_dm.get("confidence", "")} if top_dm else None),
        "candidates": [{"id": x["id"], "title_ko": x["title_ko"],
                        "score": round(x["score"], 1)} for x in cands],
        "thickness": thick,
        "ffs_part": ffs,
        "codes": [{"id": x["id"], "name_ko": x["name_ko"], "kind": x["kind"],
                   "kind_ko": C.KIND_KO[x["kind"]], "edition": x["edition"]}
                  for x in cited[:8]],
        "sections": {
            "문제점": "\n".join(p),
            "원인": "\n".join(c),
            "대책": "\n".join(a),
            "조치결과": "\n".join(r),
        },
        "text": "\n\n".join(["■ 제목 : " + title, "\n".join(p), "\n".join(c),
                             "\n".join(a), "\n".join(r)]),
    }


def render(draft):
    """콘솔 출력용"""
    L = ["=" * 74,
         "NCR 초안 — %s" % draft["title"],
         "시급도: %s | 손상기구: %s" % (
             draft["urgency"],
             ("%s (%s, %s)" % (draft["dm"]["title_ko"], draft["dm"]["id"],
                               draft["dm"]["confidence"])) if draft["dm"] else "판정 불가"),
         "=" * 74, ""]
    L.append(draft["text"])
    L.append("")
    L.append("※ 본 문안은 초안입니다. 검사원이 사실관계와 조항 번호(보유 판 기준)를 "
             "확인한 뒤 확정하십시오.")
    return "\n".join(L)
