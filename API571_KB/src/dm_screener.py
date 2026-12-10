# -*- coding: utf-8 -*-
"""검사결과 -> API 571 손상기구(Damage Mechanism) 판정 엔진.

검사원이 작성한 자유 서술 소견과 설비 기본정보(재질·운전온도·유체·설비종류)를 받아
API 571의 66개 손상기구 중 가능성 있는 후보를 점수순으로 제시한다.

설계 원칙
  1) 물리적으로 불가능한 후보는 '제외'한다 (재질·온도 게이트). 왜 제외했는지도 남긴다.
  2) 점수는 근거의 합이며, 모든 근거를 그대로 출력한다 (블랙박스 금지).
  3) 최종 판정은 사람이 한다. 이 엔진은 후보를 좁히고 확인 항목을 제시하는 도구다.

사용법:
    # 대화형
    python src/dm_screener.py

    # 인자 지정
    python src/dm_screener.py --text "튜브 외면에 국부 감육, 회흑색 스케일" \
        --equipment HEATER --material CS --fluid SULFUR_HT --temp 320

    # JSON 입력 파일
    python src/dm_screener.py --json case.json --out result.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from taxonomy import (EQUIPMENT, EQUIPMENT_ALIAS, FLUID, FLUID_ALIAS, MATERIAL,
                      MATERIAL_ALIAS, MORPHOLOGY, MORPHOLOGY_ALIAS, NDE)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "data", "api571_kb.json")

# 근거 항목별 배점
W_MATERIAL = 18
W_TEMP = 18
W_FLUID = 26
W_EQUIP = 10
W_MORPH = 14      # 형상 1건당
W_MORPH_MAX = 42
W_KEYWORD = 5     # 키워드 1건당. 손상기구 고유 용어는 강한 증거이므로 상한을 넉넉히 둔다
W_KEYWORD_MAX = 25
MAX_SCORE = W_MATERIAL + W_TEMP + W_FLUID + W_EQUIP + W_MORPH_MAX + W_KEYWORD_MAX

TEMP_MARGIN = 0.15   # 온도 게이트 여유 (경계부는 제외하지 않고 감점)

# 육안·일반 NDE로는 검출되지 않는 야금학적 손상기구(흑연화·구상화·취화·침탄 등)는
# 육안 소견만 있는 사례에서 상위로 올라오면 안 된다. 조직검사·경도·시편 근거가
# 소견에 없으면 점수를 낮춘다.
VISUAL_HINT = re.compile(r"(육안|외관|visual|\bvt\b|관찰|확인됨|발견|눈으로)", re.I)
LAB_HINT = re.compile(r"(금속\s*조직|조직\s*검사|현미경|replica|레플리카|\bfmr\b|"
                      r"시편|샘플링|경도|hardness|충격\s*시험|충격치|성분\s*분석|"
                      r"페라이트\s*게이지|자성|micro)", re.I)
LATENT_FACTOR = 0.45

# 누설(LEAK)은 손상의 '결과'지 형태가 아니다 — 어떤 기구든 누설로 끝난다. 형상 점수에서 뺀다.
OUTCOME_MORPH = {"LEAK"}
# 소견에 형태가 적혀 있는데 기구의 형태 목록과 하나도 겹치지 않을 때의 배수
MORPH_MISMATCH_FACTOR = 0.75
# 이종금속 접합부에서만 생기는 기구(DMW·갈바닉)에 소견상 이종금속 언급이 없을 때의 배수
DISSIMILAR_FACTOR = 0.5
# 재질 게이트에서 금속으로 치지 않는 코드. 내화물은 라이닝일 뿐 압력부 금속이 아니다.
NON_METAL = {"REF"}
# 재질 목록이 이 개수 이상이면 사실상 전 재질이다(원문 "most common construction materials").
# 그런 기구가 ALL 로 적은 기구보다 재질 점수를 2.5배 받으면 안 된다 — 캐비테이션(7종)이
# 침식(ALL)을 재질 점수만으로 이겼다.
BROAD_MATERIAL_N = 7   # 6 으로 두면 황화 부식(6종)이 재질 점수를 잃어 회귀 사례가 깨진다
# 전면·국부 감육은 한 가족이다. 형태 불일치 판정에서 서로를 불일치로 보지 않는다.
THIN_FAMILY = {"GENERAL_THIN", "LOCAL_THIN"}

# 면(面) 정보. 대기부식·CUI 는 외면(대기측)에서만 생긴다 — "내부부식" 소견에 올라오면 안 된다.
INTERNAL_RX = re.compile(r"(내부|내면|내측|inner|internal|\bbore\b|튜브\s*내|관\s*내)"
                         r"[^.\n]{0,30}?(부식|감육|손상|corrosion|pitting|공식|두께)", re.I)
EXTERNAL_RX = re.compile(r"(외부|외면|외측|outer|external|보온|보냉|cui|insulation|자켓|jacket)", re.I)
EXTERNAL_ONLY_FLUIDS = {"AIR_ATM", "CHLORIDE"}
SURFACE_MISMATCH_FACTOR = 0.3
# 유동 조건이 정의인 기구(캐비테이션·침식)에 유동 근거(형상부·침식 패턴·키워드)가 없을 때의 배수
CONTEXT_FACTOR = 0.5
FLOW_EVIDENCE = {"FLOW_LOCAL_THIN", "EROSION_PATTERN", "CAVITY_SPONGE", "GROOVING"}

DISSIMILAR_RX = re.compile(
    r"(이종\s*(?:금속|재질|재료|용접|접합)|dissimilar|\bdmw\b|spec\.?\s*break|"
    r"재질\s*(?:변경|천이|경계|상이)|"
    r"(?:sus|sts|스테인리스|stainless)[^\n]{0,12}?(?:에서|와|과|→|↔|to|-|/)\s*"
    r"(?:a53|a106|a516|a105|a234|탄소강|carbon|c/?s\b)|"
    r"(?:탄소강|carbon\s*steel|\bc/?s)[^\n]{0,12}?(?:에서|와|과|→|↔|to|-|/)\s*"
    r"(?:sus|sts|스테인리스|stainless|30[46]))", re.I)


def load_kb(path: str = KB_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ 텍스트 해석
def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower())


_ASCII_TOKEN = re.compile(r"^[a-z0-9./&+-]+$")
_ALIAS_RX_CACHE: dict[str, "re.Pattern"] = {}


def _alias_hit(alias: str, low: str) -> bool:
    """별칭이 실제로 '단어로서' 등장하는지 본다.

    짧은 영숫자 별칭을 단순 부분문자열로 찾으면 오검출이 심하다.
      'mea'    ⊂  Per(mea)ted      → 아민 오검출
      'o2'     ⊂  C(O2)            → 산소 오검출
      '5cr'    ⊂  1.2(5cr)         → 5Cr 오검출
      'hanger' ⊂  exc(hanger)      → 내부부속 오검출

    규칙
      · 왼쪽 경계는 항상 요구 — 위 오검출은 모두 앞에 영숫자가 붙어 있다.
      · 오른쪽 경계는 짧은 별칭(≤4자)에만, 그것도 영숫자로 끝날 때만 요구한다.
        'sm400' 이 'SM400B' 를, 'a516' 이 'A516-70' 을 잡아야 하므로 접미는 허용하고,
        설비 태그 접두사 'e-' 는 'E-101' 을 잡아야 하므로 오른쪽을 열어 둔다.
      · 한글 별칭은 조사가 붙으므로 단순 부분일치를 유지한다.
    """
    a = alias.lower()
    if _ASCII_TOKEN.match(a):
        rx = _ALIAS_RX_CACHE.get(a)
        if rx is None:
            tail = r"(?![a-z0-9])" if (len(a) <= 4 and a[-1].isalnum()) else ""
            rx = re.compile(r"(?<![a-z0-9])" + re.escape(a) + tail)
            _ALIAS_RX_CACHE[a] = rx
        return bool(rx.search(low))
    return a in low


def detect(text: str, alias_map: dict) -> dict[str, list[str]]:
    """자유 서술에서 분류 코드를 뽑아낸다. {코드: [매칭된 표현, ...]}"""
    low = _norm(text)
    found: dict[str, list[str]] = {}
    for code, words in alias_map.items():
        hits = [w for w in words if _alias_hit(w, low)]
        if hits:
            found[code] = hits
    return found


def detect_keywords(text: str, keywords: list[str]) -> list[str]:
    # 별칭과 같은 단어 경계 규칙을 쓴다 — 'mic' ⊂ che(mic)al, 'dea' ⊂ m(dea) 오검출 방지
    low = _norm(text)
    return [k for k in keywords if _alias_hit(k, low)]


# "균열은 관찰되지 않음" 같은 부정 소견을 긍정 소견으로 오인하지 않기 위한 처리
NEGATION = re.compile(
    r"(없음|없었|없다|없으며|없으나|없는|없어|없고|아님|아니|않음|않았|않으며|않고|않는다|미검출|"
    r"미발견|미확인|미관찰|무결함|이상\s*없|특이사항\s*없|양호|정상)")


# 한 문장 안에서도 "감육은 경미하며 벌징은 없음"처럼 긍정·부정 절이 섞이므로
# 마침표뿐 아니라 쉼표와 한국어 연결어미(~며 / ~지만 / ~으나)에서도 절을 나눈다.
# 국내 보고서는 마침표 없이 "~됨 / ~임 / ~음" 으로 문장을 끝내고 항목을 "- □ ○ ①" 로
# 나열한다. 여기서 끊지 않으면 한 항목의 "Leak 없음" 이 같은 절의 "두께감소" 까지
# 부정으로 삼킨다(실제로 IRIS 40% 감육이 통째로 사라졌다).
CLAUSE_SPLIT = re.compile(
    r"[.。\n;,]|(?<=며)\s+|(?<=지만)\s+|(?<=으나)\s+|(?<=하나)\s+|"
    r"(?<=[됨임음])\s+|\s+[-–—□■○●◦*·•▶]\s*|[①②③④⑤⑥⑦⑧⑨⑩]")


def split_clauses(text: str) -> list[tuple[str, bool]]:
    """문장·절을 쪼개고 각각이 부정 서술인지 표시한다."""
    parts = CLAUSE_SPLIT.split(text or "")
    out = []
    for p in parts:
        p = p.strip()
        if p:
            out.append((p, bool(NEGATION.search(p))))
    return out


# 유동이 가속되는 형상부. 여기에 국부감육이 겹치면 유동 구동 손상을 의심한다.
FLOW_GEOM_RX = re.compile(
    r"(엘보|elbow|곡관|벤드|\bbend\b|\btee\b|티\s*(부|이음|충돌)|분기부|"
    r"레듀서|reducer|축소부|확대부|오리피스|orifice|"
    r"노즐\s*(정면|입구)|충돌부|impingement|extrados|곡관\s*외측|"
    r"밸브\s*(하류|후단)|제어밸브\s*(하류|후단)|"
    r"입구\s*단|inlet\s*end|배플|baffle)", re.I)
FLOW_THIN_RX = re.compile(
    r"(국부\s*(적?\s*)?(두께\s*)?(감소|감육|박육)|국소\s*감육|부분\s*감육|"
    r"집중\s*감육|두께\s*감소|감육|박육|관통|천공|부식\s*(?:손상|발생))", re.I)


def detect_flow_local_thin(positive: str) -> list[str] | None:
    """'유동 형상부'와 '국부 감육'이 함께 나오면 유동 구동 국부감육으로 본다.

    한 단어로 표현되지 않는 개념이라 별칭 사전으로는 잡히지 않는다.
    실제 코퍼스에서 이 패턴이 문서의 11%에 나타나고, 그중 6할은 검사원이
    침식을 명시하지 않아 손상기구가 유체 기반 후보에 가려진다."""
    g = FLOW_GEOM_RX.search(positive)
    t = FLOW_THIN_RX.search(positive)
    if g and t:
        return [g.group(0), t.group(0)]
    return None


# 감육 표현이 전면인지 국부인지 **명시하는** 수식.
# 국내 검사보고서의 "두께감소율 89.2%" 는 RT 로 최소두께를 잰 국부값인데,
# 수식 없는 '감육/두께감소' 를 전면으로만 읽으면 CUI 같은 국부 기구가 형태
# 배점에서 부당하게 밀린다(실제로 대기부식이 CUI 를 이겼다).
GENERAL_QUALIFIER = re.compile(
    r"(전면|전반|전체|균일|일반부식|uniform|general\s+(?:corrosion|thinning|loss))")
LOCAL_QUALIFIER = re.compile(
    r"(국부|국소|부분|집중|local|pit|공식|홈|groov|특정\s*(?:부위|지점)|"
    r"최소\s*두께|측정\s*최소)")


def resolve_thinning(present: dict, positive: str) -> None:
    """감육의 전면·국부 모호성을 문맥으로 정리한다 (present 를 제자리 수정).

    수식이 없으면 둘 다 후보로 남긴다 — 그것이 실제 정보 상태다.
    수식이 있으면 그쪽만 남긴다."""
    if "GENERAL_THIN" not in present and "LOCAL_THIN" not in present:
        return
    g = bool(GENERAL_QUALIFIER.search(positive))
    l = bool(LOCAL_QUALIFIER.search(positive))
    if g and not l:
        present.pop("LOCAL_THIN", None)
        return
    if l and not g:
        # 국부가 명시됐는데 '감육' 때문에 전면이 잡혔다면 전면을 뺀다
        present.pop("GENERAL_THIN", None)
        return
    # 수식이 없거나 둘 다 있으면 양쪽 모두 후보로 둔다
    if "GENERAL_THIN" in present and "LOCAL_THIN" not in present:
        present["LOCAL_THIN"] = present["GENERAL_THIN"]
    elif "LOCAL_THIN" in present and "GENERAL_THIN" not in present:
        present["GENERAL_THIN"] = present["LOCAL_THIN"]


# 보온 외장재(알루미늄·아연도금 강판·스테인리스 자켓)는 배관 재질도 유체도 아니다.
# 그대로 두면 알루미늄이 재질로 잡혀 CUI 가 재질 게이트에서 배제되고, '아연도금' 이
# 용융금속 환경으로 읽혀 LME 가 후보에 오른다(실제로 둘 다 났다).
CLADDING_RX = re.compile(
    r"(알루미늄|aluminum|aluminium|\bal\.?|아연\s*도금\s*(?:강판|철판)?|"
    r"galvani[sz]ed?(?:\s*steel)?|스테인리스|stainless|\bsus\b|\bsts\b)\s*"
    r"(?:재질\s*의?\s*)?(?:보온\s*|보냉\s*)?"
    r"(?:자켓|자케팅|외장재?|외피|jacket(?:ing)?|cladding|sheet|시트|판|cover)", re.I)

# "부식손상 심함", "내부부식 발생" 처럼 형태를 특정하지 않은 부식 서술. 금속이 줄었다는
# 뜻이므로 전면·국부 감육 양쪽의 후보로 둔다 — 아무 형상도 잡히지 않으면 감육 소견이
# 균열 기구와 감육 기구를 전혀 가르지 못한다.
CORROSION_GENERIC = re.compile(
    r"(부식\s*(?:손상|발생|확인|진행|심함|심한|됨|된)|(?:내부|외부|내면|외면)\s*부식|"
    r"부식(?:이|으로|에\s*의한)\s|corrosion|corroded|발청)", re.I)
THIN_OR_CRACK = {"GENERAL_THIN", "LOCAL_THIN", "CRACK", "CRACK_WELD", "CRACK_BRANCH",
                 "CRACK_IG", "CRACK_TG"}


def parse_observation(text: str) -> dict:
    """검사 소견에서 형상·설비·재질·유체 단서를 추출한다 (부정문 분리)."""
    text = CLADDING_RX.sub(" ", text or "")
    clauses = split_clauses(text)
    positive = " ".join(c for c, neg in clauses if not neg)
    negative = " ".join(c for c, neg in clauses if neg)

    absent = detect(negative, MORPHOLOGY_ALIAS)
    present = detect(positive, MORPHOLOGY_ALIAS)
    # 같은 형상이 긍정·부정 양쪽에 나오면 긍정을 우선한다
    absent = {k: v for k, v in absent.items() if k not in present}

    if not (present.keys() & THIN_OR_CRACK):
        m = CORROSION_GENERIC.search(positive)
        if m:
            present["GENERAL_THIN"] = [m.group(0)]
            present["LOCAL_THIN"] = [m.group(0)]

    resolve_thinning(present, positive)

    flow = detect_flow_local_thin(positive)
    if flow and "FLOW_LOCAL_THIN" not in present:
        present["FLOW_LOCAL_THIN"] = flow

    return {
        "morphology": present,
        "morphology_absent": absent,
        # 설비·재질은 부정 서술의 영향을 거의 받지 않으므로 전문에서 추출
        "equipment": detect(text, EQUIPMENT_ALIAS),
        "material": drop_consumable_materials(detect(text, MATERIAL_ALIAS), text),
        # 유체·환경은 부정 서술에 영향을 받는다.
        # "외부부식없이 양호" 를 대기 환경으로 읽으면 대기부식·CUI가 잘못 올라온다.
        "fluid": detect(positive, FLUID_ALIAS),
    }


# 소견에 나오는 '알루미늄'은 설비 재질이 아니라 **보온 외장재·임시조치 자재**인 경우가 많다.
# "aluminum foil tape로 긴급 조치", "알루미늄 외장재 손상" 을 재질 AL 로 읽으면 CUI 가
# 재질 게이트로 배제된다(실제로 배제됐다 — 탄소강 배관의 CUI 문서였다).
_AL_CONSUMABLE = re.compile(
    r"(?:alumin(?:i)?um|알루미늄|\bal\b)[\s\-]*(?:foil|tape|jacket(?:ing)?|sheet|clad(?:ding)?|"
    r"wrap|cover|호일|포일|테이프|외장(?:재)?|재킷|자켓|시트|판|덮개|피복)", re.I)
_AL_ANY = re.compile(r"alumin(?:i)?um|알루미늄|\bal\b", re.I)


def drop_consumable_materials(found: dict, text: str) -> dict:
    """소견 텍스트에서 뽑은 재질 중 자재·외장재 문맥의 알루미늄을 뺀다 (제자리 수정 후 반환)."""
    if "AL" in found and _AL_CONSUMABLE.search(text):
        # 외장재 문맥이 아닌 알루미늄 언급이 하나라도 있으면 남긴다
        stripped = _AL_CONSUMABLE.sub(" ", text)
        if not _AL_ANY.search(stripped) and not any(w.isdigit() for w in found["AL"]):
            found.pop("AL")
    return found


# ------------------------------------------------------------------ 게이트
def material_gate(dm: dict, materials: list[str]) -> tuple[bool, str]:
    if not materials:
        return True, "재질 미입력 — 재질 조건 판단 보류"
    if "ALL" in dm["materials"]:
        return True, "전 재질 대상 손상기구"
    hit = [m for m in materials if m in dm["materials"]]
    if hit:
        return True, f"재질 일치: {', '.join(MATERIAL[m] for m in hit)}"
    # 소견에 내화물만 언급되고 금속 재질이 없으면 '재질 미입력' 과 같다. 여기서 배제하면
    # 내화물 라이닝 설비의 금속 손상기구가 전부 사라진다(CUI 14건이 그렇게 배제됐다).
    if not [m for m in materials if m not in NON_METAL]:
        return True, "금속 재질 미입력(내화물만 언급) — 재질 조건 판단 보류"
    return False, ("재질 불일치 — 이 손상기구는 "
                   f"{', '.join(MATERIAL[m] for m in dm['materials'])} 에서만 발생")


def temp_gate(dm: dict, temp_c: float | None) -> tuple[bool, str, bool]:
    """(통과여부, 사유, 경계여부)"""
    rng = dm["temp_c"]
    if temp_c is None:
        return True, "운전온도 미입력 — 온도 조건 판단 보류", False
    if not rng:
        return True, "온도 조건 없는 손상기구", False
    lo, hi = rng
    if lo is None and hi is None:
        return True, "온도 조건이 정량화되지 않음 (조건부)", False

    soft = bool(dm.get("temp_soft"))
    if lo is not None and temp_c < lo:
        margin = lo * TEMP_MARGIN if lo > 0 else 15
        if temp_c >= lo - margin:
            return True, f"온도 {temp_c}℃ — 하한 {lo}℃ 경계 (여유범위 내)", True
        if soft:
            return (True, f"온도 {temp_c}℃ 는 발생 하한 {lo}℃ 미만이나, "
                    "국부·간헐 조건에서 발생 가능해 배제하지 않음", True)
        return False, f"온도 {temp_c}℃ 가 발생 하한 {lo}℃ 미만", False
    if hi is not None and temp_c > hi:
        margin = abs(hi) * TEMP_MARGIN if hi else 15
        if temp_c <= hi + margin:
            return True, f"온도 {temp_c}℃ — 상한 {hi}℃ 경계 (여유범위 내)", True
        if soft:
            return (True, f"온도 {temp_c}℃ 는 발생 상한 {hi}℃ 초과이나, "
                    "표면·국부 온도가 달라 배제하지 않음", True)
        return False, f"온도 {temp_c}℃ 가 발생 상한 {hi}℃ 초과", False
    if dm.get("temp_steep") and lo is not None and lo > 0 and temp_c < lo * 1.25:
        # 크리프처럼 온도 민감도가 매우 큰 기구(12℃ 상승에 수명 1/2)는 하한 근처에서
        # 진행이 매우 느리다. 또 KB 의 하한은 탄소강 값(최소치)이라 다른 재질은 더 높다.
        return (True, f"온도 {temp_c}℃ — 하한 {lo}℃ 를 조금 넘는 수준. 온도 민감도가 커서 "
                "하한 근처에서는 진행이 느림 (경계)", True)
    return True, f"온도 {temp_c}℃ 가 발생 구간 {_range_str(rng)} 에 해당", False


def _range_str(rng) -> str:
    if not rng:
        return "온도 무관"
    lo, hi = rng
    if lo is not None and hi is not None:
        return f"{lo}~{hi}℃"
    if lo is not None:
        return f"{lo}℃ 이상"
    if hi is not None:
        return f"{hi}℃ 이하"
    return "조건부"


# ------------------------------------------------------------------ 채점
def score_dm(dm: dict, case: dict, parsed: dict) -> dict | None:
    """한 손상기구에 대해 점수와 근거를 계산한다. 제외되면 excluded 로 표시."""
    evidence: list[str] = []
    score = 0.0

    ok, why = material_gate(dm, case["materials"])
    if not ok:
        return {"dm": dm, "excluded": True, "reason": why}
    if case["materials"] and ("ALL" in dm["materials"] or
                             any(m in dm["materials"] for m in case["materials"])):
        # C-0.5Mo 는 탄소강과 Cr-Mo 저합금강 사이의 한 등급이다(build_kb 가 CS+LAS 기구에 자동으로 넣는다).
        # 목록 폭을 셀 때 따로 세면 황화 부식(6종)이 7종이 되어 전 재질 취급을 받는다.
        fam = set(dm["materials"])
        n_metal = len([m for m in fam if m not in NON_METAL and not (m == "CMo" and fam & {"CS", "LAS"})])
        if "ALL" not in dm["materials"] and n_metal < BROAD_MATERIAL_N:
            score += W_MATERIAL
            evidence.append(f"[재질 +{W_MATERIAL}] {why}")
        else:
            score += W_MATERIAL * 0.4
            evidence.append(f"[재질 +{W_MATERIAL * 0.4:.0f}] {why}"
                            + ("" if "ALL" in dm["materials"]
                               else " — 대상 재질이 넓어 재질로는 좁혀지지 않음"))

    ok, why, borderline = temp_gate(dm, case["temp_c"])
    if not ok:
        return {"dm": dm, "excluded": True, "reason": why}
    rng = dm["temp_c"]
    has_bounds = bool(rng) and (rng[0] is not None or rng[1] is not None)
    if case["temp_c"] is not None and has_bounds:
        gain = W_TEMP * (0.4 if borderline else 1.0)
        score += gain
        evidence.append(f"[온도 +{gain:.0f}] {why}")
    elif case["temp_c"] is not None:
        # 온도 조건이 없는 기구도 그 온도와 '모순되지 않는다'. 재질 ALL 과 같은 비율의
        # 중립 점수를 준다 — 0점을 주면 온도가 입력된 모든 사례에서 열피로·기계피로·
        # 침식 같은 기구가 온도 구간을 가진 기구에 구조적으로 밀린다.
        gain = W_TEMP * 0.4
        score += gain
        evidence.append(f"[온도 +{gain:.0f}] {why} — 온도로는 좁혀지지 않음")

    # 유체·환경. 필수 환경이 있는 손상기구에서 환경이 어긋나면 결정적 감점이므로
    # 가점이 아니라 배수(factor)로 처리한다.
    fluid_factor = 1.0
    dm_fluids = [f for f in dm["fluids"] if f != "NONE"]
    case_fluids = case["fluids"]
    # NONE 이 들어 있으면 환경 무관 기구다. 함께 나열된 유체는 '대표적으로 보이는 곳'
    # (열피로의 증기계통 등)일 뿐 필수 조건이 아니다. 이를 필수로 읽으면 증기 아닌
    # 사례 전부가 ×0.3 을 맞는다 — 열피로가 검사원 44건 중 0건 1순위였던 이유다.
    env_free = "NONE" in dm["fluids"] or not dm_fluids
    if env_free:
        hit = [f for f in case_fluids if f in dm_fluids]
        if hit:
            gain = W_FLUID * 0.75
            score += gain
            evidence.append(f"[유체 +{gain:.0f}] 대표 환경 일치(필수 조건은 아님): "
                            + ", ".join(FLUID[f] for f in hit))
        else:
            # 유체 가점이 없다는 이유로 구조적으로 밀리지 않도록 중립 점수를 준다.
            neutral = W_FLUID * 0.45
            score += neutral
            evidence.append(f"[유체 +{neutral:.0f}] 환경 무관 (기계적·열적 요인) — 유체로는 배제되지 않음")
    elif not case_fluids:
        # 유체를 모르면 유체 축은 정보가 없다. 환경 무관 기구가 받는 중립 점수를 똑같이
        # 주고, 필수 환경이 확인되지 않은 만큼만 조금 깎는다. 예전엔 중립 점수 없이
        # ×0.85 만 걸어서, 유체가 빠진 문서(전체의 1/3)에서 취성파괴·캐비테이션 같은
        # 환경 무관 기구가 구조적으로 1순위를 차지했다.
        neutral = W_FLUID * 0.45
        score += neutral
        fluid_factor = 0.85
        evidence.append(f"[유체 +{neutral:.0f}, ×0.85] 유체 미입력 — 필수 환경("
                        + ", ".join(FLUID[f] for f in dm_fluids) + ") 확인 필요")
    else:
        hit = [f for f in case_fluids if f in dm_fluids]
        if hit:
            score += W_FLUID
            evidence.append(f"[유체 +{W_FLUID}] 환경 일치: "
                            + ", ".join(FLUID[f] for f in hit))
        else:
            fluid_factor = 0.3
            evidence.append("[유체 ×0.3] 입력 환경이 이 손상기구의 필수 환경("
                            + ", ".join(FLUID[f] for f in dm_fluids)
                            + ")과 불일치 — 해당 환경이 실제로 없는지 확인 필요")

    # 설비
    if case["equipment"]:
        hit = [e for e in case["equipment"] if e in dm["equipment"]]
        if hit:
            score += W_EQUIP
            evidence.append(f"[설비 +{W_EQUIP}] 대표 발생 설비: "
                            + ", ".join(EQUIPMENT[e] for e in hit))

    # 손상 형상 (검사 소견에서 추출)
    obs_morph = {k: v for k, v in parsed["morphology"].items() if k not in OUTCOME_MORPH}
    m_hits = [c for c in dm["morphology"] if c in obs_morph]
    # "부식손상" 같은 모호한 서술은 전면·국부 양쪽에 **같은 표현**으로 올라간다. 그건
    # 근거 하나다 — 둘 다 목록에 가진 기구가 +28, 하나만 가진 기구가 +14 를 받으면
    # 근거 하나를 두 번 세는 셈이다(대기부식이 이걸로 CUI 를 이겼다).
    if ("GENERAL_THIN" in m_hits and "LOCAL_THIN" in m_hits
            and obs_morph["GENERAL_THIN"] == obs_morph["LOCAL_THIN"]):
        m_hits.remove("GENERAL_THIN")
    morph_factor = 1.0
    if m_hits:
        gain = min(len(m_hits) * W_MORPH, W_MORPH_MAX)
        score += gain
        detail = "; ".join(f"{MORPHOLOGY[c]}(\"{obs_morph[c][0]}\")" for c in m_hits)
        evidence.append(f"[형상 +{gain}] 소견과 일치: {detail}")
    elif obs_morph and dm["morphology"] and not (
            obs_morph.keys() & THIN_FAMILY and set(dm["morphology"]) & THIN_FAMILY):
        # 감육 소견에 균열 기구가, 균열 소견에 감육 기구가 재질·유체 점수만으로
        # 올라오지 않도록 한다(염화물 SCC 가 '부식손상' 소견에서 1순위였다).
        morph_factor = MORPH_MISMATCH_FACTOR
        evidence.append(f"[형상 ×{MORPH_MISMATCH_FACTOR}] 소견의 손상 형태("
                        + ", ".join(MORPHOLOGY[c] for c in list(obs_morph)[:3])
                        + ")가 이 기구의 형태 목록에 없음")

    # 소견에서 명시적으로 '없다'고 한 형상이 이 손상기구의 특징이면 감점
    absent = parsed.get("morphology_absent", {})
    a_hits = [c for c in dm["morphology"] if c in absent]
    if a_hits:
        loss = min(len(a_hits) * 10, 20)
        score -= loss
        evidence.append(f"[형상 -{loss}] 소견에서 없다고 기술된 특징: "
                        + ", ".join(MORPHOLOGY[c] for c in a_hits))

    # 고유 키워드
    kw_hits = detect_keywords(case["text"], dm["keywords"])
    if kw_hits:
        gain = min(len(kw_hits) * W_KEYWORD, W_KEYWORD_MAX)
        score += gain
        evidence.append(f"[키워드 +{gain}] 소견 내 표현: {', '.join(kw_hits[:6])}")

    # 이종금속 접합부에서만 생기는 기구(DMW·갈바닉). 소견에 이종금속·재질 변경부 언급이
    # 없으면 그 구성 자체가 확인되지 않은 것이다 — 'Leak' 한 단어로 DMW 가 1순위에
    # 오르던 것을 막고, 'SUS304 에서 A53 Spec Break' 같은 서술은 올린다.
    if dm.get("dissimilar"):
        ev = DISSIMILAR_RX.search(case["text"])
        if ev:
            # 이종금속 조합이 확인되면 이 기구의 '재질 조건'이 충족된 것이다 — 재질 ALL 로
            # 받는 7점이 아니라 재질 일치와 같은 크기로 준다.
            score += W_MATERIAL
            evidence.append(f"[이종금속 +{W_MATERIAL}] 이종금속 조합 확인(재질 조건 충족): "
                            f"\"{ev.group(0).strip()}\"")
        else:
            score *= DISSIMILAR_FACTOR
            evidence.append(f"[이종금속 ×{DISSIMILAR_FACTOR}] 이 기구는 이종금속 접합부에서만 "
                            "생긴다 — 소견에 이종금속·재질 변경부 언급이 없음")

    # 유동 조건이 정의인 기구(캐비테이션·침식). DMW 의 이종금속 규칙과 같은 원리 —
    # 소견에 유동 형상부·침식 패턴·관련 키워드가 하나도 없으면 그 조건이 확인되지 않은
    # 것이다. 유체를 모르는 '부식손상' 소견마다 캐비테이션이 1순위에 오르던 것을 막는다.
    if dm.get("needs_context") and not kw_hits and not (set(m_hits) & FLOW_EVIDENCE):
        score *= CONTEXT_FACTOR
        evidence.append(f"[유동 근거 ×{CONTEXT_FACTOR}] 이 기구는 유동·압력강하 조건에서 생긴다 — "
                        "소견에 유동 형상부·침식 패턴·관련 표현이 없음")

    # 외면 전용 기구(대기부식·CUI)에 내면 손상 소견. 환경 불일치와 같은 크기로 깎는다.
    dm_fl = set(dm["fluids"]) - {"NONE"}
    if dm_fl and dm_fl <= EXTERNAL_ONLY_FLUIDS and "AIR_ATM" in dm_fl:
        txt = case["text"]
        if INTERNAL_RX.search(txt) and not EXTERNAL_RX.search(txt):
            fluid_factor = min(fluid_factor, SURFACE_MISMATCH_FACTOR)
            evidence.append(f"[면 ×{SURFACE_MISMATCH_FACTOR}] 소견이 내면 손상인데 이 기구는 "
                            "외면(대기측)에서만 생긴다")

    score *= fluid_factor * morph_factor

    # 잠재성(육안·일반 NDE 비검출) 기구 보정. 조직검사·경도 같은 실험실 근거가 없으면
    # 이 기구는 확인된 바 없다. 예전에는 '육안' 단어가 있을 때만 감점해서 "MT 결과
    # 균열" 만 적힌 소견에서 흑연화가 1순위에 올랐다 — MT 도 조직 변화는 보지 못한다.
    if dm.get("latent"):
        if not LAB_HINT.search(case["text"]):
            score *= LATENT_FACTOR
            evidence.append(
                f"[잠재성 x{LATENT_FACTOR}] 이 기구는 육안·일반 NDE로 확인되지 않는다 — "
                "소견에 조직검사·경도 근거가 없으므로 순위를 낮춤 (확인 시 재평가)")

    pct = max(0.0, min(100.0, score / MAX_SCORE * 100))
    return {
        "dm": dm,
        "excluded": False,
        "score": round(pct, 1),
        "raw": round(score, 1),
        "evidence": evidence,
        "morph_hits": m_hits,
        "kw_hits": kw_hits,
    }


def confidence(score: float, evidence: list[str]) -> str:
    has_morph = any(e.startswith("[형상") for e in evidence)
    if score >= 60 and has_morph:
        return "높음"
    if score >= 40:
        return "보통"
    if score >= 22:
        return "낮음 (참고)"
    return "매우 낮음"


# ------------------------------------------------------------------ 판정
def screen(case: dict, kb: list[dict] | None = None, top: int = 8) -> dict:
    """case = {text, equipment[], materials[], fluids[], temp_c, pressure, year, tag}"""
    kb = kb or load_kb()
    case = normalize_case(case)
    parsed = parse_observation(case["text"])

    scored, excluded = [], []
    for dm in kb:
        r = score_dm(dm, case, parsed)
        if r is None:
            continue
        if r["excluded"]:
            excluded.append(r)
        else:
            scored.append(r)

    # 동점이면 고유 근거(키워드·형상)가 많은 쪽을 앞세운다 — KB 나열 순서가 순위를
    # 정하게 두지 않는다(크리프가 열피로를 36.0 동점에서 순서만으로 앞섰다).
    scored.sort(key=lambda r: (-r["score"], -len(r["kw_hits"]), -len(r["morph_hits"])))
    ranked = [r for r in scored if r["score"] > 0][:top]

    # 상위 후보들이 서로 감별해야 할 조합
    top_ids = {r["dm"]["id"] for r in ranked}
    differentials = []
    for r in ranked:
        for c in r["dm"]["confuse_with"]:
            if c in top_ids and (c, r["dm"]["id"]) not in [
                    (a, b) for a, b, _ in differentials]:
                other = next(x for x in kb if x["id"] == c)
                differentials.append((r["dm"]["id"], c,
                                      f"{r['dm']['title_ko']} ↔ {other['title_ko']}"))

    # 확인이 필요한 검사·데이터
    todo_nde, todo_data = [], []
    for r in ranked[:4]:
        for n in r["dm"]["nde"]:
            if n not in todo_nde:
                todo_nde.append(n)
    if case["temp_c"] is None:
        todo_data.append("운전온도(금속온도) — 온도 게이트를 적용하지 못했습니다")
    if not case["materials"]:
        todo_data.append("재질 (자재사양서 또는 PMI 결과) — 재질 게이트를 적용하지 못했습니다")
    if not case["fluids"]:
        todo_data.append("취급 유체·환경 (공정 조성, 수질/유분 분석값)")
    if not parsed["morphology"]:
        todo_data.append("손상 형상 서술 (감육/공식/균열/블리스터/변형 등 구체적 표현)")

    return {
        "case": case,
        "parsed": {
            "morphology": [{"code": k, "label": MORPHOLOGY[k], "matched": v}
                           for k, v in parsed["morphology"].items()],
            "morphology_absent": [{"code": k, "label": MORPHOLOGY[k], "matched": v}
                                  for k, v in parsed["morphology_absent"].items()],
            "detected_equipment": [{"code": k, "label": EQUIPMENT[k]}
                                   for k in parsed["equipment"]],
            "detected_material": [{"code": k, "label": MATERIAL[k]}
                                  for k in parsed["material"]],
            "detected_fluid": [{"code": k, "label": FLUID[k]}
                               for k in parsed["fluid"]],
        },
        "candidates": [{
            "id": r["dm"]["id"],
            "title_ko": r["dm"]["title_ko"],
            "title_en": r["dm"]["title_en"],
            "abbr": r["dm"]["abbr"],
            "category_ko": r["dm"]["category_ko"],
            "score": r["score"],
            "confidence": confidence(r["score"], r["evidence"]),
            "summary_ko": r["dm"]["summary_ko"],
            "evidence": r["evidence"],
            "key_points": r["dm"]["key_points"],
            "nde": [NDE[n] for n in r["dm"]["nde"]],
            "confuse_with": r["dm"]["confuse_with"],
            "temp_note": r["dm"]["temp_note"],
            "prevention_en": r["dm"]["api571"]["prevention"],
            "inspection_en": r["dm"]["api571"]["inspection"],
        } for r in ranked],
        "excluded": [{
            "id": r["dm"]["id"],
            "title_ko": r["dm"]["title_ko"],
            "reason": r["reason"],
        } for r in excluded],
        "differentials": [{"a": a, "b": b, "label": lbl}
                          for a, b, lbl in differentials],
        "next_checks": {
            "nde": [NDE[n] for n in todo_nde],
            "data": todo_data,
        },
    }


def normalize_case(case: dict) -> dict:
    text = case.get("text", "") or ""
    parsed = parse_observation(text)

    def merge(explicit, detected):
        out = list(explicit or [])
        for code in detected:
            if code not in out:
                out.append(code)
        return out

    return {
        "tag": case.get("tag", ""),
        "text": text,
        "equipment": merge(case.get("equipment"), parsed["equipment"]),
        "materials": merge(case.get("materials"), parsed["material"]),
        "fluids": merge(case.get("fluids"), parsed["fluid"]),
        "temp_c": case.get("temp_c"),
        "pressure": case.get("pressure"),
        "year": case.get("year"),
        "photos": case.get("photos", []),
    }


# ------------------------------------------------------------------ 출력
def render_text(result: dict) -> str:
    c = result["case"]
    out = ["=" * 78,
           "API 571 손상기구 판정 결과",
           "=" * 78, ""]
    out.append(f"설비           : {c['tag'] or '(미지정)'}")
    out.append(f"설비종류       : " + (", ".join(EQUIPMENT[e] for e in c["equipment"]) or "-"))
    out.append(f"재질           : " + (", ".join(MATERIAL[m] for m in c["materials"]) or "-"))
    out.append(f"유체·환경      : " + (", ".join(FLUID[f] for f in c["fluids"]) or "-"))
    out.append(f"운전온도       : " + (f"{c['temp_c']}℃" if c["temp_c"] is not None else "-"))
    out.append(f"운전압력       : " + (str(c["pressure"]) if c["pressure"] else "-"))
    out.append(f"설치년도       : " + (str(c["year"]) if c["year"] else "-"))
    out.append("")
    out.append("검사 소견:")
    out.append("  " + (c["text"] or "(없음)"))
    out.append("")

    morph = result["parsed"]["morphology"]
    out.append("소견에서 인식한 손상 형상: " +
               (", ".join(m["label"] for m in morph) or "인식 실패"))
    absent = result["parsed"].get("morphology_absent") or []
    if absent:
        out.append("소견에서 '없다'고 기술된 형상: " +
                   ", ".join(m["label"] for m in absent))
    out.append("")
    out.append("-" * 78)
    out.append(f"후보 손상기구 ({len(result['candidates'])}건)")
    out.append("-" * 78)

    if not result["candidates"]:
        out.append("  조건에 부합하는 후보가 없습니다. 입력 정보를 보완해 주세요.")
    for i, cand in enumerate(result["candidates"], 1):
        out.append("")
        out.append(f"[{i}] {cand['id']}  {cand['title_ko']} ({cand['abbr']})")
        out.append(f"    점수 {cand['score']}/100   신뢰도: {cand['confidence']}")
        out.append(f"    분류: {cand['category_ko']}")
        out.append(f"    {cand['summary_ko']}")
        out.append("    · 판정 근거")
        for e in cand["evidence"]:
            out.append(f"        - {e}")
        out.append("    · 확인 포인트")
        for k in cand["key_points"]:
            out.append(f"        - {k}")
        out.append("    · 권장 검사: " + ", ".join(cand["nde"]))

    if result["differentials"]:
        out += ["", "-" * 78, "반드시 감별해야 할 조합", "-" * 78]
        for d in result["differentials"]:
            out.append(f"  · {d['label']}  ({d['a']} vs {d['b']})")

    nc = result["next_checks"]
    if nc["nde"] or nc["data"]:
        out += ["", "-" * 78, "추가 확인 항목", "-" * 78]
        if nc["nde"]:
            out.append("  [검사] " + ", ".join(nc["nde"]))
        for d in nc["data"]:
            out.append(f"  [정보] {d}")

    if result["excluded"]:
        out += ["", "-" * 78,
                f"물리적 조건으로 제외된 손상기구 ({len(result['excluded'])}건)",
                "-" * 78]
        for e in result["excluded"][:15]:
            out.append(f"  · {e['id']} {e['title_ko']}: {e['reason']}")
        if len(result["excluded"]) > 15:
            out.append(f"  ... 외 {len(result['excluded']) - 15}건")

    if c["photos"]:
        out += ["", "-" * 78, "첨부 사진", "-" * 78]
        for p in c["photos"]:
            out.append(f"  · {p}")
        out.append("  ※ 사진 판독은 자동화되지 않습니다. 위 후보의 '확인 포인트'를")
        out.append("     기준으로 육안 특징(균열 형태, 스케일 유무, 표면 질감)을 대조하세요.")

    out += ["", "=" * 78,
            "※ 본 결과는 후보를 좁히기 위한 스크리닝입니다.",
            "   최종 판정은 검사원·재료기술자가 조직검사·공정데이터와 함께 확정하십시오.",
            "=" * 78]
    return "\n".join(out)


# ------------------------------------------------------------------ CLI
def _pick(prompt: str, options: dict) -> list[str]:
    print(f"\n{prompt}")
    keys = list(options)
    for i, k in enumerate(keys, 1):
        print(f"  {i:2d}. {options[k]}")
    raw = input("번호 선택 (쉼표로 복수, Enter=건너뜀): ").strip()
    if not raw:
        return []
    out = []
    for tok in raw.split(","):
        tok = tok.strip()
        if tok.isdigit() and 1 <= int(tok) <= len(keys):
            out.append(keys[int(tok) - 1])
    return out


def interactive() -> dict:
    print("=" * 78)
    print("API 571 손상기구 판정 — 검사결과 입력")
    print("=" * 78)
    tag = input("설비 태그 (예: U1-DA2302A): ").strip()
    print("\n검사 소견을 입력하세요. 여러 줄 가능, 빈 줄 두 번이면 종료.")
    lines, blanks = [], 0
    while True:
        ln = input()
        if not ln.strip():
            blanks += 1
            if blanks >= 2 or lines:
                break
            continue
        blanks = 0
        lines.append(ln)
    text = "\n".join(lines)

    eq = _pick("설비종류를 고르세요.", EQUIPMENT)
    mat = _pick("재질을 고르세요.", MATERIAL)
    fl = _pick("취급 유체·환경을 고르세요.", FLUID)

    t = input("\n운전온도(℃, Enter=미입력): ").strip()
    p = input("운전압력(예: 10 barg, Enter=미입력): ").strip()
    y = input("설치년도(Enter=미입력): ").strip()

    return {
        "tag": tag, "text": text, "equipment": eq, "materials": mat, "fluids": fl,
        "temp_c": float(t) if t else None,
        "pressure": p or None,
        "year": int(y) if y.isdigit() else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="API 571 손상기구 판정")
    ap.add_argument("--text", help="검사 소견 (자유 서술)")
    ap.add_argument("--tag", default="", help="설비 태그")
    ap.add_argument("--equipment", nargs="*", default=[], help=f"설비코드 {list(EQUIPMENT)}")
    ap.add_argument("--material", nargs="*", default=[], help=f"재질코드 {list(MATERIAL)}")
    ap.add_argument("--fluid", nargs="*", default=[], help=f"유체코드 {list(FLUID)}")
    ap.add_argument("--temp", type=float, default=None, help="운전온도 ℃")
    ap.add_argument("--pressure", default=None, help="운전압력")
    ap.add_argument("--year", type=int, default=None, help="설치년도")
    ap.add_argument("--photo", nargs="*", default=[], help="첨부 사진 경로")
    ap.add_argument("--json", help="입력 JSON 파일")
    ap.add_argument("--out", help="결과 JSON 저장 경로")
    ap.add_argument("--top", type=int, default=8, help="후보 개수 (기본 8)")
    args = ap.parse_args()

    if args.json:
        with open(args.json, encoding="utf-8") as f:
            case = json.load(f)
    elif args.text:
        case = {
            "tag": args.tag, "text": args.text,
            "equipment": args.equipment, "materials": args.material,
            "fluids": args.fluid, "temp_c": args.temp,
            "pressure": args.pressure, "year": args.year, "photos": args.photo,
        }
    else:
        case = interactive()

    result = screen(case, top=args.top)
    print()
    print(render_text(result))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(f"\n결과 저장: {args.out}")


if __name__ == "__main__":
    main()
