# -*- coding: utf-8 -*-
"""build_case + 엔진 회귀 — 검사원 판단이 게이트로 **배제**됐던 실제 사례 6건.

2026-09-10 에 원문(API 571)과 문서를 대조해 고친 것들이다. 각 케이스는 '이 입력이면
이 기구가 배제되지 않아야 한다' 만 고정한다 — 순위는 다른 규칙에 좌우되므로 묶지 않는다.

  python NCR_Audit/tests/test_build_case.py
"""
from __future__ import annotations

import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "API571_KB", "src"))
sys.path.insert(0, SRC)

import dm_screener as dm  # noqa: E402
import compare_dm as cmp  # noqa: E402

build_case = cmp.build_case
KB = cmp.KB

# (설명, 입력, 배제되면 안 되는 기구, 재질에 들어 있어야 하는 코드 / 없어야 하는 코드)
CASES = [
    ("주철 APH 의 IDF 케이싱 CUI — 케이싱은 탄소강 판금, 주철 게이트에 걸리면 안 됨",
     dict(title="A1-BA601 APH내부 Finned Tube 하단열 오염 및 부식발생", material="Cast Iron",
          findings="IDF Impeller Shaft 남쪽 Casing 부위에서 부식으로 관통 Hole 3개소 발생됨."),
     "4.3.3", {"CS"}, set()),
    ("SS 튜브 서포트 문서에는 CS 를 넣지 않는다 (support/plate 만으로는 부족)",
     dict(title="S2-DC2201A Top Cone Insulation Sup't Ring 균열", material="SUS304",
          findings="Insulation Support Ring 용접부에서 균열 발생, Plate 변형"),
     None, set(), {"CS"}),
    ("내화물 어휘 + 손상 어휘 같은 구절 — Flame Guide Brick / I.F.B 처짐 (약어 마침표 포함)",
     dict(title="E1-BA101 Wall Burner Gas Tip 부식 및 내화물 손상", material="HTE(35Cr-45Ni)",
          findings="- Hearth Burner Flame Guide Brick 하부 BTM. I.F.B 4개소에서 깊이 Max. 70mm 수준의 처짐 발생된 상태"),
     "4.2.18", {"REF"}, set()),
    ("오타형 Castble + 탈락",
     dict(title="E1-BA103 Auxilliary Gas Tip 위치불량 문제점 외 4건", material="25Cr-35Ni+Nb",
          findings="□ 동/서쪽 Side Wall Castble 기존 보수부위에서 전체적으로 탈락 발생"),
     "4.2.18", {"REF"}, set()),
    ("I.F.B 가 위치 설명으로만 나오면 REF 를 붙이지 않는다 (다음 절의 Bulging 은 무관)",
     dict(title="BA101 Radiant Coil 균열 문제점", material="KHR35AF",
          findings="- 균열 방향 170°~250° 이며, 높이는 BTM I.F.B 에서 위로 180mm 위치임. - Bulging률 약 3.7%로 측정됨."),
     None, set(), {"REF"}),
    ("aluminum foil tape 임시조치는 설비 재질(AL)이 아니다 — CUI 배제 금지",
     dict(title="S1-CF293-EA3 to S1-CF291 행 Vapor Line CUI 발생", material="",
          findings="1.1/2\" Nozzle 후단에서 CUI 발생이 심한 상태. RT 결과 두께감소율 46.8%. "
                   "CUI 발생이 심한 구간에 대하여 aluminum foil tape로 긴급 조치 상태.",
          fluid="Vapor Service", op_temp_c=80.0),
     "4.3.3", set(), {"AL"}),
    ("제작 시 지연균열(HE) — 566℃ 운전온도로 배제하면 안 된다 (temp_soft)",
     dict(title="A2-DC201~DC204 Catalyst Transfer Pipe 손상", material="",
          findings="용접부에 방사형상으로 균열이 발생. 예열 및 후열처리 부족에 의한 지연균열 의심, 수소취화 가능성",
          fluid="Platforming Catalyst + Lift Gas", op_temp_c=566.0),
     "4.5.6", set(), set()),
    ("메탈 더스팅 — 코일 온도 1,000℃ 로 상한 배제하면 안 된다 (temp_soft)",
     dict(title="E1-BA102 Radiant Coil Crack, Bulging, Metal Dusting 손상", material="25Cr-35Ni+Nb",
          findings="Outlet Coil 용접부 Crack, Bulging, Metal Dusting 발생. 침탄 및 국부 반구형 홈",
          fluid="Naphtha", op_temp_c=1000.0),
     "4.4.5", set(), set()),
]


def run() -> int:
    bad = 0
    for desc, inp, must_not_exclude, must_have, must_not_have in CASES:
        case = build_case({"tag": "", "line_no": "", "plant": "", **{
            "title": inp.get("title", ""), "findings": inp["findings"],
            "material": inp.get("material", ""), "fluid": inp.get("fluid", ""),
            "op_temp_c": inp.get("op_temp_c")}})
        mats = set(case["materials"])
        problems = []
        if must_have - mats:
            problems.append(f"재질에 {sorted(must_have - mats)} 없음 (감지 {sorted(mats)})")
        if must_not_have & mats:
            problems.append(f"재질에 {sorted(must_not_have & mats)} 가 잡힘")
        if must_not_exclude:
            res = dm.screen(case, KB, top=8)
            ex = {e["id"]: e["reason"] for e in res["excluded"]}
            # 텍스트에서 뽑힌 재질까지 합친 최종 case 도 확인
            if must_not_have & set(res["case"]["materials"]):
                problems.append(f"최종 재질에 {sorted(must_not_have & set(res['case']['materials']))} 가 잡힘")
            if must_not_exclude in ex:
                problems.append(f"{must_not_exclude} 배제됨: {ex[must_not_exclude][:80]}")
        mark = "FAIL" if problems else "PASS"
        bad += bool(problems)
        print(f"  {mark}  {desc}")
        for p in problems:
            print(f"        - {p}")
    print(f"통과 {len(CASES) - bad} / 전체 {len(CASES)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run())
