# -*- coding: utf-8 -*-
"""응축수·증기 계통 배관 누설 사례 목록.

대조 결과(compare.json)에서 'NCR 원인 = 침식(4.2.14)' 이면서
'엔진 1순위 = CO2 부식(4.3.6) 또는 보일러수/복수 부식(4.3.5)' 인 사례를 뽑아,
원본 NCR에서 라인·위치·운전조건·조치상태를 붙여 사례 단위로 정리한다.

사용법: python src/list_condensate.py report/compare.json data/ncr_extract.jsonl [출력.md]
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from ncr_parse import doc_type, parse, parse_opcond

# 라인 계통 약어 → 뜻 (사내 표기)
SERVICE = {
    "LC": "저압 응축수 (Low pressure Condensate)",
    "MC": "중압 응축수 (Medium pressure Condensate)",
    "HC": "고압 응축수 (High pressure Condensate)",
    "BB": "보일러 블로우다운 (Boiler Blowdown)",
    "LS": "저압 증기 (Low pressure Steam)",
    "MS": "중압 증기", "HS": "고압 증기",
    "TC": "응축수 (Trap Condensate)", "CL": "응축수",
    "TR": "응축수 회수", "WF": "물", "PW": "공정수",
}

FITTING_PAT = re.compile(
    r"\b(Elbow|Branch\s*Joint|Branch|Socket|Tee\s*Joint|Tee|Reducer|Flange\s*Neck|"
    r"용접부|분기)\b", re.I)
# 손상부 시계방향 — 두 기구를 가르는 가장 실용적인 단서
CLOCK_PAT = re.compile(r"(\d{1,2})\s*시\s*방향")
SIZE_PAT = re.compile(r"(약\s*[\d.~]+\s*(?:mm|ø)|[\d.]+\s*ø|Pinhole|관통|천공)", re.I)
SHAPE_PAT = re.compile(r"(다수\s*Pinhole|Pinhole\s*\d*개?|선상|홈|grooving|"
                       r"국부|전면|넓게|길게)", re.I)


def clock_zone(nums: list[str]) -> str:
    """시계방향 값을 하부(4~8시) / 상부(10~2시) / 측면으로 구분한다."""
    if not nums:
        return ""
    zones = set()
    for n in nums:
        try:
            v = int(n) % 12
        except ValueError:
            continue
        if 4 <= v <= 8:
            zones.add("하부")
        elif v >= 10 or v <= 2:
            zones.add("상부")
        else:
            zones.add("측면")
    return "·".join(sorted(zones))


def service_of(text: str) -> tuple[str, str]:
    """라인명에서 계통 약어를 뽑는다."""
    m = re.search(r'(\d+(?:\.\d+)?)\s*["”\'″]{0,2}\s*([A-Z]{2})\b', text)
    if m and m.group(2) in SERVICE:
        return m.group(2), f'{m.group(1)}" {m.group(2)}'
    for k in SERVICE:
        if re.search(rf'\b{k}\b', text):
            return k, k
    return "", ""


def norm_line(s: str) -> str:
    """라인번호를 비교 가능한 형태로 정규화한다 (재발 판정용)."""
    s = re.sub(r"\s+", "", s.upper())
    s = re.sub(r"[”\"'″]", "", s)
    m = re.search(r"([\d.]+(?:/\d)?)?([A-Z]{2}\d{3,6})-?([A-Z]{2,3}\d)", s)
    return m.group(0) if m else ""


def collect(cmp_path: str, ext_path: str) -> tuple[list[dict], list[dict], dict]:
    """대조 결과 + 원본에서 응축수 계통 사례를 모아 (detail, sel, repeats) 반환."""
    rows = json.load(open(cmp_path, encoding="utf-8"))["rows"]
    recs = {r["name"]: r for r in
            (json.loads(l) for l in open(ext_path, encoding="utf-8"))}

    sel = [r for r in rows
           if r.get("ncr_dm_id") == "4.2.14" and r["engine"]
           and r["engine"][0]["id"] in ("4.3.6", "4.3.5")]

    cases: dict[str, dict] = defaultdict(lambda: {"docs": [], "rows": []})
    for r in sel:
        c = cases[r["folder"]]
        c["rows"].append(r)
        if r["name"] not in c["docs"]:
            c["docs"].append(r["name"])

    detail = []
    for folder, c in sorted(cases.items(),
                            key=lambda kv: (kv[0].split("-")[0],
                                            int(kv[0].split("-")[1]))):
        first = c["rows"][0]
        rec = recs.get(first["name"], {})
        p = parse(rec.get("paragraphs", []), rec.get("tables")) if rec else {}
        h = p.get("header", {})
        dd = p.get("design_data", {})
        oc = parse_opcond(dd.get("운전조건", "")) if dd else {
            "temp_c": None, "pressure": None, "fluid": None}

        line = h.get("no", "") or first["problem"][:40]
        svc, _ = service_of(line + " " + h.get("title", ""))
        blob = " ".join(x["problem"] for x in c["rows"])
        fittings = " / ".join(dict.fromkeys(
            m.group(0).strip() for m in FITTING_PAT.finditer(blob)))[:44] or "-"
        clocks = CLOCK_PAT.findall(blob)
        types = sorted({doc_type(n) for n in c["docs"]})
        eng1 = first["engine"][0]["id"]
        t = oc["temp_c"]

        detail.append({
            "folder": folder, "line": line, "svc": svc,
            "group": "A" if (eng1 == "4.3.6" and (t is None or t <= 149)) else "B",
            "temp": f"{t:g}℃" if t is not None else "-", "temp_v": t,
            "press": (oc["pressure"] or "-")[:14],
            "fluid": (oc["fluid"] or dd.get("운전조건", ""))[:50],
            "material": dd.get("재질", "")[:58],
            "fittings": fittings,
            "clock": ", ".join(f"{n}시" for n in dict.fromkeys(clocks)) or "-",
            "zone": clock_zone(clocks) or "-",
            "size": ", ".join(dict.fromkeys(
                m.group(0).strip() for m in SIZE_PAT.finditer(blob)))[:40] or "-",
            "shape": ", ".join(dict.fromkeys(
                m.group(0).strip() for m in SHAPE_PAT.finditer(blob)))[:40] or "-",
            "status": ("발행만" if types == ["발행"] else " + ".join(
                x for x in ("발행", "임시조치", "부분조치", "조치완료") if x in types)),
            "date": h.get("date", "")[:24],
            "title": h.get("title", ""), "cause": first["cause"],
            "problem": first["problem"], "docs": c["docs"],
            "engine": first["engine"][:3],
        })

    groups: dict[str, list[dict]] = defaultdict(list)
    for d in detail:
        k = norm_line(d["line"])
        if k:
            groups[k].append(d)
    repeats = {}
    for k, v in groups.items():
        if len(v) < 2:
            continue
        dates = {re.sub(r"[^\d]", "", d["date"])[:8] for d in v}
        repeats[k] = {"items": v, "recurrent": len(dates) > 1}
    return detail, sel, repeats


def main() -> None:
    cmp_path, ext_path = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None

    rows = json.load(open(cmp_path, encoding="utf-8"))["rows"]
    recs = {r["name"]: r for r in
            (json.loads(l) for l in open(ext_path, encoding="utf-8"))}

    sel = [r for r in rows
           if r.get("ncr_dm_id") == "4.2.14" and r["engine"]
           and r["engine"][0]["id"] in ("4.3.6", "4.3.5")]

    # 사례(폴더) 단위로 묶는다
    cases: dict[str, dict] = defaultdict(lambda: {"docs": [], "rows": []})
    for r in sel:
        c = cases[r["folder"]]
        c["rows"].append(r)
        if r["name"] not in c["docs"]:
            c["docs"].append(r["name"])

    detail = []
    for folder, c in sorted(cases.items(),
                            key=lambda kv: (kv[0].split("-")[0],
                                            int(kv[0].split("-")[1]))):
        first = c["rows"][0]
        rec = recs.get(first["name"], {})
        p = parse(rec.get("paragraphs", []), rec.get("tables")) if rec else {}
        h = p.get("header", {})
        dd = p.get("design_data", {})
        oc = parse_opcond(dd.get("운전조건", "")) if dd else {
            "temp_c": None, "pressure": None, "fluid": None}

        line = h.get("no", "") or first["problem"][:40]
        svc, _ = service_of(line + " " + h.get("title", ""))

        # 모든 문서의 문제점을 합쳐서 위치·형상 단서를 찾는다
        blob = " ".join(x["problem"] for x in c["rows"])
        fittings = " / ".join(dict.fromkeys(
            m.group(0).strip() for m in FITTING_PAT.finditer(blob)))[:44] or "-"
        clocks = CLOCK_PAT.findall(blob)
        clock_txt = ", ".join(f"{n}시" for n in dict.fromkeys(clocks)) or "-"
        zone = clock_zone(clocks) or "-"
        size = ", ".join(dict.fromkeys(
            m.group(0).strip() for m in SIZE_PAT.finditer(blob)))[:40] or "-"
        shape = ", ".join(dict.fromkeys(
            m.group(0).strip() for m in SHAPE_PAT.finditer(blob)))[:40] or "-"

        types = sorted({doc_type(n) for n in c["docs"]})
        status = ("발행만" if types == ["발행"]
                  else " + ".join(t for t in ("발행", "임시조치", "부분조치", "조치완료")
                                  if t in types))
        eng1 = first["engine"][0]["id"]
        t = oc["temp_c"]
        # CO2(탄산) 부식은 149℃ 이하에서 성립 — 그 위는 다른 감별 대상
        group = "A" if (eng1 == "4.3.6" and (t is None or t <= 149)) else "B"

        detail.append({
            "folder": folder, "line": line, "svc": svc, "group": group,
            "temp": f"{t:g}℃" if t is not None else "-", "temp_v": t,
            "press": (oc["pressure"] or "-")[:14],
            "fluid": (oc["fluid"] or dd.get("운전조건", ""))[:50],
            "material": dd.get("재질", "")[:58],
            "fittings": fittings, "clock": clock_txt, "zone": zone,
            "size": size, "shape": shape,
            "status": status, "date": h.get("date", "")[:24],
            "title": h.get("title", ""), "cause": first["cause"],
            "problem": first["problem"], "docs": c["docs"],
            "engine": first["engine"][:3],
        })

    from collections import Counter
    gA = [d for d in detail if d["group"] == "A"]
    gB = [d for d in detail if d["group"] == "B"]

    L = []
    A = L.append
    A("# 응축수 · 증기 계통 배관 누설 사례 목록")
    A("")
    A("NCR이 원인을 `침식(4.2.14)`으로 적었으나, 같은 관찰에서 API 571 판정 엔진은 "
      "`CO2 부식(4.3.6)` 또는 `보일러수·복수 부식(4.3.5)`을 1순위로 지목한 사례.")
    A("")
    A(f"- 전체 **{len(detail)}개 사례** / 문서 {len(sel)}건")
    A(f"- **A군 {len(gA)}건** — CO2(탄산) 부식 감별 대상 (149℃ 이하, 엔진 1순위 4.3.6)")
    A(f"- **B군 {len(gB)}건** — 온도가 CO2 부식 범위를 넘거나 엔진이 보일러수 부식을 지목")
    A("")

    def table(items: list[dict], title: str, note: str) -> None:
        A(f"## {title}")
        A("")
        A(note)
        A("")
        A("| # | 폴더 | 라인 | 계통 | 온도 | 손상 부위 | 시계방향 | 구역 | 조치 |")
        A("|---|---|---|---|---|---|---|---|---|")
        for i, d in enumerate(items, 1):
            A(f"| {i} | `{d['folder']}` | {d['line'][:30]} "
              f"| {d['svc'] or '-'} | {d['temp']} | {d['fittings'][:30]} "
              f"| {d['clock']} | {d['zone']} | {d['status'].replace('발행 + ','')} |")
        A("")

    table(gA, f"A군 — CO2(탄산) 부식 감별 대상 {len(gA)}건",
          "응축수·블로우다운 계통, 100~150℃, 탄소강. API 571 4.3.6은 이 조건에서 "
          "배관 하부를 따라 홈·공식을 만든다.")
    table(gB, f"B군 — 별도 감별 {len(gB)}건",
          "운전온도가 CO2 부식 범위(149℃ 이하)를 넘거나, 엔진이 보일러수·복수 부식을 "
          "1순위로 본 사례. CO2 감별보다 **용존산소·2상류 조건**을 먼저 볼 대상이다.")

    # ── 시계방향 분석 (핵심)
    A("## 손상부 시계방향 — 가장 실용적인 감별 단서")
    A("")
    A("문서에 기록된 시계방향을 모아 보면 두 기구가 갈린다.")
    A("배관 **하부(4~8시)** 는 응축수가 고이는 쪽이라 탄산·산소 부식에서 전형적이고,")
    A("**상부(10~2시)** 는 2상류 증기가 때리는 쪽이라 침식에 부합한다.")
    A("")
    zc = Counter(d["zone"] for d in detail if d["zone"] != "-")
    A("| 구역 | 사례 수 | 해석 |")
    A("|---|---|---|")
    zone_note = {
        "하부": "응축수 고임 — **탄산·산소 부식 우선 검토**",
        "상부": "증기 충돌면 — 침식에 부합",
        "하부·상부": "양쪽 모두 — 두 기구 병존 가능",
        "측면": "판단 보류",
    }
    for k, n in sorted(zc.items(), key=lambda kv: -kv[1]):
        A(f"| {k} | {n} | {zone_note.get(k, '-')} |")
    n_none = sum(1 for d in detail if d["zone"] == "-")
    if n_none:
        A(f"| 미기재 | {n_none} | 시계방향이 소견에 없음 — **기록 보완 필요** |")
    A("")
    low = [d for d in detail if "하부" in d["zone"]]
    if low:
        A(f"**하부 손상으로 기록된 {len(low)}건** — 여기를 먼저 감별하는 것이 효율적이다.")
        A("")
        for d in low:
            A(f"- `{d['folder']}` {d['line'][:44]} — {d['clock']} "
              f"({d['temp']}, {d['fittings'][:30]})")
        A("")

    # ── 동일 라인 재발
    def norm_line(s: str) -> str:
        s = re.sub(r"\s+", "", s.upper())
        s = re.sub(r"[”\"'″]", "", s)
        m = re.search(r"([\d.]+(?:/\d)?)?([A-Z]{2}\d{3,6})-?([A-Z]{2,3}\d)", s)
        return m.group(0) if m else ""

    groups: dict[str, list[dict]] = defaultdict(list)
    for d in detail:
        key = norm_line(d["line"])
        if key:
            groups[key].append(d)
    repeats = {k: v for k, v in groups.items() if len(v) > 1}

    A("## 동일 라인 재발 — 임시조치 후 재누설 여부")
    A("")
    if not repeats:
        A("동일 라인번호가 두 번 이상 나온 사례는 없다.")
        A("")
    else:
        A(f"라인번호가 같은 사례가 **{len(repeats)}개 라인**에서 확인된다. "
          "검사일이 다르면 임시조치 후 **재누설**이고, 같으면 중복 등록이다.")
        A("")
        A("| 라인 | 폴더 | 검사일 | 손상 부위 | 시계방향 | 조치 | 판단 |")
        A("|---|---|---|---|---|---|---|")
        n_recur = 0
        for key, items in sorted(repeats.items()):
            dates = {re.sub(r"[^\d]", "", d["date"])[:8] for d in items}
            recur = len(dates) > 1
            if recur:
                n_recur += 1
            verdict = "**재누설**" if recur else "중복 등록"
            for j, d in enumerate(items):
                A(f"| {key if j == 0 else ''} | `{d['folder']}` | {d['date'] or '-'} "
                  f"| {d['fittings'][:26]} | {d['clock']} | "
                  f"{d['status'].replace('발행 + ','')} | {verdict if j == 0 else ''} |")
        A("")
        A(f"**재누설로 판단되는 라인 {n_recur}개** — 임시조치(Online Sealing · Wrapping)"
          "만으로는 재발이 잡히지 않았다는 직접 증거다. "
          "원인이 확정되지 않은 상태에서 같은 조치를 반복하고 있을 가능성이 크다.")
        A("")

    # ── 집계
    A("## 집계")
    A("")
    sc = Counter(d["svc"] for d in detail)
    A("| 계통 | 사례 수 |")
    A("|---|---|")
    for k, n in sc.most_common():
        A(f"| {SERVICE.get(k, k) or '미상'} | {n} |")
    A("")
    tb = Counter("100~110℃" if d["temp_v"] and d["temp_v"] <= 110 else
                 "111~150℃" if d["temp_v"] and d["temp_v"] <= 150 else
                 "150℃ 초과" if d["temp_v"] else "미상" for d in detail)
    A("| 운전온도 | 사례 수 |")
    A("|---|---|")
    for k in ("100~110℃", "111~150℃", "150℃ 초과", "미상"):
        if tb.get(k):
            A(f"| {k} | {tb[k]} |")
    A("")
    st = Counter(d["status"] for d in detail)
    A("| 조치 상태 | 사례 수 |")
    A("|---|---|")
    for k, n in st.most_common():
        A(f"| {k} | {n} |")
    A("")
    A("임시조치(Online Sealing · Wrapping)만 되어 있고 근본 원인이 확정되지 않은 상태로 "
      "남아 있는 건이 대부분이다.")
    A("")

    A("## 사례 상세")
    A("")
    for grp, items in (("A", gA), ("B", gB)):
        A(f"### {grp}군")
        A("")
        for i, d in enumerate(items, 1):
            A(f"#### {grp}-{i}. `{d['folder']}` {d['line']}")
            A("")
            A(f"- **제목**: {d['title'] or '-'}")
            A(f"- **계통 / 운전조건**: {SERVICE.get(d['svc'], d['svc']) or '-'} · "
              f"{d['temp']} / {d['press']} / {d['fluid'] or '-'}")
            A(f"- **재질**: {d['material'] or '-'}")
            A(f"- **손상 부위**: {d['fittings']}  ·  **시계방향**: {d['clock']} ({d['zone']})")
            A(f"- **크기 / 형상**: {d['size']} · {d['shape']}")
            A(f"- **검사일**: {d['date'] or '-'}  ·  **조치**: {d['status']}")
            A(f"- **NCR 추정원인**: {d['cause']}")
            A(f"- **엔진 후보**: " + ", ".join(
                f"{e['id']} {e['title_ko']}({e['score']}점)" for e in d["engine"]))
            A("")
            A("<details><summary>문제점 원문 · 문서 목록</summary>")
            A("")
            A(f"{d['problem']}")
            A("")
            for n in d["docs"]:
                A(f"- {n}")
            A("")
            A("</details>")
            A("")

    A("## 감별 방법")
    A("")
    A("두 기구는 **손상 분포**로 갈린다. 한 번의 개방·RT로 판별할 수 있다.")
    A("")
    A("| | 침식-부식 (4.2.14) | CO2(탄산) 부식 (4.3.6) |")
    A("|---|---|---|")
    A("| 분포 | 분기부·엘보 직하류에 **국부 집중** | 배관 **하부(6시 방향)를 따라 길게** |")
    A("| 형상 | 매끈한 유선형 홈, 방향성 | 홈(grooving) + 다수 공식 |")
    A("| 상류/하류 | 하류측만 손상 | 유동 방향과 무관 |")
    A("| 확인 자료 | 유속·2상류 조건, 트랩 작동 상태 | **응축수 pH · CO2 · 용존산소** |")
    A("")
    A("확인할 것:")
    A("")
    A("1. 반복 구간 응축수의 **pH · CO2 농도 · 용존산소** 분석 (계통별 1~2 지점)")
    A("2. 중화아민 주입 여부와 주입량, 탈기기 성능")
    A("3. 손상부 RT 프로파일로 **6시 방향 연속 감육** 유무 확인")
    A("4. 스팀 트랩 작동 불량으로 2상류가 생기는 구간인지 확인")
    A("")
    A("두 기구가 함께 작용하는 경우도 있다. 그때는 수질 관리로 진행 속도를 낮추고 "
      "국부 손상부는 형상·재질로 대응하는 병행 대책이 맞다.")
    A("")

    text = "\n".join(L)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print("생성:", out)
    else:
        print(text)


if __name__ == "__main__":
    main()
