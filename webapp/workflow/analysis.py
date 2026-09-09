# -*- coding: utf-8 -*-
"""NCR 분석 — 사진1.png 7단계.

AS-IS : 월간·연간 NCR 을 엑셀로 내려 Pivot 을 돌려 가공. 시간이 많이 든다.
TO-BE : 설비종류·Trouble 원인을 Category 로 자동 분류·분석하고,
        취약 설비의 검사주기 조정 의견을 자동 제시한다.

분류 축
  · 설비종류   — taxonomy.EQUIPMENT
  · 손상기구   — API 571 66종 (dm_screener 판정 결과를 NCR 에 저장해 둔 것)
  · 손상 대분류 — 기계/감육/고온부식/환경균열/정유공정
  · 공장 · 시급도 · 조치 상태
"""
import collections
import datetime
import json

from . import db, service

try:
    import taxonomy as tx
except ImportError:                      # 지식베이스 경로가 안 잡힌 경우
    tx = None

# 손상기구 id 앞자리 → 대분류
CATEGORY_OF = [
    ("4.2", "기계·야금학적 손상"),
    ("4.3", "전면/국부 감육"),
    ("4.4", "고온 부식"),
    ("4.5", "환경 조장 균열"),
    ("5.1.1", "정유공정 감육"),
    ("5.1.2", "정유공정 환경균열"),
    ("5.1.3", "정유공정 기타"),
]

# 반복 고장 판정 기준
REPEAT_MIN = 2          # 같은 설비 + 같은 손상기구가 이 횟수 이상이면 반복
CHRONIC_MIN = 3         # 같은 설비에서 NCR 이 이 건수 이상이면 만성설비


def dm_category(dm_id):
    for pre, name in sorted(CATEGORY_OF, key=lambda x: -len(x[0])):
        if (dm_id or "").startswith(pre):
            return name
    return "미분류"


def _rows():
    return db.query("SELECT * FROM ncr")


def summarize(frm=None, to=None):
    """NCR 전체를 축별로 집계한다."""
    sql = "SELECT * FROM ncr WHERE 1=1"
    args = []
    if frm:
        sql += " AND issue_date>=?"
        args.append(frm)
    if to:
        sql += " AND issue_date<=?"
        args.append(to)
    rows = db.query(sql, tuple(args))

    by_dm = collections.Counter()
    by_cat = collections.Counter()
    by_eq = collections.Counter()
    by_plant = collections.Counter()
    by_status = collections.Counter()
    by_urgency = collections.Counter()
    by_month = collections.Counter()

    for n in rows:
        by_dm[(n.get("dm_id") or "-", n.get("dm_name") or "미판정")] += 1
        by_cat[dm_category(n.get("dm_id"))] += 1
        by_eq[n.get("eq_id") or "-"] += 1
        by_plant[n.get("plant") or "-"] += 1
        by_status[n.get("status") or "-"] += 1
        by_urgency[n.get("urgency") or "-"] += 1
        d = (n.get("issue_date") or "")[:7]
        if d:
            by_month[d] += 1

    def pack(counter, key_names=("name", "count")):
        return [dict(zip(key_names, (k, v))) for k, v in counter.most_common()]

    return {
        "total": len(rows),
        "open": sum(v for k, v in by_status.items() if k in service.NCR_OPEN),
        "closed": by_status.get("조치완료", 0),
        "by_mechanism": [{"id": k[0], "name": k[1], "count": v}
                         for k, v in by_dm.most_common()],
        "by_category": pack(by_cat),
        "by_equipment": pack(by_eq, ("eq_id", "count")),
        "by_plant": pack(by_plant),
        "by_status": pack(by_status),
        "by_urgency": pack(by_urgency),
        "by_month": sorted([{"month": k, "count": v} for k, v in by_month.items()],
                           key=lambda x: x["month"]),
    }


def repeat_failures():
    """반복 고장 · 만성 설비를 찾아낸다.

    AS-IS 에서는 주간특기사항 엑셀로 Pivot 을 돌려 사람이 판단하던 작업이다.
    """
    rows = _rows()
    per_eq = collections.defaultdict(list)
    for n in rows:
        per_eq[n.get("eq_id") or "-"].append(n)

    out = []
    for eq, items in per_eq.items():
        dm_count = collections.Counter(
            (i.get("dm_id") or "-", i.get("dm_name") or "미판정") for i in items)
        top_dm, top_n = (dm_count.most_common(1) or [((None, None), 0)])[0]
        dates = sorted(d for d in (i.get("issue_date") for i in items) if d)
        flags = []
        if top_n >= REPEAT_MIN:
            flags.append("반복고장")
        if len(items) >= CHRONIC_MIN:
            flags.append("만성설비")
        open_n = sum(1 for i in items if i.get("status") in service.NCR_OPEN)
        if open_n >= 2:
            flags.append("미조치누적")
        if not flags:
            continue
        out.append({
            "eq_id": eq,
            "eq_name": items[0].get("eq_name") or "",
            "plant": items[0].get("plant") or "",
            "ncr_count": len(items),
            "open_count": open_n,
            "top_dm_id": top_dm[0], "top_dm_name": top_dm[1],
            "top_dm_count": top_n,
            "first": dates[0] if dates else "",
            "last": dates[-1] if dates else "",
            "flags": flags,
        })
    out.sort(key=lambda r: (-r["ncr_count"], -r["top_dm_count"]))
    return out


def _interval_opinion(rec):
    """취약 설비의 검사주기 조정 의견을 만든다."""
    eq = rec["eq_id"]
    plans = db.query(
        "SELECT * FROM plan WHERE eq_id=? ORDER BY plan_date DESC LIMIT 1", (eq,))
    cur = plans[0].get("cycle_months") if plans else None

    # 반복 정도에 따라 단축 폭 결정
    if rec["ncr_count"] >= 5 or rec["open_count"] >= 3:
        factor, why = 0.5, "NCR 5건 이상 또는 미조치 3건 이상 — 절반으로 단축"
    elif rec["ncr_count"] >= 3:
        factor, why = 0.67, "NCR 3건 이상 — 1/3 단축"
    else:
        factor, why = 0.75, "동일 손상기구 반복 — 1/4 단축"

    sug = int(cur * factor) if cur else None
    lines = []
    if cur and sug:
        lines.append("현재 검사주기 %d개월 → **%d개월** 권고 (%s)" % (cur, sug, why))
    else:
        lines.append("검사주기가 등록되어 있지 않음 — 주기 설정 필요 (%s)" % why)

    if rec["top_dm_id"] and rec["top_dm_id"] != "-" and rec["top_dm_count"] >= REPEAT_MIN:
        lines.append("반복 손상기구 %s(%s) %d회 — 해당 기구에 맞는 검사기법을 "
                     "고정 항목으로 편성" % (rec["top_dm_name"], rec["top_dm_id"],
                                          rec["top_dm_count"]))
    if rec["open_count"] >= 2:
        lines.append("미조치 NCR %d건 누적 — 조치 완료 전까지 감시 주기 단축" % rec["open_count"])
    return {"current_months": cur, "suggest_months": sug, "reasons": lines}


def weak_equipment():
    """취약 설비 목록 + 검사주기 조정 의견 (사진1 7단계 TO-BE)"""
    out = []
    for rec in repeat_failures():
        rec = dict(rec)
        rec["opinion"] = _interval_opinion(rec)
        out.append(rec)
    return out


def dashboard(weeks=1):
    """대시보드용 집계 — 금주·금월 검사계획, 작업현황, Trouble 유형"""
    t = service.today()
    week_end = t + datetime.timedelta(days=7 * weeks)
    month_end = (t.replace(day=1) + datetime.timedelta(days=32)).replace(day=1) \
        - datetime.timedelta(days=1)

    this_week = service.plans(status="계획", frm=t.isoformat(),
                              to=week_end.isoformat())
    this_month = service.plans(status="계획", frm=t.replace(day=1).isoformat(),
                               to=month_end.isoformat())
    overdue = db.query(
        "SELECT * FROM plan WHERE status='계획' AND plan_date<? ORDER BY plan_date",
        (t.isoformat(),))

    open_ncr = service.ncrs(open_only=True)
    urgent = [n for n in open_ncr if n.get("urgency") == "긴급"]
    overdue_ncr = [n for n in open_ncr
                   if (n.get("due_date") or "9999") < t.isoformat()]

    recent_work = db.query(
        "SELECT w.*, n.eq_id, n.ncr_no, n.title FROM work w "
        "JOIN ncr n ON n.id=w.ncr_id ORDER BY w.log_date DESC, w.id DESC LIMIT 15")

    s = summarize()
    return {
        "today": t.isoformat(),
        "plan_week": this_week,
        "plan_month_count": len(this_month),
        "plan_overdue": overdue,
        "ncr_open": len(open_ncr),
        "ncr_urgent": len(urgent),
        "ncr_overdue": len(overdue_ncr),
        "ncr_total": s["total"],
        "ncr_closed": s["closed"],
        "alarms": service.open_alarms(),
        "recent_work": recent_work,
        "by_category": s["by_category"],
        "by_mechanism": s["by_mechanism"][:8],
        "by_plant": s["by_plant"],
        "by_month": s["by_month"],
        "weak": weak_equipment()[:5],
    }
