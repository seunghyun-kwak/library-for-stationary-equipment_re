# -*- coding: utf-8 -*-
"""용접 보수 시 확인 항목 — 표준·사내 HTC Spec 조항(citations.CITES)을 근거로 붙인다.

NCR_Audit 초안(ncr_draft.py)과 API571_KB 초안(API571_KB/src/ncr_draft.py, FMS 앱) 이 같이 쓴다.
입력 c 의 키: title, findings, temp_action, repair_method, fluid, line_no (모두 선택).
"""
from __future__ import annotations

import re

import citations as CIT


WELD_HIT = re.compile(r"용접|weld|육성|오버레이|overlay|덧판|패치|patch|슬리브|sleeve|"
                      r"삽입판|insert\s*plate|build\s*-?up", re.I)


def weld_repair_notes(c: dict, eq_code: str) -> list[dict]:
    """용접 보수가 대책 후보일 때 확인할 항목 (근거 포함).

    입력 문장에 용접·육성·덧판·슬리브 같은 말이 있거나 균열·누설로 용접 보수가
    예상될 때만 낸다. 배관(PIPE)은 HTC-PI-201E/303E·API 570, 그 밖의 설비는
    HTC-ME-101E/123E·API 510 을 근거로 쓴다."""
    text = " ".join(str(c.get(k, "")) for k in
                    ("title", "findings", "temp_action", "repair_method"))
    crack = bool(re.search(r"균열|crack|크랙", text, re.I))
    leak = bool(re.search(r"누설|누출|leak|관통|pin\s*hole|핀홀", text, re.I))
    if not (WELD_HIT.search(text) or crack or leak):
        return []
    pipe = eq_code == "PIPE" or bool(c.get("line_no"))
    fluid = f"{c.get('fluid', '')} {text}"
    C = CIT.CITES
    out = [{"item": "보수 공법을 PCC-2 Article 로 특정(삽입판 2.1 / 외면 덧살 2.2 / "
                    "슬리브 2.6 / 육성 2.11 / 덧판 2.12 / 결함 제거 3.4)",
            "cite": C["WELD_REPAIR_OPTIONS"]}]
    if crack:
        out += [
            {"item": "운전 중 생긴 균열은 원인 규명 후 용접 — 진동·열피로·환경균열 여부",
             "cite": C["API570_CRACK_CONSULT"]},
            {"item": "균열부에는 덧살·육성 보강 불가 → 결함을 파내고(Art. 3.4) 잔여두께로 "
                     "판단", "cite": C["PCC2_OVERLAY_EXT"]},
            {"item": "결함 제거 후 잔여두께가 최소두께 이상이면 3:1 로 다듬고, 미달이면 "
                     "용접으로 메우거나 FFS 평가", "cite": C["PCC2_EXCAVATE"]},
        ]
    if re.search(r"육성|오버레이|overlay|build\s*-?up|감육|thinning", text, re.I) \
            and not crack:
        out.append({"item": "감육부 육성은 감육에만 적용, 육성+모재 두께 ≥ 최소두께, "
                            "감육 원인 대책을 함께 기재", "cite": C["PCC2_BUILDUP"]})
    if pipe and (leak or re.search(r"슬리브|sleeve", text, re.I)):
        out.append({"item": "누설부는 Type B 슬리브(양 끝 필렛 용접)만 가능, 용접 전 누설 "
                            "격리", "cite": C["PCC2_SLEEVE"]})
    if re.search(r"덧판|패치|patch", text, re.I):
        out.append({"item": "필렛 덧판은 임시보수 — 설계온도 345℃ 이하, 손상기구 확정, "
                            "덧판 위 덧판 금지",
                    "cite": C["PCC2_PATCH"]})
        if pipe:
            out.append({"item": "배관 덧판은 국부 손상·SMYS 40ksi 이하·FFS 합격일 때만",
                        "cite": C["API570_PATCH_TEMP"]})
        else:
            out.append({"item": "용기 덧판은 균열 전파가 없다고 판단될 때만, 검사원·"
                                "기술자 승인", "cite": C["API510_PATCH"]})
    if pipe:
        out += [
            {"item": "예열: 사내 기준 탄소강 19mm 이상 60℃ 이상, 기온 5℃ 이하 40℃ 이상, "
                     "P-4 150~300℃, P-5 200~350℃", "cite": C["HTC_PI_PREHEAT"]},
            {"item": "SR(PWHT): 사내 기준 탄소강 24B 이하 19mm 이상·24B 초과 38mm 이상"
                     "이면 600~650℃ — B31.3 2020 면제보다 사내 기준 우선",
             "cite": C["HTC_PI_SR"]},
            {"item": "원래 PWHT 한 배관은 보수 후에도 PWHT, 국부 PWHT 는 환경균열 "
                     "방지용이 아님", "cite": C["API570_PREHEAT_PWHT"]},
            {"item": "SR 후 HAZ 경도 확인(탄소강 220HB 이하)",
             "cite": C["HTC_PI_HARDNESS"]},
            {"item": "보수 용접부 RT 불합격 시 확대 검사(양옆 2개소 → 같은 용접사 50% "
                     "→ 100%)", "cite": C["HTC_PI_RT_EXPAND"]},
        ]
    else:
        out += [
            {"item": "최종 PWHT 후 용접은 승인 필요 — PWHT 이력 확인 후 재PWHT 여부 결정",
             "cite": C["HTC_VESSEL_PWHT"]},
            {"item": "국부 PWHT 조건(예열 150℃, 2t 범위, 열전대 2개 이상)과 PWHT 대안의 "
                     "야금 검토", "cite": C["API510_PWHT"]},
            {"item": "용접부 육안 합격 기준(균열 불허, 언더컷 0.3mm, 오버랩 1.5mm)과 "
                     "FCAW 금지 조건", "cite": C["HTC_VESSEL_WELD_VT"]},
        ]
    if re.search(r"h2s|황화수소|sour|사워", fluid, re.I):
        out.append({"item": "습성 H2S 설비 — PWHT 필수, 용접부 200HB 이하",
                    "cite": C["HTC_SOUR_PWHT"]})
    if re.search(r"아민|amine|mea|dea|mdea", fluid, re.I):
        out.append({"item": "아민 설비 — PWHT 필수(595~650℃), 200HB 이하",
                    "cite": C["HTC_AMINE_PWHT"]})
    if re.search(r"가성|caustic|naoh|수산화나트륨|sodium\s*hydroxide", fluid, re.I):
        out.append({"item": "가성 설비 — NACE caustic soda 선도로 PWHT 여부 판단",
                    "cite": C["HTC_CAUSTIC_PWHT"]})
    return out
