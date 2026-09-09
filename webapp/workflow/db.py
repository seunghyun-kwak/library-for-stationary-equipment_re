# -*- coding: utf-8 -*-
"""검사 업무 흐름 저장소 (SQLite).

검사계획 → 검사실시 → 검사결과 → NCR 발행·추적 → 보수작업 → 조치완료
전 과정을 하나의 DB에 담는다. 지금까지 엑셀·개인PC·ECMS·MAPS·결재문서에
흩어져 중복 관리되던 것을 한 곳으로 모으는 것이 목적이다.
"""
import json
import os
import sqlite3
import threading
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inspection.db"
_LOCK = threading.Lock()

SCHEMA = """
PRAGMA journal_mode=WAL;

-- 검사계획 ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS plan (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    eq_id         TEXT NOT NULL,
    eq_name       TEXT,
    plant         TEXT,
    unit          TEXT,
    part          TEXT,              -- 검사 부위
    method        TEXT,              -- 검사 방법 (UT, PT, 육안 …)
    plan_date     TEXT NOT NULL,     -- 계획일 (YYYY-MM-DD)
    cycle_months  INTEGER,           -- 검사 주기(개월)
    basis         TEXT,              -- 주기 근거 (API 510 §6 등)
    owner         TEXT,              -- 담당자
    status        TEXT DEFAULT '계획', -- 계획 / 실시 / 취소
    done_date     TEXT,
    result_id     INTEGER,
    note          TEXT,
    created       TEXT DEFAULT (datetime('now','localtime'))
);

-- 검사결과 ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS result (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id      INTEGER,
    eq_id        TEXT NOT NULL,
    eq_name      TEXT,
    plant        TEXT,
    unit         TEXT,
    insp_date    TEXT NOT NULL,
    method       TEXT,
    part         TEXT,
    finding      TEXT,               -- 검사 소견 (서술)
    judgement    TEXT,               -- 양호 / 경향관리 / 조치필요
    material     TEXT,
    temperature  TEXT,
    pressure     TEXT,
    service      TEXT,
    t_now        REAL,
    t_min        REAL,
    t_nom        REAL,
    t_prev       REAL,
    age          REAL,
    years        REAL,
    inspector    TEXT,
    source       TEXT DEFAULT '수기',  -- ECMS / MAPS / 수기
    created      TEXT DEFAULT (datetime('now','localtime'))
);

-- NCR ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ncr (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ncr_no       TEXT,
    eq_id        TEXT NOT NULL,
    eq_name      TEXT,
    plant        TEXT,
    result_id    INTEGER,
    title        TEXT,
    status       TEXT DEFAULT '발행',  -- 발행 / 임시조치 / 부분조치 / 조치완료
    urgency      TEXT,                -- 긴급 / 높음 / 보통 / 낮음
    dm_id        TEXT,                -- API 571 손상기구 id
    dm_name      TEXT,
    codes        TEXT,                -- 인용 코드 (콤마)
    issue_date   TEXT,
    due_date     TEXT,
    closed_date  TEXT,
    owner        TEXT,
    sections     TEXT,                -- JSON: 문제점/원인/대책/조치결과
    created      TEXT DEFAULT (datetime('now','localtime'))
);

-- 보수작업 현황 (생산/정비/검사 팀이 입력) -----------------------------
CREATE TABLE IF NOT EXISTS work (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ncr_id     INTEGER NOT NULL,
    log_date   TEXT NOT NULL,
    team       TEXT,                  -- 생산 / 정비 / 검사 / 협력사
    progress   TEXT,                  -- 대기 / 진행중 / 완료 / 보류
    next_date  TEXT,                  -- 작업 가능 시기
    note       TEXT,
    writer     TEXT,
    created    TEXT DEFAULT (datetime('now','localtime'))
);

-- 알람 ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS alarm (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind       TEXT NOT NULL,   -- 검사도래 / NCR발행필요 / 미조치리마인드 / 작업가능
    ref_type   TEXT,            -- plan / result / ncr
    ref_id     INTEGER,
    eq_id      TEXT,
    due_date   TEXT,
    message    TEXT,
    state      TEXT DEFAULT '대기',  -- 대기 / 확인 / 해제
    created    TEXT DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS ix_plan_date   ON plan(plan_date);
CREATE INDEX IF NOT EXISTS ix_plan_eq     ON plan(eq_id);
CREATE INDEX IF NOT EXISTS ix_result_eq   ON result(eq_id);
CREATE INDEX IF NOT EXISTS ix_ncr_eq      ON ncr(eq_id);
CREATE INDEX IF NOT EXISTS ix_ncr_status  ON ncr(status);
CREATE INDEX IF NOT EXISTS ix_work_ncr    ON work(ncr_id);
CREATE INDEX IF NOT EXISTS ix_alarm_state ON alarm(state);
"""


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=15, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init():
    with _LOCK:
        con = connect()
        try:
            con.executescript(SCHEMA)
            con.commit()
        finally:
            con.close()


def query(sql, args=()):
    con = connect()
    try:
        return [dict(r) for r in con.execute(sql, args).fetchall()]
    finally:
        con.close()


def one(sql, args=()):
    rows = query(sql, args)
    return rows[0] if rows else None


def execute(sql, args=()):
    with _LOCK:
        con = connect()
        try:
            cur = con.execute(sql, args)
            con.commit()
            return cur.lastrowid
        finally:
            con.close()


def executemany(sql, seq):
    with _LOCK:
        con = connect()
        try:
            con.executemany(sql, seq)
            con.commit()
        finally:
            con.close()


def insert(table, data):
    cols = [k for k in data if data[k] is not None]
    sql = "INSERT INTO %s (%s) VALUES (%s)" % (
        table, ", ".join(cols), ", ".join("?" * len(cols)))
    return execute(sql, tuple(data[c] for c in cols))


def update(table, row_id, data):
    cols = [k for k in data]
    if not cols:
        return 0
    sql = "UPDATE %s SET %s WHERE id=?" % (table, ", ".join(c + "=?" for c in cols))
    return execute(sql, tuple(data[c] for c in cols) + (row_id,))


def counts():
    return {t: (one("SELECT COUNT(*) n FROM %s" % t) or {}).get("n", 0)
            for t in ("plan", "result", "ncr", "work", "alarm")}
