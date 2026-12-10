# -*- coding: utf-8 -*-
"""신규 검사결과 -> NCR(보수작업 요청서) 초안 생성.

기존 NCR 244건을 분석해 얻은 표준 양식·서술 구조에 맞추고,
추정원인은 API 571 판정 엔진의 후보를, 대책은 코드·사내스펙 근거와 함께 제시한다.

설계 원칙
  1) **없는 내용을 지어내지 않는다.** 입력에 없는 항목은 `(확인 필요: …)` 로 남겨
     작성자가 채우게 한다. 특히 원인·대책은 후보와 근거만 제시하고 확정하지 않는다.
  2) 코드 인용은 `citations.py` 에 실제 문서로 확인해 등록한 것만 쓴다.
  3) 기존 NCR에서 반복적으로 빠지던 항목(격리 가능 여부, 유체, 잔여수명,
     영구보수 시점, 시계방향 위치)을 초안 단계에서 물어본다.

사용법
  python src/ncr_draft.py --json case.json [--out draft.md]
  python src/ncr_draft.py --interactive
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                "API571_KB", "src"))

import citations as CIT
import dm_screener as dm
from ncr_taxonomy import (EQUIP, PLANT, classify_damage, classify_equip,
                          classify_plant, classify_service)
from taxonomy import (EQUIPMENT_ALIAS, FLUID_ALIAS, MATERIAL_ALIAS, MORPHOLOGY,
                      NDE)

KB = dm.load_kb()

# ── 손상기구별 대책 골격 (근거 키는 citations.CITES) ─────────────────
# 대책 문안은 '검토 항목'이지 확정안이 아니다. 작성자가 현장 조건으로 확정한다.
ACTION_TEMPLATE = {
    "4.3.8": {  # 미생물 부식 (MIC)
        "actions": [
            "침적물·슬라임을 채취해 미생물 분석(SRB 등) 의뢰 — 반구형 공식과 "
            "슬라임만으로 확정하지 말고 분석으로 뒷받침",
            "저유속 구간 확인: 유속 1 m/s 미만이면 침적이 시작된다. 부하 저감 "
            "운전 이력과 병렬 계열 절환 이력을 함께 확인",
            "수처리 관리값 재확인 — 잔류염소·살균제 주입량·pH·전도도의 관리 하한 "
            "미달 구간을 운전 기록으로 특정",
            "튜브 세정(기계·화학) 후 ET/IRIS 로 전수 검사, 관통 위험 튜브는 "
            "Plugging 또는 부분 Retubing",
            "재발 방지는 보수가 아니라 유속·수처리 회복이 본체 — 대책에 "
            "운전 조건 조정을 명시",
        ],
        "cites": ["TML", "INSP_INTERVAL", "RETIREMENT_THK", "API570_FFS"],
    },
    "4.3.4": {  # 냉각수 부식
        "actions": [
            "손상 위치를 구분해 기록: 튜브 입구단 난류부 vs 침적물 하부 — "
            "대책이 갈린다(유속 저감 vs 세정·수처리)",
            "냉각수 출구 온도와 프로세스측 온도 확인 (출구 49℃ 초과 시 위험 증가)",
            "수질 이력(경도·알칼리도·전도도·잔류염소)과 스케일 방지제 주입 이력 확인",
            "미생물 관여가 의심되면 MIC(4.3.8)로 감별 — 반구형 공식·슬라임·냄새",
            "튜브 잔여두께 기준으로 Plugging 허용 본수와 열교환 성능 영향 함께 검토",
        ],
        "cites": ["TML", "INSP_INTERVAL", "RETIREMENT_THK", "HX_REPAIR"],
    },
    "4.2.16": {  # 기계적 피로
        "actions": [
            "균열 기점을 찾아 응력집중부를 특정 — 노즐 필렛, 용접 토우, "
            "서포트 용접부, 단면 급변부",
            "파면에 조개무늬(beach mark)가 보이면 사진으로 남길 것 — 피로 확정 근거",
            "하중원을 제거하지 않으면 재발한다: 지지 추가·구속 해제·배관 재정렬 중 "
            "무엇으로 대응할지 대책에 명시",
            "보수 용접만 하는 경우 그 이유와 다음 검사 시점을 함께 기재",
            "환경이 부식성이면 부식피로(4.5.2)로 재분류 — 균열 내 부식생성물 확인",
        ],
        "cites": ["WELD_REPAIR_OPTIONS", "NDE_B313", "INSP_INTERVAL",
                  "API570_FFS"],
    },
    "4.2.9": {  # 열피로
        "actions": [
            "온도 변동 이력을 확보 — 기동·정지 횟수, 급냉·급열 사건, "
            "스팀 트레이싱 단속 이력",
            "구속(anchor·guide) 위치를 확인해 열팽창이 막히는 지점을 특정",
            "균열이 다발이면 표면 전면 PT/MT 로 범위를 확정한 뒤 보수 범위 결정",
            "보수 후 PWHT 적용 여부를 판단하고, 대체 시 그 근거를 남길 것",
            "운전 측 대책(승온·강온 속도 제한)을 함께 제시 — 보수만으로는 재발한다",
        ],
        "cites": ["PWHT_B313", "PWHT_ALT", "NDE_B313", "WELD_REPAIR_OPTIONS"],
    },
    "4.5.2": {  # 부식 피로
        "actions": [
            "균열 내부 부식생성물 유무로 순수 기계적 피로(4.2.16)와 감별 — "
            "단면 시편이 가장 확실",
            "환경 인자(유체·pH·염화물·용존산소)와 반복 하중 인자를 **둘 다** 적을 것 "
            "— 하나만 적으면 대책이 반쪽이 된다",
            "표면 처리(숏피닝·도장·라이닝)로 환경 차단과 압축응력 부여를 검토",
            "재질 상향이 유효한 경우가 많으므로 대안 재질을 함께 제시",
        ],
        "cites": ["WELD_REPAIR_OPTIONS", "NDE_B313", "PMI_SPEC", "API570_FFS"],
    },
    "4.3.11": {  # 탈아연 (황동)
        "actions": [
            "변색부(적동색)와 연질화 구간을 표시하고 경도·조직 확인",
            "황동 튜브는 부분 보수가 어렵다 — Plugging 또는 Retubing 으로 판단",
            "재질 상향 검토: Al-Brass, 90/10 CuNi, Ti 등 (냉각수 수질 조건과 함께)",
            "잔류응력이 있으면 탈아연과 응력부식균열이 함께 나므로 균열검사 병행",
        ],
        "cites": ["PMI_SPEC", "HX_REPAIR", "TML", "INSP_INTERVAL"],
    },
    "4.3.3": {  # CUI
        "actions": [
            "보온재·외장재 해체 범위를 손상 구간 양단으로 확장해 실제 범위를 확정",
            "전처리 후 방식도장 재시공, 보온 재시공 시 겹침·실링(코킹) 보완",
            "수직 구간은 배수가 되도록 마감하고, 링 클램프 타입 등 배수 경로 확보",
            "동일 조건(간헐 운전·이슬점 사이클) 인접 구간 확대 점검",
        ],
        "cites": ["RETIREMENT_THK", "TML", "INSP_INTERVAL"],
    },
    "4.3.2": {  # 대기부식
        "actions": [
            "서포트·클램프 접촉부 들어올려 전면 확인 후 전처리·방식도장",
            "접촉부 물 고임 방지(패드·간극 확보) 조치",
        ],
        "cites": ["RETIREMENT_THK", "TML"],
    },
    "4.2.14": {  # 침식/침식-부식
        "actions": [
            "손상 분포(분기부 직하류 국부 집중 vs 배관 하부 연속) 확인으로 기구 확정",
            "국부 침식이면 형상·유동 개선(엘보 곡률, 분기 각도) 또는 재질 상향 검토",
            "두께 보강·부분교체 시 압력설계두께 재산정",
        ],
        "cites": ["PRESSURE_DESIGN", "RETIREMENT_THK", "NDE_B313"],
    },
    "4.3.6": {  # CO2 부식
        "actions": [
            "응축수 pH·CO2·용존산소 분석으로 기구 확정",
            "중화아민 주입·탈기 등 수질 관리로 계통 전체 대응",
            "배관 하부(6시 방향) 연속 감육 여부를 RT 프로파일로 확인",
        ],
        "cites": ["RETIREMENT_THK", "TML", "INSP_INTERVAL"],
    },
    "4.3.5": {  # 보일러수/복수 부식
        "actions": [
            "용존산소·pH 관리 상태와 탈기기 성능 확인",
            "산소 공식 여부를 육안·RT로 확인",
        ],
        "cites": ["RETIREMENT_THK", "TML"],
    },
    "4.2.15": {  # 캐비테이션
        "actions": [
            "NPSH 여유·제어밸브 차압 확인 후 운전 조건 조정",
            "손상부 재질 상향 또는 형상 변경 검토",
        ],
        "cites": ["PRESSURE_DESIGN"],
    },
    "4.2.17": {  # 진동 피로
        "actions": [
            "지지·거싯 보강으로 진동 응력 저감 (재질 상향은 효과 없음)",
            "소켓 용접부·분기관 균열 여부 PT/MT 확인",
            "진동원(회전기기·맥동) 제거 또는 저감 검토",
        ],
        "cites": ["NDE_B313", "PRESSURE_DESIGN"],
    },
    "4.2.18": {  # 내화물
        "actions": [
            "탈락·박리 범위 확정 후 부정형 몰타르 또는 캐스터블 재시공",
            "앵커 산화·탈락 여부 확인 후 앵커 교체 범위 결정",
            "외부 IR(열화상)로 핫스팟 유무 확인",
        ],
        "cites": ["HEATER_INSP"],
    },
    "4.2.8": {  # 크리프
        "actions": [
            "튜브 외경 증가율·처짐 측정값으로 잔여수명 평가",
            "API 530 기준으로 크리프 영역 두께·수명 재산정 후 교체 범위 결정",
        ],
        "cites": ["HEATER_TUBE_THK", "HEATER_INSP"],
    },
    "4.2.10": {  # 단기 과열
        "actions": [
            "버너 관리·화염 패턴 조정, 코크·침적 제거",
            "튜브스킨 열전대·IR 감시 강화",
            "벌징·파단부 교체 범위 확정",
        ],
        "cites": ["HEATER_TUBE_THK", "HEATER_INSP"],
    },
    "4.4.1": {  # 고온 산화
        "actions": [
            "손상부 교체 시 재질(Cr 함량) 상향 검토",
            "PMI로 실제 재질 확인",
        ],
        "cites": ["PMI_SPEC", "HEATER_INSP"],
    },
    "4.4.2": {  # 황화 부식
        "actions": [
            "PMI로 저Si 탄소강 여부 확인 (인접 부재 대비 국부 감육 원인)",
            "두께측정 범위를 계통 단위로 확대",
        ],
        "cites": ["PMI_SPEC", "RETIREMENT_THK", "TML"],
    },
    "4.5.1": {  # Cl-SCC
        "actions": [
            "균열 형태(가지치기·입내) 조직검사로 확정 — PASCC와 감별",
            "염화물 유입 경로 차단, 보온재 하부면 관리",
            "균열부 제거·용접 보수 또는 부분교체",
        ],
        "cites": ["WELD_REPAIR_OPTIONS", "NDE_B313", "TEST_AFTER_REPAIR"],
    },
    "5.1.2.3": {  # 습성 H2S
        "actions": [
            "용접부 경도 측정(200HB 이하 확인) 및 PWHT 이력 확인",
            "SWUT/TOFD/PAUT로 내부 균열(HIC/SOHIC) 범위 확정",
            "물상 pH·H2S·시안화물 분석",
            "보수 용접부도 PWHT 필수·용접부 200HB 이하(사내 ME-101E Att.#2) — "
            "PWHT 대안을 쓰려면 경도 시험 근거를 먼저 확보",
        ],
        "cites": ["HTC_SOUR_PWHT", "PWHT_B313", "PWHT_ALT", "NDE_B313",
                  "TEST_AFTER_REPAIR"],
    },
    "4.5.3": {  # 가성 SCC
        "actions": [
            "비PWHT 용접부 목록화 후 PWHT 적용 검토 — NACE caustic soda 선도의 "
            "농도·운전온도 점으로 판단(사내 ME-101E Att.#2)",
            "스팀 트레이싱·국부 가열로 인한 농축 구간 확인",
            "균열 제거 전 세척 — 가성 오염 강재는 용접 중 재균열한다(PCC-2 Art. 3.4)",
        ],
        "cites": ["HTC_CAUSTIC_PWHT", "PCC2_EXCAVATE", "PWHT_B313",
                  "PWHT_ALT", "NDE_B313"],
    },
    "5.1.2.2": {  # 아민 SCC
        "actions": [
            "비PWHT 용접부 목록화 — 사내 기준은 아민 설비 PWHT 필수"
            "(595~650℃, 최소 1시간, 200HB 이하)",
            "균열 제거 전 세척 — 아민 오염 강재는 용접 중 재균열한다(PCC-2 Art. 3.4)",
            "보수 용접 후 PWHT 와 경도 확인, PWHT 대안은 사용 전 적합성 평가 필수",
        ],
        "cites": ["HTC_AMINE_PWHT", "PCC2_EXCAVATE", "PWHT_ALT", "NDE_B313"],
    },
}

# 범위 밖(부품 열화·제작결함 등) 대책
ACTION_OTHER = {
    "부품열화": {
        "actions": ["가스켓·패킹·시트 교체 시 사양(재질·등급) 확인 후 동종 교체",
                    "플랜지 재체결은 볼트 순서·토크 절차에 따라 시행",
                    "동일 부품 반복 손상 시 사양 변경 검토"],
        "cites": ["FLANGE_ASSEMBLY", "FLANGE_REPAIR"],
    },
    "제작시공결함": {
        "actions": ["결함 제거 후 용접 보수, 보수 후 NDE 시행",
                    "동일 시공 구간·동일 업체 시공 부위 확대 점검",
                    "설비 열화 이력과 분리해 시공 품질 항목으로 집계"],
        "cites": ["WELD_REPAIR_OPTIONS", "NDE_B313", "TEST_AFTER_REPAIR"],
    },
    "동파": {
        "actions": ["보온·히팅(트레이싱) 상태 점검 및 보완",
                    "데드렉·저유속 구간 배수 조치",
                    "동결 우려 구간 목록화 후 동절기 전 점검"],
        "cites": ["PRESSURE_DESIGN"],
    },
    "체결이탈": {
        "actions": ["체결부 재조립 및 이완 방지 조치",
                    "동일 형식 체결부 확대 점검"],
        "cites": ["FLANGE_ASSEMBLY"],
    },
}


# ── 입력 해석 ────────────────────────────────────────────────────────
def detect(text: str, alias: dict) -> list[str]:
    low = re.sub(r"\s+", " ", (text or "")).lower()
    return [c for c, ws in alias.items() if any(w.lower() in low for w in ws)]


def split_sentences(text: str) -> list[str]:
    """소수점을 문장 끝으로 오인하지 않게 문장을 나눈다.
    '공칭두께 3.91mm' 를 '공칭두께 3' / '91mm' 로 쪼개던 문제를 막는다."""
    parts = re.split(r"(?<!\d)\.\s+|\.\s*$|\n+", text or "")
    return [p.strip(" .·-") for p in parts if p and p.strip(" .·-")]


# 설비 종류로 유체가 명백히 좁혀지는 경우. Design Data 에 유체가 **하나도**
# 없을 때만 쓴다 — 기재된 값을 덮어쓰면 안 된다.
EQUIP_FLUID = [
    (r"탈기기|deaerator", "BOILER_WATER"),   # DA 약어는 쓰지 않는다 — 이 공장 태그에서 DA 는 탑조 설비코드다
    (r"보일러|boiler|스팀\s*드럼|steam\s*drum|기수\s*드럼|water\s*drum|"
     r"급수\s*(?:펌프|배관)|\bBFW\b", "BOILER_WATER"),
    (r"냉각기|cooler|냉각수|cooling\s*water|\bC/?W\b|순환수|"
     r"쿨링\s*타워|cooling\s*tower", "COOLING_WATER"),
    (r"응축기|condenser|복수기", "STEAM"),
    (r"에어쿨러|air\s*cool|\bFIN\s*FAN\b", "AIR_ATM"),
]


def infer_fluid(src: str) -> tuple[str, str] | None:
    """설비 종류로 유체를 추론한다. (코드, 근거표현) 또는 None."""
    import re as _re
    for rx, code in EQUIP_FLUID:
        m = _re.search(rx, src, _re.I)
        if m:
            return code, m.group(0)
    return None


def build_case(c: dict) -> dict:
    """판정 엔진 입력을 만든다.

    유체는 **Design Data의 유체 필드만** 쓴다. 검사 소견에서 유체를 추측하면
    '보온 해체', '외부부식없이 양호' 같은 표현이 대기환경으로 잡혀 엉뚱한
    손상기구(대기부식·CUI)가 상위로 올라온다.
    """
    src = " ".join(str(c.get(k, "")) for k in
                   ("tag", "line_no", "title", "plant"))
    fluids = detect(str(c.get("fluid", "")), FLUID_ALIAS)
    # 외면 손상이 명시된 경우에만 대기·CUI 환경을 추가한다
    # `\bCUI\b` 는 쓰지 않는다 — 한글도 \w 라서 "CUI가 심한" 에서 \b 가 성립하지 않아
    # CUI 문서 수백 건에 대기 환경이 들어가지 않았다. 보온재를 제거·해체하고 검사했다는
    # 서술도 외면 검사다.
    if re.search(r"(외부|외면)\s*부식|(?<![A-Za-z])CUI(?![A-Za-z])|보온재\s*하부|"
                 r"보온재?\s*(?:제거|해체|철거|탈거|손상|파손)", c.get("findings", ""), re.I) \
            and not re.search(r"(외부|외면)\s*부식\s*(없이|없음|미발생)|"
                              r"(외부|외면)\s*부식[^.\n]{0,12}(양호|없)",
                              c.get("findings", ""), re.I):
        for extra in ("AIR_ATM", "CHLORIDE"):
            if extra not in fluids:
                fluids.append(extra)
    # 가열로·보일러 문서는 Design Data 재질란에 튜브 금속을 적고, 손상은 내화물에
    # 나는 경우가 있다. 그러면 재질 게이트가 내화물 열화를 배제한다(실제로 배제됐다).
    # 검사 소견에 내화물이 언급되면 재질 후보에 REF 를 더한다.
    materials = detect(c.get("material", ""), MATERIAL_ALIAS)
    # 내화물 어휘는 **문제점에서만** 본다. 제목까지 보면 "Tube균열 및 내화물 보수" 같은 다건
    # 문서의 튜브 항목에도 REF 가 붙어 내화물 열화가 1순위를 가로챈다(실측: 상위3 9건 후퇴).
    # 대신 현장 표기·오타형을 넓게 받는다: I.F.B(단열벽돌), Castble, Brick, Hearth Tile, Lining.
    # 단, 내화물 어휘가 **손상 어휘와 같은 문장**에 있을 때만 붙인다. 코일 균열 항목 본문에
    # "I.F.B" 가 위치 설명으로 한 번 나온 것만으로 내화물 열화가 2위로 올라와 크리프(정답)를
    # 밀어낸 사례가 있다.
    REF_RX = re.compile(
        r"(내화물|캐스터블|casta?b?le|refractor|세라믹\s*화이버|ceramic\s*fiber|"
        r"단열\s*벽돌|내화\s*벽돌|(?:fire|insulat\w*)\s*brick|\bI\.?F\.?B\b|\bbrick\b|"
        r"hearth\s*tile|burner\s*tile|\blining\b|라이닝|"
        r"(?:내화|castable|refractory)\s*(?:anchor|앵커))", re.I)
    DAMAGE_RX = re.compile(
        r"(탈락|처짐|손상|파손|균열|박리|열화|침식|마모|소실|유실|붕괴|이탈|간극|gap|"
        r"crack|spall|fall|erod|damage|deterior|loss|sag|bulg)", re.I)
    # 문장 단위로 쪼개는 대신 **내화물 어휘 바로 뒤 구절**(다음 절 경계까지, 최대 60자)과
    # 바로 앞 25자만 본다. 문장 분리는 "I.F.B", "BTM.", "Max. 70mm" 같은 약어 마침표에
    # 번번이 깨졌다. 절 경계 = 마침표 뒤에 공백과 글자·불릿이 올 때, 또는 줄바꿈.
    #   "I.F.B 4개소에서 깊이 Max. 70mm 수준의 처짐"  → 처짐이 구절 안       → REF
    #   "높이는 BTM I.F.B 에서 위로 180mm 위치임. - Bulging률" → 경계 뒤 Bulging 은 제외 → 아님
    CLAUSE_END = re.compile(r"\.(?=\s+(?:[-–●□■▪*]|[A-Za-z가-힣]))|\n")
    if "REF" not in materials:
        fnd = c.get("findings", "")
        for m in REF_RX.finditer(fnd):
            tail = fnd[m.end(): m.end() + 60]
            b = CLAUSE_END.search(tail)
            if b:
                tail = tail[:b.start()]
            head = fnd[max(0, m.start() - 25): m.start()]
            if DAMAGE_RX.search(tail) or DAMAGE_RX.search(head):
                materials.append("REF")
                break
    # 다건 문서의 Design Data 재질은 대표 압력부의 것이다. 재질이 **비철·비금속만** 잡혔고
    # (주철 튜브 APH, 내화물 라이닝) 항목이 케이싱·덕트 같은 판금 외피를 말하면 CS 를 더한다.
    # 강재가 이미 있거나 재질이 비어 있을 때는 건드리지 않는다 — 넓게 걸었더니 탄소강 전용
    # 기구(가성 SCC 등)가 SS 튜브 서포트 문서에까지 올라왔고, 재질 공란은 '판단 보류' 로
    # 두는 편이 맞다(실측: 상위3 13건 후퇴, 배제 2건 신규).
    # 조건을 주철·비철 **금속**이 잡힌 경우로 한정한다. 내화물(REF)만 잡힌 문서에 CS 를 넣으면
    # '재질 판단 보류' 였던 것이 '탄소강' 으로 확정돼 300계 전용 기구가 배제된다(실측 1건).
    # 고온합금(HKHP) 코일 문서의 'Stack' 언급도 코일 재질과 무관하니 제외한다.
    CAST_OR_NONFERROUS = {"CI", "CU", "A400", "NI", "AL", "TI"}
    STEEL_HK = {"CS", "LAS", "SS300", "SS400", "DSS", "CMo", "HKHP"}
    if (set(materials) & CAST_OR_NONFERROUS) and not (set(materials) & STEEL_HK) and re.search(
            r"(casing|케이싱|\bduct\b|덕트|hood|후드|damper|댐퍼|stack|스택)",
            c.get("findings", ""), re.I):
        materials.append("CS")

    # 유체가 하나도 안 잡혔을 때만 설비 종류로 추론한다.
    # 'HS Deaerator' 처럼 설비명이 유체를 말해 주는데 Design Data 유체란이
    # 비어 있어 부식피로를 놓치는 일이 실제로 있었다.
    inferred = None
    if not fluids:
        got = infer_fluid(src + " " + c.get("findings", "")[:400])
        if got:
            fluids.append(got[0])
            inferred = got

    return {
        "tag": c.get("tag", ""),
        "text": c.get("findings", ""),
        "materials": materials,
        "fluid_inferred": inferred,
        "fluids": fluids,
        "equipment": detect(src + " " + c.get("findings", "")[:300],
                            EQUIPMENT_ALIAS),
        "temp_c": c.get("op_temp_c"),
    }


NEG = re.compile(r"(없이|없음|없는|미발생|아님|않음|양호|정상|이상\s*없)")


def damage_tags(findings: str) -> list[str]:
    """부정 서술('외부부식없이 양호')을 손상으로 오인하지 않게 분류한다."""
    pos = []
    for s in re.split(r"(?<!\d)\.\s+|\n+|,\s*", findings or ""):
        if s.strip() and not NEG.search(s):
            pos.append(s)
    return classify_damage(" ".join(pos))


def missing_items(c: dict) -> list[str]:
    """기존 NCR에서 자주 빠진 항목을 초안 단계에서 짚는다."""
    out = []
    if not c.get("legal"):
        out.append("적용법규 — 고압가스안전관리법 / 산업안전보건법 / 해당없음 중 명시")
    if c.get("op_temp_c") is None:
        out.append("운전온도 — 손상기구 판정의 1차 게이트")
    if not c.get("op_press"):
        out.append("운전압력")
    if not c.get("fluid"):
        out.append("유체(Fluid) — 기존 NCR에서 가장 자주 빠지던 항목")
    if not c.get("material"):
        out.append("재질 Spec. — 도면값이 아니라 PMI 실측 우선")
    if not c.get("isolation"):
        out.append("격리가능 여부 — 보수 방법(온라인/정수 이월)을 좌우")
    if not c.get("history"):
        out.append("설비이력 — 동일 부위 재발 여부 (재발이면 임시조치 반복 여부 확인)")

    f = c.get("findings", "")
    if not re.search(r"\d+\s*시\s*방향", f):
        out.append("손상부 시계방향 — 하부(4~8시)면 응축수 고임, 상부(10~2시)면 "
                   "유동 충돌. 기구 감별의 결정적 단서")
    if not re.search(r"\d+(\.\d+)?\s*(mm|㎜|t\b)", f):
        out.append("정량값 — 잔여두께 / 공칭두께 / 결함 크기")
    if not re.search(r"내면|외면|내부|외부", f):
        out.append("내면·외면 구분 — 내부 손상과 CUI를 가르는 기준")
    return out


def temp_repair_notes(c: dict) -> list[dict]:
    """임시조치 문서일 때 반드시 채워야 할 항목 (근거 포함)."""
    if c.get("doc_type") not in ("임시조치", "부분조치"):
        return []
    out = [
        {"item": "영구보수 시점(차기 정수 등)을 명시",
         "cite": CIT.CITES["TEMP_REPAIR_DEF"]},
        {"item": "임시보수 설계 근거(누가 설계했는지, 설계 조건)",
         "cite": CIT.CITES["TEMP_REPAIR_NONWELD"]},
        {"item": "임시보수 이력을 도면·설비이력에 등재",
         "cite": CIT.CITES["TEMP_REPAIR_RECORD"]},
    ]
    f = (c.get("findings", "") + " " + str(c.get("temp_action", ""))).lower()
    if re.search(r"wrap|랩핑|복합재|composite|csnri|thermo", f):
        out += [
            {"item": "적용 Article 명시 (고위험 4.1 / 저위험 4.2)",
             "cite": CIT.CITES["COMPOSITE_ARTICLE"]},
            {"item": "설계수명(repair life) 산정 결과",
             "cite": CIT.CITES["COMPOSITE_LIFE"]},
            {"item": "모재 결함평가 (B31G / API 579 / BS 7910) — 'shall'",
             "cite": CIT.CITES["COMPOSITE_DEFECT"]},
            {"item": "제품 자격시험·시공절차 준수 확인",
             "cite": CIT.CITES["COMPOSITE_QUAL"]},
            {"item": "보수 두께·축방향 길이 산정 근거 (결함길이+겹침+테이퍼)",
             "cite": CIT.CITES["COMPOSITE_DESIGN"]},
        ]
    if re.search(r"클램프|clamp|온라인\s*실링|online\s*seal|실링", f):
        out.append({"item": "임시 실링 장치의 제거 시점과 후속 조치",
                    "cite": CIT.CITES["TEMP_REPAIR_NONWELD"]})
    return out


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


def extra_view(c: dict, cands: list[dict]) -> list[str]:
    """기존 NCR에서 보완이 필요했던 관점만 제시한다 (해당 없으면 빈 목록)."""
    out = []
    f = c.get("findings", "")
    hist = " ".join(c.get("history", []) or [])

    # 1) 같은 부위 재발
    if re.search(r"재발|재누설|이전.*조치|동일\s*(부위|라인|구간)", hist) or \
            re.search(r"재발|재누설", f):
        out.append(
            "**재발 관점** — 같은 부위가 다시 손상됐다면 원인이 확정되지 않았을 "
            "가능성이 크다. 이전 조치가 임시보수였는지, 원인 판정이 무엇이었는지 "
            "확인해 같은 조치를 반복하지 않도록 한다.")

    # 2) 계통 관점 (응축수·증기)
    if any("응축수" in s or "증기" in s for s in classify_service(
            str(c.get("line_no", "")) + " " + str(c.get("fluid", "")))):
        out.append(
            "**계통 관점** — 응축수·증기 계통은 같은 손상이 여러 배관에서 반복되는 "
            "경향이 있다. 이 건만 보수하기보다 수질(pH·CO2·용존산소)과 트랩 작동을 "
            "한 번 확인해 계통 차원의 원인을 배제할지 결정하는 것이 효율적이다.")

    # 3) 잔여수명 관점
    if re.search(r"\d+(\.\d+)?\s*(mm|㎜)", f) and not re.search(
            r"부식률|잔여수명|폐기두께|remaining life", f):
        out.append(
            "**잔여수명 관점** — 잔여두께만 기록하면 다음 검사 시점을 정할 수 없다. "
            "부식률과 폐기두께로 잔여수명을 산출해 차기 검사·교체 시점까지 함께 "
            f"남기는 것이 좋다. ({CIT.render(CIT.CITES['RETIREMENT_THK'], False)})")

    # 4) 손상기구가 갈리는 경우
    if len(cands) >= 2 and cands[0]["score"] - cands[1]["score"] < 12:
        a, b = cands[0], cands[1]
        out.append(
            f"**감별 관점** — 1순위({a['id']} {a['title_ko']})와 "
            f"2순위({b['id']} {b['title_ko']})의 점수 차가 작다. 대책이 갈리므로 "
            "형상·위치·환경 중 하나를 더 확인해 확정할 필요가 있다.")

    # 5) 범위 밖 원인
    if re.search(r"가스켓|패킹|packing|gasket|밸브\s*노후|용접결함|미시공|동파",
                 f, re.I):
        out.append(
            "**분류 관점** — 이 손상은 API 571의 손상기구가 아니라 부품 열화 또는 "
            "제작·시공 결함일 수 있다. 설비 열화 이력과 분리해 집계하면 재발 관리에 "
            "유리하다.")
    return out


# ── 초안 작성 ────────────────────────────────────────────────────────
def screen_sides(c: dict, top: int = 4) -> tuple[list[dict], dict]:
    """측별로 판정해 후보를 병합한다. (후보목록, 측정보) 를 돌려준다.

    열교환기·보일러는 관측과 동측의 유체·온도가 다르고, 서로 다른 손상기구를
    부른다. 한쪽만 보면 반대쪽 기구를 놓친다(TLE 사례에서 실제로 놓쳤다).
    같은 손상기구가 양쪽에서 올라오면 **높은 점수**를 남기고, 어느 측에서
    올라왔는지 기록한다."""
    sides = c.get("sides") or []
    if not sides:
        case = build_case(c)
        res = dm.screen(case, kb=KB, top=top)
        return res["candidates"], {"single": True, "case": case, "res": res}

    best: dict[str, dict] = {}
    where: dict[str, list[str]] = {}
    cases = {}
    for sd in sides:
        sub = dict(c)
        sub["fluid"] = sd.get("fluid", "")
        sub["op_temp_c"] = sd.get("op_temp_c")
        label = sd.get("label") or sd.get("fluid") or "측"
        case = build_case(sub)
        cases[label] = case
        for cand in dm.screen(case, kb=KB, top=max(top, 8))["candidates"]:
            cur = best.get(cand["id"])
            if cur is None or cand["score"] > cur["score"]:
                best[cand["id"]] = cand
            where.setdefault(cand["id"], []).append(label)

    ranked = sorted(best.values(), key=lambda x: -x["score"])[:top]
    for cand in ranked:
        cand["sides"] = where.get(cand["id"], [])
    return ranked, {"single": False, "cases": cases}


def draft(c: dict, top: int = 4) -> str:
    cands, sinfo = screen_sides(c, top=top)
    case = sinfo.get("case") or next(iter(sinfo.get("cases", {}).values()), {})
    res = sinfo.get("res") or {"candidates": cands, "parsed": {},
                               "differentials": [], "next_checks": []}

    dtype = c.get("doc_type", "발행")
    head = {"발행": "보수작업 요청서",
            "임시조치": "보수작업 요청서[임시조치]",
            "부분조치": "보수작업 요청서[부분조치]",
            "조치완료": "보수작업 요청서[조치완료]"}.get(dtype, "보수작업 요청서")

    plant_code, _ = classify_plant(str(c.get("tag", "")) + " " + str(c.get("plant", "")))
    eq_code, eq_name, _ = classify_equip(str(c.get("tag", "")) + " " +
                                         str(c.get("line_no", "")) + " " +
                                         c.get("findings", "")[:200])

    L = []
    A = L.append

    def na(v, hint=""):
        return v if v else f"**(확인 필요{': ' + hint if hint else ''})**"

    # ── 헤더
    A(f"# {head}")
    A("")
    A(f"1. Plant/Unit: {na(c.get('plant'), '공장 / Area')}")
    label = "Line No." if (eq_code == "PIPE" or c.get("line_no")) else "Item No."
    A(f"2. {label}: {na(c.get('line_no') or c.get('tag'))}")
    A(f"3. Inspection Date: {na(c.get('inspection_date'), 'YYYY.MM.DD')}")
    A(f"4. Inspector: {na(', '.join(c.get('inspectors', [])))}")
    title = c.get("title") or (
        f"{c.get('plant','')} {c.get('tag') or c.get('line_no','')} "
        f"{', '.join(damage_tags(c.get('findings','')) [:2]) or '손상'} 문제점").strip()
    A(f"TITLE: {title}")
    A("")

    # ── 개요
    A("[개요]")
    A(f"□ {c.get('plant','')} {c.get('tag') or c.get('line_no','')} 에서 "
      f"{', '.join(damage_tags(c.get('findings','')) [:2]) or '손상'}이 확인되어 "
      "보수작업을 하고자 함.")
    A("")

    # ── Design Data
    A("[Design Data]")
    A(f"□ 적용법규: {na(c.get('legal'), '고압가스안전관리법 / 산업안전보건법 / 해당없음')}")
    A(f"□ {label}: {na(c.get('line_no') or c.get('tag'))}")
    t = c.get("op_temp_c")
    A(f"□ 운전조건 온도 / 압력 / Fluid: "
      f"{na(f'{t} °C' if t is not None else None)} / "
      f"{na(c.get('op_press'))} / {na(c.get('fluid'))}")
    A(f"□ 재질 Spec.: {na(c.get('material'), 'PMI 실측 우선')}")
    A(f"□ 격리가능 여부: {na(c.get('isolation'), '운전 중 격리 가능 / 불가능')}")
    A("")

    # ── 설비이력
    A("[설비이력]")
    if c.get("history"):
        for h in c["history"]:
            A(f"□ {h}")
    else:
        A("□ **(확인 필요: 동일 부위 손상·조치 이력. 없으면 '특이 이력 없음'으로 기재)**")
    A("")

    # ── 문제점
    A("[문제점]")
    A(f"□ {title}")
    for line in split_sentences(c.get("findings", "")):
        A(f"- {line}")
    if c.get("measurements"):
        m = c["measurements"]
        parts = []
        if m.get("nominal_t"):
            parts.append(f"공칭두께 {m['nominal_t']}mm")
        if m.get("min_t"):
            parts.append(f"최소 잔여두께 {m['min_t']}mm")
        if m.get("defect_len_mm"):
            parts.append(f"결함 길이 {m['defect_len_mm']}mm")
        if parts:
            A(f"- 측정: {' / '.join(parts)}")
    A("")

    # ── 추정원인
    A("[추정원인]")
    if not cands:
        A("□ **(확인 필요: 판정 후보가 없습니다. 재질·온도·유체 입력을 보완하세요)**")
    else:
        A(f"□ **(작성자 확정 필요)** 아래는 API 571 대조 결과 후보입니다. "
          f"근거를 확인해 하나로 확정하고, 나머지는 배제 사유를 남기십시오.")
        A("")
        for i, cd in enumerate(cands, 1):
            A(f"  {i}순위 `{cd['id']}` **{cd['title_ko']}** "
              f"({cd['score']}점, 신뢰도 {cd['confidence']})")
            A(f"     - {cd['summary_ko']}")
            for ev in cd["evidence"][:4]:
                A(f"     - 근거: {ev}")
            if cd["confuse_with"]:
                A(f"     - 감별 필요: {', '.join(cd['confuse_with'])}")
            A("")
    A("")

    # ── 대책
    A("[대책]")
    if cands:
        top_id = cands[0]["id"]
        tpl = ACTION_TEMPLATE.get(top_id)
        if tpl:
            A(f"□ 1순위 후보(`{top_id}` {cands[0]['title_ko']}) 기준 검토 항목")
            for a in tpl["actions"]:
                A(f"- {a}")
            A("")
            A("□ 근거")
            for k in tpl["cites"]:
                cc = CIT.CITES[k]
                A(f"- {cc['doc']} {cc['clause']}")
                meta = " · ".join(x for x in (cc.get("note"),
                                                cc.get("source")) if x)
                if meta:
                    A(f"  · {meta}")
            A("")
        else:
            A(f"□ **(확인 필요)** 1순위 후보 `{top_id}` 에 대한 대책 골격이 "
              "등록되어 있지 않습니다. API 571 원문의 Prevention/Mitigation을 참고해 "
              "작성하십시오.")
            A("")
    # 범위 밖 대책
    f_low = c.get("findings", "")
    for key, tpl in ACTION_OTHER.items():
        hit = {
            "부품열화": r"가스켓|패킹|gasket|packing|밸브\s*노후|시트\s*손상",
            "제작시공결함": r"용접\s*결함|미시공|잔존.*결함|pinhole.*용접|오설치",
            "동파": r"동파|동결|freeze",
            "체결이탈": r"볼트.*탈락|체결\s*불량|이완|풀림",
        }[key]
        if re.search(hit, f_low, re.I):
            A(f"□ {key} 관련 검토 항목")
            for a in tpl["actions"]:
                A(f"- {a}")
            for k in tpl["cites"]:
                cc = CIT.CITES[k]
                _n = cc.get("note") or cc.get("source") or ""
                A(f"- 근거: {cc['doc']} {cc['clause']}"
                  + (f" — {_n}" if _n else ""))
            A("")

    wr = weld_repair_notes(c, eq_code)
    top_tpl = ACTION_TEMPLATE.get(cands[0]["id"]) if cands else None
    shown = [CIT.CITES[k] for k in (top_tpl["cites"] if top_tpl else [])]
    wr = [x for x in wr if not any(x["cite"] is s for s in shown)]
    if wr:
        A("□ 용접 보수 시 확인 항목 (공법 확정은 작성자)")
        for x in wr:
            A(f"- {x['item']} — {x['cite']['doc']} {x['cite']['clause']}")
        A("")

    A(f"□ 보수 후 시험: {CIT.CITES['TEST_AFTER_REPAIR']['doc']} "
      f"{CIT.CITES['TEST_AFTER_REPAIR']['clause']}")
    _t = CIT.CITES["TEST_AFTER_REPAIR"]
    _tn = _t.get("note") or _t.get("source") or ""
    if _tn:
        A(f"  · {_tn}")
    A(f"□ 차기 검사: {CIT.CITES['INSP_INTERVAL']['doc']} "
      f"{CIT.CITES['INSP_INTERVAL']['clause']} — 손상 확인 후 주기 조정 필요")
    A("")

    # ── 조치결과
    A(f"[{'임시조치결과' if dtype == '임시조치' else ('부분조치결과' if dtype == '부분조치' else '조치결과')}]")
    A(f"□ {c.get('action_result', '')}" if c.get("action_result") else "□")
    A("")

    # ── 부록: 작성 점검
    A("---")
    A("")
    A("## 작성 점검 (초안 단계 확인 항목)")
    A("")
    miss = missing_items(c)
    if miss:
        A("**아래 항목이 비어 있습니다. 채우지 않으면 판정·대책 근거가 약해집니다.**")
        A("")
        for m in miss:
            A(f"- [ ] {m}")
        A("")
    else:
        A("기본 항목은 모두 채워져 있습니다.")
        A("")

    tr = temp_repair_notes(c)
    if tr:
        A("### 임시조치 문서 필수 항목")
        A("")
        for x in tr:
            A(f"- [ ] {x['item']}")
            A(f"      근거: {x['cite']['doc']} {x['cite']['clause']}")
        A("")

    if cands:
        A("### 권장 검사")
        A("")
        A("- " + ", ".join(cands[0]["nde"]))
        A("")

    ev = extra_view(c, cands)
    if ev:
        A("### 보완 관점")
        A("")
        for e in ev:
            A(f"- {e}")
        A("")

    A("---")
    A("")
    A("> 이 문서는 초안입니다. 추정원인과 대책은 **후보와 근거**이며 확정이 아닙니다. "
      "검사원·재료기술자가 현장 조건으로 확정하십시오.")
    A(f"> 생성: {date.today().isoformat()} · API 571 손상기구 {len(KB)}종 대조 · "
      "인용 근거는 사내 `01 기술자료` 실물 확인분")
    return "\n".join(L)


# ── CLI ──────────────────────────────────────────────────────────────
def interactive() -> dict:
    print("=" * 70)
    print("NCR 초안 작성 — 검사결과 입력")
    print("=" * 70)
    c = {}
    c["plant"] = input("1. Plant/Unit (예: NCC팀 / C/HTR Area): ").strip()
    c["tag"] = input("설비 태그 (예: E1-EA129B, 없으면 Enter): ").strip()
    c["line_no"] = input("Line No. (예: 8\"MC2004-AA5-H): ").strip()
    c["inspection_date"] = input("Inspection Date (YYYY.MM.DD): ").strip()
    c["inspectors"] = [x.strip() for x in
                       input("Inspector (쉼표 구분): ").split(",") if x.strip()]
    print("\n검사 소견 (여러 줄, 빈 줄 두 번이면 종료):")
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
    c["findings"] = "\n".join(lines)
    c["legal"] = input("\n적용법규: ").strip()
    t = input("운전온도(℃): ").strip()
    c["op_temp_c"] = float(t) if t else None
    c["op_press"] = input("운전압력: ").strip()
    c["fluid"] = input("유체(Fluid): ").strip()
    c["material"] = input("재질 Spec.: ").strip()
    c["isolation"] = input("격리가능 여부: ").strip()
    h = input("설비이력 (세미콜론 구분, 없으면 Enter): ").strip()
    c["history"] = [x.strip() for x in h.split(";") if x.strip()]
    dt = input("문서 종류 [발행/임시조치/부분조치/조치완료] (기본 발행): ").strip()
    c["doc_type"] = dt or "발행"
    return c


def main() -> None:
    ap = argparse.ArgumentParser(description="NCR 초안 생성")
    ap.add_argument("--json", help="입력 JSON 파일")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--out", help="출력 Markdown 경로")
    ap.add_argument("--top", type=int, default=4)
    args = ap.parse_args()

    if args.json:
        c = json.load(open(args.json, encoding="utf-8"))
    elif args.interactive:
        c = interactive()
    else:
        ap.error("--json 또는 --interactive 를 지정하세요")

    text = draft(c, args.top)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"생성: {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
