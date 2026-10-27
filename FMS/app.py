# -*- coding: utf-8 -*-
"""FMS — 공무 설비관리시스템 (고정장치 360 통합조회). 별도 서버, 기본 포트 5100.

디자인은 stitch_ (3)/code.html, 데이터는 기존 모듈(adapter.py 참고). 기존 5000 서버와 독립이다.
    python FMS/app.py [port]
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import adapter as A  # noqa: E402
import qna_store as Q  # noqa: E402

app = Flask(__name__, template_folder=str(HERE / "templates"), static_folder=str(HERE / "static"))
app.config["JSON_AS_ASCII"] = False


@app.route("/")
def index():
    return render_template("fms.html", tag=(request.args.get("tag") or "").strip(),
                           header=A.header(), default_tag=A.default_tag())


def _qna():
    return Q


def _qna_who(p):
    """글쓴이 — 로컬 서버는 로그인이 없으니 화면에서 적은 이름을 쓴다(공유 링크로 들어온 다른 PC 포함)."""
    return ((p.get("author") or "").strip()[:60], "", (p.get("dept") or "").strip()[:60])


# ---------------------------------------------------------------- 헤더·검색
@app.route("/api/header")
def api_header():
    return jsonify(A.header())


@app.route("/api/search")
def api_search():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify([])
    return jsonify(A.search(q))


# ---------------------------------------------------------------- 설비 탭
def _eq_or_404(tag):
    eq = A.equipment(tag)
    if not eq:
        abort(404, f"설비 {tag} 의 이력이 없습니다")
    return eq


@app.route("/api/equipment/<path:tag>")
def api_equipment(tag):
    return jsonify(_eq_or_404(tag))


@app.route("/api/equipment/<path:tag>/edison")
def api_edison(tag):
    return jsonify(A.edison(tag))


@app.route("/api/equipment/<path:tag>/ecms")
def api_ecms(tag):
    return jsonify(A.ecms_logs(tag, limit=int(request.args.get("limit") or 200)))


@app.route("/api/equipment/<path:tag>/ncr")
def api_ncr(tag):
    return jsonify(A.ncrs(tag))


@app.route("/api/equipment/<path:tag>/maps")
def api_maps(tag):
    return jsonify(A.maps(tag))


@app.route("/api/equipment/<path:tag>/damage")
def api_damage(tag):
    return jsonify(A.damage(tag))


@app.route("/api/equipment/<path:tag>/rbi")
def api_rbi(tag):
    return jsonify(A.rbi(tag))


# ---------------------------------------------------------------- 요약창
@app.route("/api/summary/<kind>")
def api_summary(kind):
    fn = {"equipment": A.summary_equipment, "task": A.summary_task, "ai": A.summary_ai}.get(kind)
    if not fn:
        abort(404)
    return jsonify(fn())


@app.route("/api/ecms/collected")
def api_ecms_collected():
    """공유폴더에 수집된 점검 1건 — 사진 목록과 성적서 소견 원문. 행을 펼칠 때만 부른다."""
    d = request.args.get("dir", "")
    return jsonify({"photos": A.share_photos(d), "body": A.share_body(d),
                    "files": A.share_files(d)})


@app.route("/ecms/file")
def ecms_file():
    """수집본 첨부 한 개를 내려받는다(성적서 PDF·점검 기록표 등)."""
    f = A.photo_path(request.args.get("p", ""), images_only=False)
    if not f:
        abort(404)
    name = request.args.get("name") or f.name
    return send_file(str(f), as_attachment=True, download_name=name)


@app.route("/ecms/photo")
def ecms_photo():
    """수집해둔 eCMS 점검 사진 한 장. p 는 webapp/ecms/reports 아래 상대경로."""
    f = A.photo_path(request.args.get("p", ""))
    if not f:
        abort(404)
    return send_file(str(f), max_age=86400)


@app.route("/api/ecms/report_text", methods=["POST"])
def api_ecms_report_text():
    """eCMS 성적서 본문 — 수집 파이프라인이 로컬에 받아둔 텍스트만 돌려준다.

    사내 eCMS 에서 직접 받아오지는 않는다(쿠키·SSO 필요). 없는 건은
    webapp/ecms/fetch_pm_reports.py 로 먼저 내려받아야 한다."""
    rf = (request.get_json(silent=True) or {}).get("report_file", "")
    f = A.report_text_path(rf)
    if not f:
        return jsonify({"ok": False, "error": "이 성적서는 아직 로컬에 없습니다 — ecms/fetch_pm_reports.py 로 먼저 내려받으세요"}), 404
    try:
        return jsonify({"ok": True, "body": f.read_text(encoding="utf-8", errors="replace"),
                        "source": "로컬 캐시 " + f.name})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


# ---------------------------------------------------------------- 쓰기 (업무흐름 DB)
@app.route("/api/ecms/log", methods=["POST"])
def api_ecms_log():
    p = request.get_json(silent=True) or {}
    if not p.get("eq_id") or not (p.get("finding") or "").strip():
        return jsonify({"error": "설비와 검사내용은 필수입니다."}), 400
    try:
        return jsonify({"ok": True, **A.add_field_log(p),
                        "note": "업무흐름 DB(inspection.db)에 검사결과로 저장했습니다. 사내 eCMS 원본에는 쓰지 않습니다."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/maps/extract", methods=["POST"])
def api_maps_extract():
    """이 설비의 MAPS 보고서(.docx) 본문을 지금 뽑는다 — Word COM 이라 pywin32 있는 py -3 로 따로 띄운다.

    DRM 복호화가 직렬이라 건당 수 초~수십 초. 설비 하나 분량만 받는 용도."""
    tag = ((request.get_json(silent=True) or {}).get("tag") or "").strip()
    if not tag:
        return jsonify({"error": "설비는 필수입니다."}), 400
    script = str(HERE / "extract_maps_text.py")
    try:
        r = subprocess.run(["py", "-3", "-X", "utf8", script, "--tag", tag], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=900,
                           cwd=str(HERE.parent))
    except subprocess.TimeoutExpired:
        return jsonify({"error": "15분 안에 끝나지 않았습니다 — 나머지는 다음에 이어서"}), 504
    except FileNotFoundError:
        return jsonify({"error": "py 런처(pywin32 파이썬)를 찾지 못했습니다"}), 500
    tail = (r.stdout or "").strip().splitlines()[-1:] or [""]
    if r.returncode != 0:
        return jsonify({"error": (r.stderr or tail[0] or "추출 실패")[-400:]}), 500
    return jsonify({"ok": True, "log": tail[0]})


@app.route("/api/maps/report", methods=["POST"])
def api_maps_report():
    p = request.get_json(silent=True) or {}
    if not p.get("eq_id"):
        return jsonify({"error": "설비는 필수입니다."}), 400
    try:
        return jsonify({"ok": True, **A.add_report_record(p),
                        "note": "보고서 기록을 업무흐름 DB에 남겼습니다. MAPS 원본 시스템에는 쓰지 않습니다."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/ncr/draft", methods=["POST"])
def api_ncr_draft():
    p = request.get_json(silent=True) or {}
    if not (p.get("finding") or "").strip():
        return jsonify({"error": "검사 소견(문제점)을 입력하세요."}), 400
    try:
        return jsonify(A.ncr_draft(p))
    except Exception as e:
        return jsonify({"error": f"초안 생성 실패: {e}"}), 500


@app.route("/api/ncr/issue", methods=["POST"])
def api_ncr_issue():
    p = request.get_json(silent=True) or {}
    if not p.get("eq_id") or not (p.get("title") or "").strip():
        return jsonify({"error": "설비와 제목은 필수입니다."}), 400
    try:
        nid = A.issue_ncr({k: p.get(k) for k in
                           ("eq_id", "eq_name", "plant", "title", "urgency", "dm_id", "dm_name", "codes",
                            "issue_date", "owner", "sections", "result_id") if p.get(k) not in (None, "")})
        return jsonify({"ok": True, "id": nid})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------------------- Q&A (헤더 우측 상단 — 질문·불만사항·개선요청, 앱 전용 DB)
@app.route("/api/qna")
def api_qna_list():
    try:
        q = _qna()
        return jsonify({"items": q.qna_list(status=request.args.get("status") or None, limit=int(request.args.get("limit") or 300)),
                        **q.qna_counts()})
    except Exception as e:  # noqa: BLE001
        return jsonify({"items": [], "total": 0, "open": 0, "error": str(e)}), 500


@app.route("/api/qna/counts")
def api_qna_counts():
    try:
        return jsonify(_qna().qna_counts())
    except Exception as e:  # noqa: BLE001
        return jsonify({"total": 0, "open": 0, "error": str(e)}), 500


@app.route("/api/qna", methods=["POST"])
def api_qna_add():
    p = request.get_json(silent=True) or {}
    title, body = (p.get("title") or "").strip(), (p.get("body") or "").strip()
    if not title or not body:
        return jsonify({"error": "제목과 내용은 필수입니다."}), 400
    author, author_id, dept = _qna_who(p)
    if not author:
        return jsonify({"error": "작성자를 입력하세요."}), 400
    try:
        qid = _qna().qna_add({"category": p.get("category"), "title": title[:200], "body": body[:5000],
                              "eq_id": (p.get("eq_id") or "").strip().upper()[:60] or None,
                              "author": author, "author_id": author_id, "dept": dept})
        return jsonify({"ok": True, "id": qid})
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": str(e)}), 500


@app.route("/api/qna/<int:qid>/reply", methods=["POST"])
def api_qna_reply(qid):
    p = request.get_json(silent=True) or {}
    body = (p.get("body") or "").strip()
    if not body:
        return jsonify({"error": "답글 내용을 입력하세요."}), 400
    author, author_id, _ = _qna_who(p)
    try:
        return jsonify({"ok": True, "id": _qna().qna_reply(qid, body[:5000], author=author, author_id=author_id)})
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": str(e)}), 500


@app.route("/api/qna/<int:qid>/status", methods=["POST"])
def api_qna_status(qid):
    p = request.get_json(silent=True) or {}
    try:
        _qna().qna_set_status(qid, (p.get("status") or "").strip())
        return jsonify({"ok": True})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------------------- 파일
@app.route("/edison/<path:filename>")
def edison_file(filename):
    f = (A.EDISON_DIR / filename).resolve()
    if not str(f).startswith(str(A.EDISON_DIR.resolve())) or not f.exists():
        abort(404)
    return send_file(str(f))


# ---- 디자인 원본(stitch) 공유 --------------------------------------------------
DESIGN_DIR = HERE.parent / "stitch_" / "stitch_ (3)"
_TW_CDN = '<script src="https://cdn.tailwindcss.com"></script>'
_TW_LOCAL = """<script src="/static/vendor/tailwind.js" onerror="var s=document.createElement('script');s.src='https://cdn.tailwindcss.com';document.head.appendChild(s)"></script>"""


@app.route("/design")
@app.route("/design/")
def design_index():
    """stitch 디자인 원본 code.html 을 그대로 보여준다(파일은 수정하지 않음).
    Tailwind 만 FMS 에 받아둔 사본으로 바꿔 넣어 인터넷이 막힌 PC 에서도 레이아웃이 깨지지 않게 한다.
    폰트(Google Fonts)·예시 이미지(googleusercontent) 는 원본 그대로 외부에서 온다."""
    f = DESIGN_DIR / "code.html"
    if not f.exists():
        abort(404)
    html = f.read_text(encoding="utf-8").replace(_TW_CDN, _TW_LOCAL, 1)
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/design/<path:filename>")
def design_file(filename):
    """DESIGN.md, screen.png 등 같은 폴더의 나머지 파일. code.html 은 Tailwind 치환된 /design 으로."""
    if filename == "code.html":
        return design_index()
    f = (DESIGN_DIR / filename).resolve()
    if not str(f).startswith(str(DESIGN_DIR.resolve())) or not f.is_file():
        abort(404)
    if f.suffix.lower() == ".md":
        return f.read_text(encoding="utf-8"), 200, {"Content-Type": "text/plain; charset=utf-8"}
    return send_file(str(f))


@app.route("/open")
def open_file():
    """MAPS·NCR 첨부를 이 PC 의 탐색기로 연다 (서버가 사용자 PC 에서 도는 전제)."""
    sa = A.MOD.get("search_all")
    if not sa:
        return jsonify({"error": "통합검색 모듈 없음"}), 400
    full = sa.open_path(request.args.get("source", ""), request.args.get("path", ""))
    if not full:
        return jsonify({"error": "파일을 찾을 수 없습니다"}), 404
    subprocess.Popen(["explorer", full])
    return jsonify({"ok": True})


def share_urls(port: int) -> list[str]:
    """다른 PC 에서 접속할 수 있는 주소들 — 호스트명(고정) 우선, IP(DHCP 라 바뀔 수 있음) 다음."""
    import socket
    urls = []
    host = socket.gethostname()
    if host:
        urls.append(f"http://{host}:{port}")
        try:
            fqdn = socket.getfqdn()
            if fqdn and fqdn.lower() != host.lower():
                urls.append(f"http://{fqdn}:{port}")
        except Exception:
            pass
    try:
        for ip in sorted({a[4][0] for a in socket.getaddrinfo(host, None, socket.AF_INET)}):
            if not ip.startswith(("127.", "169.254.")):
                urls.append(f"http://{ip}:{port}")
    except Exception:
        pass
    return urls


@app.route("/api/status")
def api_status():
    port = request.host.rsplit(":", 1)[-1] if ":" in request.host else "80"
    return jsonify({"modules": {k: bool(v) for k, v in A.MOD.items() if not k.endswith("_err")},
                    "errors": {k: v for k, v in A.MOD.items() if k.endswith("_err") and v},
                    "status": A.status_map(),
                    "share_urls": share_urls(int(port))})


def _warm_up():
    """NCR 아카이브 스캔(공유폴더)은 첫 호출에 30초쯤 걸린다. 기동 직후 백그라운드로 미리 돈다."""
    try:
        no = A.MOD.get("ncr_open")
        if no and no.available():
            no.scan_cached()
        dl = A.MOD.get("dm_link")
        if dl and dl.available():
            dl.mechanisms()
    except Exception:
        pass


if __name__ == "__main__":
    import threading
    threading.Thread(target=_warm_up, daemon=True).start()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5100
    try:
        from waitress import serve
        print(f"FMS server: http://localhost:{port}")
        print("  share links (other PCs on the company network):")
        for u in share_urls(port):
            print(f"    {u}")
        sys.stdout.flush()
        serve(app, host="0.0.0.0", port=port, threads=8)
    except ImportError:
        app.run(host="0.0.0.0", port=port, debug=False)
