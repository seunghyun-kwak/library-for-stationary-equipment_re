# -*- coding: utf-8 -*-
"""FMS Q&A 저장소(로컬 서버용) — 질문·불만사항·개선요청. 헤더 우측 상단 Q&A 탭.

VIBEHub 판은 fms/store.py 의 같은 이름 함수가 앱 전용 PostgreSQL 에 쓴다. 여기서는 이 PC 의
FMS/data/fms_qna.sqlite 한 파일에 둔다(공유 링크로 들어온 다른 PC 사용자의 글도 여기 모인다).

  fms_qna        글: 분류·제목·내용·관련 설비·작성자·상태(접수 → 답변완료 → 처리완료)
  fms_qna_reply  답글
"""
from __future__ import annotations

import datetime as _dt
import sqlite3
from contextlib import closing
from pathlib import Path

DB = Path(__file__).parent / "data" / "fms_qna.sqlite"
QNA_STATES = ("접수", "답변완료", "처리완료")
QNA_CATS = ("불만사항", "오류 신고", "개선 요청", "질문", "기타")

_DDL = [
    """CREATE TABLE IF NOT EXISTS fms_qna (
        id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, title TEXT NOT NULL, body TEXT NOT NULL, eq_id TEXT,
        author TEXT, author_id TEXT, dept TEXT, status TEXT, created_at TEXT)""",
    """CREATE TABLE IF NOT EXISTS fms_qna_reply (
        id INTEGER PRIMARY KEY AUTOINCREMENT, qna_id INTEGER NOT NULL, body TEXT NOT NULL, author TEXT, author_id TEXT, created_at TEXT)""",
]


def _conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB), timeout=10)
    c.row_factory = sqlite3.Row
    for d in _DDL:
        c.execute(d)
    return c


def _now():
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _insert(c, table, data):
    cols = list(data.keys())
    cur = c.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['?'] * len(cols))})", tuple(data[k] for k in cols))
    return cur.lastrowid


def qna_add(rec):
    data = {k: rec.get(k) for k in ("category", "title", "body", "eq_id", "author", "author_id", "dept") if rec.get(k) not in (None, "")}
    data["category"] = data.get("category") if data.get("category") in QNA_CATS else "기타"
    data["status"] = "접수"
    data["created_at"] = _now()
    with closing(_conn()) as c, c:
        return _insert(c, "fms_qna", data)


def qna_reply(qna_id, body, author="", author_id=""):
    with closing(_conn()) as c, c:
        rid = _insert(c, "fms_qna_reply", {"qna_id": int(qna_id), "body": body, "author": author or "", "author_id": author_id or "", "created_at": _now()})
        c.execute("UPDATE fms_qna SET status=? WHERE id=? AND status=?", ("답변완료", int(qna_id), "접수"))
        return rid


def qna_set_status(qna_id, status):
    if status not in QNA_STATES:
        raise ValueError("상태는 %s 중 하나" % " / ".join(QNA_STATES))
    with closing(_conn()) as c, c:
        c.execute("UPDATE fms_qna SET status=? WHERE id=?", (status, int(qna_id)))
    return True


def qna_list(status=None, limit=300):
    with closing(_conn()) as c, c:
        if status:
            rows = [dict(r) for r in c.execute(f"SELECT * FROM fms_qna WHERE status=? ORDER BY id DESC LIMIT {int(limit)}", (status,))]
        else:
            rows = [dict(r) for r in c.execute(f"SELECT * FROM fms_qna ORDER BY id DESC LIMIT {int(limit)}")]
        if not rows:
            return []
        ids = [r["id"] for r in rows]
        reps = [dict(r) for r in c.execute(f"SELECT * FROM fms_qna_reply WHERE qna_id IN ({', '.join(['?'] * len(ids))}) ORDER BY id", tuple(ids))]
    by = {}
    for x in reps:
        by.setdefault(x["qna_id"], []).append(x)
    for r in rows:
        r["replies"] = by.get(r["id"], [])
    return rows


def qna_counts():
    with closing(_conn()) as c, c:
        rows = [dict(r) for r in c.execute("SELECT status, count(*) AS n FROM fms_qna GROUP BY status")]
    total = sum(int(r["n"]) for r in rows)
    done = sum(int(r["n"]) for r in rows if r["status"] == "처리완료")
    return {"total": total, "open": total - done, "done": done}
