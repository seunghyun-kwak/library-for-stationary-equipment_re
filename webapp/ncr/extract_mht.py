"""NCR 본문(.mht) 추출.

NCR 아카이브의 `ncr_documents.extracted_text` 는 전건 비어 있다. 그래서 지금까지
'무엇이 어떻게 잘못됐는가' 를 제목으로만 추측했다. 그런데 첨부 중 `.mht` 9,060개는
DRM 이 안 걸려 **그대로 읽힌다.** 그 안에 결재선·Plant/Unit·Item No.·검사일·검사자와
손상원인·보수대책이 들어 있다. 여기서 그걸 뽑아 로컬 SQLite 로 적재한다.

핵심: **파일 전체를 읽지 않는다.** .mht 는 multipart 라 본문 HTML 이 첫 파트이고
뒤에 첨부 이미지가 붙어 용량의 대부분을 차지한다. 두 번째 경계까지만 끊어 읽으면
같은 본문을 얻으면서 읽는 양이 7~8배 줄어든다 (실측 8.1GB → 1.1GB, 100분 → 10분대).

원본은 읽기만 한다. 결과는 webapp/data/ncr_body.sqlite 에 따로 쌓는다 —
공유폴더의 ncr_archive.sqlite 는 다른 데서도 쓰므로 건드리지 않는다.

사용:
    py -3.12 webapp\\ncr\\extract_mht.py            전체 (이미 받은 건 건너뜀)
    py -3.12 webapp\\ncr\\extract_mht.py 200        앞 200건만 (시험용)
"""
import email
import html as H
import os
import re
import sqlite3
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # webapp
sys.path.insert(0, HERE)
import ncr_open as N                                                 # noqa: E402

ROOT = os.path.join(N.BASE, "mydrive_NCR")
OUT_DB = os.path.join(HERE, "data", "ncr_body.sqlite")

# 첫 파트만 읽을 때의 상한. 이걸 넘으면 본문이 아니라 뭔가 이상한 파일이다.
HEAD_CAP = 6 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS ncr_body (
    document_key   TEXT PRIMARY KEY,
    relative_path  TEXT,
    ncr_no         TEXT,   -- 본문에 적힌 NCR 번호. 제목 파싱보다 정확하다
    plant_unit     TEXT,
    item_no        TEXT,   -- 대상 설비. 제목에 안 적힌 것도 여기 있다
    inspection_date TEXT,
    inspector      TEXT,
    drafter        TEXT,
    drafted_at     TEXT,
    sec_title      TEXT,   -- □ 제목 / 1. 손상명칭
    sec_info       TEXT,   -- 손상정보(재질·운전조건)
    sec_issue      TEXT,   -- 현상 및 문제점
    sec_cause      TEXT,   -- 손상예상원인
    sec_plan       TEXT,   -- 보수대책 / 보수 요청사항
    tags           TEXT,   -- 본문에서 찾은 설비태그, 공백 구분
    body           TEXT,   -- 결재선·수신처를 걷어낸 본문
    chars          INTEGER,
    err            TEXT,
    imported_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_nb_ncrno ON ncr_body(ncr_no);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""

_BOUND = re.compile(rb"boundary=\"?([^\";\r\n]+)")

# 2011년 65건은 originals\2011 에서 _review_2011_non_ncr 로 옮겨져 있다
# (NCR 이 아닌 것 같다고 따로 빼둔 폴더). DB의 경로는 옛날 그대로라 여기서 되짚는다.
_ALT_2011 = re.compile(r"^originals[\\/]2011[\\/]", re.I)


def resolve(rel):
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        return p
    # 치환문자열에 백슬래시를 그냥 넣으면 re 가 이스케이프로 읽는다. 람다로 넘긴다.
    alt = os.path.join(ROOT, _ALT_2011.sub(lambda _: "_review_2011_non_ncr\\", rel))
    return alt if os.path.exists(alt) else p


def head_bytes(path, cap=HEAD_CAP):
    """첫 파트(text/html)까지만 읽는다.

    multipart 경계를 찾아 두 번째 경계가 나오는 지점에서 자른다.
    경계를 못 찾으면 그냥 cap 만큼 읽는다 — 뒤에서 파싱이 실패하면 err 로 남는다."""
    with open(path, "rb") as f:
        buf = f.read(65536)
        m = _BOUND.search(buf)
        if not m:
            return buf + f.read(cap)
        b = b"--" + m.group(1)
        while len(buf) < cap:
            if buf.count(b) >= 2:
                return buf[:buf.find(b, buf.find(b) + 1)] + b"--\r\n"
            chunk = f.read(262144)
            if not chunk:
                break
            buf += chunk
        return buf


def to_text(raw):
    """mht 바이트 → 평문. 태그를 줄바꿈으로 바꿔 표의 칸이 한 줄씩 되게 한다."""
    msg = email.message_from_bytes(raw)
    for part in msg.walk():
        if part.get_content_type() != "text/html":
            continue
        payload = part.get_payload(decode=True)
        if not payload:
            continue
        t = payload.decode(part.get_content_charset() or "utf-8", "replace")
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
        t = re.sub(r"<[^>]+>", "\n", t)
        t = H.unescape(t)
        t = re.sub(r"[ \t\xa0]+", " ", t)
        return "\n".join(l.strip() for l in t.splitlines() if l.strip())
    return ""


# ── 본문 잘라내기 ─────────────────────────────────────────────────────

# 본문이 끝나는 지점. 뒤쪽 수신처 명단·결재의견은 통째로 버린다.
_BODY_END = re.compile(r"(수\s*신\s*처|^수신처|결재의견|^첨부파일|이상입니다)", re.M)

# 결재표 한 줄. 순번·구분·성명+직급·일시·부서명이 각각 한 줄로 떨어져 있다.
# 통보자가 30명 넘는 문서가 흔해 이걸 안 걷으면 본문이 명단에 파묻힌다.
_TITLE_RANK = (r"기장|팀장|상무|전무|사장|과장|대리|사원|차장|부장|프로|주임|기성|"
               r"공장장|담당|기술자문|선임\S*|Foreman|매니저|리더")
_APPROVAL_LINE = re.compile(
    r"^(?:\d{1,3}"                                    # 순번
    r"|기안|승인|합의|통보|참조|전결|대결|memo|메모결재|완결"
    r"|순번|구분|성명|결재일시|부서명|작성자|표준시간"
    r"|\d{4}[-.]\d{2}[-.]\d{2}.*"                     # 결재일시
    r"|서울/GMT.*"
    r"|수고\s*하?셨습니다\.?|확인했습니다\.?|고생하셨습니다\.?"
    r"|[가-힣]{2,4}\s*(?:%s)\S*"                       # 성명 + 직급
    r"|[가-힣A-Za-z0-9·&＆#]{1,12}(?:팀|담당|공장|과|실|본부)"   # 부서명
    r"|완결번호:.*"
    r")$" % _TITLE_RANK)

# 여기부터가 진짜 내용이다. 결재표를 걷어낸 뒤 이 표지 중 처음 나오는 곳에서 시작한다.
_CONTENT = re.compile(
    r"(보수작업\s*요청서|보수요청서|조치완료\s*보고서|"
    r"\[?\s*개요\s*\]?|\[?\s*Design\s*Data\s*\]?|"
    r"\d\s*\.\s*Plant\s*/\s*Unit|\d\s*\.\s*손상명칭|"
    r"□\s*제목|□\s*적용법규)", re.I)


def cut_body(text):
    """결재선·수신처를 걷어내고 요청 내용만 남긴다."""
    e = _BODY_END.search(text)
    t = text[:e.start()] if e else text
    kept = [l for l in t.splitlines() if not _APPROVAL_LINE.match(l.strip())]
    body = "\n".join(kept).strip()
    m = _CONTENT.search(body)
    return (body[m.start():] if m else body).strip()


# ── 필드 뽑기 ─────────────────────────────────────────────────────────

def _flat(t):
    """줄바꿈을 공백으로 눕힌 판본. 값이 여러 줄로 쪼개진 걸 이어 붙인다."""
    return re.sub(r"\s*\n\s*", " ", t)


# 다음 항목 머리가 나오면 값이 끝난 것으로 본다.
# 번호 항목(2. Item No.), 글머리(□ ■ ◇ -), 대괄호 제목([개요]) 중 먼저 오는 것.
_STOP = r"(?=\s*(?:\d+\s*[.)]\s*[A-Za-z가-힣]|[□■◇▷]|\[\s*[A-Za-z가-힣]|$))"

# 항목 이름 뒤에 괄호 주석이 붙는 양식이 있다 — 'Item No.(Name):', '관련 Item No.(Name):'
_LEAD = r"(?:\d+\s*[.)]\s*|[□■◇]\s*|\[\s*)?(?:관련\s*)?"
_PAREN = r"\.?\s*(?:\([^)]{0,20}\))?\s*"


# Item No. 값 뒤에 설계제원이 이어 붙는 양식이 많다 —
#   '12-HS-020365-DD2R(H) - 운전압력 46kg/㎠, 운전온도 …'
#   '3/4-MC-010203C-AA5-H -Line Data: A106 Gr.B, …'
# 배관번호 자체는 하이픈에 공백을 두지 않으므로 ' - ' 를 경계로 삼는다.
_ITEM_TAIL = re.compile(
    r"\s+-\s*(?:Fluid|Line\s*Data|Design|Material|재질|운전|유체|규격|설계|Size)|"
    r"\s+-\s+(?=[A-Za-z가-힣])", re.I)


def _clean_item(v):
    m = _ITEM_TAIL.search(v or "")
    return (v[:m.start()] if m else (v or "")).strip(" ,.-·")


def _field(flat, *names, width=200):
    for nm in names:
        m = re.search(r"%s%s%s[:：]\s*(.{1,%d}?)%s"
                      % (_LEAD, nm, _PAREN, width, _STOP), flat, re.I)
        if m:
            v = m.group(1).strip(" .:-·　")
            if v:
                return v[:width]
    return ""


# 절 제목으로 인정할 줄. '[문제점]', '□ 손상원인', '3. 현상 및 문제점 :' 같은 꼴만 본다.
# 그냥 본문 중간에 '문제점' 이라는 낱말이 나온 것(제목 줄 끝의 '…문제점')은 제목이 아니다.
_HEAD_MARK = r"(?:\[\s*|[□■◇▷]\s*|\d+\s*[.)]\s*)"


def _sections(body):
    """줄 단위로 절을 가른다. {절이름: 내용} 을 돌려준다.

    평평하게 눕힌 글에서 정규식으로 긁으면 '…균열손상 문제점' 같은 제목 줄 끝에
    걸려 엉뚱한 절을 집어온다. 줄 구조를 살려 '제목처럼 생긴 줄' 만 절 머리로 본다."""
    heads, cur, buf = [], None, []
    for line in body.splitlines():
        s = line.strip()
        # 이름은 닫는 기호(] : ：)나 줄 끝까지 통째로 가져간다.
        # 게으른 수량자로 두면 '[문제점]' 에서 이름을 '문' 으로만 잘라 먹는다.
        m = re.match(r"^%s([A-Za-z가-힣][A-Za-z가-힣 /·&]{0,18})\s*(?:[\]:：]\s*(.*))?$"
                     % _HEAD_MARK, s)
        if m and len(re.sub(r"\s", "", m.group(1))) >= 2:
            if cur:
                heads.append((cur, "\n".join(buf).strip()))
            cur, buf = re.sub(r"\s+", "", m.group(1)), ([m.group(2)] if m.group(2) else [])
        elif cur:
            buf.append(s)
    if cur:
        heads.append((cur, "\n".join(buf).strip()))
    out = {}
    for k, v in heads:
        if v and k not in out:
            out[k] = v
    return out


# 새 줄로 둘 항목 머리 — 번호, 글머리표, 대괄호 제목.
# '(' 는 뒤에 공백이 있을 때만 글머리로 본다. '(MC)의…' 같은 괄호말은 이어 붙여야 한다.
_ITEM = re.compile(r"^\s*(?:\d+[).]|[-*·□◦▷■◇]|\[|\(\s)")

# 한글과 영문·숫자가 맞닿는 자리. 태그 경계에서 공백이 사라져 '운전 중Leak발생' 이 된다.
_GLUE = re.compile(r"(?:[가-힣][0-9A-Za-z]|[0-9A-Za-z][가-힣])$")


def reflow(text):
    """HTML 태그마다 끊긴 줄을 문장 단위로 다시 잇는다.

    mht 를 평문으로 만들 때 태그 경계를 줄바꿈으로 바꾸므로 한 문장이 여러 줄로
    쪼개진다 ('MC6003-3"-CO1-HC' / '행' / ')Line' / '의 운전 중' / 'Leak' …).
    항목 머리로 시작하는 줄만 새 줄로 두고 나머지는 앞줄에 붙인다.
    한국어라 이어붙일 때 공백을 넣지 않는다 — 원문에 필요한 공백은 이미 있다."""
    out = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line in ("/", "|", "/ | /"):
            continue                      # 표의 빈 칸이 '/' 로 남는다
        if not out or _ITEM.match(line):
            out.append(line)
        elif out[-1].endswith(" "):
            out[-1] += line
        else:
            # 한글↔영문 경계는 붙이면 '중Leak' 처럼 읽히므로 공백을 되살린다
            joined = out[-1] + line.lstrip()
            cut = len(out[-1])
            out[-1] = (joined[:cut] + " " + joined[cut:]
                       if _GLUE.search(joined[max(cut - 1, 0):cut + 1]) else joined)
    return "\n".join(out)


def _section(secs, flat, *names):
    """절을 찾는다. 정확한 것부터 차례로 세 번 시도한다.

    1) 절 제목 줄과 이름이 딱 맞는 것        — 가장 믿을 만하다
    2) 절 제목 줄 이름이 그 낱말을 포함한 것  — '3. 현상및문제점' 에 '문제점' 로 접근
    3) 평평한 글에서 긁기                    — 절 구분이 없는 옛 양식용

    3) 은 제목 줄 끝의 '…균열손상 문제점' 에 걸릴 수 있어 맨 뒤로 미룬다."""
    plain = [nm.replace(r"\s*", "") for nm in names]
    for p in plain:
        pat = re.compile(r"^%s$" % p, re.I)
        for k, v in secs.items():
            if pat.match(k) and len(v) > 3:
                return v[:1500]
    for p in plain:
        for k, v in secs.items():
            if p.lower() in k.lower() and len(v) > 3:
                return v[:1500]
    for nm in names:
        m = re.search(r"%s%s%s[:：\]]?\s*(.{4,1500}?)%s" % (_LEAD, nm, _PAREN, _STOP),
                      flat, re.I)
        if m:
            v = m.group(1).strip(" .:-·　")
            if len(v) > 3:
                return v[:1500]
    return ""


_DRAFT = re.compile(r"기안\s*\n([^\n]{1,40})\n([^\n]{0,30})\n(\d{4}[-.]\d{2}[-.]\d{2}[^\n]*)")
_DRAFT2 = re.compile(r"0\s*\n기안\s*\n([^\n]{1,40})\n(\d{4}[-.]\d{2}[-.]\d{2}[^\n]*)")


def parse(text, vocab, sfx=None, already_body=False):
    body = text if already_body else cut_body(text)
    flat = _flat(body)
    secs = _sections(body)

    d = _DRAFT.search(text) or _DRAFT2.search(text)
    drafter, drafted_at = "", ""
    if d:
        g = d.groups()
        drafter = g[0].strip()
        drafted_at = g[-1].strip()[:16]

    # 본문 전체 태그와 "선언된 대상설비" 태그를 나눠 둔다.
    # 배관 NCR 은 경로 설명에 이웃 설비가 딸려 나온다
    #   (Line No.: … * S2-DC2201B→EA2230연결배관) — 그건 주 설비가 아니다.
    tags = sorted(N.tags_in(body, vocab, sfx))
    item = _clean_item(_field(flat, r"Item\s*No", r"Item\s*Name", r"대상\s*설비",
                                    r"설비\s*번호", width=200))
    prim = sorted(N.tags_in(item, vocab, sfx))

    def sec(*nm):
        return reflow(_section(secs, flat, *nm))

    return {
        "ncr_no": _field(flat, r"NCR\s*No", r"NCR\s*번호", width=40),
        "plant_unit": _field(flat, r"Plant\s*/\s*Unit", r"공장\s*/\s*Unit",
                             r"Plant", width=60),
        "item_no": item or _clean_item(_field(flat, r"Line\s*No", width=200)),
        "prim_tags": " ".join(prim),
        "inspection_date": _field(flat, r"Inspection\s*Date", r"검사\s*일자",
                                  r"검사일", width=40),
        "inspector": _field(flat, r"Inspector", r"검사자", width=60),
        "drafter": drafter,
        "drafted_at": drafted_at,
        "sec_title": sec(r"제\s*목", r"손상명칭"),
        "sec_info": sec(r"손상정보", r"설비정보", r"Design\s*Data"),
        "sec_issue": sec(r"현상\s*및\s*문제점", r"문제점", r"개요", r"현상"),
        "sec_cause": sec(r"손상\s*예상\s*원인", r"예상\s*원인",
                         r"손상\s*원인", r"원인"),
        "sec_plan": sec(r"보수\s*대책", r"보수\s*요청\s*사항", r"보수\s*방안",
                        r"대책", r"조치\s*사항", r"요청\s*사항"),
        "tags": " ".join(tags),
        "body": body[:20000],
        "chars": len(body),
    }


# ── 실행 ──────────────────────────────────────────────────────────────

def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    nc = N._open(N.NCR_DB)
    ec = N._open(N.ECMS_DB)
    vocab = N._vocab(ec, nc)
    sfx = N.suffix_index(vocab)
    ec.close()
    todo = [dict(r) for r in nc.execute(
        "SELECT document_key, relative_path, size_bytes FROM attachments "
        "WHERE extension='.mht' ORDER BY document_key")]
    nc.close()

    out = sqlite3.connect(OUT_DB)
    out.executescript(SCHEMA)
    done = {k for (k,) in out.execute("SELECT document_key FROM ncr_body")}
    todo = [r for r in todo if r["document_key"] not in done]
    if limit:
        todo = todo[:limit]
    print("대상 %d건 (이미 적재 %d건) → %s" % (len(todo), len(done), OUT_DB), flush=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    t0 = time.time()
    ok = fail = 0
    for i, r in enumerate(todo, 1):
        p = resolve(r["relative_path"])
        rec = {"ncr_no": "", "plant_unit": "", "item_no": "", "inspection_date": "",
               "inspector": "", "drafter": "", "drafted_at": "", "sec_title": "",
               "sec_info": "", "sec_issue": "", "sec_cause": "", "sec_plan": "",
               "tags": "", "body": "", "chars": 0}
        err = ""
        try:
            text = to_text(head_bytes(p))
            if len(text) < 50:
                err = "본문 없음"
            else:
                rec = parse(text, vocab, sfx)
                ok += 1
        except Exception as e:                       # 한 건 실패로 전체를 멈추지 않는다
            err = "%s: %s" % (type(e).__name__, e)
        if err:
            fail += 1
        out.execute(
            "INSERT OR REPLACE INTO ncr_body VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (r["document_key"], r["relative_path"], rec["ncr_no"], rec["plant_unit"],
             rec["item_no"], rec["inspection_date"], rec["inspector"], rec["drafter"],
             rec["drafted_at"], rec["sec_title"], rec["sec_info"], rec["sec_issue"],
             rec["sec_cause"], rec["sec_plan"], rec["tags"], rec["body"], rec["chars"],
             err, now))
        if i % 100 == 0:
            out.commit()
            el = time.time() - t0
            print("  %d/%d  %.0f초  남은 %.0f분  성공 %d 실패 %d"
                  % (i, len(todo), el, (len(todo) - i) * el / i / 60, ok, fail), flush=True)
    out.execute("INSERT OR REPLACE INTO meta VALUES ('extracted_at', ?)", (now,))
    out.execute("INSERT OR REPLACE INTO meta VALUES ('rows', ?)",
                (str(out.execute("SELECT count(*) FROM ncr_body").fetchone()[0]),))
    out.commit()

    n = out.execute("SELECT count(*) FROM ncr_body").fetchone()[0]
    withtag = out.execute("SELECT count(*) FROM ncr_body WHERE tags<>''").fetchone()[0]
    withno = out.execute("SELECT count(*) FROM ncr_body WHERE ncr_no<>''").fetchone()[0]
    print("\n적재 %d건 · 설비태그 확보 %d · NCR번호 확보 %d · 실패 %d · %.0f분"
          % (n, withtag, withno, fail, (time.time() - t0) / 60))
    out.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
