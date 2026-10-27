"""설비번호 통합검색 — eCMS · MAPS · NCR 을 한 번에 조회한다.

MAPS 검사이력(15,042건 + 첨부 17,958개)과 NCR 문서(9,221건)는 부서 공유폴더의
SQLite 에 있고, eCMS 는 로컬 캐시(ecms_cache)에 있다. 세 곳을 같은 설비번호로
훑어 한 화면에 합친다.

공유폴더 SQLite 는 읽기전용(mode=ro)으로만 연다. 네트워크 경로라 느릴 수 있어
호출부에서 실패를 흡수한다 — 한 곳이 안 되어도 나머지는 나온다.
"""
import os
import sqlite3

# 부서 공유폴더. 경로가 바뀌면 여기만 고친다.
BASE = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities"
MAPS_DB = os.path.join(BASE, "maps_inspection_reports", "database",
                       "maps_inspection_reports.sqlite")
NCR_DB = os.path.join(BASE, "mydrive_NCR", "database", "ncr_archive.sqlite")
MAPS_BASE = os.path.join(BASE, "maps_inspection_reports")
NCR_BASE = os.path.join(BASE, "mydrive_NCR")

LIMIT = 200


def _ro(path):
    """공유폴더 SQLite 연결.

    sqlite 의 URI 방식(file:...?mode=ro)은 UNC 경로(\\\\daesan\\...)를 못 연다
    — 'invalid uri authority' 로 실패한다. 그래서 평범한 경로로 연결하고,
    쿼리를 SELECT 로만 제한하는 것으로 읽기전용을 지킨다."""
    c = sqlite3.connect(path, timeout=8)
    c.row_factory = sqlite3.Row
    return c


def maps_available():
    return os.path.exists(MAPS_DB)


def ncr_available():
    return os.path.exists(NCR_DB)


def search_maps(q):
    """MAPS 검사이력 + 첨부파일. 설비번호 또는 보고서 제목으로 찾는다."""
    if not maps_available() or not q.strip():
        return {"available": False, "total": 0, "rows": []}
    like = "%%%s%%" % q.strip()
    try:
        with _ro(MAPS_DB) as c:
            total = c.execute(
                "SELECT count(*) FROM inspection_reports WHERE equnr LIKE ? OR ktext LIKE ?",
                (like, like)).fetchone()[0]
            rows = [dict(r) for r in c.execute(
                """SELECT r.insnr, r.equnr, r.ktext, r.eartx, r.insdt,
                          r.insgbtx, r.inspertx, r.actsttx, r.pmitmtx,
                          r.inspur, r.proyntx, r.insmedtx, r.nexpertx, r.pmgbtx,
                          count(a.id) AS file_count
                   FROM inspection_reports r
                   LEFT JOIN attachments a ON r.insnr = a.insnr
                   WHERE r.equnr LIKE ? OR r.ktext LIKE ?
                   GROUP BY r.insnr
                   ORDER BY r.insdt DESC
                   LIMIT ?""", (like, like, LIMIT))]
            for row in rows:
                row["files"] = [dict(f) for f in c.execute(
                    "SELECT id, original_name, relative_path FROM attachments WHERE insnr = ?",
                    (row["insnr"],))]
        return {"available": True, "total": total, "shown": len(rows), "rows": rows}
    except sqlite3.Error as e:
        return {"available": False, "total": 0, "rows": [], "error": str(e)}


def search_ncr(q):
    """NCR 문서. 설비태그 언급 또는 제목으로 찾는다."""
    if not ncr_available() or not q.strip():
        return {"available": False, "total": 0, "rows": []}
    like = "%%%s%%" % q.strip()
    try:
        with _ro(NCR_DB) as c:
            rows = [dict(r) for r in c.execute(
                """SELECT DISTINCT n.document_key, n.year, n.title, n.document_date,
                          n.status, n.owner, e.equipment_tag
                   FROM ncr_documents n
                   LEFT JOIN equipment_mentions e ON n.document_key = e.document_key
                   WHERE e.equipment_tag LIKE ? OR n.title LIKE ?
                   ORDER BY n.document_date DESC
                   LIMIT ?""", (like, like, LIMIT))]
            for row in rows:
                row["files"] = [dict(f) for f in c.execute(
                    "SELECT id, original_name, relative_path FROM attachments "
                    "WHERE document_key = ?", (row["document_key"],))]
        return {"available": True, "total": len(rows), "shown": len(rows), "rows": rows}
    except sqlite3.Error as e:
        return {"available": False, "total": 0, "rows": [], "error": str(e)}


def suggest(q, limit=20):
    """설비번호 자동완성 — 세 곳에서 모은다."""
    out = set()
    like = "%%%s%%" % q.strip()
    if maps_available():
        try:
            with _ro(MAPS_DB) as c:
                out.update(r[0] for r in c.execute(
                    "SELECT DISTINCT equnr FROM inspection_reports WHERE equnr LIKE ? LIMIT ?",
                    (like, limit)) if r[0])
        except sqlite3.Error:
            pass
    if ncr_available():
        try:
            with _ro(NCR_DB) as c:
                out.update(r[0] for r in c.execute(
                    "SELECT DISTINCT equipment_tag FROM equipment_mentions "
                    "WHERE equipment_tag LIKE ? LIMIT ?", (like, limit)) if r[0])
        except sqlite3.Error:
            pass
    return sorted(out)[:limit]


def open_path(source, rel):
    """첨부파일의 실제 경로. source 로 어느 저장소인지 구분한다."""
    base = {"maps": MAPS_BASE, "ncr": NCR_BASE}.get(source)
    if not base:
        return None
    full = os.path.normpath(os.path.join(base, rel))
    # 상위 경로 탈출 방지
    if not full.startswith(os.path.normpath(base)):
        return None
    return full if os.path.exists(full) else None


def ncr_files_many(document_keys):
    """NCR 문서키 여러 개의 첨부 목록을 한 번에. {document_key: [{id, original_name, relative_path}]}

    공유폴더 SQLite 라 키마다 질의하면 느리다 — IN 한 번으로 받는다."""
    keys = [k for k in dict.fromkeys(document_keys or []) if k]
    if not keys or not ncr_available():
        return {}
    out = {}
    try:
        with _ro(NCR_DB) as c:
            for i in range(0, len(keys), 500):
                chunk = keys[i:i + 500]
                ph = ",".join("?" * len(chunk))
                for r in c.execute(
                        "SELECT document_key, id, original_name, relative_path FROM attachments "
                        "WHERE document_key IN (%s) ORDER BY relative_path" % ph, chunk):
                    out.setdefault(r["document_key"], []).append(
                        {"id": r["id"], "original_name": r["original_name"],
                         "relative_path": r["relative_path"]})
    except sqlite3.Error:
        return out
    return out


def ncr_docs_by_folders(folders):
    """'연도/폴더' 키 → 아카이브 document_key. {key: document_key}

    source_path 가 'originals' + 연도 + 폴더 꼴이라 앞부분 일치로 찾는다."""
    keys = [k for k in dict.fromkeys(folders or []) if k and "/" in k]
    if not keys or not ncr_available():
        return {}
    out = {}
    try:
        with _ro(NCR_DB) as c:
            for k in keys:
                y, f = k.split("/", 1)
                r = c.execute("SELECT document_key FROM ncr_documents WHERE source_path LIKE ? LIMIT 1",
                              ("originals" + chr(92) + y + chr(92) + f + "%",)).fetchone()
                if r:
                    out[k] = r[0]
    except sqlite3.Error:
        return out
    return out
