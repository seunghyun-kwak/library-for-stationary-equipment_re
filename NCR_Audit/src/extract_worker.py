# -*- coding: utf-8 -*-
"""전량 추출 워커 — 자기 몫을 순차 처리하고 정해진 건수 뒤 스스로 종료한다.

COM 객체는 만든 스레드에서만 쓸 수 있으므로(다른 스레드에서 쓰면
`AttributeError: Word.Application.Documents`) 문서 처리는 **단일 스레드**로 한다.
멈춤(모달 대기 등)은 부모 프로세스가 타임아웃으로 감시한다.

처리 직전 문서 경로를 `.cur` 파일에 적어 두므로, 부모가 강제 종료한 뒤
어느 문서에서 멈췄는지 알 수 있다.

사용법
  python src/extract_worker.py <portfolio.json> <출력dir> <워커> <워커수> <작업dir> <최대건수>
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import traceback

import pythoncom
import win32com.client as win32

PREFETCH = 3
PROGRESS_EVERY = 25


def cell_text(c) -> str:
    t = c.Range.Text or ""
    return t.replace("\r\x07", " ").replace("\x07", "").replace("\r", " ").strip()


def word_pids() -> set:
    """현재 살아 있는 WINWORD PID 집합."""
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq WINWORD.EXE",
                            "/FO", "CSV", "/NH"],
                           capture_output=True, text=True, timeout=20)
        out = set()
        for line in (r.stdout or "").splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) > 1 and parts[1].isdigit():
                out.add(int(parts[1]))
        return out
    except Exception:
        return set()


def new_word(pid_file: str | None = None):
    """워커 전용 Word 를 띄우고 그 PID 를 파일에 남긴다.
    부모(runner)가 멈춤을 감지했을 때 **이 워커의 Word 만** 죽이게 하기 위함이다."""
    before = word_pids()
    wd = win32.DispatchEx("Word.Application")
    if pid_file:
        for _ in range(20):
            new = word_pids() - before
            if new:
                try:
                    with open(pid_file, "w", encoding="utf-8") as f:
                        f.write(str(sorted(new)[0]))
                except Exception:
                    pass
                break
            time.sleep(0.3)
    wd.Visible = False
    wd.DisplayAlerts = False
    for attr, val in (("AutomationSecurity", 3), ("FeatureInstall", 0)):
        try:
            setattr(wd, attr, val)
        except Exception:
            pass
    try:
        wd.Options.SaveInterval = 0
        wd.Options.CheckSpellingAsYouType = False
        wd.Options.CheckGrammarAsYouType = False
        wd.Options.WarnBeforeSavingPrintingSendingMarkup = False
    except Exception:
        pass
    return wd


def open_doc(wd, path: str):
    """문서를 연다. 손상으로 거부되면 복구 열기로 한 번 더 시도한다.

    'wdmain11.chm 25272 파일이 손상되었습니다' 로 거부되는 문서가 있다.
    네트워크가 끊긴 순간 복사본이 잘려 그렇게 보이는 경우도 있으므로
    OpenAndRepair 로 재시도한다."""
    try:
        return wd.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False,
                                 Visible=False, ConfirmConversions=False,
                                 PasswordDocument="", Revert=True)
    except Exception:
        # 복구 열기 — 인자 순서를 지켜야 하므로 위치 인자로 넘긴다
        #  (FileName, ConfirmConversions, ReadOnly, AddToRecentFiles,
        #   PasswordDocument, PasswordTemplate, Revert, WritePasswordDocument,
        #   WritePasswordTemplate, Format, Encoding, Visible, OpenAndRepair)
        return wd.Documents.Open(path, False, True, False, "", "", True,
                                 "", "", 0, 0, False, True)


def extract(wd, path: str) -> dict:
    doc = open_doc(wd, path)
    try:
        paras = []
        for p in doc.Paragraphs:
            s = (p.Range.Text or "").replace("\x07", "").strip()
            if s:
                paras.append(s)

        tables = []
        for t in doc.Tables:
            try:
                rows = table_grid(t)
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


def table_grid(t) -> list[list[str]]:
    """표를 **한 번의 COM 호출**로 읽어 격자를 복원한다.

    셀마다 t.Cell(i,j).Range.Text 를 부르면 COM 왕복이 셀 수만큼 일어나
    문서당 9초가 든다(실측). Word 의 표 Range.Text 는 셀 끝에 \r\x07,
    행 끝에 그것이 한 번 더 붙으므로 문자열 분해로 같은 결과를 얻는다.
    병합 셀이 있으면 행마다 열 수가 다를 수 있어 있는 그대로 담는다."""
    txt = t.Range.Text or ""
    out: list[list[str]] = []
    for rowtxt in txt.split("\r\x07\r\x07"):
        if not rowtxt.strip("\r\x07 \t\n"):
            continue
        row = [c.replace("\x07", "").replace("\r", " ").strip()
               for c in rowtxt.split("\r\x07")]
        while row and row[-1] == "":
            row.pop()
        if row:
            out.append(row)
    return out


COPY_RETRIES = 3
COPY_BACKOFF = (2, 6, 15)      # 초


def copier(todo, workdir, q: queue.Queue) -> None:
    """다음 파일들을 미리 로컬로 복사해 큐에 넣는다.

    사내 공유는 실행 중 잠깐 끊긴다. 한 번 실패하고 포기하면 그 문서는
    '읽지 못한 채 완료'로 남는다 — 실제로 그렇게 2,429건(27%)을 놓쳤다.
    그래서 백오프로 재시도한다."""
    for idx, r in enumerate(todo):
        local = os.path.join(workdir, f"{idx:06d}_" + os.path.basename(r["full"]))
        err = None
        for attempt in range(COPY_RETRIES):
            try:
                shutil.copy2(r["full"], local)
                # 네트워크가 끊기면 예외 없이 짧은 파일이 만들어질 수 있다.
                # 원본 크기와 다르면 복사 실패로 본다.
                got = os.path.getsize(local)
                # DRM 클라이언트가 복사 시 헤더를 다시 씌워 원본보다 조금
                # **커진다**(실측 +256바이트). 그래서 '같은 크기'를 요구하면 안 된다.
                # 네트워크가 끊겨 잘린 복사만 걸러야 하므로 '작을 때'만 실패로 본다.
                if r.get("size") and got < r["size"]:
                    raise OSError(
                        f"복사본이 잘렸다 (원본 {r['size']:,} / 복사 {got:,})")
                if got < 1024:
                    raise OSError(f"복사본이 너무 작다 ({got:,} 바이트)")
                err = None
                break
            except Exception as e:
                err = f"{type(e).__name__}: {e}"[:200]
                if attempt < COPY_RETRIES - 1:
                    time.sleep(COPY_BACKOFF[min(attempt, len(COPY_BACKOFF) - 1)])
        q.put((r, None if err else local, err))
    q.put(None)


def main() -> None:
    pf, outdir, wid, wcount, workroot, maxn = (
        sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]),
        sys.argv[5], int(sys.argv[6]))
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)

    rows = [r for r in json.load(open(pf, encoding="utf-8"))["rows"] if r.get("full")]
    # `~$파일명.docx` 는 Word 가 문서를 열 때 만드는 잠금·소유자 파일이다.
    # 본문이 아니므로 열면 '파일이 손상되었습니다' 가 난다 — 처음부터 제외한다.
    rows = [r for r in rows if not os.path.basename(r["name"]).startswith("~$")]
    # 사용자 지시대로 .docx 본문이 우선이다. 구형 .doc 는 뒤로 미뤄
    # 주 범위가 먼저 끝나게 한다(같은 Word 로 열리므로 추가 비용은 없다).
    rows.sort(key=lambda r: (0 if r["name"].lower().endswith(".docx") else 1,))
    mine = [r for i, r in enumerate(rows) if i % wcount == wid]

    out_path = os.path.join(outdir, f"part{wid}.jsonl")
    skip_path = os.path.join(outdir, f"skip{wid}.txt")
    cur_path = os.path.join(outdir, f"cur{wid}.txt")
    pid_path = os.path.join(outdir, f"word{wid}.pid")

    # 이미 처리한 문서는 **모든** part/skip 파일에서 모은다.
    # 담당 분배가 바뀌어도(정렬·워커수 변경) 중복 추출과 누락을 막기 위함이다.
    done = set()
    for fn in sorted(os.listdir(outdir)):
        full = os.path.join(outdir, fn)
        if fn.startswith("part") and fn.endswith(".jsonl"):
            with open(full, encoding="utf-8") as f:
                for line in f:
                    try:
                        done.add(json.loads(line)["rel"])
                    except Exception:
                        pass
        elif fn.startswith("skip") and fn.endswith(".txt"):
            done |= {l.strip() for l in open(full, encoding="utf-8") if l.strip()}

    todo = [r for r in mine if r["rel"] not in done][:maxn]
    print(f"[w{wid}] 담당 {len(mine)} / 처리완료 {len(done)} / 이번 배치 {len(todo)}",
          flush=True)
    if not todo:
        print(f"[w{wid}] DRAINED", flush=True)
        return

    # Word 는 상대 경로를 자기 기본 폴더 기준으로 풀기 때문에 반드시 절대 경로여야 한다
    workdir = os.path.abspath(os.path.join(workroot, f"w{wid}"))
    shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(workdir, exist_ok=True)

    q: queue.Queue = queue.Queue(maxsize=PREFETCH)
    threading.Thread(target=copier, args=(todo, workdir, q), daemon=True).start()

    pythoncom.CoInitialize()
    wd = new_word(pid_path)
    ok = err = i = 0
    t0 = time.time()

    try:
        with open(out_path, "a", encoding="utf-8") as out:
            while True:
                item = q.get()
                if item is None:
                    break
                r, local, cperr = item
                i += 1
                with open(cur_path, "w", encoding="utf-8") as cf:
                    cf.write(r["rel"])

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
                        # Word 가 죽으면 wd 객체가 무효가 되어 남은 문서가 전부
                        # 연쇄 실패한다. Word 를 새로 띄우고 한 번만 재시도한다.
                        first = f"{type(e).__name__}: {e}"[:250]
                        try:
                            wd.Quit(0)
                        except Exception:
                            pass
                        wd = None
                        for attempt in range(3):
                            try:
                                wd = new_word(pid_path)
                                break
                            except Exception:
                                time.sleep(4)
                        if wd is None:
                            print(f"[w{wid}] Word 재기동 실패 — 배치 중단", flush=True)
                            rec["error"] = first
                            err += 1
                            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                            out.flush()
                            break
                        try:
                            rec.update(extract(wd, local))
                            rec["retried"] = True
                            ok += 1
                            print(f"[w{wid}] Word 재기동 후 재시도 성공", flush=True)
                        except Exception as e2:
                            rec["error"] = first
                            rec["error2"] = f"{type(e2).__name__}: {e2}"[:200]
                            rec["trace"] = traceback.format_exc()[-180:]
                            err += 1
                    finally:
                        try:
                            if local and os.path.exists(local):
                                os.remove(local)
                        except Exception:
                            pass

                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out.flush()

                if i % PROGRESS_EVERY == 0 or i == len(todo):
                    el = time.time() - t0
                    print(f"[w{wid}] {i}/{len(todo)} ok={ok} err={err} "
                          f"{el/i:.2f}s/건", flush=True)
    finally:
        try:
            wd.Quit(0)
        except Exception:
            pass
        shutil.rmtree(workdir, ignore_errors=True)
        try:
            if os.path.exists(cur_path):
                os.remove(cur_path)
        except Exception:
            pass

    print(f"[w{wid}] BATCH_DONE ok={ok} err={err}", flush=True)


if __name__ == "__main__":
    main()
