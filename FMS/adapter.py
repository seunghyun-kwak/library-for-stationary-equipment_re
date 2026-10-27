# -*- coding: utf-8 -*-
"""FMS 데이터 어댑터 — 기존 모듈을 **불러 쓰기만** 한다. 복사하지 않는다.

디자인(stitch_ (3)/code.html)의 탭·카드마다 어느 데이터를 붙이는지 여기서 결정한다.

  통합 360° 뷰   equipment()       설비 헤더 + 요약 타일 4개 + 탭 건수
  EDISON 도면·스펙 edison()          Back_Data/EDISON 도면, 설계·운전조건(고정기계 이력·equipment.json)
  ECMS 일별일지   ecms_logs()       eCMS 캐시 일일점검(판정·조치·검사자·성적서 소견) + 고정기계 이력
  NCR 조치현황    ncrs()            업무흐름 DB(실시간 추적) + NCR 아카이브(미결 판정) + 본문(문제점·원인·대책) + 손상기구
  MAPS 검사보고서 maps()            공유폴더 MAPS SQLite(읽기전용)
  Damage Mechanism damage()        NCR 판정 색인(확정/추정) + 최근 소견으로 엔진 즉석 판정
  RBI 위험도      rbi()             **미연동** — API 581 평가 데이터가 없다. 가짜 등급을 만들지 않고 입력 참고값만
  요약창 3개      summary_*()       eCMS 분류 분포 / 업무흐름 대시보드 / Trouble·취약설비·손상기구

원본이 없는 곳은 available=False 로 돌려주고 화면이 그 사실을 그대로 보인다.
"""
from __future__ import annotations

import datetime as _dt
import html as _html
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
WEBAPP = ROOT / "webapp"
for p in (WEBAPP, ROOT / "API571_KB" / "src", ROOT / "NCR_Audit" / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
os.chdir(str(WEBAPP))          # workflow.db 가 상대경로로 data/ 를 찾는 경우를 대비

CONFIG = HERE / "config.json"
EDISON_DIR = ROOT / "Back_Data" / "EDISON"
EQUIPMENT_JSON = WEBAPP / "data" / "equipment.json"
NCR_BODY_DB = WEBAPP / "data" / "ncr_body.sqlite"

# ---------------------------------------------------------------- 모듈 로드 (없어도 앱은 뜬다)
MOD = {}


def _try(name, loader):
    try:
        MOD[name] = loader()
    except Exception as e:      # noqa: BLE001 — 어느 하나가 없어도 나머지는 살린다
        MOD[name] = None
        MOD[name + "_err"] = str(e)


_try("ecms_cache", lambda: __import__("ecms_cache"))
_try("ecms_browse", lambda: __import__("ecms_browse"))
_try("dm_link", lambda: __import__("dm_link"))
_try("search_all", lambda: __import__("search_all"))
_try("ncr_open", lambda: __import__("ncr_open"))
_try("wf_db", lambda: __import__("workflow.db", fromlist=["db"]))
_try("wf_service", lambda: __import__("workflow.service", fromlist=["service"]))
_try("wf_analysis", lambda: __import__("workflow.analysis", fromlist=["analysis"]))
_try("dm", lambda: __import__("dm_screener"))
_try("ncr_draft", lambda: __import__("ncr_draft"))      # API571_KB/src/ncr_draft.py (build)

KB = []
if MOD.get("dm"):
    try:
        KB = MOD["dm"].load_kb()
    except Exception:
        KB = []
KB_BY_ID = {d["id"]: d for d in KB}


def config():
    if CONFIG.exists():
        try:
            return json.load(open(CONFIG, encoding="utf-8"))
        except Exception:
            pass
    return {}


def _dash(v):
    s = str(v or "").strip()
    return "" if s in ("", "-", "None") else s


def norm_tag(t):
    if MOD.get("ncr_open"):
        return MOD["ncr_open"]._norm(t or "").strip()
    return (t or "").strip().upper()


# ncr_open 의 미결 판정 코드. 화면 표기는 프런트에서 한글로 바꾼다.
OPEN_VERDICTS = ("open", "recur", "repeat")


def status_map():
    return {
        "ecms": bool(MOD.get("ecms_cache") and MOD["ecms_cache"].available()),
        "maps": bool(MOD.get("search_all") and MOD["search_all"].maps_available()),
        "ncr_archive": bool(MOD.get("search_all") and MOD["search_all"].ncr_available()),
        "ncr_index": bool(MOD.get("dm_link") and MOD["dm_link"].available()),
        "edison": EDISON_DIR.exists(),
        "workflow": bool(MOD.get("wf_db")),
        "engine": bool(KB),
        "rbi": False,
    }


# ---------------------------------------------------------------- 설비 기본
def _equipment_json(tag):
    try:
        d = json.load(open(EQUIPMENT_JSON, encoding="utf-8"))
        key = norm_tag(tag)
        for e in d.get("equipments", []):
            if norm_tag(e.get("id")) == key or norm_tag(e.get("tag")) == key:
                return e
    except Exception:
        pass
    return None


def _eq_type(tag):
    eb = MOD.get("ecms_browse")
    if not eb:
        return ("", "")
    cls = eb.T.classify(tag)
    return (cls[0], cls[1]) if cls else ("", "")


def _plant_group(plant):
    eb = MOD.get("ecms_browse")
    return eb.T.plant_group(plant) if eb else (plant or "")


# ---------------------------------------------------------------- SAP 설비 마스터 (HTC Tags.xlsx)
MASTER_DB = HERE / "data" / "fms_master.sqlite"     # load_master.py 가 만든다
# 마스터의 설비유형(중) → 화면 종류. 태그 접두어 분류(ecms_browse)가 모를 때만 쓴다
MASTER_KIND = {"heat exchanger": "열교환기", "tank & vessel": "드럼/용기", "piping and pipeline equipment": "배관",
               "pressure relief device": "안전밸브", "filters": "필터/스트레이너", "pump": "펌프",
               "fan": "송풍기", "furnace": "가열로", "column": "탑", "reactor": "반응기"}


def _mkey(t):
    return re.sub(r"\s+", "", str(t or "")).upper()


def _mconn():
    return sqlite3.connect(MASTER_DB.as_uri() + "?mode=ro", uri=True, timeout=5)


def master(tag):
    """SAP 설비 마스터 한 건. 마스터를 아직 안 만들었거나 없는 설비면 None."""
    if not MASTER_DB.is_file() or not tag:
        return None
    try:
        with _mconn() as c:
            c.row_factory = sqlite3.Row
            r = c.execute("SELECT * FROM equipment WHERE tag_key=? LIMIT 1", (_mkey(tag),)).fetchone()
            return dict(r) if r else None
    except sqlite3.Error:
        return None


def master_search(q, limit=15):
    """설비코드 앞부분 일치 → 포함 → 설비내역 포함 순."""
    if not MASTER_DB.is_file():
        return []
    k = _mkey(q)
    out, seen = [], set()
    try:
        with _mconn() as c:
            c.row_factory = sqlite3.Row
            for sql, arg in (("tag_key >= ? AND tag_key < ?", (k, k + "\uffff")),
                             ("tag_key LIKE ?", ("%" + k + "%",)),
                             ("description LIKE ?", ("%" + q.strip() + "%",))):
                for r in c.execute("SELECT tag, tag_key, plant, description, type_m, type_s FROM equipment "
                                   "WHERE " + sql + " ORDER BY tag_key LIMIT ?", (*arg, limit)):
                    if r["tag_key"] not in seen:
                        seen.add(r["tag_key"]); out.append(dict(r))
                if len(out) >= limit:
                    break
    except sqlite3.Error:
        return out
    return out[:limit]


def ecms_rows(tag):
    """eCMS 일일점검 행 — 태그로 찾고, 마스터의 SAP 번호로 들어간 행도 합친다.

    eCMS 에는 설비가 태그 대신 SAP 번호(예: 300065102)로 등록된 행이 5천여 개 섞여 있다.
    태그로만 찾으면 그 점검들이 설비 화면에서 빠진다."""
    ec = MOD.get("ecms_cache")
    if not (ec and ec.available()):
        return []
    rows = ec.daily_rows(tag)
    sap = str((master(tag) or {}).get("sap_no") or "").lstrip("0")
    if sap and sap.isdigit() and _mkey(sap) != _mkey(tag):
        extra = ec.daily_rows(sap)
        if extra:
            seen = {(r["check_date"], r["position"], r["pm_check_type"], r["report_file"]) for r in rows}
            rows = rows + [r for r in extra
                           if (r["check_date"], r["position"], r["pm_check_type"], r["report_file"]) not in seen]
            rows.sort(key=lambda r: r["check_date"] or "", reverse=True)
    return rows


def master_kind(m):
    return MASTER_KIND.get(str((m or {}).get("type_m") or "").strip().lower(), "")


TYPE_ICON = {"탑": "propane_tank", "열교환기": "device_thermostat", "드럼/용기": "propane_tank",
             "탱크": "oil_barrel", "가열로": "local_fire_department", "반응기": "science",
             "배관": "route", "필터/스트레이너": "filter_alt", "Stack": "factory"}


def equipment(tag):
    """설비 헤더 + 요약 타일 + 탭 건수."""
    ec = MOD.get("ecms_cache")
    rows = ecms_rows(tag)
    st = ec.stationary_rows(tag) if ec and ec.available() else []
    ej = _equipment_json(tag)
    # eCMS 일일점검·설비 마스터에 없어도 MAPS 보고서나 NCR 이 있으면 연다 —
    # 검색 제안에는 MAPS·NCR 설비도 뜨는데 여기서 404 를 내면 클릭해도 안 열린다.
    m = maps(tag)
    n = ncrs(tag)
    ms = master(tag)
    if not rows and not ej and not st and not ms and not (m["total"] or n["live"] or n["archive"]):
        return None
    ms = ms or {}
    s = st[0] if st else {}
    dd = (ej or {}).get("design_data", {}) if ej else {}
    kind, detail = _eq_type(tag)
    if not kind:
        kind, detail = master_kind(ms), _dash(ms.get("type_s"))
    plant_raw = (_dash(rows[0]["plant_nm"]) if rows else _dash((ej or {}).get("plant")))         or _dash(ms.get("plant"))         or (_dash(m["rows"][0].get("title")) if m["rows"] else "")     # 그래도 없으면 MAPS 보고서의 부서명
    # 마스터 태그가 정본 — eCMS 최신 행이 SAP 번호로 들어가 있으면 머리에 번호가 뜨기 때문
    machine = ms.get("tag") or (rows[0]["machine_nm"].strip() if rows else tag)

    # eCMS 최근측정 타일
    latest = rows[0] if rows else None
    bad = [r for r in rows if _dash(r["check_state"]) in ("조치필요", "이상")]
    ecms_tile = {
        "date": latest["check_date"] if latest else "",
        "state": _dash(latest["check_state"]) if latest else "",
        "item": _dash(latest["pm_check_type"]) if latest else "",
        "action": _dash(latest["action_result"]) if latest else "",
        "n": len(rows), "n_bad": len(bad),
        "last_bad": bad[0]["check_date"] if bad else "",
    }
    # NCR 타일
    open_live = [x for x in n["live"] if x.get("status") != "조치완료"]
    open_arch = [x for x in n["archive"] if x.get("verdict") in OPEN_VERDICTS]
    ncr_tile = {
        "open": len(open_live) + len(open_arch),
        "live_open": len(open_live), "archive_open": len(open_arch),
        "total": len(n["live"]) + len(n["archive"]),
        "headline": (open_live[0].get("title") if open_live else
                     (open_arch[0].get("title") if open_arch else
                      (n["archive"][0]["title"] if n["archive"] else ""))),
    }
    # MAPS 타일
    maps_tile = {"available": m["available"], "n": m["total"],
                 "last": m["rows"][0] if m["rows"] else None}
    # 도면
    ed = edison(tag)
    return {
        "tag": machine, "key": norm_tag(machine),
        "name": _dash(s.get("equipment_type")) or _dash((ej or {}).get("name")) or _dash(ms.get("description")) or kind,
        "type": kind, "type_detail": detail, "icon": TYPE_ICON.get(kind, "precision_manufacturing"),
        "plant": _plant_group(plant_raw), "plant_raw": plant_raw,
        "unit": _dash(s.get("sub_factory")) or _dash((ej or {}).get("unit")),
        "material": _dash(s.get("material")) or _dash(dd.get("material")),
        "fluid": _dash(s.get("fluid")) or _dash(dd.get("fluid")),
        "op_temp": _dash(s.get("operating_temp_c")) or _dash(dd.get("oper_temp")),
        "op_press": _dash(s.get("operating_pressure")) or _dash(dd.get("oper_pressure")),
        "size": _dash(s.get("size_inch")) or _dash(dd.get("capacity")),
        "tiles": {"ecms": ecms_tile, "ncr": ncr_tile, "maps": maps_tile,
                  "rbi": {"available": False}},
        "counts": {"edison": len(ed["drawings"]), "ecms": len(rows),
                   "ncr": ncr_tile["total"], "ncr_open": ncr_tile["open"],
                   "maps": m["total"]},
        "synced": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "from_ecms": bool(rows), "in_equipment_json": bool(ej), "in_master": bool(ms),
        "master": {k: _dash(ms.get(k)) for k in ("description", "plant", "grade", "func_loc", "maker",
                                                  "type_m", "type_s", "sap_no", "workcenter", "created")} if ms else None,
    }


# ---------------------------------------------------------------- EDISON
def _tag_cores(tag):
    """도면 파일명 대조용 — 'U1-DA2302A' → {'U1-DA2302A', 'DA2302A', 'DA2302'}"""
    t = norm_tag(tag)
    out = {t}
    m = re.search(r"([A-Z]{2,3}\d{3,5})([A-Z]?\d?)$", t.split("-")[-1] if "-" in t else t)
    if m:
        out.add(m.group(1) + m.group(2)); out.add(m.group(1))
    return {x for x in out if len(x) >= 5}


def edison(tag):
    drawings = []
    if EDISON_DIR.exists():
        cores = _tag_cores(tag)
        for f in sorted(EDISON_DIR.glob("*")):
            if not f.is_file():
                continue
            up = f.name.upper()
            hit = any(c in up for c in cores)
            drawings.append({"filename": f.name, "size_kb": f.stat().st_size // 1024,
                             "matched": hit, "kind": f.suffix.lstrip(".").upper()})
        matched = [d for d in drawings if d["matched"]]
        drawings = matched if matched else []          # 설비와 무관한 도면을 그 설비 것처럼 보이지 않게 한다
    ec = MOD.get("ecms_cache")
    st = ec.stationary_rows(tag) if ec and ec.available() else []
    ej = _equipment_json(tag)
    dd = (ej or {}).get("design_data", {}) if ej else {}
    s = st[0] if st else {}
    return {
        "available": EDISON_DIR.exists(),
        "drawings": drawings,
        "design": {"pressure": _dash(dd.get("design_pressure")), "temp": _dash(dd.get("design_temp")),
                   "thickness": _dash(dd.get("thickness")), "corr_allow": _dash(dd.get("corr_allow"))},
        "operating": {"pressure": _dash(s.get("operating_pressure")) or _dash(dd.get("oper_pressure")),
                      "temp": _dash(s.get("operating_temp_c")) or _dash(dd.get("oper_temp")),
                      "fluid": _dash(s.get("fluid")) or _dash(dd.get("fluid"))},
        "material": _dash(s.get("material")) or _dash(dd.get("material")),
        "source": "고정기계 검사이력" if st else ("equipment.json" if ej else ""),
        "laws": [],       # 법규 적용 여부는 원본에 구조화된 값이 없다 — NCR Design Data 에 문장으로만 있음
    }


# ---------------------------------------------------------------- ECMS
ECMS_TEXT_DIR = WEBAPP / "ecms" / "report_text"
ECMS_PHOTO_ROOT = WEBAPP / "ecms" / "reports"
IMG_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
_PHOTO_IDX = None          # {(설비, 점검일): [Path, …]}
_PHOTO_IDX_AT = 0.0
PHOTO_IDX_TTL = 600        # 수집이 돌아 새 사진이 떨어지면 10분 안에 잡힌다


def _photo_index():
    """수집해둔 eCMS 점검 사진 색인.

    fetch_pm_reports.py 가 점검 1건당 폴더 하나를 만들고 그 안에 record.json 과
    첨부(사진·PDF)를 떨군다. record.json 의 설비·점검일로 키를 만들면 캐시의
    일일점검 행과 그대로 맞는다 — 캐시의 attached_files 문자열은 이름에 쉼표가
    섞여 끊기므로 이름 매칭은 쓰지 않는다."""
    global _PHOTO_IDX, _PHOTO_IDX_AT
    import time
    if _PHOTO_IDX is not None and (time.time() - _PHOTO_IDX_AT) < PHOTO_IDX_TTL:
        return _PHOTO_IDX
    idx = {}
    if ECMS_PHOTO_ROOT.is_dir():
        for rec in ECMS_PHOTO_ROOT.rglob("record.json"):
            try:
                row = (json.loads(rec.read_text(encoding="utf-8")) or {}).get("row") or {}
            except Exception:
                continue
            tag = norm_tag(row.get("machine_nm") or "")
            date = str(row.get("check_date") or "")[:10]
            if not tag or not date:
                continue
            imgs = sorted(f for f in rec.parent.iterdir()
                          if f.is_file() and f.suffix.lower() in IMG_EXT)
            if imgs:
                idx.setdefault((tag, date), []).extend(imgs)
    _PHOTO_IDX, _PHOTO_IDX_AT = idx, time.time()
    return idx


# 월간 수집(RoutineRunner)의 본진 — 부서 공유폴더. 로컬 webapp/ecms/reports 는 예전 일회성 수집분.
ECMS_SHARE_SUB = ("ecms", "고정장치검사")
_SHARE_IDX = None
_SHARE_IDX_AT = 0.0
SHARE_IDX_TTL = 1800


def _share_root():
    sa = MOD.get("search_all")
    if not sa:
        return None
    try:
        r = Path(sa.BASE).joinpath(*ECMS_SHARE_SUB)
        return r if r.is_dir() else None
    except OSError:
        return None


def _slug(s):
    return re.sub(r"[\s_]+", " ", str(s or "")).strip().casefold()


def _share_index():
    """공유폴더 수집본 색인 — _index/*.jsonl 이 점검 1건당 한 줄(설비·점검일·위치·폴더).

    폴더를 직접 훑지 않는다(공유폴더라 느리다). 7만여 건을 2초 안에 읽어
    {(설비, 점검일): [{folder, position, item, n}]} 로 들고 있는다."""
    global _SHARE_IDX, _SHARE_IDX_AT
    import time
    if _SHARE_IDX is not None and (time.time() - _SHARE_IDX_AT) < SHARE_IDX_TTL:
        return _SHARE_IDX
    idx = {}
    root = _share_root()
    if root:
        try:
            for f in sorted((root / "_index").glob("*.jsonl")):
                with f.open(encoding="utf-8") as fh:
                    for ln in fh:
                        try:
                            d = json.loads(ln)
                        except Exception:
                            continue
                        date, folder = str(d.get("check_date") or "")[:10], d.get("folder")
                        if not (date and folder):
                            continue
                        ent = {"folder": folder, "position": d.get("position") or "",
                               "item": d.get("check_item") or "",
                               "n": (d.get("n_images") or 0) + (d.get("n_files") or 0)}
                        for k in {norm_tag(d.get("machine") or ""), norm_tag(d.get("machine_desc") or "")}:
                            if k:
                                idx.setdefault((k, date), []).append(ent)
        except OSError:
            pass
    _SHARE_IDX, _SHARE_IDX_AT = idx, time.time()
    return idx


def share_dir_for(tag, date, position="", item=""):
    """그 점검 1건의 공유폴더 경로. 같은 날 같은 설비가 여러 건이면 위치·점검항목으로 고른다."""
    cand = [c for c in _share_index().get((norm_tag(tag), str(date)[:10]), []) if c["n"]]
    if not cand:
        return None, 0
    if len(cand) > 1:
        pos, it = _slug(position), _slug(item)
        scored = sorted(cand, key=lambda c: -((2 if pos and _slug(c["position"]) == pos else 0)
                                              + (1 if it and _slug(c["item"]) == it else 0)))
        if pos and _slug(scored[0]["position"]) != pos:
            return None, 0          # 어느 건인지 못 가리면 남의 사진을 붙이지 않는다
        cand = scored
    return cand[0]["folder"], cand[0]["n"]


def share_photos(folder):
    """공유폴더 점검 1건의 사진 목록 — 펼칠 때만 부른다(디렉터리 조회 ~0.1초)."""
    root = _share_root()
    if not root or not folder:
        return []
    d = (root / folder).resolve()
    try:
        if root.resolve() not in d.parents or not d.is_dir():
            return []
        return [{"name": f.name, "p": "share/" + folder.replace("\\", "/") + "/" + f.name}
                for f in sorted(d.iterdir())
                if f.is_file() and f.suffix.lower() in IMG_EXT]
    except OSError:
        return []


_BODY_CACHE = {}
BODY_DB = HERE / "data" / "fms_report_body.sqlite"   # collect_body.py 가 적재한 소견 원문


def bodies_for(folders):
    """적재해둔 소견 본문을 폴더 여러 개로 한 번에. 적재 전이면 빈 dict."""
    keys = [f for f in dict.fromkeys(folders or []) if f]
    if not keys or not BODY_DB.is_file():
        return {}
    out = {}
    try:
        with sqlite3.connect(BODY_DB.as_uri() + "?mode=ro", uri=True, timeout=5) as c:
            for i in range(0, len(keys), 500):
                chunk = keys[i:i + 500]
                ph = ",".join("?" * len(chunk))
                for folder, body in c.execute(
                        "SELECT folder, body FROM body WHERE folder IN (%s)" % ph, chunk):
                    if body:
                        out[folder] = body
    except sqlite3.Error:
        return out
    return out


DOC_EXT = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".hwp", ".hwpx",
           ".csv", ".txt", ".zip", ".dwg", ".mht", ".html", ".md"}
# 수집기가 만든 내부 파일 — 목록에 내보내지 않는다(report.html 만 '점검 기록표'로 보여준다)
SKIP_FILES = {"record.json", "body.html"}


def share_files(folder):
    """그 점검 1건의 첨부 — 성적서 PDF·점검 기록표·문서. 사진은 share_photos 가 따로 준다."""
    root = _share_root()
    if not root or not folder:
        return []
    d = (root / folder).resolve()
    out = []
    try:
        if root.resolve() not in d.parents or not d.is_dir():
            return []
        for f in sorted(d.iterdir()):
            if not f.is_file() or f.name in SKIP_FILES or f.suffix.lower() not in DOC_EXT:
                continue
            label = {"report.html": "점검 기록표 (원형)", "report.md": "점검 기록표 (텍스트)"}.get(f.name, f.name)
            out.append({"name": label,
                        "file": f.name, "ext": f.suffix.lower().lstrip("."),
                        "kb": max(1, f.stat().st_size // 1024),
                        "p": "share/" + folder.replace("\\", "/") + "/" + f.name})
    except OSError:
        return out
    return out


def share_body(folder):
    """공유폴더 수집본의 성적서 소견 원문.

    body.html(상세분석내용 원본, <br> 로 줄이 나뉨)이 1순위, 없으면 record.json 의
    row.check_spec(같은 글이지만 줄바꿈이 없다). 공유폴더 왕복을 줄이려 캐시한다."""
    if not folder:
        return ""
    if folder in _BODY_CACHE:
        return _BODY_CACHE[folder]
    hit = bodies_for([folder]).get(folder)
    if hit:
        _BODY_CACHE[folder] = hit
        return hit
    root = _share_root()
    text = ""
    if root:
        d = root / folder
        try:
            f = d / "body.html"
            if f.is_file():
                h = f.read_text(encoding="utf-8", errors="replace")
                h = re.sub(r"(?i)<br\s*/?>", "\n", h)
                h = re.sub(r"(?i)</(p|div|li|tr)>", "\n", h)
                h = re.sub(r"<[^>]+>", "", h)
                text = _html.unescape(h).replace("\xa0", " ")
            if not text.strip():
                rec = d / "record.json"
                if rec.is_file():
                    row = (json.loads(rec.read_text(encoding="utf-8")) or {}).get("row") or {}
                    text = str(row.get("check_spec") or "")
        except (OSError, ValueError):
            text = ""
    text = re.sub(r"[ \t]+\n", "\n", text).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(_BODY_CACHE) > 2000:
        _BODY_CACHE.clear()
    _BODY_CACHE[folder] = text
    return text


def photos_for(tag, date):
    """그 설비·그 날짜 점검의 수집 사진 — 화면에 쓸 {name, p} 목록."""
    out = []
    for f in _photo_index().get((norm_tag(tag), str(date)[:10]), []):
        try:
            out.append({"name": f.name, "p": f.relative_to(ECMS_PHOTO_ROOT).as_posix()})
        except ValueError:
            continue
    return out


def photo_path(rel, images_only=True):
    """/ecms/photo·/ecms/file 이 넘긴 상대경로를 실제 파일로. 수집 폴더 밖이면 None."""
    rel = (rel or "").strip().replace("\\", "/")
    if not rel or rel.startswith("/"):
        return None
    base = ECMS_PHOTO_ROOT
    if rel.startswith("share/"):
        base, rel = _share_root(), rel[len("share/"):]
        if not base or not rel:
            return None
    f = (base / rel).resolve()
    root = base.resolve()
    if root not in f.parents or not f.is_file():
        return None
    if f.suffix.lower() not in (IMG_EXT if images_only else (IMG_EXT | DOC_EXT)):
        return None
    return f


def report_text_path(report_file):
    """성적서 PDF 이름에 대응하는 로컬 텍스트 파일. 없으면 None.

    eCMS 수집 파이프라인(webapp/ecms/fetch_pm_reports.py)이 PDF 본문을
    `<팀>_<설비>_<해시>.txt` 로 떨군다 — PDF 이름에서 '고정장치검사_' 접두어와
    확장자만 떼면 같은 이름이다."""
    name = (report_file or "").strip()
    if not name or "/" in name or "\\" in name:
        return None
    stem = re.sub(r"^고정장치검사_", "", name)
    stem = re.sub(r"\.pdf$", "", stem, flags=re.I)
    f = ECMS_TEXT_DIR / (stem + ".txt")
    return f if f.is_file() else None


def ecms_logs(tag, limit=200):
    ec = MOD.get("ecms_cache")
    if not (ec and ec.available()):
        return {"available": False, "rows": [], "stationary": []}
    rows = ecms_rows(tag)[:limit]
    out = []
    for r in rows:
        out.append({
            "date": r["check_date"], "plant": _dash(r["plant_nm"]), "machine": (r["machine_nm"] or "").strip(),
            "position": _dash(r["position"]), "item": _dash(r["pm_check_type"]),
            "check_type": _dash(r["check_type"]), "plan": _dash(r["check_plan"]),
            "state": _dash(r["check_state"]) or "(판정 없음)", "action": _dash(r["action_result"]),
            "checker": _dash(r["checker_name"]),
            "attachments": [x.strip() for x in (r["attached_files"] or "").split(",") if x.strip()]
                            if _dash(r["attached_files"]) else [],
            "report_file": _dash(r.get("report_file")), "text": _dash(r.get("report_text")),
            "photos": [],
        })
        # 소견 본문이 비었어도 로컬에 받아둔 성적서 텍스트가 있으면 "본문 보기" 를 걸어준다
        if not out[-1]["text"] and out[-1]["report_file"]:
            out[-1]["can_fetch"] = bool(report_text_path(out[-1]["report_file"]))
        # 사진·소견 원문은 수집본에서 — 공유폴더(월간 수집)가 본진, 로컬은 예전 일회성 수집분
        d, n = share_dir_for(out[-1]["machine"] or tag, out[-1]["date"],
                             r["position"], r["pm_check_type"])
        if d:
            out[-1]["photo_dir"], out[-1]["photo_n"] = d, n
        else:
            out[-1]["photos"] = photos_for(out[-1]["machine"] or tag, out[-1]["date"])
    need = {o["photo_dir"]: o for o in out if o.get("photo_dir") and not o["text"]}
    if need:
        for folder, body in bodies_for(list(need)).items():
            need[folder]["text"] = body
            need[folder]["text_source"] = "collected"
    st = [{
        "date": _dash(x.get("inspection_date")), "item": _dash(x.get("inspection_item")),
        "phenomenon": _dash(x.get("phenomenon_code")), "issue": _dash(x.get("issue")),
        "cause": _dash(x.get("cause")), "countermeasure": _dash(x.get("countermeasure")),
        "action": _dash(x.get("action_taken")), "status": _dash(x.get("completion_status")),
        "ncr_no": _dash(x.get("ncr_no")), "thickness_loss": _dash(x.get("thickness_loss_percent")),
    } for x in ec.stationary_rows(tag)]
    return {"available": True, "rows": out, "stationary": st,
            "meta": ec.meta()}


# ---------------------------------------------------------------- NCR
_SEC_HDR = re.compile(r"^\[\s*([^\]\n]{1,40}?)\s*\]\s*$", re.M)
_SEC_RESULT = re.compile(r"^(임시\s*조치|부분\s*조치|조치)\s*(결과|내용|사항|완료)?$")


def _result_sections(body):
    """NCR 전문에서 [조치결과]·[임시조치결과]·[부분조치결과]·[조치사항] 절만 모은다.

    ncr_body 의 sec_* 는 문제점·원인·대책까지라 조치결과는 전문(body)에서 다시 자른다.
    절 안의 '/' 만 있는 줄(서식의 빈 줄 표시)은 버린다. 여러 절이면 절 이름을 머리에 둔다."""
    text = str(body or "")
    if not text:
        return ""
    heads = list(_SEC_HDR.finditer(text))
    out = []
    for i, m in enumerate(heads):
        name = re.sub(r"\s+", "", m.group(1))
        if not _SEC_RESULT.match(m.group(1).strip()):
            continue
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        lines = [ln.strip() for ln in text[m.end():end].splitlines()]
        lines = [ln for ln in lines if ln and not re.fullmatch(r"[/\-–—·.]+", ln)]
        if lines:
            out.append(("" if name in ("조치결과", "조치사항", "조치내용", "조치완료") else f"[{name}]\n") + "\n".join(lines))
    return "\n".join(out).strip()


def _body_rows_for(tag):
    """ncr_body 에서 이 설비를 주설비·태그로 가진 문서 (문제점·원인·대책)."""
    if not NCR_BODY_DB.exists():
        return {}
    key = norm_tag(tag)
    out = {}
    try:
        with sqlite3.connect(str(NCR_BODY_DB)) as c:
            c.row_factory = sqlite3.Row
            for r in c.execute(
                    "SELECT document_key, relative_path, ncr_no, item_no, sec_issue, sec_cause, sec_plan, "
                    "       sec_title, drafter, drafted_at, inspection_date, prim_tags, tags, body "
                    "FROM ncr_body WHERE (' '||upper(prim_tags)||' ') LIKE ? OR (' '||upper(tags)||' ') LIKE ?",
                    (f"% {key} %", f"% {key} %")):
                out[r["document_key"]] = dict(r)
    except sqlite3.Error:
        pass
    return out


def _body_rows_by_folders(folders):
    """ncr_body 에서 '연도/폴더' 키로 직접 — 설비 태그가 안 붙은 문서(라인명·옛 번호)도 찾는다."""
    keys = [k for k in dict.fromkeys(folders or []) if k and "/" in k]
    if not keys or not NCR_BODY_DB.exists():
        return {}
    out = {}
    try:
        with sqlite3.connect(str(NCR_BODY_DB)) as c:
            c.row_factory = sqlite3.Row
            for k in keys:
                y, f = k.split("/", 1)
                for r in c.execute(
                        "SELECT document_key, relative_path, ncr_no, item_no, sec_issue, sec_cause, sec_plan, "
                        "       sec_title, drafter, drafted_at, inspection_date, prim_tags, tags, body "
                        "FROM ncr_body WHERE relative_path LIKE ? LIMIT 3", ("originals" + chr(92) + y + chr(92) + f + chr(92) + "%",)):
                    out[r["document_key"]] = dict(r)
    except sqlite3.Error:
        pass
    return out


def ncrs(tag):
    key = norm_tag(tag)
    live, archive = [], []
    # 1) 업무흐름 DB — 이 시스템에서 발행·추적하는 NCR (실시간 상태)
    sv = MOD.get("wf_service")
    if sv:
        try:
            for n in sv.ncrs(eq_id=tag):
                sec = n.get("sections")
                try:
                    sec = json.loads(sec) if isinstance(sec, str) and sec else (sec or {})
                except Exception:
                    sec = {}
                works = MOD["wf_db"].query("SELECT * FROM work WHERE ncr_id=? ORDER BY log_date DESC", (n["id"],)) \
                    if MOD.get("wf_db") else []
                live.append({**n, "sections": sec, "works": works, "source": "workflow"})
        except Exception:
            pass
    # 2) NCR 아카이브 — 미결 판정 (공유폴더가 닿을 때만)
    no = MOD.get("ncr_open")
    body = _body_rows_for(tag)
    dl = MOD.get("dm_link")
    mech = {}
    if dl and dl.available():
        try:
            for m in dl.for_equipment(tag)["mechanisms"]:
                for e in m["events"]:
                    mech.setdefault(e["core"], []).append({"id": m["id"], "title": m["title"],
                                                           "source": e["source"], "conf": e["conf"]})
        except Exception:
            pass
    seen_cores = set()
    if no:
        try:
            if no.available():
                for r in no.for_equipment(tag):
                    b = body.get(r.get("document_key")) or (r.get("body") if isinstance(r.get("body"), dict) else {}) or {}
                    archive.append({
                        "core": r.get("core"), "title": r.get("title"), "ncr_no": r.get("ncr_no") or _dash(b.get("ncr_no")),
                        "date": r.get("date"), "last_date": r.get("last_date"), "year": r.get("year"),
                        "owner": r.get("owner"), "status": r.get("status"), "verdict": r.get("verdict") or "",
                        "revisions": r.get("revisions"), "source_path": r.get("source_path"),
                        "document_key": r.get("document_key"), "files": [],
                        "issue": _dash(b.get("sec_issue")), "cause": _dash(b.get("sec_cause")), "plan": _dash(b.get("sec_plan")),
                        "result": _result_sections(b.get("body")),
                        "closed_by": _dash(r.get("closed_by")), "followup_n": r.get("followup_n") or 0,
                        "drafter": _dash(b.get("drafter")), "drafted_at": _dash(b.get("drafted_at")),
                        "mechanisms": mech.get(r.get("core"), []), "source": "archive",
                    })
                    seen_cores.add(r.get("core"))
        except Exception:
            pass
    # 3) 아카이브가 안 닿거나 미결이 아닌 건 — 손상기구 색인의 사건 목록으로 채운다 (완료·과거 건 포함)
    #    색인 사건은 문서키가 없어 본문·첨부가 비던 것 — ncr_body 의 relative_path
    #    ('originals\2025\0131_f76b0730\01_….mht') 에서 '연도/폴더' → 문서키를 되찾는다.
    #    제목 코어는 아카이브와 색인의 정규화가 달라('…외 2건' vs '…외 2건(251020)') 같은 문서가
    #    두 장 뜨므로 문서키로 겹침을 지운다.
    sa_mod = MOD.get("search_all")
    seen_dk = {a["document_key"] for a in archive if a.get("document_key")}
    folder2dk = {}
    for dk, x in body.items():
        parts = str(x.get("relative_path") or "").replace("/", "\\").split("\\")
        if len(parts) >= 3:
            folder2dk[f"{parts[1]}/{parts[2]}"] = dk
    if dl and dl.available():
        try:
            for m in dl.for_equipment(tag)["mechanisms"]:
                for e in m["events"]:
                    if e["core"] in seen_cores:
                        continue
                    missing = [k for k in e.get("folders", []) if k not in folder2dk]
                    if missing:                       # 태그 색인에 없는 문서는 폴더로 직접 찾는다
                        for dk, x in _body_rows_by_folders(missing).items():
                            body[dk] = x
                            parts = str(x.get("relative_path") or "").replace("/", "\\").split("\\")
                            if len(parts) >= 3:
                                folder2dk[f"{parts[1]}/{parts[2]}"] = dk
                    still = [k for k in e.get("folders", []) if k not in folder2dk]
                    if still and sa_mod and hasattr(sa_mod, "ncr_docs_by_folders"):
                        # ncr_body 에도 없는 문서(본문 추출이 아카이브보다 뒤처진 분) — 아카이브에서
                        # 문서키만 되찾아 첨부라도 연다
                        for k, dk in sa_mod.ncr_docs_by_folders(still).items():
                            folder2dk[k] = dk
                    dks = [folder2dk[k] for k in e.get("folders", []) if k in folder2dk]
                    if any(dk in seen_dk for dk in dks):
                        seen_cores.add(e["core"])
                        continue                      # 아카이브 카드가 이미 있는 문서
                    seen_cores.add(e["core"])
                    seen_dk.update(dks)
                    # 본문 — 되찾은 문서키의 행(가장 긴 것), 없으면 제목 코어 대조(옛 방식)
                    b = max((body[dk] for dk in dks), default=None,
                            key=lambda x: len(_dash(x.get("sec_issue"))) + len(_dash(x.get("sec_plan")))) or                         next((x for x in body.values() if norm_tag(_dash(x.get("sec_title")))[:20] and
                              norm_tag(_dash(x.get("sec_title")))[:20] in norm_tag(e["title"])), {})
                    archive.append({
                        "core": e["core"], "title": e["title"], "ncr_no": _dash(b.get("ncr_no")),
                        "date": e["date"], "last_date": e["date"], "year": e["date"][:4],
                        "owner": "", "status": "조치완료" if "조치완료" in e["title"] else "", "verdict": "",
                        "revisions": e["n_docs"], "source_path": "",
                        "document_key": dks[0] if dks else b.get("document_key") or "", "files": [],
                        "issue": _dash(b.get("sec_issue")), "cause": _dash(b.get("sec_cause")), "plan": _dash(b.get("sec_plan")),
                        "result": _result_sections(b.get("body")), "closed_by": "", "followup_n": 0,
                        "drafter": _dash(b.get("drafter")), "drafted_at": _dash(b.get("drafted_at")),
                        "mechanisms": mech.get(e["core"], []), "source": "index",
                    })
        except Exception:
            pass
    # 4) eCMS '고정기계 검사이력' — 문제점·원인·대책이 적힌 별도 대장. NCR 번호가 붙은 건은
    #    위 카드와 같은 사건이라 빼고, 번호 없는 건(NCR 없이 처리한 지적)만 카드로 더한다.
    ec = MOD.get("ecms_cache")
    if ec and ec.available():
        try:
            have_no = {norm_tag(x.get("ncr_no")) for x in live + archive if _dash(x.get("ncr_no"))}
            have_issue = {norm_tag(_dash(x.get("issue")))[:40] for x in archive if _dash(x.get("issue"))}
            for x in ec.stationary_rows(tag):
                no = norm_tag(_dash(x.get("ncr_no")))
                issue = _dash(x.get("issue"))
                if (no and no in have_no) or (issue and norm_tag(issue)[:40] in have_issue):
                    continue
                d = _dash(x.get("inspection_date"))
                first = issue.splitlines()[0][:80] if issue else f"{_dash(x.get('inspection_item'))} 지적사항"
                archive.append({
                    "core": "", "title": first, "ncr_no": _dash(x.get("ncr_no")),
                    "date": d, "last_date": _dash(x.get("action_date")) or d,
                    "year": d[:4], "owner": "", "status": _dash(x.get("completion_status")), "verdict": "",
                    "revisions": 1, "source_path": "", "document_key": "", "files": [],
                    "issue": issue, "cause": _dash(x.get("cause")), "plan": _dash(x.get("countermeasure")),
                    "action": _dash(x.get("action_taken")), "result": _dash(x.get("action_taken")),
                    "closed_by": "", "followup_n": 0, "phenomenon": _dash(x.get("phenomenon_code")),
                    "leak": _dash(x.get("leak_status")) == "O", "item": _dash(x.get("inspection_item")),
                    "drafter": "", "drafted_at": "", "mechanisms": [], "source": "ecms_hist",
                })
        except Exception:
            pass
    # 원문 첨부 — 문서키로 한 번에 받아 붙인다 (공유폴더라 건별 질의는 느리다)
    sa = MOD.get("search_all")
    if sa and hasattr(sa, "ncr_files_many"):
        try:
            files = sa.ncr_files_many([a.get("document_key") for a in archive])
            for a in archive:
                a["files"] = files.get(a.get("document_key")) or []
        except Exception:
            pass
    archive.sort(key=lambda x: x.get("last_date") or x.get("date") or "", reverse=True)
    return {"live": live, "archive": archive,
            "archive_available": bool(no and no.available()),
            "index_available": bool(dl and dl.available())}


# ---------------------------------------------------------------- MAPS
def maps(tag):
    sa = MOD.get("search_all")
    if not sa or not sa.maps_available():
        return {"available": False, "total": 0, "rows": []}
    r = sa.search_maps(tag)
    rows = [{
        "insnr": x.get("insnr"), "equnr": x.get("equnr"), "team": x.get("ktext"), "kind": x.get("eartx"),
        "purpose": x.get("inspur"),                     # 보고서 제목(검사 목적) — 종전에 팀명을 제목 자리에 넣고 있었다
        "date": x.get("insdt"), "group": x.get("insgbtx"), "period": x.get("inspertx"),
        "item": x.get("pmitmtx"), "method": x.get("insmedtx"),
        "finding": x.get("proyntx"),                    # 문제있음/문제없음
        "status": x.get("actsttx"),                     # 완료/임시조치/경향관리
        "next": x.get("nexpertx"), "repair": x.get("pmgbtx"),
        "files": x.get("files") or [],
    } for x in r.get("rows", [])]
    # 본문 요약 — extract_maps_text.py 가 Word 로 뽑아 둔 것
    texts = maps_texts([f["id"] for row in rows for f in row["files"]])
    for row in rows:
        for f in row["files"]:
            f["summary"] = texts.get(f["id"])
    pending = sum(1 for row in rows for f in row["files"]
                  if f["summary"] is None and str(f.get("original_name") or "").lower().endswith((".docx", ".doc")))
    return {"available": True, "total": r.get("total", len(rows)), "rows": rows, "pending": pending}


MAPS_TEXT_DB = HERE / "data" / "fms_maps_text.sqlite"


def maps_texts(att_ids):
    """추출해 둔 MAPS 보고서 요약 {att_id: {title, head, rows, chars, err}}."""
    ids = [i for i in dict.fromkeys(att_ids or []) if i is not None]
    if not ids or not MAPS_TEXT_DB.is_file():
        return {}
    out = {}
    try:
        with sqlite3.connect(MAPS_TEXT_DB.as_uri() + "?mode=ro", uri=True, timeout=5) as c:
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                for att_id, title, head, summary, chars, err in c.execute(
                        "SELECT att_id, title, head, summary, chars, err FROM maps_text WHERE att_id IN (%s)"
                        % ",".join("?" * len(chunk)), chunk):
                    try:
                        out[att_id] = {"title": title, "head": json.loads(head or "{}"),
                                       "rows": json.loads(summary or "[]"), "chars": chars, "err": err or ""}
                    except ValueError:
                        out[att_id] = {"title": title, "head": {}, "rows": [], "chars": chars, "err": err or ""}
    except sqlite3.Error:
        return out
    return out


# ---------------------------------------------------------------- Damage Mechanism
def damage(tag):
    out = {"linked": [], "live": None, "engine_available": bool(KB)}
    dl = MOD.get("dm_link")
    if dl and dl.available():
        try:
            out["linked"] = dl.for_equipment(tag)["mechanisms"]
        except Exception:
            pass
    # 최근 소견으로 즉석 판정 — 성적서 본문 > 고정기계 이력 문제점 > NCR 본문 문제점 순으로 있는 것을 쓴다
    text, src = "", ""
    ec = MOD.get("ecms_cache")
    if ec and ec.available():
        for r in ecms_rows(tag):
            if _dash(r.get("report_text")) and _dash(r["check_state"]) in ("조치필요", "이상", "경향관리", "주의"):
                text, src = r["report_text"], f"eCMS 성적서 {r['check_date']}"
                break
        if not text:
            for x in ec.stationary_rows(tag):
                if _dash(x.get("issue")):
                    text, src = " ".join(_dash(x.get(k)) for k in ("issue", "cause")), f"고정기계 이력 {_dash(x.get('inspection_date'))}"
                    break
    if not text:
        for b in _body_rows_for(tag).values():
            if _dash(b.get("sec_issue")):
                text, src = b["sec_issue"], f"NCR 본문 {_dash(b.get('inspection_date')) or _dash(b.get('drafted_at'))}"
                break
    if text and KB and MOD.get("dm"):
        eq = equipment_basic(tag)
        case = {"tag": tag, "text": text, "equipment": [], "materials": [], "fluids": [],
                "temp_c": _num(eq.get("op_temp")), "pressure": eq.get("op_press") or None, "year": None, "photos": []}
        try:
            res = MOD["dm"].screen(case, kb=KB, top=5)
            out["live"] = {
                "source": src, "text": text[:600],
                "candidates": [{"id": c["id"], "title": c["title_ko"], "score": c["score"], "confidence": c["confidence"],
                                "summary": c["summary_ko"], "evidence": c["evidence"][:4], "key_points": c["key_points"][:2]}
                               for c in res["candidates"][:3]],
                "excluded": [{"id": e["id"], "title": e["title_ko"], "reason": e["reason"]} for e in res["excluded"][:3]],
                "next_checks": res.get("next_checks", {}),
            }
        except Exception as e:
            out["live"] = {"source": src, "error": str(e)}
    return out


def _num(v):
    try:
        return float(str(v).replace("℃", "").strip())
    except (TypeError, ValueError):
        return None


def equipment_basic(tag):
    ec = MOD.get("ecms_cache")
    st = ec.stationary_rows(tag) if ec and ec.available() else []
    s = st[0] if st else {}
    ej = _equipment_json(tag)
    dd = (ej or {}).get("design_data", {}) if ej else {}
    return {"material": _dash(s.get("material")) or _dash(dd.get("material")),
            "op_temp": _dash(s.get("operating_temp_c")) or _dash(dd.get("oper_temp")),
            "op_press": _dash(s.get("operating_pressure")) or _dash(dd.get("oper_pressure")),
            "fluid": _dash(s.get("fluid")) or _dash(dd.get("fluid"))}


# ---------------------------------------------------------------- RBI (미연동)
def rbi(tag):
    """API 581 평가는 이 시스템에 없다. 등급을 지어내지 않고 평가에 쓰일 입력 참고값만 모아 준다."""
    n = ncrs(tag)
    d = damage(tag)
    e = ecms_logs(tag)
    bad = [r for r in e["rows"] if r["state"] in ("조치필요", "이상")]
    return {
        "available": False,
        "reason": "API 581 RBI 평가 데이터(PoF/CoF)가 연동된 원본에 없습니다. 등급은 표시하지 않습니다.",
        "inputs": {
            "ncr_events": len(n["archive"]) + len(n["live"]),
            "ncr_open": sum(1 for x in n["live"] if x.get("status") != "조치완료")
                        + sum(1 for x in n["archive"] if x.get("verdict") in OPEN_VERDICTS),
            "mechanisms": [{"id": m["id"], "title": m["title"], "confirmed": m["n_confirmed"], "estimated": m["n_estimated"]}
                           for m in d["linked"][:5]],
            "ecms_bad_count": len(bad), "ecms_last_bad": bad[0]["date"] if bad else "",
            "ecms_total": len(e["rows"]),
            **equipment_basic(tag),
        },
    }


# ---------------------------------------------------------------- 검색 / 헤더
def search(q, limit=15):
    out, seen = [], set()
    ec = MOD.get("ecms_cache")
    if ec and ec.available():
        for r in ec.find_equipment(q, limit=limit):
            k = norm_tag(r["id"])
            if k in seen:
                continue
            seen.add(k)
            kind, _ = _eq_type(r["id"])
            out.append({"id": r["id"], "plant": _plant_group(r.get("plant")), "n": r.get("n"),
                        "last": r.get("last_date"), "type": kind, "fixed": bool(r.get("is_fixed"))})
    if len(out) < limit:
        for r in master_search(q, limit=limit):
            k = norm_tag(r["tag"])
            if k in seen:
                continue
            seen.add(k)
            out.append({"id": r["tag"], "plant": _plant_group(r.get("plant")) or r.get("plant") or "", "n": 0,
                        "last": "", "type": _eq_type(r["tag"])[0] or master_kind(r), "fixed": None,
                        "desc": r.get("description") or ""})
    sa = MOD.get("search_all")
    if sa and len(out) < limit:
        try:
            for t in sa.suggest(q, limit=limit):
                k = norm_tag(t)
                if k not in seen:
                    seen.add(k)
                    out.append({"id": t, "plant": "", "n": 0, "last": "", "type": "", "fixed": None})
        except Exception:
            pass
    return out[:limit]


def header():
    cfg = config()
    plants = []
    eb = MOD.get("ecms_browse")
    if eb and eb.available():
        try:
            plants = [p["k"] for p in eb.browse(limit=1)["facets"]["plants"]]
        except Exception:
            plants = []
    alarms, open_ncr, urgent = [], 0, 0
    if MOD.get("wf_service"):
        try:
            alarms = MOD["wf_service"].open_alarms()
            ncr_open = MOD["wf_service"].ncrs(open_only=True)
            open_ncr = len(ncr_open)
            urgent = sum(1 for n in ncr_open if n.get("urgency") == "긴급")
        except Exception:
            pass
    ta = None
    if cfg.get("ta_date"):
        try:
            d = _dt.date.fromisoformat(cfg["ta_date"])
            ta = {"label": cfg.get("ta_label") or f"{d.year} T/A", "date": cfg["ta_date"],
                  "d_day": (d - _dt.date.today()).days}
        except ValueError:
            ta = None
    return {"plants": plants, "default_plant": cfg.get("default_plant", ""),
            "user": cfg.get("user", {"name": "곽승현", "title": "프로", "dept": "설비검사팀 · 엔지니어"}),
            "ta": ta, "alarms": len(alarms), "ncr_open": open_ncr, "ncr_urgent": urgent,
            "status": status_map(), "version": cfg.get("version", "FMS 1.0")}


def default_tag():
    """처음 열 때 보여줄 설비 — 설정값 > 최근 eCMS 조치필요 설비 > equipment.json 첫 설비."""
    cfg = config()
    if cfg.get("default_tag"):
        return cfg["default_tag"]
    eb = MOD.get("ecms_browse")
    if eb and eb.available():
        try:
            # 순수 숫자(SAP 설비번호)·배관은 첫 화면으로 어울리지 않는다 — 태그가 있는 설비를 고른다
            for r in eb.browse(state="조치필요", limit=200)["rows"]:
                m = r["machine"]
                if not m.strip().isdigit() and r["type"] not in ("배관", "구조물·기타", "미분류") and "-" in m:
                    return m
        except Exception:
            pass
    try:
        d = json.load(open(EQUIPMENT_JSON, encoding="utf-8"))
        return d["equipments"][0]["id"]
    except Exception:
        return ""


# ---------------------------------------------------------------- 요약창 3개
def summary_equipment():
    eb = MOD.get("ecms_browse")
    if not (eb and eb.available()):
        return {"available": False}
    rows = eb._rows()
    by_type, by_plant, machines = Counter(), Counter(), {}
    for r in rows:
        machines.setdefault(r["machine_key"], r["type"])
    for k, t in machines.items():
        by_type[t] += 1
    for r in rows:
        by_plant[r["plant"]] += 1
    types = [{"k": k, "n": n} for k, n in by_type.most_common()]
    recent_bad = [r for r in rows if r["state"] in ("조치필요", "이상")][:8]
    return {"available": True, "total_machines": len(machines), "total_rows": len(rows),
            "by_type": types, "by_plant": [{"k": k, "n": n} for k, n in by_plant.most_common()],
            "recent_bad": recent_bad,
            "edison_files": len(list(EDISON_DIR.glob("*"))) if EDISON_DIR.exists() else 0,
            "cache": eb.meta()}


def summary_task():
    an, sv, db = MOD.get("wf_analysis"), MOD.get("wf_service"), MOD.get("wf_db")
    if not (an and sv and db):
        return {"available": False}
    try:
        d = an.dashboard()
        year = _dt.date.today().year
        plans_year = db.query("SELECT status, count(*) n FROM plan WHERE plan_date LIKE ? GROUP BY status", (f"{year}-%",))
        pc = {p["status"]: p["n"] for p in plans_year}
        total = sum(pc.values())
        open_ncr = sv.ncrs(open_only=True)
        eb = MOD.get("ecms_browse")
        today_rows = 0
        if eb and eb.available():
            today = _dt.date.today().isoformat()
            today_rows = sum(1 for r in eb._rows() if r["date"] == today)
        return {"available": True, "today": d["today"],
                "plan": {"year": year, "total": total, "done": pc.get("실시", 0), "planned": pc.get("계획", 0),
                         "rate": round(100 * pc.get("실시", 0) / total, 1) if total else None,
                         "week": len(d["plan_week"]), "overdue": len(d["plan_overdue"])},
                "ncr": {"open": d["ncr_open"], "urgent": d["ncr_urgent"], "overdue": d["ncr_overdue"],
                        "total": d["ncr_total"], "closed": d["ncr_closed"],
                        "list": [{"ncr_no": n.get("ncr_no"), "eq_id": n.get("eq_id"), "title": n.get("title"),
                                  "status": n.get("status"), "urgency": n.get("urgency"), "due": n.get("due_date")}
                                 for n in open_ncr[:8]]},
                "alarms": [{"kind": a.get("kind"), "eq_id": a.get("eq_id"), "due": a.get("due_date"), "message": a.get("message")}
                           for a in d["alarms"][:8]],
                "ecms_today": today_rows,
                "recent_work": d["recent_work"][:6]}
    except Exception as e:
        return {"available": False, "error": str(e)}


def summary_ai():
    out = {"available": True}
    eb = MOD.get("ecms_browse")
    if eb and eb.available():
        rows = eb._rows()
        cutoff = (_dt.date.today() - _dt.timedelta(days=30)).isoformat()
        bad = [r for r in rows if r["state"] in ("조치필요", "이상") and r["date"] >= cutoff]
        by_machine = Counter(r["machine"] for r in bad)
        out["trouble"] = {"since": cutoff, "n": len(bad), "machines": len(by_machine),
                          "top": [{"machine": m, "n": n, "plant": next((r["plant"] for r in bad if r["machine"] == m), ""),
                                   "type": next((r["type"] for r in bad if r["machine"] == m), "")}
                                  for m, n in by_machine.most_common(8)]}
    an = MOD.get("wf_analysis")
    if an:
        try:
            out["weak"] = an.weak_equipment()[:8]
        except Exception:
            out["weak"] = []
    dl = MOD.get("dm_link")
    if dl and dl.available():
        try:
            m = dl.mechanisms()
            out["mechanisms"] = m["mechanisms"][:10]
            out["mech_totals"] = m["totals"]
        except Exception:
            pass
    out["engine"] = {"available": bool(KB), "kb": len(KB),
                     "note": "판정 엔진은 규칙 기반(API 571 하드 게이트 + 점수)이며 검사원 판단 대조 1순위 일치 63.6%. 학습 모델이 아니다."}
    return out


# ---------------------------------------------------------------- 쓰기 — 업무흐름 DB 에만 쓴다 (사내 eCMS·MAPS 원본에는 쓰지 않는다)
def add_field_log(data):
    sv = MOD.get("wf_service")
    if not sv:
        raise RuntimeError("업무흐름 모듈 없음")
    eq = equipment_basic(data.get("eq_id", ""))
    rec = {
        "eq_id": data.get("eq_id"), "eq_name": data.get("eq_name") or "", "plant": data.get("plant") or "",
        "insp_date": data.get("insp_date") or _dt.date.today().isoformat(),
        "method": ", ".join(data.get("methods") or []) or data.get("method") or "",
        "part": data.get("part") or "", "finding": data.get("finding") or "",
        "judgement": data.get("judgement") or "", "material": eq.get("material"),
        "temperature": eq.get("op_temp"), "pressure": eq.get("op_press"), "service": eq.get("fluid"),
        "inspector": data.get("inspector") or "", "source": "FMS 점검일지",
    }
    for k in ("t_now", "t_min", "t_nom", "t_prev"):
        if data.get(k) not in (None, ""):
            rec[k] = _num(data[k])
    return sv.add_result(rec)


def add_report_record(data):
    sv = MOD.get("wf_service")
    if not sv:
        raise RuntimeError("업무흐름 모듈 없음")
    rec = {
        "eq_id": data.get("eq_id"), "eq_name": data.get("eq_name") or "", "plant": data.get("plant") or "",
        "insp_date": data.get("insp_date") or _dt.date.today().isoformat(),
        "method": data.get("kind") or "", "part": "종합 검사보고서",
        "finding": data.get("summary") or "", "judgement": data.get("verdict") or "",
        "inspector": data.get("inspector") or "", "source": "FMS 보고서 기록",
    }
    return sv.add_result(rec)


def ncr_draft(inp):
    nd = MOD.get("ncr_draft")
    if not nd:
        raise RuntimeError("NCR 초안 모듈 없음")
    return nd.build(inp, kb=KB or None)


def issue_ncr(data):
    sv = MOD.get("wf_service")
    if not sv:
        raise RuntimeError("업무흐름 모듈 없음")
    return sv.issue_ncr(data)
