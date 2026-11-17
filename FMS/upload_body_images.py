# -*- coding: utf-8 -*-
"""공유폴더 수집본의 점검일보 사진(img*.png)을 VIBEHub 앱 저장소에 올린다.

앱은 eCMS-DT 미러(ecms.daily_report, 2026-07 이후)에서만 점검일보 사진을 받을 수 있어 그 전 점검일보는 사진이 비어 있다.
collect_body.py 가 eCMS 웹에서 받아 둔 수집본(공유폴더 ecms/고정장치검사/<공장>/<설비종류>/<점검일>_<id>_<항목>_<설비>/img*.png)을
앱 성적서 행(report_file)에 맞춰 POST /api/ecms/collected_images 로 올리면 화면의 '점검일보 사진' 칸이 그대로 채워진다.

  폴더 → 성적서 파일명: 앱 동봉 스냅샷(core/webapp/data/ecms_daily.sqlite)에서 (설비 키, 점검일, 점검위치, 항목) 이 같은 행.
    같은 점검이 성적서 PDF 마다 행으로 두 번 있으면(2,426행) 두 파일명 모두에 올린다.
  사진: 가로 1600px 이하 JPEG(품질 85)로 줄여 올린다(원본 PNG 평균 240KB → 약 100KB).
  로그인: EDISON 수집기와 같은 Playwright 프로필의 사본(_pw_profile_ecms)으로 Circle SSO 를 지난다(두 수집기가 동시에 돌 수 있게 사본).
  이어하기: data/upload_images_state.jsonl 의 ok 폴더와 앱의 /api/ecms/collected_images/have 를 건너뛴다.

사용:  py -3.12 FMS\\upload_body_images.py [--limit N] [--plant 이름] [--redo]
"""
from __future__ import annotations

import io
import json
import pathlib
import re
import shutil
import sqlite3
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapter as A  # noqa: E402

ROOT = HERE.parent
APP_DIR = ROOT / "Fixed-equipment-inspection" / "fixed-equipment-inspection"
SNAP = APP_DIR / "core" / "webapp" / "data" / "ecms_daily.sqlite"
PROFILE_SRC = pathlib.Path(r"D:\Cowork\EDISON\_pw_profile")
PROFILE = pathlib.Path(r"D:\Cowork\EDISON\_pw_profile_ecms")
STATE_P = HERE / "data" / "upload_images_state.jsonl"
LOG_P = HERE / "data" / "upload_images.log"
PROG_P = HERE / "data" / "upload_images_progress.json"
APP_URL = "https://vibe-hub.hanwha-total.net/synth/fixed-equipment-inspection/"
MAX_W = 1600
ARGS = sys.argv[1:]
LIMIT = int(ARGS[ARGS.index("--limit") + 1]) if "--limit" in ARGS else 0
PLANT = ARGS[ARGS.index("--plant") + 1] if "--plant" in ARGS else ""
REDO = "--redo" in ARGS


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(line)
    with LOG_P.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def mkey(t):
    return re.sub(r"\s+", "", str(t or "")).upper()


def npos(v):
    return re.sub(r"[\s/·,()\-]+", "", str(v or "")).upper()


def press_login(page):
    return page.evaluate("""()=>{const b=[...document.querySelectorAll('button,input[type=submit],input[type=button],a')]
        .find(x=>/로그인|login|sign in/i.test((x.value||'')+(x.textContent||'')+(x.id||'')+(x.className||'')));
        if(b){b.click(); return true} return false}""")


def index_rows():
    """공유폴더 색인(_index/*.jsonl) — 폴더마다 한 줄(뒤에 나온 줄이 이긴다)."""
    out = {}
    root = A._share_root()
    if not root:
        raise RuntimeError("공유폴더에 닿지 못함")
    for f in sorted((root / "_index").glob("*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if d.get("folder"):
                    out[d["folder"]] = d
    return root, out


def snapshot_map():
    """(설비 키, 점검일, 점검위치 키, 항목) → [report_file ...]"""
    m = {}
    c = sqlite3.connect(str(SNAP))
    for mk, mn, date, pos, item, rf in c.execute(
            "SELECT machine_key, machine_nm, check_date, position, pm_check_type, report_file FROM ecms_inspections WHERE report_file IS NOT NULL AND report_file <> ''"):
        for k in {mkey(mk), mkey(mn)}:
            if k:
                m.setdefault((k, date, npos(pos), (item or "").strip()), []).append(rf)
    return m


def report_files_for(snap, d):
    date, pos, item = d.get("check_date") or "", npos(d.get("position")), (d.get("check_item") or "").strip()
    for k in (mkey(d.get("machine")), mkey(d.get("machine_desc"))):
        if not k:
            continue
        hit = snap.get((k, date, pos, item))
        if hit:
            return list(dict.fromkeys(hit))
    # 점검위치가 색인과 스냅샷에서 다르게 적힌 경우: 위치를 빼고 날짜·항목만으로 하나만 맞으면 그것
    cands = []
    for k in (mkey(d.get("machine")), mkey(d.get("machine_desc"))):
        for (kk, dd, pp, ii), v in snap.items() if k else []:
            if kk == k and dd == date and ii == item:
                cands.extend(v)
    cands = list(dict.fromkeys(cands))
    return cands if 0 < len(cands) <= 2 else []


def load_state():
    st = {}
    if STATE_P.exists():
        for ln in STATE_P.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
                st[r["folder"]] = r
            except (ValueError, KeyError):
                pass
    return st


def to_jpeg(path):
    from PIL import Image
    im = Image.open(str(path))
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if im.width > MAX_W:
        im = im.resize((MAX_W, max(1, int(im.height * MAX_W / im.width))))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85, optimize=True)
    return b.getvalue(), im.width, im.height


def copy_profile(src, dst):
    """EDISON 수집기가 프로필을 쓰고 있어도 되게 파일마다 따로 복사하고 잠긴 파일은 건너뛴다(쿠키·로그인 상태만 있으면 된다)."""
    n = skipped = 0
    for sp in src.rglob("*"):
        rel = sp.relative_to(src)
        if sp.is_dir():
            (dst / rel).mkdir(parents=True, exist_ok=True)
            continue
        if sp.name in ("lockfile", "SingletonLock", "SingletonCookie", "SingletonSocket") or rel.parts[0] in ("Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache"):
            continue
        try:
            shutil.copy2(sp, dst / rel)
            n += 1
        except OSError:
            skipped += 1
    log(f"프로필 복사 {n}개, 잠겨서 건너뜀 {skipped}개")


class App:
    def __init__(self, p):
        self.p = p
        self.ctx = self.page = None

    def open(self):
        if not PROFILE.exists():
            log("프로필 사본 만들기", PROFILE)
            copy_profile(PROFILE_SRC, PROFILE)
        self.ctx = self.p.chromium.launch_persistent_context(str(PROFILE), headless=False, accept_downloads=False, viewport={"width": 1200, "height": 800})
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.page.set_default_navigation_timeout(90000)
        self.login()

    def login(self):
        self.page.goto(APP_URL + "?tag=E1-BA117")
        for i in range(600):
            time.sleep(3)
            if "vibe-hub.hanwha-total.net" in self.page.url and "fixed-equipment-inspection" in self.page.url:
                break
            if i % 3 == 0:
                try:
                    press_login(self.page)
                except Exception:  # noqa: BLE001
                    pass
        r = self.ctx.request.get(APP_URL + "api/header", timeout=60000)
        if not r.ok:
            raise RuntimeError(f"앱 로그인 실패 HTTP {r.status}")
        log("앱 로그인 확인", (r.json().get("user") or {}).get("userId", "") if r.headers.get("content-type", "").startswith("application/json") else "")

    def have(self):
        for _ in range(40):
            try:
                r = self.ctx.request.get(APP_URL + "api/ecms/collected_images/have", timeout=120000)
                if r.ok:
                    return r.json().get("have", {})
                log("have HTTP", r.status, "- 배포 중이면 기다린다")
            except Exception as e:  # noqa: BLE001
                log("have err", str(e)[:80])
            time.sleep(30)
        raise RuntimeError("앱 /have 응답 없음")

    def upload(self, rf, idx, folder, data, w, h):
        form = {"report_file": rf, "idx": str(idx), "folder": folder, "w": str(w), "h": str(h),
                "file": {"name": f"img{idx:02d}.jpg", "mimeType": "image/jpeg", "buffer": data}}
        for attempt in range(3):
            r = self.ctx.request.post(APP_URL + "api/ecms/collected_images", multipart=form, timeout=120000)
            if r.status == 401 and attempt == 0:
                log("앱 세션 만료 - 다시 로그인")
                self.login()
                continue
            if r.status in (502, 503, 504) and attempt < 2:
                time.sleep(20)
                continue
            if not r.ok:
                raise RuntimeError(f"upload HTTP {r.status} {r.text()[:100]}")
            j = r.json()
            if not j.get("ok"):
                raise RuntimeError("upload " + str(j)[:100])
            return j["id"]

    def close(self):
        try:
            if self.ctx:
                self.ctx.close()
        except Exception:  # noqa: BLE001
            pass


def main():
    from playwright.sync_api import sync_playwright
    STATE_P.parent.mkdir(parents=True, exist_ok=True)
    root, idx = index_rows()
    snap = snapshot_map()
    state = {} if REDO else load_state()
    folders = sorted(idx)
    if PLANT:
        folders = [f for f in folders if f.startswith(PLANT + "/")]
    log(f"색인 폴더 {len(folders)}개, 스냅샷 성적서 키 {len(snap)}개")
    n_ok = n_err = n_skip = n_img = n_nomap = n_noimg = n_old = 0
    snap_min = min((k[1] for k in snap), default="")
    log("스냅샷 첫 점검일", snap_min)
    t0 = time.time()
    with sync_playwright() as p:
        app = App(p)
        app.open()
        have = {} if REDO else app.have()
        log(f"앱에 이미 올라간 성적서 {len(have)}건")
        done = 0
        for folder in folders:
            done += 1
            if LIMIT and n_ok + n_err >= LIMIT:
                break
            if (state.get(folder) or {}).get("ok"):
                n_skip += 1
                continue
            d = idx[folder]
            rec = {"folder": folder, "ok": False, "t": time.strftime("%Y-%m-%d %H:%M")}
            if (d.get("check_date") or "") < snap_min:
                # 앱 스냅샷(2021-08 이후)에 없는 옛 점검은 붙일 행이 없다 - 공유폴더를 열지 않고 넘긴다(40,518폴더)
                n_old += 1
                continue
            try:
                imgs = sorted((root / folder).glob("img*.png"), key=lambda x: x.name)
                if not imgs:
                    rec.update(ok=True, images=0)
                    n_noimg += 1
                else:
                    rfs = report_files_for(snap, d)
                    if not rfs:
                        rec.update(err="성적서 행 없음", images=len(imgs))
                        n_nomap += 1
                    else:
                        if all(have.get(rf, 0) >= len(imgs) for rf in rfs):
                            rec.update(ok=True, images=len(imgs), skipped=True)
                            n_skip += 1
                        else:
                            ids = []
                            for i, ip in enumerate(imgs, 1):
                                data, w, h = to_jpeg(ip)
                                for rf in rfs:
                                    ids.append(app.upload(rf, i, folder, data, w, h))
                            rec.update(ok=True, images=len(imgs), report_files=len(rfs), ids=len(ids))
                            n_img += len(imgs)
                            n_ok += 1
            except Exception as e:  # noqa: BLE001
                rec["err"] = str(e)[:300]
                n_err += 1
            with STATE_P.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            state[folder] = rec
            if rec.get("images") and not rec.get("skipped"):
                log(json.dumps(rec, ensure_ascii=False))
            if done % 50 == 0:
                el = time.time() - t0
                PROG_P.write_text(json.dumps({"done": done, "total": len(folders), "ok": n_ok, "err": n_err, "skip": n_skip, "no_image": n_noimg,
                                              "no_row": n_nomap, "before_snapshot": n_old, "images": n_img, "elapsed_min": round(el / 60), "at": time.strftime("%Y-%m-%d %H:%M")},
                                             ensure_ascii=False), encoding="utf-8")
            if done % 500 == 0:
                log(f"== {done}/{len(folders)} ok {n_ok} err {n_err} skip {n_skip} 사진없음 {n_noimg} 행없음 {n_nomap} 사진 {n_img}장 {round((time.time()-t0)/60)}분")
        app.close()
    log(f"DONE ok {n_ok} err {n_err} skip {n_skip} 사진없음 {n_noimg} 행없음 {n_nomap} 사진 {n_img}장 {round((time.time()-t0)/60)}분")


if __name__ == "__main__":
    main()
