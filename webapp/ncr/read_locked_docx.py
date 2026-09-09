"""본문(.mht)이 암호화되어 못 읽은 NCR 을 첨부 .docx 로 직접 읽는다.

.mht 9,060개 중 250개는 파일 자체가 암호화되어 있어(2020~2022년에 몰려 있다)
평문 파싱이 안 된다. 그중 **설비태그도 못 붙인 건**만 여기서 Word 로 직접 연다.
DRM 이 걸려 있어도 이 PC 의 DRM 클라이언트가 읽기 권한을 주면 Word 는 열 수 있다.

전량을 이렇게 열지 않는 이유: Word COM 은 한 건씩 직렬로만 돌아 느리고, 모달
대화상자 하나에 멈춘다. 정말 다른 방법이 없는 건만 대상으로 한다(현재 28건).

주의 — 다른 세션이 띄운 Word 를 건드리지 않는다:
  · Dispatch 가 아니라 DispatchEx 로 **내 전용 인스턴스**를 띄운다.
  · 끝낼 때 내가 만든 Application 만 Quit 한다. 이름으로 프로세스를 죽이지 않는다.

사용:
    py -3.12 webapp\\ncr\\read_locked_docx.py            대상 자동 선정 후 실행
    py -3.12 webapp\\ncr\\read_locked_docx.py --list     대상만 출력하고 끝
"""
import os
import re
import sqlite3
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # webapp
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ncr_open as N            # noqa: E402
import extract_mht as X         # noqa: E402

OUT_DB = X.OUT_DB

# Word 가 한 건에 매달리면 여기서 끊는다. 열리는 건 보통 2~3초다.
PER_FILE_SEC = 60


def targets():
    """본문도 없고 설비태그도 없는 미결 건 + 그 문서의 읽을 만한 첨부."""
    rows, _ = N.scan_cached()
    want = [r for r in rows if not r["has_body"] and not r["tags"]]
    nc = N._open(N.NCR_DB)
    out = []
    for r in want:
        for a in nc.execute(
                "SELECT original_name, relative_path, extension FROM attachments "
                "WHERE document_key=? AND extension IN ('.docx','.doc') "
                "ORDER BY relative_path", (r["document_key"],)):
            p = X.resolve(a["relative_path"])
            if os.path.exists(p):
                out.append({"document_key": r["document_key"], "title": r["title"],
                            "date": r["date"], "path": p, "name": a["original_name"]})
                break
    nc.close()
    return out


def doc_text(doc):
    """본문 + 표 안 글자. 보수요청서는 표에 든 경우가 많아 표를 따로 훑는다."""
    parts = [(doc.Content.Text or "")]
    try:
        for i in range(1, doc.Tables.Count + 1):
            t = doc.Tables(i)
            for r in range(1, t.Rows.Count + 1):
                cells = []
                for c in range(1, t.Columns.Count + 1):
                    try:
                        v = t.Cell(r, c).Range.Text or ""
                    except Exception:
                        continue        # 병합 셀은 Cell() 이 예외를 던진다
                    v = v.replace("\r\x07", " ").replace("\x07", "").strip()
                    if v:
                        cells.append(v)
                if cells:
                    parts.append(" | ".join(cells))
    except Exception:
        pass
    t = "\n".join(parts).replace("\r", "\n").replace("\x07", " ")
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return "\n".join(l.strip() for l in t.splitlines() if l.strip())


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tg = targets()
    print("대상 %d건" % len(tg), flush=True)
    for t in tg:
        print("   %s  %s" % (t["date"], t["title"][:74]))
    if "--list" in sys.argv:
        return 0
    if not tg:
        return 0

    import pythoncom
    import win32com.client as win32
    pythoncom.CoInitialize()

    ec = N._open(N.ECMS_DB)
    nc = N._open(N.NCR_DB)
    vocab = N._vocab(ec, nc)
    sfx = N.suffix_index(vocab)
    ec.close()
    nc.close()

    out = sqlite3.connect(OUT_DB)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    wd = win32.DispatchEx("Word.Application")     # 내 전용 인스턴스
    wd.Visible = False
    wd.DisplayAlerts = 0
    ok = fail = 0
    try:
        for i, t in enumerate(tg, 1):
            doc = None
            t0 = time.time()
            try:
                doc = wd.Documents.Open(t["path"], ReadOnly=True, AddToRecentFiles=False,
                                        ConfirmConversions=False, Visible=False)
                text = doc_text(doc)
            except Exception as e:
                print("  ! %s  %s" % (t["name"][:50], e), flush=True)
                text = ""
            finally:
                if doc is not None:
                    try:
                        doc.Close(False)
                    except Exception:
                        pass

            if len(text) < 50:
                fail += 1
                print("  %d/%d  실패  %s" % (i, len(tg), t["title"][:56]), flush=True)
                continue

            rec = X.parse(text, vocab, sfx)
            # Word 로 읽은 것은 결재선 표가 없어 cut_body 가 잘라낼 게 없다.
            # 본문이 통째로 남으므로 그대로 쓴다.
            out.execute(
                "UPDATE ncr_body SET ncr_no=?, plant_unit=?, item_no=?, inspection_date=?,"
                " inspector=?, sec_title=?, sec_info=?, sec_issue=?, sec_cause=?,"
                " sec_plan=?, tags=?, body=?, chars=?, err='', imported_at=?"
                " WHERE document_key=?",
                (rec["ncr_no"], rec["plant_unit"], rec["item_no"], rec["inspection_date"],
                 rec["inspector"], rec["sec_title"], rec["sec_info"], rec["sec_issue"],
                 rec["sec_cause"], rec["sec_plan"], rec["tags"], rec["body"],
                 rec["chars"], now, t["document_key"]))
            out.commit()
            ok += 1
            print("  %d/%d  %.1fs  태그[%s]  %s" % (
                i, len(tg), time.time() - t0, rec["tags"] or "-",
                t["title"][:50]), flush=True)
    finally:
        try:
            wd.Quit()                              # 내가 띄운 것만 닫는다
        except Exception:
            pass
        out.close()
    print("\n성공 %d · 실패 %d" % (ok, fail))
    return 0


if __name__ == "__main__":
    sys.exit(main())
