"""미결 NCR 자동 검출.

NCR 아카이브(\\daesan ... mydrive_NCR)의 status 는 **제목 표기에서 뽑은 값**이다.
제목에 '[조치완료]' 가 붙으면 조치완료, 없으면 미조치로 들어가 있다.
그래서 status='미조치' 6,014건을 그대로 미결이라 부르면 쓸모가 없다. 두 가지가 섞여 있다.

  1) 아카이브가 상태별로 문서를 새로 올린다. 같은 건이 '[NCR] …' 로 한 번,
     나중에 '[NCR조치완료] …' 로 또 한 번 올라온다. 앞의 것은 영원히 미조치로 남는다.
     제목 본문이 같으니 묶으면 걸러진다. 실제로 1,500건 넘게 이런 경우다.
  2) 개정본(rev.1, rev.2)이 따로 올라온 중복.

그래서 여기서는

  ① 제목 본문(코어)으로 문서를 묶어 한 건으로 만든다. 그룹 안에 조치완료본이 있으면 종결.
  ② 남은 건을 고정기계 이력·eCMS·후속 NCR 로 교차검증해 네 갈래로 가른다.

     재발     미결로 둔 뒤 같은 설비에서 **같은 손상유형**이 또 나온 건. 조치가 안 먹혔다.
     후속이상 같은 설비에 후속 이상은 있으나 손상유형이 다른 건. 참고용.
     서류미비 고정기계 이력에는 조치완료로 찍혔는데 NCR 쪽만 안 닫힌 건.
     미결     아무 흔적도 없는 건. 진짜 추적 대상.

손상유형까지 맞추는 이유: 가열로(E1-BA101 등)는 원래 NCR 이 수십 건이라
'같은 설비 후속 NCR' 만 보면 전부 재발로 잡힌다. 그건 재발이 아니라 큰 설비일 뿐이다.

설비 대조는 **실재하는 태그 사전**으로만 한다. 제목에서 태그처럼 생긴 걸 아무거나
줍지 않는다 — eCMS 설비 14,984종 + 고정기계 이력 + NCR 설비언급에 있는 것만 인정한다.
"""
import os
import re
import sqlite3
import unicodedata
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ECMS_DB = os.path.join(HERE, "data", "ecms_daily.sqlite")

BASE = r"\\daesan\부서\설비검사팀\부서원 폴더\곽승현\library_for_stationary_facilities"
NCR_DB = os.path.join(BASE, "mydrive_NCR", "database", "ncr_archive.sqlite")

# NCR 본문(.mht) 에서 뽑아 둔 것. 없어도 돌아가지만, 있으면 제목만으로는 못 보던
# 설비·손상유형·조치내용이 잡힌다. 만들기는 ncr/extract_mht.py 참고.
BODY_DB = os.path.join(HERE, "data", "ncr_body.sqlite")

# 미결로 둔 뒤 이 정도는 지나야 '새로 난 문제' 로 본다.
# 같은 건에 대한 후속 점검·보수 기록이 며칠~몇 주 이어지는 걸 재발로 세면 안 된다.
RECUR_GAP_DAYS = 60

# 조치 완료 흔적을 찾을 때 NCR 발행일 기준으로 볼 앞뒤 창.
# 검사 → NCR 발행 순서라 앞쪽도 보고, 정수 대기로 늦게 닫히는 걸 감안해 뒤는 길게 잡는다.
CLOSE_BEFORE_DAYS = 60
CLOSE_AFTER_DAYS = 400

_cache = {"stamp": None, "rows": None, "stat": None}


# ── 문자 정규화 ───────────────────────────────────────────────────────

def _norm(s):
    """전각·유사기호를 반각으로 눕히고 대문자로 맞춘다.

    NCR 제목에는 전각이 섞여 있다 (SM＃1, 1.1／2”, 2″LS).
    안 펴면 같은 설비를 다른 설비로 본다."""
    s = unicodedata.normalize("NFKC", s or "")
    return (s.replace("“", '"').replace("”", '"').replace("″", '"')
             .replace("‘", "'").replace("’", "'").replace("′", "'")
             .replace("–", "-").replace("—", "-").upper())


def _d(s):
    s = (s or "").strip()[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


# ── 제목 코어 ─────────────────────────────────────────────────────────

_PREFIX = re.compile(r"^[\[〔(]?\s*(?:BPM\]?\s*)?\[?\s*NCR[^\]\)]{0,24}?[\]\)]?\s*", re.I)
_REV = re.compile(r"\(\s*(?:REV|개정)[.\s]*\d*\s*\)|\(R\d+\)", re.I)
_MARK = re.compile(r"(조치완료|임시조치완료|임시조치|부분조치|보수완료)")
_NONW = re.compile(r"[^0-9A-Z가-힣]+")


def title_core(title):
    """제목에서 '어떤 건인가' 만 남긴다.

    앞머리 [NCR-xx-nn], 상태 표기(조치완료/임시조치), 개정 표기(rev.1), 공백·기호를 뗀다.
    남은 문자열이 같으면 같은 건으로 본다."""
    t = _norm(title)
    t = _PREFIX.sub("", t)
    t = _REV.sub("", t)
    t = _MARK.sub("", t)
    return _NONW.sub("", t)


def _grams(core, n=3):
    """제목코어의 3-gram 집합. 두 건이 '같은 자리' 인지 재는 데 쓴다."""
    return {core[i:i + n] for i in range(max(len(core) - n + 1, 0))} or {core}


def similarity(a, b):
    """제목코어 두 개의 Jaccard 유사도.

    같은 설비의 다른 배관인지, 같은 배관을 또 손댄 것인지를 가른다.
    'E1-BA115 북쪽 8"BB Line Leak' 와 'E1-BA115 TV115-61 후단 Flange Leak' 는 낮고,
    'A1-FA114연결 4” LC배관의 Elbow Leak' 가 해마다 반복되면 높게 나온다."""
    ga, gb = _grams(a), _grams(b)
    inter = len(ga & gb)
    return inter / float(len(ga) + len(gb) - inter) if (ga or gb) else 0.0


# 같은 자리로 볼 유사도 문턱. 표현이 조금 달라도(4”/4', 배관/Line) 붙도록 낮게 잡되,
# 같은 설비의 다른 배관까지 끌어오지 않을 만큼은 높인다.
SAME_SPOT = 0.55


_NO_RE = re.compile(r"\[?\s*(NCR[-\s]?[0-9A-Z]{1,6}(?:-[0-9A-Z]{1,8}){0,2})", re.I)


def ncr_no(title):
    """제목 앞머리의 NCR 번호.

    번호는 연도가 바뀌면 재사용된다 (NCR-G1-01 이 2023·2025 양쪽에 있다).
    문서를 특정하는 키로 쓰면 안 되고 표시용이다."""
    m = _NO_RE.match(_norm(title).lstrip("[〔 "))
    if not m:
        return ""
    no = re.sub(r"\s+", "", m.group(1))
    return "" if no in ("NCR", "NCR-") else no


# ── 손상유형 ──────────────────────────────────────────────────────────

# 제목 본문에서 손상유형을 읽는다. NCR 본문이 아카이브에 없어 제목이 유일한 단서다.
# 위에 있는 것이 더 위험하다 — 먼저 맞는 것으로 정한다.
DAMAGE = [
    ("누출", 3, ("LEAK", "누출", "새는", "유출")),
    ("균열·파단", 3, ("균열", "CRACK", "SCC", "파단", "파손", "터짐", "열림")),
    ("부식·감육", 2, ("부식", "CUI", "CUP", "침식", "감육", "EROSION", "두께감소", "피팅")),
    ("내화물", 2, ("내화물", "CASTABLE", "REFRACTORY", "박리", "라이닝")),
    ("변형·처짐", 2, ("변형", "좌굴", "처짐", "함몰", "BULGING")),
    ("탈락·풀림", 2, ("탈락", "이탈", "빠짐", "풀림", "이완")),
    ("마모", 1, ("마모", "WEAR", "긁힘")),
    ("막힘·오염", 1, ("막힘", "폐색", "오염", "FOULING", "SCALE")),
    ("용접결함", 2, ("용접결함", "용접불량", "기공", "UNDERCUT")),
]

# 고정기계 이력의 현상코드 → 위 손상유형
PHENO_MAP = {
    "균열": "균열·파단", "파단/파손": "균열·파단", "터짐": "균열·파단",
    "내부부식": "부식·감육", "CUI": "부식·감육", "CUP": "부식·감육",
    "침식": "부식·감육", "산화/고온열화": "부식·감육",
    "변형": "변형·처짐",
    "탈락/이탈/빠짐": "탈락·풀림",
    "마모": "마모", "막힘": "막힘·오염", "오염": "막힘·오염",
    "용접결함": "용접결함",
}


def damage_of(title):
    """(유형, 위험도). 못 읽으면 ('', 0)."""
    t = _norm(title)
    for label, score, words in DAMAGE:
        if any(w in t for w in words):
            return label, score
    return "", 0


def _pm_damage(row):
    """고정기계 이력 한 행의 손상유형. 누출이면 누출이 우선이다."""
    if (row.get("leak_status") or "").strip().upper() == "O":
        return "누출"
    return PHENO_MAP.get((row.get("phenomenon_code") or "").strip(), "")


# ── 설비 태그 사전 ────────────────────────────────────────────────────

# 대산 설비태그: E1-BA102, S2-FD2254A, U1-FB801A, JQ-JJ05SC 같은 꼴.
# 후보를 느슨하게 뽑고 사전에 없으면 버린다.
#
# 꼬리 영문자는 **두 자까지** 받아야 한다. 한 자만 받으면 A1-EA106AM, C1-DA108BN,
# E1-EA327AX 같은 계열을 통째로 놓친다 — 사전 17,033개 중 932개(5.5%)가 그 꼴이다.
# 뒤에 숫자가 더 붙는 것도 있다 (D1-GA962BR1).
TAG_RE = re.compile(r"\b([A-Z]{1,2}\d?-[A-Z]{2,3}\d{2,5}[A-Z]{0,2}\d?)\b")


# 접두어 없이 쓴 형태. 본문에는 'D1-ED303B' 대신 'ED303B' 로만 적는 일이 흔하다.
BARE_RE = re.compile(r"\b([A-Z]{2,3}\d{3,5}[A-Z]{0,2}\d?)\b")


def suffix_index(vocab):
    """'ED303B' → {'D1-ED303B'} 처럼 접미부로 되짚는 색인.

    딱 한 설비로만 이어질 때만 쓴다. 여러 공장에 같은 번호가 있으면
    어느 쪽인지 알 수 없으니 버린다 — 틀리게 붙이는 것보다 못 붙이는 게 낫다."""
    idx = {}
    for t in vocab:
        if "-" in t:
            s = t.split("-", 1)[1]
            if len(s) >= 5:
                idx.setdefault(s, set()).add(t)
    return {s: next(iter(v)) for s, v in idx.items() if len(v) == 1}


def _resolve(cand, vocab):
    """후보 문자열 하나를 사전에 있는 설비로 푼다. 없으면 빈 집합.

    꼬리 영문자를 두 자까지 받다 보니 'G1-GA930AB'(A/B 병기) 처럼 **둘을 붙여 쓴
    표기**가 통째로 잡힌다. 그건 사전에 없어 그냥 버리면 설비를 놓친다.
    그래서 (1) 그대로  (2) A/B 두 대로 쪼개서  (3) 한 자씩 떼면서  순으로 맞춰 본다."""
    if cand in vocab:
        return {cand}
    if len(cand) >= 2 and cand[-1].isalpha() and cand[-2].isalpha():
        base, a, b = cand[:-2], cand[-2], cand[-1]
        pair = {base + a, base + b}
        if pair <= vocab:
            return pair                      # 'GA930AB' = GA930A 와 GA930B
    for i in (1, 2):                         # 꼬리를 한 자씩 떼며 되짚는다
        s = cand[:-i]
        if len(s) >= 6 and s in vocab:
            return {s}
    return set()


def tags_in(text, vocab, sfx=None):
    """글에서 설비태그를 뽑는다. 사전에 있는 것만 인정한다."""
    t = _norm(text)
    out = set()
    for m in TAG_RE.findall(t):
        out |= _resolve(m, vocab)
    if sfx:
        for m in BARE_RE.findall(t):
            if m in sfx:
                out.add(sfx[m])
            elif len(m) >= 2 and m[-1].isalpha() and m[-2].isalpha():
                base, a, b = m[:-2], m[-2], m[-1]
                if base + a in sfx and base + b in sfx:
                    out |= {sfx[base + a], sfx[base + b]}
    return out


# 공장·팀 — 설비번호가 없는 건을 사람이 나눠 볼 때 이게 유일한 실마리다.
# eCMS plant_nm / 고정기계 factory 에 실제로 쓰이는 이름을 기준으로 삼되,
# NCR 제목은 표기가 제각각이라(NCC팀·NCC공장·NCC과) 앞부분만 맞춰 본다.
PLANTS = [
    ("NCC", ("NCC",)),
    ("방향족1", ("방향족생산1", "방향족1", "ARO1", "PAREX1", "PLAT1", "A1-")),
    ("방향족2", ("방향족생산2", "방향족2", "ARO2", "PAREX2", "PLAT2", "A2-")),
    ("CFU", ("CFU",)),
    ("BTX", ("BTX",)),
    ("SM", ("SM과", "SM생산", "SM&EOEG", "SM＆EOEG", "SM#", "S1-", "S2-")),
    ("EOEG", ("EOEG", "G1-")),
    ("LDPE", ("LDPE", "D1-")),
    ("LLDPE", ("LLDPE", "L1-")),
    ("HDPE", ("HDPE", "H1-")),
    ("EVA", ("EVA",)),
    ("PP", ("PP생산", "PP3", "PP4", "PP공장", "PP팀")),
    ("C4/OCU", ("C4생산", "C4공장", "CB&OCU", "CB＆OCU", "OCU", "B1-", "C1-", "O1-")),
    ("ADL PE", ("ADL PE", "ADLPE")),
    ("동력", ("동력", "발전설비", "HS#", "SS#", "GTG", "HRSG", "U1-", "Y1-", "Y2-")),
    ("운영1", ("운영1", "WWT")),
    ("운영2", ("운영2",)),
    ("수처리", ("수처리",)),
    ("수지물류", ("수지물류", "자동창고", "Stacker")),
    ("화성물류", ("화성에너지물류", "JETTY", "부두")),
    ("촉매", ("촉매생산", "ACP", "M1-")),
    ("공정연구", ("공정연구", "I1-")),
    ("자재", ("자재팀",)),
]


def plant_of(*texts):
    """제목·본문에서 공장을 읽는다. 못 읽으면 빈 문자열."""
    t = _norm(" ".join(x or "" for x in texts))
    for name, keys in PLANTS:
        if any(_norm(k) in t for k in keys):
            return name
    return ""


def _vocab(ec, nc):
    v = set()
    for sql, col in (("SELECT DISTINCT machine_key FROM ecms_inspections", 0),
                     ("SELECT DISTINCT equipment_key FROM stationary_pm", 0)):
        for row in ec.execute(sql):
            k = _norm(row[col])
            if len(k) >= 6:
                v.add(k)
    for row in nc.execute("SELECT DISTINCT equipment_tag FROM equipment_mentions"):
        k = _norm(row[0])
        if len(k) >= 6:
            v.add(k)
    return v


# ── 접근 ──────────────────────────────────────────────────────────────

def available():
    return os.path.exists(ECMS_DB) and os.path.exists(NCR_DB)


def _open(path):
    """UNC 경로는 sqlite URI(file:...?mode=ro)로 못 연다 — 'invalid uri authority'.
    평범하게 열고 SELECT 만 쓰는 것으로 읽기전용을 지킨다."""
    c = sqlite3.connect(path, timeout=15)
    c.row_factory = sqlite3.Row
    return c


# ── 본체 ──────────────────────────────────────────────────────────────

def scan(today=None):
    """전수 검출. (건 리스트, 통계) 를 돌려준다.

    '건' 은 문서가 아니라 제목코어로 묶은 그룹이다. 개정본·상태갱신본은 한 건이다."""
    if not available():
        return [], {}
    today = today or date.today()

    ec = _open(ECMS_DB)
    nc = _open(NCR_DB)
    vocab = _vocab(ec, nc)

    mentions = {}
    for r in nc.execute("SELECT document_key, equipment_tag FROM equipment_mentions"):
        t = _norm(r["equipment_tag"])
        if t in vocab:
            mentions.setdefault(r["document_key"], set()).add(t)

    # 본문에서 뽑아 둔 설비·손상·조치. 제목에 '외 6 Item' 으로 뭉뚱그린 건을
    # 여기서 풀어낸다. 파일이 없으면 예전처럼 제목만으로 돈다.
    body = {}
    if os.path.exists(BODY_DB):
        bc = None
        try:
            # sqlite 의 with 는 트랜잭션만 관리하고 연결을 안 닫는다. 직접 닫는다.
            bc = _open(BODY_DB)
            has_prim = any(r[1] == "prim_tags"
                           for r in bc.execute("PRAGMA table_info(ncr_body)"))
            prim = "prim_tags" if has_prim else "'' AS prim_tags"
            for r in bc.execute(
                    "SELECT document_key, tags, %s, item_no, sec_issue, sec_cause, "
                    "       sec_plan, ncr_no, inspection_date "
                    "FROM ncr_body WHERE COALESCE(err,'')=''" % prim):
                body[r["document_key"]] = dict(r)
        except sqlite3.Error:
            body = {}          # 추출이 아직 돌고 있어 잠겨 있으면 제목만으로 돈다
        finally:
            if bc:
                bc.close()

    sfx = suffix_index(vocab)
    docs = []
    for r in nc.execute("SELECT document_key, year, title, document_date, owner, status, "
                        "source_path FROM ncr_documents"):
        d = dict(r)
        if d["status"] == "NCR 이전":
            continue      # NCR 양식 이전(2011) 보수요청서 — 조치 표기가 없어 미결 판정 대상이 아니다(2026-12-07)
        d["dt"] = _d(d["document_date"])
        if not d["dt"]:
            continue
        d["core"] = title_core(d["title"])
        # 믿을 만한 태그 — 제목, 아카이브가 뽑아둔 설비언급, 본문의 '대상설비(Item No.)'.
        # 이 셋은 '이 NCR 이 무엇에 관한 것인가' 를 직접 가리킨다.
        d["tags"] = (mentions.get(d["document_key"], set())
                     | tags_in(d["title"], vocab, sfx))
        # 본문 아무 데나 나온 태그 — 배관 경로 설명에 이웃 설비가 딸려 나온다
        #   (Line No.: … * S2-DC2201B→EA2230연결배관). 대조에 쓰면 엉뚱하게 이어진다.
        d["loose"] = set()
        b = body.get(d["document_key"])
        if b:
            d["tags"] |= {t for t in (b.get("prim_tags") or "").split() if t in vocab}
            d["tags"] |= tags_in(b["item_no"] or "", vocab, sfx)
            d["loose"] = {t for t in (b["tags"] or "").split() if t in vocab} - d["tags"]
            d["body"] = b
        # 믿을 만한 태그가 하나도 없으면 그거라도 쓴다. 못 찾는 것보다는 낫다.
        d["weak"] = not d["tags"] and bool(d["loose"])
        if d["weak"]:
            d["tags"] = set(d["loose"])
        docs.append(d)
    nc.close()

    # ① 제목코어로 묶기
    groups = {}
    for d in docs:
        groups.setdefault(d["core"], []).append(d)

    # 조치완료본을 설비태그로 색인. 아래에서 '제목이 거의 같은 완료본' 을 찾는 데 쓴다.
    done_by_tag = {}
    for d in docs:
        if d["status"] == "조치완료":
            for t in d["tags"]:
                done_by_tag.setdefault(t, []).append(d)

    cases, closed_elsewhere, closed_similar = [], 0, 0
    for core, g in groups.items():
        g.sort(key=lambda x: x["dt"])
        if any(x["status"] == "조치완료" for x in g):
            # 어느 한 판본이 조치완료로 올라와 있으면 그 건은 끝난 것이다
            if any(x["status"] != "조치완료" for x in g):
                closed_elsewhere += 1
            continue
        first, last = g[0], g[-1]
        tags, loose = set(), set()
        for x in g:
            tags |= x["tags"]
            loose |= x["loose"]
        # 태그가 아예 없는 건까지 '추정' 으로 표시하면 안 된다.
        # 빈 시퀀스에 all() 을 쓰면 True 가 되므로 tags 유무를 먼저 본다.
        weak = bool(tags) and all(x["weak"] for x in g if x["tags"])
        # 본문은 판본 중 가장 내용이 찬 것을 쓴다 (개정본이 더 자세한 경우가 있다)
        bod = max((x.get("body") for x in g if x.get("body")),
                  key=lambda b: len((b.get("sec_issue") or "") + (b.get("sec_plan") or "")),
                  default=None)

        # 제목 표기가 조금 달라 안 묶인 조치완료본이 있는지 본다.
        # ('1단지 U1-FD2121C하부…' 와 '동력팀 U1-FD2121C하부…' 는 같은 건이다)
        # 같은 설비를 공유하는 완료본만 비교한다 — 전수 비교는 1천만 쌍이라 못 돌린다.
        cand, dup = [], set()
        for t in tags:
            for x in done_by_tag.get(t, []):
                if x["document_key"] not in dup:
                    dup.add(x["document_key"])
                    cand.append(x)
        if any(-30 <= (x["dt"] - first["dt"]).days <= CLOSE_AFTER_DAYS
               and similarity(core, x["core"]) >= SAME_SPOT for x in cand):
            closed_similar += 1
            continue

        cases.append({
            "core": core,
            "document_key": last["document_key"],
            "title": last["title"],
            "ncr_no": ncr_no(last["title"]) or ncr_no(first["title"]),
            "date": first["document_date"],       # 최초 제기일 = 미결 경과의 기준
            "last_date": last["document_date"],
            "year": first["year"],
            "owner": last["owner"] or first["owner"],
            "status": last["status"],
            "revisions": len(g),
            "tags": tags,
            "loose": loose - tags,
            "weak_tags": weak,
            "source_path": last["source_path"],
            "body": bod,
        })

    # ② 교차검증용 인덱스
    pm_by_tag = {}
    for r in ec.execute(
            "SELECT inspection_date, equipment_key, issue, phenomenon_code, leak_status, "
            "       completion_status, action_taken, action_date, factory, sub_factory "
            "FROM stationary_pm"):
        row = dict(r)
        row["dt"] = _d(r["inspection_date"])
        row["dmg"] = _pm_damage(row)
        t = _norm(r["equipment_key"])
        if t and row["dt"]:
            pm_by_tag.setdefault(t, []).append(row)

    ecms_bad = {}
    for r in ec.execute(
            "SELECT check_date, machine_key, pm_check_type, check_state, action_result "
            "FROM ecms_inspections WHERE check_state IN ('조치필요','이상')"):
        row = dict(r)
        row["dt"] = _d(r["check_date"])
        t = _norm(r["machine_key"])
        if t and row["dt"]:
            ecms_bad.setdefault(t, []).append(row)
    ec.close()

    ncr_by_tag = {}
    for d in docs:
        for t in d["tags"]:
            ncr_by_tag.setdefault(t, []).append(d)

    # ③ 판정
    out = []
    for cs in cases:
        d0 = _d(cs["date"])
        b = cs.get("body") or {}
        # 손상유형은 제목에서 먼저 읽고, 제목이 두루뭉술하면 본문 문제점에서 읽는다
        dmg, sev = damage_of(cs["title"])
        if not dmg:
            dmg, sev = damage_of("%s %s" % (b.get("sec_issue") or "", b.get("item_no") or ""))
        recur, followup, closed = [], [], []

        for t in cs["tags"]:
            for p in pm_by_tag.get(t, []):
                gap = (p["dt"] - d0).days
                if (p["completion_status"] == "조치완료"
                        and -CLOSE_BEFORE_DAYS <= gap <= CLOSE_AFTER_DAYS
                        and (not dmg or not p["dmg"] or p["dmg"] == dmg)):
                    closed.append({"tag": t, "date": p["inspection_date"],
                                   "action_date": p["action_date"],
                                   "action": (p["action_taken"] or "").strip()[:140]})
                elif gap > RECUR_GAP_DAYS:
                    ev = {"tag": t, "src": "고정기계", "date": p["inspection_date"],
                          "dmg": p["dmg"],
                          "text": (p["issue"] or "").strip().splitlines()[0][:80]}
                    (recur if (dmg and p["dmg"] == dmg) else followup).append(ev)

            for n in ncr_by_tag.get(t, []):
                if n["core"] == cs["core"] or (n["dt"] - d0).days <= RECUR_GAP_DAYS:
                    continue
                ndmg, _ = damage_of(n["title"])
                sim = similarity(cs["core"], n["core"])
                ev = {"tag": t, "src": "후속 NCR", "date": n["document_date"],
                      "dmg": ndmg, "text": n["title"][:80],
                      "same_spot": sim >= SAME_SPOT}
                (recur if (dmg and ndmg == dmg) or ev["same_spot"] else followup).append(ev)

            # eCMS 는 판정만 있고 손상유형이 없다. 재발 근거로는 약해 참고로만 둔다.
            for e in ecms_bad.get(t, []):
                if (e["dt"] - d0).days > RECUR_GAP_DAYS:
                    followup.append({"tag": t, "src": "eCMS", "date": e["check_date"], "dmg": "",
                                     "text": "%s %s" % (e["pm_check_type"], e["check_state"])})

        for lst in (recur, followup, closed):
            lst.sort(key=lambda x: x["date"])

        same_spot = sum(1 for e in recur if e.get("same_spot"))
        if same_spot:
            # 같은 자리를 다시 손댄 기록이 있다. 임시조치가 원상복구로 안 간 것이다.
            verdict, vlabel = "repeat", "동일부위 반복"
        elif recur:
            verdict, vlabel = "recur", "재발"
        elif closed:
            verdict, vlabel = "paper", "서류미비 의심"
        elif followup:
            verdict, vlabel = "followup", "후속이상"
        else:
            verdict, vlabel = "open", "미결"

        age = (today - d0).days

        # 우선순위 — 재발이 가장 위, 그다음 위험도, 그다음 오래된 것.
        # 설비태그를 못 붙인 건은 교차검증 자체가 안 된 것이라 낮춘다(누락이지 안전이 아니다).
        score = 0.0
        if verdict == "repeat":
            score += 140 + min(same_spot, 6) * 6 + min(len(recur), 8) * 2
        elif verdict == "recur":
            score += 100 + min(len(recur), 8) * 4
        elif verdict == "open":
            score += 35 if cs["tags"] else 12
        elif verdict == "followup":
            score += 25
        score += sev * 9
        score += min(age / 365.0, 12) * 2
        if cs["status"] in ("임시조치", "부분조치"):
            score += 18          # 임시조치는 원상복구가 남아 있다는 뜻이다

        out.append({
            "document_key": cs["document_key"],
            "ncr_no": cs["ncr_no"],
            "title": cs["title"],
            "date": cs["date"],
            "last_date": cs["last_date"],
            "year": cs["year"],
            "owner": cs["owner"],
            "status": cs["status"],
            "revisions": cs["revisions"],
            "tags": sorted(cs["tags"]),
            "loose_tags": sorted(cs["loose"]),
            "weak_tags": cs["weak_tags"],
            "damage": dmg,
            "severity": sev,
            "age_days": age,
            "age_years": round(age / 365.0, 1),
            "verdict": verdict,
            "verdict_label": vlabel,
            "recur": recur[:10],
            "recur_n": len(recur),
            "same_spot_n": same_spot,
            "followup_n": len(followup),
            "closed_by": closed[:3],
            "source_path": cs["source_path"],
            "item_no": b.get("item_no") or "",
            "plant": plant_of(cs["title"], b.get("plant_unit"), b.get("item_no")),
            "issue": b.get("sec_issue") or "",
            "cause": b.get("sec_cause") or "",
            "plan": b.get("sec_plan") or "",
            "has_body": bool(b),
            "score": round(score, 1),
        })

    out.sort(key=lambda r: (-r["score"], r["date"]))
    stat = {
        "documents": len(docs),
        "cases": len(groups),
        "closed_elsewhere": closed_elsewhere,   # 같은 제목의 조치완료본이 있어 걸러낸 건
        "closed_similar": closed_similar,       # 제목이 거의 같은 조치완료본이 있어 걸러낸 건
        "open_cases": len(out),
        "scanned_at": today.isoformat(),
    }
    return out, stat


def scan_cached():
    """NCR DB 는 네트워크 공유라 매 요청마다 훑으면 느리다. 파일 시각으로 캐시한다."""
    if not available():
        return [], {}
    try:
        stamp = (os.path.getmtime(NCR_DB), os.path.getmtime(ECMS_DB),
                 os.path.getmtime(BODY_DB) if os.path.exists(BODY_DB) else 0,
                 date.today().toordinal())
    except OSError:
        return [], {}
    if _cache["stamp"] != stamp:
        _cache["rows"], _cache["stat"] = scan()
        _cache["stamp"] = stamp
    return _cache["rows"], _cache["stat"]


def summary():
    rows, stat = scan_cached()
    by_verdict, by_year, by_owner, by_damage, by_plant = {}, {}, {}, {}, {}
    for r in rows:
        by_verdict[r["verdict"]] = by_verdict.get(r["verdict"], 0) + 1
        by_year[r["year"]] = by_year.get(r["year"], 0) + 1
        if not r["tags"]:
            k = r["plant"] or "(미상)"
            by_plant[k] = by_plant.get(k, 0) + 1
        if r["verdict"] in ("repeat", "recur"):
            by_owner[r["owner"] or "(미상)"] = by_owner.get(r["owner"] or "(미상)", 0) + 1
            by_damage[r["damage"] or "(미상)"] = by_damage.get(r["damage"] or "(미상)", 0) + 1
    s = dict(stat)
    s.update({
        "available": True,
        "repeat": by_verdict.get("repeat", 0),
        "recur": by_verdict.get("recur", 0),
        "paper": by_verdict.get("paper", 0),
        "followup": by_verdict.get("followup", 0),
        "open": by_verdict.get("open", 0),
        "untagged": sum(1 for r in rows if not r["tags"]),
        "by_year": dict(sorted(by_year.items(), reverse=True)),
        "by_owner": dict(sorted(by_owner.items(), key=lambda x: -x[1])[:12]),
        "untagged_by_plant": dict(sorted(by_plant.items(), key=lambda x: -x[1])),
        "by_damage": dict(sorted(by_damage.items(), key=lambda x: -x[1])),
    })
    return s


def filtered(verdict=None, year=None, owner=None, q=None, plant=None,
             untagged=False, limit=200):
    """verdict='untagged' 는 판정이 아니라 '설비번호를 못 붙인 건' 이라는 뜻이다.
    이 건들은 교차검증 자체가 안 돼 전부 '미결' 로 떨어진다 — 사람이 봐야 한다."""
    rows, _ = scan_cached()
    qn = _norm(q) if q else ""
    if verdict == "untagged":
        verdict, untagged = None, True
    out = []
    for r in rows:
        if untagged and r["tags"]:
            continue
        if plant and r["plant"] != plant:
            continue
        if verdict and r["verdict"] != verdict:
            continue
        if year and str(r["year"]) != str(year):
            continue
        if owner and r["owner"] != owner:
            continue
        if qn and not (qn in _norm(r["title"]) or any(qn in t for t in r["tags"])
                       or qn in _norm(r["item_no"]) or qn in _norm(r["issue"])):
            continue
        out.append(r)
        if len(out) >= limit:
            break
    return out


def for_equipment(eq_id):
    """설비 상세화면용 — 그 설비에 걸린 미결 NCR."""
    t = _norm(eq_id)
    if not t:
        return []
    rows, _ = scan_cached()
    return [r for r in rows if t in r["tags"]]
