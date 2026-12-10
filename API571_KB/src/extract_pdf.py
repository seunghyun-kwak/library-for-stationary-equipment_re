# -*- coding: utf-8 -*-
"""API 571 PDF -> 구조화 JSON 추출 파이프라인.

원본 PDF는 사내 DRM(SoftCamp)으로 보호되어 있어 일반 PDF 라이브러리로 열리지 않는다.
Adobe Acrobat COM(IAC)으로 열어 평문 사본을 만든 뒤 PyMuPDF로 텍스트를 추출하고,
API 571의 고정된 절 구조(x.y.z.1 Description ~ .9 References)로 분할한다.

사용법:
    python src/extract_pdf.py                       # 기본 경로 사용
    python src/extract_pdf.py "<pdf경로>" "<출력json>"

출력: data/api571_sections.json  (66개 손상기구의 영문 원문 8개 절)
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PDF = os.path.join(os.path.dirname(ROOT), "API", "API 571_2011.pdf")
DEFAULT_OUT = os.path.join(ROOT, "data", "api571_sections.json")

# API 571 각 손상기구 절의 고정 하위 구조
SUBNAMES = {
    "1": "description",          # Description of Damage
    "2": "affected_materials",   # Affected Materials
    "3": "critical_factors",     # Critical Factors
    "4": "affected_units",       # Affected Units or Equipment
    "5": "appearance",           # Appearance or Morphology of Damage
    "6": "prevention",           # Prevention / Mitigation
    "7": "inspection",           # Inspection and Monitoring
    "8": "related_mechanisms",   # Related Mechanisms
    "9": "references",           # References
    "10": "references",
}

NOISE = [
    re.compile(r"^===== PDFPAGE \d+ =====$"),
    re.compile(r"^Copyright American Petroleum Institute\s*$"),
    re.compile(r"^Provided by IHS under license with API\s*$"),
    re.compile(r"^Licensee=", re.I),
    re.compile(r"^Not for Resale", re.I),
    re.compile(r"^No reproduction or networking permitted", re.I),
    re.compile(r"^-[-`,'\s]+$"),
    re.compile(r"^_{10,}\s*$"),
    re.compile(r"^Damage Mechanisms Affecting Fixed Equipment in the Refining Industry\s*$"),
    re.compile(r"^API RECOMMENDED PRACTICE 571\s*$", re.I),
    re.compile(r"^[45AB]-\d+\s*$"),
]

DM_HEAD = re.compile(r"^(4\.[2-5]\.\d{1,2}|5\.1\.\d\.\d{1,2})\s+(\S.*?)\s*$")
SUB_HEAD = re.compile(r"^(4\.[2-5]\.\d{1,2}\.\d{1,2}|5\.1\.\d\.\d{1,2}\.\d{1,2})\s*(.*)$")
BARE = re.compile(r"^(4\.[2-5]\.\d{1,2}(?:\.\d{1,2})?|5\.1\.\d\.\d{1,2}(?:\.\d{1,2})?)\s*$")
BULLET = re.compile(r"^([a-z]\)|\d{1,2}\)|\d{1,2}\.)\s*$")
BULLET_START = re.compile(r"^([a-z]\)|\d{1,2}\)|\d{1,2}\.)\s+")
FIGLINE = re.compile(r"^(Figure|Table)\s+[45AB]?-?\d", re.I)
# 마지막 손상기구 뒤의 부속서(ANNEX A 기술문의 안내·주문서) — 참고문헌에 섞이지 않게 여기서 끊는다
END_MARK = re.compile(r"^(ANNEX\s+[A-Z]\b|This page intentionally left blank)", re.I)


def decrypt_with_acrobat(src: str) -> str:
    """DRM 보호 PDF를 Acrobat COM으로 열어 평문 사본 경로를 돌려준다."""
    with open(src, "rb") as f:
        head = f.read(8)
    if head.startswith(b"%PDF"):
        return src  # 이미 평문

    import time

    import pythoncom
    import win32com.client as win32

    pythoncom.CoInitialize()
    dst = os.path.join(tempfile.gettempdir(),
                       os.path.splitext(os.path.basename(src))[0] + "_plain.pdf")

    app = win32.Dispatch("AcroExch.App")
    app.Show()
    av = win32.Dispatch("AcroExch.AVDoc")
    if not av.Open(src, "api571_decrypt"):
        raise RuntimeError(f"Acrobat이 파일을 열지 못했습니다: {src}")
    time.sleep(3)
    pd = av.GetPDDoc()
    pd.Save(1, dst)          # 1 = PDSaveFull
    pd.Close()
    av.Close(False)
    try:
        app.Exit()
    except Exception:
        pass
    return dst


def pdf_to_text(pdf_path: str) -> str:
    import fitz  # PyMuPDF

    doc = fitz.open(pdf_path)
    parts = []
    for i, page in enumerate(doc):
        parts.append(f"\n\n===== PDFPAGE {i + 1} =====\n")
        parts.append(page.get_text("text"))
    return "".join(parts)


def clean_lines(raw: str) -> list[str]:
    out = []
    for ln in raw.split("\n"):
        s = ln.rstrip()
        if any(p.match(s.strip()) for p in NOISE):
            continue
        out.append(s)

    # 번호만 있는 줄과 다음 제목 줄을 합친다 (PDF 레이아웃상 분리되어 추출됨)
    merged, k = [], 0
    while k < len(out):
        s = out[k]
        if BARE.match(s.strip()):
            j = k + 1
            while j < len(out) and not out[j].strip():
                j += 1
            if j < len(out):
                merged.append(s.strip() + " " + out[j].strip())
                k = j + 1
                continue
        merged.append(s)
        k += 1
    return merged


def normalize(text: str) -> str:
    src = [x.strip() for x in (text or "").split("\n")]
    src = [x for x in src if x and not FIGLINE.match(x)]

    joined, i = [], 0
    while i < len(src):
        if BULLET.match(src[i]) and i + 1 < len(src):
            joined.append(src[i] + " " + src[i + 1])
            i += 2
        else:
            joined.append(src[i])
            i += 1

    para = []
    for x in joined:
        if not para or BULLET_START.match(x):
            para.append(x)
        else:
            para[-1] = para[-1].rstrip() + " " + x
    result = "\n".join(p.strip() for p in para)
    return re.sub(r"[ \t]{2,}", " ", result).strip()


def parse_sections(lines: list[str]) -> list[dict]:
    heads = {}
    for i, s in enumerate(lines):
        if "...." in s:          # 목차 줄 제외
            continue
        m = DM_HEAD.match(s)
        if not m:
            continue
        num = m.group(1)
        window = "\n".join(lines[i:i + 8])
        if re.search(re.escape(num) + r"\.1\b", window):
            heads[num] = (i, m.group(2))

    ordered = sorted(heads.items(), key=lambda kv: kv[1][0])
    results = []
    for idx, (num, (start, title)) in enumerate(ordered):
        end = ordered[idx + 1][1][0] if idx + 1 < len(ordered) else len(lines)
        if idx + 1 >= len(ordered):
            for k in range(start + 1, len(lines)):
                if END_MARK.match(lines[k].strip()):
                    end = k
                    break
        body = lines[start + 1:end]

        subs, cur, buf, j = {}, None, [], 0
        while j < len(body):
            m = SUB_HEAD.match(body[j].strip())
            if m and m.group(1).startswith(num + "."):
                tail = m.group(1).split(".")[-1]
                label = m.group(2).strip()
                if not label and j + 1 < len(body):
                    j += 1
                if cur:
                    subs[cur] = "\n".join(buf).strip()
                cur = SUBNAMES.get(tail, "sub_" + tail)
                if cur in subs:
                    cur += "_2"
                buf = []
                j += 1
                continue
            buf.append(body[j])
            j += 1
        if cur:
            subs[cur] = "\n".join(buf).strip()

        results.append({
            "id": num,
            "title": re.sub(r"\s+", " ", title).strip(),
            **{k: normalize(v) for k, v in subs.items()},
        })
    return results


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT

    print(f"[1/4] PDF 확인: {src}")
    plain = decrypt_with_acrobat(src)
    if plain != src:
        print(f"      DRM 해제 사본: {plain}")

    print("[2/4] 텍스트 추출")
    raw = pdf_to_text(plain)

    print("[3/4] 절 구조 분할")
    sections = parse_sections(clean_lines(raw))
    print(f"      손상기구 {len(sections)}건")

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(sections, f, ensure_ascii=False, indent=1)
    print(f"[4/4] 저장: {out}")


if __name__ == "__main__":
    main()
