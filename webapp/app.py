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

# eCMS 로컬 캐시. 캐시 파일이 없거나 모듈이 빠져도 앱은 그대로 돌아간다.
try:
    import ecms_cache
    _ECMS_OK = True
except Exception:
    _ECMS_OK = False

# eCMS 고정장치검사 — 공장(팀) × 설비종류 훑어보기. 캐시가 없으면 화면이 안내만 한다.
try:
    import ecms_browse
    _BROWSE_OK = True
except Exception:
    _BROWSE_OK = False

# NCR 손상기구 ↔ eCMS 점검이력 연결. 색인 파일이 없으면 화면이 안내만 한다.
try:
    import dm_link
    _DMLINK_OK = True
except Exception:
    _DMLINK_OK = False

# MAPS·NCR 공유폴더 통합검색. 공유폴더가 안 잡혀도 앱은 그대로 돌아간다.
try:
    import search_all
    _SEARCH_OK = True
except Exception:
    _SEARCH_OK = False

# 미결 NCR 자동 검출. NCR 아카이브 + eCMS 캐시를 교차검증한다.
try:
    import ncr_open
    _OPEN_OK = True
except Exception:
    _OPEN_OK = False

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

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

def _workflow_timeline(eq_id):
    """업무 흐름 DB의 이력을 설비 타임라인 항목으로 변환한다."""
    if not _WF_OK:
        return []
    from workflow import db as _wdb
    out = []
    try:
        for p in _wdb.query(
                "SELECT * FROM plan WHERE eq_id=? AND status='실시'", (eq_id,)):
            out.append({
                "date": p.get("done_date") or p.get("plan_date"),
                "source_type": "검사계획", "source": "검사계획",
                "type": p.get("method") or "",
                "result": "실시완료",
                "title": "검사 실시 — %s %s" % (p.get("part") or "", p.get("method") or ""),
                "content": "계획일 %s · 주기 %s개월 · 담당 %s" % (
                    p.get("plan_date"), p.get("cycle_months") or "-", p.get("owner") or "-"),
            })
        for r in _wdb.query("SELECT * FROM result WHERE eq_id=?", (eq_id,)):
            out.append({
                "date": r.get("insp_date"), "source_type": "검사결과",
                "source": r.get("source") or "검사결과", "type": r.get("method") or "",
                "result": r.get("judgement") or "",
                "title": "검사결과 [%s] %s" % (r.get("judgement") or "", r.get("part") or ""),
                "content": r.get("finding") or "",
            })
        for n in _wdb.query("SELECT * FROM ncr WHERE eq_id=?", (eq_id,)):
            out.append({
                "date": n.get("issue_date"), "source_type": "NCR추적",
                "source": "NCR", "type": n.get("urgency") or "",
                "result": n.get("status") or "",
                "title": "%s %s" % (n.get("ncr_no") or "NCR", n.get("title") or ""),
                "content": "상태 %s · 기한 %s%s" % (
                    n.get("status"), n.get("due_date") or "-",
                    (" · 손상기구 %s(%s)" % (n.get("dm_name"), n.get("dm_id")))
                    if n.get("dm_name") else ""),
            })
        for w in _wdb.query(
                "SELECT w.*, n.ncr_no FROM work w JOIN ncr n ON n.id=w.ncr_id "
                "WHERE n.eq_id=?", (eq_id,)):
            out.append({
                "date": w.get("log_date"), "source_type": "보수작업",
                "source": w.get("team") or "작업", "type": w.get("team") or "",
                "result": w.get("progress") or "",
                "title": "보수작업 — %s %s" % (w.get("team") or "", w.get("progress") or ""),
                "content": (w.get("note") or "") + (
                    " · 작업가능 %s" % w["next_date"] if w.get("next_date") else ""),
            })
    except Exception:
        return []
    return [o for o in out if o.get("date")]


@app.route("/equipment/<eq_id>")
def equipment_detail(eq_id):
    data = load_data()
    eq = next((e for e in data["equipments"] if e["id"] == eq_id), None)
    if not eq and _ECMS_OK:
        # equipment.json 에 없어도 eCMS 에 이력이 있으면 그 설비로 화면을 연다.
        # 캐시에는 설비가 14,984종 있는데 equipment.json 은 파일럿뿐이라,
        # 이 폴백이 없으면 대부분의 설비를 열 수 없다.
        eq = ecms_cache.equipment_stub(eq_id)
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
    # eCMS 로컬 캐시(일일점검 + 정치기계 검사이력). equipment.json 의 정적 이력과
    # 겹치는 건은 새로 만들지 않고 빈 판정·조치결과만 채운다. ecms_cache 참고.
    ecms_summary = {"available": False}
    if _ECMS_OK:
        try:
            timeline += ecms_cache.timeline_items(eq_id, timeline)
            ecms_summary = ecms_cache.summary(eq_id)
        except Exception:
            ecms_summary = {"available": False}
    # 새 시스템에서 관리하는 업무 흐름(검사계획·결과·NCR·보수작업)도 같은 축에 얹는다.
    # 설비번호 하나로 5개 시스템 이력을 한 화면에서 보게 하는 것이 목적이다.
    timeline += _workflow_timeline(eq_id)
    timeline.sort(key=lambda x: x.get("date",""), reverse=True)
    # EDISON 도면 목록
    drawings = []
    if EDISON_DIR.exists():
        for f in sorted(EDISON_DIR.glob("*.pdf")):
            drawings.append({"filename": f.name, "size_kb": f.stat().st_size // 1024})
    # 보고서 양식
    sheet_forms, ncr_forms, etc_forms = _list_forms()
    return render_template("detail.html", eq=eq, timeline=timeline, drawings=drawings,
                           sheet_forms=sheet_forms, ncr_forms=ncr_forms, etc_forms=etc_forms,
                           ecms=ecms_summary)

@app.route("/api/equipment")
def api_equipment():
    data = load_data()
    return jsonify(data["equipments"])

@app.route("/search")
def search_page():
    """설비번호 통합검색 — eCMS · MAPS · NCR 을 한 화면에서 본다."""
    return render_template("search.html", q=(request.args.get("q") or "").strip())


@app.route("/api/search")
def api_search():
    """세 저장소를 한 번에 조회한다. 한 곳이 실패해도 나머지는 돌려준다."""
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"query": q, "error": "설비번호를 2글자 이상 입력하세요."}), 200

    ecms = {"available": False, "total": 0, "rows": [], "stationary_rows": []}
    if _ECMS_OK:
        try:
            rows = ecms_cache.daily_rows(q)
            st = ecms_cache.stationary_rows(q)
            ecms = {"available": ecms_cache.available(), "total": len(rows),
                    "rows": rows, "stationary_rows": st}
        except Exception:
            pass

    maps_ = {"available": False, "total": 0, "rows": []}
    ncr_ = {"available": False, "total": 0, "rows": []}
    if _SEARCH_OK:
        try:
            maps_ = search_all.search_maps(q)
        except Exception:
            pass
        try:
            ncr_ = search_all.search_ncr(q)
        except Exception:
            pass

    # equipment.json 에 등록된 설비면 상세 페이지로 갈 수 있게 알려준다
    known = [e["id"] for e in load_data()["equipments"]
             if q.upper() in e["id"].upper()]
    ecms_eq = ecms_cache.find_equipment(q) if _ECMS_OK else []

    return jsonify({"query": q, "ecms": ecms, "maps": maps_, "ncr": ncr_,
                    "known_equipment": known, "ecms_equipment": ecms_eq})


@app.route("/ncr-open")
def ncr_open_page():
    """미결 NCR 자동 검출 — 아카이브 status 를 교차검증해 진짜 미결만 남긴다."""
    return render_template("ncr_open.html")


@app.route("/api/ncr-open")
def api_ncr_open():
    """요약 + 목록. 첫 호출은 NCR 공유폴더를 훑느라 15초쯤 걸리고 이후는 캐시다."""
    if not _OPEN_OK or not ncr_open.available():
        return jsonify({"available": False,
                        "error": "NCR 아카이브 또는 eCMS 캐시에 접근할 수 없습니다."}), 200
    try:
        return jsonify({
            "available": True,
            "summary": ncr_open.summary(),
            "rows": ncr_open.filtered(
                verdict=(request.args.get("verdict") or "").strip() or None,
                year=(request.args.get("year") or "").strip() or None,
                owner=(request.args.get("owner") or "").strip() or None,
                plant=(request.args.get("plant") or "").strip() or None,
                q=(request.args.get("q") or "").strip() or None,
                limit=int(request.args.get("limit") or 200)),
        })
    except Exception as e:
        return jsonify({"available": False, "error": str(e)}), 200


@app.route("/ncr-open/export.csv")
def ncr_open_export():
    """검출 결과를 엑셀로 뽑는다. 근거는 한 칸에 줄바꿈으로 넣는다."""
    if not _OPEN_OK or not ncr_open.available():
        abort(503)
    rows = ncr_open.filtered(
        verdict=(request.args.get("verdict") or "").strip() or None,
        year=(request.args.get("year") or "").strip() or None,
        owner=(request.args.get("owner") or "").strip() or None,
        plant=(request.args.get("plant") or "").strip() or None,
        q=(request.args.get("q") or "").strip() or None,
        limit=100000)
    import csv
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["판정", "NCR번호", "최초제기일", "경과년", "상태", "공장", "손상유형",
                "담당", "설비", "제목", "대상설비(본문)", "문제점", "원인", "대책",
                "재발근거수", "동일부위", "근거", "원본폴더"])
    for r in rows:
        ev = [f"{e['date']} {e['src']} {e['text']}" for e in r["recur"]] + \
             [f"{e['action_date'] or e['date']} 정치기계 조치완료 {e['action']}" for e in r["closed_by"]]
        w.writerow([r["verdict_label"], r["ncr_no"], r["date"], r["age_years"],
                    r["status"], r["plant"], r["damage"], r["owner"], " ".join(r["tags"]),
                    r["title"], r["item_no"], r["issue"], r["cause"], r["plan"],
                    r["recur_n"], r["same_spot_n"], "\n".join(ev),
                    # 원본을 직접 열어볼 수 있게 첨부 폴더 전체 경로를 준다
                    os.path.join(ncr_open.BASE, "mydrive_NCR", r["source_path"])
                    if r["source_path"] else ""])
    # 엑셀이 UTF-8 을 알아보게 BOM 을 붙인다
    data = io.BytesIO(("﻿" + buf.getvalue()).encode("utf-8"))
    return send_file(data, mimetype="text/csv", as_attachment=True,
                     download_name="미결NCR_검출.csv")


@app.route("/api/ncr-open/<eq_id>")
def api_ncr_open_equipment(eq_id):
    """설비 하나에 걸린 미결 NCR."""
    if not _OPEN_OK:
        return jsonify([])
    try:
        return jsonify(ncr_open.for_equipment(eq_id))
    except Exception:
        return jsonify([])


@app.route("/api/search/suggest")
def api_search_suggest():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify([])
    out = set(search_all.suggest(q) if _SEARCH_OK else [])
    if _ECMS_OK:
        out.update(r["id"] for r in ecms_cache.find_equipment(q, limit=20))
    return jsonify(sorted(out)[:25])


@app.route("/open-file")
def open_file():
    """MAPS·NCR 첨부를 Windows 에서 연다. 서버가 이 PC 에서 도는 전제다."""
    if not _SEARCH_OK:
        return jsonify({"error": "통합검색 모듈이 없습니다"}), 400
    full = search_all.open_path(request.args.get("source", ""),
                               request.args.get("path", ""))
    if not full:
        return jsonify({"error": "파일을 찾을 수 없습니다"}), 404
    subprocess.Popen(["explorer", full])
    return jsonify({"ok": True})


@app.route("/api/ecms/search")
def api_ecms_search():
    """설비번호 부분일치 검색 — 첫 화면 검색창이 쓴다.

    equipment.json 에 없는 설비도 eCMS 에 이력이 있으면 찾아준다."""
    q = (request.args.get("q") or "").strip()
    if not _ECMS_OK or len(q) < 2:
        return jsonify([])
    known = {e["id"] for e in load_data()["equipments"]}
    out = [r for r in ecms_cache.find_equipment(q) if r["id"] not in known]
    return jsonify(out)


@app.route("/ecms")
def ecms_browse_page():
    """eCMS 고정장치검사 기록을 공장(팀) × 설비종류 × 판정 × 연도로 훑어본다."""
    return render_template("ecms_browse.html")


@app.route("/api/ecms/browse")
def api_ecms_browse():
    """필터 결과 + 각 축의 분포(facet). 분류 표는 ecms/equipment_types.py."""
    if not _BROWSE_OK or not ecms_browse.available():
        return jsonify({"available": False,
                        "error": "eCMS 캐시(webapp/data/ecms_daily.sqlite)가 없습니다."}), 200
    try:
        a = request.args
        return jsonify(ecms_browse.browse(
            plant=(a.get("plant") or "").strip() or None,
            eq_type=(a.get("type") or "").strip() or None,
            state=(a.get("state") or "").strip() or None,
            year=(a.get("year") or "").strip() or None,
            q=(a.get("q") or "").strip() or None,
            limit=min(int(a.get("limit") or 500), 2000)))
    except Exception as e:
        return jsonify({"available": False, "error": str(e)}), 200


@app.route("/api/dm-link")
def api_dm_link():
    """손상기구 목록 — NCR 근거 문서 수(검사원 확정/엔진 추정)와 연결된 설비 수."""
    if not _DMLINK_OK or not dm_link.available():
        return jsonify({"available": False,
                        "error": "손상기구 색인(NCR_Audit/report/dm_index.jsonl) 또는 eCMS 캐시가 없습니다."}), 200
    try:
        return jsonify(dm_link.mechanisms())
    except Exception as e:
        return jsonify({"available": False, "error": str(e)}), 200


@app.route("/api/dm-link/<path:dm_id>")
def api_dm_link_equipment(dm_id):
    """한 손상기구로 NCR 이 난 설비들과 각 설비의 eCMS 최근 점검·판정·상태."""
    if not _DMLINK_OK or not dm_link.available():
        return jsonify({"available": False}), 200
    a = request.args
    try:
        return jsonify(dm_link.equipment_for(
            dm_id,
            plant=(a.get("plant") or "").strip() or None,
            status=(a.get("status") or "").strip() or None,
            source=(a.get("source") or "all").strip(),
            q=(a.get("q") or "").strip() or None))
    except Exception as e:
        return jsonify({"available": False, "error": str(e)}), 200


@app.route("/api/equipment-dm/<path:eq_id>")
def api_equipment_dm(eq_id):
    """설비 하나의 NCR 손상기구 이력 (설비 상세 화면용)."""
    if not _DMLINK_OK or not dm_link.available():
        return jsonify({"available": False, "mechanisms": []}), 200
    try:
        return jsonify(dm_link.for_equipment(eq_id))
    except Exception as e:
        return jsonify({"available": False, "mechanisms": [], "error": str(e)}), 200


def _csv_response(rows, header, filename):
    """UTF-8 BOM CSV — 엑셀이 한글을 바로 읽도록. 값의 줄바꿈·쉼표는 csv 모듈이 처리한다."""
    import csv
    from flask import Response
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    data = "﻿" + buf.getvalue()
    return Response(data, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"})


@app.route("/ecms/export.csv")
def ecms_browse_export():
    """설비종류별 화면의 현재 필터 결과를 CSV 로 (최대 20,000행)."""
    if not _BROWSE_OK or not ecms_browse.available():
        abort(404)
    a = request.args
    d = ecms_browse.browse(
        plant=(a.get("plant") or "").strip() or None,
        eq_type=(a.get("type") or "").strip() or None,
        state=(a.get("state") or "").strip() or None,
        year=(a.get("year") or "").strip() or None,
        q=(a.get("q") or "").strip() or None,
        limit=20000)
    from urllib.parse import quote
    rows = [(r["date"], r["plant"], r["plant_raw"], r["machine"], r["type"], r["detail"], r["position"],
             r["item"], r["check_type"], r["plan"], r["state"], r["action"], r["checker"],
             r["attachments"], "Y" if r["has_text"] else "") for r in d["rows"]]
    return _csv_response(rows, ["점검일", "공장(팀)", "eCMS 원본 팀", "설비", "종류", "세부", "위치", "점검항목",
                                "점검유형", "작업구분", "판정", "조치결과", "검사자", "첨부수", "소견본문"],
                         quote(f"eCMS_점검현황_{d['filters']['plant'] or '전체'}_{d['filters']['type'] or '전체'}.csv"))


@app.route("/api/dm-link/<path:dm_id>/export.csv")
def api_dm_link_export(dm_id):
    """손상기구 하나의 설비 목록 + eCMS 상태를 CSV 로."""
    if not _DMLINK_OK or not dm_link.available():
        abort(404)
    a = request.args
    d = dm_link.equipment_for(
        dm_id, plant=(a.get("plant") or "").strip() or None,
        status=(a.get("status") or "").strip() or None,
        source=(a.get("source") or "all").strip(), q=(a.get("q") or "").strip() or None)
    if not d.get("dm"):
        abort(404)
    from urllib.parse import quote
    rows = []
    for r in d["rows"]:
        ec = r["ecms"]
        rows.append((r["status"], r["machine"], r["plant"], r["type"], r["n_confirmed"], r["n_estimated"],
                     r["n_docs"], r["first_ncr"], r["last_ncr"], ec["last_date"], ec["last_state"],
                     ec["last_action"], ec["after_ncr"], ec["n"], r["last_title"],
                     "; ".join(f"{o['title']} {o['n']}" for o in r["other_dms"])))
    return _csv_response(rows, ["상태", "설비", "공장(팀)", "종류", "NCR 사건(확정)", "NCR 사건(추정)", "NCR 문서수",
                                "첫 NCR", "마지막 NCR", "eCMS 마지막 점검", "판정", "조치결과", "NCR 이후 점검수",
                                "eCMS 총 점검수", "최근 NCR 제목", "다른 손상기구"],
                         quote(f"손상기구_{d['dm']['id']}_{d['dm']['title']}.csv"))


@app.route("/api/ecms/unclassified")
def api_ecms_unclassified():
    """'미분류(접두어)' 로 남은 것 — equipment_types.py 를 보강할 때 본다."""
    if not _BROWSE_OK or not ecms_browse.available():
        return jsonify([])
    return jsonify(ecms_browse.unclassified_summary())


@app.route("/api/ecms/<eq_id>")
def api_ecms(eq_id):
    """설비별 eCMS 캐시 조회 — 화면 확인·디버깅용."""
    if not _ECMS_OK:
        return jsonify({"available": False, "reason": "ecms_cache 모듈 없음"}), 200
    return jsonify({
        **ecms_cache.summary(eq_id),
        "rows": ecms_cache.daily_rows(eq_id),
        "stationary_rows": ecms_cache.stationary_rows(eq_id),
    })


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

# ── API 571 손상기구 판정 ──────────────────────────────────────────────
# 지식베이스와 판정 엔진은 API571_KB 패키지에 있다 (원문 추출 + 한글 판별계층).
import sys as _sys
_sys.path.insert(0, str(ROOT / "API571_KB" / "src"))

try:
    import dm_screener as _dm
    from taxonomy import EQUIPMENT as _EQ, FLUID as _FL, MATERIAL as _MAT
    _DM_KB = _dm.load_kb()
except Exception as _e:          # 지식베이스 미빌드 시에도 나머지 기능은 살아 있어야 한다
    _dm, _DM_KB = None, []
    _EQ = _FL = _MAT = {}
    _DM_ERR = str(_e)


@app.route("/damage")
def damage_page():
    """검사결과 → 손상기구 판정 화면"""
    if _dm is None:
        return (f"<h3>손상기구 지식베이스를 불러오지 못했습니다: {_DM_ERR}</h3>"
                "<p><code>python API571_KB/src/build_kb.py</code> 를 먼저 실행하세요.</p>"), 500
    return render_template("damage.html",
                           equipment=_EQ, materials=_MAT, fluids=_FL,
                           kb_count=len(_DM_KB))


@app.route("/api/damage/screen", methods=["POST"])
def api_damage_screen():
    """검사결과 판정 API. 입력 JSON = {text, equipment[], materials[], fluids[],
    temp_c, pressure, year, tag, photos[]}"""
    if _dm is None:
        return jsonify({"error": "knowledge base not loaded"}), 500
    payload = request.get_json(silent=True) or {}
    temp = payload.get("temp_c")
    try:
        temp = float(temp) if temp not in (None, "") else None
    except (TypeError, ValueError):
        temp = None
    case = {
        "tag": payload.get("tag", ""),
        "text": payload.get("text", ""),
        "equipment": payload.get("equipment") or [],
        "materials": payload.get("materials") or [],
        "fluids": payload.get("fluids") or [],
        "temp_c": temp,
        "pressure": payload.get("pressure") or None,
        "year": payload.get("year") or None,
        "photos": payload.get("photos") or [],
    }
    result = _dm.screen(case, kb=_DM_KB, top=int(payload.get("top", 8)))
    result["report_text"] = _dm.render_text(result)
    return jsonify(result)


@app.route("/api/damage/catalog")
def api_damage_catalog():
    """66개 손상기구 카탈로그 (검색/조회용)"""
    return jsonify([{
        "id": e["id"], "title_ko": e["title_ko"], "title_en": e["title_en"],
        "abbr": e["abbr"], "category_ko": e["category_ko"],
        "summary_ko": e["summary_ko"], "materials": e["materials"],
        "equipment": e["equipment"], "fluids": e["fluids"],
        "temp_c": e["temp_c"], "temp_note": e["temp_note"],
        "key_points": e["key_points"], "nde": e["nde"],
        "confuse_with": e["confuse_with"],
    } for e in _DM_KB])


@app.route("/api/damage/<path:dm_id>")
def api_damage_detail(dm_id):
    """손상기구 1건 상세 (API 571 영문 원문 포함)"""
    for e in _DM_KB:
        if e["id"] == dm_id:
            return jsonify(e)
    abort(404)


# ── 검사결과 파일 일괄 판정 ────────────────────────────────────────────
try:
    import batch_input as _dmb
except Exception:
    _dmb = None
try:
    import doc_input as _dmd
except Exception:
    _dmd = None

DOC_EXT   = (".docx", ".docm", ".pdf")
TABLE_EXT = (".xlsx", ".xlsm", ".csv")


@app.route("/api/damage/batch", methods=["POST"])
def api_damage_batch():
    """검사보고서(.docx/.pdf) 또는 검사결과 표(.xlsx/.csv)를 올리면 손상기구를 판정한다."""
    if _dm is None:
        return jsonify({"error": "지식베이스를 불러오지 못했습니다."}), 500
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify({"error": "파일이 없습니다."}), 400

    name = f.filename.lower()
    try:
        data = f.read()
        if len(data) > 25 * 1024 * 1024:
            return jsonify({"error": "파일이 너무 큽니다 (25MB 이하)."}), 400

        if name.endswith(DOC_EXT) or name.endswith((".doc", ".hwp")):
            if _dmd is None:
                return jsonify({"error": "문서 판정 모듈을 불러오지 못했습니다."}), 500
            result = _dmd.judge_document(f.filename, data, kb=_DM_KB, top=3)
        elif name.endswith(TABLE_EXT) or name.endswith(".xls"):
            if _dmb is None:
                return jsonify({"error": "표 판정 모듈을 불러오지 못했습니다."}), 500
            result = _dmb.judge_file(f.filename, data, kb=_DM_KB, top=3)
            result["kind"] = "table"
        else:
            return jsonify({"error": "지원하지 않는 형식입니다 "
                                     "(.docx / .pdf / .xlsx / .csv)."}), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "파일을 처리하지 못했습니다: %s" % e}), 400
    result["filename"] = f.filename
    return jsonify(result)


# ── 검사 업무 흐름 (검사계획 → 결과 → NCR 추적 → 보수 → 분석) ─────────
try:
    from workflow import routes as _wf_routes
    _wf_routes.register(app)
    _WF_OK = True
except Exception as _e:
    _WF_OK = False
    _WF_ERR = str(_e)


# ── NCR 초안 생성 ──────────────────────────────────────────────────────
try:
    import ncr_draft as _ncr
    import codes as _codes
except Exception:
    _ncr = _codes = None


@app.route("/api/ncr/draft", methods=["POST"])
def api_ncr_draft():
    """검사결과 → NCR 초안 문안 ([문제점]/[원인]/[대책]/[조치결과])"""
    if _ncr is None:
        return jsonify({"error": "NCR 초안 모듈을 불러오지 못했습니다."}), 500
    p = request.get_json(silent=True) or {}
    inp = {k: p.get(k, "") for k in
           ("tag", "equipment", "material", "temperature", "pressure", "service",
            "finding", "location", "nde", "date", "remark",
            "t_now", "t_min", "t_prev", "t_nom", "years", "age")}
    if not str(inp.get("finding") or "").strip():
        return jsonify({"error": "검사 소견을 입력하세요."}), 400
    try:
        draft = _ncr.build(inp, kb=_DM_KB)
    except Exception as e:
        return jsonify({"error": "초안 생성에 실패했습니다: %s" % e}), 500
    return jsonify(draft)


@app.route("/api/codes")
def api_codes():
    """참조 코드 카탈로그"""
    if _codes is None:
        return jsonify({"error": "코드 KB 를 불러오지 못했습니다."}), 500
    return jsonify([{
        "id": c["id"], "name_ko": c["name_ko"], "name_en": c["name_en"],
        "issuer": c["issuer"], "edition": c["edition"], "kind": c["kind"],
        "kind_ko": _codes.KIND_KO[c["kind"]], "scope": c["scope"],
        "applies_to": c["applies_to"], "clauses": c["clauses"],
        "ncr_use": c["ncr_use"], "related_dm": c["related_dm"], "url": c.get("url", ""),
    } for c in _codes.all_codes()])


@app.route("/download/damage-template.csv")
def download_damage_template():
    """일괄 판정용 입력 양식 (CSV)"""
    if _dmb is None:
        abort(404)
    return send_file(io.BytesIO(_dmb.template_csv_bytes()),
                     mimetype="text/csv; charset=utf-8",
                     as_attachment=True,
                     download_name="검사결과_판정양식.csv")


if __name__ == "__main__":
    import os, sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
