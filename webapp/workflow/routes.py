# -*- coding: utf-8 -*-
"""검사 업무 흐름 화면 · API 라우트.

app.py 에서 register(app) 로 붙인다.
"""
import datetime
import json

from flask import Blueprint, abort, jsonify, render_template, request

from . import analysis, db, service

bp = Blueprint("workflow", __name__)


def _payload():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return {k: v for k, v in request.form.items()}


def _num(v):
    if v in (None, "", "-"):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ══════════════════════════════════════════════════════════════════════
# 화면
# ══════════════════════════════════════════════════════════════════════
@bp.route("/workboard")
def workboard():
    """업무 현황판 — 검사계획 · 알람 · NCR 추적을 한 화면에"""
    return render_template("workboard.html", d=analysis.dashboard())


@bp.route("/plans")
def plans_page():
    return render_template("plans.html",
                           today=service.today().isoformat())


@bp.route("/ncrboard")
def ncrboard():
    return render_template("ncrboard.html",
                           statuses=service.NCR_STATUS)


@bp.route("/analysis")
def analysis_page():
    return render_template("analysis.html")


# ══════════════════════════════════════════════════════════════════════
# 검사계획
# ══════════════════════════════════════════════════════════════════════
@bp.route("/api/plans")
def api_plans():
    return jsonify(service.plans(
        status=request.args.get("status") or None,
        frm=request.args.get("from") or None,
        to=request.args.get("to") or None,
        eq_id=request.args.get("eq_id") or None))


@bp.route("/api/plans", methods=["POST"])
def api_plan_add():
    p = _payload()
    if not p.get("eq_id") or not p.get("plan_date"):
        return jsonify({"error": "설비번호와 계획일은 필수입니다."}), 400
    pid = service.add_plan({
        "eq_id": p.get("eq_id"), "eq_name": p.get("eq_name"),
        "plant": p.get("plant"), "unit": p.get("unit"), "part": p.get("part"),
        "method": p.get("method"), "plan_date": p.get("plan_date"),
        "cycle_months": int(p["cycle_months"]) if p.get("cycle_months") else None,
        "basis": p.get("basis"), "owner": p.get("owner"), "note": p.get("note"),
    })
    return jsonify({"id": pid, "ok": True})


@bp.route("/api/plans/<int:pid>", methods=["PATCH"])
def api_plan_update(pid):
    p = _payload()
    allowed = {k: v for k, v in p.items() if k in
               ("plan_date", "method", "part", "owner", "status", "note",
                "cycle_months", "basis")}
    if not allowed:
        return jsonify({"error": "변경할 항목이 없습니다."}), 400
    service.db.update("plan", pid, allowed)
    return jsonify({"ok": True})


@bp.route("/api/scan", methods=["POST"])
def api_scan():
    """검사시기 도래 · 미조치 NCR 자동 감시"""
    return jsonify(service.scan_all())


# ══════════════════════════════════════════════════════════════════════
# 검사결과
# ══════════════════════════════════════════════════════════════════════
@bp.route("/api/results")
def api_results():
    return jsonify(service.results(eq_id=request.args.get("eq_id") or None))


@bp.route("/api/results/pending")
def api_results_pending():
    """NCR 미발행 상태의 조치필요 · 경향관리 검사결과"""
    return jsonify(service.result_needing_ncr())


@bp.route("/api/results", methods=["POST"])
def api_result_add():
    p = _payload()
    if not p.get("eq_id") or not p.get("insp_date"):
        return jsonify({"error": "설비번호와 검사일은 필수입니다."}), 400
    if p.get("judgement") not in service.JUDGEMENTS:
        return jsonify({"error": "판정은 %s 중 하나여야 합니다."
                                 % " / ".join(service.JUDGEMENTS)}), 400
    out = service.add_result({
        "plan_id": int(p["plan_id"]) if p.get("plan_id") else None,
        "eq_id": p.get("eq_id"), "eq_name": p.get("eq_name"),
        "plant": p.get("plant"), "unit": p.get("unit"),
        "insp_date": p.get("insp_date"), "method": p.get("method"),
        "part": p.get("part"), "finding": p.get("finding"),
        "judgement": p.get("judgement"), "material": p.get("material"),
        "temperature": p.get("temperature"), "pressure": p.get("pressure"),
        "service": p.get("service"),
        "t_now": _num(p.get("t_now")), "t_min": _num(p.get("t_min")),
        "t_nom": _num(p.get("t_nom")), "t_prev": _num(p.get("t_prev")),
        "age": _num(p.get("age")), "years": _num(p.get("years")),
        "inspector": p.get("inspector"), "source": p.get("source") or "수기",
    })
    return jsonify(out | {"ok": True})


# ══════════════════════════════════════════════════════════════════════
# NCR
# ══════════════════════════════════════════════════════════════════════
@bp.route("/api/ncrs")
def api_ncrs():
    return jsonify(service.ncrs(
        status=request.args.get("status") or None,
        eq_id=request.args.get("eq_id") or None,
        open_only=request.args.get("open") == "1"))


@bp.route("/api/ncrs/<int:nid>")
def api_ncr_detail(nid):
    n = service.get_ncr(nid)
    if not n:
        abort(404)
    return jsonify(n)


@bp.route("/api/ncrs/from-result/<int:rid>", methods=["POST"])
def api_ncr_from_result(rid):
    """검사결과에서 NCR 을 자동 발행한다 (초안 문안까지 생성)."""
    r = db.one("SELECT * FROM result WHERE id=?", (rid,))
    if not r:
        abort(404)
    if db.one("SELECT id FROM ncr WHERE result_id=?", (rid,)):
        return jsonify({"error": "이미 이 검사결과로 발행된 NCR 이 있습니다."}), 400

    draft = None
    try:
        import ncr_draft as nd
        draft = nd.build({
            "tag": r["eq_id"], "equipment": r.get("eq_name"),
            "material": r.get("material"), "temperature": r.get("temperature"),
            "pressure": r.get("pressure"), "service": r.get("service"),
            "finding": r.get("finding"), "location": r.get("part"),
            "nde": r.get("method"), "date": r.get("insp_date"),
            "t_now": r.get("t_now"), "t_min": r.get("t_min"),
            "t_nom": r.get("t_nom"), "t_prev": r.get("t_prev"),
            "age": r.get("age"), "years": r.get("years"),
        })
    except Exception as e:
        return jsonify({"error": "초안 생성 실패: %s" % e}), 500

    dm = draft.get("dm") or {}
    keep = dm and "낮음" not in (dm.get("confidence") or "")
    nid = service.issue_ncr({
        "eq_id": r["eq_id"], "eq_name": r.get("eq_name"), "plant": r.get("plant"),
        "result_id": rid, "title": draft["title"],
        "urgency": draft.get("urgency"),
        "dm_id": dm.get("id") if keep else None,
        "dm_name": dm.get("title_ko") if keep else None,
        "codes": ", ".join(c["id"] for c in draft.get("codes", [])[:5]),
        "issue_date": r.get("insp_date"), "owner": r.get("inspector"),
        "sections": draft.get("sections"),
    })
    return jsonify({"id": nid, "ok": True, "draft": draft})


@bp.route("/api/ncrs/<int:nid>/status", methods=["POST"])
def api_ncr_status(nid):
    p = _payload()
    st = p.get("status")
    if st not in service.NCR_STATUS:
        return jsonify({"error": "허용되지 않은 상태입니다."}), 400
    try:
        n = service.set_ncr_status(nid, st, note=p.get("note"),
                                   writer=p.get("writer"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(n or {})


@bp.route("/api/ncrs/<int:nid>/work", methods=["POST"])
def api_work_add(nid):
    p = _payload()
    if not db.one("SELECT id FROM ncr WHERE id=?", (nid,)):
        abort(404)
    wid = service.add_work(nid, {
        "log_date": p.get("log_date") or service.today().isoformat(),
        "team": p.get("team"), "progress": p.get("progress"),
        "next_date": p.get("next_date"), "note": p.get("note"),
        "writer": p.get("writer"),
    })
    return jsonify({"id": wid, "ok": True})


# ══════════════════════════════════════════════════════════════════════
# 알람 · 분석
# ══════════════════════════════════════════════════════════════════════
@bp.route("/api/alarms")
def api_alarms():
    return jsonify(service.open_alarms(request.args.get("kind") or None))


@bp.route("/api/alarms/<int:aid>", methods=["POST"])
def api_alarm_state(aid):
    st = _payload().get("state") or "확인"
    service.set_alarm_state(aid, st)
    return jsonify({"ok": True})


@bp.route("/api/analysis/summary")
def api_analysis_summary():
    return jsonify(analysis.summarize(
        frm=request.args.get("from") or None,
        to=request.args.get("to") or None))


@bp.route("/api/analysis/weak")
def api_analysis_weak():
    return jsonify(analysis.weak_equipment())


@bp.route("/api/dashboard")
def api_dashboard():
    return jsonify(analysis.dashboard())


def register(app):
    db.init()
    app.register_blueprint(bp)
