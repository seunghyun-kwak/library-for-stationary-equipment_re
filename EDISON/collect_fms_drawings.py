# -*- coding: utf-8 -*-
"""FMS 앱용 EDISON 도면 사진 수집 — Tower CUI 검사현황 앱과 같은 길.

  1) 앱 스냅샷(core/EDISON/edison_snapshot.sqlite)에서 태그의 도면을 고른다(설비도면 우선, GA·ASSEMBLY·OUTLINE 먼저, 태그당 N건).
  2) D:\\Cowork\\EDISON\\tools\\pw_dl_api.py 로 EDISON 웹 API(사용자 SSO 세션, Circle 로그인 버튼은 스크립트가 누름)에서 받는다.
     DWG/DGN 은 PDF 렌디션으로, PDF/TIF 는 원본으로 D:\\Cowork\\EDISON\\towers\\<TAG>\\ 에 저장된다.
  3) PDF(DRM 이면 Acrobat 으로 평문 사본) → PyMuPDF 로 쪽마다 PNG(가로 1800px), TIF → PIL 로 PNG.
     앱 static/edison_img/ 에 넣고 index.json 에 적는다. 앱은 기동 때 이것을 표에 적재해 EDISON 카드에 보인다.

사용:  py -3.12 EDISON\\collect_fms_drawings.py TAG [TAG ...] [--per-tag 8] [--no-download] [--no-render]
"""
import io
import json
import os
import pathlib
import re
import subprocess
import sqlite3
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT / "Fixed-equipment-inspection" / "fixed-equipment-inspection"
SNAP = APP / "core" / "EDISON" / "edison_snapshot.sqlite"
OUT = APP / "static" / "edison_img"
EDISON = pathlib.Path(r"D:\Cowork\EDISON")
TOWERS = EDISON / "towers"
PLAN = EDISON / "tools" / "fms_dl_plan.json"
RESULT = EDISON / "tools" / "fms_dl_result.jsonl"
PY = sys.executable

POS = re.compile(r"GENERAL ARRANGEMENT|GENERAL ASSEMBLY|ASSEMBLY|ASS'Y|OUTLINE|ELEVATION|ORIENTATION|BODY|SHELL|VESSEL|COLUMN|HEATER|BUNDLE|TUBE|"
                 r"HEADER BOX|CASING|RADIANT|CONVECTION|COIL|SETTING|SKETCH|SECTION|PLAN", re.I)
NEG = re.compile(r"NAME PLATE|LIFTING|TAILING|LADDER|PLATFORM|PIPE SUPPORT|CLIP|TEMPLATE|DAVIT|ANCHOR|GASKET|PARTS LIST|SPARE|N\.D\.E|CERTIFICATE|"
                 r"CALCULATION|SHIPPING|WALKWAY|3D MODEL|STEEL STRUCTURE|DUCT|INSULATION SUPPORT|BOLT|PAINT", re.I)
EXT_OK = (".DWG", ".DGN", ".PDF", ".TIF", ".TIFF")


def pick_docs(tag, per_tag):
    with sqlite3.connect(str(SNAP)) as c:
        rows = c.execute("""SELECT d.docno, d.class2, d.descr, d.filename, d.rev FROM doctag dt JOIN doc d ON d.docno=dt.docno
                            WHERE dt.tagno=? AND d.filename IS NOT NULL AND d.filename<>''""", (tag.upper(),)).fetchall()
    def rank(r):
        docno, cls, desc, fn, rev = r
        ext = pathlib.PurePath(fn).suffix.upper()
        if ext not in EXT_OK:
            return None
        s = 0
        if (cls or "").startswith("equipment drawing"):
            s += 40
        elif cls == "P&ID":
            s += 20
        elif (cls or "").startswith("equipment"):
            s += 10
        else:
            return None
        d = desc or ""
        if POS.search(d):
            s += 15
        if NEG.search(d):
            s -= 30
        if re.search(r"\b(1 ?OF ?\d|1/\d)\b", d):
            s += 3
        return -s
    cands = [(rank(r), r) for r in rows]
    cands = [(k, r) for k, r in cands if k is not None]
    cands.sort(key=lambda x: (x[0], x[1][0]))
    return [{"docno": r[0], "file": r[3], "title": r[2] or "", "class": r[1]} for _, r in cands[:per_tag]]


def is_drm(p):
    with open(p, "rb") as f:
        return f.read(5) == b"SCDSA"   # SoftCamp DRM 판형 SCDSA002·SCDSA004(2026-12 신규) 모두 Acrobat 으로 푼다


def acrobat_copy(src, dst):
    import win32com.client as win32
    av = win32.Dispatch("AcroExch.AVDoc")
    if not av.Open(str(src), "fms"):
        raise RuntimeError("Acrobat could not open " + src.name)
    pd = av.GetPDDoc()
    pd.Save(1, str(dst))
    pd.Close()
    av.Close(True)


def render_pdf(path, width=1800, max_pages=6):
    """쪽마다 (seq, png, w, h, scan). scan=True 는 벡터 선이 없는 스캔본(회색 단계를 더 남겨야 한다)."""
    import fitz
    src = path
    tmp = None
    if is_drm(path):
        tmp = pathlib.Path(tempfile.gettempdir()) / ("fms_" + path.stem + ".pdf")
        acrobat_copy(path, tmp)
        src = tmp
    out = []
    try:
        doc = fitz.open(str(src))
        for i, page in enumerate(doc):
            if i >= max_pages:
                break
            w = width
            scan = bool(page.get_images())
            if scan and not page.get_drawings():
                # 스캔본(그림만 있는 쪽)은 원본 그림 폭보다 크게 그려도 선명해지지 않는다 - 원본 폭까지만
                try:
                    iw = max(doc.extract_image(x[0])["width"] for x in page.get_images())
                    w = min(width, max(iw, 1800))
                except Exception:  # noqa: BLE001
                    pass
            z = w / max(page.rect.width, 1)
            pix = page.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False)
            out.append((i + 1, pix.tobytes("png"), pix.width, pix.height, scan))
        doc.close()
    finally:
        if tmp and tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return out


def render_tif(path, width=1800, max_pages=6):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None  # 고해상도 스캔 TIF(2억 화소 이상)가 압축 폭탄 한도에 걸려 실패하던 것을 푼다
    if is_drm(path):
        raise RuntimeError("DRM TIF — Acrobat 으로 못 연다 (htc-drm 해제 필요)")
    im = Image.open(str(path))
    out = []
    for i in range(getattr(im, "n_frames", 1)):
        if i >= max_pages:
            break
        im.seek(i)
        fr = im.convert("L")
        if fr.width > width:
            fr = fr.resize((width, int(fr.height * width / fr.width)))
        b = io.BytesIO(); fr.save(b, "PNG", optimize=True)
        out.append((i + 1, b.getvalue(), fr.width, fr.height, True))
    return out


def shrink_png(data, colors=16):
    """선화라 회색 팔레트로 줄이면 크기가 1/4~1/6 로 준다. 벡터 도면은 4단계면 충분하고(5200px 기준 약 330KB), 스캔본은 16단계."""
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("L").quantize(colors=colors)
    b = io.BytesIO(); im.save(b, "PNG", optimize=True)
    return b.getvalue()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    per_tag = int(sys.argv[sys.argv.index("--per-tag") + 1]) if "--per-tag" in sys.argv else 8
    tags = [a.upper() for a in args]
    if not tags:
        print(__doc__); return
    plan = {t: {"dl": pick_docs(t, per_tag)} for t in tags}
    for t, v in plan.items():
        print(t, len(v["dl"]), "docs:", "; ".join(d["docno"] for d in v["dl"]))
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    if "--no-download" not in sys.argv:
        env = dict(os.environ, DL_PLAN=PLAN.name, DL_RESULT=RESULT.name)
        print("== download via pw_dl_api.py (headed browser; Circle login button is pressed automatically)")
        rc = subprocess.call([PY, str(EDISON / "tools" / "pw_dl_api.py")] + tags, cwd=str(EDISON), env=env)
        print("download rc", rc)
    if "--no-render" in sys.argv:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    idx_p = OUT / "index.json"
    index = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() else []
    have = {(e["docno"], e["seq"]) for e in index}
    results = {}
    if RESULT.exists():
        for ln in RESULT.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("ok"):
                results[(r["tag"], r["docno"])] = r
    n_new = 0
    for t, v in plan.items():
        for d in v["dl"]:
            r = results.get((t, d["docno"]))
            if not r:
                print("  skip (not downloaded):", t, d["docno"]); continue
            src = TOWERS / t / r["saved"]
            if not src.exists():
                print("  skip (file missing):", src); continue
            try:
                ext = src.suffix.upper()
                pages = [pg[:4] for pg in (render_pdf(src) if ext == ".PDF" else render_tif(src) if ext in (".TIF", ".TIFF") else [])]
            except Exception as e:  # noqa: BLE001
                print("  render fail:", src.name, str(e)[:120]); continue
            if not pages:
                print("  no pages:", src.name); continue
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", d["docno"])[:80]
            for seq, png, w, h in pages:
                if (d["docno"], seq) in have:
                    continue
                png = shrink_png(png)
                fn = f"{safe}_{seq}.png"
                (OUT / fn).write_bytes(png)
                index.append({"file": fn, "docno": d["docno"], "tag": t, "seq": seq, "name": f"{d['docno']} · {d['title']}"[:160],
                              "w": w, "h": h, "src_file": r["saved"]})
                have.add((d["docno"], seq)); n_new += 1
            print(f"  {t} {d['docno']}: {len(pages)} page(s)")
    idx_p.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum((OUT / e["file"]).stat().st_size for e in index if (OUT / e["file"]).exists())
    print(f"== index {len(index)} images (+{n_new}), {total // 1024} KB in {OUT}")


if __name__ == "__main__":
    main()
