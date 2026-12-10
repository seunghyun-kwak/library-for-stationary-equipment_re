# -*- coding: utf-8 -*-
"""FMS 앱용 EDISON 도면 사진 전체 수집 - 한 프로세스에서 내려받기·PNG 렌더링·앱 업로드까지.

  대상: EDISON 스냅샷(core/EDISON/edison_snapshot.sqlite)에서 설비도면 파일이 있는 태그 가운데 회전기계(펌프·압축기 등)를 뺀
        고정기계. 태그마다 collect_fms_drawings.pick_docs 로 설비도면 우선 N건(기본 8). 같은 도면번호는 한 번만(태그 간 중복 제거).
  길:   Circle SSO → MySystem → EDISON(EDSLO) 창을 열어 Bearer 토큰을 빌리고(EDServer/api/v2/SDA, pw_dl_api.py 와 같은 체인),
        DWG/DGN 은 PDF 렌디션, PDF/TIF 는 원본을 메모리로 받는다 → 임시 파일 → PyMuPDF/PIL 로 쪽마다 PNG(가로 2600px, 16색)
        → 같은 브라우저 세션으로 앱 POST /api/edison/images 에 올린다(도면번호+쪽 기준 덮어쓰기). 원본은 남기지 않는다(--keep 이면 towers/ 에 저장).
  재개: data/fms_collect/state.jsonl 에 도면번호별 결과를 적어 두고, 다시 돌리면 ok 인 것과 앱에 이미 올라간 도면(/api/edison/images/docnos)은 건너뛴다.
        로그인 세션이 끊기면(연속 오류) 브라우저를 다시 열어 로그인 버튼을 누른다.

사용:  py -3.12 EDISON\\collect_fms_all.py [TAG ...] [--per-tag 8] [--max-pages 4] [--width 2600] [--keep] [--redo] [--plan-only]
       (태그를 주지 않으면 고정기계 전체. 진행 상황은 data/fms_collect/progress.json, 로그는 collect.log)
"""
import base64
import io
import gzip
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import time
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "EDISON"))
import collect_fms_drawings as C  # noqa: E402  pick_docs·render_pdf(Acrobat DRM)·render_tif·shrink_png

APP = ROOT / "Fixed-equipment-inspection" / "fixed-equipment-inspection"
SNAP = APP / "core" / "EDISON" / "edison_snapshot.sqlite"
MASTER = APP / "core" / "FMS" / "data" / "fms_master.db.gz"
EDISON = pathlib.Path(r"D:\Cowork\EDISON")
PROFILE = EDISON / "_pw_profile"
TOWERS = EDISON / "towers"
STATE_DIR = ROOT / "EDISON" / "data" / "fms_collect"
PLAN_P, STATE_P, LOG_P, PROG_P = (STATE_DIR / n for n in ("plan.json", "state.jsonl", "collect.log", "progress.json"))
APP_URL = os.environ.get("FMS_APP_URL", "https://vibe-hub.hanwha-total.net/synth/fixed-equipment-inspection/").rstrip("/") + "/"
API = "https://edison.hanwha-total.com/EDServer/api/v2/SDA/"
ROTATING = {"pump", "compressor", "blower", "fan", "driver", "lifting device", "extruder package", "cooling tower unit",
            "automated storage and retrieval system"}

ARGS = sys.argv[1:]
PER_TAG = int(ARGS[ARGS.index("--per-tag") + 1]) if "--per-tag" in ARGS else 8
MAX_PAGES = int(ARGS[ARGS.index("--max-pages") + 1]) if "--max-pages" in ARGS else 4
WIDTH = int(ARGS[ARGS.index("--width") + 1]) if "--width" in ARGS else 5200   # 가로 px. 1800→2600→5200 (2026-11-17 화질 개선 요청, A1 도면 글자가 읽히는 폭). 벡터 4단계 회색 약 330KB/장, 스캔 16단계 약 600KB/장
KEEP, REDO, PLAN_ONLY = "--keep" in ARGS, "--redo" in ARGS, "--plan-only" in ARGS
_OPT_VALS = {ARGS[ARGS.index(o) + 1] for o in ("--per-tag", "--max-pages", "--width", "--tags-file") if o in ARGS}
TAGS = [a.upper() for a in ARGS if not a.startswith("--") and not a.isdigit() and a not in _OPT_VALS]
if "--tags-file" in ARGS:   # 태그가 수백 개면 명령줄 대신 파일(한 줄에 하나, 2026-12-07)
    TAGS += [t.strip().upper() for t in pathlib.Path(ARGS[ARGS.index("--tags-file") + 1]).read_text(encoding="utf-8").split() if t.strip()]


sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
import faulthandler  # noqa: E402
faulthandler.dump_traceback_later(900, repeat=True)   # 15분마다 stderr 에 스택 - 로그 없이 멈추면 어디인지 보려고(2026-12-10)


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    with LOG_P.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _key(t):
    return re.sub(r"\s+", "", str(t or "")).upper()


def build_plan(tags):
    """{tag: [doc...]} - 태그마다 설비도면 우선 PER_TAG 건, 도면번호는 전체에서 한 번만."""
    if not tags:
        s = sqlite3.connect(str(SNAP))
        dtags = sorted({r[0] for r in s.execute("""SELECT DISTINCT dt.tagno FROM doctag dt JOIN doc d ON d.docno=dt.docno
                                                  WHERE d.class2 LIKE 'equipment drawing%' AND d.filename<>''""")})
        m = sqlite3.connect(":memory:")
        m.deserialize(gzip.open(MASTER).read())
        kind = dict(m.execute("SELECT tag_key, type_m FROM equipment"))
        tags = [t for t in dtags if (kind.get(_key(t)) or "").strip().lower() not in ROTATING]
    seen, plan = set(), {}
    for t in tags:
        docs = [d for d in C.pick_docs(t, PER_TAG) if d["docno"] not in seen]
        for d in docs:
            seen.add(d["docno"])
        if docs:
            plan[t] = docs
    return plan


def load_state():
    st = {}
    if STATE_P.exists():
        for ln in STATE_P.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
                st[r["docno"]] = r
            except (ValueError, KeyError):
                continue
    return st


def save_state(rec):
    with STATE_P.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def jwt_exp(tok):
    try:
        p = tok.split()[1].split(".")[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p))["exp"]
    except Exception:  # noqa: BLE001
        return 0


def press_login(page):
    return page.evaluate("""()=>{const b=[...document.querySelectorAll('button,input[type=submit],input[type=button],a')]
        .find(x=>/로그인|login|sign in/i.test((x.value||'')+(x.textContent||'')+(x.id||'')+(x.className||'')));
        if(b){b.click(); return true} return false}""")


PORTAL = "https://htg.circle.hanwha.com/neo/services/portal/main.mvc"


def goto_portal(page):
    """포털 메인으로. 포틀릿 자원이 늦어 load 가 90초를 넘기고(12-09), 세션이 끊기면 JS 가 로그인 화면으로 바꿔 원래 이동이
    ERR_ABORTED 로 취소되며(12-10), PC 부하가 크면 DOM 도 90초를 넘긴다 - commit 까지만 기다린 뒤 DOM 준비를 따로 기다린다."""
    for k in range(3):
        try:
            page.goto(PORTAL, wait_until="commit", timeout=240000)
            break
        except Exception as e:  # noqa: BLE001
            if "ERR_ABORTED" not in str(e) or k == 2:
                raise
            log("포털 이동이 취소됨(리다이렉트) - 잠시 뒤 다시", k)
            time.sleep(5)
    try:
        page.wait_for_load_state("domcontentloaded", timeout=240000)
    except Exception as e:  # noqa: BLE001
        log("포털 DOM 대기 초과 - 그대로 진행", str(e)[:60])


class Session:
    """브라우저 하나: Circle 로그인 → EDISON 창(토큰) + 앱 창(업로드 세션)."""

    def __init__(self, p):
        self.p = p
        self.ctx = self.ed = self.app = None
        self.tok = {}

    def open(self):
        self.ctx = self.p.chromium.launch_persistent_context(str(PROFILE), headless=False, accept_downloads=False,
                                                              args=["--start-maximized"], viewport=None)
        ctx = self.ctx
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_navigation_timeout(90000)
        goto_portal(page)
        time.sleep(6)
        if page.title().strip().lower() == "login":
            log("Circle 로그인 화면 - 로그인 버튼을 누른다(자동완성), 최대 30분 대기")
            for i in range(360):
                if i % 6 == 0:
                    try:
                        press_login(page)
                    except Exception as e:  # noqa: BLE001
                        log("login click err", str(e)[:80])
                time.sleep(5)
                if page.title().strip().lower() != "login":
                    break
            time.sleep(8)
        # 로그인 직후 포털이 설문(sulmun) 팝업 창을 따로 띄운다 - 그 창을 MySystem 으로 잘못 잡지 않게 먼저 닫는다(2026-11-17)
        for pg in list(ctx.pages):
            if pg is not page:
                try:
                    pg.close()
                except Exception:  # noqa: BLE001
                    pass
        ms = None
        for attempt in range(4):
            try:
                with ctx.expect_page(timeout=60000) as np_:
                    page.evaluate("""()=>{const a=[...document.querySelectorAll('a')].find(x=>/MySystem|My System/i.test(x.textContent)||/irj\\/portal/.test(x.href)); if(a){a.click(); return a.href}; return null}""")
                cand = np_.value
                cand.wait_for_load_state()
                time.sleep(4)
                if "sulmun" in cand.url or "Popup" in (cand.title() or ""):
                    log("설문 팝업이 잡힘 - 닫고 다시", cand.url[:80])
                    cand.close()
                    time.sleep(3)
                    continue
                ms = cand
                break
            except Exception as e:  # noqa: BLE001
                log("MySystem click retry", attempt, str(e)[:80])
                goto_portal(page)
                time.sleep(8)
        if ms is None:
            raise RuntimeError("MySystem 창을 열지 못함")
        time.sleep(6)
        found = None
        for _ in range(60):   # MySystem 이 느리게 뜨면 2분까지 기다린다(2026-11-17 40초 만에 포기한 적 있음)
            for fr in ms.frames:
                try:
                    if fr.locator('a[title="ED관리(EDISON)"]').count():
                        found = fr
                        break
                except Exception:  # noqa: BLE001
                    pass
            if found:
                break
            time.sleep(2)
        if not found:
            raise RuntimeError("MySystem 에서 ED관리(EDISON) 링크를 못 찾음")
        with ctx.expect_page(timeout=60000) as np2:
            found.evaluate("""()=>{document.querySelector('a[title="ED관리(EDISON)"]').click()}""")
        ed = np2.value
        ed.wait_for_load_state()
        for _ in range(30):
            if "EDSLO" in ed.url and "#/" in ed.url:
                break
            time.sleep(2)
        time.sleep(5)
        ed.set_default_navigation_timeout(90000)
        self.ed = ed
        tok = self.tok
        ctx.on("request", lambda r: tok.update(a=r.headers["authorization"]) if "authorization" in r.headers and "EDServer" in r.url else None)
        log("EDISON ready:", ed.url[:80])
        self.app = ctx.new_page()
        self.app.set_default_navigation_timeout(90000)
        self.app_login()

    def app_login(self):
        """앱 창을 열어 SSO 를 지나게 한다 - ctx.request 가 같은 쿠키를 쓴다."""
        self.app.goto(APP_URL + "?tag=E1-BA117")
        for i in range(60):
            time.sleep(3)
            if APP_URL.split("//", 1)[1].split("/", 1)[0] in self.app.url and "fixed-equipment-inspection" in self.app.url:
                break
            if i % 3 == 0:
                try:
                    press_login(self.app)
                except Exception:  # noqa: BLE001
                    pass
        r = self.ctx.request.get(APP_URL + "api/header", timeout=60000)
        log("app session:", r.status, self.app.url[:90])
        return r.ok

    def close(self):
        try:
            if self.ctx:
                self.ctx.close()
        except Exception:  # noqa: BLE001
            pass
        self.ctx = self.ed = self.app = None
        self.tok = {}

    # ---- EDISON API ----
    def fresh_token(self):
        for _ in range(3):
            if self.tok and jwt_exp(self.tok["a"]) - time.time() > 300:
                return self.tok["a"]
            self.tok.clear()
            try:
                self.ed.goto("https://edison.hanwha-total.com/EDSLO/#/")
                self.ed.reload()
            except Exception as e:  # noqa: BLE001
                log("reload err", str(e)[:80])
            for _ in range(40):
                time.sleep(1)
                if self.tok:
                    break
        return self.tok.get("a")

    def hdr(self):
        return {"authorization": self.fresh_token() or "", "accept": "application/json"}

    def get_json(self, u):
        r = self.ctx.request.get(u, headers=self.hdr(), timeout=60000)
        if r.status == 401:
            self.tok.clear()
            r = self.ctx.request.get(u, headers=self.hdr(), timeout=60000)
        if not r.ok:
            raise RuntimeError(f"HTTP {r.status} {r.text()[:120]}")
        return r.json()

    def retrieve(self, fobid, purpose):
        r = self.ctx.request.post(API + f"Files('{fobid}')/Intergraph.SPF.Server.API.Model.RetrieveFileUris",
                                  data=json.dumps({"purposes": [purpose], "downloadFile": True}),
                                  headers={**self.hdr(), "content-type": "application/json"}, timeout=120000)
        return r.json().get("value", []) if r.ok else []

    def find_doc(self, docno, file):
        """CurrentDocs 검색 - 괄호 꼬리('(GA)' 등)가 붙은 도면번호는 괄호 앞까지로 다시 찾고 파일명으로 맞춘다."""
        for q in dict.fromkeys([docno, docno.split("(")[0].strip()]):
            if not q:
                continue
            docs = self.get_json(API + "CurrentDocs?$format=json&$top=100&$filter=" + urllib.parse.quote(f"contains(Name,'{q}')")).get("value", [])
            doc = (next((x for x in docs if x["Name"] == docno), None)
                   or next((x for x in docs if (x.get("파일명") or "").upper() == file.upper()), None)
                   or (docs[0] if docs and q == docno else None))
            if doc:
                return doc
        return None

    def download(self, docno, file):
        """(파일명, bytes) - DWG/DGN 은 PDF 렌디션, 그 외 원본."""
        doc = self.find_doc(docno, file)
        if not doc:
            raise RuntimeError("NOTFOUND doc")
        obj = self.get_json(API + "Objects?$filter=" + urllib.parse.quote(f"(OBID eq '{doc['Id']}')") + "&$select=Name,OBID&$expand=SPFFileComposition_21("
                            + urllib.parse.quote("$filter=Interfaces eq 'ISPFBusinessFile' and SPFViewInd eq 'true' or SPFEditInd eq 'true';$skip=0;$top=50;$count=true") + ")")
        files = obj["value"][0].get("SPFFileComposition_21", []) if obj.get("value") else []
        stem = file.rsplit(".", 1)[0].upper()
        f = (next((x for x in files if x["Name"].upper() == file.upper()), None)
             or next((x for x in files if x["Name"].upper().startswith(stem)), None) or (files[0] if files else None))
        if not f:
            raise RuntimeError("NOTFOUND file; have " + "; ".join(x["Name"] for x in files)[:150])
        ext = f["Name"].rsplit(".", 1)[-1].upper()
        purposes = ["Rendition", "Primary"] if ext in ("DWG", "DGN") else ["Primary"]
        for pu in purposes:
            vals = [v for v in self.retrieve(f["OBID"], pu) if v.get("Uri")]
            if pu == "Rendition":
                vals = [v for v in vals if v["Uri"].lower().endswith(".pdf")]
            if not vals:
                continue
            r3 = self.ctx.request.get(vals[0]["Uri"], timeout=300000)
            if not r3.ok:
                continue
            body = r3.body()
            if len(body) < 100:
                continue
            return urllib.parse.unquote(vals[0]["Uri"].rsplit("/", 1)[-1]), body
        raise RuntimeError("no file uri for " + f["Name"])

    # ---- app upload ----
    def upload(self, docno, tag, seq, name, png, w, h, src):
        form = {"docno": docno, "tag": tag, "seq": str(seq), "name": name, "w": str(w), "h": str(h), "src_file": src,
                "file": {"name": f"{seq}.png", "mimeType": "image/png", "buffer": png}}
        for attempt in range(2):
            r = self.ctx.request.post(APP_URL + "api/edison/images", multipart=form, timeout=120000)
            if r.status == 401 and attempt == 0:
                log("앱 세션 만료 - 다시 로그인")
                self.app_login()
                continue
            if not r.ok:
                raise RuntimeError(f"upload HTTP {r.status} {r.text()[:120]}")
            j = r.json()
            if not j.get("ok"):
                raise RuntimeError("upload " + str(j)[:120])
            return j["id"]

    def app_docnos(self):
        try:
            r = self.ctx.request.get(APP_URL + "api/edison/images/docnos", timeout=120000)
            return r.json().get("docnos", {}) if r.ok else {}
        except Exception as e:  # noqa: BLE001
            log("docnos err", str(e)[:80])
            return {}


def render(name, body):
    """임시 파일로 쓰고 쪽마다 (seq, png, w, h). DRM PDF 는 collect_fms_drawings.render_pdf 가 Acrobat 으로 푼다."""
    ext = pathlib.PurePath(name).suffix.upper()
    tmp = pathlib.Path(tempfile.gettempdir()) / ("fmsall_" + hashlib.sha1(name.encode()).hexdigest()[:10] + ext)
    if ext == ".PDF" and not body.startswith((b"%PDF", b"SCDSA")):
        # EDISON 에 .PDF 로 등록됐지만 실제는 DWG(AC1015 등)인 파일 - 렌더 불가, 구조적 오류로 분류(2026-12-10, B1-EA624A)
        raise RuntimeError(f"렌더 불가 형식 .PDF(실제 {body[:6]!r})")
    tmp.write_bytes(body)
    try:
        if ext == ".PDF":
            try:
                pages = C.render_pdf(tmp, width=WIDTH, max_pages=MAX_PAGES)
            except Exception as e:  # noqa: BLE001  - 어떤 파일인지(DRM 판형·HTML 오류 쪽) 머리 바이트를 남긴다(2026-12-10)
                raise RuntimeError(f"{str(e)[:160]} head={body[:12]!r}") from None
        elif ext in (".TIF", ".TIFF"):
            pages = C.render_tif(tmp, width=WIDTH, max_pages=MAX_PAGES)
        else:
            raise RuntimeError("렌더 불가 형식 " + ext)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    return [(seq, C.shrink_png(png, 16 if scan else 4), w, h) for seq, png, w, h, scan in pages]


def main():
    from playwright.sync_api import sync_playwright
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if PLAN_P.exists() and not TAGS and not REDO:
        plan = json.loads(PLAN_P.read_text(encoding="utf-8"))
    else:
        plan = build_plan(TAGS)
        if not TAGS:
            PLAN_P.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    total = sum(len(v) for v in plan.values())
    log(f"plan: {len(plan)} tags, {total} docs (per-tag {PER_TAG}, max-pages {MAX_PAGES})")
    if PLAN_ONLY:
        return
    state = {} if REDO else load_state()
    n_ok = n_err = n_skip = n_img = 0
    t0 = time.time()
    with sync_playwright() as p:
        S = Session(p)
        for k in range(6):   # 첫 접속도 포털이 느리면 90초 안에 못 열린다(2026-12-09) - 2분 간격 6회
            try:
                S.open()
                break
            except Exception as e:  # noqa: BLE001
                log("첫 접속 실패", k, str(e)[:100])
                S.close()
                if k == 5:
                    raise
                time.sleep(120)
        have = {} if REDO else S.app_docnos()
        log(f"앱에 이미 있는 도면 {len(have)}건, 상태 파일 ok {sum(1 for r in state.values() if r.get('ok'))}건")
        bad_streak = 0
        done_docs = 0
        for ti, (tag, docs) in enumerate(plan.items(), 1):
            for d in docs:
                docno = d["docno"]
                done_docs += 1
                # 앱에 이미 있고 폭이 지금 기준(WIDTH 의 95%)에 닿으면 건너뛴다 - 예전 1800·2600px 본은 다시 그려 덮어쓴다
                hv = have.get(docno) or {}
                sr = state.get(docno) or {}
                if (hv.get("n", 0) > 0 and (hv.get("w") or 0) >= WIDTH * 0.95) or (sr.get("ok") and (sr.get("w") or 0) >= WIDTH * 0.95):
                    n_skip += 1
                    continue
                # 구조적 오류(DGN·렌디션 없는 DWG·EDISON 에 없는 문서)는 다시 돌려도 같으니 건너뛴다(--redo 면 다시 시도, 2026-12-09)
                if not REDO and re.search(r"렌더 불가 형식|NOTFOUND", sr.get("err") or ""):
                    n_skip += 1
                    continue
                rec = {"tag": tag, "docno": docno, "file": d["file"], "ok": False, "t": time.strftime("%Y-%m-%d %H:%M"), "w": WIDTH}
                try:
                    name, body = S.download(docno, d["file"])
                    if KEEP:
                        (TOWERS / tag).mkdir(parents=True, exist_ok=True)
                        (TOWERS / tag / name).write_bytes(body)
                    pages = render(name, body)
                    if not pages:
                        raise RuntimeError("no pages")
                    ids = []
                    for seq, png, w, h in pages:
                        ids.append(S.upload(docno, tag, seq, f"{docno} · {d['title']}"[:160], png, w, h, name))
                    rec.update(ok=True, saved=name, size=len(body), pages=len(pages), ids=ids)
                    n_ok += 1
                    n_img += len(pages)
                    bad_streak = 0
                except Exception as e:  # noqa: BLE001
                    rec["err"] = str(e)[:300]
                    n_err += 1
                    if "NOTFOUND" not in rec["err"] and "렌더 불가" not in rec["err"] and "DRM TIF" not in rec["err"]:
                        bad_streak += 1
                save_state(rec)
                state[docno] = rec
                log(json.dumps({k: v for k, v in rec.items() if k != "ids"}, ensure_ascii=False))
                if bad_streak >= 8:
                    log("연속 오류 8건 - 브라우저를 다시 열어 로그인한다")
                    S.close()
                    time.sleep(30)
                    k = 0
                    while True:  # 인터넷이 끊긴 동안은 연결될 때까지 5분마다 다시 시도(문서를 오류로 버리지 않도록)
                        try:
                            S.open()
                            break
                        except Exception as e:  # noqa: BLE001
                            log("재접속 실패", k, str(e)[:100])
                            S.close()
                            k += 1
                            time.sleep(300)
                    bad_streak = 0
                time.sleep(0.3)
            el = time.time() - t0
            rate = el / max(done_docs - n_skip, 1)
            left = (total - done_docs) * rate / 60
            PROG_P.write_text(json.dumps({"tags_done": ti, "tags": len(plan), "docs_done": done_docs, "docs": total, "ok": n_ok,
                                          "err": n_err, "skip": n_skip, "images": n_img, "elapsed_min": round(el / 60),
                                          "eta_min": round(left), "last_tag": tag, "at": time.strftime("%Y-%m-%d %H:%M")},
                                         ensure_ascii=False), encoding="utf-8")
            if ti % 10 == 0:
                log(f"== {ti}/{len(plan)} tags, ok {n_ok} err {n_err} skip {n_skip} images {n_img}, {round(el/60)} min, ETA {round(left)} min")
        S.close()
    log(f"DONE ok {n_ok} err {n_err} skip {n_skip} images {n_img} in {round((time.time()-t0)/60)} min")


if __name__ == "__main__":
    main()
