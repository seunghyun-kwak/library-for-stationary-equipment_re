# -*- coding: utf-8 -*-
"""코드 KB · NCR 초안 생성 회귀 테스트."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import codes as C      # noqa: E402
import dm_screener as dm  # noqa: E402
import ncr_draft as nd    # noqa: E402

PASS = FAIL = 0
KB = dm.load_kb()


def ok(cond, label, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  %s" % label)
    else:
        FAIL += 1
        print("  FAIL  %s   %s" % (label, detail))


# ── 케이스 ──────────────────────────────────────────────────────────────
CLSCC = {
    "tag": "U1-DA2302A", "equipment": "열교환기", "material": "STS 304",
    "temperature": "80", "service": "냉각수, 염화물 함유",
    "finding": "Water Inlet Nozzle 용접부 인근에서 표면 분기형 균열 다수 확인. PT 지시 확인.",
    "location": "용접부 인근", "nde": "PT", "date": "2026-08-30",
}
NAC = {
    "tag": "P-1201", "equipment": "배관", "material": "탄소강 A106",
    "temperature": "320", "service": "원유, 나프텐산 TAN 2.1, 황분 함유",
    "finding": "감압 이송배관 엘보 하류에서 국부적인 날카로운 홈 형태의 감육 확인. 고유속 구간.",
    "location": "엘보 하류", "nde": "UT 두께측정", "date": "2026-08-30",
    "t_now": 6.1, "t_min": 5.5, "t_nom": 9.5, "age": 12,
}
LEAK = dict(NAC, tag="P-1300", t_now=5.2,
            finding="배관 하부에서 미세 누출 발생. 관통 확인.")


def test_codes_kb():
    probs = C.validate()
    ok(not probs, "코드 KB 무결성 (%d건)" % len(C.all_codes()), "; ".join(probs[:3]))
    ok(len(C.all_codes()) >= 25, "코드 25건 이상 등재", str(len(C.all_codes())))
    ok(C.governing_code(["EXCHANGER"])["id"] == "API-510", "열교환기 → API-510")
    ok(C.governing_code(["PIPING"])["id"] == "API-570", "배관 → API-570")
    ok(C.governing_code(["TANK"])["id"] == "API-653", "저장탱크 → API-653")
    ok(C.ffs_part(["GENERAL_THIN"])[0] == "Part 4", "전면감육 → 579 Part 4")
    ok(C.ffs_part(["LOCAL_THIN"])[0] == "Part 5", "국부감육 → 579 Part 5")
    ok(C.ffs_part(["CRACK", "GENERAL_THIN"])[0] == "Part 9", "균열 우선 → 579 Part 9")


def test_code_match_scoping():
    """설비가 다르면 그 코드는 딸려 나오지 않아야 한다"""
    m = C.match(equipment=["EXCHANGER"], morphology=["CRACK"], dm_ids=["4.5.1"],
                text="냉각수 염화물 균열")
    ids = [x["code"]["id"] for x in m]
    ok("API-653" not in ids, "열교환기 NCR 에 저장탱크 코드 미포함", str(ids))
    ok("API-510" in ids, "열교환기 NCR 에 API-510 포함", str(ids))
    ok("API-RP-583" not in ids, "보온 근거 없으면 CUI 코드 미포함", str(ids))

    m2 = C.match(equipment=["PIPING"], morphology=["LOCAL_THIN"], dm_ids=["4.3.3"],
                 text="보온재 하부 외면 국부 감육")
    ids2 = [x["code"]["id"] for x in m2]
    ok("API-RP-583" in ids2, "보온 근거 있으면 CUI 코드 포함", str(ids2))


def test_ncr_crack():
    d = nd.build(CLSCC, kb=KB)
    ok(d["dm"]["id"] == "4.5.1", "Cl-SCC 판정", str(d["dm"]))
    ok(d["urgency"] == "높음", "균열 → 시급도 높음", d["urgency"])
    ok(d["ffs_part"][0] == "Part 9", "균열 → FFS Part 9", str(d["ffs_part"]))
    for sec in ("문제점", "원인", "대책", "조치결과"):
        ok(sec in d["sections"] and d["sections"][sec].strip(),
           "[%s] 절 생성" % sec)
    ok("4.5.1" in d["sections"]["원인"], "원인에 손상기구 번호 인용")
    ok("( 기입 )" in d["sections"]["조치결과"], "조치결과는 공란으로 남김")
    ok("CUI" not in d["sections"]["대책"], "냉각수 균열에 CUI 대책 미혼입")


def test_ncr_thinning_calc():
    d = nd.build(NAC, kb=KB)
    t = d["thickness"]
    ok(d["dm"]["id"] == "5.1.1.7", "나프텐산 부식 판정", str(d["dm"]))
    ok(abs(t["cr"] - (9.5 - 6.1) / 12) < 1e-6, "부식률 계산", str(t["cr"]))
    ok(abs(t["rl"] - (6.1 - 5.5) / t["cr"]) < 1e-6, "잔여수명 계산", str(t["rl"]))
    ok(abs(t["next_interval"] - t["rl"] / 2) < 1e-6,
       "차기 검사주기 = 잔여수명의 1/2", str(t["next_interval"]))
    ok(t["below_min"] is False, "t최소 초과 상태 인식")
    ok(d["ffs_part"][0] == "Part 5", "국부감육 → FFS Part 5", str(d["ffs_part"]))
    ok("전면 감육" not in d["title"], "제목은 구체적 형태 우선", d["title"])
    ok("API-570" in [c["id"] for c in d["codes"]], "배관 → API-570 인용")


def test_ncr_urgency_leak():
    d = nd.build(LEAK, kb=KB)
    ok(d["urgency"] == "긴급", "누출 → 시급도 긴급", d["urgency"])
    ok("즉시" in d["sections"]["대책"], "긴급 시 즉시조치 문안")

    below = dict(NAC, t_now=5.0)          # t최소 5.5 미만
    d2 = nd.build(below, kb=KB)
    ok(d2["urgency"] == "긴급", "t최소 미달 → 긴급", d2["urgency"])
    ok(d2["thickness"]["below_min"] is True, "t최소 미달 인식")


def test_ncr_sparse_input():
    """정보가 부족해도 지어내지 않고 공란으로 남기는지"""
    d = nd.build({"tag": "X-100", "finding": "감육 확인"}, kb=KB)
    ok("( 확인 필요 )" in d["sections"]["문제점"], "운전조건 공란 처리")
    ok("기입" in d["sections"]["문제점"], "두께 미입력 시 기입 안내")
    ok(d["sections"]["대책"].strip(), "정보 부족해도 대책 절은 생성")


def main():
    print("=" * 70)
    print("코드 KB · NCR 초안 회귀 테스트")
    print("=" * 70)
    for fn in (test_codes_kb, test_code_match_scoping, test_ncr_crack,
               test_ncr_thinning_calc, test_ncr_urgency_leak, test_ncr_sparse_input):
        fn()
    print("-" * 70)
    print("통과 %d / 전체 %d" % (PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
