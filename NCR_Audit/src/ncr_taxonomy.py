# -*- coding: utf-8 -*-
"""NCR 문서명·본문에서 공장 / 설비 / 손상유형을 분류한다.

한화토탈 대산 설비 태그 체계
    <공장><단지숫자>-<설비2~3문자><번호><계열문자>     예) E1-BA103, C1-GA102A
공장 접두는 문서에 공장명(NCC, BTX, 1단지 …)으로도 나오므로 둘 다 본다.
"""

from __future__ import annotations

import re

# ── 공장 (태그 접두 → 공장명) ────────────────────────────────────────
# 근거: NCR 제목에 공장명이 함께 적힌 사례에서 확인
#   A2-BA1531 → "CFU공장" / G1-BH01R → "EOEG공장" / H1-FE451 → "HDPE공장"
#   L1-EE405 → "LLDPE공장" / D2-FA1301 → "EVA공장" / M1-DC103X → "PCP공장"
#   P2-EA801 → "PP3공장" / S1-FB306 → "OFF SPEC EB Tank"
PLANT = {
    "E1": "NCC (E1)",
    "U1": "1단지 공용·동력1 (U1)",
    "Y1": "2단지 (Y1)",
    "Y2": "2단지 탱크·기타 (Y2)",
    "A1": "방향족1 (A1)",
    "A2": "CFU / 방향족2 (A2)",
    "B1": "BTX (B1)",
    "C1": "C4 / CBO (C1)",
    "O1": "OCU (O1)",
    "S1": "SM·EB 1 (S1)",
    "S2": "SM 2 (S2)",
    "G1": "EOEG (G1)",
    "H1": "HDPE (H1)",
    "L1": "LLDPE (L1)",
    "P1": "PP (P1)",
    "P2": "PP3 (P2)",
    "D1": "동력·유틸리티 (D1)",
    "D2": "EVA (D2)",
    "V1": "EVA / VAM (V1)",
    "M1": "PCP (M1)",
    "H2": "수소 (H2)",
    "I5": "기타 (I5)",
    "T1": "탱크팜 (T1)",
}

# 문서에 공장명이 한글·영문으로 적히는 경우
PLANT_NAME = [
    (r"\bCFU\b", "A2"),
    (r"\bHDPE\b", "H1"),
    (r"\bLLDPE\b", "L1"),
    (r"\bEOEG\b", "G1"),
    (r"\bPCP\b", "M1"),
    (r"\bPP3\b", "P2"),
    (r"\bPP\d?\b|폴리프로필렌", "P1"),
    (r"\bEVA\b|\bVAM\b", "D2"),
    (r"\bNCC\b|나프타\s*분해", "E1"),
    (r"\bBTX\b", "B1"),
    (r"\bOCU\b", "O1"),
    (r"\bCBO\b|C4\s*Area|C4\s*공장|CB\s*＆\s*OCU|CB&OCU", "C1"),
    (r"\bSM\b|스티렌|\bEB\b", "S2"),
    (r"방향족\s*1|\bPLAT\b|\bPlat\b", "A1"),
    (r"방향족\s*2", "A2"),
    (r"방향족", "A1"),
    (r"1\s*단지|동력\s*1", "U1"),
    (r"2\s*단지|동력\s*2", "Y1"),
    (r"유틸리티|동력팀", "D1"),
]

# ── 설비 (태그 2~3문자 코드 → 설비 종류) ─────────────────────────────
# 확인 근거: 문서 내 Item Name / 제목에서 대조
EQUIP = {
    "BA": ("가열로 (Fired Heater)", "HEATER"),
    "BB": ("보일러", "BOILER"),
    "BJ": ("Flare Stack", "STACK"),
    "DA": ("탑조 / 컬럼 (Tower)", "TOWER"),
    "DC": ("반응기 (Reactor)", "REACTOR"),
    "EA": ("열교환기 (Shell & Tube)", "EXCHANGER"),
    "EF": ("공랭식 열교환기 (Air Cooler)", "AIRCOOLER"),
    "EG": ("열교환기 (기타)", "EXCHANGER"),
    "FA": ("드럼 / 용기 (Drum, Vessel)", "DRUM"),
    "FB": ("저장탱크 (Tank)", "TANK"),
    "FD": ("드럼 / 세퍼레이터", "DRUM"),
    "FF": ("필터 / 스트레이너", "VESSEL"),
    "FG": ("소음기 / 기타 용기", "VESSEL"),
    "GA": ("펌프 (Pump)", "PUMP"),
    "GB": ("압축기 / 블로워", "PUMP"),
    "GAT": ("펌프 구동 터빈", "PUMP"),
    "GBT": ("압축기 구동 터빈", "PUMP"),
    "PA": ("패키지 / 기타", "VESSEL"),
    "PV": ("압력용기", "VESSEL"),
    "AD": ("덕트 / 기타", "STACK"),
    "SC": ("배관 계통", "PIPING"),
    # 아래는 제목에 함께 나온 설비 용어로 확인한 코드
    "EC": ("열교환기 (Ferrule형·특수)", "EXCHANGER"),   # Steam Inlet 노즐·Ferrule 손상
    "EE": ("열교환기", "EXCHANGER"),
    "EH": ("열교환기", "EXCHANGER"),                     # Shell 균열·Man Hole neck
    "BF": ("보일러 / 소각·집진 설비", "BOILER"),          # 노내부·전기집진·Duct
    "BH": ("버너 / 노 부속", "HEATER"),
    "GC": ("압축기 (부속 냉각기 포함)", "PUMP"),
    "FE": ("용기 / 드럼", "DRUM"),
    "MM": ("신축이음 / 벨로우즈", "BELLOWS"),            # Bellows 균열 다수
    "ME": ("기타 기계설비 (Air Foam Tank 등)", "VESSEL"),
    "JF": ("기타 설비", "VESSEL"),
    "HS": ("호스 스테이션 / 유틸리티", "PIPING"),
    "CF": ("기타 (계장·설비)", "VESSEL"),
    "CR": ("기타", "VESSEL"),
    "CP": ("기타", "VESSEL"),
    "GO": ("기타", "VESSEL"),
    "ED": ("열교환기", "EXCHANGER"),
    "TE": ("계장 (온도)", "INSTRUMENT"),
    "TS": ("계장", "INSTRUMENT"),
    "LCV": ("제어밸브", "VALVE"),
    "TCV": ("제어밸브", "VALVE"),
    "MOV": ("전동밸브", "VALVE"),
    "STR": ("스트레이너", "VESSEL"),
    "PSV": ("안전밸브", "VALVE"),
    "FV": ("제어밸브", "VALVE"),
    "HV": ("제어밸브", "VALVE"),
    "TV": ("제어밸브", "VALVE"),
    "LV": ("제어밸브", "VALVE"),
    "PCV": ("제어밸브", "VALVE"),
    "FT": ("계장 (유량)", "INSTRUMENT"),
    "LT": ("계장 (레벨)", "INSTRUMENT"),
    "PT": ("계장 (압력)", "INSTRUMENT"),
    "TP": ("탑 / 기타", "TOWER"),
}

TAG_RX = re.compile(r"\b([A-Z]\d)\s*-\s*([A-Z]{2,3})(\d{2,4})([A-Z]{0,3})\b")

# 배관 계통 약어 (라인번호에서)
SERVICE = {
    "LC": "저압 응축수", "MC": "중압 응축수", "HC": "고압 응축수",
    "LS": "저압 증기", "MS": "중압 증기", "HS": "고압 증기",
    "BB": "보일러 블로우다운", "BF": "보일러 급수", "FW": "소방수 / 급수",
    "CW": "냉각수", "WW": "폐수", "WF": "물", "PW": "공정수",
    "TC": "응축수 (트랩)", "TR": "응축수 회수", "CL": "응축수",
    "FG": "연료가스", "NG": "천연가스", "N2": "질소", "H2": "수소",
    "PA": "플랜트 에어", "IA": "계장 공기", "SW": "사워워터",
    "CF": "플레어", "DMF": "DMF", "TW": "처리수",
}

# ── 손상 유형 (제목·문제점에서) ──────────────────────────────────────
DAMAGE = [
    ("CUI", r"\bCUI\b|보온재?\s*하부|보온\s*하부"),
    ("CUP", r"\bCUP\b|도장\s*하부"),
    ("외부부식", r"외부\s*부식|외면\s*부식"),
    ("내부부식", r"내부\s*부식|내면\s*부식"),
    ("침식", r"침식|erosion|flow\s*attack|steam\s*attack"),
    ("캐비테이션", r"cavitation|캐비테이션"),
    ("누설", r"\bleak\b|누설|누유|누수|관통|pinhole|핀홀"),
    ("균열", r"균열|crack"),
    ("변형/처짐", r"변형|처짐|bulging|bowing|밀림|들뜸|좌굴|buckling"),
    ("내화물", r"내화물|castable|캐스타블|i\.?f\.?b|c\.?f\.?b|내화\s*벽돌|몰타르"),
    ("침탄", r"침탄|carburi"),
    ("고온산화", r"고온\s*산화|산화\s*부식|oxidation"),
    ("탈락/이탈", r"탈락|이탈|파단"),
    ("마모", r"마모|fretting|wear"),
    ("용접결함", r"용접\s*결함|용접\s*불량|weld\s*defect"),
    ("지지/서포트", r"서포트|support|shoe|clamp|스프링|행거|hanger"),
    ("도장", r"도장|painting|coating"),
    ("보온", r"보온|보냉|insulation|외장재"),
    ("동파", r"동파|동결|freeze"),
    ("파울링", r"파울링|fouling|막힘|오염"),
]

DOC_STATUS = [
    ("임시조치", r"임시\s*조치"),
    ("부분조치", r"부분\s*조치"),
    ("조치완료", r"조치\s*완료"),
    ("발행", r""),
]


def classify_plant(text: str) -> tuple[str, str]:
    """(공장코드, 근거) — 태그 우선, 없으면 공장명."""
    up = text.upper()
    m = TAG_RX.search(up)
    if m and m.group(1) in PLANT:
        return m.group(1), f"태그 {m.group(0)}"
    for rx, code in PLANT_NAME:
        if re.search(rx, text, re.I):
            return code, f"공장명 '{re.search(rx, text, re.I).group(0)}'"
    if m:
        return m.group(1), f"태그 {m.group(0)} (미등록 접두)"
    return "", ""


def classify_equip(text: str) -> tuple[str, str, str]:
    """(설비코드, 설비명, 근거)."""
    up = text.upper()
    for m in TAG_RX.finditer(up):
        code = m.group(2)
        if code in EQUIP:
            return code, EQUIP[code][0], m.group(0)
    # 태그가 없으면 라인번호로 배관 판단
    if re.search(r'\d+\s*["”\'″]?\s*[A-Z]{2}[-\d]', up) or re.search(
            r"\bLINE\b|배관", text, re.I):
        return "PIPE", "배관 (Piping)", "라인번호"
    return "", "", ""


def classify_service(text: str) -> list[str]:
    up = text.upper()
    out = []
    for m in re.finditer(r'(\d+(?:\.\d+)?(?:/\d)?)\s*["”\'″]{0,2}\s*([A-Z]{2})\b', up):
        s = m.group(2)
        if s in SERVICE and SERVICE[s] not in out:
            out.append(SERVICE[s])
    return out


def classify_damage(text: str) -> list[str]:
    return [name for name, rx in DAMAGE if re.search(rx, text, re.I)]


def classify_status(text: str) -> str:
    for name, rx in DOC_STATUS:
        if rx and re.search(rx, text):
            return name
    return "발행"
