"""고정기계 검사이력 관리 시스템 — Flask 웹앱"""
from flask import Flask, render_template, jsonify, send_file, abort, request
import io, json, os, re, subprocess, zipfile
from pathlib import Path

ROOT       = Path(__file__).parent.parent
DATA       = Path(__file__).parent / "data" / "equipment.json"
BACK_DATA  = ROOT / "Back_Data"
NCR_DIR    = BACK_DATA / "NCR"
MAPS_DIR   = BACK_DATA / "MAPS_Inspection Report"
EDISON_DIR = BACK_DATA / "EDISON"
FORM_DIR    = ROOT / "New_Report" / "Form"
UPLOAD_DIR  = ROOT / "New_Report" / "Uploaded"
GEN_SCRIPT  = ROOT / "System" / "generate_ncr.py"

ALLOWED_EXT = {".docx", ".pdf", ".xlsx", ".xls", ".png", ".jpg", ".jpeg", ".hwp"}

app = Flask(__name__)

# ── 보고서 자동완성 헬퍼 ────────────────────────────────────────────────

_NOTABLE_PAT = re.compile(
    r"균열|부식|손상|파손|파단|누출|누설|누기|결함|불량|"
    r"교체|보수|수리|조치|발생|탈락|박리|탈리|"
    r"Leak|PinHole|Pinhole|Crack|Corrosion|Damage|Repair|Replace|"
    r"비파괴", re.IGNORECASE
)

def _is_notable(source, result, title, content):
    """특이사항이 있는 이력인지 판별"""
    if source in ("NCR", "MAPS"):
        return True
    if result in ("조치필요", "이상"):
        return True
    return bool(_NOTABLE_PAT.search(title + " " + content))

def _pick_ncr(eq):
    """설비와 관련된 NCR 레코드 중 가장 내용이 충실한 것을 고른다.
    (build_data.py가 설비 필터링 없이 NCR 폴더 전체를 긁어오기 때문에,
     다른 설비의 NCR이 섞여 있을 수 있어 제목/파일명에 설비번호가 포함된 것만 우선 후보로 삼는다.)"""
    ncrs = eq.get("ncr", [])
    if not ncrs:
        return None
    nums = set(re.findall(r"\d{3,4}", (eq.get("id", "") + " " + eq.get("tag", ""))))
    def matches(n):
        joined = (n.get("title", "") + n.get("file", "")).replace(" ", "")
        return any(num in joined for num in nums)
    candidates = [n for n in ncrs if matches(n)] or ncrs
    def score(n):
        filled = sum(1 for k in ("cause", "action", "result") if n.get(k, "").strip())
        return (filled, len(n.get("problem", "")) + len(n.get("result", "")))
    candidates.sort(key=score, reverse=True)
    return candidates[0]

_SPLIT_RESULT = re.compile(r"\[\s*조치결과\s*\](.*)", re.DOTALL)
_SPLIT_CAUSE  = re.compile(r"손상\s*원인\s*[:：]?\s*(.+?)(?=\[|$)", re.DOTALL)

def _ncr_sections(ncr):
    """NCR 레코드에서 문제점/원인/대책/조치결과 텍스트를 최대한 뽑아낸다.
    build_data.py의 정규식 파싱이 완벽하지 않아 cause/action/result가 비어있는 경우가 많으므로,
    problem 블록에 섞여 들어간 마커(손상원인 / [조치결과])로 best-effort 재추출하고,
    그래도 없으면 원본 문서를 직접 보라는 안내 문구로 채운다 (내용을 지어내지 않음)."""
    if not ncr:
        return None
    blob = ncr.get("problem", "") or ""
    result = ncr.get("result", "").strip()
    cause = ncr.get("cause", "").strip()
    action = ncr.get("action", "").strip()

    m = _SPLIT_RESULT.search(blob)
    if not result and m:
        result = m.group(1).strip()[:400]
    problem_text = _SPLIT_RESULT.sub("", blob).strip()

    m2 = _SPLIT_CAUSE.search(problem_text)
    if not cause and m2:
        cause = m2.group(1).strip()
        problem_text = problem_text[: m2.start()].strip()

    src = ncr.get("file", "") or ncr.get("title", "")
    fallback = f"(자동 추출 데이터 없음 - 원본 문서 확인 필요: {src})"
    status = ncr.get("status", "")
    return {
        "title": ncr.get("title", "").strip() or "설비 점검 관련 문제점",
        "date": ncr.get("date", ""),
        "status": status,
        "problem": problem_text or fallback,
        "cause": cause or fallback,
        "action": action or fallback,
        "result": (f"[{status}] " if status else "") + (result or fallback),
        "file": ncr.get("file", ""),
    }

def _xesc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def _para_text(para_xml):
    """단락 내 모든 w:t 텍스트 연결"""
    return "".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", para_xml))

def _replace_para_text(para_xml, new_text):
    """단락 텍스트를 new_text로 교체, pPr·첫 번째 rPr 유지"""
    p_tag = re.match(r"<w:p(?:\s[^>]*)?>", para_xml).group(0)
    ppr_m = re.search(r"<w:pPr>.*?</w:pPr>", para_xml, re.DOTALL)
    rpr_m = re.search(r"<w:rPr>.*?</w:rPr>", para_xml, re.DOTALL)
    ppr = ppr_m.group(0) if ppr_m else ""
    rpr = rpr_m.group(0) if rpr_m else ""
    esc = _xesc(new_text)
    return f'{p_tag}{ppr}<w:r>{rpr}<w:t xml:space="preserve">{esc}</w:t></w:r></w:p>'

def _make_para(text):
    """새 단락 XML 생성 (본문 스타일)"""
    rpr = ('<w:rFonts w:ascii="굴림" w:eastAsia="굴림" w:hAnsi="굴림" w:cs="Arial"/>'
           '<w:color w:val="000000" w:themeColor="text1"/>'
           '<w:sz w:val="22"/><w:szCs w:val="22"/>')
    esc = _xesc(text)
    return (f'<w:p><w:pPr><w:contextualSpacing/><w:rPr>{rpr}</w:rPr></w:pPr>'
            f'<w:r><w:rPr>{rpr}</w:rPr>'
            f'<w:t xml:space="preserve">{esc}</w:t></w:r></w:p>')

def _fill_xml(xml, eq, fill_common, fill_osi):
    dd = eq.get("design_data", {})
    ncr = _pick_ncr(eq)
    ncr_sec = _ncr_sections(ncr)

    design_block = "".join(_make_para(line) for line in [
        f"□ Design Pressure: {dd.get('design_pressure','N/A')}  /  Oper. Pressure: {dd.get('oper_pressure','N/A')}",
        f"□ Design Temp: {dd.get('design_temp','N/A')}  /  Oper. Temp: {dd.get('oper_temp','N/A')}",
        f"□ Material: {dd.get('material','N/A')}  /  Thickness: {dd.get('thickness','N/A')}",
        f"□ Fluid: {dd.get('fluid','N/A')}  /  Capacity: {dd.get('capacity','N/A')}",
        f"□ Corr. Allowance: {dd.get('corr_allow','N/A')}",
    ])

    all_hist = []
    for h in eq.get("history", []):
        if _is_notable("ECMS", h.get("result",""), h.get("title",""), h.get("content","")):
            all_hist.append((h.get("date",""), "ECMS", h.get("title",""), h.get("type","")))
    for n in eq.get("ncr", []):
        all_hist.append((n.get("date",""), "NCR", n.get("title",""), n.get("type","")))
    for r in eq.get("reports", []):
        all_hist.append((r.get("date",""), "MAPS", r.get("title",""), r.get("type","")))
    all_hist.sort(key=lambda x: x[0])
    history_block = "".join(_make_para(
        f"□ {d}: {t} ({src}/{typ})" if typ else f"□ {d}: {t} ({src})"
    ) for d, src, t, typ in all_hist)

    no_ncr_msg = "(연계된 NCR 데이터 없음 - 직접 입력 필요)"
    overview_block = _make_para(
        f"□ {ncr_sec['problem']}" if ncr_sec else f"□ {no_ncr_msg}")
    problem_block  = _make_para(f"□ {ncr_sec['problem']}" if ncr_sec else f"□ {no_ncr_msg}")
    cause_block    = _make_para(f"□ {ncr_sec['cause']}" if ncr_sec else f"□ {no_ncr_msg}")
    action_block   = _make_para(f"□ {ncr_sec['action']}" if ncr_sec else f"□ {no_ncr_msg}")
    result_block   = _make_para(f"□ {ncr_sec['result']}" if ncr_sec else f"□ {no_ncr_msg}")

    parts = []
    pos = 0
    # fill_common 문서에서 "[헤더] → 예시 본문 문단들" 구조를 실데이터로 교체할 때,
    # 헤더 바로 뒤에 남아있는 원본 예시 문장들을 다음 헤더가 나올 때까지 비워낸다
    # (안 그러면 주입한 실데이터 뒤에 원본 예시 문장이 그대로 남아 뒤섞여 보인다).
    suppress_body = False

    for m in re.finditer(r"<w:p\b[^>]*>.*?</w:p>", xml, re.DOTALL):
        parts.append(xml[pos:m.start()])
        para = m.group(0)
        pt = _para_text(para)
        pt_s = "".join(pt.split())   # 공백 제거 버전
        pt_strip = pt.strip()
        extra = ""
        matched = False

        if fill_common:
            if "Plant" in pt and "Unit" in pt and "1." in pt:
                para = _replace_para_text(
                    para, f"1. Plant/Unit : {eq.get('plant','')} / {eq.get('unit','')}")
                matched = True
            elif re.search(r"2\.\s*Line\s*No", pt):
                para = _replace_para_text(para, f"2. Line No. : {eq.get('id','')}")
                matched = True
            elif re.search(r"2\.\s*Item.*No", pt):
                para = _replace_para_text(para, f"2. Item No. : {eq.get('id','')}")
                matched = True
            elif re.search(r"3\.\s*Item.*Name", pt):
                para = _replace_para_text(para, f"3. Item Name : {eq.get('name','')}")
                matched = True
            elif pt.startswith("TITLE:"):
                # TITLE은 원본 양식 그대로 둔다 (사용자가 직접 작성) - 헤더로만 인식해 억제 상태 해제
                matched = True
            elif pt_s == "[개요]":
                extra = overview_block
                matched = True
            elif pt_s == "[DesignData]":
                extra = design_block
                matched = True
            elif "설비이력" in pt_s:
                extra = history_block
                matched = True
            elif pt_s == "[문제점]":
                extra = problem_block
                matched = True
            elif pt_s == "[원인]":
                extra = cause_block
                matched = True
            elif pt_s == "[대책]":
                extra = action_block
                matched = True
            elif pt_strip.startswith("[임시조치결과]"):
                interim = "해당없음" if not ncr_sec or ncr_sec.get("status") != "임시조치" else ncr_sec.get("date", "")
                para = _replace_para_text(para, f"[임시조치결과] {interim}")
                extra = _make_para("□ 임시조치 없이 진행" if interim == "해당없음" else f"□ {ncr_sec['result']}")
                matched = True
            elif pt_strip.startswith("[조치결과]"):
                para = _replace_para_text(para, f"[조치결과] {ncr_sec['date'] if ncr_sec else ''}".rstrip())
                extra = result_block
                matched = True
            elif re.match(r"^\d+[\.\)]\s*\S", pt_strip):
                # "1. 육안검사 결과" 류 - 내용은 안 채우지만 본문 억제는 여기서 멈춘다
                matched = True

            if matched:
                # 헤더 문단 자체는 그대로 두되, 콘텐츠를 주입한 헤더는 다음 헤더가 나올 때까지
                # 뒤따르는 원본 예시 본문 문단들을 비워낸다. 숫자형 헤더("1. 육안검사...")는
                # 채울 내용이 없으므로 억제만 해제한다.
                suppress_body = bool(extra) or pt_strip.startswith("[임시조치결과]") or pt_strip.startswith("[조치결과]")
            elif suppress_body and pt_strip:
                para = _replace_para_text(para, "")

        elif fill_osi:
            if pt.startswith("PLANT :"):
                para = _replace_para_text(para, f"PLANT : {eq.get('plant','')}")
            elif "ITEM NO." in pt and "(NAME)" in pt:
                para = _replace_para_text(
                    para, f"ITEM NO. (NAME) : {eq.get('id','')} ({eq.get('name','')})")

        parts.append(para)
        if extra:
            parts.append(extra)
        pos = m.end()

    parts.append(xml[pos:])
    return "".join(parts)

# ──────────────────────────────────────────────────────────────────────────

def load_data():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)

def _list_forms():
    """FORM_DIR의 양식을 검사sheet/NCR/기타 3종으로 분류.
    "*.decrypted.docx" (사내 DRM 복호화 임시 사본)는 내부용이라 목록에서 제외한다."""
    sheet_forms, ncr_forms, etc_forms = [], [], []
    if FORM_DIR.exists():
        for f in sorted(FORM_DIR.glob("*.docx")):
            if f.name.endswith(".decrypted.docx"):
                continue
            entry = {"filename": f.name, "size_kb": f.stat().st_size // 1024,
                     "disabled": "사용금지" in f.name}
            if re.match(r'^\d+', f.name):
                sheet_forms.append(entry)
            elif f.name.startswith("NCR"):
                ncr_forms.append(entry)
            else:
                etc_forms.append(entry)
    return sheet_forms, ncr_forms, etc_forms

def _read_form_bytes(filename):
    """양식 원본 바이트를 읽는다. 사내 DRM으로 암호화된 원본(SCDSA002)이면
    미리 복호화해 둔 '<파일명>.decrypted.docx' 사본이 있는 경우 그걸 대신 사용한다."""
    form_path = FORM_DIR / filename
    if not form_path.exists():
        return None
    raw = form_path.read_bytes()
    if raw[:2] == b"PK":
        return raw
    decrypted_path = FORM_DIR / (form_path.stem + ".decrypted.docx")
    if decrypted_path.exists():
        draw = decrypted_path.read_bytes()
        if draw[:2] == b"PK":
            return draw
    return raw  # 복호화 사본도 없으면 원본(암호화 상태) 그대로 반환

@app.route("/")
def index():
    data = load_data()
    equipments = data["equipments"]
    return render_template("index.html", equipments=equipments)

@app.route("/equipment/<eq_id>")
def equipment_detail(eq_id):
    data = load_data()
    eq = next((e for e in data["equipments"] if e["id"] == eq_id), None)
    if not eq:
        abort(404)
    # 전체 이력 통합 정렬
    timeline = []
    for h in eq.get("history", []):
        timeline.append({**h, "source_type": "ECMS"})
    for n in eq.get("ncr", []):
        timeline.append({**n, "source_type": "NCR"})
    for r in eq.get("reports", []):
        timeline.append({**r, "source_type": "MAPS"})
    timeline.sort(key=lambda x: x.get("date",""), reverse=True)
    # EDISON 도면 목록
    drawings = []
    if EDISON_DIR.exists():
        for f in sorted(EDISON_DIR.glob("*.pdf")):
            drawings.append({"filename": f.name, "size_kb": f.stat().st_size // 1024})
    # 보고서 양식
    sheet_forms, ncr_forms, etc_forms = _list_forms()
    return render_template("detail.html", eq=eq, timeline=timeline, drawings=drawings,
                           sheet_forms=sheet_forms, ncr_forms=ncr_forms, etc_forms=etc_forms)

@app.route("/api/equipment")
def api_equipment():
    data = load_data()
    return jsonify(data["equipments"])

@app.route("/api/equipment/<eq_id>")
def api_equipment_detail(eq_id):
    data = load_data()
    eq = next((e for e in data["equipments"] if e["id"] == eq_id), None)
    if not eq:
        return jsonify({"error": "not found"}), 404
    return jsonify(eq)

@app.route("/download/ncr/<filename>")
def download_ncr(filename):
    path = NCR_DIR / filename
    if path.exists():
        return send_file(str(path), as_attachment=True)
    # 생성된 파일 확인
    path2 = ROOT / filename
    if path2.exists():
        return send_file(str(path2), as_attachment=True)
    abort(404)

@app.route("/download/maps/<filename>")
def download_maps(filename):
    path = MAPS_DIR / filename
    if path.exists():
        return send_file(str(path), as_attachment=True)
    abort(404)

@app.route("/reports")
def reports():
    sheet_forms, ncr_forms, etc_forms = _list_forms()
    total = len(sheet_forms) + len(ncr_forms) + len(etc_forms)
    return render_template("reports.html",
                           sheet_forms=sheet_forms, ncr_forms=ncr_forms,
                           etc_forms=etc_forms, total=total)

@app.route("/download/form/<path:filename>")
def download_form(filename):
    path = FORM_DIR / filename
    if path.exists():
        return send_file(str(path), as_attachment=True)
    abort(404)

@app.route("/generate/<eq_id>/<path:filename>")
def generate_form(eq_id, filename):
    """설비 데이터 자동완성 후 양식 반환"""
    data = load_data()
    eq = next((e for e in data["equipments"] if e["id"] == eq_id), None)
    if not eq:
        abort(404)
    form_path = FORM_DIR / filename
    if not form_path.exists():
        abort(404)

    raw = _read_form_bytes(filename)
    if raw[:2] != b"PK":
        # 원본이 암호화 상태이고 복호화 사본도 없는 경우 - 자동완성 불가, 원본 그대로 반환
        return send_file(str(form_path), as_attachment=True)

    with zipfile.ZipFile(io.BytesIO(raw), "r") as zin:
        if "word/document.xml" not in zin.namelist():
            abort(404)
        doc_xml = zin.read("word/document.xml").decode("utf-8")
        all_files = {item.filename: zin.read(item) for item in zin.infolist()}

    fill_common = "공통_검사보고서" in filename or filename.startswith("NCR")
    fill_osi    = bool(re.match(r"^\d+", filename)) and not fill_common

    if fill_common or fill_osi:
        doc_xml = _fill_xml(doc_xml, eq, fill_common, fill_osi)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, fbytes in all_files.items():
            if fname == "word/document.xml":
                zout.writestr(fname, doc_xml.encode("utf-8"))
            else:
                zout.writestr(fname, fbytes)
    buf.seek(0)

    safe_name = f"{eq_id}_{filename}"
    return send_file(buf, as_attachment=True,
                     download_name=safe_name,
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@app.route("/api/uploads/<eq_id>")
def api_uploads(eq_id):
    folder = UPLOAD_DIR / eq_id
    if not folder.exists():
        return jsonify([])
    files = []
    for f in sorted(folder.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file():
            files.append({"filename": f.name, "size_kb": f.stat().st_size // 1024,
                          "mtime": f.stat().st_mtime})
    return jsonify(files)

@app.route("/upload/<eq_id>", methods=["POST"])
def upload_file(eq_id):
    if "file" not in request.files:
        return jsonify({"error": "파일 없음"}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "파일명 없음"}), 400
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        return jsonify({"error": f"허용되지 않는 형식: {ext}"}), 400
    folder = UPLOAD_DIR / eq_id
    folder.mkdir(parents=True, exist_ok=True)
    save_path = folder / file.filename
    file.save(str(save_path))
    return jsonify({"ok": True, "filename": file.filename})

@app.route("/download/upload/<eq_id>/<path:filename>")
def download_upload(eq_id, filename):
    path = UPLOAD_DIR / eq_id / filename
    if path.exists():
        return send_file(str(path), as_attachment=True)
    abort(404)

@app.route("/delete/upload/<eq_id>/<path:filename>", methods=["DELETE"])
def delete_upload(eq_id, filename):
    path = UPLOAD_DIR / eq_id / filename
    if path.exists():
        path.unlink()
        return jsonify({"ok": True})
    abort(404)

@app.route("/view/edison/<path:filename>")
def view_edison(filename):
    path = EDISON_DIR / filename
    if path.exists():
        return send_file(str(path), mimetype="application/pdf")
    abort(404)

@app.route("/download/edison/<path:filename>")
def download_edison(filename):
    path = EDISON_DIR / filename
    if path.exists():
        return send_file(str(path), as_attachment=True)
    abort(404)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
