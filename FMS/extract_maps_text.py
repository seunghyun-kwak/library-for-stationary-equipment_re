# -*- coding: utf-8 -*-
"""MAPS 검사보고서(.docx)의 본문을 Word 로 열어 FMS 전용 DB 에 요약으로 담는다.

보고서 파일은 부서 공유폴더(maps_inspection_reports/originals/<IR번호>/…docx)에 있고
사내 DRM 이 걸려 있어 python-docx 로는 못 연다(머리 바이트 'SCDSA002'). 이 PC 의
Word 를 COM 으로 열면 DRM 클라이언트가 열람 권한으로 풀어 주므로 그 길로 읽는다.
DRM 복호화가 직렬이라 건당 수 초~수십 초 — 설비 하나 분량(몇 건)을 요청 시 뽑는
용도이고, 전량(1.8만 건)은 밤에 --all 로 돌린다.

보고서 서식은 대개
    CFU공장 ‘25년 정수 H/EX. Inspection Report
    1. Plant/Unit: … 2. Item No.: … 3. Item Name: … 4. Inspection Date: … 5. Inspector: …
    ▪ 개방검사결과 요약   [부품명/구분 | 검사결과 및 내용 요약] 표
이라 머리 5줄과 첫 2열 표를 '요약' 으로, 전체 텍스트를 '본문' 으로 남긴다.

    py -3 FMS/extract_maps_text.py --tag A2-EA1104E       설비 하나(서버가 요청 시 이렇게 부른다)
    py -3 FMS/extract_maps_text.py --insnr IR2000012642,…
    py -3 FMS/extract_maps_text.py --all [--since 2020]   전량(이미 담은 건은 건너뜀)

pywin32 가 있는 파이썬(py -3)으로 돌린다. 서버(FMS/app.py)는 결과 DB 를 읽기만 한다.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "webapp"))
import search_all as S  # noqa: E402

DB = HERE / "data" / "fms_maps_text.sqlite"
HEAD_RE = re.compile(r"^\s*\d\.\s*([^:：]+?)\s*[:：]\s*(.*?)\s*$")


def connect(db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(db), timeout=30)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS maps_text (
                     att_id        INTEGER PRIMARY KEY,   -- MAPS attachments.id
                     insnr         TEXT,
                     equnr         TEXT,
                     relative_path TEXT,
                     title         TEXT,                  -- 문서 첫 줄
                     head          TEXT,                  -- {"Item No.": …, "Inspection Date": …} JSON
                     summary       TEXT,                  -- [[부품/구분, 결과 요약], …] JSON
                     body          TEXT,                  -- 전체 텍스트
                     chars         INTEGER,
                     err           TEXT,
                     imported_at   TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS ix_maps_text_eq ON maps_text(equnr)")
    c.commit()
    return c


def targets(tag=None, insnrs=None, all_=False, since=None):
    """(att_id, insnr, equnr, relative_path) — docx 첨부만."""
    where, args = [], []
    if tag:
        where.append("r.equnr = ?"); args.append(tag.strip())
    if insnrs:
        where.append("r.insnr IN (%s)" % ",".join("?" * len(insnrs))); args += list(insnrs)
    if since:
        where.append("r.insdt >= ?"); args.append(f"{since}0101")
    if not (tag or insnrs or all_):
        raise SystemExit("--tag, --insnr, --all 중 하나")
    sql = ("SELECT a.id, a.insnr, r.equnr, a.relative_path FROM attachments a "
           "JOIN inspection_reports r ON r.insnr = a.insnr "
           + ("WHERE " + " AND ".join(where) if where else "")
           + " ORDER BY r.insdt DESC, a.id")
    with S._ro(S.MAPS_DB) as c:
        return [tuple(r) for r in c.execute(sql, args)
                if str(r[3] or "").lower().endswith((".docx", ".doc"))]


class WordReader:
    """Word 인스턴스 하나로 여러 파일을 읽는다. 죽으면 다시 띄운다(DRM 쪽 Word 사망 연쇄 대비)."""

    def __init__(self):
        self.app = None

    def _start(self):
        import win32com.client as win32
        self.app = win32.DispatchEx("Word.Application")      # 사용자 Word·다른 작업과 분리
        self.app.Visible = False
        self.app.DisplayAlerts = 0

    def read(self, path):
        if self.app is None:
            self._start()
        try:
            return self._read(path)
        except Exception as e:                                # Word 가 죽었으면 한 번 더
            msg = str(e)
            try:
                self.app.Quit()
            except Exception:
                pass
            self.app = None
            if "RPC" in msg or "호출" in msg or "disconnected" in msg.lower():
                self._start()
                return self._read(path)
            raise

    def _read(self, path):
        d = self.app.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False, Visible=False)
        try:
            text = d.Content.Text.replace("\r\x07", "\n").replace("\x07", "\n").replace("\r", "\n")
            summary = []
            if d.Tables.Count:
                tb = d.Tables(1)
                try:
                    if tb.Columns.Count == 2:
                        for i in range(1, tb.Rows.Count + 1):
                            try:
                                k = tb.Cell(i, 1).Range.Text.replace("\r\x07", "").strip()
                                v = tb.Cell(i, 2).Range.Text.replace("\r\x07", "").replace("\r", " ").strip()
                            except Exception:
                                continue
                            if k and i > 1 and not (k.startswith("부품") and "결과" in v):
                                summary.append([k[:40], v[:300]])
                except Exception:
                    pass
            return text, summary
        finally:
            d.Close(False)

    def quit(self):
        if self.app is not None:
            try:
                self.app.Quit()
            except Exception:
                pass
            self.app = None


def parse_head(text):
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    title = lines[0][:120] if lines else ""
    head = {}
    for ln in lines[1:12]:
        m = HEAD_RE.match(ln)
        if m:
            head[m.group(1).strip()[:30]] = m.group(2).strip()[:120]
    return title, head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag")
    ap.add_argument("--insnr")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--since", type=int)
    ap.add_argument("--force", action="store_true", help="이미 담은 건도 다시")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    todo = targets(a.tag, a.insnr.split(",") if a.insnr else None, a.all, a.since)
    c = connect()
    if not a.force:
        done = {r[0] for r in c.execute("SELECT att_id FROM maps_text WHERE err IS NULL OR err = ''")}
        todo = [t for t in todo if t[0] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"[MAPS 본문] 대상 {len(todo)}건", flush=True)
    if not todo:
        return
    w = WordReader()
    t0 = time.time()
    n_ok = n_err = 0
    try:
        for i, (att_id, insnr, equnr, rel) in enumerate(todo, 1):
            full = S.open_path("maps", rel)
            err, text, summary, title, head = "", "", [], "", {}
            if not full:
                err = "파일 없음"
            else:
                try:
                    text, summary = w.read(full)
                    title, head = parse_head(text)
                except Exception as e:
                    err = str(e)[:200]
            n_ok += not err
            n_err += bool(err)
            c.execute("INSERT OR REPLACE INTO maps_text(att_id, insnr, equnr, relative_path, title, head, summary, "
                      "body, chars, err, imported_at) VALUES(?,?,?,?,?,?,?,?,?,?,datetime('now','localtime'))",
                      (att_id, insnr, equnr, rel, title, json.dumps(head, ensure_ascii=False),
                       json.dumps(summary, ensure_ascii=False), text, len(text), err))
            c.commit()
            print(f"  {i}/{len(todo)} {equnr} {insnr} {'OK' if not err else 'ERR ' + err} "
                  f"({len(text)}자 · 요약 {len(summary)}줄) · {time.time() - t0:.0f}s", flush=True)
    finally:
        w.quit()
        c.close()
    print(f"[완료] 성공 {n_ok} · 실패 {n_err} · {(time.time() - t0) / 60:.1f}분", flush=True)


if __name__ == "__main__":
    main()
