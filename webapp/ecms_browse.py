"""eCMS 고정장치검사 기록을 공장(팀) × 설비종류로 훑어보는 조회.

ecms_cache 의 SQLite 캐시를 읽는다. 분류(팀 합치기·설비종류)는 DB 컬럼이 아니라
`ecms/equipment_types.py` 의 표를 **읽을 때** 적용한다 — 표를 고치면 서버 재시작만으로
반영되고, 캐시 빌드·갱신 스크립트는 건드리지 않는다.

고정장치검사(is_fixed=1) 3만여 행을 첫 요청에 한 번 메모리에 올리고, 캐시 파일이
바뀌면(mtime) 다시 올린다.
"""
import importlib.util
import os
import sqlite3
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
DB = HERE / "data" / "ecms_daily.sqlite"


def _load_types():
    # 같은 이름의 모듈이 다른 경로에 있어도 이 파일을 쓰도록 경로로 못박는다.
    spec = importlib.util.spec_from_file_location(
        "ecms_equipment_types", HERE / "ecms" / "equipment_types.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _load_types()

_state = {"mtime": None, "rows": [], "meta": {}}


def available():
    return DB.exists()


def _dash(v):
    s = (v or "").strip()
    return "" if s in ("", "-") else s


def _reload():
    rows = []
    with sqlite3.connect(str(DB)) as c:
        c.row_factory = sqlite3.Row
        meta = {r["k"]: r["v"] for r in c.execute("SELECT k, v FROM meta")}
        has_text = c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='report_text'").fetchone()
        text_files = set()
        if has_text:
            text_files = {r[0] for r in c.execute("SELECT report_file FROM report_text")}
        for r in c.execute(
                """SELECT id, check_date, plant_nm, machine_nm, machine_key, position,
                          pm_check_type, check_type, check_plan, check_state, action_result,
                          checker_name, attached_files, report_file
                   FROM ecms_inspections WHERE is_fixed = 1"""):
            cls = T.classify(r["machine_nm"], r["position"])
            if cls is None:
                continue
            kind, detail, pfx = cls
            rows.append({
                "id": r["id"],
                "date": r["check_date"] or "",
                "year": (r["check_date"] or "")[:4],
                "plant_raw": (r["plant_nm"] or "").strip(),
                "plant": T.plant_group(r["plant_nm"]),
                "machine": (r["machine_nm"] or "").strip(),
                "machine_key": r["machine_key"] or "",
                "type": kind,
                "detail": detail,
                "prefix": pfx,
                "position": _dash(r["position"]),
                "item": _dash(r["pm_check_type"]),
                "check_type": _dash(r["check_type"]),
                "plan": _dash(r["check_plan"]),
                "state": _dash(r["check_state"]) or "(판정 없음)",
                "action": _dash(r["action_result"]),
                "checker": _dash(r["checker_name"]),
                "attachments": len([x for x in (r["attached_files"] or "").split(",") if x.strip()])
                               if _dash(r["attached_files"]) else 0,
                "has_text": bool(r["report_file"] and r["report_file"] in text_files),
            })
    rows.sort(key=lambda x: x["date"], reverse=True)
    _state.update(mtime=os.path.getmtime(DB), rows=rows, meta=meta)


def _rows():
    if not available():
        return []
    mt = os.path.getmtime(DB)
    if _state["mtime"] != mt:
        _reload()
    return _state["rows"]


def meta():
    _rows()
    return _state["meta"]


def _match(r, plant, eq_type, state, year, q):
    if plant and r["plant"] != plant:
        return False
    if eq_type and r["type"] != eq_type:
        return False
    if state and r["state"] != state:
        return False
    if year and r["year"] != year:
        return False
    if q:
        ql = q.lower()
        if not any(ql in (r[k] or "").lower() for k in ("machine", "position", "item", "checker")):
            return False
    return True


def _type_sort_key(item):
    kind, n = item
    try:
        return (0, T.TYPE_ORDER.index(kind), -n)
    except ValueError:
        return (1, 0, -n)


def browse(plant=None, eq_type=None, state=None, year=None, q=None, limit=500):
    """필터에 맞는 행과, **그 필터 안에서의** 나머지 축 분포(facet) 를 돌려준다.

    facet 은 '지금 고른 조건에서 다른 조건을 바꾸면 몇 건이 되나' 를 보여 주기 위한 것.
    설비종류 facet 은 종류 필터를 뺀 상태로, 팀 facet 은 팀 필터를 뺀 상태로 센다."""
    rows = _rows()
    hit = [r for r in rows if _match(r, plant, eq_type, state, year, q)]

    types = Counter(r["type"] for r in rows if _match(r, plant, None, state, year, q))
    plants = Counter(r["plant"] for r in rows if _match(r, None, eq_type, state, year, q))
    states = Counter(r["state"] for r in rows if _match(r, plant, eq_type, None, year, q))
    years = Counter(r["year"] for r in rows if _match(r, plant, eq_type, state, None, q))

    return {
        "available": True,
        "total": len(hit),
        "rows": hit[:limit],
        "truncated": len(hit) > limit,
        "facets": {
            "types": [{"k": k, "n": n} for k, n in sorted(types.items(), key=_type_sort_key)],
            "plants": [{"k": k, "n": n} for k, n in sorted(plants.items(), key=lambda kv: -kv[1])],
            "states": [{"k": k, "n": n} for k, n in sorted(states.items(), key=lambda kv: -kv[1])],
            "years": [{"k": k, "n": n} for k, n in sorted(years.items(), reverse=True)],
        },
        "filters": {"plant": plant or "", "type": eq_type or "", "state": state or "",
                    "year": year or "", "q": q or ""},
        "cache": {"date_min": _state["meta"].get("date_min", ""),
                  "date_max": _state["meta"].get("date_max", ""),
                  "extracted_at": _state["meta"].get("extracted_at", ""),
                  "fixed_rows": len(rows)},
    }


def unclassified_summary(limit=30):
    """'미분류(…)' 로 남은 접두어 — equipment_types.py 를 보강할 때 본다."""
    c = Counter()
    ex = {}
    for r in _rows():
        if r["type"] == "미분류":
            key = r["detail"] or "(접두어 없음)"
            c[key] += 1
            ex.setdefault(key, r["machine"])
    return [{"prefix": k, "n": n, "example": ex[k]} for k, n in c.most_common(limit)]
