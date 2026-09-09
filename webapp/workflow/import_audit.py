# -*- coding: utf-8 -*-
"""NCR_Audit 추출 결과를 업무 흐름 DB 로 가져온다.

`NCR_Audit/report/audit_all.json` 에는 실제 NCR 305건이 공장·설비·재질·유체·온도·
발행상태까지 파싱되어 있다. 이것을 workflow 의 ncr 테이블로 옮기면 분석 화면이
표본 몇 건이 아니라 실제 규모(연 540건급)로 동작한다.

  · 손상기구는 dm_screener 로 판정하되 **신뢰도가 '낮음(참고)'이면 저장하지 않는다.**
    근거 없는 추정이 반복고장·취약설비 분석을 오염시키기 때문이다.
  · 원본 문서를 다시 읽지 않는다. 추출·파싱은 NCR_Audit 의 몫이고
    여기서는 그 결과만 받아 쓴다.

실행 (webapp 디렉터리에서):
    set PYTHONPATH=..\\API571_KB\\src
    python -m workflow.import_audit [--reset]
"""
import json
import re
import sys
from pathlib import Path

from . import db, service

AUDIT = (Path(__file__).resolve().parent.parent.parent
         / "NCR_Audit" / "report" / "audit_all.json")

# NCR_Audit 의 발행상태 → workflow 상태
STATUS_MAP = {"발행": "발행", "임시조치": "임시조치",
              "부분조치": "부분조치", "조치완료": "조치완료"}

# 공장 코드 → 읽기 쉬운 이름 (사내 표기)
PLANT_NAME = {
    "E1": "1단지 에틸렌", "U1": "1단지 유틸리티", "Y1": "1단지 Y",
    "C1": "CB&OCU", "B1": "BTX", "Y2": "2단지 Y", "O1": "OCU",
    "S2": "2단지 S", "L1": "LDPE",
}


def _date(s):
    """'2024.01.23 ~ 01.24' → '2024-01-23'"""
    m = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", str(s or ""))
    if m:
        return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"\((\d{2})(\d{2})(\d{2})\)", str(s or ""))
    if m:
        return "20%s-%s-%s" % (m.group(1), m.group(2), m.group(3))
    return None


def _finding_text(doc):
    """판정에 쓸 소견 텍스트를 문서 메타에서 조립한다."""
    parts = [doc.get("title") or ""]
    for k in ("equip_name", "material", "fluid"):
        v = doc.get(k)
        if v:
            parts.append(str(v))
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def run(reset=False, verbose=True):
    db.init()
    if not AUDIT.exists():
        if verbose:
            print("audit_all.json 이 없습니다:", AUDIT)
            print("NCR_Audit 파이프라인을 먼저 돌리세요.")
        return None

    docs = json.loads(AUDIT.read_text(encoding="utf-8"))["documents"]
    if reset:
        db.execute("DELETE FROM ncr WHERE ncr_no LIKE 'AUD-%'")

    try:
        import dm_screener as dm
        kb = dm.load_kb()
    except Exception as e:
        if verbose:
            print("판정 엔진을 불러오지 못했습니다 (%s). 손상기구 없이 적재합니다." % e)
        dm, kb = None, None

    added = skipped = judged = 0
    for i, d in enumerate(docs, 1):
        if (d.get("family") or "").startswith("C"):
            skipped += 1                      # PM 보고서는 NCR 이 아님
            continue
        no = "AUD-%04d" % i
        if db.one("SELECT id FROM ncr WHERE ncr_no=?", (no,)):
            skipped += 1
            continue

        eq_id = (d.get("no") or d.get("equip") or "").strip() or ("문서%04d" % i)
        plant = d.get("plant") or ""
        issue = _date(d.get("date")) or _date(d.get("name")) or None

        dm_id = dm_name = None
        if dm is not None:
            try:
                temp = d.get("temp_c")
                res = dm.screen({
                    "text": _finding_text(d),
                    "temp_c": float(temp) if temp not in (None, "") else None,
                    "equipment": [], "materials": [], "fluids": [],
                }, kb=kb, top=1)
                cands = res.get("candidates") or []
                if cands and "낮음" not in (cands[0].get("confidence") or ""):
                    dm_id = cands[0]["id"]
                    dm_name = cands[0]["title_ko"]
                    judged += 1
            except Exception:
                pass

        db.insert("ncr", {
            "ncr_no": no,
            "eq_id": eq_id[:80],
            "eq_name": (d.get("equip_name") or "")[:60],
            "plant": PLANT_NAME.get(plant, plant or "-"),
            "title": (d.get("title") or d.get("name") or "")[:200],
            "status": STATUS_MAP.get(d.get("doc_type") or "", "발행"),
            "dm_id": dm_id, "dm_name": dm_name,
            "issue_date": issue,
            "closed_date": issue if d.get("doc_type") == "조치완료" else None,
            "owner": (d.get("inspector") or "")[:60],
            "sections": json.dumps(
                {"문제점": "(원본 문서 참조 — NCR_Audit 추출본)",
                 "원인": "", "대책": "", "조치결과": ""}, ensure_ascii=False),
        })
        added += 1

    if verbose:
        print("적재 %d건 / 건너뜀 %d건 / 손상기구 판정 %d건" % (added, skipped, judged))
        print("현재 NCR 총:", db.counts()["ncr"])
    return {"added": added, "skipped": skipped, "judged": judged}


if __name__ == "__main__":
    run(reset="--reset" in sys.argv)
