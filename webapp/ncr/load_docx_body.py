# -*- coding: utf-8 -*-
"""NCR 본문(문제점·원인·대책)을 .docx(NCR 서식 첨부)에서 뽑아 ncr_body 에 넣는다.

지금까지 ncr_body 는 .mht(전자결재 본문)에서만 뽑았다(extract_mht.py). 그런데
2020~2022년 .mht 는 DRM 으로 통째로 암호화돼 읽히지 않고, 2011~2012년 .mht 는 결재선만
있어 본문이 없다. 사용자 지시(2026-10-27)로 **.docx 서식을 1차 원천**으로 바꾼다.

  · 서식 파서는 NCR_Audit/src/ncr_parse.py (양식 세 계열: 단일형·다건형·아카이브형).
  · 문단·표 추출은 NCR_Audit/data/full/part*.jsonl 에 이미 있다(2026-08-31, Word COM 전량
    추출 9,116건). 거기 없는 것만 Word COM 으로 새로 읽는다(DRM 이라 python-docx 불가).
  · .docx 가 없는 문서만 .mht 로 대체하고 err 에 'docx 없음' 을 남긴다.
  · **열화 금지**: docx 파싱 결과가 빈 절은 기존(.mht) 값을 지우지 않는다. 문서 전체가
    비면 행은 그대로 두고 err 에 사유만 적는다.
  · relative_path 는 실제로 읽은 파일 경로로 바꾼다(src 컬럼 = docx/doc/mht).

Word COM 함정(메모리 ncr_extraction_pitfalls): 절대경로, 표는 Range.Text 한 번에,
DispatchEx 로 전용 인스턴스(다른 Word 작업과 섞지 않음), 멈춤은 부모 프로세스의
벽시계 타임아웃으로 감시, Word 가 죽으면 재기동 후 1회 재시도.

사용:
    py -3.12 webapp\\ncr\\load_docx_body.py --keys <keys.json>   지정 문서키만
    py -3.12 webapp\\ncr\\load_docx_body.py --all                 아카이브 전체(9,221)
    py -3.12 webapp\\ncr\\load_docx_body.py --all --no-word       Word COM 없이(이미 추출된 것만)
    옵션 --report <경로.json>  결과 집계를 JSON 으로 저장
"""
import glob
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))                    # webapp/ncr
WEBAPP = os.path.dirname(HERE)
REPO = os.path.dirname(WEBAPP)
sys.path.insert(0, WEBAPP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "NCR_Audit", "src"))
import ncr_open as N          # noqa: E402
import extract_mht as X       # noqa: E402
import ncr_parse as P         # noqa: E402

ROOT = os.path.join(N.BASE, "mydrive_NCR")
FULL_DIR = os.path.join(REPO, "NCR_Audit", "data", "full")
OUT_DB = X.OUT_DB
SEC_CAP = 3000
STALL_SEC = 240            # 워커 출력이 이만큼 안 늘면 멈춘 것으로 보고 죽인다

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def say(msg):
    try:
        print(msg, flush=True)
    except Exception:
        pass


# ── 경로 ──────────────────────────────────────────────────────────────

def nk(rel):
    """data/full 의 rel('2012\\폴더\\파일') 과 attachments 의 relative_path
    ('originals\\2012\\폴더\\파일') 를 같은 키로 맞춘다."""
    rel = (rel or "").replace("/", "\\")
    if rel.lower().startswith("originals\\"):
        rel = rel[len("originals\\"):]
    return rel.lower()


def load_full():
    """NCR_Audit 전량 추출 결과. 같은 파일이 여러 번 있으면 성공 기록을 우선한다."""
    seen = {}
    for f in sorted(glob.glob(os.path.join(FULL_DIR, "part*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                k = nk(r.get("rel"))
                if not k:
                    continue
                if k not in seen or (seen[k].get("error") and not r.get("error")):
                    seen[k] = r
    return {k: v for k, v in seen.items() if not v.get("error")}


def pick_word(names):
    """후보 파일명 중 NCR 서식 하나 — .docx 우선, 그다음 .doc. 잠금파일(~$)은 제외."""
    names = [n for n in names if not os.path.basename(n).startswith("~$")]
    docx = sorted(n for n in names if n.lower().endswith(".docx"))
    doc = sorted(n for n in names if n.lower().endswith(".doc"))
    return (docx or doc or [None])[0]


def plan_files(nc, keys):
    """문서키 → {'word': rel|None, 'mht': rel|None, 'title', 'source_path'}.
    attachments 에 없으면(다운로드 상태가 안 남은 2018~2019 문서) 폴더를 직접 본다."""
    docs = {}
    q = "SELECT document_key, title, source_path FROM ncr_documents"
    for k, t, sp in nc.execute(q):
        if keys is None or k in keys:
            docs[k] = {"title": t, "source_path": sp, "word": None, "mht": None}
    att = {}
    for k, rp, ext in nc.execute(
            "SELECT document_key, relative_path, extension FROM attachments"):
        if k in docs:
            att.setdefault(k, []).append((rp, (ext or "").lower()))
    for k, d in docs.items():
        a = att.get(k, [])
        d["word"] = pick_word([rp for rp, ext in a if ext in (".docx", ".doc")])
        mht = sorted(rp for rp, ext in a if ext == ".mht")
        d["mht"] = mht[0] if mht else None
        if not d["word"] and not d["mht"]:
            p = os.path.join(ROOT, d["source_path"])
            try:
                files = os.listdir(p)
            except OSError:
                files = []
            w = pick_word(files)
            d["word"] = os.path.join(d["source_path"], w) if w else None
            m = sorted(f for f in files if f.lower().endswith(".mht"))
            d["mht"] = os.path.join(d["source_path"], m[0]) if m else None
            d["from_disk"] = True
    return docs


# ── Word COM 워커 (별도 프로세스) ──────────────────────────────────────

def _table_grid(t):
    txt = t.Range.Text or ""
    out = []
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


def _word_pids():
    try:
        # tasklist 는 콘솔 코드페이지(cp949)로 찍는다. -X utf8 로 띄운 파이썬에서
        # text=True 로 받으면 한글 안내문에서 UnicodeDecodeError 가 난다 — 바이트로 받는다.
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq WINWORD.EXE", "/FO", "CSV", "/NH"],
                           capture_output=True, timeout=20)
        out = set()
        for line in (r.stdout or b"").decode("ascii", "replace").splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) > 1 and parts[1].isdigit():
                out.add(int(parts[1]))
        return out
    except Exception:
        return set()


def _new_word(pid_file):
    """워커 전용 Word. 다른 Word COM 작업(MAPS 추출 등)이 같이 돌 수 있으므로
    DispatchEx 로 새 인스턴스를 만들고, GetActiveObject 는 절대 쓰지 않는다.
    PID 를 남겨 부모가 멈춤 시 **이 인스턴스만** 죽일 수 있게 한다."""
    import win32com.client as win32
    before = _word_pids()
    wd = win32.DispatchEx("Word.Application")
    for _ in range(20):
        new = _word_pids() - before
        if new:
            try:
                with open(pid_file, "w", encoding="utf-8") as f:
                    f.write(str(sorted(new)[0]))
            except Exception:
                pass
            break
        time.sleep(0.3)
    wd.Visible = False
    wd.DisplayAlerts = 0
    for attr, val in (("AutomationSecurity", 3), ("FeatureInstall", 0)):
        try:
            setattr(wd, attr, val)
        except Exception:
            pass
    try:
        wd.Options.SaveInterval = 0
        wd.Options.CheckSpellingAsYouType = False
        wd.Options.CheckGrammarAsYouType = False
    except Exception:
        pass
    return wd


def _extract_doc(wd, path):
    path = os.path.abspath(path)                 # Word 는 상대경로를 자기 기준으로 푼다
    try:
        doc = wd.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False,
                                Visible=False, ConfirmConversions=False,
                                PasswordDocument="", Revert=True)
    except Exception:
        doc = wd.Documents.Open(path, False, True, False, "", "", True,
                                "", "", 0, 0, False, True)      # OpenAndRepair
    try:
        paras = []
        for p in doc.Paragraphs:
            s = (p.Range.Text or "").replace("\x07", "").strip()
            if s:
                paras.append(s)
        tables = []
        for t in doc.Tables:
            try:
                tables.append(_table_grid(t))
            except Exception:
                tables.append([])
        return {"paragraphs": paras, "tables": tables}
    finally:
        try:
            doc.Close(0)
        except Exception:
            pass


def worker_main(list_path, out_path, workdir):
    """<list.json> 의 [{'rel','full'}...] 을 차례로 읽어 jsonl 로 적는다."""
    import pythoncom
    items = json.load(open(list_path, encoding="utf-8"))
    os.makedirs(workdir, exist_ok=True)
    pid_file = os.path.join(workdir, "word.pid")
    cur_file = os.path.join(workdir, "cur.txt")
    pythoncom.CoInitialize()
    wd = _new_word(pid_file)
    with open(out_path, "a", encoding="utf-8") as out:
        for it in items:
            with open(cur_file, "w", encoding="utf-8") as cf:
                cf.write(it["rel"])
            rec = {"rel": it["rel"]}
            local = os.path.join(workdir, "cur_" + os.path.basename(it["full"]))
            try:
                err = None
                for attempt in range(3):          # 공유가 잠깐 끊기면 재시도
                    try:
                        shutil.copy2(it["full"], local)
                        if os.path.getsize(local) < 1024:
                            raise OSError("복사본이 너무 작다")
                        err = None
                        break
                    except Exception as e:
                        err = "copy: %s: %s" % (type(e).__name__, e)
                        time.sleep((2, 6, 15)[attempt])
                if err:
                    raise OSError(err)
                try:
                    rec.update(_extract_doc(wd, local))
                except Exception as e:
                    # Word 가 죽으면 wd 가 무효가 돼 남은 문서가 연쇄 실패한다 — 재기동 후 1회 재시도
                    first = "%s: %s" % (type(e).__name__, str(e)[:200])
                    try:
                        wd.Quit(0)
                    except Exception:
                        pass
                    wd = _new_word(pid_file)
                    try:
                        rec.update(_extract_doc(wd, local))
                        rec["retried"] = True
                    except Exception as e2:
                        rec["error"] = first + " / retry: %s" % str(e2)[:120]
            except Exception as e:
                rec["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
            finally:
                try:
                    os.remove(local)
                except Exception:
                    pass
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
    try:
        wd.Quit(0)
    except Exception:
        pass
    del wd
    _kill_pid_file(pid_file)
    try:
        os.remove(cur_file)
    except Exception:
        pass


def _kill_pid_file(pid_file):
    """워커가 띄운 Word 가 Quit 뒤에도 남아 있으면(실측: /Automation -Embedding 인스턴스가
    살아남는다) **그 PID 만** 죽인다. 전역 taskkill /IM 은 다른 Word 작업까지 죽이므로 금지."""
    try:
        pid = open(pid_file, encoding="utf-8").read().strip()
    except Exception:
        return
    if not pid.isdigit():
        return
    for _ in range(5):
        if int(pid) not in _word_pids():
            break
        time.sleep(1)
    if int(pid) in _word_pids():
        subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
    try:
        os.remove(pid_file)
    except Exception:
        pass


def _count_lines(p):
    try:
        with open(p, "rb") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def run_word(items, workdir):
    """워커를 자식으로 띄우고 벽시계로 감시한다. 멈추면 워커와 그 Word 만 죽이고
    멈춘 문서를 건너뛴 뒤 나머지로 다시 띄운다. → {rel: record}"""
    os.makedirs(workdir, exist_ok=True)
    out_path = os.path.join(workdir, "word_out.jsonl")
    list_path = os.path.join(workdir, "word_list.json")
    pid_file = os.path.join(workdir, "word.pid")
    cur_file = os.path.join(workdir, "cur.txt")
    results = {}
    todo = list(items)
    rounds = 0
    while todo and rounds < 30:
        rounds += 1
        json.dump(todo, open(list_path, "w", encoding="utf-8"), ensure_ascii=False)
        before = _count_lines(out_path)
        proc = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__),
                                 "worker", list_path, out_path, workdir],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        seen, last = before, time.time()
        stalled = None
        while proc.poll() is None:
            time.sleep(3)
            now = _count_lines(out_path)
            if now > seen:
                seen, last = now, time.time()
                say("  Word %d/%d" % (now, len(items)))
            if time.time() - last > STALL_SEC:
                try:
                    stalled = open(cur_file, encoding="utf-8").read().strip()
                except Exception:
                    stalled = "?"
                say("  멈춤 감지 — 워커와 그 Word 종료, 건너뜀: %s" % stalled[-80:])
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
                try:
                    pid = open(pid_file, encoding="utf-8").read().strip()
                    if pid.isdigit():
                        subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
                except Exception:
                    pass
                break
        try:
            tail = (proc.stdout.read() or "").strip().splitlines()[-3:]
            for ln in tail:
                say("  worker: " + ln)
        except Exception:
            pass
        _kill_pid_file(pid_file)          # 워커가 남긴 Word 가 있으면 정리
        done = set()
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                results[r["rel"]] = r
                done.add(r["rel"])
        if stalled:
            results[stalled] = {"rel": stalled, "error": "Word 멈춤(모달 대기 추정) — 건너뜀"}
            done.add(stalled)
        todo = [it for it in todo if it["rel"] not in done]
        if proc.returncode == 0 and not stalled and todo:
            # 정상 종료했는데 남았다면 워커가 처리 못 한 것 — 오류로 마감
            for it in todo:
                results[it["rel"]] = {"rel": it["rel"], "error": "워커 미처리"}
            todo = []
    for it in todo:
        results[it["rel"]] = {"rel": it["rel"], "error": "라운드 상한 — 미처리"}
    return results


# ── 서식 파싱 → ncr_body 열 ───────────────────────────────────────────

_RESULT_HEAD = re.compile(r"^\[\s*(.{0,40}?(?:점검|검사)\s*결과.{0,20}|.{0,30}문제점.{0,10})\s*\]\s*(.*)$")
_BRACKET = re.compile(r"^\[.{1,60}\]")


def _fallback_issue(paragraphs):
    """파서가 절을 못 가른 문서(공통 Pipe Rack 점검보고 등) — '[… 점검 결과]' 대괄호
    제목 뒤의 글을 문제점으로 본다. 그래도 없으면 빈 문자열(본문 전체를 넣지 않는다)."""
    out, on = [], False
    for p in paragraphs:
        s = (p or "").strip()
        if not s:
            continue
        m = _RESULT_HEAD.match(s)
        if m:
            on = True
            if m.group(2).strip():
                out.append(m.group(2).strip())
            continue
        if on and _BRACKET.match(s):
            break
        if on:
            out.append(s)
    return "\n".join(out).strip()


def _join(lines):
    return "\n".join(l.strip() for l in (lines or []) if l and l.strip()).strip()


# ── 표 접기 ────────────────────────────────────────────────────────────
# Word 의 doc.Paragraphs 는 표 셀도 문단으로 내놓아, 'RT Point No.' / '공칭두께(mm)' / 'P1' / '5.49' … 처럼
# 셀 하나가 한 줄씩 흩어진다(앱 카드에서 표가 줄글로 보이던 원인, 2026-11-24). 같은 표가 doc.Tables 격자에도
# 있으므로 격자와 맞는 문단 구간을 행 단위 '| a | b | c |' 문단으로 바꾼다. 앱(fms.js fmtBody)이 이 줄을 표로 그린다.
# 대상은 자료표(2행 이상, 3열 이상, 머리행 채워짐)만 — 라벨|값 2열표(Design Data)와 사진 설명표는 그대로 둔다.

def _tnorm(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def _data_table(t):
    if not t or len(t) < 2 or len(t[0]) < 3:
        return None
    rows = [list(r) for r in t]
    w = max(len(r) for r in rows)
    # _table_grid 는 Range.Text 를 행 끝 표시로 나누는데, 마지막 칸이 빈 행은 그 행 끝 표시가 다음 행 맨 앞에
    # 빈 셀로 남는다(Bulging 측정표·침탄 비교표가 한 칸 밀리거나 머리행보다 길어져 접히지 않던 원인, 2026-11-24).
    # 앞 행이 모자라고 이번 행이 빈 셀로 시작하면 그 빈 셀을 앞 행 꼬리로 돌려보낸다.
    for i in range(1, len(rows)):
        while rows[i] and rows[i][0] == "" and len(rows[i - 1]) < w:
            rows[i].pop(0)
            rows[i - 1].append("")
    w = max(len(r) for r in rows)
    if sum(1 for c in rows[0] if _tnorm(c)) < 2:
        return None
    return [r + [""] * (w - len(r)) for r in rows]           # 뒤쪽 빈 셀은 _table_grid 가 지웠으니 채운다


def _find_run(paras, cells):
    """셀 목록이 문단 열에서 차례로 나오는 구간 [i, j). 셀 하나가 문단 여러 개로 쪼개진 경우도 이어 붙여 맞춘다."""
    first = cells[0]
    for i, p in enumerate(paras):
        np_ = _tnorm(p)
        if np_ != first and not (np_ and first.startswith(np_)):
            continue
        k, ok = i, True
        for c in cells:
            acc = ""
            while k < len(paras) and len(acc) < len(c):
                acc = (acc + " " + _tnorm(paras[k])).strip()
                k += 1
            if acc != c:
                ok = False
                break
        if ok:
            return i, k
    return None


def fold_tables(paras, tables):
    """표 셀이 한 문단씩 흩어진 구간을 행 단위 '| … |' 문단으로 접는다. 맞는 구간이 없으면 그대로 둔다."""
    paras = list(paras or [])
    for t in tables or []:
        grid = _data_table(t)
        if not grid:
            continue
        cells = [_tnorm(c) for row in grid for c in row if _tnorm(c)]
        span = _find_run(paras, cells) if cells else None
        if not span:
            continue
        rows = ["| " + " | ".join(_tnorm(c).replace("|", "/") or " " for c in row) + " |" for row in grid]
        paras[span[0]:span[1]] = rows
    return paras


def parse_record(rec):
    """Word 추출 기록(paragraphs, tables) → ncr_body 열 dict. 절을 하나도 못 가르면
    sec_* 가 전부 빈 문자열이고 why 에 사유가 든다."""
    paras = fold_tables(rec.get("paragraphs") or [], rec.get("tables") or [])
    r = P.parse(paras, rec.get("tables") or [])
    secs = r.get("sections") or {}
    issue = [_join(secs.get("문제점"))]
    cause = [_join(secs.get("추정원인"))]
    plan = [_join(secs.get("대책"))]
    for it in r.get("items") or []:
        s = it.get("sections") or {}
        head = ("[문제점%s] %s" % (it.get("no", ""), it.get("title", ""))).strip()
        issue.append(_join([head] + (s.get("문제점") or [])))
        if _join(s.get("추정원인")):
            cause.append(_join([head] + s.get("추정원인")))
        if _join(s.get("대책")):
            plan.append(_join([head] + s.get("대책")))
    issue = "\n".join(x for x in issue if x)
    cause = "\n".join(x for x in cause if x)
    plan = "\n".join(x for x in plan if x)
    if not issue:
        issue = _join(secs.get("문제점요약")) or _fallback_issue(paras)
    # 조치결과·임시조치결과·부분조치결과는 보수대책이 아니라 보수현황이다 — sec_plan 에 넣지 않는다
    # (FMS 카드 '보수현황' 칸이 전문(body)에서 따로 자른다). 2026-10-28 사용자 지시.
    h = r.get("header") or {}
    dd = r.get("design_data") or {}
    info = " | ".join("%s: %s" % (k, v) for k, v in dd.items() if v)
    if not info and secs.get("Design Data"):
        info = _join(secs.get("Design Data"))
    ncr_no = (h.get("ncr_no") or "").strip()
    if not ncr_no and re.match(r"(?i)NCR", (h.get("report_no") or "").strip()):
        ncr_no = h.get("report_no").strip()
    item = X._clean_item(h.get("no") or "")
    why = ""
    if not (issue or cause or plan):
        why = "docx 절 인식 실패(%s; 절=%s)" % (r.get("form"), ",".join(secs) or "없음")
    return {
        "form": r.get("form"),
        "ncr_no": ncr_no[:40], "plant_unit": (h.get("plant") or "").strip()[:60],
        "item_no": item[:200], "item_name": (h.get("name") or "").strip(),
        "inspection_date": (h.get("date") or "").strip()[:40],
        "inspector": (h.get("inspector") or "").strip()[:60],
        "sec_title": (h.get("title") or "").strip()[:300],
        "sec_info": info[:1500],
        "sec_issue": issue[:SEC_CAP], "sec_cause": cause[:SEC_CAP], "sec_plan": plan[:SEC_CAP],
        "body": "\n".join(paras)[:20000], "chars": sum(len(p) for p in paras),
        "why": why,
    }


def mht_record(rel, vocab, sfx):
    """docx 가 없을 때의 대체 — extract_mht 와 같은 방식."""
    p = X.resolve(rel)
    text = X.to_text(X.head_bytes(p))
    if len(text) < 50:
        return None, "mht 본문 없음(DRM 암호화 또는 빈 문서)"
    rec = X.parse(text, vocab, sfx)
    if not (rec["sec_issue"] or rec["sec_cause"] or rec["sec_plan"]):
        return rec, "mht 절 인식 실패"
    return rec, ""


# ── 적재 ──────────────────────────────────────────────────────────────

def ensure_cols(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(ncr_body)")}
    for c in ("prim_tags", "src"):
        if c not in cols:
            conn.execute("ALTER TABLE ncr_body ADD COLUMN %s TEXT" % c)
    conn.commit()


def main():
    args = sys.argv[1:]
    if args and args[0] == "worker":
        return worker_main(args[1], args[2], args[3])
    keys = None
    report_path = None
    use_word = "--no-word" not in args
    if "--keys" in args:
        keys = set(json.load(open(args[args.index("--keys") + 1], encoding="utf-8")))
    elif "--all" not in args:
        say(__doc__)
        return 2
    if "--report" in args:
        report_path = args[args.index("--report") + 1]
    workdir = os.path.join(os.environ.get("TEMP", HERE), "ncr_docx_word")

    t0 = time.time()
    nc = N._open(N.NCR_DB)
    ec = N._open(N.ECMS_DB)
    vocab = N._vocab(ec, nc)
    sfx = N.suffix_index(vocab)
    ec.close()
    docs = plan_files(nc, keys)
    nc.close()
    say("대상 %d건 (파일 계획 %.0f초)" % (len(docs), time.time() - t0))

    full = load_full()
    say("기존 Word 추출 기록 %d건" % len(full))

    # Word COM 으로 새로 읽을 것 — 디스크에 있고 기록에 없는 서식 파일
    need = []
    for k, d in docs.items():
        if d["word"] and nk(d["word"]) not in full:
            fp = X.resolve(d["word"])
            if os.path.exists(fp):
                need.append({"rel": nk(d["word"]), "full": fp})
            else:
                d["word_missing"] = True
    say("Word COM 추출 필요 %d건%s" % (len(need), "" if use_word else " (--no-word: 건너뜀)"))
    if need and use_word:
        got = run_word(need, workdir)
        for rel, r in got.items():
            if not r.get("error"):
                full[rel] = r
            else:
                say("  실패 %s: %s" % (rel[-60:], r["error"][:80]))
        word_err = {rel: r["error"] for rel, r in got.items() if r.get("error")}
    else:
        word_err = {}

    conn = sqlite3.connect(OUT_DB)
    ensure_cols(conn)
    conn.row_factory = sqlite3.Row
    existing = {r["document_key"]: dict(r) for r in conn.execute("SELECT * FROM ncr_body")}
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    stats = {}
    detail = []

    def tally(k, outcome, note=""):
        stats[outcome] = stats.get(outcome, 0) + 1
        detail.append({"document_key": k, "outcome": outcome, "note": note,
                       "title": docs[k]["title"]})

    def upsert(k, rec, rel, src, err, old):
        """열화 금지: 새 값이 비면 기존 값을 남긴다."""
        tags = sorted(N.tags_in(rec["body"], vocab, sfx))
        prim = sorted(N.tags_in((rec.get("item_no") or "") + " " + (rec.get("item_name") or ""), vocab, sfx))
        cols = {
            "relative_path": rel, "src": src, "err": err, "imported_at": now,
            "ncr_no": rec.get("ncr_no", ""), "plant_unit": rec.get("plant_unit", ""),
            "item_no": rec.get("item_no", ""), "inspection_date": rec.get("inspection_date", ""),
            "inspector": rec.get("inspector", ""), "sec_title": rec.get("sec_title", ""),
            "sec_info": rec.get("sec_info", ""), "sec_issue": rec.get("sec_issue", ""),
            "sec_cause": rec.get("sec_cause", ""), "sec_plan": rec.get("sec_plan", ""),
            "tags": " ".join(tags), "prim_tags": " ".join(prim),
            "body": rec.get("body", ""), "chars": rec.get("chars", 0),
            "drafter": rec.get("drafter", ""), "drafted_at": rec.get("drafted_at", ""),
        }
        if old:
            for c, v in list(cols.items()):
                if c in ("relative_path", "src", "err", "imported_at", "chars"):
                    continue
                if v in ("", None, 0) and old.get(c):
                    cols[c] = old[c]
            if not cols["tags"] and old.get("tags"):
                cols["tags"] = old["tags"]
            sets = ", ".join("%s=?" % c for c in cols)
            conn.execute("UPDATE ncr_body SET %s WHERE document_key=?" % sets,
                         list(cols.values()) + [k])
        else:
            cols["document_key"] = k
            conn.execute("INSERT INTO ncr_body (%s) VALUES (%s)"
                         % (", ".join(cols), ", ".join("?" * len(cols))), list(cols.values()))

    n = 0
    for k, d in docs.items():
        n += 1
        old = existing.get(k)
        word = d["word"]
        rec = full.get(nk(word)) if word else None
        if rec is not None:
            parsed = parse_record(rec)
            src = "docx" if word.lower().endswith(".docx") else "doc"
            if parsed["why"]:
                # 문서 전체가 비면 기존 값을 지우지 않는다 — err 만 남긴다
                if old:
                    conn.execute("UPDATE ncr_body SET err=?, imported_at=? WHERE document_key=?",
                                 (parsed["why"], now, k))
                    tally(k, "docx 절 인식 실패(기존 값 유지)", parsed["why"])
                else:
                    upsert(k, parsed, word, src, parsed["why"], None)
                    tally(k, "docx 절 인식 실패(신규, 본문만)", parsed["why"])
            else:
                upsert(k, parsed, word, src, "", old)
                tally(k, "docx 적재" if not old else "docx 갱신", parsed["form"])
            continue
        # docx 가 없거나 못 읽음 → mht 대체
        reason = ("docx 없음" if not word else
                  ("docx 파일 없음(디스크)" if d.get("word_missing") else
                   "docx 읽기 실패: " + word_err.get(nk(word), "미추출")[:80]))
        if d["mht"] and os.path.exists(X.resolve(d["mht"])):
            try:
                mrec, merr = mht_record(d["mht"], vocab, sfx)
            except Exception as e:
                mrec, merr = None, "mht 오류: %s" % str(e)[:80]
            err = reason + ("; " + merr if merr else "")
            if mrec and not merr:
                if old and (old.get("sec_issue") or old.get("sec_cause") or old.get("sec_plan")):
                    conn.execute("UPDATE ncr_body SET err=?, imported_at=? WHERE document_key=?",
                                 (err, now, k))
                    tally(k, "mht 대체(기존 값 유지)", err)
                else:
                    upsert(k, mrec, d["mht"], "mht", err, old)
                    tally(k, "mht 대체 적재", err)
            else:
                if old:
                    conn.execute("UPDATE ncr_body SET err=?, imported_at=? WHERE document_key=?",
                                 (err, now, k))
                elif mrec:
                    upsert(k, mrec, d["mht"], "mht", err, None)
                else:
                    conn.execute("INSERT INTO ncr_body (document_key, relative_path, src, err, imported_at,"
                                 " ncr_no, plant_unit, item_no, inspection_date, inspector, drafter, drafted_at,"
                                 " sec_title, sec_info, sec_issue, sec_cause, sec_plan, tags, prim_tags, body, chars)"
                                 " VALUES (?,?,?,?,?,'','','','','','','','','','','','','','','',0)",
                                 (k, d["mht"], "mht", err, now))
                tally(k, "본문 못 읽음", err)
        else:
            err = reason + "; mht 없음"
            if old:
                conn.execute("UPDATE ncr_body SET err=?, imported_at=? WHERE document_key=?",
                             (err, now, k))
            else:
                conn.execute("INSERT INTO ncr_body (document_key, relative_path, src, err, imported_at,"
                             " ncr_no, plant_unit, item_no, inspection_date, inspector, drafter, drafted_at,"
                             " sec_title, sec_info, sec_issue, sec_cause, sec_plan, tags, prim_tags, body, chars)"
                             " VALUES (?,?,?,?,?,'','','','','','','','','','','','','','','',0)",
                             (k, d["source_path"], "", err, now))
            tally(k, "파일 없음", err)
        if n % 500 == 0:
            conn.commit()
            say("  %d/%d" % (n, len(docs)))
    conn.execute("INSERT OR REPLACE INTO meta VALUES ('docx_loaded_at', ?)", (now,))
    conn.execute("INSERT OR REPLACE INTO meta VALUES ('rows', ?)",
                 (str(conn.execute("SELECT count(*) FROM ncr_body").fetchone()[0]),))
    conn.commit()

    filled = conn.execute(
        "SELECT count(*) FROM ncr_body WHERE length(coalesce(sec_issue,''))+length(coalesce(sec_cause,''))"
        "+length(coalesce(sec_plan,''))>0").fetchone()[0]
    total = conn.execute("SELECT count(*) FROM ncr_body").fetchone()[0]
    conn.close()
    say("\n결과 (%.0f초)" % (time.time() - t0))
    for o, c in sorted(stats.items(), key=lambda x: -x[1]):
        say("  %-28s %5d" % (o, c))
    say("ncr_body %d행, 절 하나라도 있는 행 %d" % (total, filled))
    if report_path:
        json.dump({"stats": stats, "detail": detail, "total_rows": total, "filled_rows": filled,
                   "word_errors": word_err, "at": now},
                  open(report_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
