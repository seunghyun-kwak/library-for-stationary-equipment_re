# -*- coding: utf-8 -*-
"""감사 지적 → 수정안(코드·스펙 근거 포함) 매핑.

`ncr_audit.py` 가 찾아낸 지적 코드마다 "무엇을 어떻게 고쳐야 하는가"와
"왜 그렇게 고쳐야 하는가(근거)"를 붙인다. 근거는 `citations.py` 에
실물 확인해 등록한 조항만 참조한다.

사용법
  python src/corrections.py <audit.json> [--md 출력.md]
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

import citations as CIT

# code → (문제 요약, 수정안, 근거키 목록, 등급)
FIX = {
    "ISOLATION_MISSING": {
        "what": "운전 중(무정지) 보수를 지시했는데 격리 가능 여부를 적지 않았다",
        "why": "API 570 은 운전 중 임시보수를 용접(§8.1.4.1 full encirclement "
               "welded split sleeve / box enclosure)과 비용접(§8.1.5 bolted "
               "clamp · 복합재 랩 · 금속+에폭시 랩)으로 나눈다. 어느 쪽이 "
               "가능한지는 격리 여부와 잔여 두께에 달려 있고, 비용접 보수는 "
               "축방향 추력(pressure thrust) 제어까지 설계에 넣어야 한다. "
               "격리 여부가 없으면 보수 공법 선택의 근거가 문서에 남지 않는다. "
               "전량 확인 결과 운전 중 보수를 지시한 1,094건 중 537건(49%)이 "
               "이 값을 비워 두었다.",
        "how": [
            "Design Data에 '격리가능 여부: 운전 중 격리 가능 / 불가 / 부분 가능' "
            "중 하나를 명시할 것",
            "격리 불가면 그 이유를 함께 적을 것 (예: '단독 계열로 Bypass 없음')",
            "운전 중 보수를 지시할 때 공법이 용접인지 비용접인지 명시하고, "
            "비용접이면 추력 제어 방안을 함께 기재",
            "임시보수인 경우 영구보수 예정 시점을 함께 적을 것 "
            "(API 570 §3.1.99 · §7.10(b))",
        ],
        "cites": ["TEMP_REPAIR_WELDED", "TEMP_REPAIR_NONWELD",
                  "TEMP_REPAIR_DEF", "API570_TRACKING"],
        "grade": "보완",
    },
    "HEADER_LABEL_TYPO": {
        "what": "헤더 라벨이 오타로 적혀 있다 (예: 'ITEN NO.' → 'ITEM NO.')",
        "why": "값 자체는 맞지만 라벨이 틀리면 문서를 기계로 모을 때 그 항목이 "
               "'없는 것'으로 처리된다. 전량 조사에서 'ITEN NO.' 표기가 63건 "
               "확인됐고, 설비 식별자가 있는데도 누락으로 집계됐다. "
               "API 570 7.9.1 은 기록을 영구적·누적적으로 관리하도록 요구하는데, "
               "라벨이 흔들리면 누적 자체가 안 된다.",
        "how": [
            "헤더 라벨을 고정 문구로 통일: PLANT/UNIT · ITEM NO. · ITEM NAME · "
            "LINE NO. · LINE NAME · INSPECTION DATE · INSPECTOR · TITLE",
            "양식 파일(템플릿)에서 고쳐 배포할 것 — 문서마다 손으로 치면 "
            "같은 오타가 계속 재발한다",
        ],
        "cites": ["API570_TRACKING"],
        "grade": "관리",
    },
    "FFS_BASIS_MISSING": {
        "what": "두께 감소·균열 같은 내력 관련 열화를 보수하면서, 계속사용 "
                "가능성 판단 근거(요구두께·잔여수명·부식률)를 문서에 남기지 않았다",
        "why": "API 570 §7.7 은 내력에 영향을 줄 수 있는 열화가 발견된 압력부는 "
               "'계속사용 가능성을 평가하거나, 시정조치가 끝날 때까지 사용을 "
               "중지해야 한다'고 요구한다(shall be evaluated for continued "
               "service or removed from service). 근거가 문서에 없으면 "
               "Jacketing·Patch 같은 임시보수를 언제까지 쓸 수 있는지 판단할 수 "
               "없고, 다음 검사자가 같은 판단을 반복해야 한다. "
               "임시보수는 API 570 §3.1.99 정의상 '영구보수를 계획·시행할 수 "
               "있을 때까지' 쓰는 것이므로 기한 판단이 전제된다.",
        "how": [
            "측정두께 / 요구두께(tmin) / 부식률 / 잔여수명 네 값을 [문제점]이나 "
            "[Design Data]에 적을 것 — 없으면 '두께측정 보고서 (문서번호)' 로 "
            "출처만이라도 인용",
            "요구두께는 ASME B31.3 §304(배관) 또는 원 설계코드로 계산한 값을 쓸 것",
            "임시보수를 지시하는 경우 **영구보수 예정 시점**을 함께 적을 것 "
            "(API 570 §3.1.99 · §7.10(b) 목표일자 요구)",
            "국부 감육이면 API 579-1/ASME FFS-1 Part 5(Local Metal Loss) 기준 "
            "적용 여부를 명시",
        ],
        "cites": ["API570_FFS", "TEMP_REPAIR_DEF", "API570_TRACKING",
                  "PRESSURE_DESIGN", "RETIREMENT_THK"],
        "grade": "보완",
    },
    "CAUSE_MISSING": {
        "what": "원인이 절로도 본문으로도 기재되지 않았다",
        "why": "API 570 §7.12 는 누설·파손을 '원인을 규명하고 시정하기 위해' "
               "조사하도록 요구한다(shall be investigated to identify and "
               "correct the cause of failure). 원인이 없으면 대책은 그 손상을 "
               "다시 일으키는 조건을 그대로 두고 표면만 고치는 것이 된다. "
               "실제로 이 아카이브에서 같은 설비·같은 부위가 반복 발행된 사례가 "
               "다수 확인된다.",
        "how": [
            "[원인] 절을 두고 **손상기구 이름**으로 적을 것 "
            "— 'Leak 발생'(현상)이 아니라 'CO2 응축수에 의한 Erosion-Corrosion "
            "(API 571 §4.3.4)' 처럼",
            "판정 근거를 함께 적을 것: 재질 / 운전온도·압력 / 유체 / 손상 형태 "
            "(전면·국부·구멍·균열) / 위치(엘보 외측, 용접 열영향부 등)",
            "아직 판정이 안 되면 '판정 보류 — 확인 예정: (필요한 확인 항목)' 으로 "
            "남길 것. 절 자체를 비우지 않는다",
        ],
        "cites": ["API570_CAUSE_INVESTIGATE", "API570_MATERIAL_COND", "DM_API571"],
        "grade": "중대",
    },
    "CAUSE_INLINE_ONLY": {
        "what": "원인이 [원인] 절이 아니라 [문제점]·[대책] 본문에 섞여 있다",
        "why": "원인이 어딘가 적혀 있어도 절로 분리되지 않으면 검색·집계가 안 되고, "
               "같은 손상이 반복될 때 이전 판정과 비교할 수 없다. "
               "API 570 §5.1.3(h)는 검사계획이 '예상되거나 경험된 손상의 종류'를 "
               "기술하도록 요구하는데, 그 입력이 되는 검사기록에서 손상기구를 "
               "뽑아낼 수 없으면 계획 자체가 서지 않는다.",
        "how": [
            "본문에 이미 쓴 인과 서술을 [원인] 절로 옮길 것 "
            "(문장을 새로 쓰라는 것이 아니라 위치를 바로잡는 것)",
            "옮길 때 손상기구 이름을 앞에 붙일 것 — "
            "'Gasket Failure에 의한 Leak' → 'Gasket 열화(경년) → Flange Joint "
            "누설. 병행 손상: Bolt/Nut 외부부식'",
            "[대책]에는 무엇을 할지만 남기고 왜 그런지는 [원인]에 둘 것",
        ],
        "cites": ["API570_PLAN_DAMAGE", "API570_CAUSE_INVESTIGATE", "DM_API571"],
        "grade": "보완",
    },
    "DD_EMPTY": {
        "what": "Design Data 절이 제목만 있고 값이 없다",
        "why": "API 570 §5.4.1 은 '손상의 발생 여부와 가능성은 재질·설계·시공·"
               "운전조건에 달려 있다'고 못박는다(The presence or potential of "
               "damage ... is dependent upon its material of construction, "
               "design, construction, and operating conditions). 재질과 "
               "운전온도·압력·유체가 없으면 손상기구 판정의 1차 게이트를 "
               "통과시킬 수 없다 — 예컨대 Caustic SCC 인지 Chloride SCC 인지, "
               "Erosion 인지 CO2 Corrosion 인지 가릴 수 없다.",
        "how": [
            "최소 필수 4개를 채울 것: 재질(Spec.) / 운전온도 / 운전압력 / 유체",
            "표로 작성해도 되지만 라벨을 '재질', '운전온도', '운전압력', "
            "'유체' 로 통일할 것 (현재 '설계온도', '유 체', 'Fluid' 등이 섞여 있다)",
            "재질은 도면값보다 PMI 실측을 우선 기재",
            "값을 모르면 '미확인'으로 명시 — 공란은 '확인 안 함'과 '해당 없음'을 "
            "구분할 수 없게 만든다",
        ],
        "cites": ["API570_MATERIAL_COND", "PMI_SPEC", "DM_API571"],
        "grade": "보완",
    },
    "DD_ITEM_MISSING": {
        "what": "Design Data 필수 항목이 빠져 있다 (재질 Spec. · 운전조건 온도·압력·유체)",
        "why": "재질과 운전조건(온도·압력·유체)은 손상기구 판정의 1차 게이트다. "
               "빠지면 이후 원인 분석과 대책 선택의 근거가 사라진다. "
               "격리 가능 여부는 별도 지적(ISOLATION_MISSING)에서 운전 중 보수를 "
               "지시한 문서에 한해 다룬다 — 전량 확인 결과 기재율이 13%라 "
               "모든 문서에 요구하면 정작 봐야 할 결함이 묻힌다.",
        "how": [
            "양식 변형(5행 헤더형·Tag No. 형)에도 재질·운전조건을 필수로 포함",
            "'운전조건 온도 / 압력 / Fluid' 라벨을 적었으면 세 값을 모두 채우고, "
            "해당 없으면 '해당없음'으로 명시",
            "재질은 도면값이 아니라 PMI 실측 우선 기재",
        ],
        "cites": ["PRESSURE_DESIGN_THK", "PMI_SPEC", "TEMP_REPAIR_NONWELD"],
        "grade": "보완",
    },
    "DD_ITEM_EMPTY": {
        "what": "Design Data 항목 라벨은 있으나 값이 공란",
        "why": "라벨만 있고 값이 없으면 '확인하지 않았다'와 '해당 없다'를 구분할 수 없다.",
        "how": ["값이 없으면 '해당없음' 또는 '확인 중'으로 상태를 명시"],
        "cites": ["PRESSURE_DESIGN_THK"],
        "grade": "보완",
    },
    "OPCOND_INCOMPLETE": {
        "what": "운전조건에 유체·온도·압력 중 일부가 비어 있다 (유체 누락이 가장 많음)",
        "why": "유체는 손상기구를 가르는 결정적 입력이다. 같은 감육이라도 유체가 "
               "응축수인지 고온 황 화합물인지에 따라 원인과 대책이 완전히 달라진다.",
        "how": [
            "유체는 서비스 약어가 아니라 실제 유체명으로 기재 "
            "(예: 'LC' → '저압 응축수(Low Pressure Condensate)')",
            "온도는 설계온도가 아니라 **운전 금속온도**를 기재하고, 스팀 트레이싱·"
            "복사열로 국부 상승이 있으면 그 값도 함께 남길 것",
        ],
        "cites": ["DM_API571", "INJECTION_POINT"],
        "grade": "보완",
    },
    "SECTION_MISSING": {
        "what": "필수 절이 없다 (문제점·대책은 중대, Design Data는 보완)",
        "why": "추정원인이 없으면 대책이 근거를 잃고, 같은 손상이 반복될 때 "
               "이전 판정과 비교할 수 없다.",
        "how": [
            "절 제목을 표준화: [개요] [Design Data] [설비이력] [문제점] "
            "[추정원인] [대책] [조치결과]",
            "'[원인]', '[손상원인]', '[보수대책]', '[후속대책]', '[Line Data]' 등 "
            "변형 표기를 표준 표기로 통일 (검색·집계가 가능해진다)",
            "원인을 아직 못 정했으면 '판정 보류 — 확인 예정 항목' 으로 남길 것. "
            "절 자체를 비우지 않는다",
        ],
        "cites": ["DM_API571", "RETIREMENT_THK"],
        "grade": "중대",
    },
    "SECTION_EMPTY": {
        "what": "필수 절이 있으나 내용이 공란",
        "why": "빈 절은 검토하지 않았다는 뜻으로 읽힌다.",
        "how": ["최소한 '확인 예정' 또는 '해당없음' 을 명시"],
        "cites": [],
        "grade": "중대",
    },
    "ITEM_CAUSE_MISSING": {
        "what": "다건 문서에서 항목별 추정원인이 없다",
        "why": "가열로·구조물 개방검사처럼 항목이 10개를 넘는 문서에서 원인이 빠지면, "
               "그 항목은 사실상 '현상 기록'에 그친다.",
        "how": [
            "항목마다 원인·대책을 짝으로 쓰는 구조를 유지 "
            "(요약표에 '문제점 / 원인 / 보수대책' 3열을 두면 누락이 드러난다)",
            "항목별 운전온도·유체를 Design Data에 함께 기재 — 코일·내화물·버너팁·"
            "지지대가 한 문서에 있으면 문서 단위 조건만으로는 기구를 좁힐 수 없다",
        ],
        "cites": ["DM_API571", "HEATER_INSP"],
        "grade": "중대",
    },
    "ITEM_ACTION_MISSING": {
        "what": "다건 문서에서 항목별 대책이 없다",
        "why": "대책이 없으면 조치 범위와 일정이 정해지지 않아 항목이 누락된다.",
        "how": ["요약표에 항목별 보수대책 열을 두고 공란을 남기지 않을 것"],
        "cites": ["HEATER_INSP"],
        "grade": "중대",
    },
    "ITEM_CAUSE_MISPLACED": {
        "what": "원인을 별도 항목이 아니라 문제점·대책 안에 섞어 썼다",
        "why": "원인이 대책 문장 속에 있으면 집계·검색이 안 되고, 나중에 같은 손상이 "
               "재발했을 때 이전 판정을 찾을 수 없다.",
        "how": ["원인은 [추정원인] 절 또는 '□ 추정원인:' 라벨 아래로 분리"],
        "cites": ["DM_API571"],
        "grade": "개선",
    },
    "RESULT_EMPTY": {
        "what": "'임시조치·부분조치·조치완료' 문서인데 조치 결과가 공란",
        "why": "문서 종류가 조치를 표시하는데 결과가 없으면 조치 여부를 확인할 수 없다.",
        "how": [
            "조치 결과에 시행 내역·시행일·시험 결과를 기재",
            "보수 후 시험은 압력시험 또는 이를 대체하는 NDE 중 무엇을 했는지 명시",
        ],
        "cites": ["TEST_AFTER_REPAIR", "NDE_B313", "VESSEL_INSP_SPEC"],
        "grade": "중대",
    },
    "RESULT_ON_ISSUE": {
        "what": "신규 발행 문서인데 [조치결과]에 내용이 있다",
        "why": "문서 종류 표기와 실제 내용이 어긋나 이력 집계가 틀어진다.",
        "how": ["조치 내용이 있으면 파일명·표제를 '[NCR조치완료]' 등으로 맞출 것"],
        "cites": [],
        "grade": "개선",
    },
    "CAUSE_TOO_SHORT": {
        "what": "추정원인이 너무 짧아 원인으로 보기 어렵다",
        "why": "손상 인자(수분 침투 경로·응력·유속·농축 등)가 없으면 대책이 현상 대응에 "
               "머문다.",
        "how": ["'무엇이 · 어떤 조건에서 · 어떻게' 3요소로 서술"],
        "cites": ["DM_API571"],
        "grade": "보완",
    },
    "CAUSE_DUPLICATES_PROBLEM": {
        "what": "추정원인이 문제점 문장을 그대로 되풀이한다",
        "why": "현상 반복은 원인이 아니다.",
        "how": ["손상기구 ID로 원인을 특정하고 그 기구의 필수 조건이 성립하는지 적을 것"],
        "cites": ["DM_API571"],
        "grade": "보완",
    },
    "CUI_CAUSE_INCOMPLETE": {
        "what": "외부부식·CUI 사례인데 추정원인에 유발 인자가 없다 (수분 침투 경로 · 도장/외장재 열화 · 염분 중 어느 것도 없음)",
        "why": "CUI는 '물이 들어와 갇히는 경로'가 원인이다. 경로를 못 쓰면 대책이 "
               "도장·보온 재시공에 그쳐 같은 자리에서 재발한다.",
        "how": [
            "침투 경로를 특정: 외장재 겹침 불량 / 실링(코킹) 파손 / 노즐·서포트 관통부 / "
            "플랜지 / 수직부 하단 / 스팀 트레이싱 주변",
            "보온 재시공 시 배수 경로(수직부 하단 부분 개방·링 클램프)를 대책에 포함",
        ],
        "cites": ["DM_API571", "INSP_INTERVAL"],
        "grade": "보완",
    },
    "ACTION_VAGUE": {
        "what": "대책이 '검토 필요 / 확인 후 결정' 수준이다",
        "why": "구체적 조치와 시점이 없으면 임시조치 상태로 방치된다.",
        "how": [
            "보수 방법을 적용 조항으로 특정 (예: 복합재 랩핑 → PCC-2 Article 4.1/4.2, "
            "덧판 → Article 2.12, 슬리브 → Article 2.6)",
            "영구보수 시점(차기 정수 연도)을 명시",
        ],
        "cites": ["WELD_REPAIR_OPTIONS", "COMPOSITE_ARTICLE", "TEMP_REPAIR_DEF"],
        "grade": "보완",
    },
    "ITEM_ACTION_VAGUE": {
        "what": "항목별 대책이 '검토 필요' 수준이다",
        "why": "다건 문서에서 이런 항목은 다음 정수까지 그대로 남는다.",
        "how": ["항목별로 조치 범위·방법·시점을 적을 것"],
        "cites": ["WELD_REPAIR_OPTIONS", "TEMP_REPAIR_DEF"],
        "grade": "보완",
    },
    "CAPTION_MISSING": {
        "what": "사진이 있으나 명칭·내용 캡션이 없다",
        "why": "사진만으로는 어느 부위인지, 무엇을 보라는 것인지 알 수 없다.",
        "how": ["□명칭 / □내용 캡션을 사진마다 붙이고, 내용에 위치(시계방향 포함)를 기재"],
        "cites": [],
        "grade": "보완",
    },
    "CAPTION_STYLE_DIFFERENT": {
        "what": "표준 캡션 대신 대괄호 그림제목을 썼다",
        "why": "혼용되면 자동 집계·검색이 어렵다. 내용 자체는 문제가 아니다.",
        "how": ["□명칭 / □내용 형식으로 통일"],
        "cites": [],
        "grade": "개선",
    },
    "NO_PHOTO": {
        "what": "첨부 사진이 없다",
        "why": "형상 판정(가지치기 균열·스케일 유무·시계방향)은 사진 없이 재검토가 불가능하다.",
        "how": ["손상부 근접 사진과 전경 사진을 각각 첨부"],
        "cites": [],
        "grade": "보완",
    },
    "HEADER_MISSING": {
        "what": "헤더 항목이 없다",
        "why": "설비 번호·검사일·검사원은 이력 추적의 키다.",
        "how": ["4행형·5행형 어느 양식이든 Plant/Unit·No.·Inspection Date·Inspector·"
                "TITLE 5개는 유지"],
        "cites": [],
        "grade": "보완",
    },
    "TAG_MISMATCH": {
        "what": "파일명의 설비 태그가 본문과 다르다",
        "why": "설비별 이력 집계가 어긋난다.",
        "how": ["파일명·TITLE·No. 의 태그를 일치시킬 것"],
        "cites": [],
        "grade": "개선",
    },
    "DATE_MISMATCH": {
        "what": "파일명 날짜와 Inspection Date의 연도가 다르다",
        "why": "연도 오기는 이력 정렬을 깨뜨린다.",
        "how": ["검사일 표기를 파일명과 일치시킬 것"],
        "cites": [],
        "grade": "개선",
    },
    "ITEM_TITLE_TYPO": {
        "what": "항목 제목에 불필요한 기호가 있다",
        "why": "복사·편집 흔적이 그대로 남아 있다.",
        "how": ["제목 정리"],
        "cites": [],
        "grade": "개선",
    },
    "OTHER_FORM": {
        "what": "NCR 양식이 아닌 문서가 [NCR] 파일명으로 저장되어 있다",
        "why": "문서 종류가 섞이면 NCR 건수·이력 통계가 틀어진다.",
        "how": ["PM 점검보고서는 [PM] 등 별도 표기로 구분"],
        "cites": [],
        "grade": "개선",
    },
    "ITEM_ACTION_IN_TABLE": {
        "what": "항목 내용을 표로 작성해 원인·대책 기재 여부를 자동으로 확인할 수 없다",
        "why": "표는 사람이 읽기엔 편하지만 이력 집계·검색이 안 되고, 누락이 드러나지 "
               "않는다.",
        "how": [
            "요약표를 쓰는 것은 좋으나, 항목별 [추정원인]·[대책] 절은 본문에도 남길 것",
            "요약표 열 이름을 '문제점 / 추정원인 / 보수대책 / 조치결과' 로 고정",
        ],
        "cites": ["HEATER_INSP"],
        "grade": "개선",
    },
    "ITEM_CAUSE_IN_TABLE": {
        "what": "항목 원인을 표로 작성해 기재 여부를 자동으로 확인할 수 없다",
        "why": "위와 같다.",
        "how": ["요약표와 별도로 항목별 원인을 본문에 남길 것"],
        "cites": ["HEATER_INSP"],
        "grade": "개선",
    },
    "CAPTION_INCOMPLETE": {
        "what": "사진 캡션의 명칭 또는 내용이 일부 공란이다",
        "why": "어느 부위인지 특정되지 않으면 재검토 시 사진을 쓸 수 없다.",
        "how": ["캡션 내용에 부위와 시계방향을 함께 기재"],
        "cites": [],
        "grade": "개선",
    },
    "HEADER_EMPTY": {
        "what": "헤더 항목 값이 공란이다",
        "why": "이력 추적 키가 비어 있다.",
        "how": ["Plant/Unit·No.·Inspection Date·Inspector·TITLE 을 모두 채울 것"],
        "cites": [],
        "grade": "보완",
    },
    "RESULT_SECTION_MISSING": {
        "what": "조치 문서인데 조치결과 절 자체가 없다",
        "why": "조치 내용을 적을 자리가 없어 결과가 남지 않는다.",
        "how": ["문서 종류에 맞는 결과 절([임시조치결과]/[부분조치결과]/[조치결과])을 둘 것"],
        "cites": ["TEST_AFTER_REPAIR"],
        "grade": "중대",
    },
    "CAUSE_RESTATES_PROBLEM": {
        "what": "추정원인에 손상 인자나 인과 서술이 없다",
        "why": "현상 기술만으로는 대책을 정할 수 없다.",
        "how": ["손상기구 ID로 특정하고 그 기구의 필수 조건(재질·온도·환경)을 적을 것"],
        "cites": ["DM_API571"],
        "grade": "보완",
    },
    "READ_FAIL": {
        "what": "문서를 열 수 없다",
        "why": "이력 조회가 불가능하다.",
        "how": ["파일 손상 여부 확인 후 재저장"],
        "cites": [],
        "grade": "중대",
    },
}

# 문서집합 수준
FIX_COLL = {
    "REV_DUPLICATE": {
        "what": "같은 폴더에 원본과 개정본(rev.1 / Rev.01)이 함께 있다",
        "why": "어느 것이 최신본인지 알 수 없어 잘못된 판정이 인용될 수 있다.",
        "how": ["개정본만 남기고 원본은 별도 보관 폴더로 이동, 또는 파일명에 "
                "'(구본)' 표기"],
        "cites": [],
        "grade": "개선",
    },
    "NO_CLOSEOUT": {
        "what": "발행 문서만 있고 조치(임시·부분·완료) 문서가 없다",
        "why": "최근 발행분은 정상이지만, 오래된 건은 종결 여부를 알 수 없다.",
        "how": ["발행 후 일정 기간이 지난 건은 조치 상태를 확인해 종결 문서를 등재"],
        "cites": ["TEMP_REPAIR_DEF", "TEMP_REPAIR_RECORD"],
        "grade": "참고",
    },
    "FOLDER_MIXED_TAGS": {
        "what": "폴더에 공통 설비가 없는 문서가 섞여 있다",
        "why": "설비별 이력 조회가 어긋난다.",
        "how": ["설비 단위로 폴더 분리"],
        "cites": [],
        "grade": "개선",
    },
}


def load_audit(path: str, summary: str | None = None) -> dict:
    """감사 결과를 읽는다 — JSON(단일) · JSONL(전량) 둘 다 받는다.

    `ncr_audit.py` 는 JSON 한 덩어리를, `audit_full.py` 는 문서당 한 줄인
    JSONL 을 낸다. 전량 9천 건은 후자여야 메모리를 아낄 수 있으므로 둘 다 받는다."""
    with open(path, encoding="utf-8") as f:
        head = f.read(2048).lstrip()
    if head.startswith("{") and '"documents"' in head:
        return json.load(open(path, encoding="utf-8"))

    docs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                docs.append(json.loads(line))
            except Exception:
                continue
    # JSON 단일 경로와 같은 형태를 갖춘다 — 소비자가 파생값을 그대로 쓴다
    codes, sev = Counter(), Counter()
    fam = Counter()
    for d in docs:
        fam[d.get("family", "?")] += 1
        for f in d["findings"]:
            codes[f["code"]] += 1
            sev[f["severity"]] += 1
    audit = {
        "documents": docs,
        "n_docs": len(docs),
        "n_clean": sum(1 for d in docs if not d["findings"]),
        "n_high": sum(1 for d in docs
                      if any(f["severity"] == "HIGH" for f in d["findings"])),
        "families": dict(fam),
        "severity_counts": dict(sev),
        "code_counts": codes.most_common(),
        "collection_issues": [],
    }
    if summary and os.path.exists(summary):
        try:
            sm = json.load(open(summary, encoding="utf-8"))
            audit["collection_issues"] = sm.get("collection_issues", [])
        except Exception:
            pass
    return audit


def build_md(audit: dict, extra: dict | None = None) -> str:
    docs = audit["documents"]
    L = []
    A = L.append

    codes = Counter()
    by_code = defaultdict(list)
    for d in docs:
        for f in d["findings"]:
            codes[f["code"]] += 1
            by_code[f["code"]].append(d)

    coll = Counter(i["code"] for i in audit.get("collection_issues", []))

    A("# NCR 작성 지적사항 및 수정안")
    A("")
    A(f"대상 문서 {audit['n_docs']}건. 아래는 지적별로 **무엇이 문제인지 · 왜 문제인지 · "
      "어떻게 고칠지 · 근거**를 정리한 것이다.")
    A("")
    A("근거로 인용한 조항은 모두 사내 `01 기술자료`의 실제 문서에서 확인했다. "
      "확인 경로는 마지막 절에 정리했다.")
    A("")

    A("## 지적 요약")
    A("")
    A("| 등급 | 지적 | 건수 |")
    A("|---|---|---|")
    order = {"중대": 0, "보완": 1, "개선": 2, "관리": 3, "참고": 4}
    # 등급은 판정이 실제로 붙인 severity 에서 끌어온다. FIX 의 고정 grade 는
    # 규칙을 고치면 어긋난다(SECTION_MISSING 이 '중대'로 찍히던 문제).
    sev_of = defaultdict(Counter)
    for d in docs:
        for f in d["findings"]:
            sev_of[f["code"]][f["severity"]] += 1
    sev_grade = {"HIGH": "중대", "MED": "보완", "LOW": "개선", "INFO": "참고"}

    def grade_of(code: str) -> str:
        c = sev_of.get(code)
        if c:
            return sev_grade.get(c.most_common(1)[0][0], "개선")
        return FIX.get(code, {}).get("grade", "개선")

    items = [(c, n, grade_of(c)) for c, n in codes.items()]
    items.sort(key=lambda x: (order.get(x[2], 9), -x[1]))
    for c, n, g in items:
        A(f"| {g} | {FIX.get(c, {}).get('what', c)[:60]} | {n} |")
    for c, n in coll.items():
        g = FIX_COLL.get(c, {}).get("grade", "개선")
        A(f"| {g} | {FIX_COLL.get(c, {}).get('what', c)[:60]} | {n} |")
    A("")

    # ── 공장별 / 설비별 지적 밀도
    try:
        sys.path.insert(0, HERE)
        from ncr_taxonomy import PLANT
    except Exception:
        PLANT = {}

    per_plant = defaultdict(lambda: {"n": 0, "hi": 0, "med": 0, "codes": Counter()})
    per_eq = defaultdict(lambda: {"n": 0, "hi": 0, "med": 0, "codes": Counter()})
    for d in docs:
        p = d.get("plant") or "?"
        e = d.get("equip_name") or "?"
        for key, bucket in ((p, per_plant), (e, per_eq)):
            b = bucket[key]
            b["n"] += 1
            for f in d["findings"]:
                b["codes"][f["code"]] += 1
                if f["severity"] == "HIGH":
                    b["hi"] += 1
                elif f["severity"] == "MED":
                    b["med"] += 1

    def xtab(title: str, bucket: dict, label_map: dict) -> None:
        rows_ = [(k, v) for k, v in bucket.items() if k != "?" and v["n"] >= 3]
        if not rows_:
            return
        A(f"## {title}")
        A("")
        A("문서 3건 이상인 구분만 표시. '문서당 지적'은 표본 크기 차이를 보정한 값이다.")
        A("")
        A("| 구분 | 문서 | 중대 | 보완 | 문서당 지적 | 가장 많은 지적 |")
        A("|---|---|---|---|---|---|")
        for k, v in sorted(rows_, key=lambda kv: -(kv[1]["hi"] + kv[1]["med"]) / kv[1]["n"]):
            top = v["codes"].most_common(1)
            topname = FIX.get(top[0][0], {}).get("what", top[0][0])[:34] if top else "-"
            A(f"| {label_map.get(k, k)} | {v['n']} | {v['hi']} | {v['med']} "
              f"| {(v['hi'] + v['med']) / v['n']:.1f} | {topname} |")
        A("")

    xtab("공장별 지적 밀도", per_plant, PLANT)
    xtab("설비별 지적 밀도", per_eq, {})

    A("## 수정안")
    A("")
    seq = 0
    for c, n, g in items:
        fx = FIX.get(c)
        if not fx:
            continue
        seq += 1
        A(f"### {seq}. [{g}] {fx['what']}  ({n}건)")
        A("")
        A(f"**왜 문제인가** — {fx['why']}")
        A("")
        A("**수정안**")
        A("")
        for h in fx["how"]:
            A(f"- {h}")
        A("")
        if fx["cites"]:
            A("**근거**")
            A("")
            for k in fx["cites"]:
                cc = CIT.CITES[k]
                A(f"- **{cc['doc']} {cc['clause']}**")
                if cc.get("quote"):
                    A(f"  > {cc['quote'][:400]}")
                if cc.get("note"):
                    A(f"  · {cc['note']}")
                if cc.get("source"):
                    A(f"  · 확인 경로: {cc['source']}")
            A("")
        # 해당 문서 예시
        ex = by_code[c][:4]
        if ex:
            A("**해당 문서 예 (일부)**")
            A("")
            for d in ex:
                A(f"- `{d.get('folder','')}` {d['name'][:80]}")
            A("")

    for c, n in coll.items():
        fx = FIX_COLL.get(c)
        if not fx:
            continue
        seq += 1
        A(f"### {seq}. [{fx['grade']}] {fx['what']}  ({n}건)")
        A("")
        A(f"**왜 문제인가** — {fx['why']}")
        A("")
        A("**수정안**")
        A("")
        for h in fx["how"]:
            A(f"- {h}")
        A("")
        if fx["cites"]:
            A("**근거**")
            A("")
            for k in fx["cites"]:
                cc = CIT.CITES[k]
                A(f"- **{cc['doc']} {cc['clause']}** · {cc['note']}")
            A("")

    A("## 인용 근거 원본 위치")
    A("")
    A("| 문서 | 제목 | 사내 경로 |")
    A("|---|---|---|")
    used = set()
    for fx in list(FIX.values()) + list(FIX_COLL.values()):
        for k in fx["cites"]:
            used.add(CIT.CITES[k]["doc"])
    for doc in sorted(used):
        d = CIT.DOCS.get(doc, {})
        A(f"| {doc} | {d.get('title','')[:60]} | `{d.get('path','')}` |")
    A("")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audit")
    ap.add_argument("--md")
    ap.add_argument("--summary",
                    help="audit_full.py 의 --summary 결과 (문서집합 지적 포함)")
    args = ap.parse_args()
    audit = load_audit(args.audit, args.summary)
    text = build_md(audit)
    if args.md:
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(text)
        print("생성:", args.md)
    else:
        print(text)


if __name__ == "__main__":
    main()
