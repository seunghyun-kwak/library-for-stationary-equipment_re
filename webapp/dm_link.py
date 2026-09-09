"""NCR 손상기구 ↔ eCMS 점검이력 연결.

두 데이터는 따로 있다. NCR 문서는 **왜** 손상됐는지(손상기구·원인)를 알고, eCMS 는
**그 뒤 언제 봤고 지금 상태가 어떤지**를 안다. 공통 열쇠는 설비 태그다.

  손상기구 → 그 기구로 NCR 이 난 설비들 → 각 설비의 eCMS 최근 점검·판정
  → "NCR 이후 한 번도 안 봤다 / 여전히 조치필요다 / 양호로 확인됐다" 가 갈린다.

자료
  NCR_Audit/report/dm_index.jsonl   판정단위마다 검사원 판단·엔진 후보 (dm_index.py 가 만든다)
  webapp/data/ncr_body.sqlite       NCR 본문에서 뽑은 설비태그 (year, folder 로 잇는다)
  webapp/data/ecms_daily.sqlite     eCMS 점검기록 — 설비 태그 사전이자 점검이력
  API571_KB/data/api571_kb.json     손상기구 이름표

손상기구 출처는 둘이고 화면에서 **반드시 구분**한다:
  확정  검사원이 [원인] 절에 기구 이름을 적은 것
  추정  엔진 1순위가 '보통' 이상 신뢰도인 것. '낮음'·'매우 낮음' 은 기구 연결에 쓰지 않는다 —
        15.6점 동점 세 개가 나오는 문서는 판정이 아니라 잡음이다.

설비 태그는 **실재하는 태그**(eCMS·정치기계 이력에 있는 것)만 인정한다. ncr_open.py 와
같은 원칙 — 제목에서 태그처럼 생긴 것을 아무거나 줍지 않는다.
"""
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import ncr_open  # _norm, tags_in, suffix_index, plant_of — 태그 규칙을 두 벌 만들지 않는다

HERE = Path(__file__).parent
ROOT = HERE.parent
INDEX = ROOT / "NCR_Audit" / "report" / "dm_index.jsonl"
BODY_DB = HERE / "data" / "ncr_body.sqlite"
ECMS_DB = HERE / "data" / "ecms_daily.sqlite"
KB_JSON = ROOT / "API571_KB" / "data" / "api571_kb.json"

CONF_OK = {"높음", "보통"}                      # 엔진 추정으로 인정하는 신뢰도
BAD_STATES = ("조치필요", "이상")
DONE_WORDS = ("완료",)

_state = {"sig": None}


def available():
    return INDEX.exists() and ECMS_DB.exists()


def _sig():
    return tuple(os.path.getmtime(p) if p.exists() else 0 for p in (INDEX, BODY_DB, ECMS_DB))


_DATE_IN_TITLE = re.compile(r"\((\d{2})(\d{2})(\d{2})(?:[~\-–]\d{2,6})?\)")


def _ncr_date(title, year):
    """제목 끝의 (220720) → 2022-07-20. 없으면 연도-01-01."""
    m = _DATE_IN_TITLE.search(title or "")
    if m:
        yy, mm, dd = m.groups()
        if 1 <= int(mm) <= 12 and 1 <= int(dd) <= 31:
            return f"20{yy}-{mm}-{dd}"
    return f"{year}-01-01" if year else ""


def _load_kb():
    kb = json.load(open(KB_JSON, encoding="utf-8"))
    return {d["id"]: {"title": d.get("title_ko") or d.get("title_en"),
                      "en": d.get("title_en", ""), "abbr": d.get("abbr", ""),
                      "cat": d.get("category_ko", "")} for d in kb}


def _load_body_tags():
    """(year, folder) → (prim_tags, tags, item_no). ncr_body 의 경로는 'originals\\2011\\0003_xx\\01_본문.mht'."""
    out = {}
    if not BODY_DB.exists():
        return out
    with sqlite3.connect(str(BODY_DB)) as c:
        for rp, tags, prim, item in c.execute(
                "SELECT relative_path, tags, prim_tags, item_no FROM ncr_body"):
            parts = (rp or "").replace(chr(92), "/").split("/")
            if len(parts) >= 3:
                out[(parts[1], parts[2])] = (prim or "", tags or "", item or "")
    return out


def _load_ecms():
    """설비 사전 + 설비별 점검이력(날짜순)."""
    vocab = set()
    hist = defaultdict(list)
    plant_of_key = {}
    with sqlite3.connect(str(ECMS_DB)) as c:
        for k, d, st, act, plant, mach in c.execute(
                "SELECT machine_key, check_date, check_state, action_result, plant_nm, machine_nm "
                "FROM ecms_inspections WHERE machine_key <> ''"):
            key = ncr_open._norm(k)
            if len(key) < 6:
                continue
            vocab.add(key)
            hist[key].append((d or "", (st or "").strip(), (act or "").strip()))
            plant_of_key.setdefault(key, ((plant or "").strip(), (mach or "").strip()))
        try:
            for (k,) in c.execute("SELECT DISTINCT equipment_key FROM stationary_pm"):
                key = ncr_open._norm(k)
                if len(key) >= 6:
                    vocab.add(key)
        except sqlite3.Error:
            pass
    for v in hist.values():
        v.sort()
    return vocab, hist, plant_of_key


def _resolve_tags(u, body, vocab, sfx):
    """판정단위 하나의 설비 태그 집합. 우선순위: 본문 주설비 → Design Data 태그 → 본문 태그 → 제목."""
    prim, tags, item = body.get((u["year"], u["folder"]), ("", "", ""))
    for text in (prim, u.get("header_no", ""), tags, item, u.get("title", "")):
        if not text:
            continue
        got = ncr_open.tags_in(text, vocab, sfx)
        if got:
            return got, True
    # 사전에 없는 태그라도 본문이 주설비로 적어 둔 것은 남긴다 (eCMS 이력 없음으로 표시)
    raw = ncr_open._norm(prim).split()
    return set(t for t in raw if len(t) >= 6), False


def _reload():
    kb = _load_kb()
    body = _load_body_tags()
    vocab, hist, plant_key = _load_ecms()
    sfx = ncr_open.suffix_index(vocab)

    # 설비 × 기구 → NCR 근거 목록
    links = defaultdict(lambda: defaultdict(list))   # key -> dm -> [doc]
    unmatched = Counter()                            # dm -> 태그 못 붙인 판정단위 수
    n_units = n_conf = n_est = n_lowconf = 0
    seen_doc_dm = set()

    with open(INDEX, encoding="utf-8") as f:
        for line in f:
            u = json.loads(line)
            n_units += 1
            mechs = []
            for did in u.get("inspector") or []:
                mechs.append((did, "확정", "", None))
            if u.get("engine"):
                top = u["engine"][0]
                if top.get("conf") in CONF_OK and not u.get("inspector"):
                    mechs.append((top["id"], "추정", top["conf"], top["score"]))
                elif not u.get("inspector"):
                    n_lowconf += 1
            if not mechs:
                continue
            tags, in_vocab = _resolve_tags(u, body, vocab, sfx)
            date = _ncr_date(u.get("title", ""), u.get("year", ""))
            for did, src, conf, score in mechs:
                if did not in kb:
                    continue
                if src == "확정":
                    n_conf += 1
                else:
                    n_est += 1
                if not tags:
                    unmatched[did] += 1
                    continue
                for t in tags:
                    # 같은 문서(개정본 포함)가 같은 설비·기구로 여러 번 잡히면 한 번만
                    k = (t, did, u["rel"], u["unit"])
                    if k in seen_doc_dm:
                        continue
                    seen_doc_dm.add(k)
                    links[t][did].append({
                        "rel": u["rel"], "name": u["name"], "title": u["title"],
                        "year": u["year"], "date": date, "unit": u["unit"],
                        "source": src, "conf": conf, "score": score,
                    })

    _state.update(sig=_sig(), kb=kb, links=links, hist=hist, plant_key=plant_key,
                  vocab=vocab, unmatched=unmatched,
                  totals={"units": n_units, "confirmed": n_conf, "estimated": n_est,
                          "low_conf_dropped": n_lowconf, "ncr_docs_indexed": len(seen_doc_dm)})


def _ensure():
    if not available():
        return False
    if _state["sig"] != _sig():
        _reload()
    return True


# ---------------------------------------------------------------- eCMS 쪽 요약과 상태 판정

def _ecms_summary(key, last_ncr):
    rows = _state["hist"].get(key, [])
    if not rows:
        return {"has": False, "n": 0, "last_date": "", "last_state": "", "last_action": "",
                "after_ncr": 0, "status": "eCMS 이력 없음"}
    d, st, act = rows[-1]
    after = sum(1 for r in rows if last_ncr and r[0] > last_ncr)
    if last_ncr and d < last_ncr:
        status = "NCR 이후 미점검"
    elif st in BAD_STATES and not any(w in act for w in DONE_WORDS):
        status = "조치필요 지속"
    elif st == "양호" or any(w in act for w in DONE_WORDS):
        status = "양호 확인"
    else:
        status = "경향관리·주의"
    return {"has": True, "n": len(rows), "last_date": d, "last_state": st,
            "last_action": act, "after_ncr": after, "status": status}


STATUS_ORDER = ["조치필요 지속", "NCR 이후 미점검", "경향관리·주의", "양호 확인", "eCMS 이력 없음"]


def _eq_type(key):
    try:
        import ecms_browse
        cls = ecms_browse.T.classify(key)
        return cls[0] if cls else ""
    except Exception:
        return ""


def _plant(key, docs):
    p, _ = _state["plant_key"].get(key, ("", ""))
    if p:
        try:
            import ecms_browse
            return ecms_browse.T.plant_group(p)
        except Exception:
            return p
    return ncr_open.plant_of(*(d["title"] for d in docs)) or "미상"


# ---------------------------------------------------------------- 공개 API

def mechanisms():
    """손상기구 목록 — 설비 수·근거 문서 수(확정/추정)·태그 못 붙인 수."""
    if not _ensure():
        return {"available": False}
    per = defaultdict(lambda: {"equip": set(), "confirmed": 0, "estimated": 0})
    for key, by_dm in _state["links"].items():
        for did, docs in by_dm.items():
            per[did]["equip"].add(key)
            for d in docs:
                per[did]["confirmed" if d["source"] == "확정" else "estimated"] += 1
    kb = _state["kb"]
    out = []
    for did, v in per.items():
        out.append({"id": did, "title": kb[did]["title"], "abbr": kb[did]["abbr"],
                    "cat": kb[did]["cat"], "n_equip": len(v["equip"]),
                    "confirmed": v["confirmed"], "estimated": v["estimated"],
                    "unmatched": _state["unmatched"].get(did, 0)})
    out.sort(key=lambda x: (-x["n_equip"], -x["confirmed"]))
    return {"available": True, "mechanisms": out, "totals": _state["totals"],
            "unmatched_total": sum(_state["unmatched"].values())}


def equipment_for(dm_id, plant=None, status=None, source="all", q=None):
    """한 손상기구의 설비 목록 + eCMS 상태. source: all | confirmed."""
    if not _ensure():
        return {"available": False}
    kb = _state["kb"]
    if dm_id not in kb:
        return {"available": True, "rows": [], "facets": {}, "dm": None}
    rows = []
    for key, by_dm in _state["links"].items():
        docs = by_dm.get(dm_id)
        if not docs:
            continue
        if source == "confirmed":
            docs = [d for d in docs if d["source"] == "확정"]
            if not docs:
                continue
        docs = sorted(docs, key=lambda d: d["date"], reverse=True)
        last_ncr = docs[0]["date"]
        ec = _ecms_summary(key, last_ncr)
        others = sorted({d2 for d2, ds in by_dm.items() if d2 != dm_id and ds},
                        key=lambda d2: -len(by_dm[d2]))
        rows.append({
            "key": key,
            "machine": _state["plant_key"].get(key, ("", key))[1] or key,
            "plant": _plant(key, docs),
            "type": _eq_type(key),
            "n_confirmed": sum(1 for d in docs if d["source"] == "확정"),
            "n_estimated": sum(1 for d in docs if d["source"] == "추정"),
            "last_ncr": last_ncr, "first_ncr": docs[-1]["date"],
            "last_title": docs[0]["title"],
            "ecms": ec, "status": ec["status"],
            "other_dms": [{"id": d2, "title": kb[d2]["title"], "n": len(by_dm[d2])} for d2 in others[:4]],
            "docs": docs[:30],
        })
    # facet 은 필터 적용 전 전체로 센다 (다른 값을 고르면 몇 건인지 보이도록)
    facets = {
        "plants": Counter(r["plant"] for r in rows),
        "statuses": Counter(r["status"] for r in rows),
    }
    if plant:
        rows = [r for r in rows if r["plant"] == plant]
    if status:
        rows = [r for r in rows if r["status"] == status]
    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in r["key"].lower() or ql in r["last_title"].lower()]
    rows.sort(key=lambda r: (STATUS_ORDER.index(r["status"]) if r["status"] in STATUS_ORDER else 9,
                             -(r["n_confirmed"] * 10 + r["n_estimated"]), r["last_ncr"]))
    return {
        "available": True,
        "dm": {"id": dm_id, **kb[dm_id]},
        "total": len(rows), "rows": rows,
        "facets": {
            "plants": [{"k": k, "n": n} for k, n in facets["plants"].most_common()],
            "statuses": [{"k": k, "n": facets["statuses"].get(k, 0)} for k in STATUS_ORDER
                         if facets["statuses"].get(k)],
        },
        "unmatched": _state["unmatched"].get(dm_id, 0),
    }


def for_equipment(eq_id):
    """설비 하나의 NCR 손상기구 이력 — 설비 상세 화면용."""
    if not _ensure():
        return {"available": False, "mechanisms": []}
    key = ncr_open._norm(eq_id)
    by_dm = _state["links"].get(key)
    if not by_dm:
        return {"available": True, "key": key, "mechanisms": []}
    kb = _state["kb"]
    out = []
    for did, docs in by_dm.items():
        docs = sorted(docs, key=lambda d: d["date"], reverse=True)
        out.append({"id": did, "title": kb[did]["title"], "cat": kb[did]["cat"],
                    "n_confirmed": sum(1 for d in docs if d["source"] == "확정"),
                    "n_estimated": sum(1 for d in docs if d["source"] == "추정"),
                    "last": docs[0]["date"], "docs": docs[:10]})
    out.sort(key=lambda m: (-m["n_confirmed"], -m["n_estimated"]))
    return {"available": True, "key": key, "mechanisms": out}
