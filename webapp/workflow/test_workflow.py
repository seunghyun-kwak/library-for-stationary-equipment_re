# -*- coding: utf-8 -*-
r"""검사 업무 흐름 회귀 테스트.

실행 (webapp 디렉터리에서):
    set PYTHONPATH=..\API571_KB\src
    python -m workflow.test_workflow

임시 DB 를 쓰므로 운영 데이터에 영향을 주지 않는다.
"""
import datetime
import os
import sys
import tempfile
from pathlib import Path

from . import db

# 운영 DB 를 건드리지 않도록 임시 파일로 바꿔치기
_TMP = Path(tempfile.gettempdir()) / ("wf_test_%d.db" % os.getpid())
db.DB_PATH = _TMP

from . import analysis, service   # noqa: E402  (DB_PATH 교체 후 import)

PASS = FAIL = 0


def ok(cond, label, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  %s" % label)
    else:
        FAIL += 1
        print("  FAIL  %s   %s" % (label, detail))


def setup():
    if _TMP.exists():
        _TMP.unlink()
    db.init()


def teardown():
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(_TMP) + suffix)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass


def d(days=0):
    return (service.today() + datetime.timedelta(days=days)).isoformat()


# ── 1) 검사계획 → 결과 등록 → 자동 반영 ─────────────────────────────────
def test_plan_result_flow():
    pid = service.add_plan({
        "eq_id": "T-100", "eq_name": "TEST TOWER", "plant": "동력팀",
        "part": "동체", "method": "UT", "plan_date": d(-1),
        "cycle_months": 12, "owner": "곽승현"})
    ok(pid > 0, "검사계획 등록")

    scan = service.scan_due_plans()
    ok(scan["alarms"] >= 1, "계획일 경과 → 검사도래 알람 생성", str(scan))
    ok(any(a["kind"] == "검사도래" for a in service.open_alarms()),
       "검사도래 알람 조회")

    out = service.add_result({
        "plan_id": pid, "eq_id": "T-100", "insp_date": d(0),
        "method": "UT", "part": "동체", "finding": "전면 감육 확인",
        "judgement": "조치필요", "material": "탄소강", "inspector": "곽승현"})
    ok(out["plan_updated"], "검사결과 등록 → 계획 실시완료 자동 반영")

    p = db.one("SELECT * FROM plan WHERE id=?", (pid,))
    ok(p["status"] == "실시", "계획 상태 '실시'", p["status"])
    ok(p["result_id"] == out["result_id"], "계획에 결과 연결")

    ok(out.get("next_plan"), "주기 기반 다음 회차 계획 자동 생성",
       str(out.get("next_plan")))
    ok(out["alarm"], "조치필요 → NCR 발행 알람 생성")

    kinds = [a["kind"] for a in service.open_alarms()]
    ok("검사도래" not in kinds, "실시 완료된 계획의 검사도래 알람 자동 해제", str(kinds))


def test_judgement_gate():
    """'양호' 로 등록하면 NCR 알람이 생기지 않아야 한다"""
    pid = service.add_plan({"eq_id": "T-200", "plan_date": d(3), "method": "VT"})
    out = service.add_result({
        "plan_id": pid, "eq_id": "T-200", "insp_date": d(0),
        "judgement": "양호", "finding": "이상 없음"})
    ok(out["alarm"] is None, "판정 '양호' → NCR 알람 없음")
    ok(len(service.result_needing_ncr()) >= 1, "발행 대기 목록은 조치필요만 포함")
    eqs = {r["eq_id"] for r in service.result_needing_ncr()}
    ok("T-200" not in eqs, "'양호' 건은 발행 대기에서 제외", str(eqs))


# ── 2) NCR 발행 → 상태 전이 → 작업현황 ──────────────────────────────────
def test_ncr_lifecycle():
    r = service.results(eq_id="T-100")[0]
    nid = service.issue_ncr({
        "eq_id": "T-100", "eq_name": "TEST TOWER", "plant": "동력팀",
        "result_id": r["id"], "title": "T-100 동체 감육 문제점",
        "urgency": "높음", "dm_id": "4.4.2", "dm_name": "황화 부식",
        "issue_date": d(0), "owner": "곽승현",
        "sections": {"문제점": "감육 확인", "원인": "황화 부식 추정",
                     "대책": "FFS 평가", "조치결과": "( 기입 )"}})
    ok(nid > 0, "NCR 발행")

    n = service.get_ncr(nid)
    ok(n["ncr_no"].startswith("NCR-"), "NCR 번호 자동 채번", n["ncr_no"])
    ok(n["due_date"] == d(service.DUE_DAYS["높음"]),
       "시급도 '높음' → 조치기한 14일", n["due_date"])
    ok(isinstance(n["sections"], dict), "문안 JSON 복원")

    kinds = [a["kind"] for a in service.open_alarms()]
    ok("NCR발행필요" not in kinds, "NCR 발행 시 발행필요 알람 자동 해제", str(kinds))

    service.add_work(nid, {"log_date": d(0), "team": "정비", "progress": "진행중",
                           "next_date": d(5), "note": "스풀 제작 중", "writer": "정비팀"})
    ok(any(a["kind"] == "작업가능" for a in service.open_alarms()),
       "작업 가능시기 입력 → 검사팀 알람 생성")

    service.set_ncr_status(nid, "임시조치", note="클램프 시공")
    ok(service.get_ncr(nid)["status"] == "임시조치", "상태 전이 → 임시조치")

    service.set_ncr_status(nid, "조치완료", note="삽입판 교체 완료")
    n2 = service.get_ncr(nid)
    ok(n2["status"] == "조치완료", "상태 전이 → 조치완료")
    ok(n2["closed_date"] == d(0), "조치완료일 자동 기록")
    ok(not any(a["ref_type"] == "ncr" and a["ref_id"] == nid
               for a in service.open_alarms()),
       "조치완료 시 해당 NCR 알람 전부 해제")
    ok(len(n2["works"]) >= 3, "작업 이력 누적", str(len(n2["works"])))

    try:
        service.set_ncr_status(nid, "없는상태")
        ok(False, "허용되지 않은 상태 차단")
    except ValueError:
        ok(True, "허용되지 않은 상태 차단")


def test_overdue_remind():
    nid = service.issue_ncr({
        "eq_id": "T-300", "title": "기한 경과 시험", "urgency": "긴급",
        "issue_date": d(-40), "due_date": d(-30)})
    res = service.scan_overdue_ncr()
    ok(res["overdue"] >= 1, "조치기한 경과 NCR 탐지", str(res))
    ok(any(a["kind"] == "미조치리마인드" and a["ref_id"] == nid
           for a in service.open_alarms()), "미조치 리마인드 알람 생성")

    before = len(service.open_alarms("미조치리마인드"))
    service.scan_overdue_ncr()
    ok(len(service.open_alarms("미조치리마인드")) == before,
       "재점검해도 알람이 중복 생성되지 않음")


# ── 3) 분석 ─────────────────────────────────────────────────────────────
def test_analysis():
    for i in range(3):
        service.issue_ncr({
            "eq_id": "T-900", "eq_name": "반복설비", "plant": "동력팀",
            "title": "반복 손상 %d" % i, "urgency": "보통",
            "dm_id": "4.3.3", "dm_name": "보온재 하부 부식 (CUI)",
            "issue_date": d(-100 + i * 10)})
    service.add_plan({"eq_id": "T-900", "plan_date": d(30), "cycle_months": 60})

    s = analysis.summarize()
    ok(s["total"] >= 5, "NCR 집계", str(s["total"]))
    cats = {c["name"] for c in s["by_category"]}
    ok("전면/국부 감육" in cats, "손상 대분류 자동 분류", str(cats))
    ok(analysis.dm_category("5.1.2.3") == "정유공정 환경균열", "정유공정 분류")
    ok(analysis.dm_category(None) == "미분류", "미판정은 미분류")

    weak = analysis.weak_equipment()
    t900 = next((w for w in weak if w["eq_id"] == "T-900"), None)
    ok(t900 is not None, "취약설비 도출")
    ok("반복고장" in t900["flags"] and "만성설비" in t900["flags"],
       "반복고장 · 만성설비 판정", str(t900["flags"]))
    ok(t900["opinion"]["current_months"] == 60, "현재 주기 인식")
    # NCR 3건이 모두 미조치 → '미조치 3건 이상' 규칙이 적용되어 절반으로 단축
    ok(t900["opinion"]["suggest_months"] == 30,
       "미조치 누적 → 주기 절반 단축 (60 → 30개월)",
       str(t900["opinion"]["suggest_months"]))
    ok(any("절반" in r for r in t900["opinion"]["reasons"]),
       "단축 사유가 함께 제시됨")

    # 조치가 완료되면 완화된 규칙(1/3 단축)이 적용되는지
    for n in service.ncrs(eq_id="T-900"):
        service.set_ncr_status(n["id"], "조치완료")
    t900b = next(w for w in analysis.weak_equipment() if w["eq_id"] == "T-900")
    ok(t900b["opinion"]["suggest_months"] == 40,
       "조치완료 후 → 1/3 단축 (60 → 40개월)",
       str(t900b["opinion"]["suggest_months"]))

    # 미판정 설비에는 '반복 손상기구' 문구가 붙지 않아야 한다
    service.issue_ncr({"eq_id": "T-901", "title": "a", "issue_date": d(-5)})
    service.issue_ncr({"eq_id": "T-901", "title": "b", "issue_date": d(-4)})
    service.issue_ncr({"eq_id": "T-901", "title": "c", "issue_date": d(-3)})
    w901 = next((w for w in analysis.weak_equipment() if w["eq_id"] == "T-901"), None)
    ok(w901 and not any("반복 손상기구" in r for r in w901["opinion"]["reasons"]),
       "미판정 설비에 손상기구 문구 미표시")

    dash = analysis.dashboard()
    ok(dash["ncr_total"] >= 5 and "plan_week" in dash, "대시보드 집계")


def main():
    print("=" * 70)
    print("검사 업무 흐름 회귀 테스트")
    print("=" * 70)
    setup()
    try:
        for fn in (test_plan_result_flow, test_judgement_gate, test_ncr_lifecycle,
                   test_overdue_remind, test_analysis):
            fn()
    finally:
        teardown()
    print("-" * 70)
    print("통과 %d / 전체 %d" % (PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
