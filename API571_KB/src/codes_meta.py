# -*- coding: utf-8 -*-
"""석유화학 검사팀이 실제로 인용하는 코드·규격·법규 지식베이스.

API 571 손상기구 KB(kb_meta.py)와 짝을 이룬다.
  손상기구 = "무엇이 왜 손상되었나"
  코드     = "그래서 무엇을 근거로 어떻게 조치해야 하나"

NCR 초안(ncr_draft.py)은 이 둘을 엮어 [문제점]·[원인]·[대책] 문안을 만든다.

────────────────────────────────────────────────────────────────────────
※ 이 파일의 역할과 한계 — `NCR_Audit/src/citations.py` 와 혼동하지 말 것

  · **여기(codes_meta)** = 코드 *카탈로그·라우팅*. 어떤 설비·손상형태·손상기구에
    어떤 코드가 적용되는지를 고르기 위한 것이다. edition·조항은 공개 자료 기준이라
    **NCR 에 그대로 인용할 근거가 아니다.**
  · **NCR_Audit/src/citations.py** = *실제 인용 근거*. 사내 `01 기술자료`의 보유본을
    직접 열어 조항 번호·제목·원문("shall")을 확인해 등록한 것이다.
    **NCR 문안에 조항을 적을 때는 citations.py 를 쓴다.**

※ 판(edition) 표기 주의
  edition 은 2026-08 시점 최신판 기준이다. 사내 보유본이 구판일 수 있으므로
  조항 번호는 판이 바뀌면 이동한다 — topic 으로 찾고 번호는 보유본으로 대조한다.
────────────────────────────────────────────────────────────────────────

필드
  id          코드 식별자
  kind        inspection(검사) / assessment(평가) / repair(수리) / material(재질)
              / nde(비파괴) / design(설계) / rbi(위험기반) / law(국내법규)
  applies_to  taxonomy.EQUIPMENT 코드 (빈 리스트 = 설비 무관)
  triggers    이 코드를 끌어와야 하는 상황 키워드
  morphology  이 코드가 다루는 손상 형태 (taxonomy.MORPHOLOGY)
  clauses     대표 조항 [{ref, topic, text}]
  ncr_use     NCR 문안에서 어떻게 인용하는가
  related_dm  관련 API 571 손상기구 id
"""

CODES = [

# ══════════════════════════════════════════════════════════════════════
# 1. API 검사 코드 — 무엇을 언제 어떻게 검사/판정하는가
# ══════════════════════════════════════════════════════════════════════
{
 "id": "API-510", "kind": "inspection",
 "name_ko": "압력용기 검사 코드", "issuer": "API",
 "name_en": "Pressure Vessel Inspection Code: In-Service Inspection, Rating, Repair, and Alteration",
 "edition": "11th ed. (2022.10)",
 "scope": "운전 중 압력용기의 검사·등급재산정·수리·개조. 압력용기를 보호하는 안전밸브 포함.",
 "applies_to": ["VESSEL", "DRUM", "TOWER", "REACTOR", "EXCHANGER", "CONDENSER", "SPHERE"],
 "triggers": ["감육", "두께", "검사주기", "잔여수명", "부식률", "수리", "개조",
              "재평가", "rerating", "MAWP", "압력시험"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "PITTING", "CRACK", "BLISTER", "BULGE"],
 "clauses": [
   {"ref": "§5", "topic": "검사·시험 실무",
    "text": "내부·외부·운전중 검사의 방법, 두께측정 위치(CML) 선정, 압력시험 요건."},
   {"ref": "§6", "topic": "검사 주기",
    "text": "외부 육안검사는 5년 이내. 내부 또는 운전중 검사는 잔여수명의 1/2 또는 "
            "10년 중 짧은 쪽을 넘지 않는다. RBI(API 580/581) 적용 시 조정 가능."},
   {"ref": "§7", "topic": "검사 데이터 평가",
    "text": "부식률(장기 LTCR·단기 STCR) 산정, 잔여수명 = (t현재 − t최소) / 부식률, "
            "MAWP 재계산. t현재가 t최소 이하이면 잔여수명 0 — 즉시 공학적 평가 필요."},
   {"ref": "§8", "topic": "수리·개조·등급재산정",
    "text": "수리는 검사원 승인 절차를 따른다. 등급재산정(rerating)은 계산 근거와 "
            "검사 이력이 뒷받침될 때만 가능."},
 ],
 "ncr_use": "압력용기 감육 NCR의 기본 근거. [문제점]에 측정두께 대 t최소, "
            "[대책]에 잔여수명 기반 차기 검사주기 재산정을 인용한다.",
 "related_dm": ["4.3.3", "4.4.2", "5.1.1.2", "5.1.1.7"],
 "url": "https://www.api.org/products-and-services/standards/important-standards-announcements/tradeannouncement-api510",
},
{
 "id": "API-570", "kind": "inspection",
 "name_ko": "배관 검사 코드", "issuer": "API",
 "name_en": "Piping Inspection Code: In-service Inspection, Rating, Repair, and Alteration of Piping Systems",
 "edition": "5th ed.",
 "scope": "운전 중 공정배관의 검사·등급재산정·수리·개조.",
 "applies_to": ["PIPING", "PIPING_UG", "INSTRUMENT", "VALVE"],
 "triggers": ["배관", "감육", "두께", "검사주기", "주입점", "injection point",
              "데드렉", "dead leg", "CML", "소구경"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "PITTING", "GROOVING", "EROSION_PATTERN", "CRACK"],
 "clauses": [
   {"ref": "§5", "topic": "검사 실무",
    "text": "CML 선정, 주입점·혼합점·데드렉 등 취약부 집중 검사, 소구경 배관·"
            "계장 튜빙 관리. 5판에서 염화물 환경 스테인리스 튜빙 지침 보강."},
   {"ref": "§6", "topic": "검사 주기 (배관 등급별)",
    "text": "배관을 Class 1~3(및 5)로 분류하여 두께측정·육안검사 주기를 차등 적용. "
            "주기는 잔여수명의 1/2 을 넘지 않는다."},
   {"ref": "§7", "topic": "데이터 평가",
    "text": "부식률·잔여수명·최소요구두께 산정. t최소는 압력설계두께와 구조적 "
            "최소두께 중 큰 값."},
   {"ref": "§8", "topic": "수리·개조",
    "text": "임시 수리(클램프·박스)와 영구 수리의 구분, 용접 수리 요건."},
 ],
 "ncr_use": "배관 NCR의 기본 근거. 주입점·데드렉 손상이면 §5의 취약부 관리 미흡을 "
            "재발방지 대책으로 연결한다.",
 "related_dm": ["4.2.14", "4.3.3", "5.1.1.3", "5.1.1.7", "5.1.1.2"],
 "url": "https://www.api.org/products-and-services/standards/important-standards-announcements/570-574-tradepress",
},
{
 "id": "API-653", "kind": "inspection",
 "name_ko": "상압 저장탱크 검사 코드", "issuer": "API",
 "name_en": "Tank Inspection, Repair, Alteration, and Reconstruction",
 "edition": "5th ed.",
 "scope": "API 650(및 구 API 12C) 상압 저장탱크의 검사·수리·개조·재건설.",
 "applies_to": ["TANK"],
 "triggers": ["탱크", "저장탱크", "바닥판", "annular", "침하", "settlement", "개방검사"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "PITTING", "CRACK", "LEAK", "DEFORM"],
 "clauses": [
   {"ref": "§4", "topic": "적합성 판정",
    "text": "쉘·바닥판·지붕의 최소 허용두께, 침하 평가."},
   {"ref": "§6", "topic": "검사 주기",
    "text": "외부 육안 5년 이내, 내부 개방검사는 바닥판 부식률 기반 최대 20년."},
   {"ref": "§9", "topic": "수리·개조", "text": "바닥판 패치·쉘 판 교체 요건."},
 ],
 "ncr_use": "저장탱크 NCR. 바닥판 부식·누설 시 개방검사 주기 재산정 근거.",
 "related_dm": ["4.3.8", "4.3.9", "4.5.7", "4.3.2"],
 "url": "https://ndttanknicians.com/api-510-vs-653-vs-570-which-code-applies/",
},
{
 "id": "API-RP-571", "kind": "assessment",
 "name_ko": "고정설비 손상기구", "issuer": "API",
 "name_en": "Damage Mechanisms Affecting Fixed Equipment in the Refining Industry",
 "edition": "3rd ed. (2020.03)  ※ 사내 보유본은 2nd ed. (2011)",
 "scope": "정유·석유화학 고정설비에 발생하는 손상기구 66종의 원인·형태·예방·검사.",
 "applies_to": [],
 "triggers": ["손상기구", "damage mechanism", "원인", "메커니즘"],
 "morphology": [],
 "clauses": [
   {"ref": "§4", "topic": "산업 공통 손상기구",
    "text": "4.2 기계·야금 / 4.3 감육 / 4.4 고온부식 / 4.5 환경조력균열."},
   {"ref": "§5", "topic": "정유공정 특정 손상기구",
    "text": "5.1.1 감육 / 5.1.2 환경조력균열 / 5.1.3 기타(HTHA, Ti 수소화)."},
 ],
 "ncr_use": "[원인] 절의 근거. 손상기구 번호·명칭과 Critical Factors 를 인용한다.",
 "related_dm": [],
 "url": "https://inspectioneering.com/tag/api+rp+571",
},
{
 "id": "API-RP-572", "kind": "inspection",
 "name_ko": "압력용기 검사 실무", "issuer": "API",
 "name_en": "Inspection Practices for Pressure Vessels",
 "edition": "—",
 "scope": "압력용기 검사 방법·기법의 실무 지침 (API 510 의 보조).",
 "applies_to": ["VESSEL", "DRUM", "TOWER", "REACTOR", "SPHERE"],
 "triggers": ["검사방법", "검사실무", "내부검사"],
 "morphology": [],
 "clauses": [{"ref": "—", "topic": "검사 기법", "text": "용기 부위별 검사 항목·기법 선정 지침."}],
 "ncr_use": "검사 방법의 적정성을 논할 때 보조 근거.",
 "related_dm": [],
 "url": "https://inspectioneering.com/tag/api+rp+572",
},
{
 "id": "API-RP-573", "kind": "inspection",
 "name_ko": "가열로·보일러 검사", "issuer": "API",
 "name_en": "Inspection of Fired Boilers and Heaters",
 "edition": "—",
 "scope": "가열로·보일러의 튜브·내화물·연소계통 검사.",
 "applies_to": ["HEATER", "BOILER", "STACK"],
 "triggers": ["가열로", "보일러", "튜브", "내화물", "튜브스킨", "팽창률", "코크"],
 "morphology": ["BULGE", "RUPTURE", "SCALE", "SPALLING", "GENERAL_THIN", "DEFORM"],
 "clauses": [
   {"ref": "—", "topic": "튜브 검사",
    "text": "튜브 외경 팽창률(크리프 신율) 측정, 두께측정, 튜브스킨 온도 관리, "
            "내화물 상태 점검."},
 ],
 "ncr_use": "가열로 튜브 벌징·과열 NCR 의 검사 방법 근거. 팽창률 판정기준 인용.",
 "related_dm": ["4.2.8", "4.2.10", "4.2.11", "4.4.1", "4.4.6", "4.2.18"],
 "url": "https://inspectioneering.com/tag/api+rp+573",
},
{
 "id": "API-RP-574", "kind": "inspection",
 "name_ko": "배관 부품 검사 실무", "issuer": "API",
 "name_en": "Inspection Practices for Piping System Components",
 "edition": "5th ed.",
 "scope": "배관 부품(밸브·플랜지·피팅 등) 검사 실무. API 570 의 보조.",
 "applies_to": ["PIPING", "PIPING_UG", "VALVE", "INSTRUMENT"],
 "triggers": ["배관부품", "밸브", "플랜지", "검사위치", "튜빙"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "EROSION_PATTERN"],
 "clauses": [
   {"ref": "—", "topic": "검사 위치 선정",
    "text": "5판에서 검사 활동·위치 선정 지침 확대, 염화물 환경 스테인리스 튜빙 "
            "지침 추가, 검사결과 평가·FFS·재평가·수리 안내 보강."},
 ],
 "ncr_use": "배관 CML 선정의 적정성, 소구경 튜빙 손상 시 근거.",
 "related_dm": ["4.5.1", "4.2.17"],
 "url": "https://www.api.org/products-and-services/standards/important-standards-announcements/570-574-tradepress",
},
{
 "id": "API-RP-576", "kind": "inspection",
 "name_ko": "안전밸브 검사", "issuer": "API",
 "name_en": "Inspection of Pressure-Relieving Devices",
 "edition": "—",
 "scope": "안전밸브·파열판 등 압력방출장치의 검사·시험·정비.",
 "applies_to": ["VALVE"],
 "triggers": ["안전밸브", "PSV", "파열판", "압력방출", "seat leak", "설정압"],
 "morphology": ["LEAK", "FOULING", "PITTING"],
 "clauses": [{"ref": "—", "topic": "검사·시험 주기",
              "text": "서비스 심각도에 따른 분해점검·설정압 시험 주기."}],
 "ncr_use": "안전밸브 누설·고착 NCR 근거.",
 "related_dm": [],
 "url": "https://inspectioneering.com/",
},
{
 "id": "API-RP-577", "kind": "nde",
 "name_ko": "용접 검사·야금", "issuer": "API",
 "name_en": "Welding Processes, Inspection, and Metallurgy",
 "edition": "—",
 "scope": "용접 공정·검사·야금 기초. 용접 결함 판별과 검사원 지침.",
 "applies_to": [],
 "triggers": ["용접", "용접부", "HAZ", "welder", "WPS", "PQR", "경도", "예열", "PWHT"],
 "morphology": ["CRACK_WELD", "CRACK", "HARDNESS_CHANGE"],
 "clauses": [
   {"ref": "—", "topic": "용접 결함과 검사",
    "text": "용접 결함 유형, 검사 기법 선정, 용접부 경도·PWHT 의 의미."},
 ],
 "ncr_use": "용접부 균열·경도 초과 NCR 의 기술 근거. 수리 용접 절차 요건과 함께 인용.",
 "related_dm": ["4.2.19", "4.2.12", "5.1.2.2", "5.1.2.4", "5.1.2.5", "4.5.3"],
 "url": "https://inspectioneering.com/",
},
{
 "id": "API-RP-578", "kind": "material",
 "name_ko": "재질 확인 (PMI)", "issuer": "API",
 "name_en": "Material Verification Program for New and Existing Assets",
 "edition": "—",
 "scope": "신규·기존 설비의 재질 확인(PMI) 프로그램. 재질 혼입(mix-up) 방지.",
 "applies_to": [],
 "triggers": ["PMI", "재질확인", "재질혼입", "mix-up", "저Si", "합금확인", "성분분석"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN"],
 "clauses": [
   {"ref": "—", "topic": "PMI 대상·범위",
    "text": "합금 설비의 재질 확인 범위와 빈도. 황화부식 환경의 저실리콘 탄소강, "
            "고온 수소 환경의 Cr-Mo 강 등 오시공이 치명적인 계통을 우선한다."},
 ],
 "ncr_use": "재질 혼입이 원인일 때 [대책]에 PMI 전수조사를 인용한다. "
            "황화부식(4.4.2) NCR 의 단골 근거.",
 "related_dm": ["4.4.2", "5.1.1.5", "5.1.1.7", "5.1.3.1"],
 "url": "https://inspectioneering.com/",
},

# ══════════════════════════════════════════════════════════════════════
# 2. 적합성 평가 · 위험기반 검사
# ══════════════════════════════════════════════════════════════════════
{
 "id": "API-579", "kind": "assessment",
 "name_ko": "적합성 평가 (FFS)", "issuer": "API / ASME",
 "name_en": "API 579-1/ASME FFS-1 Fitness-For-Service",
 "edition": "4th ed. (2021.12)",
 "scope": "손상이 확인된 설비를 계속 사용할 수 있는지 정량 평가. 손상 유형별 Part 구성.",
 "applies_to": ["VESSEL", "DRUM", "TOWER", "REACTOR", "EXCHANGER", "PIPING", "TANK",
                "SPHERE", "CONDENSER", "AIRCOOLER"],
 "triggers": ["적합성", "FFS", "계속사용", "잔여수명", "허용여부", "평가", "Level 1", "Level 2"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "PITTING", "CRACK", "BLISTER",
                "BULGE", "DEFORM", "RUPTURE"],
 "clauses": [
   {"ref": "Part 3", "topic": "취성파괴", "text": "MAT 평가, 저온 취성파괴 회피."},
   {"ref": "Part 4", "topic": "전면 감육", "text": "균일 감육의 허용 여부·잔여수명."},
   {"ref": "Part 5", "topic": "국부 감육", "text": "국부 두께감소(LTA)의 평가."},
   {"ref": "Part 6", "topic": "공식", "text": "공식 손상의 평가."},
   {"ref": "Part 7", "topic": "블리스터·HIC/SOHIC", "text": "수소 유기 손상의 평가."},
   {"ref": "Part 8", "topic": "용접 부정합·변형", "text": "misalignment, 쉘 변형."},
   {"ref": "Part 9", "topic": "균열형 결함", "text": "균열의 허용 여부(FAD) 평가."},
   {"ref": "Part 10", "topic": "크리프", "text": "고온 크리프 손상 평가."},
   {"ref": "Part 11", "topic": "화재 손상", "text": "화재 노출 설비 평가."},
   {"ref": "Part 12", "topic": "덴트·거우지", "text": "기계적 함몰·홈."},
   {"ref": "Part 13", "topic": "라미네이션", "text": "층상 결함."},
   {"ref": "Part 14", "topic": "피로", "text": "반복하중 손상 평가."},
 ],
 "ncr_use": "t최소 미달·균열 발견 시 [대책]의 핵심. 손상 형태에 맞는 Part 를 지정해 "
            "'계속 사용 가부를 FFS Level n 으로 평가' 로 쓴다.",
 "related_dm": ["4.2.7", "5.1.2.3", "4.2.8"],
 "url": "https://blog.ansi.org/ansi/fitness-for-service-api-579-asme-ffs-1-2021/",
},
{
 "id": "API-RP-580", "kind": "rbi",
 "name_ko": "위험기반검사(RBI) 요소", "issuer": "API",
 "name_en": "Elements of a Risk-Based Inspection Program",
 "edition": "—",
 "scope": "RBI 프로그램의 구성 요소와 최소 요건(정성적 틀).",
 "applies_to": [],
 "triggers": ["RBI", "위험기반", "검사주기 연장", "위험도"],
 "morphology": [],
 "clauses": [{"ref": "—", "topic": "RBI 요소",
              "text": "손상기구 식별 → 파손확률·결과 평가 → 위험 산정 → 검사계획."}],
 "ncr_use": "검사주기 조정의 절차적 근거. API 510/570/653 이 RBI 적용을 허용한다.",
 "related_dm": [],
 "url": "https://inspectioneering.com/tag/api+rp+580",
},
{
 "id": "API-RP-581", "kind": "rbi",
 "name_ko": "위험기반검사(RBI) 정량 기술", "issuer": "API",
 "name_en": "Risk-Based Inspection Technology",
 "edition": "3rd ed.",
 "scope": "RBI 의 정량 계산 방법론(손상계수, 파손확률, 결과 면적).",
 "applies_to": [],
 "triggers": ["RBI", "정량", "손상계수", "파손확률", "위험도 계산"],
 "morphology": [],
 "clauses": [{"ref": "—", "topic": "정량 RBI",
              "text": "손상기구별 손상계수(DF) 산정과 검사 유효성 반영."}],
 "ncr_use": "검사주기 재산정을 정량 근거로 제시할 때.",
 "related_dm": [],
 "url": "https://inspectioneering.com/tag/api+rp+581",
},
{
 "id": "API-RP-583", "kind": "assessment",
 "name_ko": "보온재 하부 부식 (CUI)", "issuer": "API",
 "name_en": "Corrosion Under Insulation and Fireproofing",
 "edition": "—",
 "scope": "CUI·CUF 의 설계·유지·검사·완화 실무.",
 "applies_to": ["PIPING", "VESSEL", "DRUM", "TOWER", "TANK", "EXCHANGER", "SPHERE"],
 "triggers": ["CUI", "보온", "보온재", "단열", "외면부식", "재킷", "방수"],
 "require_kw": ["보온", "단열", "insulation", "cui", "재킷", "외면", "옥외"],
 "morphology": ["LOCAL_THIN", "PITTING", "GENERAL_THIN", "CRACK_BRANCH", "COATING_FAIL"],
 "clauses": [
   {"ref": "—", "topic": "CUI 관리",
    "text": "CUI 취약 온도역 설비 목록화, 보온재·재킷·도장 사양, 검사 우선순위 "
            "선정과 보온 제거 범위 결정."},
 ],
 "ncr_use": "CUI(4.3.3) NCR 의 [대책] 근거 — 도장 사양 상향, 방수 재킷 보수, "
            "CUI 검사 프로그램 편입.",
 "related_dm": ["4.3.3", "4.5.1", "4.3.2"],
 "url": "https://inspectioneering.com/tag/api+rp+583",
},
{
 "id": "API-RP-584", "kind": "assessment",
 "name_ko": "건전성 운전 범위 (IOW)", "issuer": "API",
 "name_en": "Integrity Operating Windows",
 "edition": "—",
 "scope": "설비 건전성을 위협하는 공정변수의 운전 한계(IOW) 설정·감시·대응.",
 "applies_to": [],
 "triggers": ["IOW", "운전범위", "운전한계", "공정변수", "TAN", "염소", "pH", "유속", "온도관리"],
 "morphology": [],
 "clauses": [
   {"ref": "—", "topic": "IOW 설정",
    "text": "손상기구별 임계 공정변수(온도·유속·TAN·염화물·pH·NH4HS 농도 등)에 "
            "한계값을 정하고 이탈 시 대응 절차를 규정."},
 ],
 "ncr_use": "운전조건 이탈이 원인일 때 [대책]의 재발방지 — 해당 변수의 IOW 설정·감시.",
 "related_dm": ["5.1.1.7", "5.1.1.2", "5.1.1.3", "4.4.2", "5.1.3.1"],
 "url": "https://inspectioneering.com/journal/2011-09-01/23/new-and-revised-api-inspection",
},
{
 "id": "API-RP-585", "kind": "assessment",
 "name_ko": "설비 건전성 사고조사", "issuer": "API",
 "name_en": "Pressure Equipment Integrity Incident Investigation",
 "edition": "—",
 "scope": "압력설비 건전성 사고의 조사 절차와 근본원인 분석.",
 "applies_to": [],
 "triggers": ["사고조사", "근본원인", "RCA", "누출사고", "파열"],
 "morphology": ["RUPTURE", "LEAK"],
 "clauses": [{"ref": "—", "topic": "조사 절차",
              "text": "증거 보전, 파면·시편 분석, 근본원인 도출, 재발방지 도출."}],
 "ncr_use": "누출·파열 등 중대 손상 NCR 에서 조사 절차의 근거.",
 "related_dm": [],
 "url": "https://inspectioneering.com/tag/api+rp+585",
},
{
 "id": "API-RP-941", "kind": "material",
 "name_ko": "고온 수소 침식 (Nelson 곡선)", "issuer": "API",
 "name_en": "Steels for Hydrogen Service at Elevated Temperatures and Pressures",
 "edition": "—",
 "scope": "고온·고압 수소 환경에서 강재의 사용 한계(Nelson 곡선).",
 "applies_to": ["REACTOR", "EXCHANGER", "PIPING", "VESSEL", "HEATER"],
 "triggers": ["HTHA", "수소침식", "Nelson", "수소분압", "C-0.5Mo"],
 "morphology": ["CRACK_IG", "BLISTER", "RUPTURE"],
 "clauses": [
   {"ref": "—", "topic": "Nelson 곡선",
    "text": "재질별 온도-수소분압 안전 사용 한계. C-0.5Mo 강은 곡선에서 제외되어 "
            "별도 취급한다."},
 ],
 "ncr_use": "HTHA(5.1.3.1) NCR 의 핵심 근거. 운전 온도·수소분압 이력을 곡선에 대조.",
 "related_dm": ["5.1.3.1", "4.4.4"],
 "url": "https://inspectioneering.com/",
},
{
 "id": "API-RP-939C", "kind": "material",
 "name_ko": "황화부식 손상 예방", "issuer": "API",
 "name_en": "Guidelines for Avoiding Sulfidation (Sulfidic) Corrosion Failures in Oil Refineries",
 "edition": "—",
 "scope": "정유설비 황화부식 파손 예방 지침.",
 "applies_to": ["HEATER", "PIPING", "VESSEL", "TOWER", "EXCHANGER"],
 "triggers": ["황화부식", "sulfidation", "저Si", "실리콘", "고온 황"],
 "morphology": ["GENERAL_THIN"],
 "clauses": [
   {"ref": "—", "topic": "저실리콘 탄소강",
    "text": "Si 0.10% 미만 탄소강은 예측보다 훨씬 빠르게 황화부식된다. PMI 로 "
            "전수 확인하고 교체 대상을 선별한다."},
 ],
 "ncr_use": "황화부식(4.4.2) NCR 에서 저Si 탄소강 혼입 여부 확인을 [대책]에 인용.",
 "related_dm": ["4.4.2", "5.1.1.5"],
 "url": "https://inspectioneering.com/",
},

# ══════════════════════════════════════════════════════════════════════
# 3. ASME — 설계 · 비파괴 · 용접 · 수리
# ══════════════════════════════════════════════════════════════════════
{
 "id": "ASME-VIII-1", "kind": "design",
 "name_ko": "압력용기 설계 (BPVC Sec. VIII Div.1)", "issuer": "ASME",
 "name_en": "BPVC Section VIII Division 1 — Rules for Construction of Pressure Vessels",
 "edition": "2023",
 "scope": "압력용기 설계·제작·검사 규정. 최소요구두께 산정의 원전거.",
 "applies_to": ["VESSEL", "DRUM", "TOWER", "REACTOR", "EXCHANGER", "SPHERE", "CONDENSER"],
 "triggers": ["최소두께", "t최소", "설계두께", "MAWP", "설계압력", "UG-27"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN"],
 "clauses": [
   {"ref": "UG-27", "topic": "쉘 두께 계산",
    "text": "내압을 받는 원통·구형 쉘의 최소요구두께 산정식."},
   {"ref": "UG-99/100", "topic": "압력시험", "text": "수압·기압 시험 요건."},
 ],
 "ncr_use": "t최소의 산출 근거. [문제점]에서 측정두께를 t최소와 비교할 때 인용.",
 "related_dm": [],
 "url": "https://www.asme.org/codes-standards",
},
{
 "id": "ASME-B31.3", "kind": "design",
 "name_ko": "공정 배관 (B31.3)", "issuer": "ASME",
 "name_en": "Process Piping",
 "edition": "2022",
 "scope": "공정배관의 설계·재료·제작·검사·시험.",
 "applies_to": ["PIPING", "INSTRUMENT", "VALVE"],
 "triggers": ["배관설계", "최소두께", "B31.3", "허용응력", "배관시험"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN"],
 "clauses": [
   {"ref": "§304", "topic": "압력설계",
    "text": "직관·엘보·분기의 최소요구두께 산정."},
   {"ref": "§341", "topic": "검사·시험", "text": "제작 후 검사 및 압력시험 요건."},
 ],
 "ncr_use": "배관 t최소의 산출 근거. 수리 후 재시험 요건.",
 "related_dm": [],
 "url": "https://www.asme.org/codes-standards",
},
{
 "id": "ASME-B31.1", "kind": "design",
 "name_ko": "동력 배관 (B31.1)", "issuer": "ASME",
 "name_en": "Power Piping",
 "edition": "2022",
 "scope": "보일러 외부 배관 등 동력계통 배관.",
 "applies_to": ["PIPING", "BOILER"],
 "triggers": ["스팀배관", "보일러배관", "B31.1"],
 "morphology": ["GENERAL_THIN"],
 "clauses": [{"ref": "§104", "topic": "압력설계", "text": "최소요구두께 산정."}],
 "ncr_use": "스팀·보일러 계통 배관 t최소 근거.",
 "related_dm": ["4.3.5", "4.3.6"],
 "url": "https://www.asme.org/codes-standards",
},
{
 "id": "ASME-V", "kind": "nde",
 "name_ko": "비파괴검사 (BPVC Sec. V)", "issuer": "ASME",
 "name_en": "BPVC Section V — Nondestructive Examination",
 "edition": "2023",
 "scope": "UT·RT·PT·MT·ET 등 비파괴검사 방법과 절차 요건.",
 "applies_to": [],
 "triggers": ["비파괴", "NDE", "UT", "RT", "PT", "MT", "검사절차", "교정"],
 "morphology": [],
 "clauses": [
   {"ref": "Art. 4", "topic": "초음파", "text": "UT 검사 절차·교정."},
   {"ref": "Art. 2", "topic": "방사선", "text": "RT 검사 절차·상질."},
   {"ref": "Art. 6/7", "topic": "PT / MT", "text": "침투·자분탐상 절차."},
 ],
 "ncr_use": "[대책]의 추가 검사 지시에 검사 방법의 절차 근거로 인용.",
 "related_dm": [],
 "url": "https://www.asme.org/codes-standards",
},
{
 "id": "ASME-IX", "kind": "repair",
 "name_ko": "용접 자격 (BPVC Sec. IX)", "issuer": "ASME",
 "name_en": "BPVC Section IX — Welding, Brazing, and Fusing Qualifications",
 "edition": "2023",
 "scope": "용접절차서(WPS)·절차자격(PQR)·용접사 자격.",
 "applies_to": [],
 "triggers": ["용접절차", "WPS", "PQR", "용접사 자격", "수리용접"],
 "morphology": ["CRACK_WELD"],
 "clauses": [{"ref": "QW", "topic": "용접 자격",
              "text": "WPS/PQR 요건과 용접사 기량 자격."}],
 "ncr_use": "수리 용접을 지시할 때 자격 요건의 근거.",
 "related_dm": [],
 "url": "https://www.asme.org/codes-standards",
},
{
 "id": "ASME-PCC-2", "kind": "repair",
 "name_ko": "압력설비·배관 수리", "issuer": "ASME",
 "name_en": "PCC-2 Repair of Pressure Equipment and Piping",
 "edition": "2008(사내 보유본 — 2018판 이후는 Article 206 형식 번호)",
 "scope": "운전 중이거나 정지 중인 압력설비·배관의 수리 방법(용접/기계식/비금속).",
 "applies_to": ["VESSEL", "PIPING", "DRUM", "TOWER", "EXCHANGER", "TANK", "SPHERE"],
 "triggers": ["수리", "보수", "패치", "슬리브", "클램프", "오버레이", "복합재",
              "임시조치", "영구조치"],
 "morphology": ["GENERAL_THIN", "LOCAL_THIN", "PITTING", "LEAK", "CRACK"],
 "clauses": [
   {"ref": "Art. 2.1", "topic": "삽입판 용접", "text": "Butt-welded insert plate 수리."},
   {"ref": "Art. 2.2", "topic": "외면 덧살(내면 감육)",
    "text": "external weld overlay to repair internal thinning — 균열이 있으면 사용 불가."},
   {"ref": "Art. 2.6", "topic": "전둘레 보강 슬리브",
    "text": "full encirclement steel reinforcing sleeve — Type A(비누설·비성장 결함), "
            "Type B(양 끝 필렛 용접, 누설 결함 가능)."},
   {"ref": "Art. 2.9", "topic": "PWHT 대안",
    "text": "alternatives to PWHT — 코드 인정 방법만, 아민·가성 SCC 환경은 사전 평가."},
   {"ref": "Art. 2.10", "topic": "운전 중 용접",
    "text": "in-service welding onto carbon steel — burn-through·수소균열 관리."},
   {"ref": "Art. 2.11", "topic": "용접 육성·오버레이",
    "text": "weld buildup / overlay / clad restoration — 감육부 육성 수리(감육 한정)."},
   {"ref": "Art. 2.12", "topic": "필렛 덧판",
    "text": "fillet welded patch — 345℃ 이하, lethal 불가."},
   {"ref": "Art. 3.4", "topic": "결함 제거·용접 보수",
    "text": "flaw excavation and weld repair — 균열 제거 후 메움 또는 3:1 블렌딩."},
   {"ref": "Art. 3.5", "topic": "플랜지 보수",
    "text": "flange repair and conversion."},
   {"ref": "Art. 4.1", "topic": "비금속 복합재 수리",
    "text": "composite repair system — 임시·영구 수리."},
 ],
 "ncr_use": "[대책]의 수리 공법 지정 근거. 임시조치(클램프·복합재)와 영구조치"
            "(삽입판·오버레이)를 구분해 제시한다.",
 "related_dm": [],
 "url": "https://www.asme.org/codes-standards/find-codes-standards/repair-of-pressure-equipment-and-piping",
},

# ══════════════════════════════════════════════════════════════════════
# 4. AMPP(NACE) — 부식 방지
# ══════════════════════════════════════════════════════════════════════
{
 "id": "AMPP-SP0198", "kind": "material",
 "name_ko": "보온재 하부 부식 방지", "issuer": "AMPP (NACE)",
 "name_en": "SP0198 Control of Corrosion Under Thermal Insulation and Fireproofing Materials — A Systems Approach",
 "edition": "2017",
 "scope": "CUI 방지를 위한 시스템적 접근 — 부식기구, 기계설계, 보호도장, 보온재, 검사·유지.",
 "applies_to": ["PIPING", "VESSEL", "DRUM", "TOWER", "TANK", "EXCHANGER", "SPHERE"],
 "triggers": ["CUI", "보온", "도장", "방수", "재킷", "보온재 사양"],
 "require_kw": ["보온", "단열", "insulation", "cui", "재킷", "외면", "옥외"],
 "morphology": ["LOCAL_THIN", "PITTING", "COATING_FAIL"],
 "clauses": [
   {"ref": "—", "topic": "도장 사양",
    "text": "CUI 온도역별 보호도장 선정(고온용 실리콘, TSA 등)과 보온재·재킷 사양."},
 ],
 "ncr_use": "CUI NCR 의 도장·보온 사양 개선 근거. API RP 583 과 함께 인용.",
 "related_dm": ["4.3.3", "4.5.1"],
 "url": "https://store.ampp.org/sp0198-2017-sg-control-of-corrosion-under-thermal-insulation-and-fireproofing-materials-a-systems-approach-",
},
{
 "id": "NACE-MR0175", "kind": "material",
 "name_ko": "사워 서비스 재질 요건", "issuer": "AMPP / ISO",
 "name_en": "NACE MR0175 / ISO 15156 — Materials for use in H2S-containing environments",
 "edition": "ISO 15156 (최신판 확인 필요)",
 "scope": "H2S 함유 환경에서 SSC·HIC 를 피하기 위한 재질 선정·경도 한계.",
 "applies_to": ["VESSEL", "PIPING", "DRUM", "TOWER", "EXCHANGER"],
 "triggers": ["사워", "H2S", "SSC", "경도", "HRC 22", "237HB", "재질선정"],
 "morphology": ["CRACK", "CRACK_WELD", "BLISTER", "HARDNESS_CHANGE"],
 "clauses": [
   {"ref": "—", "topic": "경도 한계",
    "text": "사워 환경 탄소강·저합금강의 경도를 제한(통상 HRC 22 / 237HB 이하). "
            "용접부·HAZ 포함."},
 ],
 "ncr_use": "습성 H2S 손상(5.1.2.3)·수소응력균열(5.1.2.4) NCR 에서 용접부 경도 "
            "관리와 PWHT 요구의 근거.",
 "related_dm": ["5.1.2.3", "5.1.2.4", "4.5.6"],
 "url": "https://www.ampp.org/",
},
{
 "id": "NACE-SP0472", "kind": "material",
 "name_ko": "탄소강 용접부 사워 균열 방지", "issuer": "AMPP (NACE)",
 "name_en": "SP0472 Methods and Controls to Prevent In-Service Environmental Cracking of Carbon Steel Weldments in Corrosive Petroleum Refining Environments",
 "edition": "—",
 "scope": "정유 부식환경에서 탄소강 용접부의 환경균열 방지 — 경도 관리, PWHT.",
 "applies_to": ["VESSEL", "PIPING", "DRUM", "TOWER", "EXCHANGER"],
 "triggers": ["용접부 균열", "PWHT", "응력제거", "경도", "아민", "탄산염", "가성"],
 "morphology": ["CRACK_WELD", "CRACK_IG"],
 "clauses": [
   {"ref": "—", "topic": "용접부 경도·PWHT",
    "text": "환경균열 감수성 서비스에서 탄소강 용접부 경도 상한과 응력제거 열처리 요건."},
 ],
 "ncr_use": "아민 SCC(5.1.2.2)·탄산염 SCC(5.1.2.5)·가성 SCC(4.5.3) NCR 의 "
            "[대책] — PWHT 미실시 용접부 조사와 응력제거 시행 근거.",
 "related_dm": ["5.1.2.2", "5.1.2.5", "4.5.3", "5.1.2.3"],
 "url": "https://www.ampp.org/",
},

# ══════════════════════════════════════════════════════════════════════
# 5. 국내 법규 — NCR 의 법적 근거
# ══════════════════════════════════════════════════════════════════════
{
 "id": "KR-고압가스", "kind": "law",
 "name_ko": "고압가스 안전관리법", "issuer": "산업통상자원부 / 한국가스안전공사",
 "name_en": "High-Pressure Gas Safety Control Act",
 "edition": "현행",
 "scope": "고압가스 제조·저장·사용 시설의 허가·검사. 정기검사 및 정밀안전검진 의무.",
 "applies_to": ["VESSEL", "SPHERE", "DRUM", "TOWER", "PIPING", "TANK", "REACTOR"],
 "triggers": ["법정검사", "정기검사", "정밀안전검진", "가스안전", "완성검사", "노후시설"],
 "morphology": [],
 "clauses": [
   {"ref": "정기검사", "topic": "법정 정기검사",
    "text": "고압가스 시설은 법에서 정한 주기로 정기검사를 받는다."},
   {"ref": "정밀안전검진", "topic": "노후시설 정밀안전검진",
    "text": "완성검사증명서를 받은 날부터 15년이 지난 노후시설 중 산업통상자원부령이 "
            "정하는 종류·규모의 시설이 대상."},
 ],
 "ncr_use": "법정검사 대상 설비의 NCR 이면 [대책]에 차기 법정검사 반영을 명시한다. "
            "조치 시한이 법정검사 일정에 구속되는지 확인할 것.",
 "related_dm": [],
 "url": "https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EA%B3%A0%EC%95%95%EA%B0%80%EC%8A%A4%EC%95%88%EC%A0%84%EA%B4%80%EB%A6%AC%EB%B2%95",
},
{
 "id": "KR-KGS", "kind": "law",
 "name_ko": "KGS 코드 (가스 상세기준)", "issuer": "한국가스안전공사",
 "name_en": "KGS Code",
 "edition": "현행",
 "scope": "가스 관계 법령의 시설·기술·검사 기술기준을 코드화한 상세기준.",
 "applies_to": ["VESSEL", "SPHERE", "PIPING", "TANK", "DRUM"],
 "triggers": ["KGS", "상세기준", "가스시설", "기술기준"],
 "morphology": [],
 "clauses": [{"ref": "—", "topic": "상세기준",
              "text": "가스기술기준위원회 심의·산업통상자원부 승인 기술기준."}],
 "ncr_use": "고압가스 설비 NCR 의 국내 기술기준 근거.",
 "related_dm": [],
 "url": "https://www.data.go.kr/data/15064125/fileData.do",
},
{
 "id": "KR-산안법-PSM", "kind": "law",
 "name_ko": "산업안전보건법 공정안전보고서 (PSM)", "issuer": "고용노동부 / 안전보건공단",
 "name_en": "Process Safety Management (Korea OSH Act)",
 "edition": "현행",
 "scope": "유해·위험물질 규정량 이상 취급 사업장의 중대산업사고 예방 제도. "
          "공정안전자료·위험성평가·안전운전계획·비상조치계획으로 구성.",
 "applies_to": [],
 "triggers": ["PSM", "공정안전", "중대산업사고", "위험성평가", "변경관리", "MOC", "안전운전"],
 "morphology": [],
 "clauses": [
   {"ref": "안전운전계획", "topic": "설비 자체검사·정비",
    "text": "설비의 자체검사 계획과 정비 절차가 안전운전계획에 포함된다."},
   {"ref": "변경관리", "topic": "MOC",
    "text": "재질·운전조건·설계 변경은 변경관리 절차를 거친다."},
 ],
 "ncr_use": "재질 변경·운전조건 변경을 대책으로 제시하면 **반드시 MOC 를 거쳐야** 한다. "
            "[대책]에 변경관리 절차 이행을 명시.",
 "related_dm": [],
 "url": "https://www.law.go.kr/admRulLsInfoP.do?admRulSeq=2100000090715",
},
]
