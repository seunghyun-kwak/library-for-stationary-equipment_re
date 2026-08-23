"""
정적 HTML 생성기
equipment.json + Jinja2 템플릿 → GitHub Pages 용 정적 파일 (docs/)
"""
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader

ROOT      = Path(__file__).parent
WEBAPP    = ROOT / "webapp"
DATA      = WEBAPP / "data" / "equipment.json"
STATIC_SRC = WEBAPP / "static"
OUT       = ROOT / "docs"


def _fix_index(html: str) -> str:
    html = re.sub(r'href="/equipment/([^"]+)"',
                  lambda m: f'href="equipment_{m.group(1)}.html"', html)
    html = html.replace('src="/static/', 'src="static/')
    html = html.replace('href="/static/', 'href="static/')
    html = html.replace('href="/"', 'href="index.html"')
    return html


def _fix_detail(html: str) -> str:
    html = html.replace('href="/"', 'href="index.html"')
    html = html.replace('src="/static/', 'src="static/')
    html = html.replace('href="/static/', 'href="static/')
    # API / 업로드 / 다운로드 엔드포인트는 정적 환경에서 동작 안 함 — 빈 # 로 치환
    html = re.sub(r"(href|src)=['\"]/(download|upload|generate|view|api)/[^'\"]*['\"]",
                  r'\1="#"', html)
    return html


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    equipments = data["equipments"]

    env = Environment(loader=FileSystemLoader(str(WEBAPP / "templates")))
    # urlencode 필터 등록
    env.filters["urlencode"] = lambda s: quote(str(s), safe="")
    # request 목 객체 (base.html의 request.endpoint 참조용)
    mock_request = SimpleNamespace(endpoint="index")
    env.globals["request"] = mock_request

    # 출력 디렉터리 초기화
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    # GitHub Pages가 Jekyll 처리를 건너뛰도록
    (OUT / ".nojekyll").write_text("")

    # 정적 파일 복사
    if STATIC_SRC.exists():
        shutil.copytree(STATIC_SRC, OUT / "static")
        print("static/ 복사 완료")

    # ── index.html ──────────────────────────────────────────────────
    mock_request.endpoint = "index"
    tpl = env.get_template("index.html")
    html = tpl.render(equipments=equipments)
    (OUT / "index.html").write_text(_fix_index(html), encoding="utf-8")
    print("index.html 생성")

    # ── 설비별 상세 페이지 ─────────────────────────────────────────
    mock_request.endpoint = "equipment_detail"
    tpl = env.get_template("detail.html")

    for eq in equipments:
        timeline = []
        for h in eq.get("history", []):
            timeline.append({**h, "source_type": "ECMS"})
        for n in eq.get("ncr", []):
            timeline.append({**n, "source_type": "NCR"})
        for r in eq.get("reports", []):
            timeline.append({**r, "source_type": "MAPS"})
        timeline.sort(key=lambda x: x.get("date", ""), reverse=True)

        html = tpl.render(
            eq=eq, timeline=timeline,
            drawings=[], sheet_forms=[], ncr_forms=[], etc_forms=[],
        )
        fname = f"equipment_{eq['id']}.html"
        (OUT / fname).write_text(_fix_detail(html), encoding="utf-8")
        print(f"  {fname}")

    total = len(equipments) + 1
    print(f"\n완료: {total}개 파일 → docs/")
    print("다음 단계: docs/ 폴더를 GitHub에 push → Pages 설정")


if __name__ == "__main__":
    main()
