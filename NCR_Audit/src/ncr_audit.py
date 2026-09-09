# -*- coding: utf-8 -*-
"""NCR(보수작업 요청서) 작성 품질 감사.

추출된 NCR 문서(jsonl)를 양식 완결성 · 내용 품질 기준으로 점검하고
지적사항과 요약 통계를 낸다.

문서 계열별로 기준이 다르다.
  A 단일형 : 배관·설비 Leak/CUI형. [문제점]이 1건, Design Data 는 문단형.
             필수(중대) = 문제점 / 대책
             필수(보완) = Design Data, 그 안의 재질 Spec. · 운전조건(온도·압력·유체)
  B 다건형 : 가열로·구조물 개방검사형. [문제점N]이 반복되고 항목마다
             원인·대책·조치결과가 붙는다. Design Data 는 표형.
             필수 = Design Data + 항목마다 원인 · 대책

**필수 항목을 정할 때 기재율을 먼저 재야 한다.** 한때 Design Data 26% / 원인 23%
로 측정해 대부분을 HIGH 로 잡았는데, 그 낮은 수치가 절 인식 결함 탓이었다
(`[조치사항]` 오매핑, `[관련법규]`·`[격리여부]` 독립 절 미인식,
`[U1-DA2201G Design Data]` 처럼 태그가 붙은 절 제목). 고친 뒤 실측치는
Design Data 69.7% / 원인 63.4% / 격리 13.0% / 법규 15.1% 다.

지적 등급
  HIGH : 그대로 쓰면 안 되는 결함 (필수 절 누락, 조치결과 공란, 원인 미기재)
  MED  : 보완 필요 (Design Data 항목 누락, 원인이 현상 서술, 대책 불명확)
  LOW  : 관리상 개선 (기재 위치 오류, 파일명·본문 불일치, 캡션 미기재, 오타)
  INFO : 자동 확인 한계 (표로 작성되어 판정 보류) — 사람이 봐야 하는 항목

사용법
  python src/ncr_audit.py <추출.jsonl> [--out 결과.json] [--md 보고서.md]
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

from ncr_parse import doc_type, parse, parse_opcond
from ncr_taxonomy import classify_equip, classify_plant

# ── 계열별 필수 항목 ──────────────────────────────────────────────────
# 필수 절은 등급을 나눈다. 실측 기재율([개요] 22.5% / [Design Data] 69.7% /
# [원인] 63.4%) 을 보고 정했다. 없는 것을 모두 HIGH 로 잡으면 문서마다 지적이
# 나서 정작 봐야 할 결함이 묻힌다.
#   HIGH : 없으면 문서가 성립하지 않는 절
#   MED  : 손상기구 판정에 필요한데 빠진 절
#   LOW  : 양식 관행 차이
REQ_SEC_HIGH_A = ["문제점", "대책"]
REQ_SEC_MED_A = ["Design Data"]
# [개요] 는 이 문서군의 22.5% 에만 있다 — 양식 관행이므로 문서별로 지적하지
# 않는다. (계열 차원의 사실은 보고서에서 한 번 다룬다)
REQ_SEC_LOW_A = []
REQ_SEC_HIGH_B = []
REQ_SEC_MED_B = ["Design Data"]
REQ_SEC_LOW_B = []
REQ_SEC_A = ["개요", "Design Data", "문제점", "추정원인", "대책"]
REQ_SEC_B = ["개요", "Design Data"]

# 원인이 별도 절 없이 본문에 서술됐는지 판단하는 어휘
CAUSE_INLINE = re.compile(
    r"(원인|기인|때문|으로\s*인한|로\s*인한|에\s*의한|에\s*의해|"
    r"판단됨|판단되며|판단된|추정됨|추정되며|사료됨|"
    r"발생\s*요인|유발|초래|영향으로)")
# 필수 Design Data 항목은 **손상기구 판정에 필요한 것**만 둔다.
# 실측 기재율(Design Data 가 있는 문서 기준): 운전조건 39.3% / 재질 36.9% /
# 적용법규 15.1% / 격리가능 여부 13.0%.
# 법규·격리를 여기 넣으면 85% 넘는 문서에 지적이 붙어 신호가 죽는다.
# 격리는 대신 ISOLATION_MISSING 으로 **운전 중 보수를 지시한 문서에 한해** 본다
# (그 경우 1,094건 중 537건, 49% 가 미기재).
REQ_DD_A = [("운전조건", "운전조건(온도·압력·유체)"), ("재질", "재질 Spec.")]
REQ_DD_B = [("재질", "재질")]

# ── 내용 품질 판정 어휘 ───────────────────────────────────────────────
VAGUE_ACTION = re.compile(
    r"(검토\s*(필요|요함|예정|중)|확인\s*후|추후|필요\s*시|수립\s*필요|협의\s*필요|"
    r"결정\s*요함|판단\s*필요)")
CONCRETE_ACTION = re.compile(
    r"(교체|보수|용접|취부|재시공|시공|보강|절단|덧판|패치|patch|clamp|클램프|"
    r"wrapping|랩핑|도장|보온|제거|설치|육성|그라인딩|grinding|blasting|"
    r"철거|교정|원복|재정렬|cleaning|세정|재정비|몰타르|sealing|실링)", re.I)

# 원인란이 현상만 되풀이하는지 판단.
# 오탐을 줄이기 위해 두 가지를 함께 본다.
#   (1) 인과 연결 표현이 있는가 — "~에 의한", "~으로 인한", "~추정"
#   (2) 손상 인자 어휘가 있는가 — 수분 침투, 응력, 시공 불량, 침식 …
# 둘 다 없을 때만 '현상 서술에 그침'으로 본다.
CAUSAL = re.compile(
    r"(에\s*의한|에\s*의해|으로\s*인한|로\s*인한|으로\s*인해|로\s*인해|"
    r"때문|기인|영향으로|영향에|결과로|에\s*따른|따라|"
    r"추정|판단|사료|예상|보임|보인다|것으로)", re.I)
REAL_CAUSE = re.compile(
    r"(빗물|우수|수분|습분|결로|해무|해풍|염무|침투|유입|흡습|겹침|"
    r"시공\s*불량|미시공|미실시|누락|플러깅|plugging|실링|sealing|밀봉|마감|"
    r"설계|응력|진동|피로|열팽창|수축|반복|사이클|과열|화염|편류|편차|"
    r"유속|난류|erosion|침식|cavitation|캐비테이션|attack|마모|wear|"
    r"염화물|염분|재질|경도|용접\s*결함|결함\s*성장|진전|성장|"
    r"장기|경년|노후|수명|사용년수|"
    r"촉매|코크|coke|침탄|산화|이물|막힘|오염|스케일|퇴적|"
    r"체결\s*불량|이완|풀림|틈새|gap|간섭|구속|정열|정렬|"
    r"packing|패킹|gasket|가스켓|seal|시트|오링|o-ring|"
    r"고온|저온|급냉|급열|농축|응축|드레인|정체|고임|동파|복사열|열\s*충격|"
    r"수격|water\s*hammer|맥동|서징|surge|압력\s*변동|과압|외력|하중|충격|"
    r"caustic|가성|alkaline|알칼리|tracing|트레이싱|동결|융해|freeze|thaw|"
    r"service|조건에서|환경에서|분위기)", re.I)
PHENOMENON = re.compile(r"(부식|균열|누설|leak|손상|감육|탈락|파단|변형|처짐|터짐)", re.I)

# 외부부식·CUI 사례만 골라낸다. '보온'이라는 단어만으로는 판단하지 않는다
# (내부 침식 사례에도 보온 해체 이야기가 나오므로 오탐이 된다).
CUI_STRONG = re.compile(r"(\bCUI\b|\bCUP\b|외부\s*부식|외면\s*부식|보온재\s*하부)", re.I)
# "외부부식없이 양호한 상태" 처럼 부정된 언급은 CUI 사례로 보지 않는다
CUI_NEGATED = re.compile(
    r"(외부|외면)\s*부식\s*(없이|없음|없는|미발생|아님)|"
    r"(외부|외면)\s*부식[^.。\n]{0,12}(양호|없|미발생|건전)", re.I)
CUI_INTERNAL = re.compile(r"(내부\s*부식|내면\s*부식|내부\s*침식|내부\s*erosion|"
                          r"내부\s*용접|internal)", re.I)
# 외부부식을 일으키는 인자. 보온재 하부 침투만이 아니다 —
# 'Stairway Handrail' 처럼 보온이 없는 부위는 도장 열화가 주 인자다.
CUI_CAUSE = re.compile(r"(빗물|우수|수분|습분|결로|해무|해풍|염무|염분|침투|유입|"
                       r"흡습|겹침|실링|sealing|밀봉|보온\s*시공|보온\s*불량|"
                       r"외장재|자켓|마감|밀폐|코킹|caulking|"
                       r"도장\s*(불량|손상|열화|박리|누락|미실시)|방식\s*도장|"
                       r"발청|녹\s*미제거|touch.?up|코팅\s*(손상|열화)|"
                       r"노후|경년|장기\s*사용|피복|피막|보호막)", re.I)

# 운전 중(무정지) 보수를 지시하는 표현. 이 경우 격리 가능 여부가 전제가 된다
ONSTREAM_REPAIR = re.compile(
    r"(운전\s*중|on.?stream|on.?line\s*sealing|온라인\s*실링|"
    r"jacket(?:t?ing)?|자켓|클램프|clamp|밴드\s*보수|무정지|"
    r"비용접\s*보수|hot\s*bolting|hot\s*tap)", re.I)
ISOLATION_WORD = re.compile(r"격리")

# API 570 §7.7 — 내력에 영향을 줄 열화는 계속사용 가능성을 평가해야 한다.
# 그 평가 근거가 NCR 본문에 인용됐는지 본다(평가 자체의 유무는 알 수 없다).
DEGRADE_STRUCT = re.compile(
    r"(감육|두께\s*감소|두께\s*저하|박육|관통|천공|"
    r"균열|crack|파단|"
    r"침식|erosion|부식\s*손상|공식|pitting|"
    r"leak|누설|누유|누수)", re.I)
REPAIR_ORDER = re.compile(
    r"(교체|보수|용접|덧판|패치|patch|jacket|자켓|클램프|clamp|"
    r"sleeve|슬리브|육성|재시공|wrapping|랩핑|on.?line\s*sealing)", re.I)
FFS_BASIS = re.compile(
    r"(최소\s*두께|요구\s*두께|필요\s*두께|허용\s*두께|t\s*min|tmin|"
    r"공칭\s*두께|측정\s*두께|잔여\s*수명|잔존\s*수명|remaining\s*life|"
    r"부식\s*률|부식\s*속도|corrosion\s*rate|감육\s*률|감육\s*속도|"
    r"API\s*579|FFS|적합성\s*평가|B31\s*G|"
    r"강도\s*검토|응력\s*해석|보강\s*계산|설계\s*두께|내압\s*검토)", re.I)

# 항목 안에 표가 인라인되어 자동 판정이 어려운 경우
TABLE_INLINED = re.compile(r"(보수대책\(안\)|점검대상\s+검사결과|구\s*분\s+단속)")


def add(f, sev, code, msg, detail=""):
    f.append({"severity": sev, "code": code, "message": msg, "detail": detail})


def find_cause_statement(text: str) -> str:
    """본문에서 '원인 서술'로 인정할 수 있는 절을 찾아 그대로 돌려준다.

    손상 어휘가 있다는 것만으로는 원인 서술이 아니다 — '과침탄 현황',
    'Wall Burner 오염 및 부식' 은 손상 자체를 적은 것이다. 그래서
    **인과 연결 표현과 손상 인자 어휘가 같은 절에 함께 있을 때만** 인정한다.
    찾지 못하면 빈 문자열을 돌려준다."""
    if not text:
        return ""
    for cl in re.split(r"[.。\n;]|(?<=며)\s+|(?<=지만)\s+|(?<=으나)\s+", text):
        cl = cl.strip()
        if len(cl) < 8:
            continue
        if CAUSAL.search(cl) and REAL_CAUSE.search(cl):
            return cl[:160]
    return ""


def _first_cause_hint(text: str, width: int = 120) -> str:
    """본문에 섞여 있는 원인 서술의 첫 대목을 근거로 보여준다."""
    m = CAUSE_INLINE.search(text)
    if not m:
        return ""
    start = max(0, m.start() - 60)
    return text[start:m.start() + width].strip()


def has_body(lines) -> bool:
    """불릿 기호만 남은 공란인지 판단.

    문서마다 불릿이 다르다(□ ■ ○ ● ▪ ▫ ◐ ▶ · ※ ‧ ・). 목록에 없는 기호가
    하나라도 내용으로 인정되면 빈 절이 채워진 것으로 잡혀 오탐이 된다.
    실제로 '▪' 만 남은 절이 [조치결과]에 내용이 있는 것으로 집계됐다.
    '/' 는 이 양식에서 빈 줄 자리표시로 쓰인다."""
    return bool(re.sub(r"[□■◇◆○●▪▫◐▶›»·‧・\-※/\s]", "", " ".join(lines or [])))


def joined(sections: dict, key: str) -> str:
    return " ".join(sections.get(key) or [])


def audit_one(rec: dict) -> dict:
    f: list[dict] = []
    name = rec["name"]
    dtype = doc_type(name)

    if "error" in rec:
        add(f, "HIGH", "READ_FAIL", "문서를 읽지 못했습니다", rec["error"])
        return {"name": name, "folder": rec["folder"], "path": rec["path"],
                "year": rec.get("year", ""), "plant": rec.get("plant", ""),
                "equip": rec.get("equip", ""), "equip_name": rec.get("equip_name", ""),
                "doc_type": dtype, "family": "?", "findings": f}

    p = parse(rec.get("paragraphs", []), rec.get("tables"))
    h, sec, dd = p["header"], p["sections"], p["design_data"]
    multi = p["multi"]

    # 공장·설비 분류는 태그 기준으로 다시 잡는다.
    # 본문 Plant/Unit 은 "NCC / C.HTR", "NCC팀 / Quench Area" 처럼 표기가 갈려
    # 집계 축으로 쓸 수 없다.
    _src = " ".join([name, h.get("title", ""), h.get("no", ""), h.get("plant", "")])
    _pl, _ = classify_plant(_src)
    _eq, _eqn, _ = classify_equip(_src)
    rec.setdefault("plant", _pl)
    rec.setdefault("equip", _eq)
    rec.setdefault("equip_name", _eqn)
    if not rec.get("plant"):
        rec["plant"] = _pl
    if not rec.get("equip_name"):
        rec["equip"], rec["equip_name"] = _eq, _eqn

    # 배관 System PM 점검보고서는 NCR 보수작업 요청서와 양식이 달라 별도로 본다
    if p.get("form") == "PM":
        add(f, "LOW", "OTHER_FORM",
            "NCR 보수작업 요청서가 아니라 '배관 System PM 점검보고서' 양식입니다 "
            "— 파일명은 [NCR]로 되어 있어 문서 종류 표기를 확인해야 합니다",
            f"인식된 절: {', '.join(list(sec)[:8])}")
        return {"name": name, "folder": rec["folder"], "path": rec["path"],
                "year": rec.get("year", ""), "plant": rec.get("plant", ""),
                "equip": rec.get("equip", ""), "equip_name": rec.get("equip_name", ""),
                "doc_type": dtype, "family": "C PM보고서",
                "title": h.get("title", ""), "plant_text": h.get("plant", ""),
                "no": h.get("no", ""), "inspector": h.get("inspector", ""),
                "date": h.get("date", ""), "temp_c": None, "fluid": None,
                "material": "", "n_items": 0, "n_shapes": rec.get("n_shapes", 0),
                "n_pages": rec.get("n_pages"), "sections": list(sec), "findings": f}

    family = "B 다건형" if multi else "A 단일형"

    # ── 1. 헤더 ────────────────────────────────────────────────────
    if h.get("no_label_typo"):
        add(f, "LOW", "HEADER_LABEL_TYPO",
            "헤더 라벨에 오타가 있습니다 — 값은 정상이지만 표기를 고쳐야 "
            "검색·집계가 됩니다",
            h["no_label_typo"])

    for key, label in [("plant", "Plant/Unit"), ("no", "Line/Item/Tag No."),
                       ("date", "Inspection Date"), ("inspector", "Inspector"),
                       ("title", "TITLE")]:
        if key not in h:
            add(f, "MED", "HEADER_MISSING", f"헤더 '{label}' 항목이 없습니다")
        elif not h[key].strip():
            add(f, "MED", "HEADER_EMPTY", f"헤더 '{label}' 값이 공란입니다")

    # ── 2. 필수 절 (등급별) ────────────────────────────────────────
    tiers = ((REQ_SEC_HIGH_B if multi else REQ_SEC_HIGH_A), "HIGH"), \
            ((REQ_SEC_MED_B if multi else REQ_SEC_MED_A), "MED"), \
            ((REQ_SEC_LOW_B if multi else REQ_SEC_LOW_A), "LOW")
    for names, sev in tiers:
        for s in names:
            if s not in sec:
                add(f, sev, "SECTION_MISSING", f"[{s}] 절이 없습니다")
            elif not has_body(sec.get(s)):
                # Design Data 는 아래 DD_EMPTY 가 더 구체적으로 다루므로
                # 여기서 또 세지 않는다(같은 사실의 이중 계상)
                if s != "Design Data":
                    add(f, sev, "SECTION_EMPTY", f"[{s}] 절이 공란입니다")

    # 원인 — '아예 없음'과 '절로 분리되지 않음'을 구분한다.
    # 본문에 원인이 서술돼 있으면 판정 근거는 있으므로 등급을 낮춘다.
    cause_sec = sec.get("추정원인") or [
        x for it in p["items"] for x in (it["sections"].get("추정원인") or [])]
    if not has_body(cause_sec):
        body_all = " ".join(rec.get("paragraphs") or [])
        stmt = find_cause_statement(body_all)
        if stmt:
            add(f, "MED", "CAUSE_INLINE_ONLY",
                "[원인] 절이 없고 원인이 [문제점]·[대책] 본문에 섞여 있습니다 "
                "— 손상기구 판정 근거를 추적할 수 없습니다",
                stmt)
        else:
            add(f, "HIGH", "CAUSE_MISSING",
                "[원인]이 절로도 본문으로도 기재되지 않았습니다 "
                "— 재발 방지 대책의 근거가 없습니다")

    # ── 3. 문서 종류 ↔ 조치결과 정합 ───────────────────────────────
    result_map = {"임시조치": "임시조치결과", "부분조치": "부분조치결과",
                  "조치완료": "조치결과"}
    if dtype in result_map:
        want = result_map[dtype]
        alts = [want] + ([("조치결과")] if dtype in ("부분조치", "임시조치") else [])
        present = [a for a in alts if a in sec]
        filled = [a for a in alts if has_body(sec.get(a))]
        # 다건형은 항목별 조치결과에 기재될 수 있다
        if multi and not filled:
            filled = [a for it in p["items"] for a in ("조치결과", want)
                      if has_body(it["sections"].get(a))]
        if not present and not multi:
            add(f, "HIGH", "RESULT_SECTION_MISSING",
                f"'{dtype}' 문서인데 [{want}] 절이 없습니다")
        elif not filled:
            add(f, "HIGH", "RESULT_EMPTY",
                f"'{dtype}' 문서인데 조치 결과가 공란입니다",
                f"확인한 절: {', '.join(present) or '없음'}")
    else:
        if has_body(sec.get("조치결과")):
            add(f, "LOW", "RESULT_ON_ISSUE",
                "신규 발행 문서인데 [조치결과]에 내용이 있습니다 — 문서 종류 표기 확인",
                joined(sec, "조치결과")[:120])

    # ── 4. Design Data ─────────────────────────────────────────────
    if "Design Data" in sec and not dd and not has_body(sec.get("Design Data")):
        add(f, "MED", "DD_EMPTY",
            "Design Data 절이 제목만 있고 값이 없습니다 "
            "— 재질·운전조건 없이는 손상기구를 판정할 수 없습니다")
    elif "Design Data" in sec or dd:
        for k, label in (REQ_DD_B if multi else REQ_DD_A):
            if k not in dd:
                add(f, "MED", "DD_ITEM_MISSING", f"Design Data에 '{label}' 항목이 없습니다")
            elif not dd[k].strip():
                add(f, "MED", "DD_ITEM_EMPTY", f"Design Data '{label}' 값이 공란입니다")

    if not multi and dd.get("운전조건"):
        oc = parse_opcond(dd["운전조건"])
        miss = [n for n, v in [("온도", oc["temp_c"]), ("압력", oc["pressure"]),
                               ("유체(Fluid)", oc["fluid"])] if v in (None, "")]
        if miss:
            add(f, "MED", "OPCOND_INCOMPLETE",
                f"운전조건에 {', '.join(miss)}가 기재되지 않았습니다",
                dd["운전조건"][:110])

    # ── 5·6. 원인·대책 품질 ────────────────────────────────────────
    if multi:
        for it in p["items"]:
            tag = f"[문제점{it['no']}] {it['title'][:34]}"
            isec = it["sections"]
            inline_table = bool(TABLE_INLINED.search(joined(isec, "문제점")))

            # 원인
            if not has_body(isec.get("추정원인")):
                elsewhere = find_cause_statement(
                    joined(isec, "대책") + " " + joined(isec, "문제점"))
                if elsewhere:
                    add(f, "LOW", "ITEM_CAUSE_MISPLACED",
                        f"{tag}: 원인이 별도 항목이 아니라 문제점/대책 안에 섞여 기술되었습니다",
                        elsewhere)
                elif inline_table:
                    add(f, "INFO", "ITEM_CAUSE_IN_TABLE",
                        f"{tag}: 내용이 표로 작성되어 원인 기재 여부를 자동 확인하지 못했습니다")
                else:
                    add(f, "HIGH", "ITEM_CAUSE_MISSING",
                        f"{tag}: 추정원인이 기재되지 않았습니다")

            # 대책
            if not has_body(isec.get("대책")):
                if inline_table:
                    add(f, "INFO", "ITEM_ACTION_IN_TABLE",
                        f"{tag}: 내용이 표로 작성되어 대책 기재 여부를 자동 확인하지 못했습니다")
                else:
                    add(f, "HIGH", "ITEM_ACTION_MISSING",
                        f"{tag}: 대책이 기재되지 않았습니다")
            else:
                act = joined(isec, "대책")
                if not CONCRETE_ACTION.search(act) and VAGUE_ACTION.search(act):
                    add(f, "MED", "ITEM_ACTION_VAGUE",
                        f"{tag}: 대책이 '검토/확인 필요' 수준입니다", act[:120])

            # 제목 오타 (예: '] Column 및 ...')
            if re.match(r"^[\]\[)(]", it["title"]):
                add(f, "LOW", "ITEM_TITLE_TYPO",
                    f"{tag}: 항목 제목에 불필요한 기호가 있습니다", it["title"][:40])
    else:
        cause = joined(sec, "추정원인")
        if has_body(sec.get("추정원인")):
            core = re.sub(r"[□■◇◆○●\-·※\s]", "", cause)
            problem_core = re.sub(r"[□■◇◆○●\-·※\s]", "", joined(sec, "문제점"))
            # 길이만 보면 안 된다. '고온 응력 및 열피로 균열발생 예상' 은 짧지만
            # 손상 인자(열피로)를 담고 있다. 인자 어휘가 없을 때만 지적한다.
            if len(core) < 18 and not REAL_CAUSE.search(cause):
                add(f, "MED", "CAUSE_TOO_SHORT",
                    "추정원인이 지나치게 짧고 손상 인자가 없어 원인으로 보기 "
                    "어렵습니다", cause.strip()[:120])
            elif core and problem_core and core[:40] and core[:40] in problem_core:
                add(f, "MED", "CAUSE_DUPLICATES_PROBLEM",
                    "추정원인이 문제점 문장을 그대로 되풀이합니다", cause.strip()[:150])
            elif (not REAL_CAUSE.search(cause) and not CAUSAL.search(cause)
                  and PHENOMENON.search(cause)):
                add(f, "MED", "CAUSE_RESTATES_PROBLEM",
                    "추정원인에 손상 인자나 인과 서술이 없어 현상 기술에 그칩니다",
                    cause.strip()[:150])

        action = joined(sec, "대책")
        if has_body(sec.get("대책")):
            if not CONCRETE_ACTION.search(action) and VAGUE_ACTION.search(action):
                add(f, "MED", "ACTION_VAGUE",
                    "대책이 '검토/확인 필요' 수준으로 구체적 조치가 없습니다",
                    action.strip()[:150])

        # 외부부식·CUI 사례인데 수분 침투 경로가 원인에 없음
        prob = joined(sec, "문제점")
        if (CUI_STRONG.search(prob) and not CUI_NEGATED.search(prob)
                and not CUI_INTERNAL.search(prob)
                and has_body(sec.get("추정원인"))):
            if not CUI_CAUSE.search(cause):
                add(f, "MED", "CUI_CAUSE_INCOMPLETE",
        "외부부식·CUI 사례인데 추정원인에 유발 인자가 없습니다 "
            "(수분 침투 경로 · 도장/외장재 열화 · 염분 중 어느 것도 없음)",
                    cause.strip()[:150])

    # ── 7. 사진 캡션 ───────────────────────────────────────────────
    # ── 운전 중 보수 ↔ 격리 가능 여부 (API 570 §8.1.4.1 · §8.1.5) ───
    _b = " ".join(rec.get("paragraphs") or [])
    if ONSTREAM_REPAIR.search(_b) and not dd.get("격리") \
            and not ISOLATION_WORD.search(_b):
        add(f, "MED", "ISOLATION_MISSING",
            "운전 중 보수를 지시했는데 격리 가능 여부가 기재되지 않았습니다 "
            "— 용접 임시보수(§8.1.4.1)와 비용접 보수(§8.1.5) 중 무엇이 "
            "가능한지 판단할 수 없습니다",
            ONSTREAM_REPAIR.search(_b).group(0))

    # ── 계속사용 가능성 평가 근거 (API 570 §7.7) ───────────────────
    _body = " ".join(rec.get("paragraphs") or [])
    if DEGRADE_STRUCT.search(_body) and REPAIR_ORDER.search(_body) \
            and not FFS_BASIS.search(_body):
        add(f, "MED", "FFS_BASIS_MISSING",
            "내력에 영향을 줄 열화를 보수하는데 계속사용 가능성 평가 근거가 "
            "이 문서에 인용되지 않았습니다 "
            "(요구두께·잔여수명·부식률·API 579 중 어느 것도 없음)",
            DEGRADE_STRUCT.search(_body).group(0) + " → "
            + REPAIR_ORDER.search(_body).group(0))

    n_shapes = rec.get("n_shapes", 0)
    caps = p["captions"]
    if n_shapes == 0:
        add(f, "MED", "NO_PHOTO", "첨부 사진이 없습니다")
    elif not caps:
        # 표준 □명칭/□내용 대신 대괄호 그림제목으로 설명한 경우가 있다
        n_fig = len(p.get("figure_titles") or [])
        if n_fig >= 3:
            add(f, "LOW", "CAPTION_STYLE_DIFFERENT",
                f"사진 {n_shapes}장의 설명을 표준 '□명칭/□내용' 캡션이 아니라 "
                f"대괄호 그림제목({n_fig}개)으로 달았습니다 — 양식 통일 권고")
        else:
            add(f, "MED", "CAPTION_MISSING",
                f"사진 {n_shapes}장이 있으나 명칭/내용 캡션이 없습니다")
    else:
        empty = [i + 1 for i, (nm, ds) in enumerate(caps) if not nm or not ds]
        if empty:
            add(f, "LOW", "CAPTION_INCOMPLETE",
                f"사진 캡션 {len(empty)}건의 명칭 또는 내용이 공란입니다",
                f"캡션 번호 {empty[:8]}")

    # ── 8. 파일명 ↔ 본문 일치 ──────────────────────────────────────
    TAG = r"[A-Z]\d-[A-Z]{2,3}\d{3,4}"
    tf = set(re.findall(TAG, name.upper()))
    tb = set(re.findall(TAG, (h.get("title", "") + " " + h.get("no", "") + " "
                              + h.get("name", "")).upper()))
    if tf and tb and not (tf & tb):
        add(f, "LOW", "TAG_MISMATCH",
            "파일명의 설비 태그가 본문 TITLE/No. 와 다릅니다",
            f"파일명 {sorted(tf)} ↔ 본문 {sorted(tb)}")

    m = re.search(r"\((\d{6})\)", name)
    m2 = re.search(r"\((\d{4})-(\d{2})-(\d{2})\)", name)
    fy = None
    if m:
        fy = "20" + m.group(1)[:2]
    elif m2:
        fy = m2.group(1)
    if fy and h.get("date"):
        yrs = re.findall(r"(20\d{2})", h["date"])
        if yrs and fy not in yrs:
            add(f, "LOW", "DATE_MISMATCH",
                "파일명 날짜와 Inspection Date의 연도가 다릅니다",
                f"파일명 {fy} ↔ 본문 '{h['date'][:40]}'")

    oc = parse_opcond(dd.get("운전조건", "")) if dd.get("운전조건") else {"temp_c": None, "fluid": None}
    return {
        "name": name, "folder": rec["folder"], "path": rec["path"],
        "year": rec.get("year", ""), "plant": rec.get("plant", ""),
        "equip": rec.get("equip", ""), "equip_name": rec.get("equip_name", ""),
        "doc_type": dtype, "family": family,
        "title": h.get("title", ""), "plant_text": h.get("plant", ""),
        "no": h.get("no", ""), "inspector": h.get("inspector", ""),
        "date": h.get("date", ""),
        "temp_c": oc["temp_c"], "fluid": oc["fluid"], "material": dd.get("재질", ""),
        "n_items": len(p["items"]), "n_shapes": n_shapes, "n_pages": rec.get("n_pages"),
        "sections": list(sec.keys()),
        "findings": f,
    }


# ── 문서집합 수준 점검 ────────────────────────────────────────────────
def audit_collection(results: list[dict], full_folders: bool = True) -> list[dict]:
    """full_folders=False 면 폴더 완결성 점검(조치문서 유무·개정본 중복)을 건너뛴다.
    계층 표본은 폴더의 일부만 뽑아왔으므로 그 점검이 성립하지 않는다."""
    issues = []
    if not full_folders:
        return issues
    by_folder = defaultdict(list)
    for r in results:
        by_folder[r["folder"]].append(r)

    TAG = r"[A-Z]\d-[A-Z]{2,3}\d{3,4}"
    for folder, rs in sorted(by_folder.items()):
        # 파일명 하나에 태그가 둘 이상 들어가는 경우(A to B 행 배관)가 있으므로
        # '파일별 태그 집합'이 서로 겹치지 않을 때만 설비 혼재로 본다
        tagsets = [set(re.findall(TAG, r["name"].upper())) for r in rs]
        tagsets = [t for t in tagsets if t]
        if len(tagsets) > 1 and not set.intersection(*tagsets):
            issues.append({
                "severity": "LOW", "code": "FOLDER_MIXED_TAGS", "scope": folder,
                "message": f"폴더 '{folder}'에 공통 설비가 없는 문서 {len(tagsets)}건이 함께 있습니다",
                "detail": " / ".join(",".join(sorted(t)) for t in tagsets),
                "files": sorted(r["name"] for r in rs),
            })

        # 폴더 단위 '조치 문서 없음' 지적은 두지 않는다.
        # 아카이브는 폴더 하나가 결재 1건이라(99%가 문서 1건) 발행과 종결이
        # 애초에 다른 폴더에 들어간다. 종결 여부는 설비 태그 + 시간 순서로
        # 코퍼스 전체에서 판정해야 한다(lifecycle 단계).

    # 같은 사안 개정본 중복
    by_base = defaultdict(list)
    for r in results:
        base = re.sub(r"\s*\(?rev\.?\s*\d+\)?", "", r["name"], flags=re.I)
        base = re.sub(r"\(\d{6}\)|\(\d{4}-\d{2}-\d{2}\)|\.docx$", "", base).strip()
        by_base[(r["folder"], r["doc_type"], base)].append(r["name"])
    for (folder, dt, base), names in sorted(by_base.items()):
        if len(names) > 1:
            issues.append({
                "severity": "LOW", "code": "REV_DUPLICATE", "scope": folder,
                "message": f"폴더 '{folder}'에 동일 사안 '{dt}' 문서가 {len(names)}개 있습니다 "
                           "— 최신본 식별 곤란",
                "detail": base[:80], "files": sorted(names),
            })
    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description="NCR 작성 품질 감사")
    ap.add_argument("jsonl")
    ap.add_argument("--out", help="결과 JSON")
    ap.add_argument("--md", help="Markdown 보고서")
    ap.add_argument("--no-collection", action="store_true",
                    help="표본이라 폴더 완결성 점검을 건너뜀")
    args = ap.parse_args()

    recs = [json.loads(l) for l in open(args.jsonl, encoding="utf-8")]
    results = [audit_one(r) for r in recs]
    coll = audit_collection(results, not args.no_collection)

    codes, sev, fam = Counter(), Counter(), Counter()
    for r in results:
        fam[r["family"]] += 1
        for x in r["findings"]:
            codes[x["code"]] += 1
            sev[x["severity"]] += 1
    clean = [r for r in results if not r["findings"]]
    high = [r for r in results if any(x["severity"] == "HIGH" for x in r["findings"])]

    out = {
        "n_docs": len(results), "families": dict(fam),
        "n_clean": len(clean), "n_high": len(high),
        "severity_counts": dict(sev), "code_counts": codes.most_common(),
        "documents": results, "collection_issues": coll,
    }
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fp:
            json.dump(out, fp, ensure_ascii=False, indent=1)
        print(f"결과 저장: {args.out}")

    print(f"\n문서 {len(results)}건  {dict(fam)}")
    print(f"지적 없음 {len(clean)}건 / HIGH 포함 {len(high)}건")
    print("등급별:", dict(sev))
    print("\n지적 코드별:")
    for code, n in codes.most_common():
        print(f"  {n:5d}  {code}")
    print(f"\n문서집합 수준 지적: {len(coll)}건")
    cc = Counter(i["code"] for i in coll)
    for code, n in cc.most_common():
        print(f"  {n:5d}  {code}")


if __name__ == "__main__":
    main()
