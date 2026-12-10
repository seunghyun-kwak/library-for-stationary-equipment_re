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
                 "Rating, Repair, and Alteration (2022)",
        "path": r"D:\Cowork\library_for_stationary_equipment\API\API 510_2022.pdf",
        "note": "**2022판(로컬 사본, DRM)을 인용 기준으로 삼는다.** 공유폴더 "
                "'01 Code\\02. API\\API 510 Pressure Vessel Inspection.pdf'는 "
                "9판(2006)이라 8장 조항 번호가 다르다. 2022판은 PCC-2 를 "
                "새 번호(Article 201·206·209·212 등)로 인용한다. "
                "PDF 쪽 = 인쇄 쪽 + 6",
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
        "title": "Repair of Pressure Equipment and Piping (2008)",
        "path": r"01 Code\03. ASME\ASME PCC-2 Repair of Pressure Equipment "
                r"and Piping.pdf",
        "note": "사내 보유본은 2008판(조항 번호 'Article 2.6' 형식). 2018판 이후는 "
                "'Article 206' 형식으로 번호만 바뀌었다(2.1→201, 2.6→206, "
                "2.9→209, 2.11→211, 2.12→212, 3.4→304). PDF 쪽 = 인쇄 쪽 + 11",
    },
    "ASME PCC-1": {
        "title": "Guidelines for Pressure Boundary Bolted Flange Joint Assembly",
        "path": r"01 Code\03. ASME\ASME PCC-1_2010.pdf",
    },
    "ASME B31.3": {
        "title": "Process Piping (2020)",
        "path": r"01 Code\03. ASME\ASME B31.3 2020.pdf",
        "note": "PDF 쪽 = 인쇄 쪽 + 27",
    },
    "HTC-PI-201E": {
        "title": "ENGINEERING SPECIFICATION FOR PIPING CONSTRUCTION WORKS (R2, 2022-05-02)",
        "path": r"02 HTC Engineering Spec\HTC Engineering Spec Piping 240415"
                r"\HTC-PI-201E PIPING CONSTRUCTION WORKS R2.pdf",
        "note": "사내 배관 시공 사양. 본문 머리글은 'HTC-H-201E'로 찍혀 있다(구 번호). "
                "ME-101E §1.3.6 우선순위상 일반 코드보다 앞선다",
    },
    "HTC-PI-303E": {
        "title": "ENGINEERING SPECIFICATION FOR INSPECTION OF CONSTRUCTION WORKS (R2, 2022-05-02)",
        "path": r"02 HTC Engineering Spec\HTC Engineering Spec Piping 240415"
                r"\HTC-PI-303E INSPECTION OF CONSTRUCTION WORKS R2.pdf",
    },
    "HTC-ME-101E": {
        "title": "ENGINEERING SPECIFICATION FOR PRESSURE VESSELS (R3, 2022-05-02) "
                 "및 Attachment #2 Requirement for Specific Corrosive Environment",
        "path": r"02 HTC Engineering Spec\HTC Engineering Spec Mechincal 240415"
                r"\HTC-ME-101E PRESSURE VESSELS R3.pdf",
        "note": "Attachment #2 는 같은 폴더 'HTC-ME-101E PRESSURE VESSELS "
                "ATTACHMENT #2.pdf'",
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
                                       "Heat Treatment, 2.2 Methods / 2.4 "
                                       "Residual Stress Reduction",
        "quote": "Only methods that are recognized in an applicable code of "
                 "construction or post-construction code, qualified, or as "
                 "justified through performance of a risk assessment evaluation, "
                 "shall be used. ... If reduction of residual stresses in "
                 "weldments is required for successful operation in services "
                 "subject to stress corrosion cracking (e.g., where amines, "
                 "caustics, or carbonates are involved), then alternatives to "
                 "postweld heat treatment shall be evaluated and determined to "
                 "be acceptable for the intended service prior to use.",
        "source": "ASME PCC-2 2008 p.42 (PDF p.53)",
        "note": "PWHT 대안은 코드가 인정한 방법만 쓸 수 있고, 아민·가성·탄산염 "
                "SCC 환경이면 사용 전에 적합성 평가가 필수다.",
        "use": ["PWHT", "후열처리", "PWHT 대안", "템퍼비드"],
    },
    "PWHT_B313": {
        "doc": "ASME B31.3", "clause": "331.1.1 / Table 331.1.1 Postweld Heat "
                                       "Treatment",
        "quote": "PWHT shall be in accordance with the material groupings "
                 "(P-Nos. and Group Nos.) and ranges in Table 331.1.1 except as "
                 "provided in Table 331.1.2 and Table 331.1.3. ... P-No. 1, "
                 "Group Nos. 1–3  595 to 650 (1,100 to 1,200) ... P-No. 4, "
                 "Group Nos. 1 and 2  650 to 705 (1,200 to 1,300) ... P-No. 5A, "
                 "Group No. 1  675 to 760 (1,250 to 1,400) ... 1 h/25 mm "
                 "(1 hr/in.); 15 min min.",
        "source": "ASME B31.3-2020 p.73~74 (PDF p.100~101)",
        "note": "재질(P-No.)별 PWHT 온도·유지시간. 보수 용접의 control thickness 는 "
                "보수할 홈의 깊이다(331.1.3(b)(4)).",
        "use": ["PWHT", "후열처리", "용접"],
    },
    "PWHT_B313_EXEMPT": {
        "doc": "ASME B31.3", "clause": "Table 331.1.3 Exemptions to Mandatory "
                                       "Postweld Heat Treatment",
        "quote": "P-No. 1, all Group Nos.  All  All  A preheat of 95°C (200°F) "
                 "is applied prior to welding on any nominal material thickness "
                 ">25 mm (1 in.) Multiple layer welds are used when the nominal "
                 "material thickness >5 mm (3/16 in.) ... P-No. 5B, Group No. 1 "
                 "... No exemptions from PWHT",
        "source": "ASME B31.3-2020 p.76 (PDF p.103)",
        "note": "B31.3 2020 은 탄소강(P-No.1) PWHT 를 두께와 무관하게 면제한다. "
                "그러나 사내 HTC-PI-201E 는 19mm 이상에 SR 을 요구하므로 사내 "
                "기준이 우선한다. 서비스(가성·아민·습성 H2S) 요구 PWHT 는 면제와 "
                "별개다(331.2.2).",
        "use": ["PWHT", "후열처리", "PWHT 면제"],
    },
    "PWHT_B313_SERVICE": {
        "doc": "ASME B31.3", "clause": "331.2.2 Exceptions to Basic Requirements",
        "quote": "As indicated in para. 331, the basic practices therein may "
                 "require modification to suit service conditions in some cases. "
                 "In such cases, the designer may specify more-stringent "
                 "requirements in the engineering design, including heat "
                 "treatment and hardness limitations for lesser thickness, or "
                 "may specify less stringent heat treatment and hardness "
                 "requirements, including none.",
        "source": "ASME B31.3-2020 p.75 (PDF p.102)",
        "note": "서비스 조건 때문에 두께 면제와 관계없이 PWHT·경도 제한을 걸 수 있다는 "
                "근거. 환경균열 설비는 이 조항과 사내 ME-101E Att.#2 로 요구한다.",
        "use": ["PWHT", "후열처리", "경도", "환경균열"],
    },
    "PREHEAT_B313": {
        "doc": "ASME B31.3", "clause": "330.1 / Table 330.1.1 Preheat Temperatures",
        "quote": "The preheat requirements herein apply to all types of "
                 "welding, including tack welds, repair welds, and seal welds on "
                 "threaded joints. ... 1 Carbon steel ≤25 ≤1 None 10 50 / >25 >1 "
                 "%C ≤0.30 10 50 / >25 >1 %C > 0.30 95 200 ... 4 Alloy steel, "
                 "1/2% < Cr ≤2% All All None 120 250",
        "source": "ASME B31.3-2020 p.71~72 (PDF p.98~99)",
        "note": "보수 용접에도 예열 규정이 그대로 적용된다. 예열 범위는 용접점에서 "
                "75mm 또는 두께의 1.5배 중 큰 값(330.1.4).",
        "use": ["예열", "용접"],
    },

    # ── PCC-2 용접 보수 Article (2008판에서 원문 확인) ───────────────
    "PCC2_SLEEVE": {
        "doc": "ASME PCC-2", "clause": "Article 2.6 Full Encirclement Steel "
                                       "Reinforcing Sleeves for Piping, 1.1.1 / 1.1.2",
        "quote": "The Type A sleeve is not capable of containing internal "
                 "pressure but functions as reinforcement for a defective area. "
                 "It is only used for the repair of defects that are not leaking "
                 "and that are not expected to grow during service, or when the "
                 "damage mechanism and growth rate are fully understood. ... "
                 "Type B sleeves can be used to repair leaking defects or defects "
                 "that may eventually leak and to strengthen pipe having defects "
                 "that reduce the axial load carrying capability of the pipe.",
        "source": "ASME PCC-2 2008 p.24 (PDF p.35)",
        "note": "누설부는 Type B(양 끝 필렛 용접, 압력 유지)만 가능. Type A 는 누설이 "
                "없고 성장하지 않는 결함에만 쓴다. Type B 두께는 최대허용설계압력 "
                "기준, 길이방향 이음효율 0.8(UT 100% 시 1.0) — §3.2.",
        "use": ["슬리브", "용접보수", "누설", "임시조치"],
    },
    "PCC2_OVERLAY_EXT": {
        "doc": "ASME PCC-2", "clause": "Article 2.2 External Weld Overlay to "
                                       "Repair Internal Thinning, 1.1 / 2.2 / 2.3",
        "quote": "This Article does not address the repair of cracked "
                 "components. ... A weld overlay shall not be used for "
                 "structural reinforcement when there is indication of any form "
                 "of cracking. ... In no case should welding be performed without "
                 "a thorough understanding of the medium contained within the "
                 "pressure component.",
        "source": "ASME PCC-2 2008 p.11 (PDF p.22)",
        "note": "내면 감육을 외면 덧살로 보강하는 방법. 균열이 있으면 쓸 수 없다. "
                "수소·HCN·가성·H2S·부타디엔 등은 용접 전 배출해야 한다.",
        "use": ["오버레이", "육성", "감육", "용접보수"],
    },
    "PCC2_BUILDUP": {
        "doc": "ASME PCC-2", "clause": "Article 2.11 Weld Buildup, Weld Overlay, "
                                       "and Clad Restoration, 2.2 / 3.1 / 3.3",
        "quote": "This Article shall apply to wall thinning and does not "
                 "specifically address other types of surface defects. See "
                 "Article 3.4, \"Flaw Excavation and Weld Repair\" for other types "
                 "of surface defects. The remaining base metal thickness shall be "
                 "adequate to accommodate weld buildup. ... The use of weld "
                 "overlay or weld buildup as a permanent repair should include "
                 "consideration of the thinning mechanism and its prevention. ... "
                 "In all cases, the weld overlay thickness and the base metal "
                 "thickness shall at least equal the minimum thickness of the "
                 "undamaged metal.",
        "source": "ASME PCC-2 2008 p.57~58 (PDF p.68~69)",
        "note": "감육부 육성 용접의 근거. 감육에만 쓰고 균열 등 표면결함은 Art. 3.4 로 "
                "간다. 수소 서비스 저합금강은 보수 전 탈수소 열처리 검토(§4.5.1).",
        "use": ["육성", "오버레이", "감육", "용접보수"],
    },
    "PCC2_PATCH": {
        "doc": "ASME PCC-2", "clause": "Article 2.12 Fillet Welded Patches, "
                                       "1(e) / 2(c) / 3.1",
        "quote": "This repair method is generally suitable for service "
                 "temperatures above the nil-ductility temperature of the "
                 "materials of construction up to a maximum design temperature "
                 "of 345°C (650°F). ... This repair method shall not be used for "
                 "lethal service applications or where the damage mechanism, the "
                 "extent of damage, or likely future damage cannot be "
                 "characterized. ... In all cases, an engineering analysis shall "
                 "be performed.",
        "source": "ASME PCC-2 2008 p.63 (PDF p.74)",
        "note": "필렛 덧판은 설계온도 345℃ 이하, lethal 서비스 불가, 손상기구를 모르면 "
                "불가. 공학적 해석이 항상 필요하고 건전부와 25mm 이상 겹친다(3.1(d)).",
        "use": ["덧판", "패치", "용접보수", "임시조치"],
    },
    "PCC2_EXCAVATE": {
        "doc": "ASME PCC-2", "clause": "Article 3.4 Flaw Excavation and Weld "
                                       "Repair, 2.2.3 / 3.1 / 3.2",
        "quote": "When grinding out stress corrosion cracks in stainless steel, "
                 "or in the case of steels that have suffered from anodic stress "
                 "corrosion cracking (such as amine or caustic stress corrosion "
                 "cracking), it is necessary to qualify and control the amount of "
                 "heat generated to avoid making the cracks deeper and longer as "
                 "a result of excessive heat. Steel contaminated with caustic or "
                 "amines can also recrack during welding repairs or thermal "
                 "cutting. Appropriate cleaning procedures shall be used prior to "
                 "excavation or repair.",
        "source": "ASME PCC-2 2008 p.88~89 (PDF p.99~100)",
        "note": "균열은 파내고(그라인딩) 잔여두께가 최소두께 이상이면 3:1 로 다듬어 "
                "그대로 두고(3.1), 미달이면 용접으로 메우거나 FFS 평가(3.2). 아민·"
                "가성 오염 강재는 세척 없이 용접하면 재균열한다.",
        "use": ["균열", "결함제거", "그라인딩", "용접보수", "SCC"],
    },

    # ── API 570 / API 510 보수 용접 ────────────────────────────────
    "API570_PERM_REPAIR": {
        "doc": "API 570", "clause": "8.1.4.2 Permanent Repairs",
        "quote": "Insert patches (flush patches) may be used to repair damaged "
                 "or corroded areas if the following requirements are met: "
                 "a) full-penetration groove welds are provided; b) for Class 1 "
                 "and Class 2 piping systems, the welds shall be 100 % "
                 "radiographed or ultrasonically tested using NDE procedures that "
                 "are approved by the inspector; c) patches may be any shape but "
                 "shall have rounded corners [1 in. (25 mm) minimum radius].",
        "source": "API 570 - 2016년.pdf p.63 (PDF p.69)",
        "note": "배관 영구보수 — 결함 완전 제거 후 용접, 육성, 부분 교체, 삽입판.",
        "use": ["영구보수", "삽입판", "용접보수"],
    },
    "API570_PATCH_TEMP": {
        "doc": "API 570", "clause": "8.1.4.1 Temporary Repairs (fillet-welded patch)",
        "quote": "If the repair area is localized (for example, pitting or "
                 "pinholes) and the SMYS of the pipe is not more than 40,000 psi "
                 "(275,800 kPa), and a Fitness-for-Service analysis shows it is "
                 "acceptable, a temporary repair may be made by fillet welding a "
                 "properly designed split coupling or plate patch over the pitted "
                 "or locally thinned area ... A fillet-welded patch shall not be "
                 "installed on top of an existing fillet-welded patch.",
        "source": "API 570 - 2016년.pdf p.62 (PDF p.68)",
        "note": "배관 필렛 덧판은 국부 손상·SMYS 40ksi 이하·FFS 합격일 때만 임시보수로 "
                "쓴다. 덧판 위 덧판 금지, 인접 덧판 간격 d = 4√(Rt).",
        "use": ["덧판", "패치", "임시조치", "용접보수"],
    },
    "API570_CRACK_CONSULT": {
        "doc": "API 570", "clause": "8.1.3 Approval",
        "quote": "Welding repairs of cracks that occurred in-service should not "
                 "be attempted without prior consultation with the piping "
                 "engineer in order to identify and correct the cause of the "
                 "cracking. Examples are cracks suspected of being caused by "
                 "vibration, thermal cycling, thermal expansion problems, and "
                 "environmental cracking.",
        "source": "API 570 - 2016년.pdf p.62 (PDF p.68)",
        "note": "운전 중 생긴 균열은 원인 규명 전에 용접 보수하지 않는다.",
        "use": ["균열", "용접보수"],
    },
    "API570_PREHEAT_PWHT": {
        "doc": "API 570", "clause": "8.2.3.2 Preheating / 8.2.3.3 PWHT",
        "quote": "NOTE Preheating alone may not be considered as an alternative "
                 "to environmental cracking prevention. Piping systems "
                 "constructed of steels initially requiring PWHT normally are "
                 "postweld heat treated if alterations or repairs involving "
                 "pressure retaining welding are performed. ... f) The PWHT is "
                 "performed for code compliance and not for environmental "
                 "cracking resistance.",
        "source": "API 570 - 2016년.pdf p.64~65 (PDF p.70~71)",
        "note": "원래 PWHT 한 배관은 보수 후에도 PWHT 한다. 국부 PWHT(a~f 조건: 예열 "
                "150℃, 2t 범위, 열전대 2개 이상)는 코드 준수용이고 환경균열 방지용이 "
                "아니다.",
        "use": ["PWHT", "후열처리", "국부 PWHT", "예열", "환경균열"],
    },
    "API570_PWHT_ALT": {
        "doc": "API 570", "clause": "8.2.4.1 General / 8.2.4.2 Preheating Method",
        "quote": "However, prior to using alternative methods, a piping engineer "
                 "shall assure the alternative is suitable based on a "
                 "metallurgical review. The review shall consider factors such as "
                 "the reason for the original PWHT, susceptibility to stress "
                 "corrosion cracking, stresses in the location of the weld, "
                 "susceptibility to high temperature hydrogen attack, "
                 "susceptibility to creep, etc. ... a) The materials shall be "
                 "limited to P-No. 1, Group 1, 2, and 3, and to P-No. 3, Group 1 "
                 "and 2 (excluding Mn-Mo steels in Group 2) ... The weld area "
                 "shall be preheated and maintained at a minimum temperature of "
                 "300°F (150°C) during welding. ... The maximum interpass "
                 "temperature shall not exceed 600 °F (315 °C).",
        "source": "API 570 - 2016년.pdf p.65 (PDF p.71)",
        "note": "PWHT 대신 예열법(150℃, 층간 315℃ 이하)을 쓰려면 배관기술자의 "
                "야금 검토가 선행돼야 하고 대상 재질은 P-No.1·3 으로 한정된다.",
        "use": ["PWHT 대안", "PWHT", "예열"],
    },
    "API510_TEMP_REPAIR": {
        "doc": "API 510", "clause": "8.2.1 General (Temporary Repairs)",
        "quote": "Temporary repairs should be removed and replaced with suitable "
                 "permanent repairs at the next available maintenance "
                 "opportunity. ... Documentation of temporary repairs should "
                 "include: a) location of the temporary repair; b) specific "
                 "details about the repair (e.g., material of construction, "
                 "thickness, size of welds, NDE performed); c) details of "
                 "analyses performed, including engineering calculations "
                 "demonstrating the vessel is fit for service until permanent "
                 "repairs or replacement is completed; d) requirements for future "
                 "inspections; e) due date for installing permanent repair.",
        "source": "API 510 2022 p.50 (PDF p.56)",
        "note": "용기 임시보수 기록 항목 a~e. 영구보수 기한(e)이 없으면 미충족.",
        "use": ["임시조치", "용기", "영구보수 미정"],
    },
    "API510_PATCH": {
        "doc": "API 510", "clause": "8.2.2 Fillet-welded Patches",
        "quote": "Cracks shall not be repaired in this manner unless the "
                 "engineer determines the cracks will not be expected to "
                 "propagate from under the patch. ... Temporary repairs using "
                 "fillet-welded patches shall be approved by an inspector and "
                 "engineer. ... ASME PCC-2, Article 212 may be used for designing "
                 "a fillet-welded patch.",
        "source": "API 510 2022 p.50 (PDF p.56)",
        "note": "용기 필렛 덧판은 임시보수. 덧판 모서리 R 25mm 이상, 덧판 위 덧판 금지.",
        "use": ["덧판", "패치", "임시조치", "용기"],
    },
    "API510_PERM_REPAIR": {
        "doc": "API 510", "clause": "8.3.1 Permanent Repair Techniques / "
                                    "8.3.2 Insert Plates",
        "quote": "Typical permanent repair techniques include the following. "
                 "a) excavating the defect and blend-grinding to contour in "
                 "accordance with API 579-1/ASME FFS-1 ... b) excavating a defect "
                 "and repair welding of the excavation; c) replacing a section or "
                 "the component containing the defect; d) weld overlay of "
                 "corroded area; e) adding strip or plate lining to the interior "
                 "surface. Repairing a crack at a discontinuity, where stress "
                 "concentrations are high (e.g., crack in a nozzle-to-shell "
                 "weld), should not be attempted without prior consultation with "
                 "an engineer.",
        "source": "API 510 2022 p.51~52 (PDF p.57~58)",
        "note": "용기 영구보수 공법. 삽입판은 완전용입·RT(또는 Case 2235 UT)·모서리 "
                "R 25mm(8.3.2).",
        "use": ["영구보수", "삽입판", "용접보수", "용기"],
    },
    "API510_PWHT": {
        "doc": "API 510", "clause": "8.5.2 Local PWHT / 8.6.1 General "
                                    "(alternatives to PWHT)",
        "quote": "f) When PWHT is performed for environmental-assisted cracking "
                 "resistance, a metallurgical review shall be conducted to assess "
                 "whether the procedure is acceptable. ... Prior to using any "
                 "alternative method, a metallurgical review conducted by an "
                 "engineer shall be performed to assure the proposed alternative "
                 "is suitable for the application.",
        "source": "API 510 2022 p.54~55 (PDF p.60~61)",
        "note": "용기 국부 PWHT 조건(a~f)과 PWHT 대안의 야금 검토 의무. PWHT 후 "
                "검사원이 PWHT 차트를 검토해야 한다(8.5.3).",
        "use": ["PWHT", "국부 PWHT", "PWHT 대안", "용기"],
    },

    # ── 사내 HTC Engineering Spec ─────────────────────────────────
    "HTC_PI_PREHEAT": {
        "doc": "HTC-PI-201E", "clause": "4.8.3 (1)(3) / 4.9.2 Preheat",
        "quote": "(1) Steel with carbon content of 0.35% or more shall not be "
                 "used as a weldment nor as a welded structure. ... (3) In "
                 "ambient temperature of 5℃ or below, welding shall be done "
                 "subject to preheating. ... P-1 ... Thickness : 19mm or over  60 "
                 "or above / Ambient Temperature 5℃ or below  40 or above ... "
                 "P-3 ... All 100 - 200 / P-4 ... 150 - 300 / P-5 ... 200 - 350",
        "source": "HTC-PI-201E R2 p.9, p.14~15",
        "note": "사내 배관 예열 기준 — 탄소강 19mm 이상 60℃ 이상, 5℃ 이하 기온 40℃ "
                "이상, A106 Gr.C 80~100℃, P-3 100~200℃, P-4 150~300℃, P-5 "
                "200~350℃. B31.3 Table 330.1.1(탄소강 25mm 이하 10℃)보다 엄격하다.",
        "use": ["예열", "용접", "배관"],
    },
    "HTC_PI_SR": {
        "doc": "HTC-PI-201E", "clause": "4.9.4 S.R. / 4.9.6",
        "quote": "S.R. shall be performed as shown in the following table: "
                 "1 ... (1) Dia.<=24B Thickness 19mm and Over (2) Dia. >24B "
                 "Thickness 38mm and Over ... 600 - 650 ... 3 ... Thickness 16mm "
                 "and Over ... 650-750 ... 5 ... All Thickness ... 720-770 ... "
                 "8 AUSTENITE STAINLESS STEEL PIPE No. SR ... After S.R., hardness "
                 "of heat affected zone shall be measured, and hardness shall not "
                 "exceed the allowable limitation specified in Engineering "
                 "Specification HTC-H-303E.",
        "source": "HTC-PI-201E R2 p.16~17",
        "note": "사내 배관 SR — 탄소강 원주 이음 24B 이하 19mm 이상·24B 초과 38mm "
                "이상, 필렛 목두께 16mm 이상이면 600~650℃, 유지 T/25 시간, "
                "승온·냉각 200×25/T ℃/h 이하(300℃ 이상). B31.3 2020 면제(Table "
                "331.1.3)보다 엄격하다. 원문 P-4 온도가 '700-650'으로 적혀 있어 "
                "적용 시 확인 필요.",
        "use": ["PWHT", "후열처리", "SR", "배관"],
    },
    "HTC_PI_ELECTRODE": {
        "doc": "HTC-PI-201E", "clause": "4.8.3 (8) Selection of electrodes",
        "quote": "Selection of electrodes to be used shall be as specified in "
                 "the following table: ... P-1 ... D4316 E7016 ... P-3 ... "
                 "DT1216 E7016-A1 ... P-4 ... DT2316 E8016-B2 ... P-5 ... "
                 "DT2416 E9016-B3 ... DT2516 E502-16 ... P-8 ... D308-16 E308-16 "
                 "... D316L-16 E316L-16",
        "source": "HTC-PI-201E R2 p.10",
        "note": "재질별 용접봉. 원문 Note (4): D4301·D4303 류는 유독·폭발성 유체 "
                "배관과 19mm 이상 배관에 쓰지 않는다.",
        "use": ["용접봉", "용접", "배관"],
    },
    "HTC_PI_HARDNESS": {
        "doc": "HTC-PI-303E", "clause": "4. Inspection and Test Items — d) Hardness",
        "quote": "P-NO Material Hardness (HB) Max. 1 High tension steel others "
                 "220 (as weld 230) 3 C-0.5 Mo steel 225 4 1-1/4 Cr - 0.5 Mo "
                 "steel 5 2-1/4 Cr - 1 Mo 5 Cr-0.5 Mo 241 The hardness after "
                 "post weld heat treatment shall be less than the specified "
                 "value.",
        "source": "HTC-PI-303E R2 p.15",
        "note": "사내 배관 용접부 경도 상한(HB) — 탄소강 220(용접 그대로 230), "
                "C-½Mo·1¼Cr 225, 2¼Cr·5Cr 241. 측정점은 비드 중앙과 HAZ.",
        "use": ["경도", "PWHT", "배관", "보수후검사"],
    },
    "HTC_PI_RT_EXPAND": {
        "doc": "HTC-PI-303E", "clause": "3.9 (Radiographic inspection)",
        "quote": "At a radiographic inspection, if a welding point test is "
                 "failed, 2 points near the point (one for left side, another "
                 "for right side) shall be inspected. If the result of the "
                 "inspection for the 2 points is also failed, 50% rate of "
                 "radiographic inspection shall be performed to welding points "
                 "which is performed by the same welder. 100% rate of "
                 "radiographic inspection shall be performed if there is a "
                 "failed welding point at the 50% rate of radiographic "
                 "inspection.",
        "source": "HTC-PI-303E R2 p.13",
        "note": "RT 불합격 시 확대 검사 순서. NDE 비율 자체는 §2.1 표(압력등급·유체 "
                "범주·재질)로 정한다. 수소 99% 이상·판매용 배관은 100%.",
        "use": ["RT", "NDE", "용접결함", "보수후검사"],
    },
    "HTC_VESSEL_PWHT": {
        "doc": "HTC-ME-101E", "clause": "4.4.2 / 4.4.5 Heat Treatment",
        "quote": "The maximum postweld heat treatment or stress relief "
                 "temperature shall not exceed the lower of the following values: "
                 "... (a) Carbon and 2-1/2 to 3-1/2% Ni Steel : 650℃ (b) C-l/2% Mo "
                 "and Mn-Mo Steel : 690℃ ... (d) 3/4 to 9% Cr-Mo Steel : 745℃ ... "
                 "No welding shall be performed on vessels after the final "
                 "postweld heat treatment without Purchaser's approval.",
        "source": "HTC-ME-101E R3 p.13",
        "note": "용기 PWHT 최고 온도 제한과 '최종 PWHT 후 승인 없는 용접 금지'. "
                "PWHT 이력 용기의 보수 용접은 승인과 재PWHT 검토가 필요하다.",
        "use": ["PWHT", "후열처리", "용기", "용접보수"],
    },
    "HTC_SOUR_PWHT": {
        "doc": "HTC-ME-101E", "clause": "Attachment #2, 1.3 Wet Hydrogen Sulfide",
        "quote": "(2) PWHT (post weld heat treatment) is mandatory. (3) The "
                 "maximum hardness of base material shall be 22 HRC. (4) The "
                 "maximum hardness of the weld after PWHT shall be 200 HB. (5) "
                 "The maximum hardness on WPQT shall be as follows. - Weld root: "
                 "250 HV 10 or 5 - Weld cap: 275 HV 10 or 5 (including HAZ)",
        "source": "HTC-ME-101E Attachment #2 p.2",
        "note": "습성 H2S 설비는 PWHT 필수, 용접부 200HB 이하. 보수 용접도 같은 "
                "기준으로 경도를 확인해야 한다. 부식여유 6mm, 킬드강.",
        "use": ["습성H2S", "PWHT", "경도", "환경균열"],
    },
    "HTC_CAUSTIC_PWHT": {
        "doc": "HTC-ME-101E", "clause": "Attachment #2, 1.4 Caustic",
        "quote": "PWHT shall be performed when required by the caustic soda "
                 "service graph (below fig. 1) in \"Corrosion Data Survey\" of "
                 "NACE. The temperature shown in the graph shall be operating "
                 "temperature of equipment except that it shall be metal "
                 "temperature for tubes of heat exchanger.",
        "source": "HTC-ME-101E Attachment #2 p.3",
        "note": "가성 서비스 PWHT 는 NACE caustic soda 선도(농도-운전온도)로 정한다. "
                "열교환기 튜브는 금속온도 기준.",
        "use": ["가성", "PWHT", "환경균열"],
    },
    "HTC_AMINE_PWHT": {
        "doc": "HTC-ME-101E", "clause": "Attachment #2, 1.5 Amine",
        "quote": "a. PWHT shall be mandatory b. PWHT shall be performed at "
                 "temperature from 595 ℃ up to 650 ℃ for 1 hour per 25 mm of "
                 "thickness with a minimum of 1 hour. c. The maximum hardness "
                 "after PWHT shall be 200 BHN.",
        "source": "HTC-ME-101E Attachment #2 p.3",
        "note": "아민 설비는 두께와 무관하게 PWHT 필수(595~650℃, 최소 1시간), "
                "200HB 이하.",
        "use": ["아민", "PWHT", "경도", "환경균열"],
    },
    "HTC_VESSEL_WELD_VT": {
        "doc": "HTC-ME-123E", "clause": "4.4.3 (visual) / 4.6.1 / 5. Restriction "
                                        "for FCAW Application",
        "quote": "(1) Crack None permitted, remove if any (2) Overlap Not to "
                 "exceed 1.5mm (3) Undercut Not to exceed 0.3mm ... Vessels "
                 "shall, prior to post weld heat treatment, be carefully "
                 "inspected by visual and non-destructive examination for "
                 "dimensions and any defect, so as to avoid welding repair after "
                 "completion of heat treatment. ... P-No.1 steel is not permitted "
                 "in case of one of following, ... (2) When PWHT is required. ... "
                 "(4) Corrosive service applied as Amine, Hydrogen, Hydrogen "
                 "sulfide(H2S), Hydrogen fluoride, Caustic, H2SO4, Sour service, "
                 "etc.",
        "source": "HTC-ME-123E R2 p.9~10, p.14",
        "note": "용기 용접부 육안 합격 기준, PWHT 전 검사 완료, FCAW 금지 조건"
                "(PWHT 대상·부식성 서비스·Class 300 이상·저온).",
        "use": ["용기", "용접", "육안", "FCAW", "보수후검사"],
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
        if any(k in u for k in keywords for u in c.get("use", [])):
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
