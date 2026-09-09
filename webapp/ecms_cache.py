"""eCMS 검사이력 로컬 캐시 조회.

원본은 사내 Databricks 다.
  - 일일점검      maintenance.inspection_report.ecms_daily_report
  - 정치기계이력  maintenance.inspection_pm_history.equipment_inspection_stationary_pm

웹앱이 Databricks 에 직접 붙을 수단이 없어(자격증명 미설치, 사내 MCP 는 대화형 OAuth)
로컬 SQLite 캐시를 읽는다. 캐시 만들기·갱신은 ecms/README.md 참고.

캐시 파일이 없어도 앱은 그대로 돌아간다. 이 모듈은 빈 결과를 돌려줄 뿐이다.
"""
import os
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "data" / "ecms_daily.sqlite"

# 설비 하나에 점검이 수백 건인 경우가 있어(윤활 분석은 주 단위) 상한을 둔다.
MAX_ROWS = 300


def available():
    return DB.exists()


def _conn():
    c = sqlite3.connect(str(DB))
    c.row_factory = sqlite3.Row
    return c


def meta():
    if not available():
        return {}
    try:
        with _conn() as c:
            return {r["k"]: r["v"] for r in c.execute("SELECT k, v FROM meta")}
    except sqlite3.Error:
        return {}


def _key(s):
    """eCMS 설비명에는 앞뒤 공백이 섞인 행이 있다 (예: ' 3”P92109-AA1 ')."""
    return (s or "").strip().upper()


def _dash(v):
    """'-' 와 공란은 같은 뜻이라 하나로 본다."""
    s = (v or "").strip()
    return "" if s in ("", "-") else s


def _has_report_text(conn):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='report_text'"
    ).fetchone() is not None


def daily_rows(eq_id):
    """일일점검 원본 행. 설비명 또는 점검위치로 찾는다.

    점검위치에 실제 설비태그가 들어가는 경우가 많다
    (예: 'E1-LV115-3→FA1125 연결배관').

    성적서 소견 원문(report_text)이 적재되어 있으면 함께 붙인다.
    eCMS 테이블에는 소견 컬럼이 없어 이것만이 '무엇이 어떻게 잘못됐는가' 를 담는다."""
    if not available():
        return []
    k = _key(eq_id)
    try:
        with _conn() as c:
            join = ""
            cols = "NULL AS report_text"
            if _has_report_text(c):
                join = "LEFT JOIN report_text t ON t.report_file = e.report_file"
                cols = "t.body AS report_text"
            return [dict(r) for r in c.execute(
                f"""SELECT e.check_date, e.plant_nm, e.machine_nm, e.position,
                           e.pm_check_type, e.check_type, e.check_plan, e.check_state,
                           e.action_result, e.checker_name, e.attached_files,
                           e.report_file, e.is_fixed, {cols}
                    FROM ecms_inspections e {join}
                    WHERE e.machine_key = ? OR e.position LIKE ?
                    ORDER BY e.check_date DESC
                    LIMIT ?""",
                (k, f"%{eq_id.strip()}%", MAX_ROWS))]
    except sqlite3.Error:
        return []


def stationary_rows(eq_id):
    """정치기계 검사이력 — 문제점·원인·대책·NCR번호가 들어 있는 이력."""
    if not available():
        return []
    k = _key(eq_id)
    try:
        with _conn() as c:
            return [dict(r) for r in c.execute(
                """SELECT * FROM stationary_pm
                   WHERE equipment_key = ? OR equipment_key LIKE ?
                   ORDER BY inspection_date DESC
                   LIMIT 60""",
                (k, f"%{k}%"))]
    except sqlite3.Error:
        return []


def _daily_to_item(r):
    """detail.html 타임라인 항목 형식으로 변환한다.

    source_type 을 'ECMS' 로 맞추면 기존 템플릿이 그대로 렌더한다
    (판정 배지·본문·이미지 자리까지)."""
    head = []
    if _dash(r["position"]):
        head.append("위치: %s" % _dash(r["position"]))
    if _dash(r["action_result"]):
        head.append("조치결과: %s" % _dash(r["action_result"]))
    if _dash(r["checker_name"]):
        head.append("검사자: %s" % _dash(r["checker_name"]))
    if _dash(r["check_plan"]):
        head.append(_dash(r["check_plan"]))

    parts = [" · ".join(head)] if head else []

    # 성적서 소견 원문 — 있으면 이게 본문의 핵심이다
    body = _dash(r.get("report_text"))
    if body:
        parts.append("[성적서 소견]\n" + body)
    elif _dash(r["report_file"]):
        parts.append("[성적서 소견] 아직 추출되지 않음 — 성적서 PDF 는 있으나 본문이 캐시에 없다.\n"
                     "필요하면 Claude 에게 설비·점검일을 주고 요청한다.")

    # 첨부 파일명. 실제 사진은 성적서 PDF 안에 삽입되어 있어 파일명만 알 수 있다.
    at = _dash(r["attached_files"])
    if at:
        names = [x.strip() for x in at.split(",") if x.strip()]
        parts.append("[첨부 %d건]\n" % len(names) + "\n".join("· " + n for n in names))

    title = "[%s] %s %s" % (_dash(r["check_type"]) or "PM",
                            r["machine_nm"], _dash(r["pm_check_type"]))
    return {
        "source_type": "ECMS",
        "source": "eCMS",
        "date": r["check_date"],
        "type": _dash(r["pm_check_type"]),
        "result": _dash(r["check_state"]),
        "title": title.strip(),
        "content": "\n\n".join(parts),
        "images": "[]",
        "_ecms_live": True,
        "_has_text": bool(body),
    }


def _stationary_to_item(r):
    parts = []
    for label, key in (("[문제점]", "issue"), ("[원인]", "cause"),
                       ("[대책]", "countermeasure"), ("[조치결과]", "action_taken")):
        v = _dash(r.get(key))
        if v:
            parts.append("%s\n%s" % (label, v))

    spec = " · ".join(x for x in [
        _dash(r.get("equipment_type")),
        ("재질 %s" % _dash(r.get("material"))) if _dash(r.get("material")) else "",
        ("유체 %s" % _dash(r.get("fluid"))) if _dash(r.get("fluid")) else "",
        ("%s℃" % _dash(r.get("operating_temp_c"))) if _dash(r.get("operating_temp_c")) else "",
        ("%s ㎏/㎠" % _dash(r.get("operating_pressure"))) if _dash(r.get("operating_pressure")) else "",
    ] if x)
    if spec:
        parts.insert(0, spec)
    if _dash(r.get("thickness_loss_percent")):
        parts.insert(0, "두께감소율 %s%%" % _dash(r["thickness_loss_percent"]))

    head = _dash(r.get("phenomenon_code")) or _dash(r.get("inspection_item")) or "검사"
    title = "정치기계 검사이력 — %s" % head
    if _dash(r.get("ncr_no")):
        title += " (%s)" % _dash(r["ncr_no"])

    return {
        "source_type": "ECMS",
        "source": "정치기계이력",
        "date": r.get("inspection_date"),
        "type": _dash(r.get("inspection_item")),
        "result": _dash(r.get("completion_status")),
        "title": title,
        "content": "\n\n".join(parts),
        "images": "[]",
        "_ecms_live": True,
    }


def timeline_items(eq_id, existing=None):
    """설비 상세 타임라인에 얹을 항목들.

    기존 equipment.json 의 ECMS 이력과 (점검일 + 점검항목) 이 겹치면
    새로 만들지 않고 **기존 항목의 빈 판정만 캐시 값으로 채운다.**
    캐시에는 판정(양호/조치필요)·조치결과·검사자가 있는데 정적 이력에는
    비어 있는 경우가 많다. 중복 행을 늘리지 않으면서 내용만 보강하는 것이 목적이다.
    """
    if not available():
        return []

    seen = {}
    for h in (existing or []):
        if h.get("source_type") == "ECMS" or h.get("source") == "ECMS":
            seen.setdefault((h.get("date"), (h.get("type") or "").strip()), []).append(h)

    out = []
    for r in daily_rows(eq_id):
        item = _daily_to_item(r)
        dup = seen.get((item["date"], item["type"]))
        if dup:
            tgt = dup.pop(0)          # 같은 날 같은 항목이 여러 건이면 하나씩 대응
            if not _dash(tgt.get("result")) and item["result"]:
                tgt["result"] = item["result"]
            extra = item["content"]
            if extra and extra not in (tgt.get("content") or ""):
                tgt["content"] = ((tgt.get("content") or "").rstrip()
                                  + "\n\n— eCMS —\n" + extra)
            if item.get("_has_text"):
                tgt["_has_text"] = True
            if not dup:
                seen.pop((item["date"], item["type"]), None)
            continue
        out.append(item)

    out.extend(_stationary_to_item(r) for r in stationary_rows(eq_id))
    return [o for o in out if o.get("date")]


def find_equipment(q, limit=40):
    """설비번호 부분일치 검색. equipment.json 에 없는 설비도 찾기 위한 것이다.

    캐시에는 설비가 14,984종 있는데 equipment.json 에는 파일럿 몇 건뿐이라,
    이 검색이 없으면 대부분의 설비를 화면에서 열 수가 없다."""
    if not available() or not (q or "").strip():
        return []
    like = "%%%s%%" % _key(q)
    try:
        with _conn() as c:
            return [dict(r) for r in c.execute(
                """SELECT trim(machine_nm) AS id,
                          max(plant_nm)    AS plant,
                          count(*)         AS n,
                          max(check_date)  AS last_date,
                          max(is_fixed)    AS is_fixed
                   FROM ecms_inspections
                   WHERE machine_key LIKE ?
                   GROUP BY machine_key
                   ORDER BY (machine_key = ?) DESC, last_date DESC
                   LIMIT ?""", (like, _key(q), limit))]
    except sqlite3.Error:
        return []


def exists(eq_id):
    if not available():
        return False
    try:
        with _conn() as c:
            return c.execute(
                "SELECT 1 FROM ecms_inspections WHERE machine_key=? LIMIT 1",
                (_key(eq_id),)).fetchone() is not None
    except sqlite3.Error:
        return False


def equipment_stub(eq_id):
    """equipment.json 에 없는 설비를 상세화면에 띄우기 위한 최소 설비정보.

    설계제원은 정치기계 검사이력에 재질·유체·운전조건이 있으면 그것으로 채운다.
    없으면 공란으로 둔다 — 지어내지 않는다."""
    rows = daily_rows(eq_id)
    if not rows:
        return None
    st = stationary_rows(eq_id)
    s = st[0] if st else {}
    dd = {
        "design_pressure": "", "oper_pressure": _dash(s.get("operating_pressure")),
        "design_temp": "", "oper_temp": _dash(s.get("operating_temp_c")),
        "material": _dash(s.get("material")), "thickness": "",
        "fluid": _dash(s.get("fluid")), "capacity": _dash(s.get("size_inch")),
        "corr_allow": "",
    }
    return {
        "id": rows[0]["machine_nm"].strip(),
        "name": _dash(s.get("equipment_type")),
        "plant": _dash(rows[0]["plant_nm"]),
        "unit": _dash(s.get("sub_factory")) or _dash(rows[0]["plant_nm"]),
        "tag": rows[0]["machine_nm"].strip(),
        "design_data": dd,
        "history": [], "ncr": [], "reports": [],
        "_from_ecms": True,
    }


def summary(eq_id):
    """설비별 요약 — 화면 상단 안내용."""
    rows = daily_rows(eq_id)
    st = stationary_rows(eq_id)
    by_state = {}
    for r in rows:
        s = _dash(r["check_state"]) or "(공란)"
        by_state[s] = by_state.get(s, 0) + 1
    with_report = sum(1 for r in rows if _dash(r.get("report_file")))
    with_text = sum(1 for r in rows if _dash(r.get("report_text")))
    return {
        "available": available(),
        "daily": len(rows),
        "stationary": len(st),
        "by_state": by_state,
        "with_report": with_report,   # 성적서 PDF 가 있는 건
        "with_text": with_text,       # 그중 소견 원문까지 확보된 건
        "meta": meta(),
    }
