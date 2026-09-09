import sqlite3
import subprocess
import os
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

app = FastAPI()

MAPS_DB = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities\maps_inspection_reports\database\maps_inspection_reports.sqlite"
NCR_DB  = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities\mydrive_NCR\database\ncr_archive.sqlite"
MAPS_BASE = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities\maps_inspection_reports"
NCR_BASE  = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities\mydrive_NCR"

# eCMS 일일점검 이력 — 로컬 캐시. tools/build_ecms_cache.py 로 만든다.
# 사내 Databricks 를 앱에서 직접 조회할 수단이 없어 캐시를 둔다.
# 파일이 없으면 eCMS 구역만 비활성으로 나가고 MAPS/NCR 은 그대로 동작한다.
ECMS_DB = str(Path(__file__).parent / "data" / "ecms_daily.sqlite")

# 설비 하나에 점검이력이 수백 건인 경우가 있어(윤활 분석은 주 단위) 화면에는 최근 것만 싣는다.
ECMS_ROW_LIMIT = 400


def maps_conn():
    return sqlite3.connect(MAPS_DB)


def ncr_conn():
    return sqlite3.connect(NCR_DB)


def ecms_available():
    return os.path.exists(ECMS_DB)


def ecms_conn():
    conn = sqlite3.connect(ECMS_DB)
    conn.row_factory = sqlite3.Row
    return conn


def ecms_meta():
    if not ecms_available():
        return {}
    with ecms_conn() as conn:
        return {r["k"]: r["v"] for r in conn.execute("SELECT k, v FROM meta")}


def search_ecms(q):
    """설비명(machine_nm) 또는 점검위치(position)로 eCMS 일일점검 이력 조회.

    설비명에 앞뒤 공백이 섞인 행이 있어 machine_key(공백제거·대문자)로 맞춘다.
    점검위치에도 설비태그가 들어가는 경우가 있어(예: 'E1-LV115-3→FA1125 연결배관')
    함께 본다."""
    if not ecms_available():
        return {"available": False, "total": 0, "rows": [], "summary": []}

    like_key = f"%{q.strip().upper()}%"
    like_raw = f"%{q.strip()}%"
    where = "(machine_key LIKE ? OR position LIKE ? OR plant_nm LIKE ?)"
    args = (like_key, like_raw, like_raw)

    with ecms_conn() as conn:
        total = conn.execute(
            f"SELECT count(*) FROM ecms_inspections WHERE {where}", args
        ).fetchone()[0]

        rows = conn.execute(
            f"""SELECT check_date, plant_nm, machine_nm, position, pm_check_type,
                       check_type, check_plan, check_state, action_result,
                       ncr_check_yn, checker_name, attached_files,
                       report_file, is_fixed
                FROM ecms_inspections
                WHERE {where}
                ORDER BY check_date DESC, machine_nm
                LIMIT {ECMS_ROW_LIMIT}""",
            args,
        ).fetchall()

        summary = conn.execute(
            f"""SELECT check_state, count(*) AS cnt
                FROM ecms_inspections WHERE {where}
                GROUP BY check_state ORDER BY cnt DESC""",
            args,
        ).fetchall()

    return {
        "available": True,
        "total": total,
        "shown": len(rows),
        "rows": [dict(r) for r in rows],
        "summary": [dict(s) for s in summary],
    }


def search_stationary(q):
    """정치기계(고정기계) 검사이력 — 문제점·원인·대책·NCR번호가 들어 있는 이력.

    eCMS 일일점검이 '언제 무엇을 점검해 어떤 판정이 났는가' 라면 이쪽은
    '무엇이 문제였고 왜 그랬고 어떻게 조치했는가' 다. 두 이력은 겹치지 않는다."""
    if not ecms_available():
        return {"available": False, "total": 0, "rows": []}

    like_key = f"%{q.strip().upper()}%"
    like_raw = f"%{q.strip()}%"
    where = "(equipment_key LIKE ? OR issue LIKE ? OR ncr_no LIKE ?)"
    args = (like_key, like_raw, like_raw)

    with ecms_conn() as conn:
        try:
            total = conn.execute(
                f"SELECT count(*) FROM stationary_pm WHERE {where}", args
            ).fetchone()[0]
            rows = conn.execute(
                f"""SELECT inspection_date, factory, sub_factory, equipment_id,
                           equipment_type, material, fluid, operating_temp_c,
                           operating_pressure, inspection_item, inspection_type,
                           issue, thickness_loss_percent, phenomenon_code, leak_status,
                           cause, countermeasure, action_taken, action_date,
                           completion_status, ncr_issued, ncr_no, equipment_grade
                    FROM stationary_pm
                    WHERE {where}
                    ORDER BY inspection_date DESC
                    LIMIT 60""",
                args,
            ).fetchall()
        except sqlite3.OperationalError:
            # 예전 스키마로 만든 캐시 — 테이블이 없다
            return {"available": False, "total": 0, "rows": []}

    return {"available": True, "total": total, "shown": len(rows),
            "rows": [dict(r) for r in rows]}


@app.get("/api/search")
def search_equipment(q: str = Query(..., min_length=1)):
    """설비번호로 MAPS 검사이력 + NCR 이력 통합 조회"""
    keyword = f"%{q}%"

    # MAPS 검사이력
    with maps_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT r.insnr, r.equnr, r.ktext, r.eartx, r.insdt,
                   r.insgbtx, r.inspertx, r.actsttx, r.pmitmtx,
                   COUNT(a.id) as file_count
            FROM inspection_reports r
            LEFT JOIN attachments a ON r.insnr = a.insnr
            WHERE r.equnr LIKE ? OR r.ktext LIKE ?
            GROUP BY r.insnr
            ORDER BY r.insdt DESC
            """,
            (keyword, keyword)
        ).fetchall()
        inspections = [dict(r) for r in rows]

    # 각 검사에 첨부파일 목록 추가
    with maps_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for ins in inspections:
            files = cur.execute(
                "SELECT id, original_name, relative_path FROM attachments WHERE insnr = ?",
                (ins["insnr"],)
            ).fetchall()
            ins["files"] = [dict(f) for f in files]

    # NCR 이력
    with ncr_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT DISTINCT n.document_key, n.year, n.title,
                   n.document_date, n.status, n.owner,
                   e.equipment_tag
            FROM ncr_documents n
            LEFT JOIN equipment_mentions e ON n.document_key = e.document_key
            WHERE e.equipment_tag LIKE ? OR n.title LIKE ?
            ORDER BY n.document_date DESC
            """,
            (keyword, keyword)
        ).fetchall()
        ncrs = [dict(r) for r in rows]

    # NCR 첨부파일
    with ncr_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for ncr in ncrs:
            files = cur.execute(
                "SELECT id, original_name, relative_path FROM attachments WHERE document_key = ?",
                (ncr["document_key"],)
            ).fetchall()
            ncr["files"] = [dict(f) for f in files]

    # eCMS 일일점검 이력 + 정치기계 검사이력
    ecms = search_ecms(q)
    stationary = search_stationary(q)

    return {
        "query": q,
        "inspection_count": len(inspections),
        "ncr_count": len(ncrs),
        "ecms_count": ecms["total"],
        "stationary_count": stationary["total"],
        "inspections": inspections,
        "ncrs": ncrs,
        "ecms": ecms,
        "stationary": stationary,
    }


@app.get("/api/autocomplete")
def autocomplete(q: str = Query(..., min_length=1)):
    """설비번호 자동완성"""
    keyword = f"%{q}%"
    results = set()

    with maps_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT equnr FROM inspection_reports WHERE equnr LIKE ? LIMIT 20",
            (keyword,)
        ).fetchall()
        results.update(r[0] for r in rows if r[0])

    with ncr_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT equipment_tag FROM equipment_mentions WHERE equipment_tag LIKE ? LIMIT 20",
            (keyword,)
        ).fetchall()
        results.update(r[0] for r in rows if r[0])

    # eCMS 에만 있는 설비도 있다 (MAPS 미등재 설비, SAP 설비번호 표기 등)
    if ecms_available():
        with ecms_conn() as conn:
            rows = conn.execute(
                "SELECT DISTINCT trim(machine_nm) FROM ecms_inspections "
                "WHERE machine_key LIKE ? LIMIT 20",
                (f"%{q.strip().upper()}%",)
            ).fetchall()
            results.update(r[0] for r in rows if r[0])

    return sorted(results)[:20]


@app.get("/api/open-file")
def open_file(source: str, path: str):
    """파일을 Windows에서 직접 열기"""
    if source == "maps":
        full_path = os.path.join(MAPS_BASE, path)
    elif source == "ncr":
        full_path = os.path.join(NCR_BASE, path)
    else:
        return JSONResponse({"error": "unknown source"}, status_code=400)

    full_path = os.path.normpath(full_path)

    if not os.path.exists(full_path):
        return JSONResponse({"error": "파일을 찾을 수 없습니다", "path": full_path}, status_code=404)

    subprocess.Popen(["explorer", full_path])
    return {"ok": True, "path": full_path}


@app.get("/api/stats")
def get_stats():
    """전체 통계"""
    with maps_conn() as conn:
        total_maps = conn.execute("SELECT COUNT(*) FROM inspection_reports").fetchone()[0]
        total_files = conn.execute("SELECT COUNT(*) FROM attachments").fetchone()[0]
        equip_types = conn.execute(
            "SELECT eartx, COUNT(*) as cnt FROM inspection_reports GROUP BY eartx ORDER BY cnt DESC LIMIT 5"
        ).fetchall()

    with ncr_conn() as conn:
        total_ncr = conn.execute("SELECT COUNT(*) FROM ncr_documents").fetchone()[0]
        status_dist = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM ncr_documents GROUP BY status ORDER BY cnt DESC"
        ).fetchall()

    meta = ecms_meta()
    return {
        "maps_total": total_maps,
        "maps_files": total_files,
        "ncr_total": total_ncr,
        "equip_types": [{"type": r[0], "count": r[1]} for r in equip_types],
        "ncr_status": [{"status": r[0], "count": r[1]} for r in status_dist],
        "ecms_available": ecms_available(),
        "ecms_total": int(meta.get("row_count", 0)),
        "ecms_fixed": int(meta.get("fixed_count", 0)),
        "ecms_stationary": int(meta.get("stationary_count", 0)),
        "ecms_date_max": meta.get("date_max", ""),
        "ecms_extracted_at": meta.get("extracted_at", ""),
    }


@app.middleware("http")
async def no_store(request, call_next):
    """화면 파일을 브라우저가 캐시하지 못하게 한다.

    index.html 을 고쳐도 브라우저가 옛 버전을 계속 띄우는 사고가 반복됐다.
    로컬 전용 앱이라 캐시로 얻을 이득이 없으므로 HTML·API 는 항상 새로 받게 한다."""
    resp = await call_next(request)
    ctype = resp.headers.get("content-type", "")
    if "text/html" in ctype or request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
    return resp


STATIC_DIR = Path(__file__).parent / "static"


@app.get("/api/version")
def version():
    """화면이 최신인지 확인하는 용도. 통계바 오른쪽에 표시된다."""
    f = STATIC_DIR / "index.html"
    ts = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if f.exists() else "?"
    return {"ui_built": ts, "ecms_wired": True}


app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
