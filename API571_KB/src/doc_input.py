# -*- coding: utf-8 -*-
"""검사보고서 문서(.docx / .pdf) → 손상기구 판정.

현장에서 올리는 것은 표가 아니라 보고서 원본이다. 문서에서 본문을 뽑고,
설비 태그(U1-DA2302A, E-101 …)를 기준으로 구간을 나눈 뒤 구간마다 판정한다.

사내 문서는 대부분 DRM(SoftCamp) 보호라 그대로는 열리지 않는다.
그 경우 파일 앞부분 서명을 보고 사람이 이해할 수 있는 안내로 되돌려준다.
"""
import io
import re
import zipfile

import dm_screener as dm

MAX_SEGMENTS = 100
DRM_SIGNATURES = (b"SCDSA", b"DRMV", b"\xd0\xcf\x11\xe0")   # SoftCamp / 구형 OLE

# 설비 태그 — 사내 표기(U1-DA2302A)와 일반 표기(E-101, V-301, F-101A) 모두
TAG_PATTERNS = [
    re.compile(r"\b[A-Z]{1,2}\d-[A-Z]{2,3}\d{3,4}[A-Z]?\b"),   # U1-DA2302A
    re.compile(r"\b[A-Z]{1,3}-\d{3,4}[A-Z]?\b"),               # E-101, V-301A
]

# NCR 문서의 구획 라벨
SECTION_LABELS = ["문제점", "원인", "손상원인", "대책", "조치결과", "임시조치",
                  "검사결과", "점검결과", "소견", "특이사항"]

# 판정에 쓸 소견 성격의 라벨 (대책·조치결과는 손상 서술이 아니므로 제외)
FINDING_LABELS = ["문제점", "검사결과", "점검결과", "소견", "특이사항", "손상원인", "원인"]

_TEMP = re.compile(r"(?:운전|설계|사용|표면|금속)?\s*온도[^\d\-]{0,6}(-?\d{1,4})\s*(?:°|˚)?\s*([CF℃℉])?"
                   r"|(-?\d{1,4})\s*(?:°|˚)\s*([CF℃℉])")


# ── 문서 → 텍스트 ───────────────────────────────────────────────────────
def _check_drm(data, kind):
    for sig in DRM_SIGNATURES:
        if data.startswith(sig):
            raise ValueError(
                "DRM으로 보호된 파일이라 열 수 없습니다. "
                "보안 해제본(복호화 사본)을 만든 뒤 그 파일을 올려 주세요. "
                "(파일 서명: %s)" % data[:8].decode("latin-1", "replace").strip())
    if kind == "docx" and not data.startswith(b"PK"):
        raise ValueError("올바른 .docx 파일이 아닙니다. 파일이 손상되었거나 "
                         "확장자만 바뀐 구형 .doc 일 수 있습니다.")


def read_docx(data):
    """문단은 줄바꿈, 표 칸은 탭으로 구분하여 본문을 뽑는다."""
    _check_drm(data, "docx")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = [n for n in z.namelist()
                     if n == "word/document.xml"
                     or re.match(r"word/(header|footer)\d*\.xml$", n)]
            if "word/document.xml" not in names:
                raise ValueError("문서 본문(word/document.xml)을 찾을 수 없습니다.")
            xml = z.read("word/document.xml").decode("utf-8", "ignore")
    except zipfile.BadZipFile:
        raise ValueError("파일을 열 수 없습니다. DRM 보호 또는 손상된 파일일 수 있습니다.")

    # 구조를 살려서 텍스트화
    xml = re.sub(r"<w:tab[ /][^>]*>", "\t", xml)
    xml = re.sub(r"<w:br[ /][^>]*>", "\n", xml)
    xml = re.sub(r"</w:tc>", "\t", xml)          # 표의 칸 구분
    xml = re.sub(r"</w:tr>", "\n", xml)          # 표의 행 구분
    xml = re.sub(r"</w:p>", "\n", xml)           # 문단 구분
    text = re.sub(r"<[^>]+>", "", xml)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def read_pdf(data):
    if data.startswith(b"SCDSA") or not data.startswith(b"%PDF"):
        _check_drm(data, "pdf")
        raise ValueError("올바른 PDF 파일이 아닙니다.")
    try:
        import fitz
    except ImportError:
        raise ValueError("PyMuPDF 가 설치되어 있지 않아 PDF를 읽을 수 없습니다.")
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        pages = [p.get_text() for p in doc]
        n = doc.page_count
    finally:
        doc.close()
    text = "\n".join(pages).strip()
    if len(text) < max(60, 20 * n):
        raise ValueError(
            "PDF에서 글자를 거의 찾지 못했습니다(%d쪽, %d자). 스캔 이미지 PDF로 보입니다. "
            "텍스트가 포함된 PDF로 다시 저장하거나, 소견을 직접 입력해 판정해 주세요."
            % (n, len(text)))
    return text


def read_any(filename, data):
    name = (filename or "").lower()
    if name.endswith(".docx") or name.endswith(".docm"):
        return read_docx(data)
    if name.endswith(".pdf"):
        return read_pdf(data)
    if name.endswith(".doc"):
        raise ValueError("구형 .doc 형식은 지원하지 않습니다. .docx 로 저장 후 올려 주세요.")
    if name.endswith(".hwp"):
        raise ValueError("한글(.hwp) 파일은 지원하지 않습니다. PDF 로 저장 후 올려 주세요.")
    raise ValueError("지원하지 않는 형식입니다 (.docx / .pdf 만 가능).")


# ── 본문 → 판정 구간 ────────────────────────────────────────────────────
def find_tags(text):
    """본문에 등장하는 설비 태그를 등장 순서대로 (위치, 태그) 로 돌려준다."""
    hits = []
    for pat in TAG_PATTERNS:
        for m in pat.finditer(text):
            hits.append((m.start(), m.group()))
    hits.sort()
    # 같은 위치 중복 제거
    out, seen = [], set()
    for pos, tag in hits:
        if pos in seen:
            continue
        seen.add(pos)
        out.append((pos, tag))
    return out


def extract_labeled(text):
    """[문제점] … [원인] … 형태의 구획을 뽑는다."""
    found = {}
    alt = "|".join(re.escape(l) for l in SECTION_LABELS)
    pat = re.compile(r"[\[【(]\s*(" + alt + r")\s*[\]】)]\s*(.*?)"
                     r"(?=[\[【(]\s*(?:" + alt + r")\s*[\]】)]|$)", re.S)
    for m in pat.finditer(text):
        label, body = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()
        if body:
            found.setdefault(label, []).append(body)
    return {k: " ".join(v) for k, v in found.items()}


def parse_temperature(text):
    for m in _TEMP.finditer(text or ""):
        val = m.group(1) or m.group(3)
        unit = (m.group(2) or m.group(4) or "").upper()
        if val is None:
            continue
        try:
            v = float(val)
        except ValueError:
            continue
        if unit in ("F", "℉"):
            v = (v - 32) * 5.0 / 9.0
        if -100 <= v <= 1700:
            return v
    return None


META_KEYS = re.compile(
    r"(재질|재료|材質|material|운전\s*온도|설계\s*온도|사용\s*온도|온도|압력|유체|서비스|"
    r"취급\s*물질|공정|설비\s*(?:번호|명|종류|유형)|장치|type|service)", re.I)


def extract_meta_lines(text, limit=10):
    """'재질: STS 304   운전온도: 80℃' 처럼 설비 제원이 적힌 머리말 줄을 모은다.

    소견 구획만 잘라내면 재질·온도가 빠져 판정이 약해지므로, 이 줄들을 각 판정
    단위에 함께 붙여 준다.
    """
    lines = []
    for raw in text.split("\n"):
        ln = re.sub(r"\s+", " ", raw).strip()
        if not (8 <= len(ln) <= 200):
            continue
        if ln.startswith(("[", "【")):          # 소견 구획 자체는 제외
            continue
        if len(META_KEYS.findall(ln)) >= 1 and re.search(r"[:：]|\t", ln):
            lines.append(ln)
        if len(lines) >= limit:
            break
    return lines


def segment(text, filename=""):
    """본문을 판정 단위로 나눈다.

    ① [문제점] 같은 구획이 있으면 그 내용을 소견으로 삼는다.
    ② 설비 태그가 2개 이상 나오면 태그별로 본문을 쪼갠다.
    ③ 둘 다 없으면 문서 전체를 한 건으로 본다.
    """
    labeled = extract_labeled(text)
    tags = find_tags(text)
    uniq_tags = []
    for _, t in tags:
        if t not in uniq_tags:
            uniq_tags.append(t)

    meta = extract_meta_lines(text)
    meta_txt = " ".join(meta)

    def with_meta(body):
        """설비 제원 머리말을 소견 앞에 붙인다 (이미 들어 있으면 그대로)."""
        if meta_txt and meta_txt[:40] not in body:
            return (meta_txt + " " + body).strip()
        return body

    # 파일명에 있는 태그를 대표 태그로 (본문에 없을 때 대비)
    fname_tags = []
    for pat in TAG_PATTERNS:
        fname_tags += pat.findall(filename or "")

    # ① 라벨 구획이 있고 설비가 하나뿐이면 — 보고서 1건
    finding = " ".join(labeled[l] for l in FINDING_LABELS if l in labeled).strip()
    if finding and len(uniq_tags) <= 1:
        tag = (uniq_tags or fname_tags or [""])[0]
        return [{"tag": tag, "text": with_meta(finding), "source": "라벨 구획",
                 "excerpt": finding[:180]}]

    # ② 설비 태그가 여러 개 — 태그 등장 위치로 분할
    if len(uniq_tags) >= 2:
        segs, positions = [], []
        for pos, tag in tags:
            if not positions or tag != positions[-1][1]:
                positions.append((pos, tag))
        for i, (pos, tag) in enumerate(positions):
            end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
            body = re.sub(r"\s+", " ", text[pos:end]).strip()
            if len(body) < 25:                     # 목차·머리글의 단순 나열은 건너뛴다
                continue
            # 태그 분할 구간은 각자 자기 제원 줄을 이미 포함하므로 문서 전체
            # 머리말을 붙이지 않는다 (다른 설비의 재질·유체가 섞이는 것을 방지)
            segs.append({"tag": tag, "text": body, "source": "설비 태그 분할",
                         "excerpt": body[:180]})
            if len(segs) >= MAX_SEGMENTS:
                break
        # 같은 태그가 여러 번 나오면 합친다
        merged = {}
        for s in segs:
            if s["tag"] in merged:
                merged[s["tag"]]["text"] += " " + s["text"]
            else:
                merged[s["tag"]] = s
        if merged:
            return list(merged.values())

    # ③ 문서 전체를 1건으로
    body = re.sub(r"\s+", " ", finding or text).strip()
    tag = (uniq_tags or fname_tags or [""])[0]
    return [{"tag": tag, "text": with_meta(body) if finding else body,
             "source": "문서 전체", "excerpt": body[:180]}]


# ── 판정 ────────────────────────────────────────────────────────────────
def judge_segments(segments, kb=None, top=3):
    kb = kb or dm.load_kb()
    out = []
    for i, seg in enumerate(segments):
        temp_c = parse_temperature(seg["text"])
        case = {"tag": seg["tag"], "text": seg["text"],
                "equipment": [], "materials": [], "fluids": [],
                "temp_c": temp_c, "pressure": None, "year": None, "photos": []}
        res = dm.screen(case, kb=kb, top=top)
        cands = res.get("candidates", [])
        best = cands[0] if cands else None
        out.append({
            "row": i + 1,
            "tag": seg["tag"],
            "source": seg["source"],
            "excerpt": seg["excerpt"],
            "temp_c": temp_c,
            "input": {"equipment": "", "finding": seg["excerpt"]},
            "top": [{
                "id": c["id"], "title_ko": c["title_ko"], "abbr": c.get("abbr", ""),
                "score": round(c["score"], 1), "confidence": c.get("confidence", ""),
                "evidence": c.get("evidence", [])[:4], "nde": c.get("nde", []),
            } for c in cands],
            "verdict": (best["title_ko"] if best else "판정 불가"),
            "verdict_id": (best["id"] if best else ""),
            "score": (round(best["score"], 1) if best else 0.0),
            "confidence": (best.get("confidence", "") if best else "정보부족"),
            "next_nde": (res.get("next_checks") or {}).get("nde", [])[:4],
            "next_data": (res.get("next_checks") or {}).get("data", [])[:4],
            "differentials": [d.get("label", "") for d in res.get("differentials", [])],
        })
    return out


def judge_document(filename, data, kb=None, top=3):
    text = read_any(filename, data)
    if not text.strip():
        raise ValueError("문서에서 본문을 찾지 못했습니다.")
    segments = segment(text, filename)
    if not segments:
        raise ValueError("판정할 내용을 찾지 못했습니다.")
    results = judge_segments(segments, kb=kb, top=top)
    return {
        "filename": filename,
        "kind": "document",
        "chars": len(text),
        "segment_mode": segments[0]["source"],
        "count": len(results),
        "results": results,
        "mapping": {},
    }
