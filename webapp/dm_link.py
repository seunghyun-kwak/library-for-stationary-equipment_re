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

설비 태그는 **실재하는 태그**(eCMS·고정기계 이력에 있는 것)만 인정한다. ncr_open.py 와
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
# 제목의 날짜 표기 전부: (240904), (240904~0911), (2012-09-24), (24.05.15)
_DATE_ANY = re.compile(r"\(\s*(?:\d{6}(?:[~\-–]\d{2,6})?|\d{4}[-.]\d{1,2}[-.]\d{1,2}|\d{2}\.\d{2}\.\d{2})\s*\)")

# ---------------------------------------------------------------- 배관 라인번호
# 배관은 설비 태그가 없고 라인번호로 불린다. 양쪽 표기가 제각각이라 그대로는 안 붙는다:
#   eCMS  2"P9625-AA1-T · 6-LC-93817-AA5-H · 16"(DN400)-PN-8008-4CA7 · 1"-RA-0215-AA1
#   NCR   8”LC003-AA5-H Line · 1.1/2”-LC-1008-AA5-H · 6"PA006-AA5 Line 외
# 사이즈 접두(6", 1.1/2”, 16"(DN400))를 떼고 '유체코드+번호' 를 열쇠로 삼는다. 배관등급(AA5)은
# 양쪽에 다 있을 때만 대조한다. 태그 못 붙인 판정단위 1,212건 중 절반이 이 꼴이었다.
_SIZE_PREFIX = re.compile(r'^[\s\d./\-]*(?:"|″|”|MM|INCH)?\s*(?:\(DN\d+\))?\s*-?\s*', re.I)
_LINE_RX = re.compile(r"([A-Z]{1,3})\s*-?\s*(\d{3,6})(?:\s*-\s*([A-Z]{1,2}\d[A-Z0-9]{0,2}))?")
_NOT_SERVICE = {"DN", "NO", "NCR", "REV", "EL", "MAX", "MIN", "RT", "UT", "PT", "MT"}
_LINE_SPLIT = re.compile(r"[,;/]|\s외\b|\bLINE\b|\s및\s|\(|\)")


def line_keys(text):
    """텍스트에서 배관 라인 열쇠 {(유체코드+번호, 배관등급 또는 '')}."""
    out = set()
    for tok in _LINE_SPLIT.split(ncr_open._norm(text or "")):
        tok = _SIZE_PREFIX.sub("", tok.strip())
        m = _LINE_RX.match(tok)
        if m and m.group(1) not in _NOT_SERVICE:
            out.add((m.group(1) + m.group(2), m.group(3) or ""))
    return out


def _looks_like_line(text):
    t = ncr_open._norm(text or "").strip()
    return bool(t) and (t[:1].isdigit() or '"' in t)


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
    line_idx = defaultdict(set)          # (유체코드+번호) -> {(배관등급, machine_key)}
    with sqlite3.connect(str(ECMS_DB)) as c:
        for k, d, st, act, plant, mach in c.execute(
                "SELECT machine_key, check_date, check_state, action_result, plant_nm, machine_nm "
                "FROM ecms_inspections WHERE machine_key <> ''"):
            key = ncr_open._norm(k)
            if len(key) < 6:
                continue
            # eCMS 는 같은 라인을 '3"P9002A-AA1' 과 '3"P9002A-AA1 Line' 두 이름으로 갖고 있다.
            # 뒤의 LINE 을 떼어 한 설비로 본다 (이력도 합쳐진다).
            if _looks_like_line(mach):
                key = re.sub(r"\s*\bLINE\b\s*$", "", key).strip() or key
            vocab.add(key)
            hist[key].append((d or "", (st or "").strip(), (act or "").strip()))
            if key not in plant_of_key:
                plant_of_key[key] = ((plant or "").strip(),
                                     re.sub(r"\s*\bLine\b\s*$", "", (mach or "").strip(), flags=re.I).strip())
                if _looks_like_line(mach):
                    for num, cls in line_keys(mach):
                        line_idx[num].add((cls, key))
        try:
            for (k,) in c.execute("SELECT DISTINCT equipment_key FROM stationary_pm"):
                key = ncr_open._norm(k)
                if len(key) >= 6:
                    vocab.add(key)
        except sqlite3.Error:
            pass
    for v in hist.values():
        v.sort()
    return vocab, hist, plant_of_key, line_idx


def _lines_in(text, line_idx):
    """텍스트의 라인번호를 eCMS 배관 설비로 푼다. 등급이 양쪽에 있으면 같아야 한다."""
    got = set()
    for num, cls in line_keys(text):
        for ecls, key in line_idx.get(num, ()):
            if not cls or not ecls or cls == ecls:
                got.add(key)
    return got


def _resolve_tags(u, body, vocab, sfx, line_idx):
    """판정단위 하나의 설비 태그 집합.

    우선순위: 본문 주설비 → Design Data 태그(설비태그 → 라인번호) → 본문 태그 → 항목 → 제목
    (설비태그 → 라인번호). 라인번호는 Design Data 가 배관 꼴("20\"QW1004-AA1-H Line") 일 때
    설비태그보다 먼저 본다 — 그런 문서의 제목엔 펌프(E1-GA107)가 함께 적혀 있어 배관이 아니라
    펌프에 붙어 버린다."""
    prim, tags, item = body.get((u["year"], u["folder"]), ("", "", ""))
    hdr = u.get("header_no", "")
    if _looks_like_line(hdr):
        got = _lines_in(hdr, line_idx)
        if got:
            return got, True
    for text in (prim, hdr, tags, item, u.get("title", "")):
        if not text:
            continue
        got = ncr_open.tags_in(text, vocab, sfx)
        if got:
            return got, True
    for text in (hdr, u.get("title", "")):
        got = _lines_in(text, line_idx)
        if got:
            return got, True
    # 사전에 없는 태그라도 본문이 주설비로 적어 둔 것은 남긴다 (eCMS 이력 없음으로 표시)
    raw = ncr_open._norm(prim).split()
    return set(t for t in raw if len(t) >= 6), False


def _reload():
    kb = _load_kb()
    body = _load_body_tags()
    vocab, hist, plant_key, line_idx = _load_ecms()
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
            tags, in_vocab = _resolve_tags(u, body, vocab, sfx, line_idx)
            date = _ncr_date(u.get("title", ""), u.get("year", ""))
            # 같은 NCR 이 [NCR]·[NCR조치완료]·rev.N 으로 여러 문서다. 제목 코어로 '사건' 을 묶어
            # 세지 않으면 조치완료본까지 두 배로 셈한다. (ncr_open.title_core 와 같은 규칙)
            # 조치완료본은 제목 끝 날짜가 새로 찍힌다 — "(240904)" 와 "(241111)" 이 같은 사건이다.
            # 날짜 괄호를 뗀 뒤 코어를 만든다.
            core = ncr_open.title_core(_DATE_ANY.sub("", u.get("title", "")))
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
                        "source": src, "conf": conf, "score": score, "core": core,
                    })

    _state.update(sig=_sig(), kb=kb, links=links, hist=hist, plant_key=plant_key, plant_counts={},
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


# ---------------------------------------------------------------- 사건 묶기

def _events(docs):
    """문서 목록을 NCR '사건' 으로 묶는다 (제목 코어 기준, 최신 날짜순).

    한 사건에 확정 문서가 하나라도 있으면 사건은 확정이다. 문서 수는 따로 남긴다 —
    '확정 10' 이 실제로는 5개 사건 × 2개 문서인 경우가 흔하다."""
    by_core = defaultdict(list)
    for d in docs:
        by_core[d["core"] or d["title"]].append(d)
    out = []
    for core, ds in by_core.items():
        ds = sorted(ds, key=lambda x: x["date"], reverse=True)
        conf_docs = [x for x in ds if x["source"] == "확정"]
        out.append({
            "core": core, "date": ds[0]["date"], "first": ds[-1]["date"],
            "title": ds[0]["title"], "n_docs": len(ds),
            "source": "확정" if conf_docs else "추정",
            "conf": "" if conf_docs else ds[0].get("conf", ""),
            "units": sorted({x["unit"] for x in ds if x["unit"]}),
            # 아카이브 폴더 키 '연도/폴더' — rel 이 '2025\0131_f76b0730\02_….docx' 꼴.
            # 화면에서 ncr_body·첨부 목록의 document_key 로 되돌리는 데 쓴다
            "folders": sorted({f"{x['year']}/{x['rel'].replace('/', chr(92)).split(chr(92))[1]}"
                               for x in ds if x.get("rel") and chr(92) in x["rel"].replace("/", chr(92))}),
        })
    out.sort(key=lambda e: e["date"], reverse=True)
    return out


def _count_events(docs):
    ev = _events(docs)
    return (sum(1 for e in ev if e["source"] == "확정"),
            sum(1 for e in ev if e["source"] == "추정"), ev)


# ---------------------------------------------------------------- 공개 API

def mechanisms():
    """손상기구 목록 — 설비 수·근거 사건 수(확정/추정)·문서 수·태그 못 붙인 수."""
    if not _ensure():
        return {"available": False}
    per = defaultdict(lambda: {"equip": set(), "confirmed": 0, "estimated": 0, "docs": 0})
    for key, by_dm in _state["links"].items():
        for did, docs in by_dm.items():
            per[did]["equip"].add(key)
            c, e, _ = _count_events(docs)
            per[did]["confirmed"] += c
            per[did]["estimated"] += e
            per[did]["docs"] += len(docs)
    kb = _state["kb"]
    out = []
    for did, v in per.items():
        out.append({"id": did, "title": kb[did]["title"], "abbr": kb[did]["abbr"],
                    "cat": kb[did]["cat"], "n_equip": len(v["equip"]),
                    "confirmed": v["confirmed"], "estimated": v["estimated"], "docs": v["docs"],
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
        n_conf, n_est, events = _count_events(docs)
        last_ncr = docs[0]["date"]
        ec = _ecms_summary(key, last_ncr)
        others = sorted({d2 for d2, ds in by_dm.items() if d2 != dm_id and ds},
                        key=lambda d2: -len(by_dm[d2]))
        rows.append({
            "key": key,
            "machine": _state["plant_key"].get(key, ("", key))[1] or key,
            "plant": _plant(key, docs),
            "type": _eq_type(key),
            "n_confirmed": n_conf, "n_estimated": n_est, "n_docs": len(docs),
            "last_ncr": last_ncr, "first_ncr": docs[-1]["date"],
            "last_title": docs[0]["title"],
            "ecms": ec, "status": ec["status"],
            "other_dms": [{"id": d2, "title": kb[d2]["title"], "n": _count_events(by_dm[d2])[0] + _count_events(by_dm[d2])[1]}
                          for d2 in others[:4]],
            "events": events[:30],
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


def plant_profile(eq_id):
    """설비가 속한 공장의 NCR 손상기구 빈도 — 판정 사전확률용(FMS dm_prior).

    {"plant", "total": 사건 수, "counts": {dm: 사건 수}}. 공장은 eCMS 태그 사전의 plant_nm 그룹이고,
    사전에 없는 태그는 plant '' 로 돌려준다(공장을 짐작하지 않는다). 공장별 집계는 처음 한 번만 세고 캐시한다."""
    if not _ensure():
        return {"available": False, "plant": "", "total": 0, "counts": {}}
    key = ncr_open._norm(eq_id)
    if key not in _state["plant_key"]:
        return {"available": True, "plant": "", "total": 0, "counts": {}}
    plant = _plant(key, [])
    cache = _state.setdefault("plant_counts", {})
    if plant not in cache:
        cnt = Counter()
        for k, by_dm in _state["links"].items():
            if _plant(k, next(iter(by_dm.values()), [])) != plant:
                continue
            for did, docs in by_dm.items():
                c, e, _ = _count_events(docs)
                cnt[did] += c + e
        cache[plant] = cnt
    cnt = cache[plant]
    return {"available": True, "plant": plant, "total": sum(cnt.values()), "counts": dict(cnt)}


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
        n_conf, n_est, events = _count_events(docs)
        out.append({"id": did, "title": kb[did]["title"], "cat": kb[did]["cat"],
                    "n_confirmed": n_conf, "n_estimated": n_est, "n_docs": len(docs),
                    "last": events[0]["date"], "events": events[:10]})
    out.sort(key=lambda m: (-m["n_confirmed"], -m["n_estimated"]))
    return {"available": True, "key": key, "mechanisms": out}
