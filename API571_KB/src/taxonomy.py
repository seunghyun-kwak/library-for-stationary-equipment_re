# -*- coding: utf-8 -*-
"""API 571 지식베이스 공통 분류 체계(taxonomy).

설비종류 / 재질 / 유체·환경 / 손상형상 코드와 한글 라벨, 그리고
검사원이 자유 서술한 텍스트에서 코드를 뽑아내기 위한 동의어 사전을 정의한다.
"""

# ---------------------------------------------------------------- 카테고리
CATEGORY = {
    "MECH": "기계적·야금학적 손상 (API 571 §4.2)",
    "THIN": "전면/국부 감육 (API 571 §4.3)",
    "HTC": "고온 부식 >204℃ (API 571 §4.4)",
    "EAC": "환경 조장 균열 (API 571 §4.5)",
    "REF_THIN": "정유공정 특정 - 감육 (API 571 §5.1.1)",
    "REF_EAC": "정유공정 특정 - 환경균열 (API 571 §5.1.2)",
    "REF_ETC": "정유공정 특정 - 기타 (API 571 §5.1.3)",
}


def category_of(dm_id: str) -> str:
    if dm_id.startswith("4.2."):
        return "MECH"
    if dm_id.startswith("4.3."):
        return "THIN"
    if dm_id.startswith("4.4."):
        return "HTC"
    if dm_id.startswith("4.5."):
        return "EAC"
    if dm_id.startswith("5.1.1."):
        return "REF_THIN"
    if dm_id.startswith("5.1.2."):
        return "REF_EAC"
    return "REF_ETC"


# ---------------------------------------------------------------- 설비 종류
EQUIPMENT = {
    "HEATER": "가열로 (Fired Heater) / 가열로 튜브",
    "BOILER": "보일러 / 폐열회수보일러 (WHB, HRSG)",
    "EXCHANGER": "열교환기 (Shell & Tube)",
    "AIRCOOLER": "공랭식 열교환기 (Air Cooler / REAC)",
    "CONDENSER": "응축기 (Overhead Condenser)",
    "TOWER": "탑조 / 컬럼 (Tower, Column)",
    "REACTOR": "반응기 (Reactor)",
    "DRUM": "드럼 (Drum, Separator, KO Drum)",
    "VESSEL": "압력용기 (Vessel)",
    "TANK": "저장탱크 (Storage Tank, 상압)",
    "SPHERE": "구형탱크 (Sphere, 가압저장)",
    "PIPING": "배관 (Piping)",
    "PIPING_UG": "지중배관 (Underground Piping)",
    "PUMP": "펌프 / 회전기기 케이싱",
    "VALVE": "밸브 / 제어밸브 / 안전밸브",
    "BELLOWS": "벨로우즈 / 신축이음",
    "INTERNALS": "내부부속 (Tray, Cyclone, Support, Baffle)",
    "STACK": "스택 / 덕트 / 배기계통",
    "STRUCTURE": "구조물 / 서포트",
    "INSTRUMENT": "계장 튜빙 / 소구경 배관",
    "BOLT": "볼트 / 체결부",
}

# 사용자 표기 → 표준 설비코드
EQUIPMENT_ALIAS = {
    "HEATER": ["heater", "가열로", "히터", "퍼니스", "furnace", "화로", "fired heater", "튜브", "tube",
               "reformer", "리포머", "코일", "coil", "pass", "패스"],
    "BOILER": ["boiler", "보일러", "whb", "hrsg", "폐열", "waste heat", "스팀드럼", "steam drum",
               "이코노마이저", "economizer", "수관", "과열기", "superheater", "탈기기", "deaerator"],
    # 'shell' / '쉘' 단독은 쓰지 않는다 — 용기 동체도 shell 이라 부르고,
    # 재질란의 'SS400 (Shell/Head)' 같은 표기가 열교환기로 오검출된다.
    "EXCHANGER": ["exchanger", "열교환기", "교환기", "e-", "shell side", "shell&tube",
                  "shell 측", "쉘측", "쉘 측", "tube bundle", "번들", "튜브시트",
                  "tubesheet", "채널", "channel", "reboiler", "리보일러", "chiller", "쿨러", "cooler"],
    "AIRCOOLER": ["air cooler", "aircooler", "공랭", "에어쿨러", "reac", "핀튜브", "fin tube", "헤더박스",
                  "header box", "ea-"],
    "CONDENSER": ["condenser", "응축기", "콘덴서", "오버헤드 콘덴서"],
    "TOWER": ["tower", "탑", "컬럼", "column", "da-", "스트리퍼", "stripper", "absorber", "흡수탑",
              "regenerator", "재생탑", "분류탑", "fractionator", "증류탑", "트레이", "tray", "패킹", "packing"],
    "REACTOR": ["reactor", "반응기", "dc-", "촉매", "catalyst bed", "리액터"],
    "DRUM": ["drum", "드럼", "fa-", "세퍼레이터", "separator", "ko drum", "녹아웃", "리플럭스 드럼",
             "reflux drum", "부트", "boot", "환류조"],
    "VESSEL": ["vessel", "용기", "압력용기", "필터", "filter", "스트레이너", "strainer", "accumulator"],
    "TANK": ["tank", "탱크", "저장탱크", "storage tank", "fb-", "탱크 바닥", "bottom plate", "애뉼러",
             "annular", "부상지붕", "floating roof", "쉘 플레이트"],
    "SPHERE": ["sphere", "구형", "구형탱크", "호리존탈", "bullet", "lpg 저장"],
    "PIPING": ["piping", "배관", "라인", "line", "파이프", "pipe", "엘보", "elbow", "티", "tee",
               "reducer", "레듀서", "노즐", "nozzle", "플랜지", "flange", "데드렉", "deadleg", "이송배관",
               "transfer line", "헤더", "header"],
    "PIPING_UG": ["지중", "매설", "underground", "buried", "ug 배관", "지하"],
    "PUMP": ["pump", "펌프", "임펠러", "impeller", "케이싱", "casing", "ga-", "compressor", "압축기"],
    "VALVE": ["valve", "밸브", "제어밸브", "control valve", "psv", "안전밸브", "안전변", "slide valve",
              "오리피스", "orifice", "레귤레이터"],
    "BELLOWS": ["bellows", "벨로우즈", "신축이음", "expansion joint", "익스팬션"],
    "INTERNALS": ["internal", "내부부속", "내부품", "cyclone", "사이클론", "distributor", "분배기",
                  "배플", "baffle", "demister", "데미스터", "collector", "컬렉터", "지지대", "support",
                  "행거", "hanger", "그리드", "grid"],
    "STACK": ["stack", "스택", "덕트", "duct", "연돌", "굴뚝", "플리넘", "plenum", "배기"],
    "STRUCTURE": ["구조물", "structure", "서포트", "스커트", "skirt", "레그", "새들", "saddle", "지지"],
    "INSTRUMENT": ["계장", "instrument", "튜빙", "tubing", "소구경", "small bore", "임펄스", "impulse",
                   "소켓", "socket weld", "분기관", "branch"],
    "BOLT": ["볼트", "bolt", "스터드", "stud", "너트", "체결", "b7", "b7m"],
}

# ---------------------------------------------------------------- 재질
MATERIAL = {
    "CS": "탄소강 (Carbon Steel)",
    "CMo": "C-0.5Mo 강",
    "LAS": "저합금강 (Cr-Mo: 1Cr, 1.25Cr, 2.25Cr, 5Cr, 9Cr)",
    "SS300": "오스테나이트계 스테인리스 (300계: 304/316/321/347)",
    "SS400": "페라이트·마르텐사이트계 스테인리스 (400계: 405/409/410/430/446)",
    "DSS": "듀플렉스 스테인리스 (2205, 2304, 2507)",
    "NI": "니켈기 합금 (Alloy 600/800/625/C276)",
    "A400": "Alloy 400 (Monel)",
    "CU": "구리합금 (황동, 청동, Cu-Ni, Admiralty)",
    "AL": "알루미늄 합금",
    "TI": "티타늄 합금",
    "CI": "주철 (회주철, 구상흑연주철)",
    "HKHP": "내열주강 (HK, HP, HH)",
    "PHSS": "석출경화형 스테인리스 (PH SS)",
    "REF": "내화물 (Refractory)",
    "ALL": "모든 금속·합금",
}

MATERIAL_ALIAS = {
    # ⚠ 국내 도면 표기 주의 — KS 강재 기호 SS400 / SS41 은 '일반구조용 압연강재'로
    #   **탄소강**이다. 아래 SS400 *코드*(400계 스테인리스)와 이름이 같을 뿐 전혀 다르다.
    #   사내 설비 대장에 'SS400 (Shell/Head)' 로 적힌 것은 모두 탄소강이므로 여기에 둔다.
    "CS": ["carbon steel", "탄소강", "cs", "a106", "a105", "a516", "a285", "a53", "sa-516", "sa516",
           "a234", "wpb", "sph", "spps", "연강", "mild steel", "sa-105", "sa-106", "a333",
           "a672", "a283", "a515", "a36", "a516-70", "a106-b", "st37", "sm400",
           "ss400", "ss41", "ss330", "ss490", "sm490", "sm520", "일반구조용", "ks d 3503",
           # EDISON 설계사양에 실제로 적힌 표기 — 열교환기 튜브(A179·A334·A210·A192), 저온 단조(A350 LF2),
           # 탱크·용기 판재(A573·A537·SB42·SB410), KS 압력용기용(SPV50Q), 배관 STPG·보일러 튜브 STB.
           # 4자 이하 별칭은 오른쪽 경계를 요구하므로 'A179N' 은 따로 둔다.
           "a179", "a179n", "sa179", "sa-179", "a192", "a210", "a334", "sa334", "sa-334", "a181", "a350", "lf2",
           "a573", "a537", "sb42", "sb410", "sb46", "spv50q", "spv490", "spv355", "spv 4900", "stpg370", "stpg38",
           "stb35", "stb 35", "stb42", "c.s"],
    "CMo": ["c-0.5mo", "c-0.5 mo", "c-1/2mo", "c-0.5몰리", "a204", "sa-204", "c-mo",
            "a209", "sa209", "sa-209", "t1a", "t1b"],      # A209 T1a: 열교환기 튜브의 C-0.5Mo
    "LAS": ["low alloy", "저합금", "cr-mo", "crmo", "1cr", "1.25cr", "2.25cr", "3cr", "5cr", "9cr",
            "a335", "p11", "p22", "p5", "p9", "p91", "f11", "f22", "a387", "sa-387", "12cr",
            "t11", "t22", "저합금강"],
    "SS300": ["300 series", "300계", "304", "304l", "316", "316l", "317", "321", "347", "310",
              "308", "auste", "오스테", "stainless", "sts304", "sts316", "sus304", "sus316",
              "a312", "tp304", "tp316", "18-8", "cf8", "cf3m",
              "tp316l", "tp321", "tp347", "304ss", "316ss", "1.4301", "1.4401", "1.4404", "1.4541", "cf8m"],
    "SS400": ["400 series", "400계", "405", "409", "410", "410s", "430", "446", "13cr", "페라이트계",
              "마르텐", "martensit", "ferritic", "sts410", "sus410"],
    "DSS": ["duplex", "듀플렉스", "2205", "2304", "2507", "super duplex", "s31803", "s32750", "s32205", "a789", "a790"],
    "NI": ["nickel", "니켈", "alloy 600", "alloy 625", "alloy 800", "800h", "600h", "c276",
           "inconel", "인코넬", "incoloy", "hastelloy", "alloy 825", "alloy 20"],
    "A400": ["alloy 400", "monel", "모넬", "n04400"],
    "CU": ["copper", "구리", "황동", "brass", "청동", "bronze", "admiralty", "어드미럴티", "cu-ni",
           "cuni", "90/10", "70/30", "동합금", "aluminum brass", "알브라스",
           "c44300", "c68700", "c70600", "c71500", "b111", "b395"],   # UNS 번호·ASTM 튜브 규격 (EDISON 표기)
    "AL": ["aluminum", "aluminium", "알루미늄", "al 합금", "5083", "3003", "5454", "5052", "sb209", "en aw", "en-aw"],
    "TI": ["titanium", "티타늄", "티탄", "gr.2", "grade 2 ti", "ti 튜브"],
    "CI": ["cast iron", "주철", "회주철", "gray iron", "ductile iron", "구상흑연", "덕타일"],
    "HKHP": ["hk40", "hp40", "hk-40", "hp-40", "hpm", "내열주강", "heat resistant cast",
             "khr", "x-mert", "xmert", "25cr-35ni", "35cr-45ni", "28cr-48ni", "20cr-32ni",
             "hp-nb", "hp mod", "hpnb", "micro alloy"],
    "PHSS": ["17-4", "ph ss", "석출경화", "precipitation harden", "17-4ph"],
    # 'anchor/안카' 는 넣지 않는다 — 보온 앵커·앵커 볼트가 내화물로 읽혀 CUI 문서가 내화물 열화로 판정됐다.
    "REF": ["refractory", "내화물", "캐스터블", "castable", "내화벽돌", "내화 벽돌", "세라믹화이버",
            "라이닝", "lining", "내화 anchor", "내화물 anchor", "내화 앵커", "castable anchor"],
}

# ---------------------------------------------------------------- 유체 / 환경
FLUID = {
    "HYDROCARBON": "일반 탄화수소 (저온·비부식성)",
    "SOUR_HC": "황 함유 탄화수소 (Sour)",
    "SULFUR_HT": "고온 황 화합물 (>260℃)",
    "H2S_HT": "고온 H2 / H2S (수소화처리)",
    "WET_H2S": "습성 H2S (물상 + H2S)",
    "H2": "수소 (고온·고압)",
    "AMINE": "아민 (MEA/DEA/MDEA, Lean·Rich)",
    "CAUSTIC": "가성소다 (NaOH, KOH)",
    "CHLORIDE": "염화물 함유 수분",
    "HCL": "염산 (HCl)",
    "NH4CL": "염화암모늄 (NH4Cl)",
    "NH4HS": "황화수소암모늄 (NH4HS, 알칼리 사워워터)",
    "HF": "불산 (HF)",
    "H2SO4": "황산 (H2SO4)",
    "H3PO4": "인산 (H3PO4)",
    "PHENOL": "페놀 (Carbolic Acid)",
    "NAPHTHENIC": "나프텐산 (TAN 높은 원유·유분)",
    "ORGANIC_ACID": "유기산 (포름산, 초산 등)",
    "CARBONATE": "탄산염 사워워터 (CO3, pH>7.6)",
    "POLYTHIONIC": "폴리티온산 (황화물+수분+산소, 정지중)",
    "SOUR_WATER": "산성 사워워터 (H2S 高, NH3 低)",
    "AMMONIA": "암모니아 (무수/수용액)",
    "CO2": "이산화탄소 / 탄산 응축수",
    "COOLING_WATER": "냉각수 (담수/해수/기수)",
    "BOILER_WATER": "보일러수 / 급수",
    "STEAM": "증기 / 복수 (Condensate)",
    "FLUE_GAS": "연소가스 (황·염소 함유)",
    "FUEL_ASH": "연료회 (V, Na, S 함유 중유)",
    "CARBURIZING": "침탄성 분위기 (CO, 탄화수소, 코크)",
    "NITRIDING": "질화성 분위기 (NH3, N2 고온)",
    "OXYGEN": "산소 / 부화공기",
    "ETHANOL": "무수 에탄올 (FGE)",
    "SULFATE": "황산염 (Sulfate)",
    "SOIL": "토양 (매설 환경)",
    "AIR_ATM": "대기 / 외기 (습분·염분)",
    "MOLTEN_METAL": "용융 금속 (Zn, Cd, Sn, Pb, Hg)",
    "NONE": "환경 무관 (기계적·열적 요인)",
}

FLUID_ALIAS = {
    "HYDROCARBON": ["hydrocarbon", "탄화수소", "h.c", "hc service", "solvent", "용제",
                    "benzene", "벤젠", "toluene", "톨루엔", "xylene", "자일렌", "styrene",
                    "propylene", "프로필렌", "ethylene", "에틸렌", "butane", "butene",
                    "butadiene", "부타디엔", "off spec", "off gas", "lpg", "naphtha", "납사",
                    "dmf", "nmp", "gas oil", "가스오일", "refrigerant", "냉매",
                    "anti foulant", "flare", "플레어", "effluent", "유출물", "raffinate",
                    "extract", "c2 ", "c3 ", "c4 ", "olefin", "파라핀", "오일"],
    "SOUR_HC": ["sour", "사워", "황화수소", "h2s", "황함유", "고황"],
    "SULFUR_HT": ["고온 황", "황화", "sulfidation", "sulfur", "유황"],
    "H2S_HT": ["h2/h2s", "수소화", "hydrotreat", "hydrocrack", "hds", "수첨", "탈황"],
    "WET_H2S": ["wet h2s", "습성", "습식 h2s", "사워워터", "sour water", "습성 황화수소"],
    "H2": ["수소", "hydrogen", "h2", "리포머", "reformer"],
    "AMINE": ["amine", "아민", "mea", "dea", "mdea", "dga", "흡수액"],
    "CAUSTIC": ["caustic", "가성", "naoh", "가성소다", "koh", "알칼리"],
    # '염소' 는 넣지 않는다 — '잔류염소'(냉각수 살균제 관리값) 안에 들어가
    # 염화물 환경으로 오검출된다. 염화물 이온을 뜻하는 표현만 둔다.
    "CHLORIDE": ["chloride", "brine", "염화물", "염소이온", "염소 이온", "염화이온",
                 # 'cl ' 은 쓰지 않는다 — 이 공장 배관 코드 CL(Caustic Line)이 염화물로 읽혔다
                 "cl-", "해수", "seawater", "염분", "염수"],
    "HCL": ["hcl", "염산", "hydrochloric"],
    "NH4CL": ["nh4cl", "염화암모늄", "암모늄 클로라이드", "salt 석출", "염 석출"],
    "NH4HS": ["nh4hs", "황화수소암모늄", "암모늄바이설파이드", "bisulfide", "바이설파이드"],
    "HF": ["hf", "불산", "hydrofluoric", "불화수소"],
    "H2SO4": ["h2so4", "황산", "sulfuric"],
    "H3PO4": ["h3po4", "인산", "phosphoric"],
    "PHENOL": ["phenol", "페놀"],
    "NAPHTHENIC": ["naphthenic", "나프텐", "nac", "tan", "산가"],
    "ORGANIC_ACID": ["유기산", "organic acid", "포름산", "formic", "초산", "acetic", "개미산"],
    "CARBONATE": ["carbonate", "탄산염", "co3", "acscc"],
    "POLYTHIONIC": ["polythionic", "폴리티온", "pascc", "연폴리티온산"],
    "SOUR_WATER": ["산성 사워", "acid sour water", "산성수"],
    "AMMONIA": ["ammonia", "암모니아", "nh3"],
    "CO2": ["co2", "이산화탄소", "탄산"],
    "COOLING_WATER": ["cooling water", "냉각수", "cw", "순환수", "냉각탑", "cooling tower",
                      "해수", "청수", "process water", "공정수", "fresh water", "담수",
                      "service water", "용수",
                      # 소방수·공업용수·여과수·폐수 — MIC 원문이 명시하는 "fire water systems",
                      # "hydrotest water", "stagnant" 환경. 물이 있는 계통은 모두 냉각수 계열 기구의 대상이다.
                      "fire fighting", "fire water", "소방수", "소화수", "소방 용수", "utility water",
                      "filtered water", "raw water", "industrial water", "공업용수", "sludge water",
                      "waste water", "wastewater", "폐수", "방류수", "water curtain"],
    # 동력팀 수처리 계통(탈염·순수 설비)은 보일러 급수 전처리에 해당하므로
    # 여기에 둔다. R/O 투과수·탈염수는 용존 CO2 로 pH 가 낮아 탄소강을 부식시킨다.
    "BOILER_WATER": ["boiler water", "보일러수", "bfw", "급수", "feedwater",
                     "blowdown", "블로우다운", "취출", "quench water", "퀜치수",
                     "순수", "초순수", "탈염수", "탈염", "demin", "디민", "d/m water",
                     "permeate", "투과수", "r/o water", "ro water", "역삼투",
                     "연수", "보충수", "make-up water", "이온교환", "수지탑",
                     "anion tower", "cation tower", "mixed bed"],
    "STEAM": ["steam", "스팀", "증기", "복수", "condensate", "응축수", "드레인"],
    "FLUE_GAS": ["flue gas", "연소가스", "배가스", "배기가스", "이슬점", "dew point"],
    "FUEL_ASH": ["연료회", "fuel ash", "바나듐", "vanadium", "중유", "슬래그", "slag"],
    "CARBURIZING": ["침탄", "carburiz", "코크", "coke", "co gas", "메탈더스팅"],
    "NITRIDING": ["질화", "nitrid", "질소"],
    "OXYGEN": ["산소", "oxygen", "o2", "부화공기", "enriched air"],
    "ETHANOL": ["ethanol", "에탄올", "fge", "바이오에탄올"],
    "SULFATE": ["sulfate", "황산염"],
    "SOIL": ["토양", "soil", "매설", "지중", "buried"],
    # '외부' 만으로는 안 된다 — '외부 Pad 시공' 같은 서술이 대기 환경으로 잡힌다.
    "AIR_ATM": ["대기", "외기", "atmospher", "옥외", "우수", "빗물", "결로",
                "외부부식", "외부 부식", "외면부식", "외면 부식", "해풍", "해무"],
    "MOLTEN_METAL": ["용융", "molten", "아연도금", "galvaniz", "수은", "mercury", "납땜", "solder"],
}

# ---------------------------------------------------------------- 손상 형상 (검사원 서술 매칭용)
MORPHOLOGY = {
    "GENERAL_THIN": "전면 감육 (Uniform Thinning)",
    "LOCAL_THIN": "국부 감육 (Local Thinning)",
    "PITTING": "공식 (Pitting)",
    "GROOVING": "홈 부식 (Grooving / Channeling)",
    "CRACK": "균열 (Crack)",
    "CRACK_BRANCH": "가지형 균열 (Branching Crack)",
    "CRACK_IG": "입계 균열 (Intergranular)",
    "CRACK_TG": "입내 균열 (Transgranular)",
    "CRACK_WELD": "용접부·HAZ 균열",
    "BLISTER": "블리스터 / 부풀음",
    "BULGE": "벌징 / 팽창 / 변형",
    "RUPTURE": "파열 / 파단 (Fishmouth)",
    "SCALE": "스케일 / 산화막 / 침적물",
    "SPALLING": "박리 / 탈락",
    "EROSION_PATTERN": "침식 패턴 (말굽·물결·유선형)",
    # 유동이 가속되는 형상부(엘보 외측·티 충돌면·레듀서/오리피스 하류 등)에
    # 감육이 집중된 상태. 단어 하나로 표현되지 않아 별칭 대신
    # dm_screener.parse_observation 에서 '형상부 + 국부감육' 동시 출현으로 잡는다.
    "FLOW_LOCAL_THIN": "유동 형상부 국부 감육 (엘보 외측·티·오리피스 하류 등)",
    "CAVITY_SPONGE": "스펀지형 다공 (Cavitation)",
    "EMBRITTLE": "취화 / 인성저하 (육안 무변화)",
    "HARDNESS_CHANGE": "경도 변화",
    "DEALLOY": "탈합금 (변색·연질화)",
    "LEAK": "누설 (Leak)",
    "DEFORM": "변형 / 처짐 / 뒤틀림",
    "FOULING": "파울링 / 막힘",
    "COATING_FAIL": "도장·라이닝 손상",
}

MORPHOLOGY_ALIAS = {
    "GENERAL_THIN": ["전면부식", "전면 부식", "균일부식", "전면감육", "전면 감육", "일반부식",
                     "general corrosion", "uniform", "두께 감소", "두께감소", "감육", "thinning",
                     "전반적인 부식", "전체적으로 부식"],
    "LOCAL_THIN": ["국부감육", "국부 감육", "국부부식", "국부 부식", "local", "부분 감육", "국소", "국부",
                   "부분적인 부식", "집중 부식"],
    "PITTING": ["공식", "pit", "pitting", "점부식", "핏팅", "피팅", "구멍", "홀", "hole", "관통",
                "천공", "곰보", "요철 부식"],
    "GROOVING": ["홈", "groove", "grooving", "channel", "채널링", "홈형", "고랑", "선상 부식", "띠 모양"],
    # SCC 는 균열이다 — "SCC에 의한 Leak" 처럼 균열 단어 없이 SCC 만 적힌 소견이 많다.
    "CRACK": ["균열", "크랙", "crack", "찢어", "터짐", "갈라짐", "크랙킹", "cracking", "결함 지시",
              "선형지시", "linear indication", "scc", "응력부식균열", "stress corrosion crack"],
    # 맨 '분기'·'가지'·'branch' 는 쓰지 않는다 — "Branch 배관"(분기 배관)·"분기부"(티)·
    # "여러 가지" 가 가지형 균열로 읽혀 캐비테이션·열피로 사례에서 염화물 SCC 가 1위로 올라왔다.
    "CRACK_BRANCH": ["분기 균열", "분기형", "분기 형태", "분기된", "분기하는", "가지형", "가지 모양",
                     "나뭇가지", "branching", "branched", "거미줄", "망상", "spider", "다발 균열",
                     "다수의 균열"],
    "CRACK_IG": ["입계", "intergranular", "결정립계", "ig 균열", "입계균열"],
    "CRACK_TG": ["입내", "transgranular", "tg 균열", "입내균열", "관통립"],
    "CRACK_WELD": ["용접부 균열", "용접 균열", "haz", "열영향부", "weld", "토우", "toe", "비드",
                   "용접선", "seam", "심 균열", "용착부"],
    "BLISTER": ["블리스터", "blister", "부풀", "부풂", "부풀음", "팽윤", "불룩", "표면 융기", "돌출"],
    "BULGE": ["벌징", "bulg", "팽창", "부풀어", "직경 증가", "확관", "swell", "부피 증가"],
    "RUPTURE": ["파열", "파단", "rupture", "fishmouth", "피시마우스", "터진", "개구", "burst",
                "찢어진", "물고기 입"],
    "SCALE": ["스케일", "scale", "산화막", "산화물", "침적", "deposit", "슬러지", "sludge", "퇴적",
              "부착물", "코크", "스케일링", "녹", "rust", "부식생성물"],
    "SPALLING": ["박리", "spall", "탈락", "벗겨", "떨어져", "peel", "박락", "들뜸", "flaking"],
    "EROSION_PATTERN": ["침식", "erosion", "말굽", "horseshoe", "물결", "wave", "유선", "마모",
                        "wear", "긁힘", "직진성", "유동 방향", "매끈한", "광택"],
    "CAVITY_SPONGE": ["캐비테이션", "cavitation", "스펀지", "sponge", "벌집", "다공", "허니컴",
                      "거칠거칠", "곰보형 다공"],
    "EMBRITTLE": ["취화", "취성", "brittle", "embrittle", "인성", "충격치", "무연성", "깨짐", "깨진",
                  "순간 파단", "쉽게 부러", "쉐브론", "chevron", "벽개", "cleavage"],
    "HARDNESS_CHANGE": ["경도", "hardness", "hb", "hv", "hrc", "경화", "연화", "softening"],
    "DEALLOY": ["탈합금", "dealloy", "탈아연", "dezincif", "붉은색", "적색 변색", "구리색",
                "다공질", "긁으면", "손으로 부", "흑연화 부식", "graphitic"],
    "LEAK": ["누설", "leak", "누유", "누수", "새어", "유출", "핀홀", "pinhole", "관통"],
    "DEFORM": ["변형", "deform", "처짐", "sag", "휨", "뒤틀림", "distort", "굽음", "찌그러", "좌굴"],
    "FOULING": ["파울링", "fouling", "막힘", "폐색", "plug", "차압 상승", "효율 저하", "듀티 저하"],
    # 맨 '도장·코팅·라이닝' 은 쓰지 않는다 — "도장 시공"(도장이 있다)이 도장 손상으로 읽혔다.
    # 손상을 뜻하는 수식이 붙은 표현만 둔다.
    "COATING_FAIL": ["도장 열화", "도장 손상", "도장 박리", "도장 들뜸", "도장 탈락", "도장 불량", "도장 발청",
                     "도장부 박리", "도장 벗겨", "코팅 손상", "코팅 박리", "코팅 탈락", "코팅 열화",
                     "coating fail", "coating damage", "coating breakdown", "disbond", "라이닝 손상",
                     "라이닝 탈락", "라이닝 박리", "라이닝 들뜸", "라이닝 균열", "lining fail", "lining damage",
                     "고무 손상", "rubber lining 손상", "에폭시 박리", "에폭시 손상", "도막 손상", "도막 박리",
                     "도막 들뜸", "peel", "블리스터링"],
}

# ---------------------------------------------------------------- 검사(NDE) 기법
NDE = {
    "VT": "육안검사 (VT)",
    "UT": "초음파 두께측정 (UT-T)",
    "UT_SCAN": "초음파 스캔 / C-Scan",
    "UTSW": "횡파 초음파 (SWUT)",
    "PAUT": "위상배열 초음파 (PAUT)",
    "TOFD": "TOFD",
    "AUT_HTHA": "HTHA 전용 고급 UT (backscatter, 속도비)",
    "RT": "방사선투과 (RT / Profile RT)",
    "PT": "침투탐상 (PT)",
    "MT": "자분탐상 (MT)",
    "WFMT": "형광습식자분 (WFMT)",
    "ET": "와전류 (ET)",
    "IRIS": "IRIS (튜브 내면 초음파)",
    "RFEC": "원거리와전류 (RFEC)",
    "ACFM": "ACFM",
    "GWUT": "가이드파 초음파 (GWUT)",
    "PMI": "재질확인 (PMI)",
    "FMR": "현장 금속조직 복제 (FMR / Replica)",
    "HARDNESS": "경도 측정",
    "IR": "적외선 열화상 (IR)",
    "DIM": "치수·직경 측정 (튜브 팽창률 등)",
    "SAMPLE": "시편 채취 / 실험실 분석",
    "CHEM": "공정·수질 분석 (pH, Cl, TAN, H2S 등)",
    "CP": "방식전위 측정 (CP Survey)",
    "COUPON": "부식쿠폰 / 부식전송기",
    "AE": "음향방출 (AE)",
    "HAMMER": "타격 검사 (내화물)",
}
