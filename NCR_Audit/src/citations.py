# -*- coding: utf-8 -*-
"""수정안·NCR 초안에 인용할 코드·스펙 근거 라이브러리.

**여기 실린 조항은 모두 사내 `01 기술자료`의 실제 문서에서 확인한 것이다.**
기억으로 적은 것은 없다. 확인 경로는 `source` 에 남겼다.

새 항목을 추가할 때도 반드시 원문을 열어 조항 번호·제목·요구문("shall")을 확인하고
`quote` 에 원문을 그대로 옮긴 뒤 등록한다. 확인하지 않은 조항은 넣지 않는다.
"""

from __future__ import annotations

REF_ROOT = r"\\Daesan\부서\설비검사팀\01 기술자료"

# ── 문서 목록 (사내 보유본) ──────────────────────────────────────────
DOCS = {
    "API 570": {
        "title": "Piping Inspection Code — In-service Inspection, Rating, "
                 "Repair, and Alteration of Piping Systems (4th Ed., 2016)",
        "path": r"01 Code\02. API\API 570 - 2016년.pdf",
        "note": "**4판(2016) 사본을 인용 기준으로 삼는다.** 같은 폴더의 "
                "'API 570 Piping Inspection.pdf'는 2판(1998, Addendum 4)이고 "
                "조항 번호가 다르다. 'API 570.pdf'는 스캔본. "
                "4판은 TML 을 CML(Condition Monitoring Location)로 바꿨다",
    },
    "API 510": {
        "title": "Pressure Vessel Inspection Code — In-service Inspection, "
                 "Rating, Repair, and Alteration",
        "path": r"01 Code\02. API\API 510 Pressure Vessel Inspection.pdf",
        "note": "텍스트 추출 가능본",
    },
    "API 571": {
        "title": "Damage Mechanisms Affecting Fixed Equipment in the "
                 "Refining Industry (2nd Ed., 2011)",
        "path": r"D:\Cowork\library_for_stationary_equipment\API\API 571_2011.pdf",
        "note": "66개 손상기구 지식베이스로 구축 — API571_KB 참조",
    },
    "API 573": {
        "title": "Inspection of Fired Boilers and Heaters (3rd Ed.)",
        "path": r"01 Code\02. API\API 573 3rd.pdf",
    },
    "API 530": {
        "title": "Calculation of Heater-Tube Thickness in Petroleum Refineries",
        "path": r"01 Code\02. API\API 530_7th.pdf",
    },
    "ASME PCC-2": {
        "title": "Repair of Pressure Equipment and Piping",
        "path": r"01 Code\03. ASME\ASME PCC-2 Repair of Pressure Equipment "
                r"and Piping.pdf",
    },
    "ASME PCC-1": {
        "title": "Guidelines for Pressure Boundary Bolted Flange Joint Assembly",
        "path": r"01 Code\03. ASME\ASME PCC-1_2010.pdf",
    },
    "ASME B31.3": {
        "title": "Process Piping (2020)",
        "path": r"01 Code\03. ASME\ASME B31.3 2020.pdf",
    },
    "HTC-ME-123E": {
        "title": "INSPECTION AND TESTS OF VESSEL & HEAT EXCHANGER (R2)",
        "path": r"02 HTC Engineering Spec\HTC Engineering Spec Mechincal 240415"
                r"\HTC-ME-123E INSPECTION AND TESTS OF VESSEL ＆ HEAT EXCHANGER R2.pdf",
    },
    "HTC-ME-125E": {
        "title": "PMI (Positive Material Identification) (R2)",
        "path": r"02 HTC Engineering Spec\HTC Engineering Spec Mechincal 240415"
                r"\HTC-ME-125E PMI R2.pdf",
    },
}

# ── 조항 (doc, clause, title, quote, 용도) ───────────────────────────
# quote 는 원문 그대로. 번역은 note 에 둔다.
CITES = {
    # ── API 570 4판(2016)에서 새로 확인한 조항들 ──────────────────────
    "API570_CAUSE_INVESTIGATE": {
        "doc": "API 570", "clause": "7.12 Piping Failure and Leak Reports",
        "quote": "Leaks and failures in piping that occur as a result of "
                 "corrosion, cracking or mechanical damage shall be recorded "
                 "and reported to the owner/user. As with other piping "
                 "failures, leaks and failures in piping systems shall be "
                 "investigated to identify and correct the cause of failure. "
                 "See API 585 for more information on how to investigate "
                 "piping failures. Temporary repairs to piping systems shall "
                 "be documented in the inspection records.",
        "source": "API 570 - 2016년.pdf p.60 (문서 페이지) / PDF p.66",
        "note": "누설·파손은 '기록·보고'로 끝나지 않는다. 원인을 규명해 시정하라는 강행규정(shall)이므로, NCR에 원인이 없으면 이 조항을 충족하지 못한다. 임시보수도 검사기록에 남겨야 한다.",
    },
    "API570_MATERIAL_COND": {
        "doc": "API 570", "clause": "5.4.1 (Areas of Deterioration 서론)",
        "quote": "The presence or potential of damage in equipment is "
                 "dependent upon its material of construction, design, "
                 "construction, and operating conditions. The inspector "
                 "should be familiar with these conditions and with the "
                 "causes and characteristics of potential defects and damage "
                 "mechanisms associated with the equipment being inspected.",
        "source": "API 570 - 2016년.pdf PDF p.33",
        "note": "손상기구 판정의 1차 입력이 재질·설계·시공·운전조건이라는 근거. Design Data가 비어 있으면 판정 자체가 성립하지 않는다는 뜻이다.",
    },
    "API570_PLAN_DAMAGE": {
        "doc": "API 570", "clause": "5.1.3 Minimum Contents of an Inspection Plan",
        "quote": "The inspection plan shall contain the inspection tasks and "
                 "schedule required to monitor identified damage mechanisms "
                 "and assure the pressure integrity of the piping systems. "
                 "The plan should: ... h) describe the types of damage "
                 "anticipated or experienced in the piping systems; "
                 "i) define the location of the expected damage;",
        "source": "API 570 - 2016년.pdf PDF p.29",
        "note": "검사계획은 '예상되거나 경험된 손상의 종류'와 '예상 위치'를 기술해야 한다. 그 입력은 이전 검사기록이므로, NCR에서 손상기구를 뽑아낼 수 없으면 다음 계획이 서지 않는다.",
    },
    "API570_FFS": {
        "doc": "API 570", "clause": "7.7 Assessment of Inspection Findings",
        "quote": "Pressure containing components found to have degradation "
                 "that could affect their load carrying capability [pressure "
                 "loads and other applicable loads ...] shall be evaluated "
                 "for continued service or removed from service until "
                 "corrective actions/repairs are performed. Fitness-for-"
                 "Service techniques, such as those documented in "
                 "API 579-1/ASME FFS-1, latest edition, may be used for this "
                 "evaluation.",
        "source": "API 570 - 2016년.pdf PDF p.62",
        "note": "내력에 영향을 줄 열화가 발견되면 계속사용 가능성을 평가하거나 사용을 중지해야 한다. 보수 지시만 있고 요구두께·잔여수명 근거가 없으면 '언제까지 쓸 수 있는가'에 답하지 못한다.",
    },
    "API570_TRACKING": {
        "doc": "API 570",
        "clause": "7.10 Inspection Recommendations for Repair or Replacement",
        "quote": "A list of repair or replacement recommendations (includes "
                 "recommendations for non-conformances) that impact piping "
                 "integrity is required and shall be kept current. The "
                 "recommendation tracking system shall include: a) recommended "
                 "corrective action or repair and date, b) priority or target "
                 "date for recommended action, c) piping system identifier "
                 "... d) list of temporary repairs that may need follow-up "
                 "monitoring and eventual replacement. A management system is "
                 "required for tracking and reviewing outstanding "
                 "recommendations on a periodic basis.",
        "source": "API 570 - 2016년.pdf PDF p.66",
        "note": "보수 권고를 목록으로 관리하고 목표일자와 임시보수 후속 목록을 포함하라는 요구. 발행만 있고 종결 문서가 없는 건, 임시조치로 남은 건이 관리되지 않는다는 지적의 직접 근거다.",
    },

    # ── 임시조치 ─────────────────────────────────────────────────
    "TEMP_REPAIR_DEF": {
        "doc": "API 570", "clause": "3.1.99 temporary repairs",
        "quote": "Repairs made to piping systems in order to restore sufficient "
                 "integrity to continue safe operation until permanent repairs "
                 "can be scheduled and accomplished within a time period "
                 "acceptable to the inspector or piping engineer.",
        "note": "임시조치의 정의 자체가 '영구보수를 언제 할지 정해져 있을 것'을 전제한다. "
                "영구보수 시점이 없는 임시조치는 정의를 벗어난다.",
        "use": ["임시조치", "영구보수 미정", "재발"],
    },
    "TEMP_REPAIR_WELDED": {
        "doc": "API 570", "clause": "8.1.4.1 Temporary Repairs (8.1.4 Welding Repairs 하위)",
        "quote": "For temporary repairs, including on-stream, a full "
                 "encirclement welded split sleeve or box-type enclosure "
                 "designed by the piping engineer may be applied over the "
                 "damaged or corroded area. Longitudinal cracks shall not be "
                 "repaired in this manner unless the piping engineer has "
                 "determined that cracks would not be expected to propagate "
                 "from under the sleeve.",
        "note": "용접식 임시보수는 배관기술자가 설계해야 하고, 종방향 균열은 "
                "전파 가능성 판단 없이 이 방법으로 보수할 수 없다.",
        "use": ["임시조치", "슬리브", "박스", "균열"],
    },
    "TEMP_REPAIR_NONWELD": {
        "doc": "API 570", "clause": "8.1.5 Nonwelding Repairs (On-stream)",
        "quote": "... properly designed and applied enclosure (e.g. bolted "
                 "clamp, other non-welded applied temporary repair). The design "
                 "shall ... temporary leak sealing and leak dissipating devices, "
                 "including valves, shall be removed and appropriate actions "
                 "taken ... inspector and/or piping engineer shall be involved "
                 "in determining ...",
        "note": "비용접 임시보수(클램프·온라인 실링)도 설계가 있어야 하고, "
                "임시 실링 장치는 이후 제거하고 후속 조치를 해야 한다.",
        "use": ["임시조치", "클램프", "온라인 실링"],
    },
    "TEMP_REPAIR_RECORD": {
        "doc": "API 570", "clause": "7.12 Piping Failure and Leak Reports",
        "quote": "Temporary repairs to piping systems shall be documented in the inspection records.",
        "note": "임시보수는 도면·기록에 남겨야 하며, 장기 운전에 부적합한 상태로 "
                "방치되는지 확인 대상이다.",
        "use": ["임시조치", "기록", "이력"],
        "source": "API 570 - 2016년.pdf PDF p.66",
    },

    # ── 복합재(랩핑) 보수 ────────────────────────────────────────
    "COMPOSITE_ARTICLE": {
        "doc": "ASME PCC-2", "clause": "Part 4, Article 4.1 / 4.2",
        "quote": "Article 4.1 Nonmetallic Composite Repair Systems for "
                 "Pipelines and Pipework: High-Risk Applications / "
                 "Article 4.2 ... Low-Risk Applications",
        "note": "복합재 랩핑 보수의 적용 조항. 고위험(4.1)/저위험(4.2) 중 어느 쪽을 "
                "적용했는지 NCR에 명시해야 근거가 성립한다.",
        "use": ["복합재", "랩핑", "wrapping", "임시조치"],
    },
    "COMPOSITE_LIFE": {
        "doc": "ASME PCC-2", "clause": "Article 4.1, 1.4 Repair Life",
        "quote": "The repair life is the useful service period of the Repair "
                 "System, as defined by the design assessment. This may be "
                 "limited by the defect type and service conditions "
                 "(e.g., internal corrosion). The repair life will depend on "
                 "the Repair System.",
        "note": "복합재 보수는 '설계평가로 정한 수명'이 있어야 한다. "
                "시공 횟수·두께만 기록하고 수명이 없으면 조항을 충족하지 못한다.",
        "use": ["복합재", "랩핑", "설계수명"],
    },
    "COMPOSITE_DEFECT": {
        "doc": "ASME PCC-2", "clause": "Article 4.1, 1.5 Defect Assessment",
        "quote": "Defect assessment in the host pipe shall be performed with "
                 "the prevailing standard, e.g., ASME B31G, API 579/ASME FFS-1, "
                 "BS 7910, or equivalent.",
        "note": "'shall' — 모재 결함평가가 의무다. 잔여두께만 적고 적합성평가(FFS)를 "
                "하지 않으면 미충족.",
        "use": ["복합재", "랩핑", "결함평가", "FFS", "잔여두께"],
    },
    "COMPOSITE_QUAL": {
        "doc": "ASME PCC-2", "clause": "Article 4.1, 2.2 Qualification / "
                                       "2.3 Installation",
        "quote": "The use of this Article is limited to those Repair Systems "
                 "for which the qualification testing described in Mandatory "
                 "Appendix II has been completed. ... If the installation "
                 "procedures are not those used in the Repair System "
                 "qualification, then the repair is not in compliance with "
                 "this Article.",
        "note": "제품 자격시험과 '자격시험에 사용한 시공절차' 준수가 조건이다. "
                "시공 횟수를 현장에서 임의 조정하면 조항 적용이 깨진다.",
        "use": ["복합재", "랩핑", "자격", "시공절차"],
    },
    "COMPOSITE_DESIGN": {
        "doc": "ASME PCC-2", "clause": "Article 4.1, 3.3~3.4 (Required Data / "
                                       "Design Methodology), 3.4.11 Design Output",
        "quote": "3.3.1 Original Equipment Design Data / 3.3.2 Maintenance and "
                 "Operational History / 3.3.3 Service Condition Data ... "
                 "3.4.2 Service Temperature Effects ... 3.4.6 Leaking Pipes and "
                 "Vessels ... 3.4.8 Axial Length of Repair ... 3.4.11 Design Output",
        "note": "보수 두께·축방향 길이(L = 결함길이 + 겹침 + 테이퍼)·온도 감쇄계수를 "
                "설계로 산출하고 그 결과(Design Output)를 남겨야 한다.",
        "use": ["복합재", "랩핑", "보수길이", "설계"],
    },

    # ── 용접 보수 ────────────────────────────────────────────────
    "WELD_REPAIR_OPTIONS": {
        "doc": "ASME PCC-2", "clause": "Part 2 Welded Repairs (Article 2.1~2.13)",
        "quote": "Article 2.1 Butt-Welded Insert Plates in Pressure Components / "
                 "2.2 External Weld Overlay to Repair Internal Thinning / "
                 "2.4 Welded Leak Box Repair / 2.6 Full Encirclement Steel "
                 "Reinforcing Sleeves for Piping / 2.7 Fillet Welded Patches "
                 "With Reinforcing Plug Welds / 2.11 Weld Buildup, Weld Overlay, "
                 "and Clad Restoration / 2.12 Fillet Welded Patches",
        "note": "보수 방법을 고를 때 적용 Article을 특정하면 요구되는 설계·검사가 "
                "자동으로 정해진다.",
        "use": ["용접보수", "덧판", "슬리브", "오버레이"],
    },
    "WELD_INSERVICE": {
        "doc": "ASME PCC-2",
        "clause": "Article 2.10 In-Service Welding Onto Carbon Steel Pressure "
                  "Components or Pipelines",
        "quote": "Article 2.10 In-Service Welding Onto Carbon Steel Pressure "
                 "Components or Pipelines",
        "note": "운전 중 용접(온스트림)은 이 Article의 요건(관통 위험·냉각 효과 평가)을 "
                "따라야 한다.",
        "use": ["운전중용접", "온스트림", "hot tap"],
    },
    "PWHT_ALT": {
        "doc": "ASME PCC-2", "clause": "Article 2.9 Alternatives to Postweld "
                                       "Heat Treatment",
        "quote": "Article 2.9 Alternatives to Postweld Heat Treatment",
        "note": "현장에서 PWHT가 어려울 때 대안을 적용하려면 이 조항 근거가 필요하다.",
        "use": ["PWHT", "후열처리"],
    },
    "PWHT_B313": {
        "doc": "ASME B31.3", "clause": "331 HEAT TREATMENT (331.1 General, "
                                       "331.2 Specific Requirements)",
        "quote": "331 HEAT TREATMENT — 331.1 General / 331.1.2 Other Heat "
                 "Treatments / 331.1.4 Heating and Cooling / 331.2 Specific "
                 "Requirements / 331.2.1 Alternative Heat Treatment / "
                 "331.2.3 Dissimilar Materials / 331.2.4 Delayed Heat Treatment",
        "note": "배관 용접부 열처리 요구. 재질·두께별 요구는 331 표를 확인해야 한다.",
        "use": ["PWHT", "후열처리", "용접"],
    },

    # ── 압력설계·두께 ────────────────────────────────────────────
    "PRESSURE_DESIGN": {
        "doc": "ASME B31.3", "clause": "304 PRESSURE DESIGN OF COMPONENTS",
        "quote": "304.1 Straight Pipe / 304.1.2 Straight Pipe Under Internal "
                 "Pressure / 304.2 Curved and Mitered Segments of Pipe / "
                 "304.3 Branch Connections / 304.6 Reducers / "
                 "304.7 Pressure Design of Other Components",
        "note": "교체·보수 후 최소두께와 분기부 보강은 이 조항으로 계산한다. "
                "엘보·분기부는 직관과 다른 식을 쓴다(304.2, 304.3).",
        "use": ["최소두께", "압력설계", "교체", "분기부", "엘보"],
    },
    "PRESSURE_DESIGN_THK": {
        "doc": "API 570", "clause": "3.1.81 pressure design thickness",
        "quote": "Minimum thickness without corrosion allowance based on design "
                 "code calculation ...",
        "note": "'폐기두께'와 '압력설계두께'는 다르다. NCR에 어느 기준인지 명시해야 한다.",
        "use": ["최소두께", "폐기두께"],
    },
    "RETIREMENT_THK": {
        "doc": "API 570", "clause": "7.1 Corrosion Rate Determination / 7.6 Required Thickness Determination",
        "quote": "The required thickness of a pipe shall be the greater of the pressure design thickness or the structural minimum thickness. For services with high risk, the piping engineer should consider increasing the required thickness to provide for unanticipated or unknown loadings, or undiscovered metal loss.",
        "note": "잔여두께만 적는 것으로는 부족하고, 부식률과 폐기두께로 잔여수명을 "
                "산출해 다음 검사·교체 시점을 정해야 한다.",
        "use": ["잔여두께", "부식률", "잔여수명", "폐기두께"],
        "source": "API 570 - 2016년.pdf PDF p.62",
    },
    "TML": {
        "doc": "API 570", "clause": "5.5.4 Thickness Measurement Inspection / 5.7 Condition Monitoring Methods (4판은 TML 대신 CML — 정의 3.1.9)",
        "quote": "Designated areas on piping systems where periodic examinations are conducted in order to assess the condition of the piping. CMLs may contain one or more examination points and utilize multiple inspection techniques that are based on the predicted damage mechanism(s). ... NOTE CMLs now include, but are not limited to what were previously called TMLs.",
        "note": "두께측정 위치(TML)를 지정·기록해야 다음 검사와 비교할 수 있다. "
                "'최소 ○mm'만 적으면 추세를 못 만든다.",
        "use": ["두께측정", "TML", "추세"],
        "source": "API 570 - 2016년.pdf PDF p.11 (3.1.9) / p.39 (5.7)",
    },
    "INSP_INTERVAL": {
        "doc": "API 570", "clause": "6.3 Piping Inspection Planning / Table 1 Recommended Maximum Inspection Intervals",
        "quote": "For Class 1, 2, and 3 piping, the period between thickness measurements for CMLs or circuits should not exceed one-half the remaining life or the maximum intervals recommended in Table 1, whichever is less. Whenever the remaining life is less than four years, the inspection interval may be the full remaining life up to a maximum of two years.",
        "note": "손상 확인 후 다음 검사 주기를 조정해야 한다. NCR에 차기 검사 시점이 "
                "없으면 관리 고리가 끊긴다.",
        "use": ["검사주기", "차기검사"],
        "source": "API 570 - 2016년.pdf PDF p.51",
    },
    "INJECTION_POINT": {
        "doc": "API 570", "clause": "3.1.38 injection point / 5.10 Injection Point Inspection",
        "quote": "Locations where relatively small quantities of materials are "
                 "injected into process streams to control chemistry or other "
                 "process variables. ... Examples of injection points include "
                 "chlorine in reformers, water injection in overhead systems, "
                 "polysulfide ...",
        "note": "주입점은 별도 회로로 관리하고 상·하류 지정 범위를 측정해야 한다. "
                "약품 주입 배관 손상 NCR에 적용된다.",
        "use": ["주입점", "케미컬", "약품주입"],
        "source": "API 570 - 2016년.pdf PDF p.14 (정의) / p.43 (검사)",
    },

    # ── 시험·검사 ────────────────────────────────────────────────
    "TEST_AFTER_REPAIR": {
        "doc": "ASME PCC-2", "clause": "Part 5, Article 5.1 Pressure and "
                                       "Tightness Testing of Piping and Equipment / "
                                       "Article 5.2 NDE in Lieu of Pressure Testing",
        "quote": "Article 5.1 Pressure and Tightness Testing of Piping and "
                 "Equipment / Article 5.2 Nondestructive Examination in Lieu of "
                 "Pressure Testing for Repairs and Alterations",
        "note": "보수 후 시험은 압력시험 또는 이를 대체하는 NDE 중 하나를 근거와 함께 "
                "선택해야 한다. NCR 조치결과에 시험 방법·결과를 남긴다.",
        "use": ["시험", "압력시험", "NDE", "보수후검사"],
    },
    "NDE_B313": {
        "doc": "ASME B31.3", "clause": "341 EXAMINATION / 345 TESTING",
        "quote": "341 EXAMINATION / 345 TESTING",
        "note": "배관 보수·교체 후 검사·시험 요구. 유체 분류(Category)별로 요구가 다르다.",
        "use": ["검사", "시험", "배관교체"],
    },
    "PMI_SPEC": {
        "doc": "HTC-ME-125E", "clause": "PMI (Positive Material Identification)",
        "quote": "HTC-ME-125E PMI R2 — 사내 PMI 시행 기준",
        "note": "재질 오사용·저Si 탄소강 문제는 PMI로 확인한다. 재질 관련 NCR에는 "
                "PMI 결과를 붙여야 근거가 성립한다.",
        "use": ["PMI", "재질확인", "재질오사용"],
    },
    "VESSEL_INSP_SPEC": {
        "doc": "HTC-ME-123E",
        "clause": "4.1 Material Test / 4.4 Inspection and Tests of Welds / "
                  "4.6 Post weld Heat Treatment / 4.7 Visual Inspection / "
                  "4.9 Hydrostatic and Pneumatic Test / 4.10 Radiographic "
                  "Examination / 4.11 Ultrasonic Examination / "
                  "4.12 Magnetic Particle or Liquid Penetrant Examination",
        "note": "용기·열교환기 보수 후 요구되는 시험 항목의 사내 기준.",
        "use": ["용기", "열교환기", "보수후검사", "시험"],
    },

    # ── 플랜지·체결 ──────────────────────────────────────────────
    "FLANGE_ASSEMBLY": {
        "doc": "ASME PCC-1",
        "clause": "Guidelines for Pressure Boundary Bolted Flange Joint Assembly",
        "quote": "ASME PCC-1 — 볼트 체결 순서·토크·재체결 지침",
        "note": "플랜지 누설 NCR의 대책이 '가스켓 교체'에 그치면 재발한다. "
                "체결 절차(순서·토크·윤활)를 PCC-1 기준으로 명시해야 한다.",
        "use": ["플랜지", "누설", "가스켓", "볼트", "체결"],
    },
    "FLANGE_REPAIR": {
        "doc": "ASME PCC-2", "clause": "Article 3.5 Flange Repair and Conversion",
        "quote": "Article 3.5 Flange Repair and Conversion",
        "note": "플랜지 면 손상 보수는 이 조항을 근거로 한다.",
        "use": ["플랜지", "면", "보수"],
    },

    # ── 열교환기 ─────────────────────────────────────────────────
    "HX_REPAIR": {
        "doc": "ASME PCC-2",
        "clause": "Article 3.12 Inspection and Repair of Shell and Tube "
                  "Heat Exchangers",
        "quote": "Article 3.12 Inspection and Repair of Shell and Tube Heat "
                 "Exchangers",
        "note": "튜브 플러깅·교체·튜브시트 보수의 근거 조항.",
        "use": ["열교환기", "튜브", "플러깅", "튜브시트"],
    },

    # ── 가열로 ───────────────────────────────────────────────────
    "HEATER_INSP": {
        "doc": "API 573", "clause": "Inspection of Fired Boilers and Heaters",
        "quote": "API 573 — 가열로·보일러 검사 지침",
        "note": "가열로 튜브·내화물·버너 검사 항목과 판정의 근거.",
        "use": ["가열로", "보일러", "튜브", "내화물"],
    },
    "HEATER_TUBE_THK": {
        "doc": "API 530",
        "clause": "Calculation of Heater-Tube Thickness in Petroleum Refineries",
        "quote": "API 530 — 가열로 튜브 두께(탄성·크리프 영역) 계산",
        "note": "가열로 튜브의 잔여수명·교체 판정은 API 530의 크리프 설계 기준으로 "
                "평가해야 한다. 벌징·직경증가만으로 판정하면 근거가 약하다.",
        "use": ["가열로", "튜브", "크리프", "벌징", "잔여수명", "교체"],
    },

    # ── 손상기구 ─────────────────────────────────────────────────
    "DM_API571": {
        "doc": "API 571", "clause": "손상기구 66종 (§4.2~4.5, §5.1)",
        "quote": "API RP 571 (2nd Ed., 2011) — Damage Mechanisms Affecting "
                 "Fixed Equipment in the Refining Industry",
        "note": "추정원인은 손상기구 ID로 특정하면 대책·검사법이 함께 정해진다. "
                "사내 지식베이스(API571_KB)에 66종이 정리되어 있다.",
        "use": ["추정원인", "손상기구"],
    },
}


def find(*keywords: str) -> list[dict]:
    """용도 키워드로 인용 근거를 찾는다."""
    out = []
    for key, c in CITES.items():
        if any(k in u for k in keywords for u in c["use"]):
            out.append({"key": key, **c})
    return out


def render(c: dict, with_quote: bool = True) -> str:
    """NCR 본문에 넣을 형태로 한 줄 인용을 만든다."""
    s = f"{c['doc']} {c['clause']}"
    if with_quote and c.get("note"):
        s += f" — {c['note']}"
    return s


def doc_path(doc: str) -> str:
    d = DOCS.get(doc, {})
    p = d.get("path", "")
    if p and not p[1:3] == ":\\":
        p = REF_ROOT + "\\" + p
    return p
