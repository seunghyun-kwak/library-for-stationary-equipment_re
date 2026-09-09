# -*- coding: utf-8 -*-
"""검사보고서 문서(.docx / .pdf) 판정 회귀 테스트."""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import doc_input as di  # noqa: E402

PASS = FAIL = 0


def ok(cond, label, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  %s" % label)
    else:
        FAIL += 1
        print("  FAIL  %s   %s" % (label, detail))


def mkdocx(paras):
    body = "".join("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % p for p in paras)
    xml = ('<?xml version="1.0"?><w:document xmlns:w="x"><w:body>%s</w:body>'
           "</w:document>" % body)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def mkpdf(lines):
    import fitz
    d = fitz.open()
    p = d.new_page()
    y = 60
    for line in lines:
        p.insert_text((50, y), line, fontname="korea-s", fontsize=11)
        y += 18
    data = d.tobytes()
    d.close()
    return data


NCR = ["비파괴검사 보고서",
       "설비번호: U1-DA2302A   재질: STS 304   운전온도: 80℃",
       "[문제점] Water Inlet Nozzle 용접부 인근 표면 분기형 균열 다수 확인. "
       "PT 지시 확인. 냉각수 계통 염화물 함유.",
       "[원인] 검토 중", "[대책] 노즐 교체 예정"]

MULTI = ["2026년 정기검사 결과보고서",
         "E-101  재질: 탄소강  운전온도: 120℃  유체: 보온 시공 구간, 옥외",
         "보온재 제거 후 외면에 국부 감육 및 점부식 다수 확인. 두께 8.2mm (공칭 11mm).",
         "F-101  재질: 5Cr-0.5Mo  운전온도: 340℃  유체: 황분 함유 유분",
         "튜브 전면에 균일한 감육과 회흑색 스케일 확인. 벌징이나 균열은 없음.",
         "V-301  재질: 탄소강  운전온도: 40℃  유체: 사워워터, 습성 H2S",
         "내면 블리스터 다수 및 AUT 상 내부 계단형 균열(HIC) 지시 확인."]

NAC_PDF = ["배관 검사 보고서",
           "설비번호: P-201   재질: 탄소강 A106   운전온도: 320℃",
           "유체: 원유, 나프텐산 TAN 2.1",
           "[검사결과] 감압 이송배관 엘보 하류에서 국부적인 날카로운 홈 형태의",
           "감육이 확인됨. 두께 6.1mm (공칭 9.5mm). 고유속 구간."]


def test_docx_single():
    r = di.judge_document("[NCR] U1-DA2302A.docx", mkdocx(NCR))
    x = r["results"][0]
    ok(r["segment_mode"] == "라벨 구획", "docx 라벨 구획 인식", r["segment_mode"])
    ok(x["tag"] == "U1-DA2302A", "설비 태그 추출", x["tag"])
    ok(x["verdict_id"] == "4.5.1", "Cl-SCC 판정", x["verdict_id"])
    ok(x["temp_c"] == 80, "머리말 온도 반영", str(x["temp_c"]))


def test_docx_multi():
    """설비별 분할 — 다른 설비의 재질·유체가 섞이지 않아야 한다"""
    r = di.judge_document("정기검사.docx", mkdocx(MULTI))
    ok(r["count"] == 3, "설비 3건 분할", str(r["count"]))
    got = {x["tag"]: (x["verdict_id"], x["temp_c"]) for x in r["results"]}
    ok(got.get("E-101", ("", 0))[0] == "4.3.3", "E-101 → CUI", str(got.get("E-101")))
    ok(got.get("F-101", ("", 0))[0] == "4.4.2", "F-101 → 황화 부식", str(got.get("F-101")))
    ok(got.get("V-301", ("", 0))[0] == "5.1.2.3", "V-301 → Wet H2S", str(got.get("V-301")))
    ok(got.get("F-101", ("", 0))[1] == 340, "구간별 온도 개별 인식", str(got.get("F-101")))


def test_pdf():
    r = di.judge_document("P-201.pdf", mkpdf(NAC_PDF))
    x = r["results"][0]
    ok(x["verdict_id"] == "5.1.1.7", "PDF → 나프텐산 부식", x["verdict_id"])
    ok(x["temp_c"] == 320, "PDF 온도 인식", str(x["temp_c"]))


def test_errors():
    cases = [
        ("a.docx", b"SCDSA002\x00\x00rest", "DRM", "DRM docx 차단"),
        ("a.pdf", b"SCDSA002\x00\x00rest", "DRM", "DRM pdf 차단"),
        ("a.doc", b"PK\x03\x04", ".doc", "구형 .doc 차단"),
        ("a.hwp", b"xx", "hwp", "hwp 차단"),
        ("a.txt", b"xx", "지원하지", "미지원 형식 차단"),
    ]
    for name, data, needle, label in cases:
        try:
            di.judge_document(name, data)
            ok(False, label, "오류가 발생하지 않음")
        except ValueError as e:
            ok(needle.lower() in str(e).lower(), label, str(e)[:50])

    # 글자 없는 PDF (스캔본)
    import fitz
    d = fitz.open()
    d.new_page()
    d.new_page()
    data = d.tobytes()
    d.close()
    try:
        di.judge_document("scan.pdf", data)
        ok(False, "스캔 PDF 차단", "오류가 발생하지 않음")
    except ValueError as e:
        ok("스캔" in str(e), "스캔 PDF 차단", str(e)[:50])


def main():
    print("=" * 70)
    print("API 571 검사보고서 문서 판정 회귀 테스트")
    print("=" * 70)
    for fn in (test_docx_single, test_docx_multi, test_pdf, test_errors):
        fn()
    print("-" * 70)
    print("통과 %d / 전체 %d" % (PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
