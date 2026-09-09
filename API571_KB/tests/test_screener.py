# -*- coding: utf-8 -*-
"""판정 엔진 회귀 테스트.

실제 검사 소견에 가까운 대표 사례(golden case)를 넣고, 정답 손상기구가
1순위로 나오는지 확인한다. 어휘 사전이나 배점을 손댈 때 이 테스트가
깨지면 판정 품질이 떨어진 것이므로 되돌리거나 사례를 보강해야 한다.

실행: python tests/test_screener.py
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import dm_screener as dm  # noqa: E402

KB = dm.load_kb()

# (사례명, 기대 1순위 DM ID, case)
CASES = [
    ("가열로 튜브 고온 황화부식", "4.4.2", dict(
        tag="U1-BA101",
        text="가열로 대류부 튜브 외면 전반에 걸쳐 균일한 두께 감소가 확인됨. "
             "표면은 회흑색의 밀착된 스케일로 덮여 있음. 벌징이나 균열은 관찰되지 않음.",
        equipment=["HEATER"], materials=["CS"], fluids=["SULFUR_HT"], temp_c=320)),

    ("300계 열교환기 염화물 SCC", "4.5.1", dict(
        text="튜브 외면 다수 위치에서 미세 균열 확인. PT 결과 나뭇가지처럼 갈라지는 "
             "분기 형태의 균열 지시가 다발로 나타남. 감육은 경미하며 벌징은 없음.",
        equipment=["EXCHANGER"], materials=["SS300"], fluids=["COOLING_WATER"], temp_c=85)),

    ("사워 드럼 습성 H2S 블리스터", "5.1.2.3", dict(
        text="드럼 내면 쉘 플레이트에 지름 50~150mm 크기의 표면 부풀음이 다수 관찰됨. "
             "용접부 인근 UT 검사에서 내부 적층 결함 지시 확인.",
        equipment=["DRUM"], materials=["CS"], fluids=["WET_H2S"], temp_c=45)),

    ("감압 이송배관 나프텐산 부식", "5.1.1.7", dict(
        text="이송배관 엘보 하류에서 국부적으로 날카로운 홈 형태의 감육이 확인됨. "
             "손상면에는 스케일이 없고 금속면이 깨끗하게 노출되어 있음.",
        equipment=["PIPING"], materials=["SS300"], fluids=["NAPHTHENIC"], temp_c=340)),

    ("보온재 하부 부식(CUI)", "4.3.3", dict(
        text="보온재를 제거하니 배관 외면에 두꺼운 층상의 붉은 녹이 국부적으로 쌓여 있고 "
             "그 아래 감육이 확인됨. 보온 자켓 실링이 파손되어 빗물 침투 흔적 있음.",
        equipment=["PIPING"], materials=["CS"], fluids=["AIR_ATM"], temp_c=90)),

    ("냉각수 열교환기 MIC", "4.3.8", dict(
        text="튜브 내면에 흑색 슬라임과 결절이 부착되어 있고, 제거하니 입구가 좁고 속이 넓은 "
             "반구형 공식이 다수 확인됨. 계란 썩는 냄새가 남. 해당 구간은 장기 저유속 정체.",
        equipment=["EXCHANGER"], materials=["CS"], fluids=["COOLING_WATER"], temp_c=40)),

    ("보일러 튜브 단기 과열", "4.2.10", dict(
        text="보일러 튜브 화염측에 국부 벌징이 확인되며 파단부는 칼날처럼 얇아진 "
             "물고기입 모양으로 크게 벌어져 있음. 버너 화염 충돌 흔적 있음.",
        equipment=["BOILER"], materials=["CS"], fluids=["BOILER_WATER"], temp_c=380)),

    ("가성 배관 용접부 균열", "4.5.3", dict(
        text="가성소다 배관 용접부 주변에서 WFMT 결과 다발성 균열 지시 확인. "
             "해당 배관은 스팀 트레이싱 구간이며 PWHT 미실시 이력.",
        equipment=["PIPING"], materials=["CS"], fluids=["CAUSTIC"], temp_c=70)),

    ("황동 튜브 탈아연", "4.3.11", dict(
        text="황동 튜브 표면이 전체적으로 붉은 구리색으로 변색되어 있으며 "
             "손으로 누르면 부서짐. 두께는 겉보기에 유지되어 있음.",
        equipment=["EXCHANGER"], materials=["CU"], fluids=["COOLING_WATER"], temp_c=45)),

    ("수소화처리 반응기 HTHA", "5.1.3.1", dict(
        text="반응기 쉘 두께 중앙부에서 고급 초음파 검사 시 후방산란 신호 증가와 "
             "미세 균열 지시 확인. 표면 조직검사에서 탈탄 관찰.",
        equipment=["REACTOR"], materials=["CMo"], fluids=["H2"], temp_c=330)),

    # ---- 전량 대조 2차(2026-09)에서 고친 결함을 고정하는 사례 ----
    # KB 유체 ['NONE','STEAM'] 을 '증기 필수' 로 읽어 증기 아닌 사례 전부 ×0.3 → 열피로가
    # 검사원 44건 중 0건 1순위였다. 환경 무관 기구는 유체로 깎이지 않아야 한다.
    ("TLE 튜브 hair crack — 열피로", "4.2.9", dict(
        text="TLE 튜브시트부 튜브 내면 MT 결과 162본 중 49본에서 Hair Crack 발생. "
             "BTM 끝단부에서 시작하여 상부 방향으로 진전되는 경향.",
        equipment=["EXCHANGER"], materials=["CMo"], fluids=["HYDROCARBON"], temp_c=350)),

    # 'Leak' 이 형상(LEAK)으로 채점돼 DMW·기계피로가 +14 를 받고 CUI 를 이겼다.
    # 누설은 결과지 형태가 아니다.
    ("보온재 하부 전반 CUI, Pinhole Leak — CUI", "4.3.3", dict(
        text="보온재 제거 후 검사 결과 배관 외면 전반적으로 CUI가 심한 상태로 부식등급 D급이며 "
             "Pinhole에 의한 Leak 1개소 발생.",
        equipment=["PIPING"], materials=["CS"], fluids=["AIR_ATM"], temp_c=150)),

    # 보온 외장재 '알루미늄 자켓' 이 배관 재질(AL)로 잡혀 CUI 가 재질 게이트에서 배제됐다.
    ("알루미늄 자켓 파손 CUI — 자켓은 재질이 아니다", "4.3.3", dict(
        text="알루미늄 자켓 실링이 파손되어 빗물이 침투하였고 보온재 하부 배관 외면에 "
             "층상 녹과 국부 감육 확인.",
        equipment=["PIPING"], materials=["CS"], fluids=["AIR_ATM"], temp_c=90)),

    # 소방수·공업용수가 유체 별칭에 없어 MIC 가 환경 미상 ×0.85 로 밀렸다.
    ("소방수 배관 관통 — MIC", "4.3.8", dict(
        text="소방수 Water Curtain 배관 하부에서 내부부식에 의한 관통 Leak. "
             "전후단 RT·UT 결과 산발적으로 국부 감육 확인.",
        equipment=["PIPING"], materials=["CS"], fluids=[], temp_c=None)),

    # 이종금속 접합부 서술(SUS→A53 Spec Break)이 갈바닉의 재질 조건이다. 재질 ALL 의
    # 7점만 받아 재질 특정 기구에 구조적으로 밀렸다.
    ("SUS304-A53 Spec Break 부식 — 갈바닉", "4.3.1", dict(
        text="수평구간 Flange 용접부에 내부부식이 심하게 발생됨 "
             "(SUS 304에서 A53-B Spec. Break Flange 부위).",
        equipment=["PIPING"], materials=["CS", "SS300"], fluids=["COOLING_WATER"], temp_c=42)),
]


# (사례명, 상위 N 안에 있어야 하는 DM ID, N, case)
# 1순위가 반드시 그것이어야 하는 것은 아니지만, 후보로 제시되어야 감별이 된다.
TOPN_CASES = [
    ("응축수 엘보 국부감육 — 침식-부식 후보 노출", "4.2.14", 4, dict(
        text='4" LP Condensate Header배관 Elbow 곡관부위에서 Leak 발생. '
             'RT 결과 Elbow 내벽에서 국부 두께감소가 심하며 감육이 곡관 외측에 '
             '집중됨. 전후단 수평배관 두께는 건전하며 외부부식없이 양호함.',
        equipment=["PIPING"], materials=["CS"], fluids=["CONDENSATE"],
        temp_c=105)),

    ("제어밸브 하류 국부감육 — 캐비테이션 후보 노출", "4.2.15", 5, dict(
        text="제어밸브 하류 배관에서 스펀지처럼 다공질인 표면과 함께 국부 감육 확인. "
             "밸브 차압이 크고 운전 중 소음이 있었음.",
        equipment=["PIPING", "VALVE"], materials=["CS"],
        fluids=["WATER"], temp_c=60)),
]


# 온도 게이트 검증 — (사례명, DM ID, 상위 N 안에 있어야 하는가, case)
TEMP_GATE_CASES = [
    ("보일러 수관 연료회 부식 400도", "4.4.6", True, dict(
        text="보일러 수관 외면에 용융 슬래그가 부착되고 그 아래 국부 감육이 "
             "확인됨. 연료 분석에서 나트륨·황 함량이 높음.",
        equipment=["BOILER"], materials=["CS"], fluids=["FUEL_ASH"],
        temp_c=400)),

    ("코커 가스오일 나프텐산 415도", "5.1.1.7", True, dict(
        text="이송배관 엘보 하류에서 국부적으로 날카로운 홈 형태의 감육이 확인됨. "
             "손상면에 스케일이 없고 금속면이 깨끗하게 노출됨.",
        equipment=["PIPING"], materials=["SS300"], fluids=["NAPHTHENIC"],
        temp_c=415)),

    ("습성 H2S SSC 170도", "5.1.2.3", True, dict(
        text="용접부 경화영역을 따라 균열이 발생. 물상이 존재하며 H2S 함유.",
        equipment=["DRUM"], materials=["CS"], fluids=["WET_H2S"], temp_c=170)),

    # 경계 허용(TEMP_MARGIN=0.15)은 의도된 설계다. 500℃ 는 하한 538℃ 의 93% 라
    # 감점된 채 후보로 남아야 한다 — 열전대 위치·국부 과열로 실측이 낮게 나올 수 있다.
    ("탄소강 산화 500도 — 경계이므로 후보로 남아야 함", "4.4.1", True, dict(
        text="튜브 외면에 산화 스케일이 형성되고 두께가 감소함.",
        equipment=["HEATER"], materials=["CS"], fluids=["AIR_ATM"],
        temp_c=500)),

    # 경계를 크게 벗어나면 배제돼야 한다 (300/538 = 0.56)
    ("탄소강 산화 300도 — 배제돼야 함", "4.4.1", False, dict(
        text="튜브 외면에 산화 스케일이 형성되고 두께가 감소함.",
        equipment=["HEATER"], materials=["CS"], fluids=["AIR_ATM"],
        temp_c=300)),
]


# 상위 N 에 **오면 안 되는** 기구 — (사례명, [DM ID...], N, case)
# 오검출을 고친 뒤 되돌아가지 않도록 고정한다.
EXCLUDE_CASES = [
    # 대기부식·CUI 는 외면 기구다. "내부 … 부식손상" 소견에 올라오면 안 된다.
    ("드럼 내부 노즐 부식손상 — 외면 기구 상위 금지", ["4.3.2", "4.3.3"], 5, dict(
        text="드럼 내부 Outlet 노즐 용접부 및 모재에서 심한 부식손상 확인됨. "
             "최소 측정두께 5.5mm(사용두께 11.1mm).",
        equipment=["DRUM"], materials=["CS"], fluids=[], temp_c=None)),

    # 'Branch 배관'(분기 배관)이 가지형 균열(CRACK_BRANCH)로 읽혀 염화물 SCC 가 1위였다.
    ("LS Header 2\" Branch 배관 터짐 — 가지형 균열 오검출 금지", ["4.5.1"], 5, dict(
        text='20" LS Header 상부 2" Branch 배관 모재 동쪽면에서 길이방향 70mm 터짐 손상. '
             'RT 결과 Leak Point 내면에 요철 형태의 두께감소 확인.',
        equipment=["PIPING"], materials=["CS"], fluids=["STEAM"], temp_c=195)),
]


def run_exclude() -> int:
    """오검출 고정 — 지정 기구가 상위 N 에 없어야 통과."""
    ok = fail = 0
    for name, bad, n, case in EXCLUDE_CASES:
        res = dm.screen(case, KB, top=max(n, 8))
        ids = [c["id"] for c in res["candidates"]][:n]
        hit = [b for b in bad if b in ids]
        if not hit:
            ok += 1
            print(f"  PASS  {name:44s} {'/'.join(bad)} 상위 {n} 밖")
        else:
            fail += 1
            print(f"  FAIL  {name:44s} {'/'.join(hit)} 가 상위 {n} 안 ({ids.index(hit[0]) + 1}위)")
            print(f"        상위: " + ", ".join(ids))
    print(f"\n오검출 고정 통과 {ok} / 전체 {ok + fail}")
    return 0 if fail == 0 else 1


def run_temp_gate() -> int:
    """온도 하드 게이트가 원문 근거와 맞는지 확인한다."""
    ok = fail = 0
    for name, want, should_appear, case in TEMP_GATE_CASES:
        res = dm.screen(case, KB, top=10)
        ids = [c["id"] for c in res["candidates"]]
        appeared = want in ids
        if appeared == should_appear:
            ok += 1
            where = f"{ids.index(want) + 1}위" if appeared else "미포함(의도대로)"
            print(f"  PASS  {name:38s} {want} {where}")
        else:
            fail += 1
            print(f"  FAIL  {name:38s} {want} "
                  f"{'나와야 하는데 없음' if should_appear else '나오면 안 되는데 있음'}")
            print(f"        상위: " + ", ".join(ids[:5]))
    print(f"\n온도 게이트 통과 {ok} / 전체 {ok + fail}")
    return 0 if fail == 0 else 1


def run_topn() -> int:
    """상위 N 노출 여부를 확인한다."""
    ok = fail = 0
    for name, want, n, case in TOPN_CASES:
        res = dm.screen(case, KB, top=max(n, 8))
        cands = res["candidates"]
        ids = [c["id"] for c in cands]
        rank = ids.index(want) + 1 if want in ids else None
        if rank and rank <= n:
            ok += 1
            print(f"  PASS  {name:44s} -> {want} {rank}위")
        else:
            fail += 1
            print(f"  FAIL  {name:44s} {want} 가 상위 {n} 밖 (실제 {rank or '없음'})")
            print(f"        상위: " + ", ".join(f"{c['id']}({c['score']})"
                                              for c in cands[:5]))
    print(f"\n상위노출 통과 {ok} / 전체 {ok + fail}")
    return 0 if fail == 0 else 1


def run() -> int:
    ok = fail = 0
    for name, expected, case in CASES:
        r = dm.screen(case, kb=KB, top=5)
        cands = r["candidates"]
        top_id = cands[0]["id"] if cands else None
        rank = next((i + 1 for i, c in enumerate(cands) if c["id"] == expected), None)
        if top_id == expected:
            ok += 1
            print(f"  PASS  {name:32s} -> {expected} ({cands[0]['score']}점)")
        else:
            fail += 1
            got = ", ".join(f"{c['id']}({c['score']})" for c in cands[:3])
            print(f"  FAIL  {name:32s} 기대 {expected}, 실제 순위 {rank}")
            print(f"        상위: {got}")
    print(f"\n통과 {ok} / 전체 {ok + fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    print("=" * 70)
    print("API 571 판정 엔진 회귀 테스트")
    print("=" * 70)
    rc = run()
    print()
    print("-" * 70)
    print("상위 노출 확인 (1순위가 아니어도 후보로 보여야 하는 사례)")
    print("-" * 70)
    rc |= run_topn()
    print()
    print("-" * 70)
    print("온도 게이트 (API 571 원문 수치와 대조)")
    print("-" * 70)
    rc |= run_temp_gate()
    print()
    print("-" * 70)
    print("오검출 고정 (상위에 오면 안 되는 기구)")
    print("-" * 70)
    rc |= run_exclude()
    sys.exit(rc)
