# -*- coding: utf-8 -*-
"""검사결과 파일 일괄 판정 회귀 테스트."""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import batch_input as bi  # noqa: E402

# 양식 예시 행이 어느 손상기구로 판정되어야 하는가
EXPECTED = {
    "E-101": "4.5.1",     # 300계 + 염화물 + 분기형 균열 → Cl-SCC
    "P-201": "4.3.3",     # 탄소강 + 보온재 하부 외면 국부 감육 → CUI
    "F-101": "4.4.2",     # 저합금강 + 황분 + 고온 전면 감육 → 황화 부식
    "V-301": "5.1.2.3",   # 탄소강 + 습성 H2S + 블리스터/HIC → Wet H2S
}


def _check(label, out):
    ok = 0
    for r in out["results"]:
        want = EXPECTED.get(r["tag"])
        got = r["verdict_id"]
        good = want == got
        ok += good
        print("  %s  %-7s %-34s -> %s (%.1f점)"
              % ("PASS" if good else "FAIL", r["tag"], r["verdict"], got, r["score"]))
        if not good:
            print("        기대: %s" % want)
    print("  [%s] 통과 %d / %d" % (label, ok, len(out["results"])))
    return ok, len(out["results"])


def test_csv():
    out = bi.judge_file("sample.csv", bi.template_csv_bytes())
    assert out["count"] == 4, "CSV 행수 불일치"
    return _check("CSV", out)


def test_xlsx_with_offset_header():
    """제목행 앞에 보고서 머리글이 있어도 자동으로 찾아내는지

    openpyxl 이 없는 런타임(엑셀 업로드를 쓰지 않는 환경)에서는 건너뛴다.
    """
    try:
        import openpyxl
    except ImportError:
        print("  SKIP  XLSX 테스트 — openpyxl 미설치 (엑셀 업로드 미사용 환경)")
        return 0, 0
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["2026년 정기검사 결과보고서"])
    ws.append([])
    for row in bi.TEMPLATE_ROWS:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    out = bi.judge_file("t.xlsx", buf.getvalue())
    assert out["count"] == 4, "엑셀 제목행 자동탐지 실패"
    return _check("XLSX(머리글 있음)", out)


def test_column_mapping():
    """열 제목이 달라도 표준 필드로 매핑되는지"""
    headers = ["관리번호", "장치", "재료", "설계온도", "취급물질", "점검결과", "부위", "시험방법"]
    m = bi.map_columns(headers)
    for field in ("tag", "equipment", "material", "temperature",
                  "service", "finding", "location", "nde"):
        assert field in m, "열 매핑 누락: %s" % field
    print("  PASS  열 제목 변형 매핑 8/8")
    return 1, 1


def test_negation_and_bad_file():
    """부정 표현이 반영되는지 / 잘못된 파일이 걸러지는지"""
    rec = {"equipment": "가열로 튜브", "material": "5Cr-0.5Mo", "temperature": "340",
           "service": "황분 함유 유분", "finding": "전면 균일 감육. 균열은 없음."}
    case = bi.record_to_case(rec)
    assert "균열" in case["text"], "원문 보존 실패"
    res = bi.judge_records([rec])[0]
    assert res["verdict_id"] == "4.4.2", "부정 표현 처리 후 판정 오류: %s" % res["verdict_id"]

    try:
        bi.judge_file("x.csv", b"aaa,bbb\n1,2")
    except ValueError:
        pass
    else:
        raise AssertionError("열 제목 없는 파일이 걸러지지 않음")

    try:
        bi.judge_file("x.pdf", b"%PDF")
    except ValueError:
        pass
    else:
        raise AssertionError("지원하지 않는 형식이 걸러지지 않음")
    print("  PASS  부정 표현 반영 · 잘못된 파일 차단")
    return 1, 1


def main():
    print("=" * 70)
    print("API 571 일괄 판정 회귀 테스트")
    print("=" * 70)
    ok = total = 0
    for fn in (test_csv, test_xlsx_with_offset_header,
               test_column_mapping, test_negation_and_bad_file):
        a, b = fn()
        ok += a
        total += b
    print("-" * 70)
    print("통과 %d / 전체 %d" % (ok, total))
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
