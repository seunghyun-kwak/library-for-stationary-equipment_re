# -*- coding: utf-8 -*-
"""전량 코퍼스에서만 가능한 분석 — 설비별 반복 손상 · 임시조치 종결률 · 품질 추세.

표본으로는 볼 수 없는 것들이다.
  · 같은 설비·같은 부위가 몇 년에 걸쳐 몇 번 손상됐는가 (재발)
  · 임시조치가 영구보수로 종결됐는가 (미종결 잔존)
  · 작성 품질이 연도별로 나아지고 있는가

사용법
  python src/lifecycle.py <portfolio.json> [--audit audit_full.jsonl] [--md 출력.md]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ncr_taxonomy import EQUIP, PLANT, classify_plant

# \b 를 쓰면 안 된다: 파이썬은 한글·밑줄도 단어 문자로 보므로 'U1-FD2121A의'
# 처럼 태그 뒤에 한글 조사가 붙으면 경계가 성립하지 않아 태그를 놓친다.
# 대신 태그가 더 이어지지 않는지만(영문·숫자) 전후로 확인한다.
TAG_RX = re.compile(r"(?<![A-Z0-9])([A-Z]\d)\s*[-–‐-]\s*([A-Z]{2,3})(\d{2,4})"
                    r"([A-Z]{0,3})(?![A-Z0-9])")
# 단지 코드 없이 기기번호만 쓴 경우 — 'HDPE공장 FA721', '촉매생산팀 FB102'.
# 기기 코드는 반드시 알려진 코드여야 한다(A516, SCH40 같은 재질·규격 오탐 방지).
BARE_RX = re.compile(r"(?<![A-Z0-9-])([A-Z]{2,3})(\d{2,4})([A-Z]{0,2})(?![A-Z0-9])")
LINE_RX = re.compile(r'(\d+(?:\.\d+)?(?:/\d)?)\s*["”\'″]{0,2}\s*'
                     r'([A-Z]{2}[-\d][\w\-]*)', re.I)


def equip_key(title: str) -> str:
    """설비 단위 키 — 계열문자(A/B/N)까지 포함해 개별 기기를 구분한다.

    단지 코드가 없는 문서는 한글 공장명으로 단지를 되살린다. 공장까지
    확정되지 않으면 `?-FA721` 형태로 두어, 같은 기기끼리는 묶이되
    단지 미확정임이 드러나게 한다."""
    up = title.upper()
    m = TAG_RX.search(up)
    if m:
        return f"{m.group(1)}-{m.group(2)}{m.group(3)}{m.group(4)}"

    for b in BARE_RX.finditer(up):
        if b.group(1) not in EQUIP:
            continue
        bare = f"{b.group(1)}{b.group(2)}{b.group(3)}"
        pl, _ = classify_plant(title)
        return f"{pl or '?'}-{bare}"
    return ""


# ── 사건(case) 키 ─────────────────────────────────────────────────────
# 같은 사건의 발행·조치 문서는 상태 태그만 다르고 제목·날짜가 같다.
# 그래서 상태 태그와 장식을 떼어낸 제목 + 날짜를 사건 식별자로 쓴다.
_CASE_STRIP = [
    re.compile(r"^\d+_"),                                  # 02_
    re.compile(r"\[[^\]]*\]"),                             # [NCR조치완료]
    re.compile(r"\((?:NCR[^)]*)\)", re.I),                  # (NCR-Y1-11)
    re.compile(r"조치완료|임시조치|부분조치|보수완료|조치\s*중"),
    re.compile(r"\.docx?$", re.I),
]
_CASE_FILLER = re.compile(r"(보수작업\s*요청서|보수요청서|요청서|문제점|관련|발생|"
                          r"손상|보수|검사|점검|_|\s+)")
# (2012-11-23) (121204) (120831~121115) 형태의 날짜
_CASE_DATE = re.compile(r"(?<!\d)(20\d{2})[.\-/](\d{1,2})[.\-/](\d{1,2})(?!\d)"
                        r"|(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)")


def case_key(name: str, year: str = "") -> str:
    """사건 식별자 — 정규화한 제목 + 연도.

    연도를 붙이는 이유: 같은 설비·같은 부위가 몇 년 뒤 다시 손상되면 제목이
    똑같아진다(E1-BA101 노내가 2012년과 2015년에 각각 발행됐다).
    연도를 빼면 서로 다른 사건이 한 건으로 합쳐진다.

    날짜(월·일)까지 맞추면 안 된다. 같은 사건인데 발행 `(130409)` /
    종결 `(130408)` 처럼 하루 차이로 적힌 경우가 589건 있어, 종결된 사건이
    '발행 미등재'로 잡힌다. 대신 같은 해에 같은 부위가 두 번 발행된 건은
    한 건으로 합쳐지는 한계가 남는다."""
    d = str(year or "")
    if not d:
        m = _CASE_DATE.search(name)
        if m:
            g = [x for x in m.groups() if x]
            if len(g) == 3:
                d = g[0] if len(g[0]) == 4 else "20" + g[0]
    t = name
    for p in _CASE_STRIP:
        t = p.sub(" ", t)
    t = _CASE_DATE.sub(" ", t)
    t = _CASE_FILLER.sub("", t)
    t = re.sub(r"[^0-9A-Za-z가-힣]", "", t).upper()
    return f"{t}|{d}" if t else ""


def resolve_plant_keys(rows: list[dict]) -> dict:
    """`?-FA721` 형태의 단지 미확정 키를 확정 키로 바꾼다.

    정식 태그(`A1-FA721`)로 단지가 확인된 기기번호만 근거로 쓴다.
    같은 기기번호가 둘 이상의 단지에 나타나면 확정하지 않는다 — 공장마다
    같은 번호가 있어 합치면 서로 다른 기기가 한 설비로 섞인다."""
    seen = defaultdict(set)
    for r in rows:
        k = r.get("ekey") or ""
        if "-" in k and not k.startswith("?-"):
            pl, bare = k.split("-", 1)
            seen[bare].add(pl)

    stat = Counter()
    for r in rows:
        k = r.get("ekey") or ""
        if not k.startswith("?-"):
            continue
        bare = k[2:]
        cand = seen.get(bare, set())
        if len(cand) == 1:
            r["ekey"] = f"{next(iter(cand))}-{bare}"
            stat["단지 확정"] += 1
        elif len(cand) > 1:
            stat["단지 모호 — 미확정 유지"] += 1
        else:
            stat["대응 정식태그 없음"] += 1
    return dict(stat)


def line_key(title: str) -> str:
    m = LINE_RX.search(title)
    return m.group(0).upper().replace(" ", "") if m else ""


def year_of(r: dict) -> int:
    try:
        return int(r["year"])
    except Exception:
        return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("portfolio")
    ap.add_argument("--audit", help="전량 감사 결과 jsonl (있으면 품질 추세 포함)")
    ap.add_argument("--md")
    args = ap.parse_args()

    rows = json.load(open(args.portfolio, encoding="utf-8"))["rows"]
    for r in rows:
        r["ekey"] = equip_key(r["title"])
        r["lkey"] = line_key(r["title"])
    resolved = resolve_plant_keys(rows)

    L = []
    A = L.append
    A("# NCR 전량 분석 — 반복 손상 · 조치 종결 · 품질 추세")
    A("")
    A(f"설비 태그 인식 {sum(1 for r in rows if r['ekey']):,}건 "
      f"({100*sum(1 for r in rows if r['ekey'])/len(rows):.0f}%) — "
      f"단지 코드 없이 기기번호만 쓴 문서는 공장명으로 단지를 되살렸다"
      f"({resolved.get('단지 확정', 0):,}건 확정, "
      f"{resolved.get('단지 모호 — 미확정 유지', 0):,}건은 같은 번호가 여러 공장에 "
      f"있어 확정하지 않음).")
    A("")
    A(f"대상 NCR 문서 **{len(rows):,}건** ({min(year_of(r) for r in rows if year_of(r))}"
      f"~{max(year_of(r) for r in rows)}년). 문서를 전량 열어 확인한 결과다.")
    A("")

    # ── 1. 설비별 반복 손상 ─────────────────────────────────────
    by_eq = defaultdict(list)
    for r in rows:
        if r["ekey"]:
            by_eq[r["ekey"]].append(r)

    # 같은 설비의 '건'은 발행/조치 문서가 짝을 이루므로 폴더로 묶어 사건 수를 센다
    events = {}
    for k, rs in by_eq.items():
        folders = defaultdict(list)
        for r in rs:
            folders[r["folder"]].append(r)
        yrs = sorted({year_of(r) for r in rs if year_of(r)})
        events[k] = {"n_events": len(folders), "years": yrs,
                     "plant": rs[0]["plant"], "equip": rs[0]["equip_name"],
                     "docs": len(rs),
                     "damage": Counter(d for r in rs for d in r["damage"])}

    rep = sorted(events.items(), key=lambda kv: -kv[1]["n_events"])
    A("## 1. 반복 손상 설비 (사건 수 상위 30)")
    A("")
    A("같은 설비 태그로 NCR이 여러 번 발행된 경우다. 문서는 발행·임시조치·완료가 "
      "짝을 이루므로 **폴더 단위로 사건 수**를 셌다.")
    A("")
    A("| 설비 | 공장 | 분류 | 사건 | 기간 | 주요 손상 |")
    A("|---|---|---|---|---|---|")
    for k, v in rep[:30]:
        dmg = " · ".join(f"{a}{b}" for a, b in v["damage"].most_common(3))
        span = f"{v['years'][0]}~{v['years'][-1]}" if v["years"] else "-"
        A(f"| `{k}` | {PLANT.get(v['plant'], v['plant'])} | {v['equip']} "
          f"| {v['n_events']} | {span} | {dmg} |")
    A("")
    multi = [v for v in events.values() if v["n_events"] >= 5]
    A(f"5회 이상 NCR이 발행된 설비 **{len(multi)}대**, "
      f"10회 이상 **{len([v for v in events.values() if v['n_events'] >= 10])}대**.")
    A("")

    # ── 2. 배관 라인 반복 ────────────────────────────────────────
    by_line = defaultdict(list)
    for r in rows:
        if r["lkey"] and not r["ekey"]:
            by_line[r["lkey"]].append(r)
    lrep = sorted(((k, v) for k, v in by_line.items()
                   if len({x["folder"] for x in v}) >= 3),
                  key=lambda kv: -len({x["folder"] for x in kv[1]}))
    if lrep:
        A("## 2. 반복 손상 배관 라인 (3회 이상)")
        A("")
        A("| 라인 | 사건 | 기간 | 주요 손상 |")
        A("|---|---|---|---|")
        for k, v in lrep[:20]:
            yrs = sorted({year_of(x) for x in v if year_of(x)})
            dmg = Counter(d for x in v for d in x["damage"])
            A(f"| `{k}` | {len({x['folder'] for x in v})} "
              f"| {yrs[0] if yrs else '-'}~{yrs[-1] if yrs else '-'} "
              f"| {' · '.join(f'{a}{b}' for a, b in dmg.most_common(3))} |")
        A("")

    # ── 3. 조치 종결 상태 (제목+날짜 사건 키) ──────────────────────
    by_case = defaultdict(list)
    nokey = 0
    for r in rows:
        k = case_key(r["name"], r.get("year", ""))
        if len(k.split("|")[0]) >= 8:
            by_case[k].append(r)
        else:
            nokey += 1

    close = Counter()
    open_cases, orphan_close = [], []
    for k, rs in by_case.items():
        st = {r["status"] for r in rs}
        if "발행" not in st:
            close["조치 문서만 (발행 미등재)"] += 1
            orphan_close.extend(rs)
        elif "조치완료" in st:
            close["완료"] += 1
        elif "부분조치" in st:
            close["부분조치"] += 1
        elif "임시조치" in st:
            close["임시조치만"] += 1
            open_cases.extend(r for r in rs if r["status"] == "발행")
        else:
            close["발행만"] += 1
            open_cases.extend(r for r in rs if r["status"] == "발행")

    A("## 3. 조치 종결 상태")
    A("")
    A("**사건을 무엇으로 묶었는가.** 짝짓기 방법을 네 가지 시험했고 앞의 세 "
      "가지는 근거가 무너졌다.")
    A("")
    A("| 방법 | 결과 |")
    A("|---|---|")
    A("| 폴더 단위 | **불가**. 폴더 8,950개 중 8,859개(99%)가 문서 1건 — "
      "폴더 하나가 결재 1건이라 발행과 종결이 애초에 다른 폴더에 들어간다 |")
    A("| 설비 태그 + 시간순 | **불가**. 같은 태그에서 종결이 발행보다 앞서는 경우가 "
      "흔하다(E1-FB201: 발행 2017년, 종결 2012·2013년) |")
    A("| NCR 번호 | **불가**. 파일명 인식률 22%이고 번호가 고유하지 않다"
      "(`NCR-S2-04`가 13건) |")
    A("| **제목 + 날짜** | **성립**. 같은 사건의 문서는 상태 태그만 다르고 제목·"
      "날짜가 같다 |")
    A("")
    A("```")
    A("02_[NCR]NCC E1-BA101 노내 보수작업 요청서(121204).docx")
    A("02_[NCR조치완료]NCC E1-BA101 노내 보수작업 요청서(121204).docx   ← 같은 사건")
    A("02_[NCR-E1-11]NCC E1-BA101 노내 보수작업 요청서(150423).docx     ← 3년 뒤 재발")
    A("```")
    A("")
    A("사건 키는 제목 + **연도**다. 날짜까지 맞추면 안 된다 — 같은 사건인데 "
      "발행 `(130409)` / 종결 `(130408)` 처럼 하루 차이로 적힌 경우가 589건 "
      "있어, 날짜를 맞추면 종결된 사건이 미등재로 잡힌다. 대신 같은 해에 같은 "
      "부위가 두 번 발행된 건은 한 건으로 합쳐지는 한계가 남는다.")
    A("")
    A(f"이 방식으로 문서 {len(rows) - nokey:,}건이 사건 **{len(by_case):,}건**으로 "
      f"묶였다(제목이 너무 짧아 제외 {nokey}건).")
    A("")
    tot = sum(close[k] for k in ("완료", "부분조치", "임시조치만", "발행만"))
    A("| 상태 | 사건 | 비중 |")
    A("|---|---|---|")
    for k in ("완료", "부분조치", "임시조치만", "발행만"):
        if close.get(k):
            A(f"| {k} | {close[k]:,} | {close[k]/max(tot,1)*100:.1f}% |")
    A(f"| (별도) 조치 문서만 있고 발행이 없음 | {close.get('조치 문서만 (발행 미등재)', 0):,} | — |")
    A("")

    old_open = [r for r in open_cases if year_of(r) and year_of(r) <= 2023]
    A(f"**2023년 이전 발행분 중 종결 문서가 없는 사건 {len(old_open):,}건.** "
      "임시조치로 남았거나 종결 문서가 등재되지 않은 건이다.")
    A("")
    A("| 발행연도 | 미종결 |")
    A("|---|---|")
    oy = Counter(year_of(r) for r in old_open)
    for y in sorted(oy):
        A(f"| {y} | {oy[y]:,} |")
    A("")
    if orphan_close:
        A(f"반대로 **발행 문서 없이 조치 문서만 있는 사건이 "
          f"{close.get('조치 문서만 (발행 미등재)', 0):,}건**(문서 {len(orphan_close):,}건) "
          "이다. 발행 단계가 등재되지 않아 무엇을 왜 고쳤는지 근거가 남지 않은 "
          "건으로, 이력 추적이 끊기는 지점이다.")
        A("")
        A("| 문서 | 상태 | 연도 |")
        A("|---|---|---|")
        for r in sorted(orphan_close, key=lambda x: (-year_of(x), x["name"]))[:12]:
            A(f"| {r['title'][:66]} | {r['status']} | {r['year']} |")
        A("")

    # ── 4. 품질 추세 ─────────────────────────────────────────────
    if args.audit and os.path.exists(args.audit):
        per_year = defaultdict(lambda: {"n": 0, "hi": 0, "med": 0, "clean": 0})
        codes_year = defaultdict(Counter)
        for line in open(args.audit, encoding="utf-8"):
            try:
                d = json.loads(line)
            except Exception:
                continue
            y = d.get("year") or ""
            b = per_year[y]
            b["n"] += 1
            if not d["findings"]:
                b["clean"] += 1
            for f in d["findings"]:
                codes_year[y][f["code"]] += 1
                if f["severity"] == "HIGH":
                    b["hi"] += 1
                elif f["severity"] == "MED":
                    b["med"] += 1

        A("## 4. 작성 품질 연도별 추세")
        A("")
        A("| 연도 | 문서 | 지적 없음 | 중대 | 보완 | 문서당 지적 |")
        A("|---|---|---|---|---|---|")
        for y in sorted(k for k in per_year if k):
            b = per_year[y]
            A(f"| {y} | {b['n']:,} | {b['clean']/b['n']*100:.0f}% | {b['hi']} "
              f"| {b['med']} | {(b['hi']+b['med'])/b['n']:.1f} |")
        A("")

    if args.md:
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
        print("생성:", args.md)
    else:
        print("\n".join(L))


if __name__ == "__main__":
    main()
