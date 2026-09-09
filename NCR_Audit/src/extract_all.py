# -*- coding: utf-8 -*-
"""NCR 아카이브 전량 본문 추출 — 복사·처리 겹치기(prefetch) · 재시작 가능.

측정 결과 (사내 파일서버)
  · 네트워크 4.7 MB/s 로 **대역폭 한계** — robocopy /MT:32 로도 개선 없음
    22 GB 전량이므로 바이트 전송만 최소 78분
  · 문서당 비용: 복사 0.38s + Word 열기·닫기 0.92s + 문단 0.18s + 표 0.18s
  · 전량 DRM 보호이므로 Word COM 외에는 열 방법이 없다
    (같은 폴더의 01_본문.mht 는 DRM 없지만 결재 기록이고 본문이 아니다)

그래서 각 워커가 **다음 파일을 복사하는 동안 현재 파일을 Word 로 처리**한다.
워커 1개 주기 = max(복사, 처리) 이므로 3~4 워커로 대역폭 한계에 근접한다.

사용법
  python src/extract_all.py <portfolio.json> <출력디렉토리> <워커번호> <워커수> [작업디스크]
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import sys
import threading
import time
import traceback

import pythoncom
import win32com.client as win32

WORD_RESTART_EVERY = 200
PROGRESS_EVERY = 50
PREFETCH = 3            # 미리 복사해 둘 파일 수


def cell_text(c) -> str:
    t = c.Range.Text or ""
    return t.replace("\r\x07", " ").replace("\x07", "").replace("\r", " ").strip()


def new_word():
    pythoncom.CoInitialize()
    wd = win32.DispatchEx("Word.Application")
    wd.Visible = False
    wd.DisplayAlerts = False
    try:
        wd.Options.SaveInterval = 0
        wd.Options.CheckSpellingAsYouType = False
        wd.Options.CheckGrammarAsYouType = False
    except Exception:
        pass
    return wd


def quit_word(wd) -> None:
    try:
        wd.Quit(0)
    except Exception:
        pass


def extract(wd, path: str) -> dict:
    doc = wd.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False,
                            Visible=False, ConfirmConversions=False)
    try:
        paras = []
        for p in doc.Paragraphs:
            s = (p.Range.Text or "").replace("\x07", "").strip()
            if s:
                paras.append(s)

        tables = []
        for t in doc.Tables:
            rows = []
            try:
                nr, nc = t.Rows.Count, t.Columns.Count
                if nr * nc > 3000:
                    rows = [["(표 과대 — 생략)"]]
                else:
                    for r in range(1, nr + 1):
                        cells = []
                        for c in range(1, nc + 1):
                            try:
                                cells.append(cell_text(t.Cell(r, c)))
                            except Exception:
                                cells.append("")
                        rows.append(cells)
            except Exception:
                rows = []
            tables.append(rows)

        try:
            npages = doc.ComputeStatistics(2)
        except Exception:
            npages = None
        try:
            nshapes = doc.InlineShapes.Count
        except Exception:
            nshapes = 0
        return {"paragraphs": paras, "tables": tables,
                "n_shapes": nshapes, "n_pages": npages}
    finally:
        try:
            doc.Close(False)
        except Exception:
            pass


def copier(todo, workdir, q: queue.Queue, stop: threading.Event) -> None:
    """다음 파일들을 미리 로컬로 복사해 큐에 넣는다."""
    for idx, r in enumerate(todo):
        if stop.is_set():
            break
        local = os.path.join(workdir, f"{idx:06d}_{os.path.basename(r['full'])}")
        err = None
        try:
            shutil.copy2(r["full"], local)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:200]
            local = None
        q.put((r, local, err))
    q.put(None)


def main() -> None:
    pf_path, outdir = sys.argv[1], sys.argv[2]
    wid, wcount = int(sys.argv[3]), int(sys.argv[4])
    workroot = sys.argv[5] if len(sys.argv) > 5 else r"D:\ncr_work"
    os.makedirs(outdir, exist_ok=True)

    rows = [r for r in json.load(open(pf_path, encoding="utf-8"))["rows"]
            if r.get("full")]
    mine = [r for i, r in enumerate(rows) if i % wcount == wid]

    out_path = os.path.join(outdir, f"part{wid}.jsonl")
    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                try:
                    done.add(json.loads(line)["rel"])
                except Exception:
                    pass
    todo = [r for r in mine if r["rel"] not in done]
    print(f"[w{wid}] 담당 {len(mine)} / 완료 {len(done)} / 남은 {len(todo)}", flush=True)
    if not todo:
        return

    workdir = os.path.join(workroot, f"w{wid}")
    shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(workdir, exist_ok=True)

    q: queue.Queue = queue.Queue(maxsize=PREFETCH)
    stop = threading.Event()
    th = threading.Thread(target=copier, args=(todo, workdir, q, stop), daemon=True)
    th.start()

    wd = new_word()
    since = ok = err = 0
    t0 = time.time()
    i = 0

    try:
        with open(out_path, "a", encoding="utf-8") as out:
            while True:
                item = q.get()
                if item is None:
                    break
                r, local, cperr = item
                i += 1
                rec = {"rel": r["rel"], "name": r["name"], "path": r["full"],
                       "year": r["year"], "folder": r["folder"],
                       "plant": r["plant"], "equip": r["equip"],
                       "equip_name": r["equip_name"], "title": r["title"],
                       "size": r["size"]}
                if cperr:
                    rec["error"] = "copy: " + cperr
                    err += 1
                else:
                    try:
                        rec.update(extract(wd, local))
                        ok += 1
                    except Exception as e:
                        rec["error"] = f"{type(e).__name__}: {e}"[:250]
                        rec["trace"] = traceback.format_exc()[-180:]
                        err += 1
                        quit_word(wd)
                        for _ in range(3):
                            try:
                                wd = new_word()
                                break
                            except Exception:
                                time.sleep(4)
                        since = 0
                    finally:
                        try:
                            if local and os.path.exists(local):
                                os.remove(local)
                        except Exception:
                            pass

                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out.flush()

                since += 1
                if since >= WORD_RESTART_EVERY:
                    quit_word(wd)
                    time.sleep(1)
                    wd = new_word()
                    since = 0

                if i % PROGRESS_EVERY == 0 or i == len(todo):
                    el = time.time() - t0
                    rate = el / i
                    print(f"[w{wid}] {i}/{len(todo)} ok={ok} err={err} "
                          f"{rate:.2f}s/건 남은 {(len(todo)-i)*rate/60:.0f}분", flush=True)
    finally:
        stop.set()
        quit_word(wd)
        shutil.rmtree(workdir, ignore_errors=True)

    print(f"[w{wid}] 완료 ok={ok} err={err} -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
