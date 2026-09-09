# -*- coding: utf-8 -*-
"""초기 데이터 적재.

equipment.json 의 실제 설비·검사이력·NCR 기록을 업무 흐름 DB 로 옮긴다.
빈 화면으로 시작하지 않도록 하고, 기존 이력이 새 시스템에서 어떻게 보이는지
바로 확인할 수 있게 하는 것이 목적이다.

  python -m workflow.seed          (webapp 디렉터리에서)
"""
import datetime
import json
import re
from pathlib import Path

from . import db, service

DATA = Path(__file__).resolve().parent.parent / "data" / "equipment.json"

# 설비 종류 → 기본 검사주기(개월) 및 근거
DEFAULT_CYCLE = [
    (r"tower|탑|column|칼럼", 60, "API 510 §6 — 잔여수명 1/2 또는 10년 중 짧은 쪽"),
    (r"exchanger|열교환기|cooler", 48, "API 510 §6"),
    (r"drum|vessel|용기", 60, "API 510 §6"),
    (r"tank|탱크", 120, "API 653 §6 — 내부 개방검사"),
    (r"heater|가열로|boiler|보일러", 24, "API RP 573 — 튜브 검사"),
    (r"pip|배관|line", 60, "API 570 §6 — 배관 등급별"),
]


def _cycle_for(name):
    low = (name or "").lower()
    for pat, months, basis in DEFAULT_CYCLE:
        if re.search(pat, low):
            return months, basis
    return 60, "API 510 §6"


def _date_or(s, default):
    m = re.search(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", str(s or ""))
    if m:
        return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"(\d{2})(\d{2})(\d{2})", str(s or ""))
    if m:                                   # 210119 형태
        y = int(m.group(1))
        return "20%02d-%02d-%02d" % (y, int(m.group(2)), int(m.group(3)))
    return default


_JUDGE_PAT = [
    (r"관통|누출|누설|파열|leak|균열|crack", "조치필요"),
    (r"부식|손상|감육|마모|탈락|박리", "조치필요"),
    (r"경향|추적|모니터|관찰", "경향관리"),
]


def _judge(text):
    t = str(text or "")
    for pat, j in _JUDGE_PAT:
        if re.search(pat, t, re.I):
            return j
    return "양호"


def run(reset=False, verbose=True):
    db.init()
    if reset:
        for t in ("alarm", "work", "ncr", "result", "plan"):
            db.execute("DELETE FROM %s" % t)

    if db.counts()["plan"] > 0 and not reset:
        if verbose:
            print("이미 데이터가 있습니다. 다시 넣으려면 reset=True.")
        return db.counts()

    if not DATA.exists():
        if verbose:
            print("equipment.json 이 없습니다:", DATA)
        return db.counts()

    eqs = json.loads(DATA.read_text(encoding="utf-8"))["equipments"]
    today = service.today()
    made = {"plan": 0, "result": 0, "ncr": 0, "work": 0}

    # NCR 초안 생성기는 있으면 쓰고, 없으면 건너뛴다
    try:
        import ncr_draft as nd
        import dm_screener as dm
        kb = dm.load_kb()
    except Exception:
        nd, kb = None, None

    for eq in eqs:
        eq_id = eq.get("id") or eq.get("tag") or "-"
        eq_name = eq.get("name") or ""
        plant = eq.get("plant") or ""
        unit = eq.get("unit") or ""
        dd = eq.get("design_data") or {}
        material = dd.get("material") or ""
        temp = dd.get("oper_temp") or dd.get("design_temp") or ""
        press = dd.get("oper_pressure") or dd.get("design_pressure") or ""
        fluid = dd.get("fluid") or ""
        cycle, basis = _cycle_for(eq_name + " " + eq_id)

        # ── 과거 검사이력 → 검사결과 + 실시완료 계획 ────────────────
        last_date = None
        for h in (eq.get("history") or [])[:40]:
            d = _date_or(h.get("date"), None)
            if not d:
                continue
            last_date = max(last_date or d, d)
            content = (h.get("title") or "") + " " + (h.get("content") or "")
            content = re.sub(r"\s+", " ", content).strip()[:600]
            pid = service.add_plan({
                "eq_id": eq_id, "eq_name": eq_name, "plant": plant, "unit": unit,
                "part": "", "method": h.get("type") or "육안",
                "plan_date": d, "cycle_months": cycle, "basis": basis,
                "owner": "곽승현", "status": "계획",
                "note": "기존 이력 이관 (%s)" % (h.get("source") or ""),
            })
            made["plan"] += 1
            service.add_result({
                "plan_id": pid, "eq_id": eq_id, "eq_name": eq_name,
                "plant": plant, "unit": unit, "insp_date": d,
                "method": h.get("type") or "육안", "part": "",
                "finding": content, "judgement": _judge(content),
                "material": material, "temperature": temp, "pressure": press,
                "service": fluid, "inspector": "곽승현",
                "source": h.get("source") or "이관",
            })
            made["result"] += 1

        # ── 과거 NCR → NCR 레코드 ──────────────────────────────────
        for n in (eq.get("ncr") or []):
            d = _date_or(n.get("date") or n.get("file"), today.isoformat())
            status = {"조치완료": "조치완료", "임시조치": "임시조치"}.get(
                n.get("status") or "", "발행")
            problem = re.sub(r"\s+", " ", str(n.get("problem") or "")).strip()
            title = re.sub(r"\s+", " ", str(n.get("title") or "")).strip()[:120]

            dm_id = dm_name = None
            urgency = None
            sections = None
            if nd is not None and problem:
                try:
                    draft = nd.build({
                        "tag": eq_id, "equipment": eq_name, "material": material,
                        "temperature": temp, "pressure": press, "service": fluid,
                        "finding": problem[:900], "date": d,
                    }, kb=kb)
                    # 신뢰도가 낮은 판정은 저장하지 않는다.
                    # 근거가 부족한 추정을 이력에 남기면 이후 분석 전체가 오염된다.
                    d_ = draft.get("dm") or {}
                    if d_ and "낮음" not in (d_.get("confidence") or ""):
                        dm_id = d_["id"]
                        dm_name = d_["title_ko"]
                    urgency = draft.get("urgency")
                    sections = draft.get("sections")
                except Exception:
                    pass

            nid = service.issue_ncr({
                "eq_id": eq_id, "eq_name": eq_name, "plant": plant,
                "title": title or ("%s 손상 문제점" % eq_id),
                "status": status, "urgency": urgency,
                "dm_id": dm_id, "dm_name": dm_name,
                "issue_date": d, "owner": "곽승현",
                "sections": sections,
            })
            made["ncr"] += 1
            if status == "조치완료":
                db.update("ncr", nid, {"closed_date": d})
            else:
                service.add_work(nid, {
                    "log_date": d, "team": "검사", "progress": "진행중",
                    "note": "기존 이력 이관 — 조치 진행 상태 확인 필요",
                    "writer": "곽승현"})
                made["work"] += 1

        # ── 다가오는 검사계획 (주기 기반) ───────────────────────────
        base = _date_or(last_date, today.isoformat())
        y, m, dd_ = (int(x) for x in base.split("-"))
        nxt = datetime.date(y, m, dd_) + datetime.timedelta(days=cycle * 30)
        if nxt < today:
            nxt = today + datetime.timedelta(days=20)
        service.add_plan({
            "eq_id": eq_id, "eq_name": eq_name, "plant": plant, "unit": unit,
            "part": "동체 · 노즐", "method": "육안, UT 두께측정",
            "plan_date": nxt.isoformat(), "cycle_months": cycle, "basis": basis,
            "owner": "곽승현", "note": "최근 검사(%s) + 주기 %d개월" % (base, cycle),
        })
        made["plan"] += 1

    service.scan_all()
    if verbose:
        print("적재 완료:", made)
        print("현재 건수:", db.counts())
        print("대기 알람:", len(service.open_alarms()))
    return db.counts()


if __name__ == "__main__":
    import sys
    run(reset="--reset" in sys.argv)
