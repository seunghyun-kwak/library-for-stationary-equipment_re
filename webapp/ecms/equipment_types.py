# -*- coding: utf-8 -*-
"""eCMS 기록의 공장(팀) 정리와 설비종류 분류 — **사람이 고치는 표**.

eCMS 일일점검 표에는 설비종류 컬럼이 없다. 설비명(태그) 접두어로 종류를 정한다.
접두어의 뜻은 2026-09-07 곽승현 확인. 틀린 것이 보이면 이 파일의 표만 고치고 서버를
재시작하면 된다 (캐시 DB 는 건드리지 않는다 — 분류는 읽을 때 한다).

규칙 순서 (classify 참고)
  1) 밸브 접두어 → Valve
  2) 'PC-…' 배관 회로 → 배관
  3) 숫자로 시작 (3”P92109-AA1, 1 1/2"-HC-…) → 배관
  4) 태그 접두어 표 → 종류.  회전기기 접두어는 접미(-EA01 등)로 부속 설비를 분류하고,
     분류가 안 되면 제외(None) — 고정기계 화면이므로.
  5) 구조물 어휘(Jetty·Pipe Rack·CCR·H-Beam…) → 구조물·기타
  6) 모르는 접두어 → '미분류(접두어)'  — 숨기지 않고 그대로 보인다
"""
import re

# ---------------------------------------------------------------- 공장(팀)
# eCMS plant_nm → 화면에 보일 이름. 여기 없는 이름은 그대로 쓴다.
PLANT_MERGE = {
    "수처리": "동력팀",
    "발전설비": "동력팀",
    "ARO1(Splitter #1)": "방향족생산1팀",
    "Splitter #2": "방향족생산2팀",
    "A1-KERO": "방향족생산1팀",
    "A1-HDS": "방향족생산1팀",
    "저유과": "운영1팀",
    "LLDPE(n-Hexane)": "LLDPE생산팀",
    "촉매생산팀": "촉매생산팀(ACP)",
    "플랜트미지정": "미지정",
    "": "미지정",
}


def plant_group(plant_nm):
    p = (plant_nm or "").strip()
    return PLANT_MERGE.get(p, p or "미지정")


# ---------------------------------------------------------------- 설비종류
# 태그 접두어 → (종류, 세부). 세부는 같은 탭 안에서 구분 표시용 (예: 열교환기 안의 공랭식).
PREFIX_TYPE = {
    "EA": ("열교환기", ""),
    "ED": ("열교환기", ""),
    "EE": ("열교환기", ""),
    "EH": ("열교환기", ""),
    "EC": ("열교환기", "공랭식"),
    "EF": ("Cooling Tower", ""),
    "EG": ("Deaerator", ""),
    "DA": ("탑", ""),
    "DC": ("반응기", ""),
    "FA": ("드럼/용기", ""),
    "FD": ("필터/스트레이너", ""),
    "STR": ("필터/스트레이너", ""),
    "FB": ("탱크", ""),
    "TK": ("탱크", ""),
    "FE": ("Silo", ""),
    "FF": ("Dryer", ""),
    "FG": ("Silencer", ""),
    "FC": ("Separator", ""),
    "BA": ("가열로", ""),
    "BI": ("Stack", ""),
    "BJ": ("Stack", "Flare"),
    "BF": ("BF", ""),
    "BH": ("BH", ""),
    "BB": ("BB", ""),
    "SC": ("SC", ""),
    "AD": ("AD", ""),
    "SBR": ("배관", ""),
    "SXB": ("Expansion Joint", ""),
    "AF": ("Fender", ""),
    "H": ("기타", ""),
    "Y": ("가열로", "HRSG"),          # Y1-HRSG (폐열회수보일러)
    # 2026-09-07 확인: 뜻은 몰라도 고정기계 화면에 '기타' 로 두기로 한 접두어
    "Z": ("기타", "Z"),
    "JJ": ("기타", "JJ"),
    "PA": ("기타", "PA"),
    "JF": ("기타", "JF"),
    "HB": ("기타", "HB"),
    "ME": ("기타", "ME"),
    "CF": ("기타", "CF"),
    "GR": ("기타", "GR"),
}

# 회전기기 접두어. 그 아래 기록은 접미로 부속 고정설비를 찾고, 없으면 제외한다.
ROTATING = {"GA", "GB", "GC", "GD", "GO", "GI", "GAT", "GBT", "GE", "GF", "GJ", "GK", "GT", "GG"}

# 밸브 접두어 → Valve
VALVE = {"XV", "PCV", "FV", "LV", "TV", "HV", "PV", "PSV", "XCV", "BDV", "SDV", "MOV", "CV",
         "LCV", "TCV", "FCV", "ESDV", "RV", "SV"}

STRUCTURE_RX = re.compile(
    r"(jetty|부두|berth|pipe\s*rack|p/r\b|rack|ccr|h-?beam|structure|구조물|건물|building|"
    r"platform|플랫폼|ladder|사다리|stair|계단|gang\s*way|shelter|sub\s*station|변전|duct|덕트|"
    r"tower\s*crane|culvert|trench|도로)", re.I)
PIPE_WORD_RX = re.compile(r"(line|배관|pipe|trap|header|tubing|hose|호스|nozzle|노즐)", re.I)

TAG_RX = re.compile(r"^(?:[A-Z0-9]{1,4}-)?([A-Z]{1,3})\d")
# 회전기기 태그 뒤의 부속 태그: 'A1-GB101A-EA01' → EA, 'E1-GAT104A-FD01A' → FD
SUFFIX_RX = re.compile(r"-([A-Z]{2,3})\d")
# 배관 사이즈 표기로 시작: 3”P92109, 1 1/2"-HC-…, 0.75-LC-…, 10"P8173
SIZE_RX = re.compile(r"^\d+(?:\s+\d+/\d+|\.\d+|/\d+)?\s*(?:[”\"'’″]|-|inch|in\b)")
# 라인번호 형식: P6187-3/4"-C27-HC, P1157-2"-C01-HC
LINE_NO_RX = re.compile(r"^P\d{3,}-\d")
# 순수 숫자 = SAP 설비번호(30005xxxx). 설비 종류는 이름에 없고 위치 문구에만 있다.
SAP_NO_RX = re.compile(r"^\d{6,}$")


def classify(machine_nm, position=""):
    """(종류, 세부, 접두어) 를 돌려준다. 고정기계 화면에서 빼야 할 기록은 None."""
    m = (machine_nm or "").strip()
    if not m:
        return None
    up = m.upper()

    # 1) 밸브
    t = TAG_RX.match(up)
    pfx = t.group(1) if t else ""
    if pfx in VALVE:
        return ("Valve", "", pfx)

    # 2) 배관 회로 / 3) 사이즈로 시작하는 배관 / SAP 설비번호
    if up.startswith("PC-"):
        return ("배관", "회로", "PC")
    if SIZE_RX.match(up) or LINE_NO_RX.match(up):
        return ("배관", "", "")
    if SAP_NO_RX.match(up):
        # SAP 설비번호 기록(6천여 건)은 'A1-FA161 남쪽' 처럼 **어느 설비 옆의 배관** 을
        # NDE·CUI 점검한 것이다 (2026-09-07 곽승현 확인). 위치의 태그는 위치일 뿐 검사
        # 대상이 아니다. Pipe Rack·Jetty 같은 구조물 어휘가 있으면 구조물로 둔다.
        pos = position or ""
        if STRUCTURE_RX.search(pos) and not PIPE_WORD_RX.search(pos):
            return ("구조물·기타", "SAP번호", "")
        return ("배관", "SAP번호", "")

    # 4) 태그 접두어
    if pfx in PREFIX_TYPE:
        kind, detail = PREFIX_TYPE[pfx]
        return (kind, detail, pfx)
    if pfx in ROTATING:
        for s in SUFFIX_RX.findall(up[len(t.group(0)):] if t else up):
            if s in PREFIX_TYPE:
                kind, detail = PREFIX_TYPE[s]
                return (kind, detail or f"{pfx} 부속", s)
        if PIPE_WORD_RX.search(m):
            return ("배관", f"{pfx} 주변", pfx)
        return None                                  # 회전기기 본체 — 고정기계 화면에서 제외

    # 5) 구조물·배관 어휘 — 접두어를 몰라도 이름에 Jetty·Header·Line 이 있으면 그걸 믿는다
    if STRUCTURE_RX.search(m):
        return ("구조물·기타", "", pfx)
    if PIPE_WORD_RX.search(m):
        return ("배관", "", pfx)

    # 6) 접두어는 있는데 뜻을 모름 → '미분류' 한 탭에 모으고 접두어는 세부로 보인다.
    #    접두어조차 없음(CCR 같은 건물명 등) → 구조물·기타
    if pfx:
        return ("미분류", pfx, pfx)
    return ("구조물·기타", "", "")


# 화면 탭 순서. 여기 없는 종류(미분류 등)는 건수순으로 뒤에 붙는다.
TYPE_ORDER = ["배관", "열교환기", "탑", "반응기", "드럼/용기", "탱크", "가열로", "필터/스트레이너",
              "Stack", "Cooling Tower", "Deaerator", "Silo", "Dryer", "Silencer", "Separator",
              "Expansion Joint", "Fender", "Valve", "BF", "BH", "BB", "SC", "AD", "기타",
              "구조물·기타", "미분류"]
