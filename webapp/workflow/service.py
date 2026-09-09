# -*- coding: utf-8 -*-
"""검사 업무 규칙.

사진1.png 의 TO-BE 7단계를 코드로 옮긴 것이다.

  2) 검사결과를 등록하면 → 검사계획의 실시여부가 자동 반영되고
                          → '조치필요'·'경향관리' 건은 NCR 발행 알람이 자동 생성된다
  3) NCR 초안은 API·ASME Code 기반으로 자동 작성된다 (ncr_draft)
  4) NCR 등록 즉시 공유되고, 미조치 건은 자동 리마인드된다
  5) 생산·정비팀이 작업현황을 입력하면 → 작업 가능시기 도래 시 검사팀에 알람
  6) 조치 결과를 등록하면 → NCR 임시/부분/완료 상태가 전이된다
  7) 설비종류·손상기구별 자동 분류·분석 (analysis.py)
"""
import datetime
import json
import re

from . import db

# 검사결과 판정 → 후속 조치
JUDGEMENTS = ["양호", "경향관리", "조치필요"]
NCR_STATUS = ["발행", "임시조치", "부분조치", "조치완료"]
NCR_OPEN = ("발행", "임시조치", "부분조치")

# 시급도별 조치 기한(일)
DUE_DAYS = {"긴급": 3, "높음": 14, "보통": 60, "낮음": 180}

# 미조치 리마인드 간격(일)
REMIND_DAYS = 14


def today():
    return datetime.date.today()


def _d(s):
    """'2026-08-30' → date. 파싱 실패 시 None"""
    if not s:
        return None
    m = re.search(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", str(s))
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _plus(d, days):
    return (d + datetime.timedelta(days=days)).isoformat()


# ── 알람 ────────────────────────────────────────────────────────────────
def add_alarm(kind, ref_type, ref_id, eq_id, due_date, message):
    """같은 대상에 대기 중인 같은 종류 알람이 있으면 중복 생성하지 않는다."""
    dup = db.one(
        "SELECT id FROM alarm WHERE kind=? AND ref_type=? AND ref_id=? AND state='대기'",
        (kind, ref_type, ref_id))
    if dup:
        return dup["id"]
    return db.insert("alarm", {
        "kind": kind, "ref_type": ref_type, "ref_id": ref_id, "eq_id": eq_id,
        "due_date": due_date, "message": message})


def set_alarm_state(alarm_id, state):
    return db.update("alarm", alarm_id, {"state": state})


def open_alarms(kind=None):
    sql = "SELECT * FROM alarm WHERE state='대기'"
    args = ()
    if kind:
        sql += " AND kind=?"
        args = (kind,)
    return db.query(sql + " ORDER BY due_date IS NULL, due_date, id DESC", args)


# ── 1) 검사계획 ─────────────────────────────────────────────────────────
def add_plan(data):
    data = dict(data)
    data.setdefault("status", "계획")
    return db.insert("plan", data)


def plans(status=None, frm=None, to=None, eq_id=None):
    sql = "SELECT * FROM plan WHERE 1=1"
    args = []
    if status:
        sql += " AND status=?"
        args.append(status)
    if frm:
        sql += " AND plan_date>=?"
        args.append(frm)
    if to:
        sql += " AND plan_date<=?"
        args.append(to)
    if eq_id:
        sql += " AND eq_id=?"
        args.append(eq_id)
    return db.query(sql + " ORDER BY plan_date, id", tuple(args))


def scan_due_plans(within_days=14):
    """검사시기 도래 계획을 찾아 알람을 만든다 (사진1 2·8단계)."""
    limit = _plus(today(), within_days)
    rows = db.query(
        "SELECT * FROM plan WHERE status='계획' AND plan_date<=? ORDER BY plan_date",
        (limit,))
    made = 0
    for p in rows:
        d = _d(p["plan_date"])
        overdue = d and d < today()
        msg = "%s %s 검사 %s (계획일 %s, %s)" % (
            p["eq_id"], p.get("part") or "", "기한 경과" if overdue else "도래",
            p["plan_date"], p.get("method") or "")
        if add_alarm("검사도래", "plan", p["id"], p["eq_id"], p["plan_date"], msg):
            made += 1
    return {"scanned": len(rows), "alarms": made}


# ── 2) 검사결과 등록 → 계획 자동 반영 + NCR 발행 알람 ───────────────────
def add_result(data):
    """검사결과를 등록하고 후속 자동 처리를 수행한다."""
    data = dict(data)
    plan_id = data.get("plan_id")
    rid = db.insert("result", data)

    out = {"result_id": rid, "plan_updated": False, "alarm": None}

    # (2) 계획에 실시여부 자동 반영
    if plan_id:
        db.update("plan", plan_id,
                  {"status": "실시", "done_date": data.get("insp_date"),
                   "result_id": rid})
        out["plan_updated"] = True
        # 해당 계획의 '검사도래' 알람은 자동 해제
        for a in db.query(
                "SELECT id FROM alarm WHERE kind='검사도래' AND ref_type='plan' "
                "AND ref_id=? AND state='대기'", (plan_id,)):
            set_alarm_state(a["id"], "해제")

        # 주기가 있으면 다음 회차 계획을 자동 생성
        p = db.one("SELECT * FROM plan WHERE id=?", (plan_id,))
        if p and p.get("cycle_months"):
            base = _d(data.get("insp_date")) or today()
            nxt = base + datetime.timedelta(days=int(p["cycle_months"]) * 30)
            add_plan({k: p[k] for k in
                      ("eq_id", "eq_name", "plant", "unit", "part", "method",
                       "cycle_months", "basis", "owner")}
                     | {"plan_date": nxt.isoformat(),
                        "note": "이전 검사(%s) 기준 자동 생성" % data.get("insp_date")})
            out["next_plan"] = nxt.isoformat()

    # (2) 조치필요·경향관리 → NCR 발행 알람
    j = (data.get("judgement") or "").strip()
    if j in ("조치필요", "경향관리"):
        due = _plus(today(), 3 if j == "조치필요" else 14)
        msg = "%s %s — 판정 '%s', NCR 발행 검토 필요" % (
            data.get("eq_id"), data.get("part") or "", j)
        aid = add_alarm("NCR발행필요", "result", rid, data.get("eq_id"), due, msg)
        out["alarm"] = aid
    return out


def results(eq_id=None, limit=200):
    sql = "SELECT * FROM result WHERE 1=1"
    args = []
    if eq_id:
        sql += " AND eq_id=?"
        args.append(eq_id)
    return db.query(sql + " ORDER BY insp_date DESC, id DESC LIMIT ?",
                    tuple(args) + (limit,))


def result_needing_ncr():
    """NCR 이 아직 발행되지 않은 조치필요·경향관리 검사결과"""
    return db.query(
        "SELECT r.* FROM result r "
        "LEFT JOIN ncr n ON n.result_id = r.id "
        "WHERE r.judgement IN ('조치필요','경향관리') AND n.id IS NULL "
        "ORDER BY r.insp_date DESC")


# ── 3) NCR 발행 ─────────────────────────────────────────────────────────
def next_ncr_no(dept="설비검사팀"):
    y = today().strftime("%y")
    n = db.one("SELECT COUNT(*) c FROM ncr WHERE ncr_no LIKE ?", ("NCR-%s-%%" % y,))
    return "NCR-%s-%03d" % (y, (n["c"] if n else 0) + 1)


def issue_ncr(data):
    """NCR 을 발행한다. 시급도에 따라 조치 기한이 자동 설정된다."""
    data = dict(data)
    data.setdefault("ncr_no", next_ncr_no())
    data.setdefault("issue_date", today().isoformat())
    data.setdefault("status", "발행")
    if not data.get("due_date"):
        data["due_date"] = _plus(_d(data["issue_date"]) or today(),
                                 DUE_DAYS.get(data.get("urgency") or "", 60))
    if isinstance(data.get("sections"), dict):
        data["sections"] = json.dumps(data["sections"], ensure_ascii=False)
    nid = db.insert("ncr", data)

    # 검사결과에 걸려 있던 'NCR발행필요' 알람 해제
    if data.get("result_id"):
        for a in db.query(
                "SELECT id FROM alarm WHERE kind='NCR발행필요' AND ref_type='result' "
                "AND ref_id=? AND state='대기'", (data["result_id"],)):
            set_alarm_state(a["id"], "해제")
    return nid


def ncrs(status=None, eq_id=None, open_only=False, limit=500):
    sql = "SELECT * FROM ncr WHERE 1=1"
    args = []
    if status:
        sql += " AND status=?"
        args.append(status)
    if open_only:
        sql += " AND status IN ('발행','임시조치','부분조치')"
    if eq_id:
        sql += " AND eq_id=?"
        args.append(eq_id)
    return db.query(sql + " ORDER BY issue_date DESC, id DESC LIMIT ?",
                    tuple(args) + (limit,))


def get_ncr(ncr_id):
    n = db.one("SELECT * FROM ncr WHERE id=?", (ncr_id,))
    if n and n.get("sections"):
        try:
            n["sections"] = json.loads(n["sections"])
        except (ValueError, TypeError):
            pass
    if n:
        n["works"] = db.query(
            "SELECT * FROM work WHERE ncr_id=? ORDER BY log_date DESC, id DESC",
            (ncr_id,))
    return n


def set_ncr_status(ncr_id, status, note=None, writer=None):
    """(6) NCR 임시조치 / 부분조치 / 조치완료 상태 전이"""
    if status not in NCR_STATUS:
        raise ValueError("허용되지 않은 상태: %s" % status)
    data = {"status": status}
    if status == "조치완료":
        data["closed_date"] = today().isoformat()
        for a in db.query(
                "SELECT id FROM alarm WHERE ref_type='ncr' AND ref_id=? AND state='대기'",
                (ncr_id,)):
            set_alarm_state(a["id"], "해제")
    db.update("ncr", ncr_id, data)
    if note:
        add_work(ncr_id, {"log_date": today().isoformat(), "team": "검사",
                          "progress": "완료" if status == "조치완료" else "진행중",
                          "note": note, "writer": writer})
    return get_ncr(ncr_id)


# ── 5) 작업현황 ─────────────────────────────────────────────────────────
def add_work(ncr_id, data):
    data = dict(data)
    data["ncr_id"] = ncr_id
    data.setdefault("log_date", today().isoformat())
    wid = db.insert("work", data)

    # 작업 가능시기가 입력되면 검사팀에 알람 (사진1 5단계)
    nd = _d(data.get("next_date"))
    if nd:
        n = db.one("SELECT eq_id FROM ncr WHERE id=?", (ncr_id,))
        add_alarm("작업가능", "ncr", ncr_id, (n or {}).get("eq_id"),
                  nd.isoformat(),
                  "%s 작업 가능 시기 %s — 입회검사 준비" % (
                      (n or {}).get("eq_id", ""), nd.isoformat()))
    return wid


# ── 4) 미조치 리마인드 ──────────────────────────────────────────────────
def scan_overdue_ncr():
    """기한이 지났거나 오래 방치된 미조치 NCR 에 리마인드 알람을 만든다."""
    rows = db.query(
        "SELECT * FROM ncr WHERE status IN ('발행','임시조치','부분조치')")
    made, overdue = 0, 0
    for n in rows:
        due = _d(n.get("due_date"))
        last = db.one(
            "SELECT MAX(log_date) d FROM work WHERE ncr_id=?", (n["id"],))
        last_d = _d((last or {}).get("d")) or _d(n.get("issue_date"))
        stale = last_d and (today() - last_d).days >= REMIND_DAYS
        is_over = due and due < today()
        if is_over:
            overdue += 1
        if is_over or stale:
            msg = "%s %s — %s (상태 %s, 기한 %s)" % (
                n.get("ncr_no") or "", n["eq_id"],
                "조치 기한 경과" if is_over else "%d일 이상 진척 없음" % REMIND_DAYS,
                n["status"], n.get("due_date") or "-")
            if add_alarm("미조치리마인드", "ncr", n["id"], n["eq_id"],
                         n.get("due_date"), msg):
                made += 1
    return {"open": len(rows), "overdue": overdue, "alarms": made}


def scan_all():
    """모든 자동 감시를 한 번에 수행한다."""
    return {"검사도래": scan_due_plans(), "미조치": scan_overdue_ncr()}
