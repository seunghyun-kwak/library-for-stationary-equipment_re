"""성적서 PDF 에서 뽑은 소견 원문을 캐시에 적재한다.

eCMS 일일점검 테이블에는 소견 텍스트 컬럼이 없다. 판정(양호/조치필요/…)까지만 있고
"무엇이 어떻게 잘못됐는가" 는 성적서 PDF 안에만 있다. 그 본문을 여기에 담는다.

입력: 텍스트 파일이 들어 있는 디렉토리.
      파일명은 성적서 PDF 이름과 같아야 한다 (확장자만 .txt).
      예) 고정장치검사_NCC팀_E1-EA1117A_WRgR....pdf  →  ...WRgR....txt
      파일명에서 마지막 '_' 뒤 해시로 매칭하므로 앞부분이 조금 달라도 붙는다.

사용:
    py -3.12 webapp\\ecms\\import_report_text.py <텍스트디렉토리> [sqlite경로]

추출 방법은 README_ecms.md 의 '성적서 소견' 절 참고. MCP sql 도구에서
`read_files(...) + ai_parse_document(content)` 한 쿼리로 본문이 나온다 (건당 약 9초 —
소수 건용. 전량은 Databricks 배치가 맞다).
"""
import os
import re
import sqlite3
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # webapp
DEFAULT_DB = os.path.join(HERE, "data", "ecms_daily.sqlite")

SCHEMA = """
CREATE TABLE IF NOT EXISTS report_text (
    report_key TEXT PRIMARY KEY,   -- 성적서 파일명 끝의 해시. 매칭 키
    report_file TEXT,              -- 원본 PDF 파일명
    body       TEXT,               -- 소견 원문
    chars      INTEGER,
    imported_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_rt_file ON report_text(report_file);
"""

# 성적서 파일명 끝의 base64url 해시 (43자 안팎)
HASH_RE = re.compile(r"_([A-Za-z0-9_\-]{20,})$")

# 새 줄로 떨어뜨릴 항목 머리 — 번호, 글머리표, 대괄호 제목
ITEM_RE = re.compile(r"^\s*(?:\d+[).]|[-*·□◦▷]|\[)")


def reflow(text):
    """PDF 에서 뽑은 조각난 줄을 문장 단위로 다시 잇는다.

    성적서 본문은 CID 폰트로 그려져 있어 추출하면 한 문장이 여러 줄로 쪼개진다.
    ('[SD] NCC' / '팀' / 'E1-BA117' / '계획정지 개방검사' …)
    항목 머리(1), -, [ …)로 시작하는 줄만 새 줄로 두고 나머지는 앞줄에 붙인다.
    한국어라 이어붙일 때 공백을 넣지 않는다 — 원문에 이미 필요한 공백이 있다."""
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if not out or ITEM_RE.match(line):
            out.append(line.strip())
        else:
            out[-1] = out[-1] + line if out[-1].endswith(" ") else out[-1] + line.lstrip()
    return "\n".join(out)


def report_key(name):
    """파일명에서 매칭 키(끝 해시)를 뽑는다.

    파일명 앞부분(팀명·설비명)은 특수문자 치환 때문에 추출 과정에서 달라질 수 있어
    해시만으로 맞춘다."""
    stem = os.path.splitext(os.path.basename(name))[0]
    m = HASH_RE.search(stem)
    return m.group(1) if m else stem


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = sys.argv[1]
    db = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DB
    if not os.path.isdir(src):
        print("! 디렉토리가 아닙니다: %s" % src)
        return 1
    if not os.path.exists(db):
        print("! 캐시가 없습니다: %s" % db)
        return 1

    conn = sqlite3.connect(db)
    conn.executescript(SCHEMA)
    cur = conn.cursor()

    # 캐시에 있는 성적서 파일명 → 키
    known = {}
    for (rf,) in cur.execute(
            "SELECT DISTINCT report_file FROM ecms_inspections "
            "WHERE report_file IS NOT NULL AND report_file <> ''"):
        known[report_key(rf)] = rf

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    added = skipped = unmatched = 0
    for f in sorted(os.listdir(src)):
        if not f.lower().endswith(".txt"):
            continue
        body = reflow(open(os.path.join(src, f), encoding="utf-8",
                           errors="replace").read().strip())
        if len(body) < 30:
            skipped += 1
            continue
        k = report_key(f)
        rf = known.get(k)
        if not rf:
            unmatched += 1
            continue
        cur.execute("INSERT OR REPLACE INTO report_text VALUES (?,?,?,?,?)",
                    (k, rf, body, len(body), now))
        added += 1

    total = cur.execute("SELECT count(*) FROM report_text").fetchone()[0]
    have = cur.execute(
        "SELECT count(DISTINCT e.report_file) FROM ecms_inspections e "
        "JOIN report_text t ON t.report_file = e.report_file").fetchone()[0]
    all_rep = cur.execute(
        "SELECT count(DISTINCT report_file) FROM ecms_inspections "
        "WHERE report_file IS NOT NULL AND report_file <> ''").fetchone()[0]
    cur.execute("INSERT OR REPLACE INTO meta VALUES ('report_text_count', ?)", (str(total),))
    conn.commit()
    conn.close()

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("적재 %d건 / 내용부족 건너뜀 %d / 캐시에 없는 성적서 %d" % (added, skipped, unmatched))
    print("소견 보유: %d / 전체 성적서 %d건 (%.1f%%)" % (have, all_rep, 100.0 * have / all_rep if all_rep else 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
