"""MOC 웹 첨부 파일 내려받기. EWR 번호를 주면 첨부 목록(MCP sql)을 읽어 MOC 웹 세션으로 파일을 받는다.

사용:
  py -3.12 -X utf8 skills/moc/moc_fetch.py EWR150252 [EWR140468 ...] [--out <폴더>] [--only pdf,pptx]
  py -3.12 -X utf8 skills/moc/moc_fetch.py --attach 4222:3 4223:1 [--out <폴더>]      # ATTACH_ID:SEQ 직접

흐름(2026-11-26 실측):
  1) Edge(Playwright) 창을 띄워 Circle 포털 로그인을 사용자가 한다(아이디·비밀번호는 스크립트가 다루지 않는다).
  2) Circle SLO → SAP EP(MySystem) → EP 의 controller.IViewInfo?type=URL2&target=<MOC SloLogon>&param=authType=2 로
     moc.hanwha-total.net:14001 세션(ASP.NET 쿠키)을 만든다. MOC 의 /Login/SloLogon 을 주소창에 직접 치면 Service Unavailable.
  3) POST https://moc.hanwha-total.net:14001/Common/AttachFile/DownloadAttachFile  (form: AttachId, Seq) → 파일.
     응답 content-type 은 application/unknown, 파일명은 content-disposition 의 filename*.
  4) 받은 파일 앞 4바이트가 'SCDS' 면 SoftCamp DRM 포장이다 → /krm(krm_com.py) 으로 평문 사본을 만든다.
주의: DWG 행은 파일이 아니라 EDISON 도면 참조(GetFileViewUrl → EDISON viewAndMarkup) 라 건너뛰고 docno 만 알려 준다.
      세션 쿠키를 파일에 저장하지 않는다(창을 닫으면 끝). 저장 위치 기본값은 skills/moc/downloads/<EWR>/.
"""
import asyncio
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ptw"))
sys.path.insert(0, str(HERE))
from ptw_direct import Session  # noqa: E402
import moc_direct  # noqa: E402

PORTAL = "https://htg.circle.hanwha.com/neo/services/portal/main.mvc"
MYSYSTEM = ("https://htg.circle.hanwha.com/neo/branch/common/slo/goSloTarget.mvc"
            "?authType=90&destination=https://ep.hanwha-total.net:44300/irj/portal")
MOC_HOME = "https://moc.hanwha-total.net:14001"
MOC_ENTRY = ("https://ep.hanwha-total.net:44300/irj/servlet/prt/portal/prtroot/controller.IViewInfo?type=URL2&target="
             f"{MOC_HOME}/Login/SloLogon?ReturnUrl={MOC_HOME}/MOC/ESBC100300100/Index?TabIndex=0&param=authType=2")
DOWNLOAD = MOC_HOME + "/Common/AttachFile/DownloadAttachFile"


def _safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip() or "file"


async def _list(ewr_nos):
    async with Session() as sess:
        return await moc_direct.attachments(sess, ewr_nos)


def _launch(p):
    for channel in ("msedge", "chrome", None):
        try:
            return p.chromium.launch(channel=channel, headless=False, args=["--start-maximized"]) if channel \
                else p.chromium.launch(headless=False, args=["--start-maximized"])
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError("브라우저를 띄울 수 없음 (py -3 -m playwright install chromium)")


def _moc_session(ctx, page, log=print, timeout=900):
    page.goto(PORTAL, wait_until="domcontentloaded")
    log("브라우저 창에서 Circle 로그인을 해 주세요(최대 15분).")
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if page.title() != "Login" and "login" not in page.url.lower():
                break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)
    else:
        raise TimeoutError("포털 로그인 대기 시간 초과")
    log("포털 로그인 확인. MySystem(EP) 연결 중...")
    page.goto(MYSYSTEM, wait_until="domcontentloaded", timeout=90000)
    for _ in range(45):                       # EP 포털까지 SLO 가 끝나길 기다린다
        if "ep.hanwha-total.net" in page.url:
            break
        time.sleep(2)
    else:
        raise RuntimeError("EP(MySystem) 에 닿지 못함: " + page.url[:120])
    time.sleep(3)
    log("EP 확인. MOC 연결 중...")
    page.goto(MOC_ENTRY, wait_until="domcontentloaded", timeout=90000)
    seen = set()
    for _ in range(60):
        urls = []
        for pg in ctx.pages:                  # 새 창(window.open)·프레임 어디에 열려도 잡는다
            for fr in pg.frames:
                urls.append(fr.url)
        for u in urls:
            if u.startswith(MOC_HOME):
                log("MOC 세션 확보: " + u[:80])
                return
        for u in urls:
            if u not in seen:
                seen.add(u)
                log("  ... " + u[:120])
        time.sleep(2)
    raise RuntimeError("MOC 세션을 만들지 못함(어느 창·프레임도 moc.hanwha-total.net 이 아님). 거친 주소: "
                       + " | ".join(sorted(seen))[:600])


def _download(ctx, attach_id: str, seq: str, out_dir: Path, hint_name: str = "") -> Path:
    r = ctx.request.post(DOWNLOAD, form={"AttachId": attach_id, "Seq": seq}, timeout=120000)
    if r.status != 200:
        raise RuntimeError(f"{attach_id}/{seq}: HTTP {r.status}")
    cd = r.headers.get("content-disposition", "")
    if not cd:                                # 파일이 아니라 로그인/오류 페이지가 온 것
        raise RuntimeError(f"{attach_id}/{seq}: 파일 응답이 아님(content-disposition 없음, "
                           f"{r.headers.get('content-type', '')}, {len(r.body())} bytes) — MOC 세션 없음")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd)
    name = urllib.parse.unquote(m.group(1)) if m else (hint_name or f"attach_{attach_id}_{seq}")
    body = r.body()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / _safe(name)
    path.write_bytes(body)
    drm = body[:4] == b"SCDS"
    print(f"  받음 {path.name} ({len(body) / 1024:,.0f} KB){' [DRM: /krm 필요]' if drm else ''}")
    return path


def main(argv):
    out_arg = argv[argv.index("--out") + 1] if "--out" in argv else None
    only = set(argv[argv.index("--only") + 1].lower().split(",")) if "--only" in argv else None
    skip = {"--out", "--only", "--attach"} | ({out_arg} if out_arg else set()) | \
           ({argv[argv.index("--only") + 1]} if "--only" in argv else set())
    items = [a for a in argv if a not in skip]
    jobs = []   # (attach_id, seq, out_dir, hint_name)
    if "--attach" in argv:
        base = Path(out_arg) if out_arg else HERE / "downloads" / "attach"
        for it in items:
            aid, seq = it.split(":")
            jobs.append((aid, seq, base, ""))
    else:
        ewrs = [e.upper().replace("-", "") for e in items]
        rows = asyncio.run(_list(ewrs))
        for r in rows:
            name = r["FILE_NAME_ORIGINAL"] or ""
            if moc_direct._DWG.match(name) or not r["FILE_PATH"]:
                print(f"  건너뜀 {name}: EDISON 도면 참조(파일 아님) → edison_find_drawing docno / 도면 수집기")
                continue
            ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
            if only and ext not in only:
                continue
            base = Path(out_arg) if out_arg else HERE / "downloads" / r["EWR_NO"]
            jobs.append((str(r["ATTACH_ID"]), str(r["SEQ"]), base, name))
        print(f"내려받을 첨부 {len(jobs)}건 (EWR {', '.join(ewrs)})")
    if not jobs:
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = _launch(p)
        ctx = browser.new_context(no_viewport=True, ignore_https_errors=True)
        try:
            _moc_session(ctx, ctx.new_page())
            for aid, seq, out_dir, hint in jobs:
                _download(ctx, aid, seq, out_dir, hint)
        finally:
            browser.close()
    dirs = sorted({str(j[2]) for j in jobs})
    print("저장 위치: " + "; ".join(dirs))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
